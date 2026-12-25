"""Durable queue, original drafts, append-only verification and operational trace."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from custodian.agent.credentials import credential_revision
from custodian.agent.execution import Execution
from custodian.agent.framework import policy_snapshot
from custodian.agent.prompts import VERSION
from custodian.agent.providers import PROVIDER_POLICY_VERSION, summarize_provider_accounting
from custodian.agent.tools import sanitize
from custodian.config import Settings
from custodian.db.source_reader import connect
from custodian.evidence.report import VerificationResult, verification_policy
from custodian.monitor.catalog import CATALOG
from custodian.monitor.service import safe_json

RUNNER_LOCK = 281705
QUEUE_LOCK = 281706


class InvestigationError(ValueError):
    pass


class Metadata:
    def __init__(self, settings: Settings):
        if not settings.custodian_meta_dsn:
            raise InvestigationError("metadata_unconfigured")
        self.settings = settings
        self.dsn = settings.custodian_meta_dsn.get_secret_value()

    def connect(self, *, autocommit: bool = False) -> psycopg.Connection[dict[str, Any]]:
        return psycopg.connect(
            self.dsn,
            row_factory=dict_row,
            connect_timeout=2,
            autocommit=autocommit,
            options="-c statement_timeout=2000 -c lock_timeout=500",
        )

    @staticmethod
    def event(
        conn: psycopg.Connection[dict[str, Any]], job: UUID, kind: str, payload: dict[str, Any]
    ) -> None:
        conn.execute(
            "SELECT investigation_id FROM app.investigations WHERE investigation_id=%s FOR UPDATE",
            (job,),
        )
        conn.execute(
            """INSERT INTO app.investigation_events
            (investigation_id,occurred_at,event_type,safe_payload,seq)
            SELECT %s,clock_timestamp(),%s,%s,coalesce(max(seq),0)+1
            FROM app.investigation_events WHERE investigation_id=%s""",
            (job, kind, Jsonb(sanitize(safe_json(payload))), job),
        )

    def trace(self, job: UUID, kind: str, payload: dict[str, Any]) -> None:
        with self.connect() as conn:
            self.event(conn, job, kind, payload)

    def foreign_evidence(self, job: UUID, references: set[UUID]) -> set[UUID]:
        # Classification only. Never return another investigation's facts or owner ID.
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT evidence_id FROM app.evidence WHERE evidence_id=ANY(%s) "
                "AND investigation_id<>%s LIMIT 168",
                (list(references), job),
            ).fetchall()
        return {row["evidence_id"] for row in rows}

    @contextmanager
    def runner_lock(self) -> Iterator[bool]:
        # No long transaction around the provider. Lock is released on process/connection death.
        with self.connect(autocommit=True) as conn:
            result = conn.execute(
                "SELECT pg_try_advisory_lock(%s) AS acquired", (RUNNER_LOCK,)
            ).fetchone()
            acquired = bool(result and result["acquired"])
            try:
                yield acquired
            finally:
                if acquired:
                    conn.execute("SELECT pg_advisory_unlock(%s)", (RUNNER_LOCK,))

    def enqueue(self, incident: UUID, key: UUID, *, execution: Execution | None = None) -> UUID:
        execution = execution or Execution.resolve(self)
        execution.authorize(self)
        now = datetime.now(UTC)
        with self.connect() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (QUEUE_LOCK,))
            existing = conn.execute(
                ("SELECT * FROM app.investigations WHERE idempotency_key=%s"),
                (key,),
            ).fetchone()
            if existing:
                if existing["incident_id"] != incident:
                    raise InvestigationError("idempotency_conflict")
                if not execution.matches(existing):
                    raise InvestigationError("execution_scope_mismatch")
                return UUID(str(existing["investigation_id"]))
            signal = conn.execute(
                """SELECT s.* FROM app.signals s JOIN app.incidents i
                USING(signal_id) WHERE i.incident_id=%s AND s.classification='real_incident' """,
                (incident,),
            ).fetchone()
            if not signal:
                raise InvestigationError("incident_unavailable")
            prior = conn.execute(
                (
                    "SELECT * FROM app.investigations WHERE incident_id=%s ORDER "
                    "BY attempt DESC LIMIT 1"
                ),
                (incident,),
            ).fetchone()
            if prior and prior["state"] in ("queued", "running"):
                raise InvestigationError("duplicate_active")
            if prior and now - prior["queued_at"] < timedelta(minutes=1):
                raise InvestigationError("retry_throttled")
            count = conn.execute(
                "SELECT count(*) AS n FROM app.investigations WHERE state='queued'"
            ).fetchone()
            if count and count["n"] >= self.settings.job_max_queue:
                raise InvestigationError("queue_full")
            if not self.settings.logiflow_reader_dsn:
                raise InvestigationError("source_unconfigured")
            with connect(self.settings.logiflow_reader_dsn.get_secret_value()) as source:
                bounds = source.execute(
                    (
                        "SELECT min(bucket_start) AS first,"
                        "max(bucket_end) FILTER(WHERE bucket_end<=%s) AS last,\n"
                        "max(finished_at) AS latest, "
                        "bool_or(pipeline_run_id=%s AND bucket_start=%s AND bucket_end=%s) "
                        "AS signal_present FROM "
                        "observe.pipeline_runs WHERE run_id=%s AND finished_at<=%s"
                    ),
                    (
                        now,
                        signal["metric_source_ids"]["pipeline_run_id"],
                        signal["window_start"],
                        signal["window_end"],
                        signal["source_run_id"],
                        now,
                    ),
                ).fetchone()
                if not bounds or not bounds["latest"] or not bounds["last"]:
                    raise InvestigationError("source_unavailable")
                if (
                    bounds["first"] > signal["window_start"]
                    or bounds["last"] < signal["window_end"]
                    or not bounds["signal_present"]
                ):
                    raise InvestigationError("expired_source_observation")
                components = source.execute(
                    "SELECT component_id,domain,display_name FROM "
                    "observe.components WHERE active ORDER BY component_id LIMIT "
                    "30"
                ).fetchall()
                recorded = source.execute(
                    (
                        "SELECT DISTINCT component_id FROM observe.pipeline_runs "
                        "WHERE run_id=%s AND finished_at<=%s LIMIT 30"
                    ),
                    (signal["source_run_id"], now),
                ).fetchall()
            # Explicit field allowlist: no basis/debug/control/ground-truth text reaches the model.
            selected = {
                name: signal[name].isoformat()
                if isinstance(signal[name], datetime)
                else signal[name]
                for name in (
                    "signal_id",
                    "component_id",
                    "metric_name",
                    "window_start",
                    "window_end",
                    "observed",
                    "baseline",
                    "severity",
                    "metric_source_ids",
                )
            }
            context = safe_json(
                {
                    "signal": selected,
                    "components": components,
                    "metric_catalog": CATALOG,
                    "recorded_pipeline_components": recorded,
                    "allowed_start": max(
                        bounds["first"], signal["window_start"] - timedelta(minutes=6)
                    ).isoformat(),
                    "allowed_end": signal["window_end"].isoformat(),
                    "cutoff_at": now.isoformat(),
                    "synthetic": True,
                    "investigation_policy": policy_snapshot(),
                    "verification_policy": verification_policy(),
                }
            )
            from custodian.agent.diagnostic import policy as diagnostic_policy

            context["diagnostic_thresholds"] = safe_json(signal["basis"].get("config", {}))
            context["diagnostic_baseline"] = safe_json(signal["basis"].get("baseline"))
            context["diagnostic_policy"] = diagnostic_policy()
            job = uuid4()
            live_provider = (
                execution.provider_id if self.settings.provider_mode == "live" else "mock"
            )
            live_model = (
                self.settings.model_for_provider(execution.provider_id)
                if self.settings.provider_mode == "live"
                else "mock-scripted-v1"
            )
            fallback_enabled = bool(
                execution.fallback_enabled and execution.fallback_provider is not None
            )
            fallback_provider = execution.fallback_provider if fallback_enabled else None
            conn.execute(
                """INSERT INTO app.investigations
                (investigation_id,incident_id,attempt,state,queued_at,cutoff_at,model_id,
                 prompt_version,config_hash,provider_mode,request_count,tool_count,context,
                 request_limit,tool_limit,timeout_seconds,idempotency_key,execution_class,
                 credential_profile,provider_scope,credential_revision,
                 provider_timeout_seconds,budget_policy_version,
                 requested_provider,actual_provider,actual_model_id,
                 fallback_enabled,fallback_provider,provider_transitions,provider_policy_version)
                VALUES(%s,%s,%s,'queued',%s,%s,%s,%s,%s,%s,0,0,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                       %s,%s,%s,%s,%s,'[]'::jsonb,%s)""",
                (
                    job,
                    incident,
                    prior["attempt"] + 1 if prior else 1,
                    now,
                    now,
                    live_model,
                    VERSION,
                    self.settings.config_hash(),
                    self.settings.provider_mode,
                    Jsonb(context),
                    self.settings.job_max_requests,
                    self.settings.job_max_tools,
                    self.settings.job_timeout_sec,
                    key,
                    execution.classification,
                    execution.credential_profile,
                    execution.provider_scope,
                    credential_revision(
                        self.settings, execution.credential_profile, execution.provider_id
                    ),
                    self.settings.provider_request_timeout_sec,
                    "investigation-budget-v2",
                    live_provider,
                    live_provider,
                    live_model,
                    fallback_enabled,
                    fallback_provider,
                    PROVIDER_POLICY_VERSION,
                ),
            )
            self.event(
                conn,
                job,
                "queued",
                {
                    "incident_id": incident,
                    "requested_provider": live_provider,
                    "model_id": live_model,
                    "fallback_enabled": fallback_enabled,
                    "fallback_provider": fallback_provider,
                    "provider_policy_version": PROVIDER_POLICY_VERSION,
                    "execution_class": execution.classification,
                    "credential_profile": execution.credential_profile,
                    "provider_scope": execution.provider_scope,
                },
            )
            return job

    def recover(self) -> None:
        # Caller holds RUNNER_LOCK. An extant worker cannot be interrupted by another process.
        with self.connect() as conn:
            jobs = conn.execute(
                "SELECT investigation_id FROM app.investigations WHERE state='running' FOR UPDATE"
            ).fetchall()
            for job in jobs:
                self._finish(
                    conn, job["investigation_id"], "interrupted", "service_restart", None, []
                )

    def claim(
        self, job: UUID | None = None, *, execution: Execution | None = None
    ) -> dict[str, Any] | None:
        execution = execution or Execution.resolve(self)
        execution.authorize(self)
        with self.connect() as conn:
            selected = conn.execute(
                """SELECT * FROM app.investigations
                WHERE state='queued' AND (%s::uuid IS NULL OR investigation_id=%s)
                AND execution_class=%s AND credential_profile=%s AND provider_scope=%s
                ORDER BY queued_at,investigation_id LIMIT 1 FOR UPDATE""",
                (
                    job,
                    job,
                    execution.classification,
                    execution.credential_profile,
                    execution.provider_scope,
                ),
            ).fetchone()
            if not selected:
                return None
            job = selected["investigation_id"]
            if selected["cancel_requested"] or datetime.now(UTC) - selected[
                "cutoff_at"
            ] > timedelta(seconds=60):
                self._finish(
                    conn,
                    job,
                    "inconclusive",
                    "cancelled" if selected["cancel_requested"] else "expired_cutoff",
                    None,
                    [],
                )
                return None
            row = conn.execute(
                """UPDATE app.investigations SET state='running',start_at=statement_timestamp(),
                deadline_at=statement_timestamp()+timeout_seconds*interval '1 second'
                WHERE investigation_id=%s RETURNING *""",
                (job,),
            ).fetchone()
            conn.execute(
                (
                    "UPDATE app.incidents SET "
                    "state='investigating',updated_at=clock_timestamp() WHERE "
                    "incident_id=%s"
                ),
                (selected["incident_id"],),
            )
            self.event(
                conn,
                job,
                "started",
                {
                    "prompt_version": selected["prompt_version"],
                    "provider_mode": selected["provider_mode"],
                },
            )
            return row

    def status(self, job: UUID) -> dict[str, Any]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM app.investigations WHERE investigation_id=%s", (job,)
            ).fetchone()
            if not row:
                raise InvestigationError("unknown_investigation")
            return row

    def cancel(self, job: UUID) -> None:
        with self.connect() as conn:
            changed = conn.execute(
                (
                    "UPDATE app.investigations SET cancel_requested=true WHERE "
                    "investigation_id=%s AND state IN ('queued','running') "
                    "RETURNING investigation_id"
                ),
                (job,),
            ).fetchone()
            if changed:
                self.event(conn, job, "cancel_requested", {})

    def record_provider_transition(self, job: UUID, transition: dict[str, Any]) -> None:
        """Persist at most one bounded provider transition while the job is running."""
        safe_transition = sanitize(safe_json(transition))
        with self.connect() as conn:
            row = conn.execute(
                "SELECT state,provider_transitions FROM app.investigations "
                "WHERE investigation_id=%s FOR UPDATE",
                (job,),
            ).fetchone()
            if not row or row["state"] != "running":
                return
            existing = list(row["provider_transitions"] or [])
            if existing:
                raise InvestigationError("provider_transition_limit_exceeded")
            updated = [*existing, safe_transition]
            conn.execute(
                """UPDATE app.investigations
                SET actual_provider=%s, actual_model_id=%s, provider_transitions=%s
                WHERE investigation_id=%s""",
                (
                    safe_transition["to_provider"],
                    safe_transition["to_model"],
                    Jsonb(updated),
                    job,
                ),
            )
            self.event(conn, job, "provider_transition", safe_transition)

    def _finish(
        self,
        conn: psycopg.Connection[dict[str, Any]],
        job: UUID,
        state: str,
        code: str,
        draft: dict[str, Any] | None,
        claims: list[dict[str, Any]],
        verification: VerificationResult | None = None,
    ) -> None:
        from custodian.agent.contracts import inconclusive

        row = conn.execute(
            "SELECT * FROM app.investigations WHERE investigation_id=%s FOR UPDATE", (job,)
        ).fetchone()
        if not row or row["state"] not in ("queued", "running"):
            return
        if row["context"].get("origin") == "imported_snapshot":
            from custodian.db.imported import finish_imported

            finish_imported(conn, row, state, code, draft)
            return
        result = draft or inconclusive(code).model_dump(mode="json")
        conn.execute(
            """INSERT INTO app.investigation_drafts
            (investigation_id,schema_version,technical_status,draft,claim_refs)
            VALUES(%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
            (job, result.get("schema_version", "draft-1"), code, Jsonb(result), Jsonb(claims)),
        )
        if verification is not None:
            if row["cancel_requested"]:
                state, code, verification = "interrupted", "cancelled", None
            else:
                self._insert_verification(conn, job, verification)
        conn.execute(
            """UPDATE app.investigations SET state=%s,termination_code=%s,end_at=clock_timestamp(),
            wall_ms=CASE WHEN start_at IS NULL THEN 0 ELSE
            greatest(0,extract(epoch FROM clock_timestamp()-start_at)*1000)::int END
            WHERE investigation_id=%s""",
            (state, code, job),
        )
        conn.execute(
            "UPDATE app.incidents SET state=%s,updated_at=clock_timestamp() WHERE incident_id=%s",
            (
                "resolved_diagnosis"
                if state == "diagnosed"
                else "interrupted"
                if state in ("interrupted", "failed")
                else "inconclusive",
                row["incident_id"],
            ),
        )
        self.event(
            conn,
            job,
            "terminal",
            {
                "state": state,
                "technical_status": code,
                "verification_state": "evaluated" if verification is not None else "unverified",
            },
        )
        conn.execute(
            (
                "INSERT INTO "
                "app.audit_events(occurred_at,action,actor_type,investigation_id,target,outcome,details)"
                "\n"
                "            "
                "VALUES(clock_timestamp(),'investigation_terminal','system',%s,%s,%s,%s)"
            ),
            (job, str(job), state, Jsonb({"termination_code": code})),
        )

    def finish(
        self,
        job: UUID,
        state: str,
        code: str,
        draft: dict[str, Any] | None = None,
        claims: list[dict[str, Any]] | None = None,
        *,
        cancelled: Callable[[], bool] | None = None,
    ) -> None:
        from custodian.agent.contracts import Draft, inconclusive
        from custodian.evidence.ledger import load_snapshot
        from custodian.evidence.report import VerificationExpired, verify_draft

        current = self.status(job)
        if current["context"].get("origin") == "imported_snapshot":
            from custodian.db.imported import finish_imported

            with self.connect() as conn:
                imported = conn.execute(
                    "SELECT * FROM app.investigations WHERE investigation_id=%s FOR UPDATE", (job,)
                ).fetchone()
                if imported and imported["state"] in ("queued", "running"):
                    finish_imported(conn, imported, state, code, draft, cancelled=cancelled)
            return
        policy = current["context"].get("verification_policy")
        verification = None
        if (
            policy is not None
            and current["state"] in ("queued", "running")
            and state not in ("interrupted", "failed")
        ):
            self.store_draft(
                job, code, draft or inconclusive(code).model_dump(mode="json"), claims or []
            )
            try:
                with self.connect() as conn:
                    snapshot = load_snapshot(job, conn)
                original = snapshot.data["draft"]["draft"]
                original_deadline = current.get("deadline_at")
                verification = verify_draft(
                    Draft.model_validate(original),
                    snapshot,
                    deadline_at=original_deadline - timedelta(seconds=5)
                    if original_deadline is not None
                    else None,
                    cancelled=cancelled,
                )
                state = (
                    "diagnosed" if verification.report.outcome == "diagnosed" else "inconclusive"
                )
                if state == "diagnosed":
                    code = "evidence_verified"
                elif code in {"draft_validated", "draft_complete"}:
                    code = "verification_inconclusive"
            except VerificationExpired:
                state = "inconclusive"
                if code in {"draft_validated", "draft_complete"}:
                    code = "verification_deadline_or_cancelled"
            except Exception:
                state, code = "failed", "verification_failed"
        with self.connect() as conn:
            self._finish(conn, job, state, code, draft, claims or [], verification)

    def store_draft(
        self, job: UUID, code: str, draft: dict[str, Any], claims: list[dict[str, Any]]
    ) -> None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT state FROM app.investigations WHERE investigation_id=%s FOR UPDATE", (job,)
            ).fetchone()
            if not row or row["state"] not in ("queued", "running"):
                return
            conn.execute(
                """INSERT INTO app.investigation_drafts
                (investigation_id,schema_version,technical_status,draft,claim_refs)
                VALUES(%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                (job, draft["schema_version"], code, Jsonb(draft), Jsonb(claims)),
            )

    def record_model_diagnostic(
        self,
        job: UUID,
        request: UUID,
        raw: str,
        catalog: list[dict[str, Any]],
        draft: dict[str, Any] | None,
        errors: list[dict[str, Any]],
        bindings: dict[str, dict[str, Any]] | None = None,
    ) -> None:
        """Preserve model output and translation in the existing append-only audit ledger."""
        import hashlib
        import json

        from custodian.agent.diagnostic import policy as diagnostic_policy
        from custodian.agent.tools import canonical
        from custodian.logging_utils import redact_text
        from custodian.security import mask

        def redact_keys(value: Any) -> Any:
            if isinstance(value, dict):
                return {redact_text(key): redact_keys(item) for key, item in value.items()}
            if isinstance(value, list):
                return [redact_keys(item) for item in value]
            return value

        try:
            if len(raw.encode()) > 24000:
                raise ValueError("diagnostic_output_size")
            parsed = json.loads(raw)
            original = redact_keys(mask(parsed))
            # Validate finite JSON before choosing a representation for persistence.
            safe_text = canonical(original)
            verbatim = original == parsed and redact_text(raw) == raw
            model_text = raw if verbatim else safe_text
        except (ValueError, TypeError, RecursionError):
            original = {"invalid_json_sha256": hashlib.sha256(raw.encode()).hexdigest()}
            model_text, verbatim = None, False
        details = {
            "investigation_id": str(job),
            "request_id": str(request),
            "policy": diagnostic_policy(),
            "model_output": original,
            "model_text": model_text,
            "model_text_is_verbatim": verbatim,
            "original_text_sha256": hashlib.sha256(raw.encode()).hexdigest(),
            "sanitization": "recursive_secret_and_pii_mask_v1",
            "catalog": catalog,
            "observation_bindings": bindings or {},
            "translated_draft": draft,
            "errors": errors,
        }
        details = mask(details)
        details["translated_draft_sha256"] = hashlib.sha256(
            canonical(details["translated_draft"]).encode()
        ).hexdigest()
        details["provenance_sha256"] = hashlib.sha256(canonical(details).encode()).hexdigest()
        if len(canonical(details).encode()) > 250000:
            raise InvestigationError("diagnostic_provenance_size")
        with self.connect() as conn:
            owner = conn.execute(
                "SELECT q.request_id,j.state,j.context FROM app.provider_requests q "
                "JOIN app.investigations j USING(investigation_id) "
                "WHERE q.request_id=%s AND q.investigation_id=%s FOR UPDATE OF j",
                (request, job),
            ).fetchone()
            if not owner or owner["state"] != "running":
                raise InvestigationError("diagnostic_request_scope")
            if owner["context"].get("diagnostic_policy") != details["policy"]:
                raise InvestigationError("diagnostic_policy_changed")
            prior = conn.execute(
                "SELECT details FROM app.audit_events WHERE investigation_id=%s "
                "AND action='model_diagnostic' AND target=%s",
                (job, str(request)),
            ).fetchone()
            if prior:
                if prior["details"] != details:
                    raise InvestigationError("diagnostic_record_immutable")
                return
            allowed = conn.execute(
                "SELECT evidence_id,call_id FROM app.evidence WHERE investigation_id=%s", (job,)
            ).fetchall()
            pairs = {(str(row["evidence_id"]), str(row["call_id"])) for row in allowed}
            if any((row["evidence_id"], row["capture"]) not in pairs for row in catalog):
                raise InvestigationError("diagnostic_evidence_scope")
            conn.execute(
                """INSERT INTO app.audit_events
                (occurred_at,action,actor_type,investigation_id,target,outcome,details)
                VALUES(clock_timestamp(),'model_diagnostic','agent',%s,%s,%s,%s)""",
                (job, str(request), "rejected" if errors else "translated", Jsonb(details)),
            )

    @staticmethod
    def _insert_verification(
        conn: psycopg.Connection[dict[str, Any]], job: UUID, verification: VerificationResult
    ) -> str:
        from custodian.evidence.ledger import digest

        value = verification.data
        identifier = uuid4()
        row = conn.execute(
            """INSERT INTO app.verification_results
            (verification_id,investigation_id,schema_version,policy_version,policy_sha256,
             snapshot_sha256,result_sha256,result) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT DO NOTHING RETURNING verification_id""",
            (
                identifier,
                job,
                value["schema_version"],
                value["policy"]["version"],
                value["policy_sha256"],
                value["snapshot_sha256"],
                digest(value),
                Jsonb(value),
            ),
        ).fetchone()
        if row:
            return str(row["verification_id"])
        existing = conn.execute(
            """SELECT verification_id FROM app.verification_results
            WHERE investigation_id=%s AND policy_sha256=%s AND snapshot_sha256=%s""",
            (job, value["policy_sha256"], value["snapshot_sha256"]),
        ).fetchone()
        assert existing
        return str(existing["verification_id"])

    def reverify(self, job: UUID) -> str:
        """Explicit offline append over retained terminal evidence, without rerunning a job."""
        from custodian.agent.contracts import Draft
        from custodian.evidence.ledger import load_snapshot
        from custodian.evidence.report import verification_policy as current_verification_policy
        from custodian.evidence.report import verify_draft

        with self.connect() as conn:
            row = conn.execute(
                "SELECT state FROM app.investigations WHERE investigation_id=%s FOR UPDATE", (job,)
            ).fetchone()
            if not row or row["state"] in ("queued", "running"):
                raise InvestigationError("terminal_investigation_required")
            existing = conn.execute(
                """SELECT verification_id FROM app.verification_results
                WHERE investigation_id=%s AND policy_sha256=%s ORDER BY created_at DESC LIMIT 1""",
                (job, current_verification_policy()["sha256"]),
            ).fetchone()
            if existing:
                return str(existing["verification_id"])
            snapshot = load_snapshot(job, conn)
            if snapshot.data["draft"] is None:
                raise InvestigationError("original_draft_required")
            result = verify_draft(
                Draft.model_validate(snapshot.data["draft"]["draft"]), snapshot, retrospective=True
            )
            return self._insert_verification(conn, job, result)

    def export(self, job: UUID) -> dict[str, Any]:
        from custodian.evidence.ledger import digest

        with self.connect() as conn:
            conn.read_only = True
            conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
            job_status = conn.execute(
                "SELECT * FROM app.investigations WHERE investigation_id=%s", (job,)
            ).fetchone()
            if job_status and job_status["context"].get("origin") == "imported_snapshot":
                raise InvestigationError("imported_origin_requires_scoped_export")
            if not job_status:
                raise InvestigationError("unknown_investigation")
            job_status.pop("credential_revision", None)
            result = {"investigation": safe_json(job_status)}
            # Fixed tables only; provider raw text/thoughts/signatures are deliberately not stored.
            for name, query in {
                "draft": "SELECT * FROM app.investigation_drafts WHERE investigation_id=%s",
                "verification": (
                    "SELECT * FROM app.verification_results WHERE investigation_id=%s "
                    "ORDER BY created_at,verification_id"
                ),
                ("trace"): (
                    "SELECT * FROM app.investigation_events WHERE investigation_id=%s ORDER BY seq"
                ),
                "tools": "SELECT * FROM app.tool_calls WHERE investigation_id=%s ORDER BY seq",
                ("evidence"): (
                    "SELECT * FROM app.evidence WHERE investigation_id=%s ORDER "
                    "BY retrieved_at,evidence_id"
                ),
                "provider": """SELECT q.*,r.status,r.error_code,r.input_tokens,r.output_tokens,
                    r.thinking_tokens,r.cached_tokens,r.total_tokens,
                    coalesce(r.usage_kind,q.usage_kind) AS usage_kind,
                    r.cost_in_usd_ticks,r.estimated_cost_usd,r.cost_source,
                    r.safe_response FROM app.provider_requests q
                    LEFT JOIN app.provider_results r USING(request_id) WHERE investigation_id=%s
                    ORDER BY requested_at""",
            }.items():
                result[name] = safe_json(conn.execute(query, (job,)).fetchall())
        result["provider_accounting"] = safe_json(
            {
                "requested_provider": job_status.get("requested_provider"),
                "actual_provider": job_status.get("actual_provider"),
                "actual_model_id": job_status.get("actual_model_id"),
                "fallback_enabled": job_status.get("fallback_enabled"),
                "fallback_provider": job_status.get("fallback_provider"),
                "provider_transitions": job_status.get("provider_transitions"),
                "provider_policy_version": job_status.get("provider_policy_version"),
                "usage_by_provider": summarize_provider_accounting(result["provider"]),
            }
        )
        for record in result["verification"]:
            if (
                record["investigation_id"] != str(job)
                or digest(record["result"]) != record["result_sha256"]
            ):
                raise InvestigationError("verification_integrity")
        with self.connect() as conn:
            conn.read_only = True
            diagnostics = safe_json(
                conn.execute(
                    """SELECT audit_id,occurred_at,target,outcome,details FROM app.audit_events
                WHERE investigation_id=%s AND action='model_diagnostic' ORDER BY audit_id""",
                    (job,),
                ).fetchall()
            )
        if diagnostics:
            for row in diagnostics:
                details = row["details"]
                body = {key: value for key, value in details.items() if key != "provenance_sha256"}
                if digest(body) != details["provenance_sha256"]:
                    raise InvestigationError("diagnostic_provenance_integrity")
                if digest(details["translated_draft"]) != details["translated_draft_sha256"]:
                    raise InvestigationError("diagnostic_translation_integrity")
            result["model_diagnostics"] = diagnostics
        return result
