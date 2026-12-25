"""Conservative arithmetic and dated reachability over a pinned recommendation context."""

from collections import deque
from datetime import datetime
from math import isfinite
from typing import Any

from custodian.remediation.assessment_contracts import (
    Finding,
    ImpactAssessment,
    MetricDeviation,
    MetricObservation,
    Population,
    Prediction,
    Reachability,
)
from custodian.remediation.contracts import EvidenceItem, RecommendationContext


def fact(item: EvidenceItem) -> dict[str, Any]:
    value: dict[str, Any] = item.value.get("data", item.value)
    return value


def kind(item: EvidenceItem) -> str:
    return str(item.value.get("kind", ""))


def instant(value: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value))
        return parsed if parsed.tzinfo else None
    except ValueError:
        return None


def number(value: Any) -> bool:
    return type(value) in (int, float) and isfinite(value)


def assessment_evidence(context: RecommendationContext) -> list[EvidenceItem]:
    """Operational projections are separately namespaced and bound by the context digest."""
    evidence = list(context.evidence)
    for group in ("dependencies", "observed_populations"):
        for index, value in enumerate(context.impact.get(group, [])):
            evidence.append(
                EvidenceItem(
                    ref=f"{context.origin}:operational:{group}/{index}",
                    origin=context.origin,
                    evidence_ids=list(map(str, value.get("evidence_ids", []))),
                    value=dict(
                        value,
                        kind="edge" if group == "dependencies" else "population",
                        **(
                            {
                                "bucket_start": context.impact.get("window", {}).get("start"),
                                "bucket_end": context.impact.get("window", {}).get("end"),
                            }
                            if group == "observed_populations"
                            else {}
                        ),
                    ),
                )
            )
    return evidence


def populations(evidence: list[EvidenceItem]) -> tuple[list[Population], list[Finding]]:
    results: dict[str, Population] = {}
    conflicts: set[str] = set()
    findings = []
    runs = {
        str(fact(e).get("pipeline_run_id")): e for e in evidence if kind(e) in ("run", "population")
    }
    for item in evidence:
        value, category = fact(item), kind(item)
        if category not in ("count", "run", "population", "execution"):
            continue
        identity = value.get("pipeline_run_id", value.get("id"))
        if not identity:
            continue
        # A captured count has an explicit accepted population. Do not combine it
        # with a run's pre-rejection input population or a downstream stage.
        if category in ("run", "population") and any(
            kind(e) == "count" and fact(e).get("pipeline_run_id") == identity for e in evidence
        ):
            continue
        accepted = category == "count"
        inputs = (
            value.get("accepted_count")
            if accepted
            else value.get("input_count", value.get("input"))
        )
        outputs = (
            value.get("distinct_count")
            if accepted
            else value.get("output_count", value.get("output"))
        )
        if any(type(n) is not int or n < 0 for n in (inputs, outputs)):
            findings.append(
                Finding(
                    code="invalid_population",
                    authority="missing_evidence",
                    description="Population operands are missing or invalid.",
                    evidence_refs=[item.ref],
                )
            )
            continue
        assert isinstance(inputs, int) and isinstance(outputs, int)
        run_evidence = runs.get(str(identity))
        run = fact(run_evidence) if run_evidence else value
        refs = sorted({item.ref, *([run_evidence.ref] if run_evidence else [])})
        result = Population(
            population_id=str(identity),
            component=run.get("component_id", run.get("component")),
            window_start=run.get("bucket_start", run.get("start")),
            window_end=run.get("bucket_end", run.get("end")),
            input_basis="accepted" if accepted else "input",
            input_count=inputs,
            output_count=outputs,
            output_basis="distinct_emitted" if accepted else "output",
            shortfall=max(0, inputs - outputs),
            excess=max(0, outputs - inputs),
            output_input_ratio=outputs / inputs if inputs else None,
            filtered_or_unemitted=value.get("filtered_or_unemitted_count") if accepted else None,
            classification="shortfall"
            if outputs < inputs
            else "excess"
            if outputs > inputs
            else "balanced",
            evidence_refs=refs,
        )
        prior = results.get(str(identity))
        if prior:
            if prior.model_dump(exclude={"evidence_refs"}) != result.model_dump(
                exclude={"evidence_refs"}
            ):
                conflicts.add(str(identity))
                findings.append(
                    Finding(
                        code="conflicting_population",
                        authority="missing_evidence",
                        description="Conflicting operands for one population prevent calculation.",
                        evidence_refs=[*prior.evidence_refs, item.ref],
                    )
                )
            else:
                results[str(identity)] = prior.model_copy(
                    update={"evidence_refs": sorted(set([*prior.evidence_refs, item.ref]))}
                )
        else:
            results[str(identity)] = result
    return [p for key, p in sorted(results.items()) if key not in conflicts], findings


def metrics(evidence: list[EvidenceItem]) -> list[MetricObservation]:
    result = []
    for item in evidence:
        value = fact(item)
        if (
            kind(item) != "metric"
            or value.get("complete") is not True
            or not number(value.get("value"))
        ):
            continue
        result.append(
            MetricObservation(
                component=value["component"],
                name=value["name"],
                value=value["value"],
                unit=value.get("unit"),
                population_id=value.get("pipeline_run_id"),
                window_start=value.get("start"),
                window_end=value.get("end"),
                evidence_refs=[item.ref],
            )
        )
    return result


def comparable_baseline(
    baseline: MetricObservation,
    current: MetricObservation,
    observed: list[Population],
) -> bool:
    start, end = instant(current.window_start), instant(current.window_end)
    before_start, before_end = instant(baseline.window_start), instant(baseline.window_end)
    if start is None or end is None or before_start is None or before_end is None:
        return False
    population = next((p for p in observed if p.population_id == baseline.population_id), None)
    return (
        baseline.name == current.name
        and baseline.component == current.component
        and baseline.unit == current.unit
        and before_end <= start
        and before_end - before_start == end - start
        and population is not None
        and population.classification == "balanced"
        and population.input_count > 0
    )


