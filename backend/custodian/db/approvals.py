"""Scoped package versions and linear, append-only, non-executing review records."""

from typing import Any
from uuid import UUID, uuid4

import psycopg
from psycopg.types.json import Jsonb

from custodian.config import Settings
from custodian.db.assessments import AssessmentStore
from custodian.db.imported import (
    CAPTURE_STORAGE_LIMIT,
    CAPTURE_STORAGE_RESERVE,
    capture_storage_bytes,
)
from custodian.db.metadata import QUEUE_LOCK, InvestigationError, Metadata
from custodian.evidence.ledger import digest, load_snapshot
from custodian.monitor.service import safe_json
from custodian.remediation.approval import PACKAGE_POLICY, build_package
from custodian.remediation.approval_contracts import (
    ApprovalPackage,
    CreatePackage,
    FollowUpHandoff,
    FollowUpQuestion,
    HumanDecision,
    IncidentContext,
    PackageSource,
    PackageVersion,
    ReviewActor,
    ReviewState,
    SubmitDecision,
)
from custodian.remediation.assessment_contracts import Assessment
from custodian.remediation.contracts import Recommendation, RecommendationContext
from custodian.security import mask


def storage_admission(conn: Any, value: dict[str, Any], maximum: int) -> None:
    size = conn.execute("SELECT octet_length(%s::jsonb::text) AS n", (Jsonb(value),)).fetchone()
    pending = conn.execute(
        "SELECT (SELECT count(*) FROM app.recommendation_attempts WHERE state='running' "
        "AND deadline_at>clock_timestamp()) + (SELECT count(*) FROM app.imported_investigations p "
        "JOIN app.investigations j USING(investigation_id) WHERE j.state IN "
        "('queued','running')) AS n"
    ).fetchone()
    assert size is not None and pending is not None
    if size["n"] > maximum or (
        capture_storage_bytes(conn) + size["n"] + 65536 + pending["n"] * CAPTURE_STORAGE_RESERVE
        > CAPTURE_STORAGE_LIMIT
    ):
        raise InvestigationError("approval_storage_backpressure")


def actor_scope(actor: ReviewActor, principal: str) -> None:
    expected = (
        ("shared_operator", "operator_token")
        if principal == "operator"
        else ("judge_session", "judge_session_cookie")
    )
    if actor.subject != principal or (actor.kind, actor.authentication) != expected:
        raise InvestigationError("approval_actor_unavailable")


