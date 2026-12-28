"""Immutable review material and advisory decisions with explicit identity assurance."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import Field

from custodian.remediation.assessment_contracts import (
    AlternativeAssessment,
    AssessmentProvenance,
    Finding,
    ImpactAssessment,
    Readiness,
    RiskFinding,
    RollbackAssessment,
    ValidationStep,
)
from custodian.remediation.contracts import Contract, EvidenceItem, RecommendationDraft, Target


class ReviewActor(Contract):
    kind: Literal["shared_operator", "judge_session"]
    subject: str
    authentication: Literal["operator_token", "judge_session_cookie"]
    qualification: Literal["runtime", "authenticated_test"]
    individually_authenticated_engineer: Literal[False] = False


class PackageSource(AssessmentProvenance):
    recommendation_id: UUID
    recommendation_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    assessment_id: UUID
    assessment_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    assessment_policy_version: str
    capture_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    attribution_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")


class ReviewCondition(Contract):
    condition_id: str
    description: str
    evidence_refs: list[str]
    acknowledgment_meaning: Literal["understood_not_resolved"] = "understood_not_resolved"


class FollowUpQuestion(Contract):
    question_id: str
    question: str
    required_evidence: str
    evidence_refs: list[str]


class IncidentContext(Contract):
    incident_id: UUID | None
    signal_id: UUID | None
    title: str
    signal: dict[str, Any]
    components: list[str]
    original_investigation_state: str
    selected_outcome: Literal["diagnosed", "dismissed", "inconclusive"]


class RCASummary(Contract):
    authority: Literal["selected_host_verification"] = "selected_host_verification"
    root_cause: dict[str, Any] | None
    additional_root_causes: list[dict[str, Any]] = Field(
        default_factory=list, exclude_if=lambda value: not value
    )
    residual_anomalies: list[dict[str, Any]] = Field(
        default_factory=list, exclude_if=lambda value: not value
    )
    diagnosis_scope: str = Field(
        default="trigger_only", exclude_if=lambda value: value == "trigger_only"
    )
    confidence: dict[str, Any]
    causal_chain: list[dict[str, Any]]
    competing_hypotheses: list[dict[str, Any]]
    competing_hypotheses_authority: Literal["historical_or_model_proposed"] = (
        "historical_or_model_proposed"
    )
    evidence_refs: list[str]
    limitations: list[str]


class InterventionForReview(Contract):
    authority: Literal["model_proposed"] = "model_proposed"
    proposal: RecommendationDraft
    targets: list[Target]


class ApprovalPackage(Contract):
    schema_version: Literal["approval-package-1"] = "approval-package-1"
    package_id: UUID
    revision: int = Field(ge=1)
    supersedes_package_id: UUID | None
    created_at: datetime
    status: Literal["not_applied"] = "not_applied"
    source: PackageSource
    incident: IncidentContext
    rca: RCASummary
    engineering_readiness: Readiness
    decision_summary: str
    reasoning_summary: list[Finding]
    intervention: InterventionForReview | None
    impact: ImpactAssessment
    risks: list[RiskFinding]
    prerequisites: list[Finding]
    validation_plan: list[ValidationStep]
    rollback: RollbackAssessment
    alternatives: list[AlternativeAssessment]
    conditions: list[ReviewCondition]
    follow_up_questions: list[FollowUpQuestion]
    evidence: list[EvidenceItem]
    provider_attribution: list[dict[str, Any]]
    limitations: list[str]


class CreatePackage(Contract):
    recommendation_id: UUID
    assessment_id: UUID
    expected_previous_package_id: UUID | None


class SubmitDecision(Contract):
    idempotency_key: UUID
    package_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    decision: Literal["approve", "reject", "request_investigation"]
    rationale: str = Field(min_length=1, max_length=4000)
    acknowledged_condition_ids: list[str] = Field(default_factory=list, max_length=1024)
    question_ids: list[str] = Field(default_factory=list, max_length=512)
    additional_questions: list[str] = Field(default_factory=list, max_length=16)
    previous_decision_id: UUID | None
    reconsideration_reason: str | None = Field(default=None, max_length=2000)


class FollowUpHandoff(Contract):
    package_id: UUID
    recommendation_id: UUID
    assessment_id: UUID
    investigation_id: UUID
    verification_id: str
    questions: list[FollowUpQuestion]
    requested_by: ReviewActor
    rationale: str
    dispatch: Literal["manual_handoff_only"] = "manual_handoff_only"
    provider_operations: Literal[0] = 0


class HumanDecision(Contract):
    schema_version: Literal["approval-decision-1"] = "approval-decision-1"
    decision_id: UUID
    package_id: UUID
    package_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    sequence: int = Field(ge=1)
    previous_decision_id: UUID | None
    previous_decision_sha256: str | None
    idempotency_key: UUID
    submitted_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    actor: ReviewActor
    decided_at: datetime
    decision: Literal["approve", "reject", "request_investigation"]
    rationale: str
    reconsideration_reason: str | None
    acknowledged_condition_ids: list[str]
    acknowledged_conditions: list[ReviewCondition]
    engineering_readiness: Readiness
    endorsement: Literal["conditional", "for_human_review", "not_endorsed"]
    follow_up: FollowUpHandoff | None
    status: Literal["not_applied"] = "not_applied"


class ReviewState(Contract):
    package_id: UUID
    package_sha256: str
    current_package_id: UUID
    revision: int
    is_current: bool
    stale_reasons: list[str]
    engineering_readiness: Readiness
    latest_decision: HumanDecision | None
    effective_review_status: Literal[
        "pending",
        "endorsed_conditional",
        "endorsed_for_review",
        "rejected",
        "further_investigation_requested",
        "superseded",
        "stale",
        "test_decision_only",
    ]
    status: Literal["not_applied"] = "not_applied"


class PackageVersion(Contract):
    package_id: UUID
    package_sha256: str
    revision: int
    assessment_id: UUID
    recommendation_id: UUID
    supersedes_package_id: UUID | None


class ApprovalExport(Contract):
    schema_version: Literal["approval-export-1"] = "approval-export-1"
    package_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    package: ApprovalPackage
    review: ReviewState
    decisions: list[HumanDecision]
