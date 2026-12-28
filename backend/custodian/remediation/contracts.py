"""Versioned host provenance and separately attributed model proposals."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

Origin = Literal["native", "imported"]
Disposition = Literal["recommend", "advisory", "needs_investigation", "no_change", "abstain"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)


class EvidenceItem(Contract):
    ref: str = Field(min_length=1, max_length=400)
    origin: Origin
    evidence_ids: list[str] = Field(max_length=16)
    value: dict[str, Any]


class Target(Contract):
    id: str = Field(min_length=1, max_length=400)
    kind: Literal["component", "artifact", "snapshot"]
    identity: str = Field(min_length=1, max_length=400)
    source_version: str = Field(min_length=1, max_length=160)
    evidence_refs: list[str] = Field(min_length=1, max_length=64)
    captured_content: str | None = Field(default=None, max_length=65536)


class RecommendationContext(Contract):
    investigation_id: UUID
    origin: Origin
    verification_id: str
    verification_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_version: str
    policy: dict[str, Any]
    outcome: Literal["diagnosed", "dismissed", "inconclusive"]
    diagnosis: dict[str, Any]
    evidence: list[EvidenceItem] = Field(max_length=256)
    targets: list[Target] = Field(max_length=128)
    impact: dict[str, Any]
    limitations: list[str]


class ProposedPatch(Contract):
    target_id: str = Field(min_length=1, max_length=400)
    before: str = Field(min_length=1, max_length=65536)
    after: str = Field(min_length=1, max_length=65536)


class ComponentIntervention(Contract):
    target_id: str = Field(min_length=1, max_length=400)
    intervention: str = Field(min_length=1, max_length=1800)


class RecommendationDraft(Contract):
    disposition: Disposition
    category: Literal[
        "code",
        "sql",
        "schema",
        "configuration",
        "infrastructure",
        "permissions",
        "connectivity",
        "dependency",
        "data",
        "wait",
        "escalate",
        "none",
    ]
    target_ids: list[str] = Field(max_length=8)
    evidence_refs: list[str] = Field(max_length=24)
    causal_explanation: str = Field(min_length=1, max_length=1600)
    intervention: str = Field(min_length=1, max_length=2400)
    rationale: str = Field(min_length=1, max_length=1600)
    expected_effects: list[str] = Field(max_length=8)
    assumptions: list[str] = Field(max_length=8)
    alternatives: list[str] = Field(max_length=8)
    missing_information: list[str] = Field(max_length=12)
    risks: list[str] = Field(max_length=8)
    validation: list[str] = Field(max_length=12)
    rollback: list[str] = Field(max_length=8)
    patch: ProposedPatch | None = None
    # Omit absent additive fields so historical recommendation digests round-trip.
    component_interventions: list[ComponentIntervention] = Field(
        default_factory=list, max_length=2, exclude_if=lambda value: not value
    )


class Recommendation(Contract):
    schema_version: Literal["remediation-recommendation-1"] = "remediation-recommendation-1"
    recommendation_id: UUID
    attempt_id: UUID
    investigation_id: UUID
    created_at: datetime
    status: Literal["not_applied"] = "not_applied"
    provenance: dict[str, Any]
    verified_observations: list[EvidenceItem]
    targets: list[Target]
    model_proposal: RecommendationDraft | None
    disposition: Disposition
    reason: str
    impact: dict[str, Any]
    usage: list[dict[str, Any]]
    host_validation: Literal["grounding_checked", "not_generated", "rejected"]
    limitations: list[str]
