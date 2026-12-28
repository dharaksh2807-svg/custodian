"""Controlled concurrent-fault regressions. No genuine-provider accuracy credit."""

import copy
import json
from pathlib import Path
from uuid import uuid4

import pytest
from custodian.agent.diagnostic import FactCatalog, model_schema
from custodian.agent.framework import Readiness, next_requests, primary_ready, readiness
from custodian.agent.tool_contracts import ToolResponse
from custodian.evidence.ledger import EvidenceSnapshot
from test_evidence_integrity import rehash
from tests.concurrent_helpers import controlled_proposal


def retained_filtering():
    path = Path(__file__).resolve().parents[3] / (
        "submission/evidence/reliability-sprint/local-filtering-nullable.json"
    )
    export = json.loads(path.read_text())
    captures = [ToolResponse.model_validate(e["facts"]) for e in export["evidence"]]
    return export, captures, export["investigation"]["context"]


def test_concurrent_positive_control_requires_its_own_symptom_capture():
    _, captures, context = retained_filtering()
    assert "residual_metrics" in readiness(context, captures).missing
    pending = next_requests(context, captures, set())
    assert any(
        call.name == "get_metrics"
        and call.arguments["component_id"] == "raw_ingest"
        and "duplicate_rate" in call.arguments["metric_names"]
        for call in pending
    )


def test_diagnostic_contract_can_express_a_coexisting_cause():
    _, captures, context = retained_filtering()
    schema = model_schema(FactCatalog(captures), context, compact_selections=True)
    assert "coexisting" in schema["$defs"]["DiagnosticHypotheses"]["properties"]


def test_unavailable_residual_capture_does_not_relax_primary_requirements():
    _, captures, context = retained_filtering()
    decision = readiness(context, captures)
    assert not decision.ready and primary_ready(context, decision)
    assert not primary_ready(context, Readiness(False, ("counts", "residual_metrics")))
    assert not primary_ready(
        {"signal": {"metric_name": "invalid_sequence_rate"}},
        Readiness(False, ("expected_mapping",)),
    )


@pytest.mark.parametrize("name", ["native-abstention-package", "public-approval-package"])
def test_additive_contracts_preserve_historical_approval_hashes(name):
    from custodian.evidence.ledger import digest
    from custodian.remediation.approval_contracts import ApprovalPackage

    path = Path(__file__).resolve().parents[3] / "submission/evidence/reliability-sprint"
    frozen = json.loads((path / (name + ".json")).read_text())
    restored = ApprovalPackage.model_validate(frozen["package"]).model_dump(mode="json")
    assert restored == frozen["package"]
    assert digest(restored) == frozen["package_sha256"]


