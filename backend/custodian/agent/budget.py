"""Separate production allowance from shared, durable provider-specific capacity."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from psycopg.types.json import Jsonb

from custodian.agent.execution import Execution, default_scope_for_provider
from custodian.agent.providers import (
    CostSource,
    LiveProviderId,
    UsageKind,
    estimate_xai_worst_case_usd,
    usage_kind_from_usage,
)
from custodian.agent.tools import sanitize
from custodian.config import Settings
from custodian.db.metadata import Metadata

QUOTA_LOCK = 281707
PACIFIC = ZoneInfo("America/Los_Angeles")
PRODUCTION_VERIFICATION_LIMIT = 3


def production_verification_limit(settings: Settings) -> int:
    """One additional accounted recovery probe under the approved elevated allowance."""
    return PRODUCTION_VERIFICATION_LIMIT + int(settings.gemini_daily_cap > 12)


class BudgetStop(ValueError):
    def __init__(self, code: str, *, retry_after_sec: float | None = None):
        super().__init__(code)
        self.code = code
        self.retry_after_sec = retry_after_sec


class Budget:
    def __init__(self, settings: Settings, execution: Execution | None = None):
        self.settings = settings
        self.meta = Metadata(settings)
        self.execution = execution or Execution.resolve(self.meta)

    def _scope_for_provider(self, conn: Any, provider_id: LiveProviderId) -> str:
        if provider_id == self.execution.provider_id:
            return self.execution.provider_scope
        binding = conn.execute(
            """SELECT p.project_scope FROM app.provider_credential_bindings b
            JOIN app.provider_quota_policies p USING(policy_id)
            WHERE b.credential_profile=%s AND p.provider_id=%s
            ORDER BY b.recorded_at DESC,b.binding_id DESC LIMIT 1""",
            ("default", provider_id),
        ).fetchone()
        return str(binding["project_scope"]) if binding else default_scope_for_provider(provider_id)

    def _capacity(
        self, conn: Any, *, provider_id: LiveProviderId | None = None, model_id: str | None = None
    ) -> dict[str, Any]:
        target_provider: LiveProviderId = provider_id or self.execution.provider_id
        target_model = model_id or self.settings.model_for_provider(target_provider)
        target_scope = self._scope_for_provider(conn, target_provider)
        caps = self.settings.provider_caps(target_provider)
        policy = conn.execute(
            """SELECT * FROM app.provider_quota_policies
            WHERE provider_id=%s AND project_scope=%s AND model_id=%s
            ORDER BY recorded_at DESC,policy_id DESC LIMIT 1""",
            (target_provider, target_scope, target_model),
        ).fetchone()
        metadata_counted = policy["metadata_counts_toward_quota"] if policy else True
        day_start = datetime.now(PACIFIC).replace(hour=0, minute=0, second=0, microsecond=0)
        default_unverified = default_scope_for_provider(target_provider)
        usage = conn.execute(
            """SELECT
            count(*) FILTER(WHERE q.requested_at>=%(day_start)s) AS spent,
            count(*) FILTER(WHERE q.requested_at>=%(day_start)s
                AND (q.operation<>'model_lookup' OR %(metadata_counted)s)) AS quota_spent,
            count(*) FILTER(WHERE q.requested_at>=%(snapshot_at)s
                AND q.requested_at>=%(day_start)s
                AND (q.operation<>'model_lookup' OR %(metadata_counted)s)) AS since_snapshot,
            count(*) FILTER(WHERE q.requested_at>=%(day_start)s
                AND q.execution_class='protected_demo'
                AND (q.operation<>'model_lookup' OR %(metadata_counted)s)) AS demo_spent,
            count(*) FILTER(WHERE q.requested_at>=%(day_start)s
                AND q.operation='generate') AS generation_requests,
            count(*) FILTER(WHERE q.requested_at>=%(day_start)s
                AND q.operation='model_lookup') AS model_lookups,
            count(*) FILTER(WHERE q.requested_at>=%(day_start)s
                AND q.execution_class='legacy_shared') AS legacy_shared_requests,
            count(*) FILTER(WHERE q.requested_at>clock_timestamp()-interval '60 seconds') AS rpm,
            coalesce(sum(coalesce(r.total_tokens,q.input_reserved+q.output_reserved))
                FILTER(WHERE q.requested_at>=%(day_start)s),0) AS tpd,
            extract(epoch FROM (
                min(q.requested_at) FILTER(
                    WHERE q.requested_at>clock_timestamp()-interval '60 seconds')
                +interval '60 seconds'-clock_timestamp()
            ))::double precision AS rolling_retry_after_sec,
            coalesce(sum(CASE WHEN %(provider_id)s='groq'
                THEN coalesce(r.total_tokens,coalesce(r.input_tokens,q.input_reserved)
                    +coalesce(r.output_tokens,q.output_reserved))
                WHEN q.operation='count_tokens'
                AND r.safe_response->>'counted_input_tokens' IS NOT NULL
                THEN (ceil((r.safe_response->>'counted_input_tokens')::numeric*1.1)+512)::int
                ELSE coalesce(r.input_tokens,q.input_reserved) END)
                FILTER(WHERE q.requested_at>clock_timestamp()-interval '60 seconds'),0) AS tpm
            FROM app.provider_requests q LEFT JOIN app.provider_results r USING(request_id)
            WHERE q.provider_mode='live'
            AND (q.provider_id=%(provider_id)s
                 OR (q.provider_id IS NULL AND %(provider_id)s='gemini'))
            AND (%(scope)s=%(unverified)s
                 OR q.provider_scope IN (%(scope)s,%(unverified)s))""",
            {
                "day_start": day_start,
                "snapshot_at": policy["observed_at"] if policy else datetime.now(UTC),
                "metadata_counted": metadata_counted,
                "provider_id": target_provider,
                "scope": target_scope,
                "unverified": default_unverified,
            },
        ).fetchone()
        production = conn.execute(
            """SELECT count(*) AS spent FROM app.provider_requests
            WHERE provider_mode='live'
            AND (provider_id=%s OR (provider_id IS NULL AND %s='gemini'))
            AND execution_class IN ('production','legacy_shared')
            AND requested_at>=%s""",
            (target_provider, target_provider, day_start),
        ).fetchone()
        assert usage and production
        fresh = bool(
            policy
            and policy["observed_at"].astimezone(PACIFIC).date() == datetime.now(PACIFIC).date()
        )
        # A genuine minimal response proves availability, not remote remaining quota.
        # Its bounded lease is scoped to the exact profile/project/model, expires in
        # 60 idle minutes. One trailing transient permits a single recovery operation.
        # Errors close new admission, without refreshing quota attestation or caps.
        proof = conn.execute(
            """SELECT q.requested_at FROM app.provider_requests q
            JOIN app.provider_results r USING(request_id)
            WHERE q.provider_mode='live' AND q.provider_id=%s AND q.model_id=%s
            AND q.credential_profile=%s AND q.provider_scope=%s
            AND q.purpose='preflight' AND q.operation='generate' AND r.status='ok'
            AND r.safe_response->>'owner_capacity_verification'='true'
            AND q.requested_at>=%s
            ORDER BY q.requested_at DESC LIMIT 1""",
            (
                target_provider,
                target_model,
                self.execution.credential_profile,
                target_scope,
                day_start,
            ),
        ).fetchone()
        lease_remaining = 0
        if proof and policy and policy["free_tier_confirmed"]:
            after = conn.execute(
                """SELECT count(*) AS spent,
                count(*) FILTER (WHERE r.status IS DISTINCT FROM 'ok') AS errors,
                count(*) FILTER (WHERE r.status='error' AND r.error_code IN
                    ('service_unavailable','provider_timeout','provider_connection_error'))
                    AS transient_errors,
                max(q.requested_at) FILTER (WHERE r.status='error')=max(q.requested_at)
                    AND max(q.requested_at)>clock_timestamp()-interval '60 seconds'
                    AS trailing_error,
                coalesce(max(q.requested_at) FILTER (WHERE r.status='ok' AND q.model_id=%s),
                         %s)>clock_timestamp()-interval '60 minutes' AS recent_activity
                FROM app.provider_requests q LEFT JOIN app.provider_results r USING(request_id)
                WHERE q.provider_mode='live' AND q.provider_id=%s
                AND q.provider_scope=%s AND q.credential_profile=%s
                AND q.requested_at>%s""",
                (
                    target_model,
                    proof["requested_at"],
                    target_provider,
                    target_scope,
                    self.execution.credential_profile,
                    proof["requested_at"],
                ),
            ).fetchone()
            if after and after["errors"] == 0 and after["recent_activity"]:
                lease_remaining = max(0, self.settings.job_max_requests - after["spent"])
            elif (
                after
                and after["recent_activity"]
                and after["errors"] == 1
                and after["transient_errors"] == 1
                and after["trailing_error"]
            ):
                # One trailing transient may consume one recovery operation. The
                # three-request start floor excludes every new investigation.
                lease_remaining = min(1, max(0, self.settings.job_max_requests - after["spent"]))
        measured = policy["observed_daily_used"] + usage["since_snapshot"] if fresh else 0
        provider_used = max(usage["quota_spent"], measured)
        provider_cap = policy["rpd"] if policy else caps["daily_cap"]
        reserve = max(0, caps["demo_reserve"] - usage["demo_spent"])
        provider_available = max(
            0,
            provider_cap
            - provider_used
            - (0 if self.execution.classification == "protected_demo" else reserve),
        )
        production_available = max(
            0,
            caps["daily_cap"] - caps["demo_reserve"] - production["spent"],
        )
        available = provider_available
        if self.execution.classification == "production":
            available = min(available, production_available)
        hosted_remaining = None
        if target_provider == "groq" and self.execution.classification == "production":
            hosted = conn.execute(
                "SELECT count(*) AS n FROM app.provider_requests WHERE "
                "provider_mode='live' AND provider_id='groq' "
                "AND execution_class='production'"
            ).fetchone()
            hosted_remaining = max(0, self.settings.hosted_groq_operation_limit - hosted["n"])
            available = (
                min(available, hosted_remaining) if self.settings.hosted_groq_qualification else 0
            )
        if self.execution.classification != "production" and not fresh and lease_remaining:
            available = min(available, lease_remaining)
        elif self.execution.classification == "owner_development" and not fresh:
            available = 0
        return dict(usage) | {
            "provider_id": target_provider,
            "model_id": target_model,
            "execution_class": self.execution.classification,
            "credential_profile": self.execution.credential_profile,
            "provider_scope": target_scope,
            "daily_cap": caps["daily_cap"],
            "production_daily_cap": caps["daily_cap"],
            "owner_application_daily_cap": None,
            "production_spent": production["spent"],
            "production_available": production_available,
            "provider_daily_cap": provider_cap,
            "provider_daily_used": provider_used,
            "provider_available": provider_available,
            "reserve": reserve,
            "available": available,
            "hosted_operations_remaining": hosted_remaining,
            "quota_verified": bool(policy),
            "production_policy_confirmed": bool(policy and policy["free_tier_confirmed"]),
            "capacity_snapshot_current": fresh,
            "machine_verification_current": lease_remaining > 0,
            "machine_verification_remaining": lease_remaining,
            "remote_remaining_known": fresh,
            "quota_day": "America/Los_Angeles",
            "rpm_cap": min(caps["rpm_cap"], policy["rpm"]) if policy else caps["rpm_cap"],
            "tpm_cap": min(caps["tpm_cap"], policy["tpm"]) if policy else caps["tpm_cap"],
            "metadata_counts_toward_quota": metadata_counted,
            "paid_authorized": (
                self.settings.xai_paid_authorized if target_provider == "grok" else True
            ),
            "tpd_cap": self.settings.groq_tpd_cap if target_provider == "groq" else None,
        }

    def summary(
        self, *, provider_id: LiveProviderId | None = None, model_id: str | None = None
    ) -> dict[str, Any]:
        self.execution.authorize(self.meta)
        with self.meta.connect() as conn:
            return self._capacity(conn, provider_id=provider_id, model_id=model_id)

    def _job_xai_spend_usd(self, conn: Any, job: UUID) -> float:
        row = conn.execute(
            """SELECT coalesce(sum(coalesce(r.estimated_cost_usd, 0)), 0)::double precision AS spent
            FROM app.provider_requests q LEFT JOIN app.provider_results r USING(request_id)
            WHERE q.investigation_id=%s AND q.provider_id='grok'""",
            (job,),
        ).fetchone()
        return float(row["spent"]) if row else 0.0

    def reserve(
        self,
        job: UUID | None,
        input_estimate: int,
        *,
        operation: str = "generate",
        purpose: str = "investigation",
        counted: bool = False,
        synthesis: bool = False,
        provider_id: LiveProviderId | None = None,
        model_id: str | None = None,
        owner_verification: bool = False,
        recommendation_attempt: UUID | None = None,
    ) -> UUID:
        if (purpose == "recommendation") != (recommendation_attempt is not None):
            raise BudgetStop("invalid_recommendation_identity")
        if recommendation_attempt and (job is not None or owner_verification):
            raise BudgetStop("invalid_recommendation_identity")
        if owner_verification and (
            job is not None
            or purpose != "preflight"
            or self.execution.classification != "owner_development"
            or operation not in {"model_lookup", "generate"}
            or input_estimate > 1024
        ):
            raise BudgetStop("invalid_owner_verification")
        if not 0 <= input_estimate <= self.settings.max_context_tokens:
            raise BudgetStop("context_budget")
        if counted and operation != "generate":
            raise BudgetStop("invalid_counted_reservation")
        if synthesis and operation != "generate":
            raise BudgetStop("invalid_synthesis_reservation")
        generation_output = (
            self.settings.synthesis_max_output_tokens
            if synthesis
            else self.settings.max_output_tokens
        )
        output_reserved = generation_output if operation == "generate" else 0
        target_provider: LiveProviderId = provider_id or self.execution.provider_id
        reserved_input = (
            input_estimate
            if counted or (target_provider == "groq" and operation == "generate")
            else (
                self.settings.max_context_tokens if operation in ("generate", "count_tokens") else 0
            )
        )
        self.execution.authorize(self.meta)
        with self.meta.connect() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (QUOTA_LOCK,))
            row = None
            if job:
                row = conn.execute(
                    "SELECT * FROM app.investigations WHERE investigation_id=%s FOR UPDATE", (job,)
                ).fetchone()
                if not row or row["state"] != "running":
                    raise BudgetStop("inactive_job")
                if not self.execution.matches(row):
                    raise BudgetStop("execution_scope_mismatch")
                if (
                    row["provider_mode"] == "live"
                    and target_provider != self.execution.provider_id
                    and (not row["fallback_enabled"] or row["fallback_provider"] != target_provider)
                ):
                    raise BudgetStop("investigation_fallback_not_authorized")
                if row["cancel_requested"]:
                    raise BudgetStop("cancelled")
                if datetime.now(UTC) >= row["deadline_at"]:
                    raise BudgetStop("deadline")
                if row["request_count"] >= row["request_limit"]:
                    raise BudgetStop("request_budget")
            if recommendation_attempt:
                row = conn.execute(
                    "SELECT * FROM app.recommendation_attempts WHERE attempt_id=%s FOR UPDATE",
                    (recommendation_attempt,),
                ).fetchone()
                if not row or row["state"] != "running" or row["cancel_requested"]:
                    raise BudgetStop("inactive_recommendation")
                if not self.execution.matches(row):
                    raise BudgetStop("execution_scope_mismatch")
                if datetime.now(UTC) >= row["deadline_at"]:
                    raise BudgetStop("deadline")
                if row["request_count"] >= row["request_limit"]:
                    raise BudgetStop("request_budget")
                if (
                    row["provider_mode"] == "live"
                    and target_provider != self.execution.provider_id
                    and (not row["fallback_enabled"] or row["fallback_provider"] != target_provider)
                ):
                    raise BudgetStop("recommendation_fallback_not_authorized")
                if target_provider not in {"gemini", "groq"}:
                    raise BudgetStop("recommendation_requires_free_provider")
            mode = row["provider_mode"] if row else self.settings.provider_mode
            model = model_id or (
                row["model_id"]
                if row and target_provider == self.execution.provider_id
                else self.settings.model_for_provider(target_provider)
            )
            request_scope = self._scope_for_provider(conn, target_provider)
            if mode == "live":
                if target_provider == "groq" and self.execution.classification == "production":
                    if not self.settings.hosted_groq_qualification:
                        raise BudgetStop("hosted_groq_not_authorized")
                    hosted = conn.execute(
                        "SELECT count(*) AS n FROM app.provider_requests WHERE "
                        "provider_mode='live' AND provider_id='groq' "
                        "AND execution_class='production'"
                    ).fetchone()
                    if not hosted or hosted["n"] >= self.settings.hosted_groq_operation_limit:
                        raise BudgetStop("hosted_groq_qualification_budget")
                if target_provider == "gemini" and model != "gemini-helium":
                    raise BudgetStop("unapproved_model")
                if (
                    target_provider == "grok"
                    and operation == "generate"
                    and not self.settings.xai_paid_authorized
                ):
                    raise BudgetStop("paid_provider_not_authorized")
                if operation == "generate":
                    expected_available = (
                        f"xai/{model}"
                        if target_provider == "grok"
                        else f"groq/{model}"
                        if target_provider == "groq"
                        else f"models/{model}"
                    )
                    allowed_scopes = (
                        (request_scope, "xai-unverified")
                        if target_provider == "grok"
                        else (request_scope, "groq-unverified")
                        if target_provider == "groq"
                        else (request_scope, "legacy-unverified")
                    )
                    verified = conn.execute(
                        """SELECT 1 FROM app.model_verifications v
                        JOIN app.provider_requests q USING(request_id)
                        WHERE v.model_id=%s AND v.available_name=%s
                        AND q.credential_profile=%s
                        AND (q.provider_id=%s OR (q.provider_id IS NULL AND %s='gemini'))
                        AND q.provider_scope = ANY(%s)
                        AND v.verified_at>clock_timestamp()-interval '24 hours' LIMIT 1""",
                        (
                            model,
                            expected_available,
                            self.execution.credential_profile
                            if target_provider == self.execution.provider_id
                            else "default",
                            target_provider,
                            target_provider,
                            list(allowed_scopes),
                        ),
                    ).fetchone()
                    if not verified:
                        raise BudgetStop("model_not_verified")
                    if target_provider == "grok" and job is not None:
                        worst = estimate_xai_worst_case_usd(
                            model,
                            input_tokens_upper=reserved_input,
                            output_tokens_upper=output_reserved,
                            us_regional=self.settings.xai_base_url.startswith(
                                "https://us.api.x.ai"
                            ),
                        )
                        spent_so_far = self._job_xai_spend_usd(conn, job)
                        if (
                            worst is not None
                            and spent_so_far + worst > self.settings.xai_max_spend_usd_per_job
                        ):
                            raise BudgetStop("provider_spend_budget")
                capacity = self._capacity(conn, provider_id=target_provider, model_id=model)
                if (
                    job
                    and target_provider != self.execution.provider_id
                    and capacity["available"] < 3
                    and not conn.execute(
                        "SELECT 1 FROM app.provider_requests WHERE investigation_id=%s "
                        "AND provider_id=%s LIMIT 1",
                        (job, target_provider),
                    ).fetchone()
                ):
                    raise BudgetStop("fallback_admission_floor")
                if recommendation_attempt:
                    if not capacity["production_policy_confirmed"]:
                        raise BudgetStop("free_tier_attestation_required")
                    if (
                        row
                        and capacity["available"] < 3
                        and (
                            row["request_count"] == 0
                            or not conn.execute(
                                "SELECT 1 FROM app.provider_requests "
                                "WHERE recommendation_attempt=%s "
                                "AND provider_id=%s LIMIT 1",
                                (recommendation_attempt, target_provider),
                            ).fetchone()
                        )
                    ):
                        raise BudgetStop("recommendation_admission_floor")
                if owner_verification:
                    if not capacity["quota_verified"] or target_provider not in {"gemini", "groq"}:
                        raise BudgetStop("owner_verification_requires_known_policy")
                    probes = conn.execute(
                        "SELECT count(*) AS n FROM app.provider_requests "
                        "WHERE provider_mode='live' "
                        "AND provider_id=%s AND credential_profile=%s AND purpose='preflight' "
                        "AND requested_at >= date_trunc('day',clock_timestamp() AT TIME ZONE "
                        "'America/Los_Angeles') AT TIME ZONE 'America/Los_Angeles'",
                        (target_provider, self.execution.credential_profile),
                    ).fetchone()
                    if not probes or probes["n"] >= 2:
                        raise BudgetStop("owner_verification_budget")
                if (
                    self.execution.classification == "production"
                    and capacity["production_available"] <= 0
                ):
                    raise BudgetStop("daily_quota_reserve")
                verification_preflight = owner_verification or (
                    self.execution.classification == "production"
                    and job is None
                    and purpose == "preflight"
                )
                if verification_preflight and self.execution.classification == "production":
                    probes = conn.execute(
                        "SELECT count(*) AS n FROM app.provider_requests "
                        "WHERE provider_mode='live' AND provider_id=%s "
                        "AND credential_profile=%s AND purpose='preflight' "
                        "AND requested_at>=date_trunc('day',clock_timestamp() AT TIME ZONE "
                        "'America/Los_Angeles') AT TIME ZONE 'America/Los_Angeles'",
                        (target_provider, self.execution.credential_profile),
                    ).fetchone()
                    if not probes or probes["n"] >= production_verification_limit(self.settings):
                        raise BudgetStop("production_verification_budget")
                if (
                    self.execution.classification == "owner_development"
                    and not capacity["capacity_snapshot_current"]
                    and not capacity["machine_verification_current"]
                    and not verification_preflight
                ):
                    raise BudgetStop("provider_capacity_unverified")
                if (
                    self.execution.classification == "production"
                    and not verification_preflight
                    and not capacity["production_policy_confirmed"]
                ):
                    raise BudgetStop("provider_policy_unconfirmed")
                quota_counted = (
                    operation != "model_lookup" or capacity["metadata_counts_toward_quota"]
                )
                if quota_counted and capacity["provider_available"] <= 0:
                    raise BudgetStop("provider_daily_reserve")
                if capacity["rpm"] >= capacity["rpm_cap"]:
                    raise BudgetStop(
                        "rpm_budget", retry_after_sec=capacity["rolling_retry_after_sec"]
                    )
                if target_provider == "groq" and operation == "generate":
                    # Reserve a usable response, including hidden reasoning. Waiting
                    # cannot repair a packet that leaves less than this explicit floor.
                    floor = min(generation_output, 3072 if synthesis else 2000)
                    output_reserved = min(generation_output, capacity["tpm_cap"] - reserved_input)
                    if output_reserved < floor:
                        raise BudgetStop("output_budget_insufficient")
                tpm_reserved = reserved_input + (
                    output_reserved if target_provider == "groq" else 0
                )
                if capacity["tpm"] + tpm_reserved > capacity["tpm_cap"]:
                    raise BudgetStop(
                        "tpm_budget",
                        retry_after_sec=capacity["rolling_retry_after_sec"]
                        if tpm_reserved <= capacity["tpm_cap"]
                        else None,
                    )
                if (
                    target_provider == "groq"
                    and capacity["tpd_cap"] is not None
                    and capacity["tpd"] + reserved_input + output_reserved > capacity["tpd_cap"]
                ):
                    raise BudgetStop("tpd_budget")
            request = uuid4()
            req_usage_kind: UsageKind = (
                "estimated" if operation in ("generate", "count_tokens") else "unknown"
            )
            conn.execute(
                """INSERT INTO app.provider_requests
                (request_id,investigation_id,provider_id,model_id,operation,input_reserved,
                 output_reserved,purpose,provider_mode,execution_class,credential_profile,
                 provider_scope,usage_kind,recommendation_attempt)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    request,
                    job,
                    target_provider if mode == "live" else "mock",
                    model,
                    operation,
                    reserved_input,
                    output_reserved,
                    purpose,
                    mode,
                    self.execution.classification,
                    self.execution.credential_profile
                    if target_provider == self.execution.provider_id
                    else "default",
                    request_scope,
                    req_usage_kind,
                    recommendation_attempt,
                ),
            )
            if recommendation_attempt:
                conn.execute(
                    "UPDATE app.recommendation_attempts SET request_count=request_count+1 "
                    "WHERE attempt_id=%s",
                    (recommendation_attempt,),
                )
            if job:
                conn.execute(
                    "UPDATE app.investigations SET request_count=request_count+1 "
                    "WHERE investigation_id=%s",
                    (job,),
                )
                self.meta.event(
                    conn,
                    job,
                    "provider_requested",
                    {
                        "request_id": str(request),
                        "provider_id": target_provider if mode == "live" else "mock",
                        "model_id": model,
                        "input_estimate": input_estimate,
                        "input_reserved": reserved_input,
                        "output_reserved": output_reserved,
                        "output_requested": generation_output,
                        "output_minimum": min(generation_output, 3072 if synthesis else 2000),
                        "complete_request_counted": counted,
                        "usage_kind": req_usage_kind,
                        "execution_class": self.execution.classification,
                        "credential_profile": self.execution.credential_profile
                        if target_provider == self.execution.provider_id
                        else "default",
                        "provider_scope": request_scope,
                    },
                )
            return request

    def result(
        self,
        request: UUID,
        status: str,
        *,
        usage: dict[str, int | None] | None = None,
        payload: dict[str, Any] | None = None,
        error: str | None = None,
        cost_usd: float | None = None,
        cost_source: CostSource | None = None,
        usage_kind: UsageKind | None = None,
    ) -> None:
        usage = usage or {}
        payload = payload or {}
        resolved_kind = usage_kind or usage_kind_from_usage(
            usage | ({"counted_input_tokens": payload.get("counted_input_tokens")})
        )
        raw_ticks = usage.get("cost_in_usd_ticks")
        cost_ticks = int(raw_ticks) if isinstance(raw_ticks, int) and raw_ticks >= 0 else None
        resolved_cost_source = cost_source or ("unknown" if cost_usd is None else None)
        with self.meta.connect() as conn:
            inserted = conn.execute(
                """INSERT INTO app.provider_results
                (request_id,status,error_code,input_tokens,output_tokens,thinking_tokens,
                 cached_tokens,total_tokens,usage_kind,cost_in_usd_ticks,estimated_cost_usd,
                 cost_source,safe_response)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT DO NOTHING RETURNING request_id""",
                (
                    request,
                    status,
                    error,
                    usage.get("input_tokens"),
                    usage.get("output_tokens"),
                    usage.get("thinking_tokens")
                    if usage.get("thinking_tokens") is not None
                    else usage.get("reasoning_tokens"),
                    usage.get("cached_tokens"),
                    usage.get("total_tokens"),
                    resolved_kind,
                    cost_ticks,
                    cost_usd,
                    resolved_cost_source,
                    Jsonb(sanitize(payload)),
                ),
            ).fetchone()
            if not inserted:
                return
            row = conn.execute(
                """SELECT investigation_id,provider_id,model_id
                FROM app.provider_requests WHERE request_id=%s""",
                (request,),
            ).fetchone()
            if row and row["investigation_id"]:
                job = row["investigation_id"]
                conn.execute(
                    """UPDATE app.investigations SET
                    input_tokens=CASE WHEN %s::int IS NULL
                        THEN input_tokens ELSE coalesce(input_tokens,0)+%s END,
                    output_tokens=CASE WHEN %s::int IS NULL
                        THEN output_tokens ELSE coalesce(output_tokens,0)+%s END,
                    total_tokens=CASE WHEN %s::int IS NULL
                        THEN total_tokens ELSE coalesce(total_tokens,0)+%s END
                    WHERE investigation_id=%s AND state='running'""",
                    (
                        usage.get("input_tokens"),
                        usage.get("input_tokens"),
                        usage.get("output_tokens"),
                        usage.get("output_tokens"),
                        usage.get("total_tokens"),
                        usage.get("total_tokens"),
                        job,
                    ),
                )
                self.meta.event(
                    conn,
                    job,
                    "provider_result",
                    {
                        "request_id": str(request),
                        "provider_id": row["provider_id"],
                        "model_id": row["model_id"],
                        "status": status,
                        "error_code": error,
                        "usage_kind": resolved_kind,
                        "usage": usage,
                        "estimated_cost_usd": cost_usd,
                        "cost_source": resolved_cost_source,
                    },
                )

    def verified(
        self,
        request: UUID,
        name: str,
        actions: list[str],
        *,
        provider_id: LiveProviderId = "gemini",
        model_id: str | None = None,
    ) -> None:
        target_model = model_id or self.settings.model_for_provider(provider_id)
        if provider_id == "grok":
            if name != f"xai/{target_model}" or "responses" not in actions:
                raise BudgetStop("model_verification_failed")
        elif provider_id == "groq":
            if name != f"groq/{target_model}" or "chat_completions" not in actions:
                raise BudgetStop("model_verification_failed")
        else:
            if name != "models/" + target_model or "generateContent" not in actions:
                raise BudgetStop("model_verification_failed")
        with self.meta.connect() as conn:
            conn.execute(
                """INSERT INTO app.model_verifications
                (verification_id,request_id,model_id,available_name,supported_actions)
                VALUES(%s,%s,%s,%s,%s)""",
                (uuid4(), request, target_model, name, Jsonb(actions)),
            )
