"""Canonical integrity fixtures contain generic captured observations only."""

import copy
import hashlib
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from unittest.mock import Mock
from uuid import UUID, uuid4

import pytest
from custodian.agent.tools import canonical
from custodian.evidence.ledger import EvidenceSnapshot, Scope, load_snapshot, validate_capture


def metric_capture() -> tuple[dict, dict, Scope]:
    job, run, call, evidence, pipeline, metric = (str(uuid4()) for _ in range(6))
    start = datetime(2026, 1, 1, tzinfo=UTC)
    end = start + timedelta(seconds=30)
    cutoff = end + timedelta(minutes=1)
    args = dict(
        component_id="tracking_mart",
        start_at=start.isoformat(),
        end_at=end.isoformat(),
        limit=20,
        metric_names=["completeness_ratio"],
        bucket_size=30,
    )
    ref = dict(
        views=[
            "observe.pipeline_runs",
            "observe.source_events",
            "observe.validation_results",
            "observe.normalized_events",
            "observe.source_requests",
            "observe.window_stats",
        ],
        query_template_id="get_metrics/v3",
        run_id=run,
        component_id="tracking_mart",
        start_at=start.isoformat(),
        end_at=end.isoformat(),
        cutoff_at=cutoff.isoformat(),
        record_ids=[pipeline],
        predicates=args,
    )
    fact = dict(
        kind="metric",
        metric_id=metric,
        name="completeness_ratio",
        component="tracking_mart",
        start=start.isoformat(),
        end=end.isoformat(),
        value=0.5,
        numerator=25,
        denominator=50,
        unit="ratio",
        complete=True,
        missing=None,
        pipeline_run_id=pipeline,
    )
    envelope = dict(
        schema_version="1",
        call_id=call,
        status="ok",
        evidence_ids=[evidence],
        facts=[fact],
        source_refs=[ref],
        row_count=1,
        truncated=False,
        as_of=cutoff.isoformat(),
        error=None,
    )
    capture = dict(
        evidence_id=evidence,
        investigation_id=job,
        call_id=call,
        fact_kind="get_metrics",
        source_system="LogiFlow",
        source_run_id=run,
        component_id="tracking_mart",
        window_start=start.isoformat(),
        window_end=end.isoformat(),
        retrieved_at=(cutoff + timedelta(seconds=1)).isoformat(),
        as_of=cutoff.isoformat(),
        record_refs=[ref],
        facts=envelope,
        result_hash=hashlib.sha256(canonical(envelope).encode()).hexdigest(),
        source_group="downstream",
        validity="valid",
        completeness="complete",
        truncated=False,
    )
    tool = dict(
        call_id=call,
        investigation_id=job,
        seq=1,
        tool_name="get_metrics",
        arguments=args,
        status="ok",
        row_count=1,
        query_template_id="get_metrics/v3",
        response_sha256=capture["result_hash"],
    )
    scope = Scope(job, run, cutoff, start, end, ("tracking_mart", "normalize_transform"))
    return capture, tool, scope


def rehash(capture: dict, tool: dict) -> None:
    digest = hashlib.sha256(canonical(capture["facts"]).encode()).hexdigest()
    capture["result_hash"] = tool["response_sha256"] = digest


def test_original_serialization_and_retrieval_after_cutoff_are_valid() -> None:
    capture, tool, scope = metric_capture()
    assert "coverage" not in capture["facts"]
    result = validate_capture(capture, tool, scope)
    assert result.eligible and result.complete and not result.issues


@pytest.mark.parametrize("seconds", [60, 90])
def test_metric_grain_must_match_host_recorded_source_window(seconds: int) -> None:
    capture, tool, scope = metric_capture()
    end = scope.start + timedelta(seconds=seconds)
    scope = replace(scope, end=end, metric_window_seconds=seconds)
    capture["window_end"] = end.isoformat()
    tool["arguments"]["end_at"] = end.isoformat()
    capture["facts"]["facts"][0]["end"] = end.isoformat()
    ref = capture["facts"]["source_refs"][0]
    ref["end_at"] = ref["predicates"]["end_at"] = end.isoformat()
    capture["record_refs"] = copy.deepcopy(capture["facts"]["source_refs"])
    rehash(capture, tool)
    result = validate_capture(capture, tool, scope)
    assert result.eligible and result.complete and not result.issues
    assert Scope.from_dict(scope.to_dict()) == scope
    mismatched = validate_capture(capture, tool, replace(scope, metric_window_seconds=30))
    assert not mismatched.eligible and "fact_scope" in mismatched.issues


