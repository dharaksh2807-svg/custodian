"""Phase 04 model drafts: scoped citations, no final verdict or confidence authority."""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

from pydantic import ConfigDict, Field, JsonValue, ValidationError, model_validator

from custodian.agent.tool_contracts import Component, Contract, ToolResponse
from custodian.agent.tools import canonical, sanitize

Text = Annotated[str, Field(min_length=1, max_length=600)]
Refs = Annotated[list[UUID], Field(min_length=1, max_length=6)]
ClaimKind = Literal["symptom", "mechanism", "change", "temporal", "impact", "alternative"]
MechanismCode = Literal[
    "filtering",
    "contract_mismatch",
    "throttling",
    "duplication",
    "mapping",
    "demand_change",
    "dependency_failure",
    "other",
]
ClaimRelation = Literal["supports", "contradicts", "context"]


class ObservationOperand(Contract):
    model_config = ConfigDict(allow_inf_nan=False)

    record_id: UUID
    observation_key: str | None = Field(default=None, max_length=100)
    field: Annotated[str, Field(min_length=1, max_length=80)]
    value: str | float | bool | None


class ClaimObject(Contract):
    model_config = ConfigDict(allow_inf_nan=False)

    field: Annotated[str, Field(min_length=1, max_length=80)]
    value: str | float | bool | None
    comparison_value: str | float | bool | None = None
    record_id: UUID | None = None
    observation_key: str | None = Field(default=None, max_length=100)
    operands: list[ObservationOperand] | None = Field(default=None, min_length=2, max_length=2)


class Claim(Contract):
    kind: ClaimKind
    subject: Component
    predicate: Literal[
        "metric_gt",
        "metric_lt",
        "metric_value_observed",
        "count_equal",
        "count_delta",
        "count_ratio",
        "error_code_observed",
        "rule_violation_observed",
        "artifact_change_observed",
        "edge_observed",
        "precedes",
        "sample_value_observed",
    ]
    object: ClaimObject
    relation: ClaimRelation
    evidence_ids: Refs
    statement: Text


class Candidate(Contract):
    candidate_key: Annotated[str, Field(pattern=r"^[a-z0-9_]{1,24}$")]
    component_id: Component
    mechanism_code: MechanismCode
    statement: Text
    status: Literal["candidate", "contradicted", "insufficient"]
    claims: list[Claim] = Field(min_length=1, max_length=8)
    missing_items: list[Text] = Field(max_length=6)
    symptom_metric_id: UUID | None = None


class CausalEdge(Contract):
    from_component: Component
    to_component: Component
    relation: Literal["precedes", "depends_on", "observed_effect"]
    evidence_ids: Refs
    status: Literal["inferred"] = "inferred"


class Draft(Contract):
    schema_version: Literal["draft-1", "draft-2"] = "draft-2"
    outcome: Literal["candidate", "inconclusive"]
    summary: Text
    candidates: list[Candidate] = Field(max_length=3)
    causal_edges: list[CausalEdge] = Field(max_length=4)
    missing_evidence: list[Text] = Field(max_length=8)
    limitations: list[Text] = Field(min_length=1, max_length=8)

    @model_validator(mode="after")
    def structure(self) -> Draft:
        if self.schema_version == "draft-1" and any(
            claim.object.operands is not None
            for candidate in self.candidates
            for claim in candidate.claims
        ):
            raise ValueError("operand_version")
        keys = [c.candidate_key for c in self.candidates]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate_candidate_key")
        if any(c.symptom_metric_id is not None for c in self.candidates[:2]):
            raise ValueError("coexisting_position")
        if self.outcome == "candidate":
            if len(self.candidates) < 2 or self.candidates[0].status != "candidate":
                raise ValueError("leading_and_alternative_required")
            kinds = {c.kind for c in self.candidates[0].claims if c.relation == "supports"}
            if not {"symptom", "mechanism", "impact"} <= kinds:
                raise ValueError("incomplete_claims")
            for alternative in self.candidates[1:]:
                if alternative.symptom_metric_id is not None:
                    if not {"symptom", "mechanism", "impact"} <= {
                        c.kind for c in alternative.claims if c.relation == "supports"
                    }:
                        raise ValueError("incomplete_claims")
                    continue
                if not any(c.kind == "alternative" for c in alternative.claims):
                    raise ValueError("incomplete_alternative")
                if alternative.status == "insufficient" and not alternative.missing_items:
                    raise ValueError("incomplete_alternative")
                if alternative.status == "contradicted" and not any(
                    c.relation == "contradicts" for c in alternative.claims
                ):
                    raise ValueError("incomplete_alternative")
            if not self.causal_edges:
                raise ValueError("missing_causal_edges")
            history_kinds = {c.kind for c in self.candidates[0].claims}
            if not {"change", "temporal"} <= history_kinds and not self.missing_evidence:
                raise ValueError("missing_change_timing")
        elif not self.missing_evidence:
            raise ValueError("inconclusive_missing_evidence")
        return self


