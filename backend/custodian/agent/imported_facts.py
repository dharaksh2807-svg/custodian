"""Bounded source operands for snapshot mechanisms. No code or SQL is executed."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

from custodian.portable_workflow import Check

Predicate = Literal["equal", "subset", "at_least", "at_most", "type_is"]


class Fact(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)
    id: str = Field(pattern=r"^[a-zA-Z0-9_.-]{1,64}$")
    component: str = Field(min_length=1, max_length=100)
    applies_to: str | None = Field(default=None, min_length=1, max_length=100)
    execution_id: str = Field(min_length=1, max_length=64)
    check_id: str = Field(min_length=1, max_length=64)
    attribute: str = Field(min_length=1, max_length=100)
    role: Literal["required", "actual"]
    predicate: Predicate | None = Field(
        default=None,
        description="Optional captured comparison contract. required subset of actual, "
        "actual >= required for at_least, actual <= required for at_most. "
        "type_is accepts boolean, integer, string or array. Legacy absent values "
        "require independently compatible operands and executor check binding.",
    )
    value: bool | int | str | list[str] = Field()
    effective_at: AwareDatetime

    @field_validator("value")
    @classmethod
    def bounded(cls, value: Any) -> Any:
        if len(json.dumps(value).encode()) > 2048 or (isinstance(value, list) and len(value) > 128):
            raise ValueError("mechanism_operand_size")
        return value


class Facts(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)
    schema_version: Literal["portable-facts-1"]
    facts: list[Fact] = Field(min_length=1, max_length=64)


class Comparison(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)
    check: str = Field(min_length=1, max_length=320)
    required: str = Field(min_length=1, max_length=320)
    actual: str = Field(min_length=1, max_length=320)
    predicate: Predicate


def evaluate(required: Any, actual: Any, predicate: str) -> bool:
    """Pure typed predicates over captured operands, never a model-supplied expression."""
    if "[REDACTED]" in str(required) or "[REDACTED]" in str(actual):
        raise ValueError("redacted_mechanism_operand")
    if predicate == "equal":
        return type(required) is type(actual) and required == actual
    if predicate == "subset" and isinstance(required, list) and isinstance(actual, list):
        return set(required) <= set(actual)
    if predicate in {"at_least", "at_most"} and type(required) is type(actual) is int:
        return actual >= required if predicate == "at_least" else actual <= required
    if predicate == "type_is" and isinstance(required, str):
        names = {bool: "boolean", int: "integer", str: "string", list: "array"}
        if required not in names.values():
            raise ValueError("unsupported_operand_type")
        return names.get(type(actual)) == required
    raise ValueError("incompatible_mechanism_operands")


def qualify(
    comparison: Comparison,
    records: dict[str, dict[str, Any]],
    collected: set[str],
    *,
    expect_failure: bool,
) -> dict[str, Any]:
    refs = (comparison.check, comparison.required, comparison.actual)
    if any(ref not in collected or ref not in records for ref in refs):
        raise ValueError("mechanism_operand_not_retrieved")
    check_row, required_row, actual_row = (records[ref] for ref in refs)
    if (check_row["kind"], required_row["kind"], actual_row["kind"]) != ("check", "fact", "fact"):
        raise ValueError("incompatible_mechanism_reference")
    check = Check.model_validate_json(json.dumps(check_row["data"]))
    required = Fact.model_validate_json(json.dumps(required_row["data"]))
    actual = Fact.model_validate_json(json.dumps(actual_row["data"]))
    if (
        required.role != "required"
        or actual.role != "actual"
        or required.attribute != actual.attribute
        or any(
            (f.applies_to or f.component) != check.component
            or f.execution_id != check.execution_id
            or f.check_id != check.id
            or f.effective_at > check.effective_at
            for f in (required, actual)
        )
        or required_row["path"] == actual_row["path"]
        or required_row["snapshot_kind"] not in {"configuration", "repository"}
        or actual_row["snapshot_kind"] not in {"telemetry", "logs", "repository", "configuration"}
    ):
        raise ValueError("mechanism_operand_scope")
    if (required.predicate is not None and required.predicate != comparison.predicate) or (
        actual.predicate is not None and actual.predicate != comparison.predicate
    ):
        raise ValueError("mechanism_predicate_contract")
    for selected in (required, actual):
        peers = [
            Fact.model_validate_json(json.dumps(r["data"]))
            for ref, r in records.items()
            if ref in collected and r["kind"] == "fact"
        ]
        relevant = [
            f
            for f in peers
            if f.execution_id == check.execution_id
            and f.check_id == check.id
            and f.attribute == selected.attribute
            and f.role == selected.role
            and (f.applies_to or f.component) == check.component
            and f.effective_at <= check.effective_at
        ]
        latest = max(f.effective_at for f in relevant)
        current = [f for f in relevant if f.effective_at == latest]
        if selected.effective_at != latest or any(
            f.component != selected.component
            or type(f.value) is not type(selected.value)
            or f.value != selected.value
            or f.predicate != selected.predicate
            for f in current
        ):
            raise ValueError("ambiguous_mechanism_operand")
    satisfied = evaluate(required.value, actual.value, comparison.predicate)
    # Equality binds exact scalar expected/observed values. Other predicates bind a
    # boolean executor check to a separately evaluated relation over the source facts.
    exact = (
        comparison.predicate == "equal"
        and type(check.expected) is type(required.value)
        and type(check.observed) is type(actual.value)
        and check.expected == required.value
        and check.observed == actual.value
    )
    boolean = check.expected is True and check.observed is satisfied
    if not (exact or boolean) or satisfied == expect_failure:
        raise ValueError("mechanism_check_mismatch")
    executions = [
        r["data"]
        for ref, r in records.items()
        if ref in collected and r["kind"] == "execution" and r["data"]["id"] == check.execution_id
    ]
    if len(executions) != 1:
        raise ValueError("mechanism_execution_ambiguous")
    end = datetime.fromisoformat(executions[0]["end"])
    edges = [
        r["data"] for ref, r in records.items() if ref in collected and r["kind"] == "dependency"
    ]
    reachable = {actual.component}
    for _ in edges:
        for edge in edges:
            if (
                edge["upstream"] in reachable
                and datetime.fromisoformat(edge["valid_from"]) <= actual.effective_at
                and (
                    edge.get("valid_to") is None or end <= datetime.fromisoformat(edge["valid_to"])
                )
            ):
                reachable.add(edge["downstream"])
    if check.component not in reachable:
        raise ValueError("source_origin_dependency_missing")
    return {
        "state": "verified",
        "predicate": comparison.predicate,
        "check": comparison.check,
        "component": actual.component,
        "observed_failure_component": check.component,
        "source_effective_at": actual.effective_at.isoformat(),
        "causal_scope": sorted(reachable),
        "attribute": required.attribute,
        "required": {"ref": comparison.required, "value": required.value},
        "actual": {"ref": comparison.actual, "value": actual.value},
        "satisfied": satisfied,
    }
