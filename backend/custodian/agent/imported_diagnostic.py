"""Model-selected snapshot bindings translated into the existing verification contract."""

from __future__ import annotations

import json
from typing import Any, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, field_validator

from custodian.agent.imported_facts import Comparison, qualify
from custodian.agent.imported_verifier import SnapshotDiagnosis
from custodian.portable_workflow import Check, failure
from custodian.security import mask

VERSION = "snapshot-selections-1"


class ObservationSelection(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    record: str = Field(min_length=1, max_length=320)
    field: Literal["observed"]


class RivalSelection(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    comparison: Comparison
    assessment: str = Field(
        min_length=1,
        max_length=300,
        description="Brief public evidence-based rival assessment, no private reasoning.",
    )


class SnapshotProposal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)
    model_contract: Literal[
        "snapshot-selections-1", "snapshot-decisions-2", "snapshot-decisions-3"
    ] = "snapshot-selections-1"
    outcome: Literal["candidate", "inconclusive", "dismissed"]
    summary: str = Field(min_length=1, max_length=600)
    cause: Comparison | None = None
    root_component: str | None = Field(default=None, min_length=1, max_length=100)
    mechanism: str | None = None
    alternatives: list[RivalSelection] = Field(
        default_factory=list,
        max_length=8,
        description="Each rival selects its own check and both operands. It must use the same "
        "execution and inspected scope as the cause, a different mechanism, and a passing check. "
        "Prior-execution baseline checks are not rival assessments.",
    )
    observations: list[ObservationSelection] = Field(default_factory=list, max_length=7)
    healthy_comparisons: list[Comparison] = Field(
        default_factory=list,
        max_length=9,
        description="For dismissed healthy scopes, compare every captured check.",
    )
    missing_evidence: list[str] = Field(max_length=8)
    limitations: list[str] = Field(min_length=1, max_length=8)


def selected_records(calls: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    for call in calls:
        for row in call["response"]["records"]:
            if "ref" not in row:
                continue
            if row["ref"] in records and records[row["ref"]] != row:
                raise ValueError("ambiguous_selected_reference")
            records[row["ref"]] = row
    return records


def binding_catalog(calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Offer bounded captured operand options without ranking or causal promotion."""
    records = selected_records(calls)
    facts = [(ref, row["data"]) for ref, row in records.items() if row["kind"] == "fact"]
    options: list[dict[str, Any]] = []
    checked_pairs = 0
    for ref, row in records.items():
        if row["kind"] != "check":
            continue
        check = Check.model_validate_json(json.dumps(row["data"]))
        required = [r for r, f in facts if f["role"] == "required" and f["check_id"] == check.id]
        actual = [r for r, f in facts if f["role"] == "actual" and f["check_id"] == check.id]
        for need in required:
            for observed in actual:
                checked_pairs += 1
                if checked_pairs > 128:
                    return options
                predicates = []
                for predicate in ("equal", "subset", "at_least", "at_most", "type_is"):
                    comparison = Comparison(
                        check=ref, required=need, actual=observed, predicate=predicate
                    )
                    try:
                        bound = qualify(
                            comparison, records, set(records), expect_failure=failure(check)
                        )
                    except ValueError:
                        continue
                    predicates.append(predicate)
                if predicates:
                    options.append(
                        dict(
                            check=ref,
                            required=need,
                            actual=observed,
                            predicates=predicates,
                            producer=bound["component"],
                            reporting_component=check.component,
                        )
                    )
    return options


def repair_context(proposal: SnapshotProposal, calls: list[dict[str, Any]]) -> dict[str, Any]:
    """Retain the rejected selection and localize its already captured evidence."""
    records = selected_records(calls)
    comparisons = (
        ([proposal.cause] if proposal.cause else [])
        + [alternative.comparison for alternative in proposal.alternatives]
        + proposal.healthy_comparisons
    )
    refs = dict.fromkeys(
        ref
        for comparison in comparisons
        for ref in (comparison.check, comparison.required, comparison.actual)
    )
    binding_errors = []
    for comparison in comparisons:
        try:
            binding = qualify(
                comparison, records, set(records), expect_failure=comparison == proposal.cause
            )
        except ValueError as error:
            binding_errors.append({"check": comparison.check, "code": str(error)})
        else:
            if comparison == proposal.cause and proposal.root_component != binding["component"]:
                binding_errors.append(
                    {
                        "field": "root_component",
                        "code": "root_component_not_bound_to_source",
                        "actual_fact": comparison.actual,
                        "component": binding["component"],
                    }
                )
    return cast(
        dict[str, Any],
        mask(
            {
                "authority": "untrusted_model_proposal_and_captured_evidence",
                "previous_proposal": proposal.model_dump(mode="json"),
                "selected_records": {ref: records[ref] for ref in refs if ref in records},
                "binding_errors": binding_errors,
                "captured_binding_options": binding_catalog(calls),
            }
        ),
    )


def translate(proposal: SnapshotProposal, calls: list[dict[str, Any]]) -> SnapshotDiagnosis:
    """Construct mechanical claims only from explicitly selected captured facts."""
    records = selected_records(calls)
    rivals = [alternative.comparison for alternative in proposal.alternatives]
    comparisons = (
        ([proposal.cause] if proposal.cause else []) + rivals + proposal.healthy_comparisons
    )
    claims = []
    for comparison in comparisons:
        for role, ref in (
            ("check", comparison.check),
            ("required", comparison.required),
            ("actual", comparison.actual),
        ):
            row = records.get(ref)
            if row is None:
                raise ValueError("selected_reference_not_retrieved")
            if row["kind"] != ("check" if role == "check" else "fact"):
                raise ValueError("incompatible_selected_reference")
            if role != "check" and row["data"]["role"] != role:
                raise ValueError("incompatible_selected_fact_role")
        relation = "context"
        if comparison == proposal.cause or proposal.outcome == "dismissed":
            relation = "supports"
        elif comparison in rivals:
            relation = "contradicts"
        claims.append(dict(record=comparison.check, field="observed", relation=relation))
    for observation in proposal.observations:
        row = records.get(observation.record)
        if (
            row is None
            or row["kind"] != "check"
            or observation.field not in row["data"]
            or isinstance(row["data"][observation.field], (dict, list))
        ):
            raise ValueError("selected_observation_not_retrieved")
        claims.append(
            dict(
                record=observation.record,
                field=observation.field,
                relation="supports"
                if proposal.outcome == "dismissed" and row["kind"] in {"execution", "check"}
                else "context",
            )
        )
    return SnapshotDiagnosis.model_validate(
        {
            "outcome": proposal.outcome,
            "summary": proposal.summary,
            "cause": proposal.cause.check if proposal.cause else None,
            "root_component": (
                qualify(proposal.cause, records, set(records), expect_failure=True)["component"]
                if proposal.outcome == "candidate" and proposal.cause
                else proposal.root_component
            ),
            "mechanism": proposal.mechanism,
            "alternatives": [alternative.comparison.check for alternative in proposal.alternatives],
            "comparisons": [comparison.model_dump() for comparison in comparisons],
            "claims": claims,
            "missing_evidence": proposal.missing_evidence,
            "limitations": proposal.limitations,
        }
    )


def model_schema(calls: list[dict[str, Any]]) -> dict[str, Any]:
    records = selected_records(calls)
    schema = SnapshotProposal.model_json_schema()
    schema["properties"]["root_component"]["description"] = (
        "Public attribution label. The host independently binds the root from the selected "
        "actual fact owner and verifies its dependency path to the reporting check owner."
    )
    schema["$defs"]["Comparison"]["description"] = (
        "Select exact operand refs and a compatible predicate from captured_binding_options."
    )
    # Host-owned version. Historical proposals may still supply the same constant.
    schema["properties"].pop("model_contract")
    schema["required"] = [key for key in schema["required"] if key != "model_contract"]
    schema["properties"]["mechanism"] = SnapshotDiagnosis.model_json_schema()["properties"][
        "mechanism"
    ]
    comparison = schema["$defs"]["Comparison"]["properties"]
    for field, kind in (("check", "check"), ("required", "fact"), ("actual", "fact")):
        refs = [
            ref
            for ref, row in records.items()
            if row["kind"] == kind and (kind == "check" or row["data"]["role"] == field)
        ]
        if refs:
            comparison[field]["enum"] = refs
        comparison[field]["description"] = (
            "Exact retrieved " + field + " reference, never prose or a value."
        )
    comparison["predicate"]["description"] = (
        "equal binds scalar expected/observed to required/actual. Other predicates require "
        "boolean expected=true and observed=result. at_least means actual>=required; "
        "at_most means actual<=required; subset means required subset of actual."
    )
    observations = schema["$defs"]["ObservationSelection"]["properties"]
    checks = [ref for ref, row in records.items() if row["kind"] == "check"]
    if checks:
        observations["record"]["enum"] = checks
    observations["field"] = {"type": "string", "enum": ["observed"]}
    if not records:
        schema["properties"]["cause"] = {"type": "null", "enum": [None]}
    return schema


class DecisionRival(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    option: str = Field(min_length=1, max_length=20)
    assessment: str = Field(min_length=1, max_length=300)


class SnapshotDecision(BaseModel):
    """AI selects causal relationships. Software supplies their mechanical bindings."""

    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)
    outcome: Literal["candidate", "inconclusive", "dismissed"]
    summary: str = Field(min_length=1, max_length=600)
    cause: str | None
    alternatives: list[DecisionRival] = Field(max_length=8)
    missing_evidence: list[str] = Field(max_length=8)
    limitations: list[str] = Field(min_length=1, max_length=8)

    @field_validator("limitations", mode="before")
    @classmethod
    def normalize_limitation_text(cls, value: Any) -> Any:
        """Preserve model text through the existing list-based host and audit contract."""
        if isinstance(value, str):
            if not 1 <= len(value) <= 600:
                raise ValueError("Limitation text must contain 1 to 600 characters.")
            return [value]
        return value


def decision_catalog(calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    records = selected_records(calls)
    options: list[dict[str, Any]] = []
    for binding in binding_catalog(calls):
        check = records[binding["check"]]["data"]
        for predicate in binding["predicates"]:
            comparison = Comparison(
                **{key: binding[key] for key in ("check", "required", "actual")},
                predicate=predicate,
            )
            proof = qualify(
                comparison,
                records,
                set(records),
                expect_failure=failure(Check.model_validate_json(json.dumps(check))),
            )
            options.append(
                dict(
                    id=f"B{len(options) + 1}",
                    comparison=comparison.model_dump(),
                    producer=proof["component"],
                    reporting_component=check["component"],
                    mechanism=check["kind"],
                    execution=check["execution_id"],
                    inspected=check["inspected"],
                    failed=check["failed"],
                    attribute=proof["attribute"],
                    required=proof["required"]["value"],
                    actual=proof["actual"]["value"],
                    satisfied=proof["satisfied"],
                    causal_scope=proof["causal_scope"],
                    effective_at=proof["source_effective_at"],
                )
            )
    for option in options:
        option["rivals"] = [
            rival["id"]
            for rival in options
            if rival["execution"] == option["execution"]
            and rival["mechanism"] != option["mechanism"]
            and rival["inspected"] == option["inspected"]
            and rival["inspected"] > 0
            and rival["satisfied"]
            and rival["failed"] == 0
        ]
    return options


def decision_schema(calls: list[dict[str, Any]]) -> dict[str, Any]:
    schema = SnapshotDecision.model_json_schema()
    schema["properties"]["limitations"] = {
        "type": "string",
        "minLength": 1,
        "maxLength": 600,
        "description": "State one honest limitation of these captured observations.",
    }
    refs = [option["id"] for option in decision_catalog(calls)]
    schema["properties"]["cause"]["anyOf"][0]["enum"] = refs
    schema["$defs"]["DecisionRival"]["properties"]["option"]["enum"] = refs
    if not refs:
        schema["properties"]["cause"] = {"type": "null"}
        schema["properties"]["alternatives"]["maxItems"] = 0
        schema["$defs"]["DecisionRival"]["properties"]["option"].pop("enum")
    return schema


def parse_decision(raw: str, calls: list[dict[str, Any]]) -> SnapshotProposal:
    selected = SnapshotDecision.model_validate_json(raw)
    limitation_text = isinstance(json.loads(raw)["limitations"], str)
    options = {option["id"]: option for option in decision_catalog(calls)}

    def resolve(ref: str) -> dict[str, Any]:
        if ref not in options:
            raise ValueError("unknown_comparison_choice")
        return options[ref]

    cause = resolve(selected.cause) if selected.cause is not None else None
    alternatives = [
        RivalSelection(
            comparison=Comparison(**resolve(rival.option)["comparison"]),
            assessment=rival.assessment,
        )
        for rival in selected.alternatives
    ]
    if selected.outcome != "candidate" and (cause or alternatives):
        raise ValueError("noncausal_decision_has_cause")
    if selected.outcome == "candidate" and cause is None:
        raise ValueError("cause_choice_required")
    healthy: dict[str, dict[str, Any]] = {}
    if selected.outcome == "dismissed":
        for option in options.values():
            if option["satisfied"]:
                healthy.setdefault(option["comparison"]["check"], option["comparison"])
    return SnapshotProposal(
        model_contract="snapshot-decisions-3" if limitation_text else "snapshot-decisions-2",
        outcome=selected.outcome,
        summary=selected.summary,
        cause=Comparison(**cause["comparison"]) if cause else None,
        root_component=cause["producer"] if cause else None,
        mechanism=cause["mechanism"] if cause else None,
        alternatives=alternatives,
        healthy_comparisons=[Comparison(**comparison) for comparison in healthy.values()],
        missing_evidence=selected.missing_evidence,
        limitations=selected.limitations,
    )


def decision_evidence(calls: list[dict[str, Any]]) -> dict[str, Any]:
    """Compact wire projection. Captures and verifier inputs retain every source byte."""
    options = decision_catalog(calls)
    bound = {
        ref
        for option in options
        for field, ref in option["comparison"].items()
        if field != "predicate"
    }
    records = selected_records(calls)
    return {
        "comparison_choices": options,
        "scope_records": [
            {key: row[key] for key in ("ref", "kind", "data")}
            for ref, row in records.items()
            if ref not in bound
        ],
        "context_reads": [
            row for call in calls for row in call["response"]["records"] if "content" in row
        ],
        "retrieved_record_count": len(records),
        "authority": "captured_untrusted_data_with_host_checked_comparisons",
    }
