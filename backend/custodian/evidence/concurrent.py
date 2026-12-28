"""Measured residual scopes. No proposed mechanism or model prose has authority."""

from typing import Any

from custodian.evidence.ledger import EvidenceSnapshot, utc
from custodian.evidence.validator import detector_config

THRESHOLDS = {
    "duplicate_rate": ("rate", "above"),
    "rejection_rate": ("rate", "above"),
    "invalid_sequence_rate": ("invalid_sequence_rate", "above"),
    "completeness_ratio": ("completeness", "below"),
    "source_429_rate": ("rate", "above"),
}


def anomaly_signals(snapshot: EvidenceSnapshot) -> dict[str, dict[str, Any]]:
    config = detector_config(snapshot)
    trigger = snapshot.data.get("signal", {})
    result: dict[str, dict[str, Any]] = {}
    if config is None:
        return result
    for observation in snapshot.observations:
        fact = observation.fact
        if (
            fact["kind"] != "metric"
            or not observation.complete
            or not fact["complete"]
            or fact["name"] not in THRESHOLDS
            or fact["value"] is None
            or utc(fact["start"]) != utc(trigger["window_start"])
            or utc(fact["end"]) != utc(trigger["window_end"])
            or fact["pipeline_run_id"]
            != trigger.get("metric_source_ids", {}).get("pipeline_run_id")
            or fact["denominator"] is None
            or fact["denominator"] <= 0
        ):
            continue
        field, direction = THRESHOLDS[fact["name"]]
        breached = (
            fact["value"] > config[field] if direction == "above" else fact["value"] < config[field]
        )
        if not breached:
            continue
        result[fact["metric_id"]] = dict(
            metric_name=fact["name"],
            component_id=fact["component"],
            window_start=fact["start"],
            window_end=fact["end"],
            observed=fact["value"],
            observed_storage_projection=fact["value"],
            basis=dict(observed=fact["value"], config=config),
            metric_source_ids=dict(
                metric_id=fact["metric_id"], pipeline_run_id=fact["pipeline_run_id"]
            ),
        )
    return result


def residual_populations(
    snapshot: EvidenceSnapshot, signals: dict[str, dict[str, Any]], covered: set[str | None]
) -> list[dict[str, Any]]:
    result = [
        dict(
            metric_id=key,
            metric_name=signal["metric_name"],
            component_id=signal["component_id"],
            observed=signal["observed"],
            reason="unexplained_measured_anomaly",
        )
        for key, signal in sorted(signals.items())
        if key not in covered
    ]
    trigger = snapshot.data.get("signal", {})
    trigger_id = trigger.get("metric_source_ids", {}).get("metric_id")
    if trigger_id not in covered and trigger_id not in signals and trigger.get("metric_name"):
        result.append(
            dict(
                metric_name=trigger["metric_name"],
                metric_id=trigger_id,
                reason="unexplained_trigger",
            )
        )
    pipeline = trigger.get("metric_source_ids", {}).get("pipeline_run_id")
    observed = {
        o.fact["name"]
        for o in snapshot.observations
        if o.fact["kind"] == "metric"
        and o.complete
        and o.fact["complete"]
        and o.fact["value"] is not None
        and o.fact["pipeline_run_id"] == pipeline
    }
    needed = set()
    for observation in snapshot.observations:
        fact = observation.fact
        if not observation.complete or fact.get("pipeline_run_id") != pipeline:
            continue
        if fact["kind"] == "count" and fact["expected_reconciliation"]:
            for field, metric in (
                ("duplicate_count", "duplicate_rate"),
                ("rejected_count", "rejection_rate"),
                ("filtered_or_unemitted_count", "completeness_ratio"),
            ):
                if fact[field] > 0:
                    needed.add(metric)
        if fact["kind"] == "quality" and fact["rule_code"] == "sequence" and fact["violations"]:
            needed.add("invalid_sequence_rate")
    result.extend(
        dict(metric_name=metric, reason="residual_metric_unavailable")
        for metric in sorted(needed - observed)
    )
    return result
