"""Imported origins on the shared investigation lifecycle, budget ledger and runner."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from psycopg.types.json import Jsonb
from pydantic import ValidationError

from custodian.agent.credentials import credential_revision
from custodian.agent.execution import Execution
from custodian.agent.imported import SnapshotQuery, SnapshotSource
from custodian.agent.imported_diagnostic import VERSION as DIAGNOSTIC_VERSION
from custodian.agent.imported_diagnostic import SnapshotProposal
from custodian.agent.imported_verifier import VERSION, SnapshotDiagnosis, policy, verify
from custodian.agent.providers import PROVIDER_POLICY_VERSION
from custodian.agent.tools import canonical
from custodian.config import Settings
from custodian.db.metadata import QUEUE_LOCK, InvestigationError, Metadata
from custodian.evidence.ledger import digest
from custodian.logging_utils import redact_text
from custodian.monitor.service import safe_json
from custodian.security import mask

OWNER_QUALIFICATION_CHECKPOINT = "phase-09d-final-development-1"
OWNER_QUALIFICATION_LIMIT = 20
RECOVERY_QUALIFICATION_CHECKPOINT = "level2-phase05d-development-1"
RECOVERY_QUALIFICATION_LIMIT = 2
INDEPENDENT_EVALUATION_CHECKPOINT = "level1-independent-evaluation-1"
INDEPENDENT_EVALUATION_LIMIT = 14
QUALIFICATION_CHECKPOINTS = (
    "phase-09d-live-qualification-1",
    OWNER_QUALIFICATION_CHECKPOINT,
    RECOVERY_QUALIFICATION_CHECKPOINT,
    INDEPENDENT_EVALUATION_CHECKPOINT,
)
PUBLIC_DAILY_JOB_LIMIT = 6
CAPTURE_STORAGE_LIMIT = 32 * 1024**2
CAPTURE_STORAGE_RESERVE = 8 * 1024**2


def capture_storage_bytes(conn: Any) -> int:
    row = conn.execute(
        "SELECT sum(pg_total_relation_size(t::regclass)) AS bytes FROM unnest(ARRAY["
        "'app.imported_investigations','app.imported_tool_calls','app.imported_results',"
        "'app.recommendation_attempts','app.recommendations','app.remediation_assessments',"
        "'app.approval_packages','app.approval_decisions']) t"
    ).fetchone()
    assert row is not None
    return int(row["bytes"])


class ImportedStore:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.meta = Metadata(settings)

    def enqueue(
        self,
        session: UUID,
        bundle: dict[str, Any],
        key: UUID,
        *,
        kind: str,
        execution: Execution | None = None,
        owner_qualification: bool = False,
        independent_evaluation: bool = False,
        recovery_qualification: bool = False,
    ) -> UUID:
        execution = execution or Execution.resolve(
            self.meta,
            provider_id=self.settings.default_provider,
            fallback_enabled=self.settings.provider_fallback_enabled,
            fallback_provider=self.settings.provider_fallback_provider,
        )
        execution.authorize(self.meta)
        if sum((owner_qualification, independent_evaluation, recovery_qualification)) > 1:
            raise InvestigationError("qualification_mode_conflict")
        qualified = owner_qualification or independent_evaluation or recovery_qualification
        if qualified and execution.classification != "owner_development":
            raise InvestigationError("owner_qualification_requires_owner_development")
        if execution.provider_id == "grok" or execution.fallback_provider == "grok":
            raise InvestigationError("imported_provider_not_qualified")
        SnapshotSource(bundle)
        now, job = datetime.now(UTC), uuid4()
        input_digest = digest(bundle)
        context = {
            "origin": "imported_snapshot",
            "session_id": str(session),
            "input_sha256": input_digest,
            "imported_policy": policy(),
        }
        checkpoint = (
            INDEPENDENT_EVALUATION_CHECKPOINT
            if independent_evaluation
            else OWNER_QUALIFICATION_CHECKPOINT
        )
        qualification_limit = (
            INDEPENDENT_EVALUATION_LIMIT if independent_evaluation else OWNER_QUALIFICATION_LIMIT
        )
        if recovery_qualification:
            checkpoint = RECOVERY_QUALIFICATION_CHECKPOINT
            qualification_limit = RECOVERY_QUALIFICATION_LIMIT
        if qualified:
            context["qualification_checkpoint"] = checkpoint
        live = self.settings.provider_mode == "live"
        provider = execution.provider_id if live else "mock"
        model = (
            self.settings.model_for_provider(execution.provider_id) if live else "mock-scripted-v1"
        )
        with self.meta.connect() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (QUEUE_LOCK,))
            owner = conn.execute(
                "SELECT session_id FROM app.investigation_sessions "
                "WHERE session_id=%s AND expires_at>clock_timestamp()",
                (session,),
            ).fetchone()
            if not owner:
                raise InvestigationError("session_unavailable")
            prior = conn.execute(
                "SELECT * FROM app.investigations WHERE idempotency_key=%s", (key,)
            ).fetchone()
            if prior:
                if (
                    prior["context"] != context
                    or not execution.matches(prior)
                    or prior["fallback_enabled"] != execution.fallback_enabled
                    or prior["fallback_provider"] != execution.fallback_provider
                ):
                    raise InvestigationError("idempotency_conflict")
                return UUID(str(prior["investigation_id"]))
            queued = conn.execute(
                "SELECT count(*) AS n FROM app.investigations WHERE state='queued'"
            ).fetchone()
            assert queued is not None
            if queued["n"] >= self.settings.job_max_queue:
                raise InvestigationError("queue_full")
            # A session grants admission to its own cases, never owner/profile authority.
            spent = conn.execute(
                "SELECT count(*) AS n FROM app.imported_investigations p "
                "JOIN app.investigations j USING(investigation_id) "
                "WHERE p.session_id=%s AND p.admitted_at>clock_timestamp()-interval '24 hours' "
                "AND NOT (coalesce(j.context->>'qualification_checkpoint','')=ANY(%s))",
                (session, list(QUALIFICATION_CHECKPOINTS)),
            ).fetchone()
            assert spent is not None
            if not qualified and spent["n"] >= 2:
                raise InvestigationError("session_budget")
            admissions = conn.execute(
                "SELECT count(*) FILTER (WHERE NOT (coalesce(j.context->>"
                "'qualification_checkpoint','')=ANY(%s)) "
                "AND p.admitted_at>clock_timestamp()-interval '24 hours') "
                "AS daily,count(*) FILTER (WHERE j.state IN ('queued','running')) "
                "AS pending FROM app.imported_investigations p "
                "JOIN app.investigations j USING(investigation_id)",
                (list(QUALIFICATION_CHECKPOINTS),),
            ).fetchone()
            if qualified:
                qualification_count = conn.execute(
                    "SELECT count(*) AS n FROM app.investigations "
                    "WHERE context->>'qualification_checkpoint'=%s",
                    (checkpoint,),
                ).fetchone()
                assert qualification_count is not None
                if qualification_count["n"] >= qualification_limit:
                    raise InvestigationError("owner_qualification_budget")
            storage = capture_storage_bytes(conn)
            recommendations = conn.execute(
                "SELECT count(*) AS n FROM app.recommendation_attempts "
                "WHERE state='running' AND deadline_at>clock_timestamp()"
            ).fetchone()
            assert admissions and recommendations
            if not qualified and admissions["daily"] >= PUBLIC_DAILY_JOB_LIMIT:
                raise InvestigationError("public_admission_budget")
            # Reserve space for an entire bounded case before storing its input.
            # Existing reports remain intact when admission closes.
            pending = admissions["pending"] + recommendations["n"] + 1
            if storage + pending * CAPTURE_STORAGE_RESERVE > CAPTURE_STORAGE_LIMIT:
                raise InvestigationError("imported_storage_backpressure")
            conn.execute(
                """INSERT INTO app.investigations
                (investigation_id,incident_id,attempt,state,queued_at,cutoff_at,model_id,
                 prompt_version,config_hash,provider_mode,request_count,tool_count,context,
                 request_limit,tool_limit,timeout_seconds,idempotency_key,execution_class,
                 credential_profile,provider_scope,credential_revision,
                 provider_timeout_seconds,budget_policy_version,requested_provider,actual_provider,
                 actual_model_id,fallback_enabled,fallback_provider,provider_transitions,provider_policy_version)
                VALUES(%s,NULL,1,'queued',%s,%s,%s,%s,%s,%s,0,0,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                       'investigation-budget-v2',%s,%s,%s,%s,%s,'[]'::jsonb,%s)""",
                (
                    job,
                    now,
                    now,
                    model,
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
                    provider,
                    provider,
                    model,
                    execution.fallback_enabled,
                    execution.fallback_provider,
                    PROVIDER_POLICY_VERSION,
                ),
            )
            conn.execute(
                "INSERT INTO app.imported_investigations "
                "(investigation_id,session_id,input_sha256,bundle,admission_kind) "
                "VALUES(%s,%s,%s,%s,%s)",
                (job, session, input_digest, Jsonb(bundle), kind),
            )
            Metadata.event(
                conn,
                job,
                "queued",
                {
                    "origin": "imported_snapshot",
                    "admission_kind": kind,
                    "provider_id": provider,
                    "model_id": model,
                },
            )
        return job

    def source(self, job: UUID) -> dict[str, Any]:
        with self.meta.connect() as conn:
            conn.read_only = True
            return load_input(conn, job)

    def tool(self, job: UUID, query: SnapshotQuery) -> dict[str, Any]:
        with self.meta.connect() as conn:
            state = conn.execute(
                "SELECT * FROM app.investigations WHERE investigation_id=%s FOR UPDATE", (job,)
            ).fetchone()
            if (
                not state
                or state["state"] != "running"
                or state["cancel_requested"]
                or state["deadline_at"] <= datetime.now(UTC)
            ):
                raise InvestigationError("inactive_job")
            if state["tool_count"] >= state["tool_limit"]:
                raise InvestigationError("tool_budget")
            response = SnapshotSource(load_input(conn, job)).query(query)
            conn.execute(
                "INSERT INTO app.imported_tool_calls "
                "(call_id,investigation_id,seq,arguments,response,response_sha256) "
                "VALUES(%s,%s,%s,%s,%s,%s)",
                (
                    uuid4(),
                    job,
                    state["tool_count"] + 1,
                    Jsonb(query.model_dump(mode="json")),
                    Jsonb(response),
                    digest(response),
                ),
            )
            conn.execute(
                "UPDATE app.investigations SET tool_count=tool_count+1 WHERE investigation_id=%s",
                (job,),
            )
            Metadata.event(
                conn,
                job,
                "imported_tool_result",
                {
                    "operation": query.operation,
                    "returned": response["returned"],
                    "status": response["status"],
                    "response_sha256": digest(response),
                },
            )
            return response

    def calls(self, job: UUID) -> list[dict[str, Any]]:
        with self.meta.connect() as conn:
            conn.read_only = True
            return conn.execute(
                "SELECT * FROM app.imported_tool_calls WHERE investigation_id=%s ORDER BY seq",
                (job,),
            ).fetchall()

    def model_output(self, job: UUID, request: UUID, raw: str) -> None:
        try:
            parsed = json.loads(raw) if len(raw.encode()) <= 24000 else None
        except (ValueError, RecursionError):
            parsed = None
        if isinstance(parsed, dict):
            try:
                if "claims" not in parsed and (
                    isinstance(parsed.get("cause"), str)
                    or isinstance(parsed.get("limitations"), str)
                ):
                    from custodian.agent.imported_diagnostic import SnapshotDecision

                    SnapshotDecision.model_validate(parsed)
                elif "model_contract" in parsed or "claims" not in parsed:
                    SnapshotProposal.model_validate(parsed)
                else:
                    SnapshotDiagnosis.model_validate(parsed)
            except ValidationError:
                parsed = None
        else:
            parsed = None
        projected = mask(parsed)
        text = (
            raw
            if parsed is not None and projected == parsed and redact_text(raw) == raw
            else canonical(projected)
        )
        details = {
            "public_output": projected,
            "model_text": text,
            "original_sha256": hashlib.sha256(raw.encode()).hexdigest(),
            "policy": policy(),
        }
        details = mask(details)
        details["sha256"] = digest(details)
        with self.meta.connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM app.provider_requests q JOIN app.investigations j "
                "USING(investigation_id) WHERE q.request_id=%s AND q.investigation_id=%s "
                "AND j.state='running' FOR UPDATE OF j",
                (request, job),
            ).fetchone()
            if not row:
                raise InvestigationError("model_output_scope")
            conn.execute(
                "INSERT INTO app.audit_events "
                "(occurred_at,action,actor_type,investigation_id,target,outcome,details) "
                "VALUES(clock_timestamp(),'imported_model_output','agent',%s,%s,'received',%s)",
                (job, str(request), Jsonb(details)),
            )

    def translation(
        self,
        job: UUID,
        request: UUID,
        original_sha256: str,
        draft: dict[str, Any],
        *,
        model_contract: str = DIAGNOSTIC_VERSION,
    ) -> dict[str, Any]:
        details = mask(
            {
                "model_contract": model_contract,
                "original_sha256": original_sha256,
                "translated_draft": draft,
                "policy": policy(),
                "verification_state": "unverified_translation",
            }
        )
        details["translated_sha256"] = digest(details["translated_draft"])
        details["sha256"] = digest(details)
        with self.meta.connect() as conn:
            scoped = conn.execute(
                "SELECT 1 FROM app.provider_requests q JOIN app.investigations j "
                "USING(investigation_id) WHERE q.request_id=%s AND q.investigation_id=%s "
                "AND j.state='running' FOR UPDATE OF j",
                (request, job),
            ).fetchone()
            if not scoped:
                raise InvestigationError("translation_scope")
            row = conn.execute(
                "INSERT INTO app.audit_events "
                "(occurred_at,action,actor_type,investigation_id,target,outcome,details) "
                "VALUES(clock_timestamp(),'imported_translation','agent',%s,%s,'translated',%s) "
                "RETURNING audit_id",
                (job, str(request), Jsonb(details)),
            ).fetchone()
            assert row is not None
        return dict(row) | {
            "translated_sha256": details["translated_sha256"],
            "sha256": details["sha256"],
        }


def load_input(conn: Any, job: UUID) -> dict[str, Any]:
    row = conn.execute(
        "SELECT p.*,j.context FROM app.imported_investigations p "
        "JOIN app.investigations j USING(investigation_id) WHERE p.investigation_id=%s",
        (job,),
    ).fetchone()
    if (
        not row
        or row["input_sha256"] != digest(row["bundle"])
        or row["context"].get("input_sha256") != row["input_sha256"]
        or row["context"].get("session_id") != str(row["session_id"])
    ):
        raise InvestigationError("imported_input_integrity")
    return dict(row["bundle"])


def finish_imported(
    conn: Any,
    row: dict[str, Any],
    state: str,
    code: str,
    proposal: dict[str, Any] | None,
    *,
    cancelled: Callable[[], bool] | None = None,
) -> None:
    job = row["investigation_id"]
    calls = conn.execute(
        "SELECT * FROM app.imported_tool_calls WHERE investigation_id=%s ORDER BY seq", (job,)
    ).fetchall()
    result: dict[str, Any] = {
        "outcome": "inconclusive",
        "root_cause": None,
        "confidence": {"score": 0, "kind": "uncalibrated_heuristic"},
        "missing_evidence": [code],
        "claims": [],
        "retrieved_records": [],
        "limitations": ["Investigation stopped before a complete host-verified diagnosis."],
    }
    if (
        proposal is not None
        and state not in ("interrupted", "failed")
        and not row["cancel_requested"]
    ):
        if row["context"].get("imported_policy") != policy():
            raise InvestigationError("imported_policy_changed")
        remaining = (
            (row["deadline_at"] - datetime.now(UTC)).total_seconds() if row["deadline_at"] else 0
        )
        if remaining > 5:
            result = verify(
                load_input(conn, job),
                calls,
                SnapshotDiagnosis.model_validate(proposal),
                timeout_seconds=remaining - 5,
            )
            state = result["outcome"]
            code = (
                "evidence_verified"
                if state in {"diagnosed", "dismissed"}
                else "verification_inconclusive"
            )
        else:
            state, code = "inconclusive", "deadline"
    if row["cancel_requested"] or (cancelled is not None and cancelled()):
        state, code = "interrupted", "cancelled"
        result = {
            "outcome": "inconclusive",
            "root_cause": None,
            "confidence": {"score": 0, "kind": "uncalibrated_heuristic"},
            "missing_evidence": [code],
            "claims": [],
            "retrieved_records": [],
            "limitations": ["Investigation was cancelled before completion."],
        }
    result.update(
        schema_version="imported-report-1",
        investigation_id=str(job),
        origin="imported_snapshot",
        input_sha256=row["context"]["input_sha256"],
        execution_mode=row["provider_mode"],
        termination_code=code,
        policy=row["context"].get("imported_policy"),
        usage={
            key: row[key]
            for key in (
                "request_count",
                "tool_count",
                "input_tokens",
                "output_tokens",
                "total_tokens",
                "model_id",
            )
        }
        | {
            "latency_ms": max(
                0, round((datetime.now(UTC) - row["start_at"]).total_seconds() * 1000)
            )
            if row["start_at"]
            else 0
        },
        tool_calls=safe_json(calls),
    )
    result = mask(safe_json(result))
    conn.execute(
        "INSERT INTO app.imported_results(investigation_id,result,result_sha256) VALUES(%s,%s,%s)",
        (job, Jsonb(result), digest(result)),
    )
    conn.execute(
        "UPDATE app.investigations SET state=%s,termination_code=%s,end_at=clock_timestamp(),"
        "wall_ms=CASE WHEN start_at IS NULL THEN 0 ELSE "
        "greatest(0,extract(epoch FROM clock_timestamp()-start_at)*1000)::int END "
        "WHERE investigation_id=%s",
        (state, code, job),
    )
    Metadata.event(
        conn,
        job,
        "hypothesis_assessed",
        {
            "outcome": result["outcome"],
            "root_cause": result["root_cause"],
            "alternatives": result.get("alternatives", []),
            "missing_evidence": result["missing_evidence"],
            "authority": "host_verifier",
        },
    )
    Metadata.event(
        conn,
        job,
        "terminal",
        {"state": state, "origin": "imported_snapshot", "technical_status": code},
    )
