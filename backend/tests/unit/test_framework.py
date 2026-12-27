"""Host planning uses observed topology and typed facts, never incident answers."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from custodian.agent.framework import (
    initial_requests,
    next_requests,
    policy_snapshot,
    readiness,
    request_key,
    validate_policy,
)
from custodian.agent.tool_contracts import (
    ARGUMENTS,
    DependencyEdge,
    DependencyFact,
    MetricCoverage,
    MetricFact,
    ToolResponse,
)


def context(domain: str = "data_quality") -> dict:
    return {
        "signal": {
            "component_id": "tracking_mart",
            "metric_name": "output_count",
            "window_start": "2026-01-01T00:06:00+00:00",
            "window_end": "2026-01-01T00:06:30+00:00",
        },
        "components": [
            {"component_id": "tracking_mart", "domain": domain},
            {"component_id": "normalize_transform", "domain": "transformation"},
        ],
        "recorded_pipeline_components": [{"component_id": "normalize_transform"}],
        "allowed_start": "2026-01-01T00:00:00+00:00",
        "allowed_end": "2026-01-01T00:06:30+00:00",
    }


def capture(facts: list) -> ToolResponse:
    return ToolResponse(
        call_id=uuid4(),
        status="ok",
        facts=facts,
        evidence_ids=[uuid4()],
        source_refs=[],
        row_count=len(facts),
        truncated=False,
        as_of=datetime(2026, 1, 2, tzinfo=UTC),
    )


def test_first_reads_are_bounded_symptom_and_observed_topology() -> None:
    queries = initial_requests(context())
    assert [q.name for q in queries] == ["get_metrics", "get_dependencies"]
    metric = ARGUMENTS[queries[0].name].model_validate(queries[0].arguments)
    assert metric.metric_names == ["output_count"]
    assert metric.end_at - metric.start_at == timedelta(seconds=90)
    assert not readiness(context(), []).ready


@pytest.mark.parametrize("seconds", [30, 60, 90])
def test_native_grain_retains_two_preceding_windows_within_allowed_scope(seconds: int) -> None:
    ctx = context()
    start = datetime.fromisoformat(ctx["signal"]["window_start"])
    end = start + timedelta(seconds=seconds)
    ctx["signal"]["window_end"] = ctx["allowed_end"] = end.isoformat()
    request = initial_requests(ctx)[0]
    args = ARGUMENTS[request.name].model_validate(request.arguments)
    assert args.start_at == start - timedelta(seconds=2 * seconds)
    assert args.end_at == end
    ctx["allowed_start"] = (start - timedelta(seconds=seconds)).isoformat()
    bounded = initial_requests(ctx)[0]
    assert bounded.arguments["start_at"] == ctx["allowed_start"]


@pytest.mark.parametrize(
    "domain",
    [
        "pipeline",
        "contract",
        "transformation",
        "gcp_service",
        "access",
        "configuration",
        "source",
        "data_quality",
        "application",
        "unseen_domain",
    ],
)
def test_followups_resolve_recorded_ownership_without_metric_enumeration(domain: str) -> None:
    ctx = context(domain)
    dependencies = capture(
        [
            DependencyFact(
                nodes=["tracking_mart", "normalize_transform"],
                edges=[
                    DependencyEdge(
                        edge_id=uuid4(),
                        upstream_id="normalize_transform",
                        downstream_id="tracking_mart",
                        valid_from=datetime(2025, 1, 1, tzinfo=UTC),
                        valid_to=None,
                        relation="feeds",
                    )
                ],
                path_candidates=[["tracking_mart", "normalize_transform"]],
            )
        ]
    )
    queries = next_requests(ctx, [dependencies], set())
    assert any(q.name == "get_pipeline_runs" for q in queries)
    for q in queries:
        args = ARGUMENTS[q.name].model_validate(q.arguments)
        assert args.start_at >= datetime.fromisoformat(ctx["allowed_start"])
        assert args.end_at <= datetime.fromisoformat(ctx["allowed_end"])
    attempted = {request_key(q) for q in queries}
    assert not any(
        request_key(q) in attempted for q in next_requests(ctx, [dependencies], attempted)
    )


def test_metrics_alone_and_partial_coverage_cannot_authorize_synthesis() -> None:
    ctx = context()
    start = datetime.fromisoformat(ctx["signal"]["window_start"])
    metrics = capture(
        [
            MetricFact(
                metric_id=uuid4(),
                name="output_count",
                component="tracking_mart",
                start=start,
                end=start + timedelta(seconds=30),
                value=77,
                numerator=None,
                denominator=None,
                unit="events",
                complete=True,
                missing=None,
                pipeline_run_id=uuid4(),
            )
        ]
    )
    metrics.coverage = MetricCoverage(
        matched_facts=1,
        omitted_facts=0,
        affected_complete=True,
        preceding_complete=False,
    )
    decision = readiness(ctx, [metrics])
    assert not decision.ready and "baseline" in decision.missing
    assert "mechanism" in decision.missing and "controls" in decision.missing


def test_policy_snapshot_is_reproducible_and_rejects_tampering() -> None:
    original = policy_snapshot()
    validate_policy(original)
    changed = policy_snapshot()
    changed["initial_call_limit"] = 13
    with pytest.raises(ValueError, match="framework_policy_mismatch"):
        validate_policy(changed)
    assert original == policy_snapshot()


def test_policy_snapshot_cannot_mutate_the_active_registry() -> None:
    snapshot = policy_snapshot()
    snapshot["domain_aliases"]["source"] = "access"
    snapshot["contract_revision_domains"].clear()
    assert policy_snapshot()["domain_aliases"]["source"] == "dependency_api"
    assert policy_snapshot()["contract_revision_domains"] == ["contract", "source"]


@pytest.mark.parametrize("future_edge", [False, True])
def test_disconnected_or_future_topology_cannot_select_an_owner(future_edge: bool) -> None:
    ctx = context()
    topology = capture(
        [
            DependencyFact(
                nodes=["tracking_mart", "normalize_transform"],
                edges=[
                    DependencyEdge(
                        edge_id=uuid4(),
                        upstream_id="normalize_transform",
                        downstream_id="tracking_mart",
                        valid_from=datetime(2050, 1, 1, tzinfo=UTC),
                        valid_to=None,
                        relation="feeds",
                    )
                ]
                if future_edge
                else [],
                path_candidates=[["tracking_mart", "normalize_transform"]],
            )
        ]
    )
    assert not any(q.name == "get_pipeline_runs" for q in next_requests(ctx, [topology], set()))


def test_mapping_signal_avoids_duplicate_quality_or_redundant_output_queries() -> None:
    ctx = context()
    ctx["signal"]["metric_name"] = "invalid_sequence_rate"
    ctx["metric_catalog"] = {"output_count": ["tracking_mart"]}
    topology = capture(
        [
            DependencyFact(
                nodes=["tracking_mart", "normalize_transform"],
                edges=[
                    DependencyEdge(
                        edge_id=uuid4(),
                        upstream_id="normalize_transform",
                        downstream_id="tracking_mart",
                        valid_from=datetime(2025, 1, 1, tzinfo=UTC),
                        valid_to=None,
                        relation="feeds",
                    )
                ],
                path_candidates=[["tracking_mart", "normalize_transform"]],
            )
        ]
    )
    start = datetime.fromisoformat(ctx["signal"]["window_start"])
    symptom = capture(
        [
            MetricFact(
                metric_id=uuid4(),
                name="invalid_sequence_rate",
                component="tracking_mart",
                start=start,
                end=start + timedelta(seconds=30),
                value=1.0,
                numerator=30,
                denominator=30,
                unit="ratio",
                complete=True,
                missing=None,
                pipeline_run_id=uuid4(),
            ),
            MetricFact(
                metric_id=uuid4(),
                name="invalid_sequence_rate",
                component="tracking_mart",
                start=start - timedelta(seconds=30),
                end=start,
                value=0.0,
                numerator=0,
                denominator=30,
                unit="ratio",
                complete=True,
                missing=None,
                pipeline_run_id=uuid4(),
            ),
        ]
    )
    queries = next_requests(ctx, [symptom, topology], set())
    quality_queries = [q for q in queries if q.name == "get_quality"]
    assert len(quality_queries) == 1
    assert "mapping" in quality_queries[0].arguments["rule_codes"]
    assert not any(
        q.name == "get_metrics" and q.arguments.get("metric_names") == ["output_count"]
        for q in queries
    )
