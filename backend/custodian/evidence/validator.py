"""Allowlisted observation predicates over canonical captures, without model authority."""

from __future__ import annotations

from dataclasses import dataclass
from statistics import median
from typing import Any, Literal

from custodian.agent.contracts import Claim
from custodian.evidence.ledger import EvidenceSnapshot, Observation, utc
from custodian.monitor.detector import CONFIGURATIONS

State = Literal["verified", "contradicted", "unverified", "invalid"]
IDENTITIES = {
    "metric": "metric_id",
    "run": "pipeline_run_id",
    "count": "pipeline_run_id",
    "quality": "pipeline_run_id",
    "change": "change_id",
    "log": "log_id",
    "edge": "edge_id",
    "sample": "record_id",
    "contract": "record_id",
    "requests": "record_id",
    "mapping": "record_id",
}
COUNT_FIELDS = frozenset(
    (
        "numerator",
        "denominator",
        "upstream_count",
        "downstream_count",
        "distinct_count",
        "rejected_count",
        "duplicate_count",
        "backlog_count",
        "accepted_count",
        "filtered_or_unemitted_count",
        "reported_window_output",
        "input_count",
        "output_count",
        "total",
        "violations",
        "retries",
    )
)
TIME_FIELDS = frozenset(
    (
        "effective_at",
        "start",
        "end",
        "bucket_start",
        "bucket_end",
        "event_at",
        "ingested_at",
        "occurred_at",
        "first_429_at",
        "first_violation_at",
    )
)


def numeric(value: Any) -> bool:
    return type(value) in (int, float)


def component(observation: Observation) -> str | None:
    fact = observation.fact
    value = fact.get("component", fact.get("component_id", observation.reference["component_id"]))
    return str(value) if value is not None else None


def identity(observation: Observation) -> str | None:
    value = observation.fact.get(IDENTITIES.get(observation.fact["kind"], ""))
    return str(value) if value is not None else None


@dataclass(frozen=True)
class ClaimVerification:
    state: State
    reason: str
    statement: str = ""
    observation_keys: tuple[str, ...] = ()
    evidence_ids: tuple[str, ...] = ()


def detector_config(snapshot: EvidenceSnapshot) -> dict[str, Any] | None:
    config = snapshot.data.get("signal", {}).get("basis", {}).get("config", {})
    fixed = {k: v for k, v in config.items() if k not in ("windows", "z")}
    policy = CONFIGURATIONS.get(config.get("version"), {})
    expected = {k: v for k, v in policy.items() if k not in ("windows", "z")}
    if (
        not policy
        or fixed != expected
        or type(config.get("windows")) is not int
        or not 4 <= config["windows"] <= 60
        or not numeric(config.get("z"))
        or not 1 <= config["z"] <= 10
    ):
        return None
    return dict(config)


def recorded_baseline(snapshot: EvidenceSnapshot, observation: Observation) -> float | None:
    data, fact = snapshot.data, observation.fact
    signal = data.get("signal", {})
    config = detector_config(snapshot)
    history = signal.get("basis", {}).get("history_ids", [])
    if (
        config is None
        or signal.get("threshold_version") != config["version"]
        or signal.get("metric_name") != fact["name"]
        or signal.get("component_id") != fact["component"]
        or len(history) != config["windows"]
        or len(set(history)) != len(history)
    ):
        return None
    found = {}
    for window in data.get("baseline_windows", []):
        if (
            window["configuration"] != config
            or window["threshold_version"] != config["version"]
            or window["source_run_id"] != snapshot.scope.source_run_id
            or utc(window["observed_at"]) > snapshot.scope.cutoff
        ):
            return None
        for point in window["metrics"]:
            if point["metric_id"] not in history:
                continue
            if (
                point["metric_id"] in found
                or not point["complete"]
                or not numeric(point["value"])
                or point["name"] != fact["name"]
                or point["component"] != fact["component"]
                or point["unit"] != fact["unit"]
                or utc(point["end"]) > utc(signal["window_start"])
                or not utc(point["start"]) < utc(point["end"])
                or utc(window["bucket_start"]) != utc(point["start"])
                or utc(window["bucket_end"]) != utc(point["end"])
            ):
                return None
            found[point["metric_id"]] = point["value"]
    if set(found) != set(history):
        return None
    center = float(median(found.values()))
    return (
        center
        if (
            center == signal.get("basis", {}).get("baseline")
            and signal.get("baseline") == signal.get("baseline_storage_projection")
        )
        else None
    )


def comparator(snapshot: EvidenceSnapshot, observation: Observation, value: Any) -> bool:
    config = detector_config(snapshot)
    if config is None or not numeric(value):
        return False
    field = {
        "completeness_ratio": "completeness",
        "rejection_rate": "rate",
        "duplicate_rate": "rate",
        "source_429_rate": "rate",
        "invalid_sequence_rate": "invalid_sequence_rate",
        "freshness_lag_s": "freshness_s",
    }.get(observation.fact["name"])
    if field and value == config[field]:
        return True
    return bool(value == recorded_baseline(snapshot, observation))


