"""Deterministic synthetic unit inputs, separate from actual PostgreSQL acceptance."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from custodian.monitor.catalog import CATALOG, Metric
from custodian.monitor.detector import decide

ANCHOR = datetime(2026, 12, 19, tzinfo=UTC)


def points(index: int, **overrides: float | None) -> list[Metric]:
    values = {
        "source_attempt_count": 6,
        "source_success_count": 6,
        "source_429_rate": 0,
        "ingestion_count": 90,
        "backlog_count": 0,
        "pipeline_error_rate": 0,
        "rejection_rate": 0,
        "duplicate_rate": 0,
        "output_count": 90,
        "distinct_shipments": 30,
        "completeness_ratio": 1,
        "freshness_lag_s": 5,
        "invalid_sequence_rate": 0,
        "latency_ms": 10,
    } | overrides
    result = []
    for name, (component, unit) in CATALOG.items():
        denominator = 90 if unit == "ratio" else None
        result.append(
            Metric(
                uuid4(),
                name,
                component,
                ANCHOR + timedelta(seconds=30 * index),
                ANCHOR + timedelta(seconds=30 * (index + 1)),
                values[name],
                values[name] * denominator if denominator and values[name] is not None else None,
                denominator,
                unit,
                values[name] is not None,
                None,
                uuid4(),
            )
        )
    return result


def baseline() -> dict:
    state: dict = {}
    for i in range(12):
        result = decide(points(i), state, 90)
        assert all(d.classification == "unknown" for d in result)
    return state


def test_warmup_mad_and_no_current_window() -> None:
    state = baseline()
    result = decide(points(12), state, 90)
    output = next(d for d in result if d.metric == "output_count")
    assert output.baseline == 90 and output.scale == 9 and output.z == 0
    assert len(output.history_ids) == 12


def test_persistence_exclusion_dedup_and_recovery() -> None:
    state = baseline()
    first = decide(points(12, completeness_ratio=2 / 3, output_count=60), state, 90)
    assert next(d for d in first if d.metric == "completeness_ratio").classification == "candidate"
    second = decide(points(13, completeness_ratio=2 / 3, output_count=60), state, 90)
    bad = next(d for d in second if d.metric == "completeness_ratio")
    assert bad.classification == "real_incident" and bad.emit and bad.severity == "medium"
    assert bad.baseline == 1
    third = decide(points(14, completeness_ratio=2 / 3, output_count=60), state, 90)
    assert not next(d for d in third if d.metric == "completeness_ratio").emit
    decide(points(15), state, 90)
    decide(points(16), state, 90)
    decide(points(17, completeness_ratio=0.2), state, 90)
    rearmed = decide(points(18, completeness_ratio=0.2), state, 90)
    assert next(d for d in rearmed if d.metric == "completeness_ratio").emit
    assert next(d for d in rearmed if d.metric == "completeness_ratio").severity == "high"


def test_surge_negative_control() -> None:
    state = baseline()
    for i in (12, 13):
        result = decide(
            points(i, ingestion_count=180, output_count=180, distinct_shipments=60), state, 180
        )
        assert not any(d.classification == "real_incident" for d in result)
    assert sum(d.classification == "false_alarm" for d in result) == 3


def test_missing_and_gap_break_persistence() -> None:
    state = baseline()
    decide(points(12, rejection_rate=1), state, 90)
    decide(points(13, rejection_rate=None), state, 90)
    assert (
        next(
            d
            for d in decide(points(14, rejection_rate=1), state, 90)
            if d.metric == "rejection_rate"
        ).classification
        == "candidate"
    )
    assert (
        next(
            d
            for d in decide(points(16, rejection_rate=1), state, 90)
            if d.metric == "rejection_rate"
        ).classification
        == "candidate"
    )


def test_severe_immediate_and_minimum_denominator() -> None:
    state = baseline()
    result = decide(points(12, pipeline_error_rate=1, invalid_sequence_rate=0.5), state, 90)
    assert next(d for d in result if d.metric == "pipeline_error_rate").severity == "high"
    assert next(d for d in result if d.metric == "pipeline_error_rate").reason == "severe_immediate"
    assert next(d for d in result if d.metric == "invalid_sequence_rate").emit
    state = baseline()
    small = [
        replace(p, denominator=10) if p.name == "rejection_rate" else p
        for p in points(12, rejection_rate=1)
    ]
    assert (
        next(d for d in decide(small, state, 10) if d.metric == "rejection_rate").classification
        == "normal"
    )


@pytest.mark.parametrize("name", ["rejection_rate", "duplicate_rate", "source_429_rate"])
def test_rate_delta_threshold(name: str) -> None:
    state = baseline()
    for i in (12, 13):
        result = decide(points(i, **{name: 0.04}), state, 90)
        assert next(d for d in result if d.metric == name).classification == "normal"


def test_critical_outage_and_nonzero_failure_materiality() -> None:
    state = baseline()
    first = decide(points(12, output_count=0, completeness_ratio=0), state, 90)
    assert next(d for d in first if d.metric == "output_count").severity == "low"
    second = decide(points(13, output_count=0, completeness_ratio=0), state, 90)
    assert next(d for d in second if d.metric == "output_count").severity == "critical"
    assert (
        next(
            d
            for d in decide(points(14, pipeline_error_rate=1), state, 0)
            if d.metric == "pipeline_error_rate"
        ).classification
        == "normal"
    )
