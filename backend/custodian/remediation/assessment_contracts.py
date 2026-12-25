"""Versioned, inert host assessment, with explicit epistemic and population boundaries."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import Field

from custodian.remediation.contracts import Contract, EvidenceItem, Origin

Authority = Literal[
    "observed",
    "host_calculation",
    "evidence_supported",
    "model_proposed",
    "unverified_assumption",
    "missing_evidence",
    "conditional_advice",
]
Readiness = Literal[
    "supported_for_human_review",
    "conditional",
    "further_investigation",
    "unsupported_or_unsafe",
    "no_remediation_required",
]


class Finding(Contract):
    code: str
    authority: Authority
    description: str
    evidence_refs: list[str] = Field(default_factory=list)


class AssessmentProvenance(Contract):
    origin: Origin
    investigation_id: UUID
    verification_id: str
    verification_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_version: str
    context_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_policy: dict[str, Any]
    policy_version: str


class Population(Contract):
    population_id: str
    component: str | None
    window_start: str | None
    window_end: str | None
    operand_authority: Literal["observed"] = "observed"
    calculation_authority: Literal["host_calculation"] = "host_calculation"
    input_basis: Literal["accepted", "input"]
    input_count: int = Field(ge=0)
    output_count: int = Field(ge=0)
    output_basis: Literal["distinct_emitted", "output"]
    shortfall: int = Field(ge=0)
    excess: int = Field(ge=0)
    output_input_ratio: float | None
    filtered_or_unemitted: int | None = Field(default=None, ge=0)
    classification: Literal["shortfall", "balanced", "excess"]
    evidence_refs: list[str]


class MetricObservation(Contract):
    authority: Literal["observed"] = "observed"
    component: str
    name: str
    population_id: str | None
    window_start: str | None
    window_end: str | None
    value: float
    unit: str | None
    evidence_refs: list[str]


class MetricDeviation(Contract):
    component: str
    name: str
    baseline_population: str
    current_population: str
    baseline: float
    current: float
    delta: float
    percentage_points: float | None
    evidence_refs: list[str]
    authority: Literal["host_calculation"] = "host_calculation"


class Reachability(Contract):
    authority: Literal["host_calculation"] = "host_calculation"
    target: str
    downstream: str
    at: str
    path: list[str]
    evidence_refs: list[str]
    meaning: Literal["potential_change_reach_only"] = "potential_change_reach_only"


class Prediction(Contract):
    population_id: str
    quantity: Literal["additional_outputs_if_eligible_gap_closed"]
    basis: Literal["captured_filtered_or_unemitted", "input_output_gap"]
    value: int = Field(ge=0)
    authority: Literal["conditional_advice"] = "conditional_advice"
    assumptions: list[str]
    evidence_refs: list[str]


class ImpactAssessment(Contract):
    operational_context: dict[str, Any]
    populations: list[Population]
    metrics: list[MetricObservation]
    metric_deviations: list[MetricDeviation]
    potential_change_reach: list[Reachability]
    conditional_predictions: list[Prediction]
    findings: list[Finding]
    aggregation: Literal["per_population_only_no_sum"] = "per_population_only_no_sum"
    business_impact: None = None
    sla_breach: None = None
    recovery_duration: None = None
    infrastructure_cost: None = None


class RiskFinding(Contract):
    dimension: Literal[
        "data_loss",
        "unintended_inclusion",
        "duplicates",
        "contract",
        "ordering",
        "compatibility",
        "security",
        "resources",
        "disruption",
        "replay",
        "irreversibility",
    ]
    description: str
    consequence: str
    component: str | None
    authority: Literal["evidence_supported", "conditional_advice"]
    evidence_refs: list[str]
    uncertainty: str
    prerequisite: str
    verification_status: Literal["requires_verification"] = "requires_verification"
    severity: Literal["unknown"] = "unknown"
    likelihood: Literal["unknown"] = "unknown"


class ValidationStep(Contract):
    step_id: str
    phase: Literal["pre_change", "post_change", "regression"]
    observable: str
    component: str | None
    population: str
    baseline: Any = None
    current: Any = None
    acceptance_condition: str
    threshold_basis: Literal[
        "captured_requirement", "observed_comparison", "engineering_suggestion"
    ]
    evidence_refs: list[str]
    failure_condition: str
    executability: Literal[
        "retained_evidence_review", "requires_new_observation", "requires_information"
    ]
    prerequisites: list[str]
    result: Literal["not_executed"] = "not_executed"


class RollbackArtifact(Contract):
    component: str
    identity: str
    sha256: str | None
    evidence_refs: list[str]
    status: Literal["captured_identified", "referenced_recoverability_unverified"]


class RollbackAssessment(Contract):
    disposition: Literal[
        "captured_identified",
        "referenced_recoverability_unverified",
        "conceptual_requires_information",
        "unavailable_or_potentially_irreversible",
        "not_applicable",
    ]
    artifacts: list[RollbackArtifact]
    prerequisites: list[str]
    procedure: list[str]
    trigger: str
    post_rollback_verification: list[str]
    residual_risks: list[str]
    model_proposed_procedure: list[str]


class AlternativeAssessment(Contract):
    proposal: str
    authority: Literal["model_proposed", "conditional_advice"]
    disposition: Literal["requires_verification", "conditional_option"]
    potential_benefit: str
    tradeoffs: list[str]
    prerequisites: list[str]
    evidence_refs: list[str]


class Assessment(Contract):
    schema_version: Literal["remediation-assessment-1"] = "remediation-assessment-1"
    assessment_id: UUID
    recommendation_id: UUID
    recommendation_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    created_at: datetime
    status: Literal["not_applied"] = "not_applied"
    provenance: AssessmentProvenance
    evidence: list[EvidenceItem]
    impact: ImpactAssessment
    findings: list[Finding]
    risks: list[RiskFinding]
    preconditions_and_unknowns: list[Finding]
    validation_plan: list[ValidationStep]
    rollback: RollbackAssessment
    alternatives: list[AlternativeAssessment]
    disposition: Readiness
    disposition_reason: str
    limitations: list[str]
