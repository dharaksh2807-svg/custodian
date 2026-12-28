"""Controlled selections for tests only. Never imported by runtime or providers."""

import json

from custodian.agent.diagnostic import FactCatalog


def controlled_proposal(context, captures, mapping=False, second=True, *, cause_bindings=False):
    """Test oracle only. Production must select these references autonomously."""
    from custodian.agent.diagnostic import parse_proposal, translate

    catalog = FactCatalog(captures)
    choices = catalog.scoped_observations(context)
    pipeline = context["signal"]["metric_source_ids"]["pipeline_run_id"]

    def find(kind, **fields):
        return next(
            r["ref"]
            for r in catalog.data
            if r["fact"]["kind"] == kind
            and r["fact"].get("pipeline_run_id", pipeline) == pipeline
            and all(r["fact"].get(k) == v for k, v in fields.items())
        )

    def ref(fact, field, test="observed"):
        return next(k for k, v in choices.items() if v == dict(fact=fact, field=field, test=test))

    def temporal(fact, field):
        return next(
            k
            for k, v in catalog.chronologies(context).items()
            if v["cause"] == dict(fact=fact, time=field)
            and v["effect"] == dict(fact=find("run"), time="bucket_end")
        )

    def hypothesis(component, code, **claims):
        return dict(
            component=component,
            mechanism=code,
            status="candidate",
            reason="Controlled selection over matched captured observations.",
            missing=[],
            claims=dict.fromkeys(
                ["symptom", "mechanism", "impact", "change", "temporal", "alternative"]
            )
            | claims,
        )

    change = find("change")
    leading = hypothesis(
        "normalize_transform",
        "mapping" if mapping else "filtering",
        symptom=ref(
            find("metric", name=context["signal"]["metric_name"]),
            "value",
            "above_threshold" if mapping else "below_threshold",
        ),
        mechanism=ref(find("mapping"), "mismatch_count")
        if mapping
        else ref(find("count"), "filtered_or_unemitted_count"),
        impact=ref(find("run"), "output_count"),
        change=ref(change, "sanitized_diff"),
        temporal=temporal(change, "effective_at"),
    )
    rival = hypothesis(
        "contract_validate",
        "contract_mismatch",
        alternative=ref(find("quality", rule_code="contract"), "violations"),
    )
    rival["status"] = "contradicted"
    duplicate = find("quality", rule_code="duplicate")
    coexisting = (
        hypothesis(
            "raw_ingest",
            "duplication",
            symptom=ref(find("metric", name="duplicate_rate"), "value", "above_threshold"),
            mechanism=ref(duplicate, "violations"),
            impact=ref(find("count"), "duplicate_count"),
            temporal=temporal(duplicate, "first_violation_at"),
        )
        if second
        else None
    )
    wire = dict(
        outcome="candidate",
        summary="Controlled concurrent fixture.",
        hypotheses=dict(leading=leading, rival=rival, coexisting=coexisting),
        depends_on_edges=[r["ref"] for r in catalog.data if r["fact"]["kind"] == "edge"],
        missing_evidence=["Duplicate producer source revision is unavailable."],
        limitations="Controlled fixture, zero independent or genuine-model credit.",
    )
    if cause_bindings:
        for side, candidate in wire["hypotheses"].items():
            if candidate is None:
                continue
            code, owner = candidate.pop("mechanism"), candidate.pop("component")
            ref = candidate["claims"].pop("mechanism") or candidate["claims"]["alternative"]
            candidate["cause"] = f"{code}:{owner}:{ref}"
            if side == "rival":
                candidate["missing"] = ""
            else:
                candidate.pop("status")
                candidate.pop("missing")
                candidate["claims"].pop("alternative")
        return wire
    return translate(parse_proposal(json.dumps(wire), catalog, context), catalog, context)
