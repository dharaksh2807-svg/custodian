"""Revealed failure architecture regressions. Scripted selections, no provider calls."""

import json

import pytest
from custodian.agent.imported_diagnostic import (
    decision_catalog,
    decision_schema,
    parse_decision,
    translate,
)
from custodian.agent.imported_verifier import verify
from test_imported_investigation import selected_snapshot_proposal as selected_snapshot_proposal


def decision(options, *, outcome="candidate"):
    cause = next(item for item in options if not item["satisfied"])
    rival = next(item for item in options if item["id"] in cause["rivals"])
    return dict(
        outcome=outcome,
        summary="SCRIPTED selection of captured relationships",
        cause=cause["id"] if outcome == "candidate" else None,
        alternatives=[dict(option=rival["id"], assessment="Captured passing rival")]
        if outcome == "candidate"
        else [],
        missing_evidence=["Additional causal evidence"] if outcome == "inconclusive" else [],
        limitations=["Deterministic regression, no genuine AI qualification"],
    )


def test_context_bound_choice_constructs_exact_predicate_and_source_owner(
    selected_snapshot_proposal,
):
    adapter, calls, _ = selected_snapshot_proposal
    options = decision_catalog(calls)
    selected = parse_decision(json.dumps(decision(options)), calls)
    result = verify(adapter.bundle, calls, translate(selected, calls))
    assert result["outcome"] == "diagnosed"
    cause = next(option for option in options if option["id"] == decision(options)["cause"])
    assert selected.root_component == cause["producer"]
    assert selected.cause.predicate == cause["comparison"]["predicate"]
    assert result["mechanism_comparisons"][0]["state"] == "verified"


def test_choice_schema_omits_mechanical_model_fields(selected_snapshot_proposal):
    _, calls, _ = selected_snapshot_proposal
    schema = decision_schema(calls)
    assert not {"root_component", "mechanism", "observations", "healthy_comparisons"} & set(
        schema["properties"]
    )
    assert "Comparison" not in schema.get("$defs", {})
    assert schema["properties"]["cause"]["anyOf"][0]["enum"]


def test_decision_wire_uses_required_limitation_text_without_array_minimum(
    selected_snapshot_proposal,
):
    adapter, calls, _ = selected_snapshot_proposal
    assert decision_schema(calls)["properties"]["limitations"]["type"] == "string"
    payload = decision(decision_catalog(calls))
    payload["limitations"] = "Captured snapshots cannot establish current cloud state."
    selected = parse_decision(json.dumps(payload), calls)
    assert selected.limitations == [payload["limitations"]]
    assert selected.model_contract == "snapshot-decisions-3"
    assert verify(adapter.bundle, calls, translate(selected, calls))["outcome"] == "diagnosed"


@pytest.mark.parametrize(
    "limitations", ["", "x" * 601, []], ids=["empty_text", "long_text", "empty_list"]
)
def test_decision_limitations_remain_mandatory(selected_snapshot_proposal, limitations):
    from pydantic import ValidationError

    _, calls, _ = selected_snapshot_proposal
    payload = decision(decision_catalog(calls))
    payload["limitations"] = limitations
    with pytest.raises(ValidationError):
        parse_decision(json.dumps(payload), calls)


def test_legacy_limitation_lists_keep_their_original_supported_text_range(
    selected_snapshot_proposal,
):
    _, calls, _ = selected_snapshot_proposal
    payload = decision(decision_catalog(calls))
    payload["limitations"] = ["Captured historical limitation. " * 30]
    selected = parse_decision(json.dumps(payload), calls)
    assert selected.limitations == payload["limitations"]
    assert selected.model_contract == "snapshot-decisions-2"


@pytest.mark.parametrize("field", ["cause", "alternative"])
def test_foreign_choice_cannot_acquire_a_binding(selected_snapshot_proposal, field):
    _, calls, _ = selected_snapshot_proposal
    payload = decision(decision_catalog(calls))
    if field == "cause":
        payload["cause"] = "foreign"
    else:
        payload["alternatives"][0]["option"] = "foreign"
    with pytest.raises(ValueError, match="unknown_comparison_choice"):
        parse_decision(json.dumps(payload), calls)


def test_inconclusive_selection_is_preserved(selected_snapshot_proposal):
    adapter, calls, _ = selected_snapshot_proposal
    selected = parse_decision(
        json.dumps(decision(decision_catalog(calls), outcome="inconclusive")), calls
    )
    result = verify(adapter.bundle, calls, translate(selected, calls))
    assert result["outcome"] == "inconclusive"
    assert result["root_cause"] is None
    assert result["missing_evidence"]


