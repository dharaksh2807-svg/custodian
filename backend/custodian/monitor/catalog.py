"""G2 metric catalog. Missing evidence and undefined denominators remain null."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any, Literal
from uuid import NAMESPACE_URL, UUID, uuid5

MetricName = Literal[
    "source_attempt_count",
    "source_success_count",
    "source_429_rate",
    "ingestion_count",
    "backlog_count",
    "pipeline_error_rate",
    "rejection_rate",
    "duplicate_rate",
    "output_count",
    "distinct_shipments",
    "completeness_ratio",
    "freshness_lag_s",
    "invalid_sequence_rate",
    "latency_ms",
]
CATALOG = {
    "source_attempt_count": ("source_api", "requests"),
    "source_success_count": ("source_api", "requests"),
    "source_429_rate": ("source_api", "ratio"),
    "ingestion_count": ("raw_ingest", "events"),
    "backlog_count": ("raw_ingest", "events"),
    "pipeline_error_rate": ("normalize_transform", "ratio"),
    "rejection_rate": ("contract_validate", "ratio"),
    "duplicate_rate": ("raw_ingest", "ratio"),
    "output_count": ("tracking_mart", "events"),
    "distinct_shipments": ("tracking_mart", "shipments"),
    "completeness_ratio": ("tracking_mart", "ratio"),
    "freshness_lag_s": ("tracking_mart", "seconds"),
    "invalid_sequence_rate": ("tracking_mart", "ratio"),
    "latency_ms": ("source_api", "ms"),
}


@dataclass(frozen=True)
class Metric:
    metric_id: UUID
    name: str
    component: str
    start: datetime
    end: datetime
    value: float | None
    numerator: float | None
    denominator: float | None
    unit: str
    complete: bool
    missing: str | None
    pipeline_run_id: UUID

    def fact(self) -> dict[str, Any]:
        return asdict(self)


def metrics(row: dict[str, Any]) -> list[Metric]:
    complete = row["validation_count"] == row["raw_count"] and row["stat_id"] is not None
    source = row["attempts"] > 0
    raw, eligible = row["raw_count"], row["eligible"]
    values = {
        "source_attempt_count": (row["attempts"] if source else None, None, None, source),
        "source_success_count": (row["successes"] if source else None, None, None, source),
        "source_429_rate": (None, row["throttled"], row["attempts"], source),
        "ingestion_count": (raw, None, None, True),
        "backlog_count": (
            (max(0, raw - row["validation_count"], row["backlog_count"]) + row["source_backlog"])
            if source
            else None,
            None,
            None,
            True,
        ),
        "pipeline_error_rate": (None, row["failed_runs"], row["attempted_runs"], True),
        "rejection_rate": (None, row["rejected"], raw, complete),
        "duplicate_rate": (None, raw - row["raw_distinct"], raw, complete),
        "output_count": (row["reported_window_output"], None, None, complete),
        "distinct_shipments": (row["shipments"], None, None, complete),
        "completeness_ratio": (None, row["output_distinct"], eligible, complete),
        "freshness_lag_s": (
            max(0, (row["bucket_end"] - row["latest_event"]).total_seconds())
            if row["latest_event"]
            else None,
            None,
            None,
            complete,
        ),
        "invalid_sequence_rate": (None, row["invalid_shipments"], row["inspected"], complete),
        "latency_ms": (
            float(row["latency"]) if row["latency"] is not None else None,
            None,
            None,
            source,
        ),
    }
    result = []
    for name, (value, numerator, denominator, observed) in values.items():
        missing = None
        if denominator is not None:
            value = numerator / denominator if denominator > 0 else None
            if denominator == 0:
                missing = "undefined_denominator"
        if not observed:
            value, missing = None, "incomplete_observations"
        if value is None and missing is None:
            missing = "no_observation"
        component, unit = CATALOG[name]
        result.append(
            Metric(
                uuid5(NAMESPACE_URL, f"{row['pipeline_run_id']}/{name}/g2-v1"),
                name,
                component,
                row["bucket_start"],
                row["bucket_end"],
                value,
                numerator,
                denominator,
                unit,
                bool(observed and value is not None),
                missing,
                row["pipeline_run_id"],
            )
        )
    return result