def operand_check(
    claim: Claim, observations: tuple[Observation, ...], fields: tuple[str, str]
) -> tuple[State | None, str]:
    operands = claim.object.operands
    if operands is None:
        return "unverified", "explicit_operands_missing"
    for operand, field in zip(operands, fields, strict=True):
        if operand.field != field or not numeric(operand.value):
            return "invalid", "operand_type_or_field"
        matches = [
            o
            for o in observations
            if identity(o) == str(operand.record_id)
            and field in o.fact
            and (operand.observation_key is None or o.key == operand.observation_key)
        ]
        if len(matches) != 1:
            return "unverified", "operand_identity_ambiguous"
        actual = matches[0].fact[field]
        if not numeric(actual):
            return "unverified", "operand_unavailable"
        if operand.value != actual:
            return "contradicted", "operand_mismatch"
    return None, ""


def verify_claim(claim: Claim, snapshot: EvidenceSnapshot) -> ClaimVerification:
    cited = tuple(str(e) for e in claim.evidence_ids)
    integrity = snapshot.integrity
    if any(e not in integrity for e in cited):
        return ClaimVerification("invalid", "foreign_or_missing_evidence")
    if any(not integrity[e].eligible for e in cited):
        return ClaimVerification("unverified", "ineligible_capture")
    if claim.object.record_id is None:
        return ClaimVerification("unverified", "record_identity_missing")
    observations = tuple(o for o in snapshot.observations if set(cited) & set(o.evidence_ids))
    selected = [
        o
        for o in observations
        if identity(o) == str(claim.object.record_id)
        and (claim.object.observation_key is None or o.key == claim.object.observation_key)
        and (
            claim.object.field in o.fact
            or (o.fact["kind"] == "metric" and claim.object.field == o.fact["name"])
            or (
                claim.predicate == "count_ratio"
                and o.fact["kind"] == "count"
                and claim.object.field == "ratio"
            )
        )
        and (
            component(o) == claim.subject
            or (
                o.fact["kind"] == "edge"
                and claim.subject in (o.fact["upstream_id"], o.fact["downstream_id"])
            )
        )
    ]
    if len(selected) != 1:
        return ClaimVerification("unverified", "record_or_component_ambiguous")
    observation = selected[0]
    fact = observation.fact
    field = claim.object.field
    try:
        state, reason = evaluate(claim, observation, observations, snapshot)
    except (ValueError, TypeError, KeyError, ArithmeticError):
        state, reason = "invalid", "malformed_predicate_operands"
    sentence = ""
    if state in ("verified", "contradicted"):
        # Values are allowlisted structured fields. Proposed prose is never rendered here.
        actual = fact.get(field, fact.get("value") if fact["kind"] == "metric" else None)
        if claim.predicate == "count_ratio" and fact["kind"] == "count":
            actual = (
                fact["downstream_count"] / fact["upstream_count"]
                if fact["upstream_count"]
                else None
            )
        sentence = f"{component(observation) or 'dependency'} {fact['kind']} {field} = {actual}."
        if field in ("sanitized_diff", "sanitized_message"):
            sentence = (
                f"{component(observation)} has a captured {field} value matching the predicate."
            )
    return ClaimVerification(state, reason, sentence, (observation.key,), cited)


