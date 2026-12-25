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
    assert meta.status(job)["context"]["investigation_policy"]["version"] == "hybrid-v5"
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


@pytest.mark.parametrize("temporal_source", ["contract", "change"])
async def test_typed_contract_collection_binds_real_validator_and_source_revision(
    quota_case: Any,
    tmp_path: Path,
    sim: Any,
    temporal_source: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from custodian.agent.contracts import Candidate
    from custodian.agent.tool_contracts import ContractFact
    from custodian.evidence.causal import affected_observations, mechanism, reconciliations
    from custodian.evidence.ledger import load_snapshot
    from custodian.monitor.service import poll

    settings, _, _ = quota_case
    settings = type(settings)(**(settings.model_dump() | {"max_context_tokens": 24000}))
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
    from contract_proposal import proposal
    from custodian.agent.tools import canonical
    from custodian.evidence.report import verification_policy

    monkeypatch.setattr("custodian.db.metadata.verification_policy", verification_policy)
    monkeypatch.setattr("custodian.db.metadata.policy_snapshot", policy_snapshot)
    snapshot(meta, tmp_path / "capacity.json", rpd=20)
    owner = Execution.resolve(meta, "owner_development")
    budget = Budget(settings, owner)
    preflight = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(preflight, "models/gemini-helium", ["generateContent"])
    budget.result(preflight, "ok")
    job = meta.enqueue(incident, uuid4(), execution=owner)

    class ContractProposal(Scripted):
        mode = "live"  # Isolated deterministic transport exercises durable count accounting.

        async def count_tokens(self, *args: Any, **kwargs: Any) -> int:
            return 1000  # Explicit fixture measurement, never a genuine tokenizer result.

        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            observed = meta.export(job)
            draft = proposal(
                observed, observed["investigation"]["context"]["signal"], temporal_source
            )
            return ProviderTurn(
                content={"model": "deterministic fixture"},
                text=canonical(draft),
                usage={"input_tokens": 200, "output_tokens": 100, "total_tokens": 300},
            )

    await run_once(settings, job, ContractProposal(), execution=owner)
    exported = meta.export(job)
    assert exported["investigation"]["state"] == "diagnosed", json.dumps(
        {k: exported[k] for k in ("investigation", "trace", "verification")}, indent=2
    )
    assert exported["verification"][-1]["result"]["report"]["confidence"]["score"] >= 70
    contracts = [
        f
        for e in exported["evidence"]
        for f in ToolResponse.model_validate(e["facts"]).facts
        if isinstance(f, ContractFact)
    ]
    assert len(contracts) == 3
    assert {f.mismatch_count for f in contracts} == {0, 90}
    assert all(f.expected_schema["status"]["type"] == "string" for f in contracts)
    assert any(f.previous_manifest == "{status:string,contract_version:1}" for f in contracts)
    with meta.connect() as conn:
        conn.read_only = True
        snap = load_snapshot(job, conn)
    assert not snap.critical_failure, snap.integrity
    affected = affected_observations(snap.observations, snap.data["signal"])
    candidate = Candidate(
        candidate_key="source_shape",
        component_id="source_api",
        mechanism_code="contract_mismatch",
        statement="Observed incompatible shape",
        status="candidate",
        claims=[exported["draft"][0]["draft"]["candidates"][0]["claims"][0]],
        missing_items=[],
    )
    assert mechanism(candidate, snap.observations, affected, reconciliations(affected), ())
    assert exported["investigation"]["tool_count"] <= 8


@pytest.mark.parametrize("changed_packet", [False, True])
async def test_identical_generation_retry_reuses_only_exact_complete_token_count(
    quota_case: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    changed_packet: bool,
) -> None:
    from custodian.agent.loop import context_estimate
    from custodian.agent.provider import ProviderError

    settings, incident, meta = quota_case
    monkeypatch.setattr("custodian.db.metadata.policy_snapshot", policy_snapshot)
    snapshot(meta, tmp_path / "quota-count.json", rpd=20)
    owner = Execution.resolve(meta, "owner_development")
    budget = Budget(settings, owner)
    checked = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(checked, "models/gemini-helium", ["generateContent"])
    budget.result(checked, "ok")
    # Force the complete-request count path without changing application budgets.
    monkeypatch.setattr(
        "custodian.agent.loop.context_estimate",
        lambda *args, **kwargs: settings.max_context_tokens + 1,
    )

    class CountedRetry(Scripted):
        mode = "live"  # Deterministic isolated transport.
        counts = 0
        generations = 0

        async def count_tokens(self, *args: Any, **kwargs: Any) -> int:
            self.counts += 1
            return 1000

        async def generate(self, *args: Any, **kwargs: Any) -> ProviderTurn:
            self.generations += 1
            if self.generations == 1:
                raise ProviderError(
                    "provider_error", "MOCK high demand", retryable=True, status_code=503
                )
            return await super().generate(*args, **kwargs)

    provider = CountedRetry()
    from custodian.agent.loop import synthesis_packet

    def packet(*args: Any, **kwargs: Any) -> str:
        value = json.loads(synthesis_packet(*args, **kwargs))
        if changed_packet and provider.generations:
            value["hypotheses"] = "MOCK revised packet requiring a fresh complete count"
        return json.dumps(value, sort_keys=True)

    monkeypatch.setattr("custodian.agent.loop.synthesis_packet", packet)
    job = meta.enqueue(incident, uuid4(), execution=owner)
    await run_once(settings, job, provider, execution=owner)
    assert provider.counts == (2 if changed_packet else 1)
    assert provider.generations == 2
    assert meta.status(job)["request_count"] == (4 if changed_packet else 3)
    assert meta.status(job)["state"] == "draft_complete"
    monkeypatch.setattr("custodian.agent.loop.context_estimate", context_estimate)


@pytest.mark.parametrize("context_restart", [False, True])
async def test_native_gemini_reference_synthesis_survives_context_projection(
    quota_case: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, context_restart: bool
) -> None:
    """Real native entry/ledger with scripted transport, zero external operations."""
    from custodian.agent.provider import ProviderError

    settings, incident, meta = quota_case
    monkeypatch.setattr("custodian.db.metadata.policy_snapshot", policy_snapshot)
    snapshot(meta, tmp_path / "quota-reference.json", rpd=20)
    execution = Execution.resolve(meta)
    budget = Budget(settings, execution)
    lookup = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(lookup, "models/gemini-helium", ["generateContent"])
    budget.result(lookup, "ok")
    if context_restart:
        monkeypatch.setattr(
            "custodian.agent.loop.context_estimate",
            lambda *args, with_tools=True, **kwargs: (
                settings.max_context_tokens + 1 if with_tools else 1000
            ),
        )

    class Unavailable(Scripted):
        mode = "live"
        diagnostic_contract = True

        async def generate(self, contents, system, **kwargs):
            self.turns += 1
            assert kwargs["final"]
            projected = json.loads(contents[0]["user"])
            assert "encoding" in projected and "fact_catalog" in projected
            assert "output_contract" in projected
            raise ProviderError("auth_error", "SCRIPTED unavailable transport", retryable=False)

    provider = Unavailable()
    job = meta.enqueue(incident, uuid4(), execution=execution)
    await run_once(settings, job, provider, execution=execution)
    status = meta.status(job)
    assert provider.turns == status["request_count"] == 1
    assert status["state"] == "inconclusive"
    assert status["termination_code"] == "auth_error"
