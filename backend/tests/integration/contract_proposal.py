"""Deterministic draft fixture built solely from actual captured observations."""

from typing import Any

from custodian.evidence.ledger import utc


def proposal(
    exported: dict[str, Any], signal: dict[str, Any], temporal_source: str = "contract"
) -> dict[str, Any]:
    records = [(f, e["evidence_id"]) for e in exported["evidence"] for f in e["facts"]["facts"]]
    metric, metric_ref = next(
        (f, e)
        for f, e in records
        if f["kind"] == "metric"
        and f["name"] == signal["metric_name"]
        and utc(f["start"]) == utc(signal["window_start"])
    )
    contract, contract_ref = next(
        (f, e)
        for f, e in records
        if f["kind"] == "contract" and utc(f["bucket_start"]) == utc(signal["window_start"])
    )
    count, count_ref = next(
        (f, e)
        for f, e in records
        if f["kind"] == "count" and f["pipeline_run_id"] == contract["pipeline_run_id"]
    )
    duplicate, duplicate_ref = next(
        (f, e)
        for f, e in records
        if f["kind"] == "quality"
        and f["rule_code"] == "duplicate"
        and f["pipeline_run_id"] == contract["pipeline_run_id"]
    )
    _, edges_ref = next((f, e) for f, e in records if f["kind"] == "dependency")

    def claim(
        kind: str,
        predicate: str,
        subject: str,
        field: str,
        value: Any,
        record_id: str,
        refs: list[str],
        **extra: Any,
    ) -> dict[str, Any]:
        return dict(
            kind=kind,
            predicate=predicate,
            subject=subject,
            object=dict(field=field, value=value, record_id=record_id, **extra),
            relation="supports",
            evidence_ids=refs,
            statement="Deterministic proposal fixture",
        )

    timing, timing_ref = contract, contract_ref
    if temporal_source == "change":
        timing, timing_ref = next(
            (f, e)
            for f, e in records
            if f["kind"] == "change" and f["change_id"] == contract["change_id"]
        )
    timing_id = timing.get("record_id", timing.get("change_id"))
    claims = [
        claim(
            "symptom",
            "metric_gt",
            metric["component"],
            "value",
            metric["value"],
            metric["metric_id"],
            [metric_ref],
            comparison_value=0.1,
            operands=[
                dict(record_id=metric["metric_id"], field=k, value=metric[k])
                for k in ("numerator", "denominator")
            ],
        ),
        claim(
            "mechanism",
            "rule_violation_observed",
            contract["component_id"],
            "mismatch_count",
            contract["mismatch_count"],
            contract["record_id"],
            [contract_ref],
        ),
        claim(
            "change",
            "artifact_change_observed",
            contract["component_id"],
            "producer_manifest",
            contract["producer_manifest"],
            contract["record_id"],
            [contract_ref],
        ),
        claim(
            "impact",
            "count_equal",
            "normalize_transform",
            "rejected_count",
            count["rejected_count"],
            count["pipeline_run_id"],
            [count_ref],
        ),
        claim(
            "temporal",
            "precedes",
            contract["component_id"],
            "effective_at",
            timing["effective_at"],
            timing_id,
            [timing_ref, metric_ref],
            comparison_value=metric["start"],
            operands=[
                dict(
                    record_id=timing_id,
                    field="effective_at",
                    value=timing["effective_at"],
                ),
                dict(record_id=metric["metric_id"], field="start", value=metric["start"]),
            ],
        ),
    ]
    rival = claim(
        "alternative",
        "rule_violation_observed",
        duplicate["component_id"],
        "violations",
        duplicate["violations"],
        duplicate["pipeline_run_id"],
        [duplicate_ref],
    )
    rival["relation"] = "contradicts"
    return dict(
        schema_version="draft-2",
        outcome="candidate",
        summary="Fixture contract diagnosis",
        candidates=[
            dict(
                candidate_key="schema_change",
                component_id=contract["component_id"],
                mechanism_code="contract_mismatch",
                statement="Fixture source cause",
                status="candidate",
                claims=claims,
                missing_items=[],
            ),
            dict(
                candidate_key="duplication",
                component_id=duplicate["component_id"],
                mechanism_code="duplication",
                statement="Fixture rival",
                status="contradicted",
                claims=[rival],
                missing_items=[],
            ),
        ],
        causal_edges=[
            dict(
                from_component=contract["component_id"],
                to_component=contract["validator_id"],
                relation="observed_effect",
                evidence_ids=[edges_ref],
            )
        ],
        missing_evidence=[],
        limitations=["Deterministic provider fixture, not live Gemini"],
    )