def concurrent_fixture(mapping=False, duplicates=True):
    """Revealed filtering capture or unfamiliar controlled mapping + repeats population."""
    name = "local-mapping-nullable.json" if mapping else "local-filtering-nullable.json"
    path = Path(__file__).resolve().parents[3] / "submission/evidence/reliability-sprint" / name
    export = json.loads(path.read_text())
    job, captures, tools = export["investigation"], export["evidence"], export["tools"]
    context = job["context"]
    pipeline = context["signal"]["metric_source_ids"]["pipeline_run_id"]
    for capture in captures:
        for f in capture["facts"]["facts"]:
            if f.get("pipeline_run_id") != pipeline:
                continue
            if f["kind"] in ("run", "count") and (mapping or not duplicates):
                f["duplicate_count"] = 90 if duplicates else 0
                f["input_count" if f["kind"] == "run" else "accepted_count"] = (
                    180 if duplicates else 90
                )
            if (
                f["kind"] == "quality"
                and f["rule_code"] in ("contract", "duplicate")
                and (mapping or not duplicates)
            ):
                f["total"] = 180 if duplicates else 90
                if f["rule_code"] == "duplicate":
                    f.update(
                        violations=90 if duplicates else 0,
                        ratio=0.5 if duplicates else 0,
                        first_violation_at=context["signal"]["window_start"]
                        if duplicates
                        else None,
                    )
            if mapping and f["kind"] == "mapping":
                f["observed_counts"] = {
                    "in_transit": {"created": 60},
                    "picked_up": {"picked_up": 30},
                }
        if mapping:
            for f in capture["facts"]["facts"]:
                if f["kind"] == "change":
                    f["sanitized_diff"] = '{"in_transit":"created"}'
        rehash(capture, next(t for t in tools if t["call_id"] == capture["call_id"]))
    # This supplementary measurement is explicitly synthetic. Genuine replay uses
    # a fresh read-only capture from the retained source instead.
    metric_capture = copy.deepcopy(next(c for c in captures if c["fact_kind"] == "get_metrics"))
    metric_tool = copy.deepcopy(next(t for t in tools if t["call_id"] == metric_capture["call_id"]))
    eid, call, metric = (str(uuid4()) for _ in range(3))
    fact = copy.deepcopy(metric_capture["facts"]["facts"][0])
    fact.update(
        metric_id=metric,
        name="duplicate_rate",
        component="raw_ingest",
        numerator=90 if duplicates else 0,
        denominator=180 if duplicates else 90,
        value=0.5 if duplicates else 0,
        pipeline_run_id=pipeline,
    )
    metric_capture.update(
        evidence_id=eid, call_id=call, component_id="raw_ingest", source_group="upstream"
    )
    metric_capture["facts"].update(
        call_id=call, evidence_ids=[eid], facts=[fact], row_count=1, coverage=None
    )
    metric_tool.update(call_id=call, seq=len(tools) + 1, row_count=1)
    metric_tool["arguments"].update(component_id="raw_ingest", metric_names=["duplicate_rate"])
    for ref in metric_capture["facts"]["source_refs"]:
        ref.update(component_id="raw_ingest", record_ids=[pipeline])
        ref["predicates"].update(component_id="raw_ingest", metric_names=["duplicate_rate"])
    metric_capture["record_refs"] = copy.deepcopy(metric_capture["facts"]["source_refs"])
    rehash(metric_capture, metric_tool)
    captures.append(metric_capture)
    tools.append(metric_tool)
    signal = context["signal"] | dict(
        observed=float(context["signal"]["observed"]),
        observed_storage_projection=float(context["signal"]["observed"]),
        basis=dict(
            observed=next(
                f["value"]
                for e in captures
                for f in e["facts"]["facts"]
                if f.get("metric_id") == context["signal"]["metric_source_ids"]["metric_id"]
            ),
            config=context["diagnostic_thresholds"],
        ),
    )
    snapshot = EvidenceSnapshot.from_data(
        dict(
            scope=dict(
                investigation_id=job["investigation_id"],
                source_run_id=captures[0]["source_run_id"],
                cutoff=job["cutoff_at"],
                start=context["allowed_start"],
                end=context["allowed_end"],
                components=[c["component_id"] for c in context["components"]],
            ),
            tools=tools,
            evidence=captures,
            signal=signal,
        )
    )
    return context, snapshot


@pytest.mark.parametrize("mapping", [False, True])
def test_separate_effects_qualify_two_causes_without_forcing_a_score_contest(mapping):
    from custodian.evidence.causal import assess_draft

    context, snapshot = concurrent_fixture(mapping)
    assert not snapshot.critical_failure, snapshot.integrity
    captures = [ToolResponse.model_validate(e["facts"]) for e in snapshot.data["evidence"]]
    draft = controlled_proposal(context, captures, mapping)
    result = assess_draft(draft, snapshot)
    assert result.selection.selected_key == "h1", result
    assert result.additional_selections[0].selected_key == "h3", result
    assert result.residuals == ()
    assert all(
        c.assessment.mechanism and c.assessment.temporal and c.assessment.affected_output
        for c in result.candidates
        if c.key in {"h1", "h3"}
    )


def test_unexplained_cofault_survives_a_successful_primary_diagnosis():
    from custodian.evidence.causal import assess_draft

    context, snapshot = concurrent_fixture()
    captures = [ToolResponse.model_validate(e["facts"]) for e in snapshot.data["evidence"]]
    result = assess_draft(controlled_proposal(context, captures, second=False), snapshot)
    assert result.selection.selected_key == "h1"
    assert [r["metric_name"] for r in result.residuals] == ["duplicate_rate"]