def evaluate(
    claim: Claim,
    observation: Observation,
    observations: tuple[Observation, ...],
    snapshot: EvidenceSnapshot,
) -> tuple[State, str]:
    fact = observation.fact
    field, value, compare = claim.object.field, claim.object.value, claim.object.comparison_value
    predicate = claim.predicate
    kind = fact["kind"]
    if predicate == "metric_value_observed" and kind == "metric":
        if field != "value" or not numeric(value) or compare is not None:
            return "invalid", "metric_type_or_field"
        if not observation.complete or not fact["complete"] or not numeric(fact["value"]):
            return "unverified", "metric_coverage"
        return (
            ("verified", "metric_value")
            if value == fact["value"]
            else ("contradicted", "metric_value_mismatch")
        )
    if predicate in ("metric_lt", "metric_gt") and kind == "metric":
        if field not in ("value", fact["name"]) or not numeric(value) or not numeric(compare):
            return "invalid", "metric_type_or_field"
        if fact["denominator"] is not None:
            state, reason = operand_check(claim, (observation,), ("numerator", "denominator"))
            if state:
                return state, reason
        if (
            not fact["complete"]
            or not numeric(fact["value"])
            or not comparator(snapshot, observation, compare)
        ):
            return "unverified", "metric_coverage_or_comparator"
        holds = fact["value"] < compare if predicate == "metric_lt" else fact["value"] > compare
        return (
            ("verified", "metric_comparison")
            if value == fact["value"] and holds
            else ("contradicted", "metric_comparison_mismatch")
        )
    if predicate == "count_equal":
        if compare is not None:
            return "unverified", "comparison_operand_unbound"
        if field not in COUNT_FIELDS or field not in fact or not numeric(value):
            return "invalid", "count_type_or_field"
        if fact[field] is None:
            return "unverified", "count_unavailable"
        if value == 0 and not observation.complete:
            return "unverified", "absence_requires_complete_coverage"
        return (
            ("verified", "count_equal")
            if value == fact[field]
            else ("contradicted", "count_mismatch")
        )
    if predicate in ("count_ratio", "count_delta") and kind in ("count", "quality"):
        fields = (
            ("violations", "total") if kind == "quality" else ("downstream_count", "upstream_count")
        )
        if field != ("ratio" if predicate == "count_ratio" else "delta") or not numeric(value):
            return "invalid", "arithmetic_field"
        if predicate == "count_ratio" and fact[fields[1]] == 0:
            return "unverified", "zero_denominator"
        state, reason = operand_check(claim, (observation,), fields)
        if state:
            return state, reason
        left, right = (fact[k] for k in fields)
        expected = left / right if predicate == "count_ratio" else left - right
        if compare is not None:
            return "unverified", "arithmetic_comparator_unbound"
        if expected == 0 and not observation.complete:
            return "unverified", "absence_requires_complete_coverage"
        return (
            ("verified", "matched_grain_arithmetic")
            if value == expected
            else ("contradicted", "arithmetic_mismatch")
        )
    if predicate == "precedes":
        operands = claim.object.operands
        if operands is None:
            return "unverified", "explicit_temporal_operands_missing"
        times = []
        clocks = []
        for operand in operands:
            matches = [
                o
                for o in observations
                if identity(o) == str(operand.record_id)
                and (operand.observation_key is None or o.key == operand.observation_key)
                and operand.field in TIME_FIELDS
                and operand.field in o.fact
            ]
            if len(matches) != 1:
                return "unverified", "temporal_identity_ambiguous"
            actual = matches[0].fact[operand.field]
            try:
                if utc(actual) != utc(operand.value):
                    return "contradicted", "temporal_operand_mismatch"
                times.append(utc(actual))
            except (ValueError, TypeError):
                return "invalid", "temporal_type"
            clocks.append("physical" if matches[0].fact["kind"] == "log" else "logical")
        if (
            str(operands[0].record_id) != str(claim.object.record_id)
            or operands[0].field != field
            or clocks[0] != clocks[1]
        ):
            return "unverified", "temporal_scope_or_clock"
        if utc(value) != times[0] or utc(compare) != times[1]:
            return "contradicted", "temporal_operand_mismatch"
        return (
            ("verified", "strict_precedence")
            if times[0] < times[1]
            else ("contradicted", "temporal_order")
        )
    allowed = {
        ("error_code_observed", "log"): {"event_code", "level"},
        ("error_code_observed", "run"): {"status"},
        ("rule_violation_observed", "quality"): {"rule_code", "violations", "detail_codes"},
        ("artifact_change_observed", "change"): {
            "artifact_id",
            "previous_artifact_id",
            "sha256",
            "version",
            "effective_at",
            "sanitized_diff",
        },
        ("rule_violation_observed", "contract"): {"mismatch_count", "differences"},
        ("rule_violation_observed", "mapping"): {"mismatch_count", "total"},
        ("artifact_change_observed", "mapping"): {
            "artifact_id",
            "contract_id",
            "contract_version",
            "expected_sha256",
            "valid_from",
        },
        ("artifact_change_observed", "contract"): {
            "artifact_id",
            "previous_artifact_id",
            "expected_sha256",
            "producer_manifest",
            "previous_manifest",
        },
        ("edge_observed", "edge"): {"upstream_id", "downstream_id", "relation"},
        ("sample_value_observed", "sample"): {
            "status",
            "source_version",
            "status_data_type",
            "contract_data_type",
            "event_at",
            "ingested_at",
        },
    }
    allowed_fields = allowed.get((predicate, kind))
    if allowed_fields is None:
        return "unverified", "unsupported_predicate_binding"
    if field not in allowed_fields:
        return "invalid", "unregistered_field"
    if compare is not None:
        return "unverified", "comparison_operand_unbound"
    if field == "sanitized_diff" and (fact.get("truncated") or not observation.complete):
        return "unverified", "truncated_artifact"
    if kind == "edge":
        effect = snapshot.data.get("signal", {}).get(
            "window_start", observation.reference["end_at"]
        )
        if not utc(fact["valid_from"]) <= utc(effect) or (
            fact["valid_to"] is not None and utc(fact["valid_to"]) <= utc(effect)
        ):
            return "contradicted", "edge_not_valid_at_effect"
    if field == "violations":
        if not numeric(value):
            return "invalid", "violation_type"
        if value == 0 and (not observation.complete or fact["total"] <= 0):
            return "unverified", "absence_requires_complete_population"
    actual = fact[field]
    if field in TIME_FIELDS:
        matches_value = utc(value) == utc(actual)
    else:
        matches_value = value in actual if field == "detail_codes" else value == actual
    return (
        ("verified", "exact_structured_observation")
        if matches_value
        else ("contradicted", "field_mismatch")
    )
