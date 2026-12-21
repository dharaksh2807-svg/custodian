"""Time-based metric admission, independent of metric values or failure mechanisms."""

from collections import Counter
from datetime import datetime
from typing import Any

from custodian.agent.tool_contracts import (
    Fact,
    MetricCoverage,
    MetricFact,
    MetricsArgs,
    ToolResponse,
)


def bound_metrics(
    response: ToolResponse, args: MetricsArgs, signal: dict[str, Any], maximum_bytes: int
) -> None:
    facts = [f for f in response.facts if isinstance(f, MetricFact)]
    grouped: dict[tuple[datetime, datetime], list[MetricFact]] = {}
    for fact in facts:
        grouped.setdefault((fact.start, fact.end), []).append(fact)
    windows = sorted(grouped)
    start = datetime.fromisoformat(signal["window_start"]) if signal else args.end_at
    end = datetime.fromisoformat(signal["window_end"]) if signal else args.end_at
    affected = [w for w in windows if w[0] < end and w[1] > start]
    preceding = [w for w in windows if w[1] <= start][-1:] if signal else []
    priority = affected + preceding
    remaining = [w for w in windows if w not in priority]
    # Cover the temporal range before filling its interior. No value-based cherry picking.
    if remaining:
        priority.append(remaining.pop(0))
    if remaining:
        priority.append(remaining.pop())
    while remaining:
        priority.append(remaining.pop(len(remaining) // 2))
    selected: list[Fact] = [f for w in priority for f in grouped[w]]
    response.facts = selected[: args.limit]

    def coverage() -> MetricCoverage:
        returned = Counter((f.start, f.end) for f in response.facts if isinstance(f, MetricFact))

        def complete(window: tuple[datetime, datetime]) -> bool:
            selected = grouped[window]
            return returned[window] == len(selected) == len(set(args.metric_names)) and all(
                f.complete for f in selected
            )

        return MetricCoverage(
            matched_facts=len(facts),
            omitted_facts=len(facts) - len(response.facts),
            affected_complete=bool(signal and affected)
            and args.start_at <= start < end <= args.end_at
            and sum((w[1] - w[0]).total_seconds() for w in affected)
            == (end - start).total_seconds()
            and all(complete(w) for w in affected),
            preceding_complete=bool(preceding)
            and preceding[0][1] == start
            and all(complete(w) for w in preceding),
        )

    while True:
        for ref in response.source_refs:
            ref.record_ids = list(
                dict.fromkeys(
                    f.pipeline_run_id for f in response.facts if isinstance(f, MetricFact)
                )
            )[:20]
        response.row_count = len(response.facts)
        response.coverage = coverage()
        response.truncated = response.truncated or len(response.facts) < len(facts)
        if response.truncated or any(not f.complete for f in facts):
            response.status = "partial"
        if len(response.model_dump_json().encode()) <= maximum_bytes or not response.facts:
            break
        response.facts.pop()