def test_legacy_scope_retains_exact_default_serialization() -> None:
    _, _, scope = metric_capture()
    assert "metric_window_seconds" not in scope.to_dict()
    assert Scope.from_dict(scope.to_dict()) == scope


def test_snapshot_grain_is_bound_to_recorded_signal_window() -> None:
    _, _, scope = metric_capture()
    end = scope.start + timedelta(seconds=60)
    row = {
        "job": {
            "cutoff_at": scope.cutoff.isoformat(),
            "context": {
                "allowed_start": scope.start.isoformat(),
                "allowed_end": end.isoformat(),
                "components": [{"component_id": c} for c in scope.components],
            },
        },
        "incident": {"source_run_id": scope.source_run_id},
        "signal": {
            "source_run_id": scope.source_run_id,
            "window_start": scope.start.isoformat(),
            "window_end": end.isoformat(),
        },
        "evidence": [],
        "tools": [],
    }
    connection = Mock()
    connection.execute.return_value.fetchone.return_value = row
    snapshot = load_snapshot(UUID(scope.investigation_id), connection)
    assert snapshot.scope.metric_window_seconds == 60


@pytest.mark.parametrize("seconds", [0, 1801, 60.0, True, "60"])
def test_metric_grain_rejects_invalid_host_scope(seconds: object) -> None:
    _, _, scope = metric_capture()
    with pytest.raises(ValueError, match="metric_window_seconds"):
        Scope.from_dict(scope.to_dict() | {"metric_window_seconds": seconds})


@pytest.mark.parametrize(
    "target,key,value,code",
    [
        ("capture", "investigation_id", str(uuid4()), "ownership"),
        ("capture", "source_run_id", str(uuid4()), "ownership"),
        ("tool", "investigation_id", str(uuid4()), "ownership"),
        ("tool", "call_id", str(uuid4()), "ownership"),
        ("capture", "result_hash", "0" * 64, "digest"),
        ("tool", "response_sha256", "0" * 64, "digest"),
        ("capture", "as_of", "2026-01-02T00:00:00Z", "cutoff"),
        ("capture", "component_id", "source_api", "scope"),
        ("capture", "record_refs", [], "provenance"),
        ("tool", "query_template_id", "arbitrary/v1", "provenance"),
        ("tool", "row_count", 2, "row_count"),
    ],
)
def test_canonical_tampering_fails_closed(target: str, key: str, value: object, code: str) -> None:
    capture, tool, scope = metric_capture()
    (capture if target == "capture" else tool)[key] = value
    result = validate_capture(capture, tool, scope)
    assert not result.eligible and code in result.issues


@pytest.mark.parametrize(
    "mutation,code",
    [
        ("future", "fact_scope"),
        ("window", "fact_scope"),
        ("component", "fact_scope"),
        ("unknown_view", "provenance"),
        ("foreign_ref", "provenance"),
        ("filter", "provenance"),
        ("record_id", "record_identity"),
        ("nonfinite", "malformed"),
        ("ratio", "fact_arithmetic"),
    ],
)
def test_structurally_rehashed_invalid_observations_are_rejected(mutation: str, code: str) -> None:
    capture, tool, scope = metric_capture()
    envelope = capture["facts"]
    fact, ref = envelope["facts"][0], envelope["source_refs"][0]
    if mutation == "future":
        fact["end"] = "2026-01-02T00:00:00Z"
    elif mutation == "window":
        fact["start"] = "2025-12-31T23:59:30Z"
    elif mutation == "component":
        fact["component"] = "normalize_transform"
    elif mutation == "unknown_view":
        ref["views"] = ["data.private"]
    elif mutation == "foreign_ref":
        ref["run_id"] = str(uuid4())
    elif mutation == "filter":
        ref["predicates"] = ref["predicates"] | {"metric_names": ["output_count"]}
    elif mutation == "record_id":
        ref["record_ids"] = [str(uuid4())]
    elif mutation == "nonfinite":
        fact["value"] = float("inf")
    else:
        fact["numerator"] = 24
    capture["record_refs"] = copy.deepcopy(envelope["source_refs"])
    if mutation != "nonfinite":
        rehash(capture, tool)
    result = validate_capture(capture, tool, scope)
    assert not result.eligible and code in result.issues


