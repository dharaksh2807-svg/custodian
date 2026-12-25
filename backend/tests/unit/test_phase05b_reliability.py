"""Offline reproductions of Phase 05A runtime defects. No provider operations."""

import json

import httpx
import pytest
from custodian.agent.groq_provider import _error_from_response
from custodian.agent.imported import SnapshotQuery, SnapshotSource
from custodian.agent.imported_diagnostic import SnapshotProposal, model_schema
from custodian.agent.imported_runtime import snapshot_tools
from custodian.portable_workflow import investigate_bundle
from test_imported_investigation import selected_snapshot_proposal as selected_snapshot_proposal
from test_imported_investigation import source
from test_portable_workflow import case


def test_table_projection_preserves_types_and_missing_keys():
    from custodian.agent.tools import record_tables

    rows = [{"value": True}, {"value": 1}, {"value": 1, "extra": None}]
    expanded = [
        dict(table["constants"], **dict(zip(table["columns"], row, strict=True)))
        for table in record_tables(rows)
        for row in table["rows"]
    ]
    assert json.dumps(expanded, sort_keys=True) == json.dumps(rows, sort_keys=True)


def test_metric_observation_has_its_own_typed_predicate():
    from custodian.agent.contracts import Claim
    from custodian.evidence.validator import verify_claim
    from test_claim_verification import snapshot_case

    snapshot, capture, _ = snapshot_case()
    fact = capture["facts"]["facts"][0]
    claim = Claim.model_validate(
        dict(
            kind="impact",
            subject=fact["component"],
            predicate="metric_value_observed",
            object=dict(record_id=fact["metric_id"], field="value", value=fact["value"]),
            relation="supports",
            evidence_ids=[capture["evidence_id"]],
            statement="Deterministic exact metric value, no causal assertion.",
        )
    )
    assert verify_claim(claim, snapshot).state == "verified"


@pytest.mark.parametrize("code", ["tool_use_failed", "json_validate_failed"])
def test_groq_generated_output_errors_are_distinct_from_invalid_requests(code):
    error = _error_from_response(
        httpx.Response(400, json={"error": {"code": code, "message": "Invalid /kind"}}), ""
    )
    assert error.code == "provider_output_invalid"
    assert not error.retryable


def test_groq_truncation_is_distinct_from_schema_rejection():
    error = _error_from_response(
        httpx.Response(400, json={"error": {"message": "max completion tokens reached"}}), ""
    )
    assert error.code == "provider_output_truncated"


def test_snapshot_kind_filter_uses_plain_optional_enum():
    tool = next(t for t in snapshot_tools() if t["name"] == "get_records")
    kind = tool["parameters"]["properties"]["kind"]
    assert kind["enum"] == ["check", "execution", "dependency", "policy", "fact"]
    assert "kind" not in tool["parameters"]["required"]
    assert "Omit" in kind["description"]


def test_model_contract_is_host_owned_and_historical_outputs_still_parse():
    assert "model_contract" not in model_schema([])["properties"]
    proposal = SnapshotProposal.model_validate(
        dict(
            outcome="inconclusive",
            summary="Missing evidence",
            missing_evidence=["operands"],
            limitations=["Offline fixture"],
        )
    )
    assert proposal.model_contract == "snapshot-selections-1"


def test_snapshot_reads_use_available_bounded_response_capacity():
    original = source()
    bundle = original.bundle
    item = bundle["observations"][0]
    import hashlib

    item["content"] = "a" * 4000
    item["sanitized_sha256"] = hashlib.sha256(item["content"].encode()).hexdigest()
    result = SnapshotSource(bundle).query(
        SnapshotQuery(operation="read_snapshot", path=item["path"])
    )
    assert result["records"][0]["complete_file"]
    assert len(json.dumps(result).encode()) <= 8192


@pytest.mark.parametrize(
    "start,end,accepted",
    [
        ("07:59", "08:01", True),
        ("08:00", "08:02", True),
        ("08:00", "08:01", True),
        ("08:00:30", "08:02", False),
        ("07:59", "08:00:30", False),
        ("07:00", "08:02", False),
    ],
)
def test_control_requires_full_contemporaneous_coverage_and_comparable_grain(
    tmp_path, start, end, accepted
):
    document, save = case(tmp_path)
    control = document["executions"][-1]

    def stamp(value):
        return "2026-12-22T" + value + (":00Z" if len(value) == 5 else "Z")

    control.update(start=stamp(start), end=stamp(end))
    report = investigate_bundle(tmp_path, save())
    assert (report["outcome"] == "diagnosed") is accepted


def test_historical_provider_error_without_optional_rosters_loads_safely(monkeypatch):
    from contextlib import contextmanager
    from uuid import uuid4

    from custodian.evidence.ledger import digest
    from custodian.remediation.context import load_imported_context

    job, session = uuid4(), uuid4()
    bundle = source().bundle
    result = dict(
        investigation_id=str(job),
        input_sha256=digest(bundle),
        outcome="inconclusive",
        policy={},
        claims=[],
        missing_evidence=["provider_bad_request"],
        termination_code="provider_bad_request",
    )

    class Cursor:
        def __init__(self, row):
            self.row = row

        def fetchone(self):
            return self.row

        def fetchall(self):
            return []

    class Connection:
        def execute(self, sql, args):
            if "FROM app.imported_results" in sql:
                return Cursor(dict(result=result, result_sha256=digest(result)))
            return Cursor(dict(session_id=session, state="inconclusive"))

    class Meta:
        @contextmanager
        def connect(self):
            yield Connection()

    monkeypatch.setattr("custodian.remediation.context.load_input", lambda *_: bundle)
    context = load_imported_context(Meta(), job, session)
    assert context.outcome == "inconclusive" and context.evidence == []
    assert "provider_bad_request" in context.limitations