def test_small_complete_sequence_population_emits_while_missing_population_is_unknown():
    from dataclasses import replace

    from custodian.monitor.detector import decide
    from test_detector import baseline, points

    for denominator, numerator, value, expected in [
        (10, 10, 1, "real_incident"),
        (10, 0, 0, "normal"),
        (0, 0, None, "unknown"),
        (10, 1, 0.1, "normal"),
    ]:
        inputs = [
            replace(point, denominator=denominator, numerator=numerator, value=value)
            if point.name == "invalid_sequence_rate"
            else point
            for point in points(12)
        ]
        result = next(
            d for d in decide(inputs, baseline(), 90) if d.metric == "invalid_sequence_rate"
        )
        assert result.classification == expected


def test_request_throttle_and_intake_volume_share_incident_but_sequence_remains_separate():
    from custodian.monitor.service import correlates

    edges = [
        dict(upstream_id="external", downstream_id="intake"),
        dict(upstream_id="intake", downstream_id="mart"),
    ]
    cluster = dict(component="external", metric="source_429_rate")
    assert correlates(cluster, "intake", "ingestion_count", edges)
    assert not correlates(cluster, "mart", "invalid_sequence_rate", edges)
    assert not correlates(cluster, "unrelated", "ingestion_count", edges)


def test_native_short_selections_compile_to_identical_verified_claims():
    from custodian.agent.diagnostic import parse_proposal
    from custodian.agent.diagnostic import translate as native_translate
    from test_diagnostic_interface import interface_case

    proposal, catalog, context, _ = interface_case()
    choices = catalog.observations(context)
    payload = proposal.model_dump(mode="json")
    for hypothesis in payload["hypotheses"].values():
        if hypothesis is None:
            continue
        for kind, claims in hypothesis["claims"].items():
            for claim in claims:
                if kind == "temporal":
                    for side in ("cause", "effect"):
                        ref = claim[side]
                        claim[side] = next(
                            key
                            for key, value in choices.items()
                            if value == dict(fact=ref["fact"], field=ref["time"], test="time")
                        )
                else:
                    fact = claim.pop("fact")
                    claim["observation"] = next(
                        key
                        for key, value in choices.items()
                        if value["fact"] == fact
                        and value["field"] + " " + value["test"] == claim["observation"]
                    )
    compiled = parse_proposal(json.dumps(payload), catalog, context)
    assert native_translate(compiled, catalog, context) == native_translate(
        proposal, catalog, context
    )


def test_remediation_choice_binds_artifact_and_validation_to_captured_evidence():
    from custodian.remediation.engine import build_packet, compile_selection, validate_draft
    from test_remediation import context, draft

    source = context()
    source = source.model_copy(
        update={
            "evidence": [
                source.evidence[0].model_copy(
                    update={
                        "value": {
                            "kind": "change",
                            "component_id": "transform",
                            "artifact_id": "captured-artifact",
                            "sanitized_diff": "captured condition",
                        }
                    }
                )
            ]
        }
    )
    packet = json.loads(build_packet(source, select_interventions=True))
    assert packet["intervention_choices"]
    raw = draft().model_dump(mode="json")
    raw.pop("target_ids")
    raw.update(intervention_id="I1", validation_refs=["R1"], evidence_refs=["R1"])
    compiled = compile_selection(source, raw)
    result = validate_draft(source, compiled)
    assert result.target_ids == ["component:transform"]
    assert result.evidence_refs == ["native:one"]
    assert "Captured validation reference R1" in result.validation[-1]
    raw["validation_refs"] = ["R404"]
    with pytest.raises(ValueError, match="unsupported_validation_reference"):
        compile_selection(source, raw)


def test_remediation_choice_cannot_invent_an_intervention():
    from custodian.remediation.engine import compile_selection
    from test_remediation import context, draft

    raw = draft().model_dump(mode="json")
    raw.pop("target_ids")
    raw.update(intervention_id="I404", validation_refs=[])
    with pytest.raises(ValueError, match="unsupported_intervention"):
        compile_selection(context(), raw)


@pytest.mark.parametrize(
    "raw", ['{"outcome":', "[" * 11000 + "]" * 11000], ids=["truncated", "deeply_nested"]
)
def test_native_malformed_json_reaches_structured_repair_error(raw):
    from custodian.agent.diagnostic import parse_proposal
    from pydantic import ValidationError
    from test_diagnostic_interface import interface_case

    _, catalog, context, _ = interface_case()
    with pytest.raises(ValidationError):
        parse_proposal(raw, catalog, context)


def test_native_empty_catalog_schema_can_represent_honest_inconclusive():
    from custodian.agent.diagnostic import FactCatalog, model_schema

    def check(node):
        if isinstance(node, dict):
            assert node.get("enum") != []
            for value in node.values():
                check(value)
        if isinstance(node, list):
            for value in node:
                check(value)

    check(model_schema(FactCatalog([]), {}, compact_selections=True))
