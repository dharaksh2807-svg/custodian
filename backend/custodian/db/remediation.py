"""Immutable recommendation results and separately budgeted, scoped attempts."""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

from psycopg.types.json import Jsonb

from custodian.agent.execution import Execution
from custodian.config import Settings
from custodian.db.imported import (
    CAPTURE_STORAGE_LIMIT,
    CAPTURE_STORAGE_RESERVE,
    capture_storage_bytes,
)
from custodian.db.metadata import QUEUE_LOCK, InvestigationError, Metadata
from custodian.evidence.ledger import digest
from custodian.monitor.service import safe_json
from custodian.remediation.contracts import (
    Disposition,
    Recommendation,
    RecommendationContext,
    RecommendationDraft,
)
from custodian.remediation.engine import PROMPT_VERSION
from custodian.remediation.semantics import VERSION as SEMANTIC_POLICY_VERSION
from custodian.security import mask


class RecommendationStore:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.meta = Metadata(settings)

    @staticmethod
    def authorize(conn: Any, origin: str, principal: str, source: UUID) -> None:
        if origin == "native" and principal == "operator":
            return
        if origin != "imported" or principal == "operator":
            raise InvestigationError("recommendation_unavailable")
        row = conn.execute(
            "SELECT 1 FROM app.imported_investigations p JOIN app.investigation_sessions s "
            "USING(session_id) WHERE p.investigation_id=%s AND p.session_id=%s "
            "AND s.expires_at>clock_timestamp()",
            (source, UUID(principal)),
        ).fetchone()
        if not row:
            raise InvestigationError("recommendation_unavailable")

    def admit(
        self,
        context: RecommendationContext,
        principal: str,
        idempotency_key: UUID,
        execution: Execution,
    ) -> tuple[UUID, bool]:
        execution.authorize(self.meta)
        if execution.classification == "protected_demo":
            raise InvestigationError("recommendation_execution_not_authorized")
        value, attempt = context.model_dump(mode="json"), uuid4()
        now = datetime.now(UTC)
        with self.meta.connect() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (QUEUE_LOCK,))
            self.authorize(conn, context.origin, principal, context.investigation_id)
            prior = conn.execute(
                "SELECT * FROM app.recommendation_attempts "
                "WHERE principal=%s AND idempotency_key=%s",
                (principal, idempotency_key),
            ).fetchone()
            if prior:
                if (
                    prior["context_sha256"] != digest(value)
                    or not execution.matches(prior)
                    or prior["fallback_enabled"] != execution.fallback_enabled
                    or prior["fallback_provider"] != execution.fallback_provider
                ):
                    raise InvestigationError("recommendation_idempotency_conflict")
                return UUID(str(prior["attempt_id"])), False
            if principal != "operator" and execution.classification == "production":
                spent = conn.execute(
                    "SELECT count(*) FILTER(WHERE principal=%s) AS session, count(*) AS total "
                    "FROM app.recommendation_attempts WHERE origin='imported' "
                    "AND execution_class='production' "
                    "AND created_at>clock_timestamp()-interval '24 hours'",
                    (principal,),
                ).fetchone()
                if spent and (spent["session"] >= 2 or spent["total"] >= 6):
                    raise InvestigationError("recommendation_admission_budget")
            pending = conn.execute(
                "SELECT (SELECT count(*) FROM app.recommendation_attempts "
                "WHERE state='running' AND deadline_at>clock_timestamp()) + "
                "(SELECT count(*) FROM app.imported_investigations p "
                "JOIN app.investigations j USING(investigation_id) "
                "WHERE j.state IN ('queued','running')) AS n"
            ).fetchone()
            assert pending is not None
            if (
                capture_storage_bytes(conn) + (pending["n"] + 1) * CAPTURE_STORAGE_RESERVE
                > CAPTURE_STORAGE_LIMIT
            ):
                raise InvestigationError("recommendation_storage_backpressure")
            conn.execute(
                "INSERT INTO app.recommendation_attempts "
                "(attempt_id,investigation_id,origin,principal,idempotency_key,context,context_sha256,"
                "created_at,deadline_at,state,provider_mode,model_id,execution_class,credential_profile,"
                "provider_scope,request_limit,fallback_enabled,fallback_provider) "
                "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,'running',%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    attempt,
                    context.investigation_id,
                    context.origin,
                    principal,
                    idempotency_key,
                    Jsonb(value),
                    digest(value),
                    now,
                    now + timedelta(seconds=self.settings.job_timeout_sec),
                    self.settings.provider_mode,
                    self.settings.model_for_provider(execution.provider_id),
                    execution.classification,
                    execution.credential_profile,
                    execution.provider_scope,
                    self.settings.job_max_requests,
                    execution.fallback_enabled,
                    execution.fallback_provider,
                ),
            )
        return attempt, True

    def recovery_event(self, attempt: UUID, event: str, details: dict[str, Any]) -> None:
        with self.meta.connect() as conn:
            conn.execute(
                "INSERT INTO app.audit_events "
                "(occurred_at,action,actor_type,target,outcome,details) "
                "VALUES(clock_timestamp(),%s,'agent',%s,'recorded',%s)",
                (event, str(attempt), Jsonb(details)),
            )

    def existing(self, attempt: UUID, source: UUID, principal: str) -> Recommendation | None:
        with self.meta.connect() as conn:
            row = conn.execute(
                "SELECT * FROM app.recommendation_attempts WHERE attempt_id=%s "
                "AND investigation_id=%s AND principal=%s",
                (attempt, source, principal),
            ).fetchone()
            if not row:
                raise InvestigationError("recommendation_unavailable")
            self.authorize(conn, row["origin"], principal, source)
            result = conn.execute(
                "SELECT * FROM app.recommendations WHERE attempt_id=%s", (attempt,)
            ).fetchone()
        if result:
            return self.checked(row, result)
        if row["deadline_at"] <= datetime.now(UTC):
            return self.complete(attempt, None, "abstain", "interrupted_or_deadline")
        return None

    @staticmethod
    def checked(attempt: dict[str, Any], row: dict[str, Any]) -> Recommendation:
        value = row["result"]
        if (
            digest(value) != row["result_sha256"]
            or digest(attempt["context"]) != attempt["context_sha256"]
            or value["provenance"]["context_sha256"] != attempt["context_sha256"]
            or value["investigation_id"] != str(attempt["investigation_id"])
        ):
            raise InvestigationError("recommendation_integrity")
        return Recommendation.model_validate(value)

    def get(self, recommendation_id: UUID, source: UUID, principal: str) -> Recommendation:
        with self.meta.connect() as conn:
            row = conn.execute(
                "SELECT r.* FROM app.recommendations r "
                "JOIN app.recommendation_attempts a USING(attempt_id) "
                "WHERE r.recommendation_id=%s AND a.investigation_id=%s AND a.principal=%s",
                (recommendation_id, source, principal),
            ).fetchone()
            if not row:
                raise InvestigationError("recommendation_unavailable")
            attempt = conn.execute(
                "SELECT * FROM app.recommendation_attempts WHERE attempt_id=%s",
                (row["attempt_id"],),
            ).fetchone()
            assert attempt is not None
            self.authorize(conn, attempt["origin"], principal, source)
            return self.checked(attempt, row)

    def list_for_investigation(self, source: UUID, principal: str) -> list[Recommendation]:
        with self.meta.connect() as conn:
            if principal == "operator":
                exists = conn.execute(
                    "SELECT 1 FROM app.investigations j "
                    "LEFT JOIN app.imported_investigations p USING(investigation_id) "
                    "WHERE j.investigation_id=%s AND p.investigation_id IS NULL",
                    (source,),
                ).fetchone()
                if not exists:
                    raise InvestigationError("recommendation_unavailable")
            else:
                self.authorize(conn, "imported", principal, source)
            rows = conn.execute(
                "SELECT r.* FROM app.recommendations r "
                "JOIN app.recommendation_attempts a USING(attempt_id) "
                "WHERE a.investigation_id=%s AND a.principal=%s "
                "ORDER BY r.created_at DESC, r.recommendation_id DESC",
                (source, principal),
            ).fetchall()
            results: list[Recommendation] = []
            for row in rows:
                attempt = conn.execute(
                    "SELECT * FROM app.recommendation_attempts WHERE attempt_id=%s",
                    (row["attempt_id"],),
                ).fetchone()
                assert attempt is not None
                self.authorize(conn, attempt["origin"], principal, source)
                results.append(self.checked(attempt, row))
            return results

    def record_candidate(
        self,
        attempt_id: UUID,
        request_id: UUID,
        candidate: dict[str, Any],
        reason: str,
    ) -> None:
        value = mask(candidate)
        with self.meta.connect() as conn:
            row = conn.execute(
                "SELECT investigation_id FROM app.recommendation_attempts WHERE attempt_id=%s",
                (attempt_id,),
            ).fetchone()
            if not row:
                raise InvestigationError("recommendation_unavailable")
            conn.execute(
                "INSERT INTO app.audit_events "
                "(occurred_at,action,actor_type,investigation_id,target,outcome,details) "
                "VALUES(clock_timestamp(),'recommendation_candidate','agent',%s,%s,%s,%s)",
                (
                    row["investigation_id"],
                    str(attempt_id),
                    reason,
                    Jsonb(
                        {
                            "authority": "unverified_model_output",
                            "request_id": str(request_id),
                            "candidate": value,
                            "sha256": digest(value),
                            "prompt_version": PROMPT_VERSION,
                        }
                    ),
                ),
            )

    def complete(
        self,
        attempt_id: UUID,
        proposal: RecommendationDraft | None,
        disposition: Disposition,
        reason: str,
    ) -> Recommendation:
        with self.meta.connect() as conn:
            attempt = conn.execute(
                "SELECT * FROM app.recommendation_attempts WHERE attempt_id=%s FOR UPDATE",
                (attempt_id,),
            ).fetchone()
            if not attempt or digest(attempt["context"]) != attempt["context_sha256"]:
                raise InvestigationError("recommendation_integrity")
            prior = conn.execute(
                "SELECT * FROM app.recommendations WHERE attempt_id=%s", (attempt_id,)
            ).fetchone()
            if prior:
                return self.checked(attempt, prior)
            context = RecommendationContext.model_validate(attempt["context"])
            if proposal and (
                attempt["cancel_requested"] or attempt["deadline_at"] <= datetime.now(UTC)
            ):
                proposal, disposition, reason = None, "abstain", "interrupted_or_deadline"
            usage = conn.execute(
                "SELECT q.request_id,q.provider_id,q.model_id,q.operation,q.provider_mode,"
                "q.input_reserved,q.output_reserved,r.status,r.error_code,"
                "r.input_tokens,r.output_tokens,"
                "r.thinking_tokens,r.total_tokens,"
                "coalesce(r.usage_kind,q.usage_kind) AS usage_kind,"
                "r.estimated_cost_usd,r.cost_source FROM app.provider_requests q "
                "LEFT JOIN app.provider_results r USING(request_id) "
                "WHERE q.recommendation_attempt=%s "
                "ORDER BY q.requested_at,q.request_id",
                (attempt_id,),
            ).fetchall()
            result = Recommendation(
                recommendation_id=uuid4(),
                attempt_id=attempt_id,
                investigation_id=context.investigation_id,
                created_at=datetime.now(UTC),
                provenance={
                    "origin": context.origin,
                    "verification_id": context.verification_id,
                    "verification_sha256": context.verification_sha256,
                    "source_sha256": context.source_sha256,
                    "source_version": context.source_version,
                    "policy": context.policy,
                    "context_sha256": attempt["context_sha256"],
                    "prompt_version": PROMPT_VERSION,
                    "semantic_validation": {
                        "policy": SEMANTIC_POLICY_VERSION,
                        "scope": "bound_predicate_interventions",
                        "required_operands_preserved": True,
                    }
                    if proposal and context.diagnosis.get("mechanism_comparisons")
                    else None,
                },
                verified_observations=context.evidence,
                targets=[t for t in context.targets if proposal and t.id in proposal.target_ids],
                model_proposal=proposal,
                disposition=disposition,
                reason=reason,
                impact=context.impact,
                usage=safe_json(mask(usage)),
                host_validation=(
                    "grounding_checked"
                    if proposal
                    else "rejected"
                    if any(r["operation"] == "generate" and r["status"] == "ok" for r in usage)
                    else "not_generated"
                ),
                limitations=[
                    *context.limitations,
                    "Intervention, rationale, predictions and initial risks are model advice.",
                    "Grounding checks establish neither efficacy nor operational safety.",
                    "Human review and independent risk verification precede a change decision.",
                ],
            )
            value = result.model_dump(mode="json")
            conn.execute(
                "INSERT INTO app.recommendations "
                "(recommendation_id,attempt_id,result,result_sha256) "
                "VALUES(%s,%s,%s,%s)",
                (result.recommendation_id, attempt_id, Jsonb(value), digest(value)),
            )
            conn.execute(
                "UPDATE app.recommendation_attempts SET state='completed' WHERE attempt_id=%s",
                (attempt_id,),
            )
            conn.execute(
                "INSERT INTO app.audit_events "
                "(occurred_at,action,actor_type,investigation_id,target,outcome,details) "
                "VALUES(clock_timestamp(),'recommendation_completed','system',%s,%s,%s,%s)",
                (
                    context.investigation_id,
                    str(result.recommendation_id),
                    disposition,
                    Jsonb({"attempt_id": str(attempt_id), "result_sha256": digest(value)}),
                ),
            )
            return result
