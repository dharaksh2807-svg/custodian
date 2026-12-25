"""Atomic idempotent assessment persistence over authorized immutable context only."""

from typing import Any
from uuid import UUID

from psycopg.types.json import Jsonb

from custodian.config import Settings
from custodian.db.imported import (
    CAPTURE_STORAGE_LIMIT,
    CAPTURE_STORAGE_RESERVE,
    capture_storage_bytes,
)
from custodian.db.metadata import QUEUE_LOCK, InvestigationError, Metadata
from custodian.db.remediation import RecommendationStore
from custodian.evidence.ledger import digest
from custodian.remediation.assessment import POLICY_VERSION, assess, verify_binding
from custodian.remediation.assessment_contracts import Assessment
from custodian.remediation.contracts import Recommendation, RecommendationContext


class AssessmentStore:
    def __init__(self, settings: Settings):
        self.meta = Metadata(settings)

    @staticmethod
    def source(
        conn: Any,
        recommendation_id: UUID,
        investigation_id: UUID,
        principal: str,
    ) -> tuple[Recommendation, RecommendationContext]:
        row = conn.execute(
            "SELECT r.* FROM app.recommendations r "
            "JOIN app.recommendation_attempts a USING(attempt_id) "
            "WHERE r.recommendation_id=%s AND a.investigation_id=%s AND a.principal=%s",
            (recommendation_id, investigation_id, principal),
        ).fetchone()
        if not row:
            raise InvestigationError("assessment_unavailable")
        attempt = conn.execute(
            "SELECT * FROM app.recommendation_attempts WHERE attempt_id=%s",
            (row["attempt_id"],),
        ).fetchone()
        assert attempt is not None
        RecommendationStore.authorize(conn, attempt["origin"], principal, investigation_id)
        recommendation = RecommendationStore.checked(attempt, row)
        if (
            recommendation.recommendation_id != recommendation_id
            or recommendation.attempt_id != attempt["attempt_id"]
        ):
            raise InvestigationError("assessment_source_binding")
        context = RecommendationContext.model_validate(attempt["context"])
        verify_binding(recommendation, context)
        return recommendation, context

    @staticmethod
    def checked(
        row: dict[str, Any], recommendation: Recommendation, context: RecommendationContext
    ) -> Assessment:
        if digest(row["result"]) != row["result_sha256"]:
            raise InvestigationError("assessment_integrity")
        result = Assessment.model_validate(row["result"])
        if (
            result.assessment_id != row["assessment_id"]
            or result.recommendation_id != recommendation.recommendation_id
            or result.recommendation_id != row["recommendation_id"]
            or result.recommendation_sha256 != digest(recommendation.model_dump(mode="json"))
            or result.provenance.policy_version != row["policy_version"]
            or result.provenance.origin != context.origin
            or result.provenance.investigation_id != context.investigation_id
            or result.provenance.context_sha256 != digest(context.model_dump(mode="json"))
            or result.provenance.verification_id != context.verification_id
            or result.provenance.verification_sha256 != context.verification_sha256
            or result.provenance.source_sha256 != context.source_sha256
            or result.provenance.source_version != context.source_version
            or result.provenance.source_policy != context.policy
        ):
            raise InvestigationError("assessment_source_binding")
        return result

    def generate(
        self, recommendation_id: UUID, investigation_id: UUID, principal: str
    ) -> Assessment:
        with self.meta.connect() as conn:
            # Share capture admission serialization with imported/recommendation writes.
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (QUEUE_LOCK,))
            recommendation, context = self.source(
                conn, recommendation_id, investigation_id, principal
            )
            prior = conn.execute(
                (
                    "SELECT * FROM app.remediation_assessments WHERE recommendation_id=%s "
                    "AND policy_version=%s"
                ),
                (recommendation_id, POLICY_VERSION),
            ).fetchone()
            if prior:
                return self.checked(prior, recommendation, context)
            result = assess(recommendation, context)
            value = result.model_dump(mode="json")
            # PostgreSQL's JSONB rendering includes spaces. Measure it before storage
            # admission, preserving the existing reserve for pending provider jobs.
            size = conn.execute(
                "SELECT octet_length(%s::jsonb::text) AS n", (Jsonb(value),)
            ).fetchone()
            pending = conn.execute(
                "SELECT (SELECT count(*) FROM app.recommendation_attempts WHERE state='running' "
                "AND deadline_at>clock_timestamp()) + (SELECT count(*) FROM "
                "app.imported_investigations p JOIN app.investigations j USING(investigation_id) "
                "WHERE j.state IN ('queued','running')) AS n"
            ).fetchone()
            assert size is not None and pending is not None

            if size["n"] > 2097152 or (
                capture_storage_bytes(conn)
                + size["n"]
                + 65536
                + pending["n"] * CAPTURE_STORAGE_RESERVE
                > CAPTURE_STORAGE_LIMIT
            ):
                raise InvestigationError("assessment_storage_backpressure")
            conn.execute(
                "INSERT INTO app.remediation_assessments "
                "(assessment_id,recommendation_id,policy_version,result,result_sha256) "
                "VALUES(%s,%s,%s,%s,%s)",
                (
                    result.assessment_id,
                    recommendation_id,
                    POLICY_VERSION,
                    Jsonb(value),
                    digest(value),
                ),
            )
            conn.execute(
                "INSERT INTO app.audit_events "
                "(occurred_at,action,actor_type,investigation_id,target,outcome,details) "
                "VALUES(clock_timestamp(),'assessment_completed','system',%s,%s,%s,%s)",
                (
                    investigation_id,
                    str(result.assessment_id),
                    result.disposition,
                    Jsonb(
                        {
                            "recommendation_id": str(recommendation_id),
                            "result_sha256": digest(value),
                            "policy_version": POLICY_VERSION,
                            "external_provider_operations": 0,
                        }
                    ),
                ),
            )
            return result

    def get(
        self, assessment_id: UUID, recommendation_id: UUID, investigation_id: UUID, principal: str
    ) -> Assessment:
        with self.meta.connect() as conn:
            recommendation, context = self.source(
                conn, recommendation_id, investigation_id, principal
            )
            row = conn.execute(
                (
                    "SELECT * FROM app.remediation_assessments WHERE assessment_id=%s AND "
                    "recommendation_id=%s"
                ),
                (assessment_id, recommendation_id),
            ).fetchone()
            if not row:
                raise InvestigationError("assessment_unavailable")
            return self.checked(row, recommendation, context)

    def list_for_recommendation(
        self, recommendation_id: UUID, investigation_id: UUID, principal: str
    ) -> list[Assessment]:
        with self.meta.connect() as conn:
            recommendation, context = self.source(
                conn, recommendation_id, investigation_id, principal
            )
            rows = conn.execute(
                "SELECT * FROM app.remediation_assessments WHERE recommendation_id=%s "
                "ORDER BY created_at DESC, assessment_id DESC",
                (recommendation_id,),
            ).fetchall()
            return [self.checked(row, recommendation, context) for row in rows]
