"""Operational context derived solely from eligible canonical observations.

This read-time projection is separate from immutable historical diagnosis reports.
Counts describe observed populations, never inferred financial loss or an SLA.
"""

from __future__ import annotations

from typing import Any

from custodian.evidence.causal import directed_path
from custodian.evidence.ledger import EvidenceSnapshot, utc


def operational_context(snapshot: EvidenceSnapshot) -> dict[str, Any]:
    data = snapshot.data
    signal = data["signal"]
    start, end = utc(signal["window_start"]), utc(signal["window_end"])
    observations = snapshot.observations
    populations = []
    affected = []
    for observation in observations:
        fact = observation.fact
        if (
            observation.complete
            and fact["kind"] == "run"
            and utc(fact["bucket_start"]) == start
            and utc(fact["bucket_end"]) == end
        ):
            populations.append(
                {
                    key: fact[key]
                    for key in (
                        "pipeline_run_id",
                        "component_id",
                        "input_count",
                        "output_count",
                        "rejected_count",
                        "duplicate_count",
                        "backlog_count",
                        "status",
                    )
                }
                | {"evidence_ids": observation.evidence_ids}
            )
        if (
            observation.complete
            and fact["kind"] == "contract"
            and fact["mismatch_count"] > 0
            and utc(fact["bucket_start"]) == start
            and utc(fact["bucket_end"]) == end
        ):
            affected.append(
                {"component_id": fact["validator_id"], "evidence_ids": observation.evidence_ids}
            )
    nodes = {signal["component_id"]}
    for observation in observations:
        if observation.fact["kind"] == "edge":
            nodes.update((observation.fact["upstream_id"], observation.fact["downstream_id"]))
    downstream = [
        node
        for node in sorted(nodes)
        if node != signal["component_id"]
        and directed_path(observations, signal["component_id"], node, start)
    ]
    edges = [
        dict(o.fact, evidence_ids=o.evidence_ids)
        for o in observations
        if o.fact["kind"] == "edge"
        and utc(o.fact["valid_from"]) <= start
        and (o.fact["valid_to"] is None or start < utc(o.fact["valid_to"]))
    ]
    return {
        "schema_version": "operational-context-1",
        "snapshot_sha256": snapshot.sha256,
        "observation_cutoff": snapshot.scope.cutoff,
        "window": {"start": signal["window_start"], "end": signal["window_end"]},
        "symptom_component": signal["component_id"],
        "severity": signal["severity"],
        "severity_basis": signal.get("reason_code", "detector_observation"),
        "severity_limitations": "Detector severity. Business criticality and SLA are unknown.",
        "observed_populations": populations,
        "earliest_observed_failure_candidates": affected,
        "first_affected_component": None,
        "first_affected_limitation": (
            "Earliest causal failure across all components is unestablished."
        ),
        "potential_downstream": downstream,
        "dependencies": edges,
        "business_impact": None,
        "sla_breach": None,
        "owner": None,
        "limitations": [
            "Potential downstream reachability does not prove actual impact.",
            "No business policy or ownership record was retrieved.",
            "Populations are distinct pipeline windows. Do not sum across stages.",
        ],
    }
