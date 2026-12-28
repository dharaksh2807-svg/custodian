"""Captured mapping regressions and developer-authored variations, no live-model credit."""

import copy
import json
from pathlib import Path

import pytest
from custodian.agent.diagnostic import FactCatalog, packet
from custodian.agent.tool_contracts import ToolResponse


def captured_mapping():
    root = Path(__file__).resolve().parents[3]
    export = json.loads(
        (root / "submission/evidence/reliability-sprint/local-mapping-nullable.json").read_text()
    )
    captures = [ToolResponse.model_validate(e["facts"]) for e in export["evidence"]]
    context = export["investigation"]["context"]
    return captures, context


def test_mapping_packet_pairs_source_requirement_applied_rule_and_destination():
    captures, context = captured_mapping()
    catalog = FactCatalog(captures)
    wire = json.loads(packet(context, captures, "", [], compact_selections=True))
    comparisons = wire["mapping_comparisons"]
    created = next(c for c in comparisons if c["source_value"] == "created")
    assert created["required_destination"] == "created"
    assert created["observed_destination"] == "delivered" and created["count"] == 30
    assert created["applied_rule_destination"] == "delivered"
    assert catalog.resolve(created["mapping_fact"])["owner"] == "normalize_transform"
    assert catalog.resolve(created["change_fact"])["fact"]["kind"] == "change"
    assert created["matches_requirement"] is False
    choices = catalog.scoped_observations(context)
    bindings = created["observation_refs"]
    assert choices[bindings["mismatch_count"]]["fact"] == created["mapping_fact"]
    assert choices[bindings["output_count"]]["field"] == "output_count"
    assert choices[bindings["sanitized_diff"]]["fact"] == created["change_fact"]
    pair = catalog.chronologies(context)[bindings["effective_at_before_bucket_end"]]
    assert pair["cause"]["fact"] == created["change_fact"]
    assert pair["effect"]["fact"] == created["run_fact"]
    assert (
        next(c for c in comparisons if c["source_value"] == "picked_up")["matches_requirement"]
        is True
    )


@pytest.mark.parametrize("replacement", ["at_hub", "out_for_delivery"])
def test_unfamiliar_mapping_destinations_are_compared_from_captured_values(replacement):
    captures, context = captured_mapping()
    captures = copy.deepcopy(captures)
    mapping = next(f for c in captures for f in c.facts if f.kind == "mapping")
    mapping.observed_counts = {"in_transit": {replacement: 7}, "picked_up": {"picked_up": 13}}
    mapping.total, mapping.mismatch_count = 20, 7
    wire = json.loads(packet(context, captures, "", [], compact_selections=True))
    compared = next(c for c in wire["mapping_comparisons"] if c["source_value"] == "in_transit")
    assert compared["required_destination"] == "in_transit"
    assert compared["observed_destination"] == replacement
    assert compared["applied_rule_destination"] is None
    assert compared["matches_requirement"] is False


def test_native_role_schema_keeps_mechanism_and_impact_separate_from_signal():
    from custodian.agent.diagnostic import model_schema

    captures, context = captured_mapping()
    catalog = FactCatalog(captures)
    schema = model_schema(catalog, context, compact_selections=True)
    roles = schema["$defs"]["DiagnosticPrimaryClaims"]["properties"]
    domains = {
        role: set(schema["$defs"][reference["$ref"].split("/")[-1]]["enum"])
        for role, value in roles.items()
        for reference in [value["anyOf"][0] if "anyOf" in value else value]
        if role != "temporal"
    }
    observations = catalog.scoped_observations(context)
    assert all(
        catalog.resolve(observations[ref]["fact"])["fact"]["kind"] == "metric"
        for ref in domains["symptom"]
    )
    assert not domains["symptom"] & domains["impact"]
    assert any(
        choice["mechanism"] == "mapping" for choice in catalog.cause_choices(context).values()
    )


