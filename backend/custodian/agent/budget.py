"""Separate production allowance from shared, durable provider capacity."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from psycopg.types.json import Jsonb

from custodian.agent.execution import Execution
from custodian.agent.tools import sanitize
from custodian.config import Settings
from custodian.db.metadata import Metadata

QUOTA_LOCK = 281707
PACIFIC = ZoneInfo("America/Los_Angeles")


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

    def _capacity(self, conn: Any) -> dict[str, Any]:
        policy = conn.execute(
            """SELECT * FROM app.provider_quota_policies
            WHERE project_scope=%s AND model_id=%s
            ORDER BY recorded_at DESC,policy_id DESC LIMIT 1""",
            (self.execution.provider_scope, self.settings.gemini_model),
        ).fetchone()
        metadata_counted = policy["metadata_counts_toward_quota"] if policy else True
        day_start = datetime.now(PACIFIC).replace(hour=0, minute=0, second=0, microsecond=0)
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
            extract(epoch FROM (
                min(q.requested_at) FILTER(
                    WHERE q.requested_at>clock_timestamp()-interval '60 seconds')
                +interval '60 seconds'-clock_timestamp()
            ))::double precision AS rolling_retry_after_sec,
            coalesce(sum(CASE WHEN q.operation='count_tokens'
                AND r.safe_response->>'counted_input_tokens' IS NOT NULL
                THEN (ceil((r.safe_response->>'counted_input_tokens')::numeric*1.1)+512)::int
                ELSE coalesce(r.input_tokens,q.input_reserved) END)
                FILTER(WHERE q.requested_at>clock_timestamp()-interval '60 seconds'),0) AS tpm
            FROM app.provider_requests q LEFT JOIN app.provider_results r USING(request_id)
            WHERE q.provider_mode='live' AND
            (%(scope)s='legacy-unverified'
             OR q.provider_scope IN (%(scope)s,'legacy-unverified'))""",
            {
                "day_start": day_start,
                "snapshot_at": policy["observed_at"] if policy else datetime.now(UTC),
                "metadata_counted": metadata_counted,
                "scope": self.execution.provider_scope,
            },
        ).fetchone()
        production = conn.execute(
            """SELECT count(*) AS spent FROM app.provider_requests
            WHERE provider_mode='live' AND execution_class IN ('production','legacy_shared')
            AND requested_at>=%s""",
            (day_start,),
        ).fetchone()
        assert usage and production
        fresh = bool(
            policy
            and policy["observed_at"].astimezone(PACIFIC).date() == datetime.now(PACIFIC).date()
        )
        measured = policy["observed_daily_used"] + usage["since_snapshot"] if fresh else 0
        provider_used = max(usage["quota_spent"], measured)
        provider_cap = policy["rpd"] if policy else 12
        reserve = max(0, self.settings.gemini_demo_reserve - usage["demo_spent"])
        provider_available = max(
            0,
            provider_cap
            - provider_used
            - (0 if self.execution.classification == "protected_demo" else reserve),
        )
        production_available = max(
            0,
            self.settings.gemini_daily_cap
            - self.settings.gemini_demo_reserve
            - production["spent"],
        )
        available = provider_available
        if self.execution.classification == "production":
            available = min(available, production_available)
        elif self.execution.classification == "owner_development" and not fresh:
            available = 0
        return dict(usage) | {
            "execution_class": self.execution.classification,
            "credential_profile": self.execution.credential_profile,
            "provider_scope": self.execution.provider_scope,
            "daily_cap": self.settings.gemini_daily_cap,
            "production_daily_cap": self.settings.gemini_daily_cap,
            "owner_application_daily_cap": None,
            "production_spent": production["spent"],
            "production_available": production_available,
            "provider_daily_cap": provider_cap,
            "provider_daily_used": provider_used,
            "provider_available": provider_available,
            "reserve": reserve,
            "available": available,
            "quota_verified": bool(policy),
            "capacity_snapshot_current": fresh,
            "quota_day": "America/Los_Angeles",
            "rpm_cap": min(self.settings.gemini_rpm_cap, policy["rpm"])
            if policy
            else self.settings.gemini_rpm_cap,
            "tpm_cap": min(self.settings.gemini_tpm_cap, policy["tpm"])
            if policy
            else self.settings.gemini_tpm_cap,
            "metadata_counts_toward_quota": metadata_counted,
        }

    def summary(self) -> dict[str, Any]:
        self.execution.authorize(self.meta)
        with self.meta.connect() as conn:
            return self._capacity(conn)

    def reserve(
        self,
        job: UUID | None,
        input_estimate: int,
        *,
        operation: str = "generate",
        purpose: str = "investigation",
        counted: bool = False,
        synthesis: bool = False,
    ) -> UUID:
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
        reserved_input = (
            input_estimate
            if counted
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
                if row["cancel_requested"]:
                    raise BudgetStop("cancelled")
                if datetime.now(UTC) >= row["deadline_at"]:
                    raise BudgetStop("deadline")
                if row["request_count"] >= row["request_limit"]:
                    raise BudgetStop("request_budget")
            mode = row["provider_mode"] if row else self.settings.provider_mode
            model = row["model_id"] if row else self.settings.gemini_model
            if mode == "live":
                if model != "gemini-helium":
                    raise BudgetStop("unapproved_model")
                if operation == "generate":
                    verified = conn.execute(
                        """SELECT 1 FROM app.model_verifications v
                        JOIN app.provider_requests q USING(request_id)
                        WHERE v.model_id=%s AND v.available_name=%s
                        AND q.credential_profile=%s
                        AND q.provider_scope IN (%s,'legacy-unverified')
                        AND v.verified_at>clock_timestamp()-interval '24 hours' LIMIT 1""",
                        (
                            model,
                            "models/" + model,
                            self.execution.credential_profile,
                            self.execution.provider_scope,
                        ),
                    ).fetchone()
                    if not verified:
                        raise BudgetStop("model_not_verified")
                capacity = self._capacity(conn)
                if (
                    self.execution.classification == "production"
                    and capacity["production_available"] <= 0
                ):
                    raise BudgetStop("daily_quota_reserve")
                if (
                    self.execution.classification == "owner_development"
                    and not capacity["capacity_snapshot_current"]
                ):
                    raise BudgetStop("provider_capacity_unverified")
                quota_counted = (
                    operation != "model_lookup" or capacity["metadata_counts_toward_quota"]
                )
                if quota_counted and capacity["provider_available"] <= 0:
                    raise BudgetStop("provider_daily_reserve")
                if capacity["rpm"] >= capacity["rpm_cap"]:
                    raise BudgetStop(
                        "rpm_budget", retry_after_sec=capacity["rolling_retry_after_sec"]
                    )
                if capacity["tpm"] + reserved_input > capacity["tpm_cap"]:
                    raise BudgetStop(
                        "tpm_budget",
                        retry_after_sec=capacity["rolling_retry_after_sec"]
                        if reserved_input <= capacity["tpm_cap"]
                        else None,
                    )
            request = uuid4()
            conn.execute(
                """INSERT INTO app.provider_requests
                (request_id,investigation_id,model_id,operation,input_reserved,output_reserved,
                 purpose,provider_mode,execution_class,credential_profile,provider_scope)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    request,
                    job,
                    model,
                    operation,
                    reserved_input,
                    output_reserved,
                    purpose,
                    mode,
                    self.execution.classification,
                    self.execution.credential_profile,
                    self.execution.provider_scope,
                ),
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
                        "input_estimate": input_estimate,
                        "input_reserved": reserved_input,
                        "output_reserved": output_reserved,
                        "complete_request_counted": counted,
                        "execution_class": self.execution.classification,
                        "credential_profile": self.execution.credential_profile,
                        "provider_scope": self.execution.provider_scope,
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
    ) -> None:
        usage = usage or {}
        with self.meta.connect() as conn:
            inserted = conn.execute(
                (
                    "INSERT INTO app.provider_results\n"
                    "                "
                    "(request_id,status,error_code,input_tokens,output_tokens,thinking_tokens,total_tokens,safe_response)"
                    "\n"
                    "                VALUES(%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT "
                    "DO NOTHING RETURNING request_id"
                ),
                (
                    request,
                    status,
                    error,
                    usage.get("input_tokens"),
                    usage.get("output_tokens"),
                    usage.get("thinking_tokens"),
                    usage.get("total_tokens"),
                    Jsonb(sanitize(payload or {})),
                ),
            ).fetchone()
            if not inserted:
                return
            row = conn.execute(
                "SELECT investigation_id FROM app.provider_requests WHERE request_id=%s", (request,)
            ).fetchone()
            if row and row["investigation_id"]:
                job = row["investigation_id"]
                conn.execute(
                    (
                        "UPDATE app.investigations SET\n"
                        "                    input_tokens=CASE WHEN %s::int IS NULL "
                        "THEN input_tokens ELSE coalesce(input_tokens,0)+%s END,\n"
                        "                    output_tokens=CASE WHEN %s::int IS NULL "
                        "THEN output_tokens ELSE coalesce(output_tokens,0)+%s END,\n"
                        "                    total_tokens=CASE WHEN %s::int IS NULL "
                        "THEN total_tokens ELSE coalesce(total_tokens,0)+%s END\n"
                        "                    WHERE investigation_id=%s AND "
                        "state='running' "
                    ),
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
                        "status": status,
                        "error_code": error,
                        "usage": usage,
                    },
                )

    def verified(self, request: UUID, name: str, actions: list[str]) -> None:
        if name != "models/" + self.settings.gemini_model or "generateContent" not in actions:
            raise BudgetStop("model_verification_failed")
        with self.meta.connect() as conn:
            conn.execute(
                """INSERT INTO app.model_verifications
                (verification_id,request_id,model_id,available_name,supported_actions)
                VALUES(%s,%s,%s,%s,%s)""",
                (uuid4(), request, self.settings.gemini_model, name, Jsonb(actions)),
            )