class FactSelection(Contract):
    """Host-only binding descriptor. Never part of the model-facing schema."""

    kind: ClaimKind
    fact: Annotated[int, Field(strict=True, ge=0, le=4095)]
    field: Annotated[str, Field(min_length=1, max_length=80)]
    test: Literal[
        "observed",
        "above_baseline",
        "below_baseline",
        "above_threshold",
        "below_threshold",
        "ratio",
        "delta",
        "precedes",
    ]
    other_fact: Annotated[int, Field(strict=True, ge=0, le=4095)] | None = None
    other_field: Annotated[str, Field(min_length=1, max_length=80)] | None = None
    relation: ClaimRelation
    reason: Text


class DiagnosticSelection(Contract):
    fact: Annotated[int, Field(strict=True, ge=0, le=4095)]
    observation: Annotated[str, Field(min_length=1, max_length=100)]
    relation: ClaimRelation
    reason: Text


class DiagnosticTimeReference(Contract):
    fact: Annotated[int, Field(strict=True, ge=0, le=4095)]
    time: Literal[
        "start",
        "end",
        "bucket_start",
        "bucket_end",
        "effective_at",
        "event_at",
        "ingested_at",
        "occurred_at",
        "first_429_at",
        "first_violation_at",
    ]


class DiagnosticTemporal(Contract):
    cause: DiagnosticTimeReference
    effect: DiagnosticTimeReference
    relation: ClaimRelation
    reason: Text


class DiagnosticClaims(Contract):
    """At most eight selections in total across all claim-role arrays."""

    symptom: list[DiagnosticSelection] = Field(max_length=8)
    mechanism: list[DiagnosticSelection] = Field(max_length=8)
    change: list[DiagnosticSelection] = Field(max_length=8)
    impact: list[DiagnosticSelection] = Field(max_length=8)
    temporal: list[DiagnosticTemporal] = Field(max_length=8)
    alternative: list[DiagnosticSelection] = Field(max_length=8)

    @model_validator(mode="after")
    def compiled_budget(self) -> DiagnosticClaims:
        groups = (
            self.symptom,
            self.mechanism,
            self.change,
            self.impact,
            self.temporal,
            self.alternative,
        )
        if sum(len(group) for group in groups) > 8:
            raise ValueError("diagnostic_claim_budget")
        return self


class DiagnosticHypothesis(Contract):
    origin: Annotated[int, Field(strict=True, ge=0, le=4095)]
    mechanism: MechanismCode
    status: Literal["candidate", "contradicted", "insufficient"]
    reason: Text
    claims: DiagnosticClaims
    missing: list[Text] = Field(max_length=6)


class DiagnosticHypotheses(Contract):
    leading: DiagnosticHypothesis
    rival: DiagnosticHypothesis
    coexisting: DiagnosticHypothesis | None = None


class DiagnosticProposal(Contract):
    outcome: Literal["candidate", "inconclusive"]
    summary: Text
    hypotheses: DiagnosticHypotheses | None
    depends_on_edges: list[Annotated[int, Field(strict=True, ge=0, le=4095)]] = Field(max_length=4)
    missing_evidence: list[Text] = Field(max_length=8)
    limitations: list[Text] = Field(min_length=1, max_length=8)


# These host-owned rules complement the JSON schema and drive safe repair feedback.
RULES = {
    "operand_version": "Explicit observation operands require schema_version draft-2.",
    "duplicate_candidate_key": "candidates must have unique candidate_key values.",
    "leading_and_alternative_required": (
        "candidate outcome needs at least two candidates. First status must be candidate."
    ),
    "incomplete_claims": (
        "The leading candidate needs supports claims of kinds symptom, mechanism and impact."
    ),
    "incomplete_alternative": (
        "Each rival needs an alternative claim. insufficient needs missing_items. "
        "contradicted needs a contradicts claim."
    ),
    "missing_causal_edges": "candidate outcome needs at least one inferred causal_edge.",
    "missing_change_timing": (
        "Provide leading change and temporal claims or explicit missing_evidence."
    ),
    "inconclusive_missing_evidence": "inconclusive outcome requires nonempty missing_evidence.",
}


class DraftRejected(ValueError):
    """Bounded host-owned diagnostics. Never retain rejected inputs or exception messages."""

    def __init__(self, issues: list[dict[str, Any]]):
        super().__init__("draft_validation_failed")
        self.issues = issues[:16]


def issue(category: str, code: str, path: list[str | int], expected: str) -> dict[str, Any]:
    return {"category": category, "code": code, "path": path[:12], "expected": expected}


def expected_constraint(path: list[str | int]) -> str:
    schema = Draft.model_json_schema()
    node = schema
    for part in path:
        if "$ref" in node:
            node = schema["$defs"][node["$ref"].split("/")[-1]]
        node = (
            node.get("items", {})
            if isinstance(part, int)
            else node.get("properties", {}).get(part, {})
        )
    if "$ref" in node:
        node = schema["$defs"][node["$ref"].split("/")[-1]]
    constraints = {
        k: node[k]
        for k in (
            "type",
            "enum",
            "const",
            "format",
            "pattern",
            "minLength",
            "maxLength",
            "minItems",
            "maxItems",
            "anyOf",
        )
        if k in node
    }
    rendered = canonical(constraints)
    if constraints and len(rendered) <= 200:
        return rendered
    return "Follow the complete constraints in output_contract.schema at this path."


