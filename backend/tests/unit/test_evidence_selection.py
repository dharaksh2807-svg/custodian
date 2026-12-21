"""Generic bounded time selection. Fixtures are unrelated to incident answers."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from custodian.agent.loop import model_evidence
from custodian.agent.selection import bound_metrics
from custodian.agent.tool_contracts import MetricFact, MetricsArgs, ToolResponse
from custodian.agent.tools import MAX_BYTES


def fixture(index: int, limit: int = 20) -> tuple[ToolResponse, MetricsArgs, dict]:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    args = MetricsArgs(
        component_id="raw_ingest",
        start_at=start,
        end_at=start + timedelta(minutes=15),
        limit=limit,
        metric_names=["ingestion_count", "backlog_count", "duplicate_rate"],
    )
    facts = [
        MetricFact(
            metric_id=uuid4(),
            name=name,
            component="raw_ingest",
            start=start + timedelta(seconds=30 * i),
            end=start + timedelta(seconds=30 * (i + 1)),
            value=float(i % 4),
            numerator=float(i),
            denominator=100.0,
            unit="ratio" if name == "duplicate_rate" else "events",
            complete=True,
            missing=None,
            pipeline_run_id=uuid4(),
        )
        for i in range(30)
        for name in args.metric_names
    ]
    response = ToolResponse(
        call_id=uuid4(),
        status="ok",
        evidence_ids=[uuid4()],
        facts=facts,
        source_refs=[],
        row_count=90,
        truncated=False,
        as_of=args.end_at,
    )
    signal = {
        "window_start": (start + timedelta(seconds=30 * index)).isoformat(),
        "window_end": (start + timedelta(seconds=30 * (index + 1))).isoformat(),
    }
    return response, args, signal


@pytest.mark.parametrize("index", [0, 15, 29])
def test_affected_window_survives_row_and_byte_limits(index: int) -> None:
    response, args, signal = fixture(index)
    original = {str(f.metric_id): f.model_dump() for f in response.facts}
    bound_metrics(response, args, signal, MAX_BYTES)
    assert response.coverage.affected_complete
    assert response.status == "partial" and response.truncated
    assert response.coverage.matched_facts == 90
    assert response.coverage.omitted_facts == 90 - len(response.facts)
    assert len(response.model_dump_json().encode()) <= MAX_BYTES
    assert model_evidence(response)["coverage"] == response.coverage.model_dump(mode="json")
    for f in response.facts:
        assert f.model_dump() == original[str(f.metric_id)]
    if index:
        assert response.coverage.preceding_complete
        assert any(f.end.isoformat() == signal["window_start"] for f in response.facts)


def test_targeted_existing_time_filter_can_retrieve_complete_window() -> None:
    response, args, signal = fixture(15)
    response.facts = [f for f in response.facts if f.start.isoformat() == signal["window_start"]]
    args.start_at = datetime.fromisoformat(signal["window_start"])
    args.end_at = datetime.fromisoformat(signal["window_end"])
    bound_metrics(response, args, signal, MAX_BYTES)
    assert response.status == "ok" and not response.truncated
    assert response.coverage.omitted_facts == 0


def test_tiny_limit_and_missing_bucket_cannot_claim_coverage() -> None:
    response, args, signal = fixture(15, 1)
    bound_metrics(response, args, signal, MAX_BYTES)
    assert not response.coverage.affected_complete
    assert response.coverage.omitted_facts > 0
    response, args, signal = fixture(15)
    response.facts = [f for f in response.facts if f.start.isoformat() != signal["window_start"]]
    response.status = "partial"
    bound_metrics(response, args, signal, MAX_BYTES)
    assert not response.coverage.affected_complete


def test_contradictory_and_incomplete_values_are_preserved() -> None:
    response, args, signal = fixture(15)
    affected = [f for f in response.facts if f.start.isoformat() == signal["window_start"]]
    affected[0].value = 0.0
    affected[1].value = 999.0
    affected[2].complete = False
    affected[2].missing = "incomplete_source"
    bound_metrics(response, args, signal, MAX_BYTES)
    assert all(f in response.facts for f in affected)
    assert not response.coverage.affected_complete
    assert response.status == "partial"


def test_missing_immediate_predecessor_is_not_a_complete_baseline() -> None:
    response, args, signal = fixture(15)
    response.facts = [f for f in response.facts if f.end.isoformat() != signal["window_start"]]
    response.status = "partial"
    bound_metrics(response, args, signal, MAX_BYTES)
    assert response.coverage.affected_complete
    assert not response.coverage.preceding_complete


def test_unscoped_response_is_sampled_without_claiming_affected_coverage() -> None:
    response, args, _ = fixture(15)
    bound_metrics(response, args, {}, MAX_BYTES)
    assert not response.coverage.affected_complete
    starts = {f.start for f in response.facts}
    assert args.start_at in starts
    assert args.end_at - timedelta(seconds=30) in starts