def test_incident_correlation_requires_compatible_primary_measurements_and_direction():
    from custodian.monitor.service import correlates

    edges = [
        dict(upstream_id="producer", downstream_id="validator"),
        dict(upstream_id="validator", downstream_id="dashboard"),
    ]
    cluster = dict(component="validator", metric="rejection_rate")
    assert correlates(cluster, "dashboard", "output_count", edges)
    assert not correlates(cluster, "producer", "duplicate_rate", edges)
    assert not correlates(cluster, "dashboard", "invalid_sequence_rate", edges)
    assert not correlates(cluster, "producer", "output_count", edges)


def test_captured_predicate_contract_rejects_an_incompatible_selection(selected_snapshot_proposal):
    from custodian.agent.imported_facts import qualify

    adapter, _, proposal = selected_snapshot_proposal
    records = adapter.records
    records[proposal.cause.required]["data"]["predicate"] = "at_least"
    with pytest.raises(ValueError, match="mechanism_predicate_contract"):
        qualify(proposal.cause, records, set(records), expect_failure=True)


def test_wire_projection_preserves_records_provenance_and_literal_schema(
    selected_snapshot_proposal,
):
    from custodian.agent.imported_runtime import synthesis_evidence
    from custodian.agent.loop import compact_packet

    adapter, calls, proposal = selected_snapshot_proposal
    schema = {"enum": [proposal.cause.actual]}
    packet = dict(retrieved_evidence=synthesis_evidence(calls), output_contract={"schema": schema})
    before = json.dumps(packet, sort_keys=True)
    wire = json.loads(compact_packet(packet))
    strings = wire["string_values"]

    def expand(value):
        if isinstance(value, str):
            return strings.get(value, value[1:] if value.startswith("@@") else value)
        if isinstance(value, list):
            return [expand(v) for v in value]
        if isinstance(value, dict):
            return {k: expand(v) for k, v in value.items()}
        return value

    def records(tables):
        return [
            dict(t["constants"], **dict(zip(t["columns"], row, strict=True)))
            for t in tables
            for row in t["rows"]
        ]

    projected = expand(wire["retrieved_evidence"])[0]
    data = {
        r["ref"]: {k: v for k, v in r.items() if k != "ref"}
        for r in records(projected["records"]["facts"])
    }
    restored = {
        r["ref"]: dict(r, data=data[r["ref"]]) | projected["file_provenance"][r["path"]]
        for r in records(projected["records"]["index"])
    }
    assert restored == adapter.records
    assert wire["output_contract"]["schema"] == schema
    assert json.dumps(packet, sort_keys=True) == before


@pytest.mark.parametrize(
    "effective,inspected,accepted", [("07:59", 7, True), ("08:01", 7, False), ("07:59", 1, False)]
)
def test_control_checks_require_prior_complete_population(tmp_path, effective, inspected, accepted):
    document, save = case(tmp_path)
    control = document["executions"][-1]
    control["check_ids"] = ["control-check"]
    document["checks"].append(
        dict(
            document["checks"][0],
            id="control-check",
            component=control["component"],
            execution_id=control["id"],
            effective_at=f"2026-12-22T{effective}:00Z",
            inspected=inspected,
        )
    )
    assert (investigate_bundle(tmp_path, save())["outcome"] == "diagnosed") is accepted


def test_repair_wire_keeps_bindings_without_repeating_model_narrative(
    selected_snapshot_proposal,
):
    from custodian.agent.imported_diagnostic import repair_context
    from custodian.agent.imported_runtime import synthesis_evidence
    from custodian.agent.loop import compact_packet

    _, calls, proposal = selected_snapshot_proposal
    proposal.summary = "Redundant previous model narrative. " * 15
    packet = dict(
        retrieved_evidence=synthesis_evidence(calls),
        repair_context=repair_context(proposal, calls),
        captured_binding_options=[],
        public_hypotheses="Redundant gathering narrative. " * 30,
        repair_errors=[{"code": "mechanism_check_mismatch"}],
    )
    wire = json.loads(compact_packet(packet))
    selected = wire["repair_context"]["previous_proposal"]
    assert "summary" not in selected
    assert "limitations" not in selected
    assert "public_hypotheses" not in wire
    assert selected["cause"]
    assert wire["repair_errors"] == [{"code": "mechanism_check_mismatch"}]
    assert packet["repair_context"]["previous_proposal"]["summary"] == proposal.summary


@pytest.mark.parametrize("symptoms,valid", [(7, True), (8, False)])
def test_grouped_diagnostic_claims_share_the_compiled_candidate_budget(symptoms, valid):
    from custodian.agent.contracts import DiagnosticClaims
    from pydantic import ValidationError

    selection = dict(fact=1, observation="value observed", relation="supports", reason="Observed")
    grouped = dict(
        symptom=[selection] * symptoms,
        mechanism=[selection],
        change=[],
        impact=[],
        temporal=[],
        alternative=[],
    )
    if valid:
        assert len(DiagnosticClaims.model_validate(grouped).symptom) == 7
    else:
        with pytest.raises(ValidationError, match="diagnostic_claim_budget"):
            DiagnosticClaims.model_validate(grouped)