def metric_deviations(
    observed_metrics: list[MetricObservation],
    observed: list[Population],
) -> list[MetricDeviation]:
    deviations = []
    for metric in observed_metrics:
        prior = [m for m in observed_metrics if comparable_baseline(m, metric, observed)]
        baseline = max(prior, key=lambda m: m.window_end or "", default=None)
        if baseline is not None and baseline.population_id and metric.population_id:
            delta = metric.value - baseline.value
            deviations.append(
                MetricDeviation(
                    component=metric.component,
                    name=metric.name,
                    baseline_population=baseline.population_id,
                    current_population=metric.population_id,
                    baseline=baseline.value,
                    current=metric.value,
                    delta=delta,
                    percentage_points=delta * 100 if metric.unit == "ratio" else None,
                    evidence_refs=[*baseline.evidence_refs, *metric.evidence_refs],
                )
            )
    return deviations


def reachability(
    context: RecommendationContext,
    evidence: list[EvidenceItem],
    targets: set[str],
    observed_metrics: list[MetricObservation],
) -> list[Reachability]:
    # Evaluate only at captured incident boundaries and no later than capture cutoff.
    cutoff = instant(context.impact.get("observation_cutoff"))
    times = {context.impact.get("window", {}).get("start")}
    times.update(m.window_start for m in observed_metrics)
    times.update(fact(e).get("start") for e in evidence if kind(e) == "execution")
    result = []
    for at in sorted(t for t in times if instant(t) is not None):
        when = instant(at)
        assert when is not None
        if cutoff and when > cutoff:
            continue
        graph: dict[str, list[tuple[str, str]]] = {}
        for item in evidence:
            if kind(item) not in ("edge", "dependency"):
                continue
            edge = fact(item)
            start, end = instant(edge.get("valid_from")), instant(edge.get("valid_to"))
            if (
                start is None
                or start > when
                or (edge.get("valid_to") is not None and (end is None or when >= end))
            ):
                continue
            upstream, downstream = (
                edge.get("upstream_id", edge.get("upstream")),
                edge.get("downstream_id", edge.get("downstream")),
            )
            if upstream and downstream:
                graph.setdefault(upstream, []).append((downstream, item.ref))
        for target in sorted(targets):
            queue: deque[tuple[str, list[str], list[str]]] = deque([(target, [target], [])])
            seen = {target}
            while queue:
                node, path, refs = queue.popleft()
                for child, ref in sorted(graph.get(node, [])):
                    if child in seen:
                        continue
                    seen.add(child)
                    result.append(
                        Reachability(
                            target=target,
                            downstream=child,
                            at=at,
                            path=[*path, child],
                            evidence_refs=[*refs, ref],
                        )
                    )
                    queue.append((child, [*path, child], [*refs, ref]))
    return result


def assess_impact(
    context: RecommendationContext, evidence: list[EvidenceItem], targets: set[str]
) -> ImpactAssessment:
    observed, findings = populations(evidence)
    observed_metrics = metrics(evidence)
    reach = reachability(context, evidence, targets, observed_metrics)
    deviations = metric_deviations(observed_metrics, observed)
    findings.extend(
        [
            Finding(
                code="population_boundary",
                authority="host_calculation",
                description=(
                    "Counts and ratios are per captured population. Stages and windows are never "
                    "summed. An input/output gap does not identify event membership or "
                    "recoverable records. Accepted inputs can include previously emitted or "
                    "duplicate records. Native output arithmetic uses captured distinct emitted "
                    "event counts, "
                    "never an unlabelled downstream count that may have shipment grain."
                ),
                evidence_refs=[ref for p in observed for ref in p.evidence_refs],
            ),
            Finding(
                code="topology_boundary",
                authority="evidence_supported",
                description=(
                    "Reachability uses captured dated edges at observed boundaries only. Missing "
                    "edges and current topology remain unknown. Reachability does not establish "
                    "actual impact."
                ),
                evidence_refs=sorted({ref for r in reach for ref in r.evidence_refs}),
            ),
        ]
    )
    if any(p.component is None or p.window_start is None for p in observed):
        findings.append(
            Finding(
                code="population_scope_incomplete",
                authority="missing_evidence",
                description=(
                    "Some count records lack a component or window. Preserve their run "
                    "identities without inventing stage or time bindings."
                ),
            )
        )
    predictions = [
        Prediction(
            population_id=p.population_id,
            quantity="additional_outputs_if_eligible_gap_closed",
            basis=(
                "captured_filtered_or_unemitted"
                if p.filtered_or_unemitted is not None
                else "input_output_gap"
            ),
            value=p.filtered_or_unemitted if p.filtered_or_unemitted is not None else p.shortfall,
            assumptions=[
                "Business policy confirms these inputs should produce outputs.",
                "The intervention removes the complete cause without bypassing valid guards.",
                "The affected population is bound to the proposed intervention target.",
                "Source records remain available and replay is safe and idempotent.",
                (
                    "Matched event identities establish eligibility and exclude already "
                    "emitted records."
                ),
            ],
            evidence_refs=p.evidence_refs,
        )
        for p in observed
        if (p.filtered_or_unemitted if p.filtered_or_unemitted is not None else p.shortfall)
        and (p.component in targets or (p.component is None and len(targets) == 1))
    ]
    return ImpactAssessment(
        operational_context=context.impact,
        populations=observed,
        metrics=observed_metrics,
        metric_deviations=deviations,
        potential_change_reach=reach,
        conditional_predictions=predictions,
        findings=findings,
    )