def test_partial_values_are_eligible_but_cannot_establish_absence() -> None:
    capture, tool, scope = metric_capture()
    capture.update(validity="partial", completeness="partial", truncated=True)
    capture["facts"].update(status="partial", truncated=True)
    rehash(capture, tool)
    result = validate_capture(capture, tool, scope)
    assert result.eligible and not result.complete


@pytest.mark.parametrize("state", ["empty", "error"])
def test_failed_and_empty_results_cannot_be_cited(state: str) -> None:
    capture, tool, scope = metric_capture()
    capture["facts"].update(status=state, facts=[], row_count=0)
    capture.update(completeness="unavailable", validity="partial")
    tool["row_count"] = 0
    rehash(capture, tool)
    result = validate_capture(capture, tool, scope)
    assert not result.eligible


def test_snapshot_is_deeply_immutable_and_deduplicates_uncited_conflicts() -> None:
    capture, tool, scope = metric_capture()
    duplicate = copy.deepcopy(capture)
    duplicate_tool = copy.deepcopy(tool)
    duplicate["evidence_id"] = str(uuid4())
    duplicate["call_id"] = duplicate_tool["call_id"] = str(uuid4())
    duplicate["facts"].update(call_id=duplicate["call_id"], evidence_ids=[duplicate["evidence_id"]])
    rehash(duplicate, duplicate_tool)
    data = dict(scope=scope.to_dict(), evidence=[capture, duplicate], tools=[tool, duplicate_tool])
    snapshot = EvidenceSnapshot.from_data(data)
    assert len(snapshot.observations) == 1
    modified = snapshot.data
    modified["evidence"].clear()
    assert len(snapshot.data["evidence"]) == 2
    duplicate["facts"]["facts"][0].update(value=0.4, numerator=20)
    rehash(duplicate, duplicate_tool)
    conflict = EvidenceSnapshot.from_data(data)
    assert conflict.conflicts and conflict.critical_failure


def test_nonfinite_and_oversized_snapshots_fail_before_evaluation() -> None:
    capture, tool, scope = metric_capture()
    data = dict(scope=scope.to_dict(), evidence=[capture], tools=[tool])
    data["oversized"] = "x" * 2_000_001
    with pytest.raises(ValueError, match="snapshot_size"):
        EvidenceSnapshot.from_data(data)
    data.pop("oversized")
    data["evidence"] = [capture] * 13
    with pytest.raises(ValueError, match="snapshot_calls"):
        EvidenceSnapshot.from_data(data)
    data["evidence"] = [capture, capture]
    with pytest.raises(ValueError, match="snapshot_identity"):
        EvidenceSnapshot.from_data(data)


def test_foreign_cutoff_in_source_reference_is_rejected() -> None:
    capture, tool, scope = metric_capture()
    capture["facts"]["source_refs"][0]["cutoff_at"] = "2026-01-02T00:00:00Z"
    capture["record_refs"] = copy.deepcopy(capture["facts"]["source_refs"])
    rehash(capture, tool)
    assert "provenance" in validate_capture(capture, tool, scope).issues


def test_metric_alias_cannot_hide_conflicting_observation() -> None:
    capture, tool, scope = metric_capture()
    repeated = copy.deepcopy(capture)
    second = copy.deepcopy(tool)
    repeated["evidence_id"] = str(uuid4())
    repeated["call_id"] = second["call_id"] = str(uuid4())
    repeated["facts"].update(call_id=second["call_id"], evidence_ids=[repeated["evidence_id"]])
    repeated["facts"]["facts"][0].update(metric_id=str(uuid4()), value=0.4, numerator=20)
    rehash(repeated, second)
    snapshot = EvidenceSnapshot.from_data(
        dict(scope=scope.to_dict(), evidence=[capture, repeated], tools=[tool, second])
    )
    assert snapshot.conflicts and snapshot.critical_failure


def test_capture_cannot_exceed_original_gateway_byte_ceiling() -> None:
    capture, tool, scope = metric_capture()
    capture["facts"]["facts"][0]["missing"] = "x" * 8192
    rehash(capture, tool)
    result = validate_capture(capture, tool, scope)
    assert not result.eligible and "capture_size" in result.issues
