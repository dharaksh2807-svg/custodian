"""Tool contract policy tests use no source or provider mocks."""

from datetime import UTC, datetime, timedelta

import pytest
from custodian.agent.tool_contracts import ARGUMENTS, MetricsArgs
from custodian.agent.tools import declarations
from pydantic import ValidationError


def test_exact_registry() -> None:
    assert {d["name"] for d in declarations()} == {
        "get_metrics",
        "get_pipeline_runs",
        "compare_counts",
        "get_quality",
        "get_logs",
        "get_source_requests",
        "get_changes",
        "get_contracts",
        "get_dependencies",
        "get_event_samples",
        "get_evidence",
    }
    assert all(d["parameters"]["additionalProperties"] is False for d in declarations())


@pytest.mark.parametrize(
    "change",
    [
        {"sql": "DELETE FROM observe.logs"},
        {"run_id": "foreign"},
        {"cutoff_at": "future"},
        {"component_id": "raw_ingest'; DROP TABLE x;--"},
        {"limit": 201},
        {"limit": "20"},
        {"bucket_size": 60},
        {"metric_names": ["undefined"]},
        {"metric_names": ["output_count"] * 7},
        {"start_at": "2026-12-19T00:00:00"},
        {"end_at": "2026-12-20T00:00:00Z"},
        {"component_id": "http://localhost"},
        {"component_id": "$(cat .env)"},
    ],
)
def test_closed_arguments(change: dict) -> None:
    args = {
        "component_id": "tracking_mart",
        "start_at": "2026-12-19T00:00:00Z",
        "end_at": "2026-12-19T00:01:00Z",
        "metric_names": ["output_count"],
    } | change
    with pytest.raises(ValidationError):
        MetricsArgs.model_validate(args)


@pytest.mark.parametrize(
    "tool,maximum",
    [
        ("get_pipeline_runs", 20),
        ("get_logs", 20),
        ("get_quality", 20),
        ("get_source_requests", 50),
        ("get_changes", 10),
        ("get_event_samples", 20),
    ],
)
def test_detail_bounds(tool: str, maximum: int) -> None:
    schema = ARGUMENTS[tool].model_json_schema()
    assert schema["properties"]["limit"]["maximum"] == maximum


def test_utc_range() -> None:
    now = datetime.now(UTC)
    with pytest.raises(ValidationError):
        MetricsArgs(
            component_id="source_api",
            start_at=now,
            end_at=now - timedelta(seconds=1),
            metric_names=["source_attempt_count"],
        )


@pytest.mark.parametrize("timestamp", [1797638400, "1797638400", "2026-12-19 00:00:00Z"])
def test_rfc3339_rejects_epoch_and_loose_dates(timestamp: object) -> None:
    with pytest.raises(ValidationError):
        MetricsArgs.model_validate(
            {
                "component_id": "tracking_mart",
                "start_at": timestamp,
                "end_at": "2026-12-19T00:01:00Z",
                "metric_names": ["output_count"],
            }
        )


def test_legacy_quality_fact_retains_unknown_component() -> None:
    from uuid import uuid4

    from custodian.agent.tool_contracts import QualityFact

    # Older captured schema omitted per-rule component identity.
    fact = QualityFact.model_validate(
        {
            "pipeline_run_id": uuid4(),
            "group": "contract",
            "rule_code": "contract",
            "total": 90,
            "violations": 0,
            "ratio": 0,
        }
    )
    assert fact.component_id is None


def test_tool_declarations_omit_display_titles_but_keep_validation_constraints() -> None:
    def check(node: object) -> None:
        if isinstance(node, dict):
            assert not isinstance(node.get("title"), str)
            for value in node.values():
                check(value)
        elif isinstance(node, list):
            for value in node:
                check(value)

    for declaration in declarations():
        check(declaration["parameters"])
    assert (
        next(d for d in declarations() if d["name"] == "get_contracts")["parameters"]["properties"][
            "limit"
        ]["maximum"]
        == 3
    )


@pytest.mark.parametrize(
    "intervals,complete",
    [
        ([(0, 60)], True),
        ([(0, 30), (30, 60)], True),
        ([(0, 20), (30, 60)], False),
        ([(0, 40), (30, 60)], False),
        ([(10, 60)], False),
        ([(0, 30)], False),
        ([], False),
    ],
)
def test_count_scope_uses_actual_window_boundaries(monkeypatch, intervals, complete):
    from uuid import uuid4

    from custodian.agent import tools
    from custodian.agent.tool_contracts import CountsArgs

    start = datetime(2026, 12, 22, tzinfo=UTC)
    rows = [
        dict(
            bucket_start=start + timedelta(seconds=a),
            bucket_end=start + timedelta(seconds=b),
            pipeline_run_id=uuid4(),
            raw_count=30,
            accepted=30,
            eligible=30,
            output_distinct=20,
            shipments=10,
            rejected=0,
            raw_distinct=30,
            backlog_count=0,
            validation_count=30,
            reported_window_output=20,
            emitted=20,
        )
        for a, b in intervals
    ]
    monkeypatch.setattr(tools, "windows", lambda *args: rows)
    args = CountsArgs(
        component_id="normalize_transform",
        start_at=start,
        end_at=start + timedelta(seconds=60),
        stage_a="eligible",
        stage_b="normalized",
        limit=4,
    )
    facts, _, partial = tools.ToolGateway("UNUSED", "UNUSED")._execute(
        None,
        {"source_run_id": uuid4(), "cutoff_at": start + timedelta(seconds=90)},
        args,
        "compare_counts",
    )
    assert partial is not complete
    assert all(f.upstream_count == 30 and f.downstream_count == 20 for f in facts)
