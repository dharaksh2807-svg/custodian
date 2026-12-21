"""Hybrid normal entry points over isolated PostgreSQL, deterministic model only."""

import asyncio
import json
import threading
from pathlib import Path
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from custodian.agent.budget import Budget
from custodian.agent.execution import Execution
from custodian.agent.framework import initial_requests, policy_snapshot
from custodian.agent.provider import FunctionRequest, ProviderTurn
from custodian.agent.tool_contracts import ChangeFact, ToolResponse
from custodian.db.metadata import Metadata
from custodian.monitor.coordinator import run_once
from test_phase04 import Scripted
from test_phase04 import prepared as prepared
from test_platform import control, ticks
from test_platform import migrated as migrated
from test_platform import sim as sim
from test_quota_separation import quota_case as quota_case
from test_quota_separation import snapshot

pytestmark = pytest.mark.integration


@pytest.fixture
def hybrid(prepared: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setattr("custodian.db.metadata.policy_snapshot", policy_snapshot)
    return prepared


async def test_host_collects_mechanism_before_first_generation(hybrid: Any) -> None:
    settings, incident = hybrid
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    assert meta.status(job)["context"]["investigation_policy"]["version"] == "hybrid-v2"
    provider = Scripted()
    await run_once(settings, job, provider)
    result = meta.export(job)
    assert result["investigation"]["state"] == "draft_complete"
    assert result["investigation"]["request_count"] == 1
    assert provider.requests[0]["final"]
    assert "object.operands" in provider.requests[0]["system"]
    assert "count_ratio cannot bind a metric fact" in provider.requests[0]["system"]
    packet = json.loads(provider.requests[0]["contents"][0]["user"])
    assert packet["incident_context"]["host_collection"]["ready_for_draft"]
    assert result["investigation"]["tool_count"] == 6
    assert {q["tool_name"] for q in result["tools"]} >= {
        "get_pipeline_runs",
        "compare_counts",
        "get_quality",
        "get_changes",
        "get_dependencies",
    }
    captures = [ToolResponse.model_validate(e["facts"]) for e in result["evidence"]]
    assert any(isinstance(f, ChangeFact) and f.sanitized_diff for r in captures for f in r.facts)
    stages = [e["safe_payload"] for e in result["trace"] if e["event_type"] == "stage_selected"]
    assert stages[0]["reason"] == "host_coverage_ready"


async def test_missing_observations_cannot_be_overridden_by_model_ready(
    hybrid: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from custodian.agent.tools import ToolGateway

    original = ToolGateway._execute

    def unavailable(self: Any, conn: Any, job: Any, args: Any, name: str) -> Any:
        if name in ("get_changes", "get_logs", "get_quality", "get_source_requests"):
            return [], ["observe.logs"], True
        return original(self, conn, job, args, name)

    monkeypatch.setattr(ToolGateway, "_execute", unavailable)
    settings, incident = hybrid
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    provider = Scripted(rounds=0)
    await run_once(settings, job, provider)
    result = meta.export(job)
    assert result["investigation"]["state"] == "inconclusive"
    assert result["investigation"]["tool_count"] <= 12
    assert not any(request["final"] for request in provider.requests)


async def test_task_cancellation_during_host_source_read_drains_before_terminal(
    hybrid: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from custodian.agent.tools import ToolGateway

    entered = threading.Event()
    original = ToolGateway._execute

    def slow(self: Any, conn: Any, *args: Any) -> Any:
        entered.set()
        conn.execute("SELECT pg_sleep(5)")
        return original(self, conn, *args)

    monkeypatch.setattr(ToolGateway, "_execute", slow)
    settings, incident = hybrid
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    provider = Scripted()
    task = asyncio.create_task(run_once(settings, job, provider))
    assert await asyncio.to_thread(entered.wait, 3)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(task, 3)
    assert meta.status(job)["termination_code"] == "cancelled"
    assert meta.status(job)["request_count"] == 0
    assert not provider.requests


def test_job_policy_is_immutable_through_metadata_role(hybrid: Any) -> None:
    settings, incident = hybrid
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    with (
        pytest.raises(psycopg.errors.RaiseException, match="scope is immutable"),
        meta.connect() as conn,
    ):
        conn.execute("UPDATE app.investigations SET context='{}' WHERE investigation_id=%s", (job,))
    assert meta.status(job)["context"]["investigation_policy"] == policy_snapshot()
    meta.finish(job, "interrupted", "cancelled")


async def test_contract_observations_select_neighboring_revision_query(
    hybrid: Any, sim: Any
) -> None:
    from custodian.monitor.service import poll

    settings, _ = hybrid
    control(sim, transform="v1", contract="1")
    ticks(sim, 78)
    poll(settings)
    control(sim, transform="v1", contract="2")
    ticks(sim, 19)
    poll(settings)
    meta = Metadata(settings)
    with meta.connect() as conn:
        incident = conn.execute(
            "SELECT incident_id FROM app.incidents ORDER BY opened_at DESC LIMIT 1"
        ).fetchone()["incident_id"]
    job = meta.enqueue(incident, uuid4())
    provider = Scripted()
    await run_once(settings, job, provider)
    result = meta.export(job)
    assert any(
        q["tool_name"] == "get_changes" and q["arguments"]["component_id"] == "contract_validate"
        for q in result["tools"]
    )
    assert any(
        q["tool_name"] == "get_changes" and q["arguments"]["component_id"] == "source_api"
        for q in result["tools"]
    )
    assert result["investigation"]["state"] == "draft_complete", {
        "termination": result["investigation"]["termination_code"],
        "readiness": [
            e["safe_payload"] for e in result["trace"] if e["event_type"] == "framework_readiness"
        ],
        "tools": [(t["tool_name"], t["arguments"], t["row_count"]) for t in result["tools"]],
    }
    assert result["investigation"]["tool_count"] <= 12


@pytest.mark.parametrize("repeat", [False, True])
async def test_model_followup_must_be_novel_and_host_ready(
    quota_case: Any, monkeypatch: pytest.MonkeyPatch, repeat: bool, tmp_path: Path
) -> None:
    from datetime import datetime, timedelta

    from custodian.agent.tools import ToolGateway

    original = ToolGateway._execute

    def wide_revision_unavailable(self: Any, conn: Any, job: Any, args: Any, name: str) -> Any:
        if name == "get_changes" and (args.end_at - args.start_at).total_seconds() > 30:
            return [], ["observe.changes", "observe.artifacts"], True
        return original(self, conn, job, args, name)

    monkeypatch.setattr(ToolGateway, "_execute", wide_revision_unavailable)

    class Targeted(Scripted):
        mode = "live"  # MOCK transport on an isolated network, durable accounting only.

        async def count_tokens(self, *args: Any, **kwargs: Any) -> int:
            return 100  # Deterministic tokenizer fixture, never a live measurement.

        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            if kwargs["final"]:
                return await super().generate(contents, system, **kwargs)
            self.turns += 1
            self.requests.append({"contents": contents.copy(), "system": system, **kwargs})
            if repeat:
                request = initial_requests(ctx)[0]
            else:
                end = datetime.fromisoformat(ctx["signal"]["window_start"])
                request = FunctionRequest(
                    "get_changes",
                    {
                        "component_id": ctx["recorded_pipeline_components"][0]["component_id"],
                        "start_at": (end - timedelta(seconds=30)).isoformat(),
                        "end_at": end.isoformat(),
                        "limit": 4,
                    },
                )
            return ProviderTurn(content={"model": "MOCK targeted request"}, calls=[request])

    settings, incident, meta = quota_case
    monkeypatch.setattr("custodian.db.metadata.policy_snapshot", policy_snapshot)
    snapshot(meta, tmp_path / "quota.json", rpd=20)
    owner = Execution.resolve(meta, "owner_development")
    budget = Budget(settings, owner)
    verification = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(verification, "models/gemini-helium", ["generateContent"])
    budget.result(verification, "ok")
    job = meta.enqueue(incident, uuid4(), execution=owner)
    ctx = meta.status(job)["context"]
    provider = Targeted()
    await run_once(settings, job, provider, execution=owner)
    result = meta.export(job)
    assert [r["final"] for r in provider.requests] == ([False] if repeat else [False, True])
    assert result["investigation"]["termination_code"] == (
        "repeated_tool_request" if repeat else "draft_validated"
    )
    origins = [
        e["safe_payload"]["origin"] for e in result["trace"] if e["event_type"] == "tool_requested"
    ]
    assert origins.count("host") <= 8
    assert origins.count("model") == (0 if repeat else 1)
    assert result["investigation"]["tool_count"] == len(origins) <= 12