def schema_issues(error: ValidationError) -> list[dict[str, Any]]:
    fields = set(Draft.model_fields)
    for model in (Candidate, Claim, ClaimObject, ObservationOperand, CausalEdge):
        fields.update(model.model_fields)
    result = []
    for detail in error.errors(include_input=False, include_url=False)[:16]:
        code = detail["type"]
        path = [p if isinstance(p, int) or p in fields else "unknown_field" for p in detail["loc"]]
        rule = str(detail.get("ctx", {}).get("error", ""))
        category = "contract_violation"
        expected = "Follow output_contract.schema constraints at this path."
        if rule in RULES:
            code, expected = rule, RULES[rule]
            category = rule if rule in ("incomplete_claims", "incomplete_alternative") else category
        elif code == "json_invalid":
            category, expected = (
                "invalid_json",
                "Return one complete JSON object without markdown fences.",
            )
        elif code == "missing":
            category, expected = (
                "missing_required_field",
                "Include this required field from output_contract.schema.",
            )
        elif code == "extra_forbidden":
            category, expected = (
                "unexpected_field",
                "Remove the unexpected field. Only schema properties are allowed.",
            )
        elif code == "literal_error":
            category, expected = (
                "invalid_enum",
                "Use exactly one of the enum values at this schema path.",
            )
        elif code.startswith("uuid"):
            category, expected = (
                "invalid_evidence_reference",
                "Use a UUID from eligible_evidence_ids for citations.",
            )
        elif code.endswith(("_type", "_parsing")):
            category, expected = (
                "incorrect_field_type",
                "Use the JSON type specified at this schema path.",
            )
        if code not in RULES and code not in ("json_invalid", "extra_forbidden"):
            expected = expected_constraint(path)
        result.append(issue(category, code, path, expected))
    return result


def validate_draft(
    raw: str,
    evidence: dict[UUID, ToolResponse],
    *,
    foreign_evidence: Callable[[set[UUID]], set[UUID]] | None = None,
) -> tuple[Draft, list[dict[str, JsonValue]]]:
    """Validate links and shape only; semantic verification belongs to Phase 05."""
    if len(raw.encode()) > 24000:
        raise DraftRejected(
            [
                issue(
                    "contract_violation",
                    "draft_size",
                    [],
                    "Maximum draft size is 24000 UTF-8 bytes.",
                )
            ]
        )
    try:
        parsed = Draft.model_validate_json(raw)
        # Redact model text recursively before it can enter persistence/export.
        parsed = Draft.model_validate(sanitize(parsed.model_dump(mode="json")))
    except ValidationError as error:
        raise DraftRejected(schema_issues(error)) from None
    claims: list[dict[str, JsonValue]] = []
    references: list[tuple[list[UUID], list[str | int]]] = [
        (edge.evidence_ids, ["causal_edges", i, "evidence_ids"])
        for i, edge in enumerate(parsed.causal_edges)
    ]
    for i, candidate in enumerate(parsed.candidates):
        hypothesis_id = str(uuid4())
        for j, claim in enumerate(candidate.claims):
            references.append((claim.evidence_ids, ["candidates", i, "claims", j, "evidence_ids"]))
            claims.append(
                {
                    "claim_id": str(uuid4()),
                    "hypothesis_id": hypothesis_id,
                    "candidate_key": candidate.candidate_key,
                    "validation_state": "unverified",
                    "claim": claim.model_dump(mode="json"),
                }
            )
    unknown = {ref for refs, _ in references for ref in refs if ref not in evidence}
    foreign = foreign_evidence(unknown) if unknown and foreign_evidence else set()
    errors = []
    for refs, path in references:
        for index, ref in enumerate(refs):
            capture = evidence.get(ref)
            category = None
            if ref in foreign:
                category = "cross_investigation_citation"
            elif capture is None:
                category = "invalid_evidence_reference"
            elif capture.status not in ("ok", "partial") or not capture.facts:
                category = "unavailable_evidence_reference"
            if category:
                errors.append(
                    issue(
                        category,
                        category,
                        [*path, index],
                        "Cite only this investigation's eligible_evidence_ids. "
                        "Otherwise identify missing evidence.",
                    )
                )
    if errors:
        raise DraftRejected(errors)
    return parsed, claims


def inconclusive(code: str) -> Draft:
    return Draft(
        outcome="inconclusive",
        summary="Investigation could not establish a supported candidate.",
        candidates=[],
        causal_edges=[],
        missing_evidence=[code],
        limitations=["Phase 04 draft only; semantic verification and confidence remain deferred."],
    )
