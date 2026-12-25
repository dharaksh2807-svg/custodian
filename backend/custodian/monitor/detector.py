"""Deterministic G2 decisions, independent of simulator controls and version names."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import timedelta
from statistics import median
from typing import Any

from custodian.monitor.catalog import Metric

VERSION = "g2-v2"
CONFIG = {
    "version": VERSION,
    "windows": 12,
    "z": 4,
    "rate_scale": 0.02,
    "count_scale": 3,
    "count_fraction": 0.1,
    "latency_scale_ms": 5000,
    "freshness_scale_s": 5,
    "persistence": 2,
    "rearm": 2,
    "minimum_denominator": 20,
    "minimum_sequence_violations": 3,
    "completeness": 0.9,
    "rate": 0.1,
    "rate_delta": 0.05,
    "freshness_s": 60,
    "invalid_sequence_rate": 0.05,
}
LEGACY_CONFIG = {
    key: value for key, value in CONFIG.items() if key != "minimum_sequence_violations"
} | {"version": "g2-v1"}
CONFIGURATIONS = {"g2-v1": LEGACY_CONFIG, VERSION: CONFIG}


@dataclass
class Decision:
    metric: str
    component: str
    observed: float | None
    baseline: float | None
    scale: float | None
    z: float | None
    history_ids: list[str]
    classification: str
    severity: str
    reason: str
    emit: bool = False


def decide(
    points: list[Metric], state: dict[str, Any], input_count: int, aggregate_consistent: bool = True
) -> list[Decision]:
    """Update one run's persisted state in chronological, contiguous window order."""
    config = state.get("config", CONFIG)
    window_count = int(config["windows"])
    z_threshold = float(config["z"])
    history = state.setdefault("history", {})
    streak = state.setdefault("streak", {})
    recovery = state.setdefault("recovery", {})
    active = state.setdefault("active", {})
    last = state.get("last_end")
    consecutive = last == points[0].start.isoformat()
    if not consecutive:
        streak.clear()
    decisions = []
    abnormal = False
    for point in points:
        name, value = point.name, point.value
        prior = history.get(name, [])[-window_count:]
        center = median([p["value"] for p in prior]) if len(prior) == window_count else None
        scale = z = None
        if center is not None:
            mad = median([abs(p["value"] - center) for p in prior])
            minimum = (
                0.02
                if point.unit == "ratio"
                else 5000
                if point.unit == "ms"
                else 5
                if point.unit == "seconds"
                else max(3, 0.1 * center)
            )
            scale = max(1.4826 * mad, minimum)
            z = (value - center) / scale if value is not None else None
        d = Decision(
            name,
            point.component,
            value,
            center,
            scale,
            z,
            [p["id"] for p in prior],
            "normal",
            "info",
            "within_limits",
        )
        denominator = point.denominator or 0
        material = False
        if value is None or not point.complete:
            d.classification, d.reason = "unknown", point.missing or "incomplete"
            streak[name] = 0
            recovery[name] = 0
        else:
            if name == "completeness_ratio":
                material = value < 0.9 and denominator >= 20
            elif name in ("rejection_rate", "duplicate_rate", "source_429_rate"):
                material = (
                    value > 0.1 and denominator >= 20 and (center is None or value - center > 0.05)
                )
            elif name == "freshness_lag_s":
                material = value > 60
            elif name == "invalid_sequence_rate":
                # Sequence checks count observed invariant violations. A complete
                # small population can establish repeated violations without a
                # twenty-shipment statistical sample. Retain a minimum event count.
                material = (
                    value > 0.05
                    and denominator > 0
                    and (denominator >= 20 or (point.numerator or 0) >= 3)
                )
            elif name == "pipeline_error_rate":
                material = value > 0 and input_count > 0
            elif name == "latency_ms":
                material = center is not None and value - center > 5000
            elif name == "backlog_count":
                material = value >= 20
            elif name in (
                "ingestion_count",
                "output_count",
                "distinct_shipments",
                "source_attempt_count",
                "source_success_count",
            ):
                material = z is not None and abs(z) >= z_threshold
            robust = z is not None and abs(z) >= z_threshold
            exceptional = (name == "pipeline_error_rate" and material) or (
                name == "invalid_sequence_rate" and material
            )
            candidate = material and (robust or exceptional or name == "source_429_rate")
            streak[name] = streak.get(name, 0) + 1 if candidate else 0
            sustained_429 = name == "source_429_rate" and material and streak[name] >= 2
            if exceptional or sustained_429 or (candidate and streak[name] >= 2):
                d.classification, d.severity, d.reason = (
                    "real_incident",
                    "medium",
                    "severe_immediate"
                    if exceptional
                    else "sustained_429"
                    if sustained_429
                    else "persistent",
                )
                if name == "pipeline_error_rate" or (name == "completeness_ratio" and value < 0.5):
                    d.severity = "high"
                if name == "output_count" and value == 0 and input_count >= 20:
                    eligible = next(p.denominator for p in points if p.name == "completeness_ratio")
                    d.severity = "critical" if eligible is not None and eligible >= 20 else "high"
                d.emit = not active.get(name, False)
                active[name] = True
                recovery[name] = 0
            elif candidate:
                d.classification, d.severity, d.reason = "candidate", "low", "awaiting_persistence"
            elif center is None:
                d.classification, d.reason = "unknown", "insufficient_history"
            if material:
                abnormal = True
            if not material and d.classification == "normal":
                recovery[name] = recovery.get(name, 0) + 1
                if recovery[name] >= 2:
                    active[name] = False
            elif d.classification == "unknown":
                recovery[name] = 0
                streak[name] = 0
        decisions.append(d)
    by_name = {d.metric: d for d in decisions}
    # Volume alone is dismissed only with complete, positively healthy corroboration.
    health = {p.name: p for p in points}
    healthy = all(
        health[n].complete and health[n].value is not None
        for n in (
            "completeness_ratio",
            "rejection_rate",
            "duplicate_rate",
            "freshness_lag_s",
            "pipeline_error_rate",
            "invalid_sequence_rate",
        )
    )
    healthy = healthy and (
        health["completeness_ratio"].value == 1
        and health["rejection_rate"].value == 0
        and health["pipeline_error_rate"].value == 0
        and health["invalid_sequence_rate"].value == 0
        and (health["freshness_lag_s"].value or 0) <= 60
    )
    volume_names = (
        "ingestion_count",
        "output_count",
        "distinct_shipments",
        "source_attempt_count",
        "source_success_count",
    )
    healthy = (
        healthy and health["source_429_rate"].complete and health["source_429_rate"].value == 0
    )
    healthy = healthy and aggregate_consistent and health["backlog_count"].value == 0
    duplicate = by_name["duplicate_rate"]
    if (
        aggregate_consistent
        and health["completeness_ratio"].value == 1
        and health["rejection_rate"].value == 0
        and health["invalid_sequence_rate"].value == 0
        and streak.get("duplicate_rate", 0) >= 2
    ):
        duplicate.classification = "false_alarm"
        duplicate.reason = "clean_dedup_preserved_output"
        duplicate.severity = "info"
    if healthy:
        for name in volume_names:
            d = by_name[name]
            if d.z is not None and d.z >= z_threshold and streak.get(name, 0) >= 2:
                d.classification, d.severity, d.reason = (
                    "false_alarm",
                    "info",
                    "clean_dedup_preserved_output"
                    if health["duplicate_rate"].value
                    else "healthy_demand_surge",
                )
                d.emit = not state.setdefault("surge_active", {}).get(name, False)
                state["surge_active"][name] = True
                active[name] = False
            elif d.z is not None and d.z < z_threshold:
                state.setdefault("surge_active", {})[name] = False
    # Freeze all baseline series on abnormal/surge windows. No current or flagged point enters.
    if not abnormal and all(p.complete for p in points):
        for point in points:
            if point.complete and point.value is not None:
                history.setdefault(point.name, []).append(
                    {"value": point.value, "id": str(point.metric_id)}
                )
                history[point.name] = history[point.name][-window_count:]
    state["last_end"] = points[0].end.isoformat()
    state["last_decisions"] = [asdict(d) for d in decisions]
    state["config"] = config
    state["window_seconds"] = int((points[0].end - points[0].start) / timedelta(seconds=1))
    return decisions