def mapping_replay(variation=False):
    """Host-authored selections over retained captures or a controlled altered population."""
    from custodian.agent.diagnostic import parse_proposal, translate
    from custodian.evidence.ledger import EvidenceSnapshot
    from test_evidence_integrity import rehash

    root = Path(__file__).resolve().parents[3]
    export = json.loads(
        (root / "submission/evidence/reliability-sprint/local-mapping-nullable.json").read_text()
    )
    job, evidence, tools = export["investigation"], export["evidence"], export["tools"]
    context = job["context"]
    if variation:
        for capture in evidence:
            for fact in capture["facts"]["facts"]:
                if fact["kind"] == "mapping":
                    fact["observed_counts"] = {
                        "in_transit": {"created": 60},
                        "picked_up": {"picked_up": 30},
                    }
                if fact["kind"] == "change":
                    fact["sanitized_diff"] = '{"in_transit":"created"}'
            tool = next(t for t in tools if t["call_id"] == capture["call_id"])
            rehash(capture, tool)
    signal = context["signal"] | dict(
        observed=float(context["signal"]["observed"]),
        observed_storage_projection=float(context["signal"]["observed"]),
        basis=dict(
            observed=float(context["signal"]["observed"]), config=context["diagnostic_thresholds"]
        ),
    )
    snapshot = EvidenceSnapshot.from_data(
        dict(
            scope=dict(
                investigation_id=job["investigation_id"],
                source_run_id=evidence[0]["source_run_id"],
                cutoff=job["cutoff_at"],
                start=context["allowed_start"],
                end=context["allowed_end"],
                components=[c["component_id"] for c in context["components"]],
            ),
            tools=tools,
            evidence=evidence,
            signal=signal,
        )
    )
    captures = [ToolResponse.model_validate(e["facts"]) for e in evidence]
    catalog = FactCatalog(captures)
    observations = catalog.scoped_observations(context)

    def find(kind, **fields):
        return next(
            r["ref"]
            for r in catalog.data
            if r["fact"]["kind"] == kind and all(r["fact"].get(k) == v for k, v in fields.items())
        )

    def reference(fact, field, test="observed"):
        return next(
            ref
            for ref, value in observations.items()
            if value == dict(fact=fact, field=field, test=test)
        )

    mapping, change = find("mapping"), find("change")
    run = find("run", pipeline_run_id=catalog.resolve(mapping)["fact"]["pipeline_run_id"])
    metric = find("metric", metric_id=context["signal"]["metric_source_ids"]["metric_id"])
    control = find("quality", rule_code="contract")
    leading = dict(
        symptom=reference(metric, "value", "above_threshold"),
        mechanism=reference(mapping, "mismatch_count"),
        impact=reference(run, "output_count"),
        change=reference(change, "sanitized_diff"),
        alternative=None,
        temporal=next(
            ref
            for ref, value in catalog.chronologies(context).items()
            if value
            == dict(
                cause=dict(fact=change, time="effective_at"),
                effect=dict(fact=run, time="bucket_end"),
            )
        ),
    )
    proposal = dict(
        outcome="candidate",
        summary="Controlled mapping fixture, no genuine-model credit.",
        hypotheses=dict(
            leading=dict(
                component="normalize_transform",
                mechanism="mapping",
                status="candidate",
                reason="Controlled source/rule/destination comparison.",
                missing=[],
                claims=leading,
            ),
            rival=dict(
                component="contract_validate",
                mechanism="contract_mismatch",
                status="contradicted",
                reason="Complete matched zero-rejection control.",
                missing=[],
                claims=dict.fromkeys(leading) | dict(alternative=reference(control, "violations")),
            ),
        ),
        depends_on_edges=[r["ref"] for r in catalog.data if r["fact"]["kind"] == "edge"],
        missing_evidence=[],
        limitations="Controlled host-authored selections. No independent or live-model credit.",
    )
    draft = translate(parse_proposal(json.dumps(proposal), catalog, context), catalog, context)
    return draft, snapshot


@pytest.mark.parametrize("variation", [False, True])
def test_mapping_diagnosis_passes_independent_gates_for_retained_and_unfamiliar_values(variation):
    from custodian.evidence.causal import assess_draft

    draft, snapshot = mapping_replay(variation)
    assert not snapshot.critical_failure
    result = assess_draft(draft, snapshot)
    assert result.selection.selected_key == "h1"
    assert result.selection.candidates[0].score == 100
    for rival in ("filtering", "duplication"):
        changed = draft.model_copy(deep=True)
        changed.candidates[0].mechanism_code = rival
        assert assess_draft(changed, snapshot).selection.selected_key is None