class ApprovalStore:
    def __init__(self, settings: Settings):
        self.meta = Metadata(settings)

    @staticmethod
    def sources(
        conn: Any,
        recommendation_id: UUID,
        assessment_id: UUID,
        investigation_id: UUID,
        principal: str,
    ) -> tuple[Recommendation, Assessment, RecommendationContext]:
        recommendation, context = AssessmentStore.source(
            conn, recommendation_id, investigation_id, principal
        )
        row = conn.execute(
            "SELECT * FROM app.remediation_assessments WHERE assessment_id=%s AND "
            "recommendation_id=%s",
            (assessment_id, recommendation_id),
        ).fetchone()
        if not row:
            raise InvestigationError("package_unavailable")
        return recommendation, AssessmentStore.checked(row, recommendation, context), context

    @staticmethod
    def checked(
        row: dict[str, Any], recommendation: Recommendation, assessment: Assessment
    ) -> ApprovalPackage:
        if digest(row["result"]) != row["result_sha256"]:
            raise InvestigationError("package_integrity")
        package = ApprovalPackage.model_validate(row["result"])
        source = package.source
        if (
            package.package_id != row["package_id"]
            or package.revision != row["revision"]
            or package.supersedes_package_id != row["supersedes_package_id"]
            or source.investigation_id != row["investigation_id"]
            or source.origin != row["origin"]
            or source.policy_version != row["policy_version"]
            or source.recommendation_id != recommendation.recommendation_id
            or source.recommendation_sha256 != digest(recommendation.model_dump(mode="json"))
            or source.assessment_id != row["assessment_id"]
            or source.assessment_id != assessment.assessment_id
            or source.assessment_sha256 != digest(assessment.model_dump(mode="json"))
            or source.assessment_policy_version != assessment.provenance.policy_version
            or source.attribution_sha256 != digest(package.provider_attribution)
            or source.model_dump(
                exclude={
                    "recommendation_id",
                    "recommendation_sha256",
                    "assessment_id",
                    "assessment_sha256",
                    "assessment_policy_version",
                    "capture_sha256",
                    "attribution_sha256",
                    "policy_version",
                }
            )
            != assessment.provenance.model_dump(exclude={"policy_version"})
        ):
            raise InvestigationError("package_source_binding")
        return package

    def load(
        self, conn: Any, package_id: UUID, investigation_id: UUID, principal: str
    ) -> tuple[ApprovalPackage, str]:
        row = conn.execute(
            "SELECT * FROM app.approval_packages WHERE package_id=%s AND "
            "investigation_id=%s AND principal=%s",
            (package_id, investigation_id, principal),
        ).fetchone()
        if not row:
            raise InvestigationError("package_unavailable")
        source = row["result"]["source"]
        recommendation, assessment, _ = self.sources(
            conn,
            UUID(source["recommendation_id"]),
            row["assessment_id"],
            investigation_id,
            principal,
        )
        return self.checked(row, recommendation, assessment), row["result_sha256"]

    @staticmethod
    def capture(
        conn: Any, context: RecommendationContext
    ) -> tuple[IncidentContext, list[dict[str, Any]], list[dict[str, Any]], str]:
        job = context.investigation_id
        if context.origin == "native":
            snapshot = load_snapshot(job, conn)
            if snapshot.critical_failure:
                raise InvestigationError("package_capture_integrity")
            data = snapshot.data
            signal = data["signal"]
            incident = IncidentContext(
                incident_id=data["incident"]["incident_id"],
                signal_id=signal["signal_id"],
                title=data["incident"]["title"],
                signal={
                    key: signal[key]
                    for key in (
                        "component_id",
                        "metric_name",
                        "window_start",
                        "window_end",
                        "severity",
                        "observed",
                        "baseline",
                        "threshold",
                        "classification",
                        "reason_code",
                        "basis",
                    )
                },
                components=sorted({t.identity for t in context.targets} | {signal["component_id"]}),
                original_investigation_state=data["job"]["state"],
                selected_outcome=context.outcome,
            )
            hypotheses = context.diagnosis.get(
                "alternative_hypotheses", context.diagnosis.get("alternatives", [])
            )
            capture_sha256 = snapshot.sha256
        else:
            row = conn.execute(
                "SELECT p.bundle,j.state FROM app.imported_investigations p "
                "JOIN app.investigations j USING(investigation_id) WHERE p.investigation_id=%s",
                (job,),
            ).fetchone()
            result = conn.execute(
                "SELECT * FROM app.imported_results WHERE investigation_id=%s", (job,)
            ).fetchone()
            if (
                not row
                or not result
                or digest(row["bundle"]) != context.source_sha256
                or digest(result["result"]) != context.verification_sha256
            ):
                raise InvestigationError("package_capture_integrity")
            incident = IncidentContext(
                incident_id=None,
                signal_id=None,
                title=row["bundle"]["signal"],
                signal={
                    "description": row["bundle"]["signal"],
                    "cutoff_at": row["bundle"]["cutoff_at"],
                },
                components=sorted({t.identity for t in context.targets}),
                original_investigation_state=row["state"],
                selected_outcome=context.outcome,
            )
            hypotheses = [
                item
                if isinstance(item, dict)
                else {"reference": item, "status": "unverified_model_alternative_reference"}
                for item in result["result"].get("alternatives", [])
            ]
            capture_sha256 = context.source_sha256
        operations = conn.execute(
            "SELECT q.request_id,q.provider_id,q.model_id,q.operation,q.provider_mode,q.purpose,"
            "q.input_reserved,q.output_reserved,r.status,r.error_code,r.input_tokens,r.output_tokens,"
            "r.thinking_tokens,r.total_tokens,coalesce(r.usage_kind,q.usage_kind) AS usage_kind,"
            "r.estimated_cost_usd,r.cost_source FROM app.provider_requests q "
            "LEFT JOIN app.provider_results r USING(request_id) WHERE q.investigation_id=%s "
            "ORDER BY q.requested_at,q.request_id",
            (job,),
        ).fetchall()
        usage = [
            dict(operation, stage="rca", attribution="investigation_scoped_provider_ledger")
            for operation in operations
        ]
        incident = IncidentContext.model_validate(mask(incident.model_dump(mode="json")))
        return incident, mask(hypotheses), safe_json(mask(usage)), capture_sha256

    def create(
        self, request: CreatePackage, investigation_id: UUID, principal: str
    ) -> ApprovalPackage:
        with self.meta.connect() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (QUEUE_LOCK,))
            recommendation, assessment, context = self.sources(
                conn, request.recommendation_id, request.assessment_id, investigation_id, principal
            )
            prior = conn.execute(
                "SELECT * FROM app.approval_packages WHERE assessment_id=%s AND policy_version=%s",
                (request.assessment_id, PACKAGE_POLICY),
            ).fetchone()
            if prior:
                return self.checked(prior, recommendation, assessment)
            head = conn.execute(
                "SELECT * FROM app.approval_packages WHERE investigation_id=%s AND "
                "principal=%s ORDER BY revision DESC LIMIT 1",
                (investigation_id, principal),
            ).fetchone()
            expected = head["package_id"] if head else None
            if request.expected_previous_package_id != expected:
                raise InvestigationError("package_version_conflict")
            if head:
                assert expected is not None
                self.load(conn, expected, investigation_id, principal)
            incident, hypotheses, usage, capture_sha256 = self.capture(conn, context)
            usage += [
                dict(
                    operation, stage="recommendation", attribution="immutable_recommendation_usage"
                )
                for operation in recommendation.usage
            ]
            package = build_package(
                recommendation,
                assessment,
                context,
                incident,
                hypotheses,
                usage,
                capture_sha256,
                head["revision"] + 1 if head else 1,
                expected,
            )
            if head and self.source_changes(conn, package.source, principal):
                raise InvestigationError("package_source_version_conflict")
            value = package.model_dump(mode="json")
            storage_admission(conn, value, 2097152)
            conn.execute(
                "INSERT INTO app.approval_packages "
                "(package_id,investigation_id,origin,principal,assessment_id,"
                "policy_version,revision,supersedes_package_id,result,result_sha256) "
                "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    package.package_id,
                    investigation_id,
                    context.origin,
                    principal,
                    request.assessment_id,
                    PACKAGE_POLICY,
                    package.revision,
                    expected,
                    Jsonb(value),
                    digest(value),
                ),
            )
            return package

    def get(self, package_id: UUID, investigation_id: UUID, principal: str) -> ApprovalPackage:
        with self.meta.connect() as conn:
            return self.load(conn, package_id, investigation_id, principal)[0]

    def versions(self, investigation_id: UUID, principal: str) -> list[PackageVersion]:
        with self.meta.connect() as conn:
            rows = conn.execute(
                "SELECT package_id FROM app.approval_packages WHERE investigation_id=%s "
                "AND principal=%s ORDER BY revision",
                (investigation_id, principal),
            ).fetchall()
            values = []
            for row in rows:
                package, sha = self.load(conn, row["package_id"], investigation_id, principal)
                values.append(
                    PackageVersion(
                        package_id=package.package_id,
                        package_sha256=sha,
                        revision=package.revision,
                        assessment_id=package.source.assessment_id,
                        recommendation_id=package.source.recommendation_id,
                        supersedes_package_id=package.supersedes_package_id,
                    )
                )
            return values

    @staticmethod
    def decisions(
        conn: Any, package: ApprovalPackage, package_sha256: str, principal: str
    ) -> list[HumanDecision]:
        rows = conn.execute(
            "SELECT * FROM app.approval_decisions WHERE package_id=%s ORDER BY sequence",
            (package.package_id,),
        ).fetchall()
        result: list[HumanDecision] = []
        previous = None
        previous_sha = None
        for row in rows:
            value = row["result"]
            if digest(value) != row["result_sha256"]:
                raise InvestigationError("decision_integrity")
            decision = HumanDecision.model_validate(value)
            actor_scope(decision.actor, principal)
            if (
                decision.decision_id != row["decision_id"]
                or decision.package_id != package.package_id
                or row["principal"] != principal
                or decision.package_sha256 != package_sha256
                or decision.sequence != len(result) + 1
                or decision.sequence != row["sequence"]
                or decision.idempotency_key != row["idempotency_key"]
                or decision.previous_decision_id != previous
                or row["previous_decision_id"] != previous
                or decision.previous_decision_sha256 != previous_sha
                or decision.engineering_readiness != package.engineering_readiness
            ):
                raise InvestigationError("decision_lineage_integrity")
            previous, previous_sha = decision.decision_id, row["result_sha256"]
            result.append(decision)
        return result

    @staticmethod
    def source_changes(conn: Any, source: PackageSource, principal: str) -> list[str]:
        stale = []
        recommendation = conn.execute(
            "SELECT r.recommendation_id FROM app.recommendations r JOIN "
            "app.recommendation_attempts a USING(attempt_id) "
            "WHERE a.investigation_id=%s AND a.principal=%s ORDER BY r.created_at "
            "DESC,r.recommendation_id DESC LIMIT 1",
            (source.investigation_id, principal),
        ).fetchone()
        assessment = conn.execute(
            "SELECT assessment_id FROM app.remediation_assessments WHERE recommendation_id=%s "
            "ORDER BY created_at DESC,assessment_id DESC LIMIT 1",
            (source.recommendation_id,),
        ).fetchone()
        if not recommendation or recommendation["recommendation_id"] != source.recommendation_id:
            stale.append("newer_recommendation")
        if not assessment or assessment["assessment_id"] != source.assessment_id:
            stale.append("newer_assessment")
        if source.origin == "native":
            verification = conn.execute(
                "SELECT verification_id FROM app.verification_results WHERE investigation_id=%s "
                "ORDER BY created_at DESC,verification_id DESC LIMIT 1",
                (source.investigation_id,),
            ).fetchone()
            if not verification or str(verification["verification_id"]) != source.verification_id:
                stale.append("newer_verification")
            snapshot = load_snapshot(source.investigation_id, conn)
            if snapshot.critical_failure:
                raise InvestigationError("package_capture_integrity")
            if snapshot.sha256 != source.source_sha256:
                stale.append("source_capture_changed")
        else:
            imported = conn.execute(
                "SELECT p.bundle,p.input_sha256,r.result,r.result_sha256 FROM "
                "app.imported_investigations p JOIN app.imported_results r USING(investigation_id) "
                "WHERE p.investigation_id=%s",
                (source.investigation_id,),
            ).fetchone()
            if (
                not imported
                or digest(imported["bundle"]) != source.source_sha256
                or imported["input_sha256"] != source.source_sha256
                or digest(imported["result"]) != source.verification_sha256
                or imported["result_sha256"] != source.verification_sha256
            ):
                raise InvestigationError("package_capture_integrity")
        return stale

    @staticmethod
    def state(
        conn: Any, package: ApprovalPackage, sha: str, principal: str, history: list[HumanDecision]
    ) -> ReviewState:
        head = conn.execute(
            "SELECT package_id FROM app.approval_packages WHERE investigation_id=%s AND "
            "principal=%s ORDER BY revision DESC LIMIT 1",
            (package.source.investigation_id, principal),
        ).fetchone()
        assert head is not None
        stale = ApprovalStore.source_changes(conn, package.source, principal)
        latest = history[-1] if history else None
        current = head["package_id"] == package.package_id
        status = "pending"
        if not current:
            status = "superseded"
        elif stale:
            status = "stale"
        elif latest:
            status = (
                "test_decision_only"
                if latest.actor.qualification == "authenticated_test"
                else {
                    "approve": "endorsed_conditional"
                    if latest.endorsement == "conditional"
                    else "endorsed_for_review",
                    "reject": "rejected",
                    "request_investigation": "further_investigation_requested",
                }[latest.decision]
            )
        return ReviewState(
            package_id=package.package_id,
            package_sha256=sha,
            current_package_id=head["package_id"],
            revision=package.revision,
            is_current=current and not stale,
            stale_reasons=stale,
            engineering_readiness=package.engineering_readiness,
            latest_decision=latest,
            effective_review_status=status,
        )

    def export(self, package_id: UUID, investigation_id: UUID, principal: str) -> dict[str, Any]:
        with self.meta.connect() as conn:
            conn.read_only = True
            conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
            package, sha = self.load(conn, package_id, investigation_id, principal)
            history = self.decisions(conn, package, sha, principal)
            state = self.state(conn, package, sha, principal, history)
            return {
                "schema_version": "approval-export-1",
                "package": package.model_dump(mode="json"),
                "package_sha256": sha,
                "review": state.model_dump(mode="json"),
                "decisions": [item.model_dump(mode="json") for item in history],
            }

    def decide(
        self,
        package_id: UUID,
        investigation_id: UUID,
        principal: str,
        actor: ReviewActor,
        submitted: SubmitDecision,
    ) -> HumanDecision:
        actor_scope(actor, principal)
        value = mask(submitted.model_dump(mode="json"))
        request = SubmitDecision.model_validate(value)
        if not request.rationale.strip() or any(
            not q.strip() or len(q) > 1000 for q in request.additional_questions
        ):
            raise InvestigationError("decision_rationale_required")
        with self.meta.connect() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (QUEUE_LOCK,))
            package, sha = self.load(conn, package_id, investigation_id, principal)
            request_sha = digest(
                {
                    "request": value,
                    "actor": actor.model_dump(mode="json"),
                    "package_id": str(package_id),
                }
            )
            history = self.decisions(conn, package, sha, principal)
            prior = conn.execute(
                "SELECT decision_id,package_id,result FROM app.approval_decisions WHERE "
                "principal=%s AND idempotency_key=%s",
                (principal, request.idempotency_key),
            ).fetchone()
            if prior:
                existing = next((d for d in history if d.decision_id == prior["decision_id"]), None)
                if existing is None or existing.submitted_sha256 != request_sha:
                    raise InvestigationError("decision_idempotency_conflict")
                return existing
            state = self.state(conn, package, sha, principal, history)
            if not state.is_current or request.package_sha256 != sha:
                raise InvestigationError("decision_package_conflict")
            latest = history[-1] if history else None
            if request.previous_decision_id != (latest.decision_id if latest else None):
                raise InvestigationError("decision_head_conflict")
            if latest and not (request.reconsideration_reason or "").strip():
                raise InvestigationError("decision_reconsideration_required")
            conditions = {condition.condition_id: condition for condition in package.conditions}
            ack = request.acknowledged_condition_ids
            if len(set(ack)) != len(ack) or not set(ack) <= conditions.keys():
                raise InvestigationError("decision_conditions_required")
            endorsement = "not_endorsed"
            if request.decision == "approve":
                if package.intervention is None or package.engineering_readiness not in (
                    "conditional",
                    "supported_for_human_review",
                ):
                    raise InvestigationError("decision_endorsement_conflict")
                if set(ack) != conditions.keys():
                    raise InvestigationError("decision_conditions_required")
                endorsement = (
                    "conditional"
                    if package.engineering_readiness == "conditional"
                    else "for_human_review"
                )
            questions = {q.question_id: q for q in package.follow_up_questions}
            if not set(request.question_ids) <= questions.keys() or len(
                set(request.question_ids)
            ) != len(request.question_ids):
                raise InvestigationError("decision_questions_required")
            selected = [questions[key] for key in request.question_ids]
            selected += [
                FollowUpQuestion(
                    question_id=f"reviewer:{index}",
                    question=question.strip(),
                    required_evidence=(
                        "Bind the requested evidence to a new recommendation and assessment "
                        "before package supersession."
                    ),
                    evidence_refs=[],
                )
                for index, question in enumerate(request.additional_questions)
            ]
            if request.decision == "request_investigation" and not selected:
                raise InvestigationError("decision_questions_required")
            if request.decision != "request_investigation" and selected:
                raise InvestigationError("decision_questions_required")
            clock = conn.execute("SELECT clock_timestamp() AS now").fetchone()
            assert clock is not None
            now = clock["now"]
            decision = HumanDecision(
                decision_id=uuid4(),
                package_id=package_id,
                package_sha256=sha,
                sequence=len(history) + 1,
                previous_decision_id=latest.decision_id if latest else None,
                previous_decision_sha256=digest(latest.model_dump(mode="json")) if latest else None,
                idempotency_key=request.idempotency_key,
                submitted_sha256=request_sha,
                actor=actor,
                decided_at=now,
                decision=request.decision,
                rationale=request.rationale.strip(),
                reconsideration_reason=request.reconsideration_reason,
                acknowledged_condition_ids=sorted(ack),
                acknowledged_conditions=[conditions[key] for key in sorted(ack)],
                engineering_readiness=package.engineering_readiness,
                endorsement=endorsement,
                follow_up=FollowUpHandoff(
                    package_id=package_id,
                    recommendation_id=package.source.recommendation_id,
                    assessment_id=package.source.assessment_id,
                    investigation_id=investigation_id,
                    verification_id=package.source.verification_id,
                    questions=selected,
                    requested_by=actor,
                    rationale=request.rationale.strip(),
                )
                if selected
                else None,
            )
            output = decision.model_dump(mode="json")
            storage_admission(conn, output, 2097152)
            conn.execute(
                "INSERT INTO app.approval_decisions "
                "(decision_id,package_id,principal,idempotency_key,sequence,"
                "previous_decision_id,result,result_sha256,decided_at) "
                "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    decision.decision_id,
                    package_id,
                    principal,
                    request.idempotency_key,
                    decision.sequence,
                    decision.previous_decision_id,
                    Jsonb(output),
                    digest(output),
                    now,
                ),
            )
            return decision