def test_single_fault_control_does_not_gain_an_additional_root():
    from custodian.evidence.causal import assess_draft

    context, snapshot = concurrent_fixture(duplicates=False)
    captures = [ToolResponse.model_validate(e["facts"]) for e in snapshot.data["evidence"]]
    result = assess_draft(controlled_proposal(context, captures, second=False), snapshot)
    assert result.selection.selected_key == "h1"
    assert not result.additional_selections and not result.residuals
    assert FactCatalog(captures).populations(context) == []


def verified_fixture(mapping=False, second=True):
    from custodian.evidence.report import verification_policy, verify_draft

    context, snapshot = concurrent_fixture(mapping)
    captures = [ToolResponse.model_validate(e["facts"]) for e in snapshot.data["evidence"]]
    draft = controlled_proposal(context, captures, mapping, second)
    data = snapshot.data
    data["job"] = dict(
        investigation_id=snapshot.scope.investigation_id,
        context=dict(verification_policy=verification_policy()),
        provider_mode="mock",
        model_id="controlled",
        prompt_version="test",
        request_count=0,
        tool_count=7,
        wall_ms=0,
    )
    data["draft"] = dict(draft=draft.model_dump(mode="json"))
    return verify_draft(draft, EvidenceSnapshot.from_data(data))


def test_report_attributes_separate_causes_and_explicit_partial_scope():
    full = verified_fixture().report
    assert full.root_cause.component_id == "normalize_transform"
    assert full.additional_root_causes[0].component_id == "raw_ingest"
    assert full.diagnosis_scope == "captured_anomalies_accounted"
    assert not set(full.root_cause.claim_ids) & set(full.additional_root_causes[0].claim_ids)
    partial = verified_fixture(second=False).report
    assert partial.root_cause and not partial.additional_root_causes
    assert partial.diagnosis_scope == "partial"
    assert partial.residual_anomalies[0]["metric_name"] == "duplicate_rate"


@pytest.mark.parametrize(
    "damage", ["wrong_owner", "correlated_symptom", "missing_time", "same_cause"]
)
def test_a_second_root_requires_independent_support(damage):
    from custodian.evidence.causal import assess_draft

    context, snapshot = concurrent_fixture()
    captures = [ToolResponse.model_validate(e["facts"]) for e in snapshot.data["evidence"]]
    draft = controlled_proposal(context, captures)
    extra = draft.candidates[2]
    if damage == "wrong_owner":
        extra.component_id = "tracking_mart"
    elif damage == "correlated_symptom":
        extra.symptom_metric_id = draft.candidates[0].claims[0].object.record_id
    elif damage == "missing_time":
        extra.claims = [c for c in extra.claims if c.kind != "temporal"]
    else:
        extra.component_id = draft.candidates[0].component_id
        extra.mechanism_code = draft.candidates[0].mechanism_code
    result = assess_draft(draft, snapshot)
    assert result.selection.selected_key == "h1"
    assert result.additional_selections[0].selected_key is None
    assert result.residuals


def test_healthy_observations_do_not_support_a_forced_second_cause():
    from custodian.evidence.causal import assess_draft

    context, snapshot = concurrent_fixture(duplicates=False)
    captures = [ToolResponse.model_validate(e["facts"]) for e in snapshot.data["evidence"]]
    draft = controlled_proposal(context, captures, second=False)
    # Inject a purported extra cause using the primary's evidence. Its duplicate
    # metric is healthy and its mechanism lacks any positive duplicate control.
    extra = draft.candidates[0].model_copy(
        deep=True,
        update={
            "candidate_key": "h3",
            "component_id": "raw_ingest",
            "mechanism_code": "duplication",
            "symptom_metric_id": next(
                f.metric_id
                for c in captures
                for f in c.facts
                if f.kind == "metric" and f.name == "duplicate_rate"
            ),
        },
    )
    draft.candidates.append(extra)
    assert assess_draft(draft, snapshot).additional_selections[0].selected_key is None
