"""Deterministic provider MOCKS over real isolated PostgreSQL; never live RCA proof."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import psycopg
import pytest
from custodian.agent.budget import Budget, BudgetStop
from custodian.agent.contracts import inconclusive
from custodian.agent.provider import FunctionRequest, ProviderError, ProviderTurn
from custodian.agent.tools import canonical
from custodian.config import Settings
from custodian.db.metadata import InvestigationError, Metadata
from custodian.monitor.coordinator import run_once
from custodian.monitor.service import poll
from psycopg.types.json import Jsonb
from test_platform import control, dsn, rows, ticks
from test_platform import migrated as migrated
from test_platform import sim as sim

pytestmark = pytest.mark.integration


@pytest.fixture
def prepared(sim: Any, monkeypatch: pytest.MonkeyPatch) -> tuple[Settings, UUID]:
    # These original turn-by-turn fixtures exercise historical manual jobs.
    # New hybrid tests restore the real snapshot before ordinary enqueue.
    monkeypatch.setattr("custodian.db.metadata.policy_snapshot", lambda: None)
    monkeypatch.setattr("custodian.db.metadata.verification_policy", lambda: None)
    with psycopg.connect(dsn(database="custodian"), autocommit=True) as conn:
        conn.execute("TRUNCATE app.provider_requests CASCADE")
    sim.seed_history()
    ticks(sim, 5)
    control(sim, transform="v2")
    ticks(sim, 13)
    settings = Settings(
        _env_file=None,
        app_env="test",
        provider_mode="mock",
        custodian_meta_dsn=dsn("custodian_meta", "custodian"),
        logiflow_reader_dsn=dsn("custodian_reader"),
    )
    poll(settings)
    with Metadata(settings).connect() as conn:
        incident = conn.execute(
            "SELECT incident_id FROM app.incidents ORDER BY opened_at DESC LIMIT 1"
        ).fetchone()["incident_id"]
    return settings, incident


class Scripted:
    mode = "mock"

    def __init__(self, names: list[str] | None = None, failure: str | None = None, rounds: int = 1):
        self.names = names or ["compare_counts", "get_changes", "get_quality"]
        self.failure = failure
        self.turns = 0
        self.links: list[str | None] = []
        self.entered = asyncio.Event()
        self.rounds = rounds
        self.requests: list[dict[str, Any]] = []

    def user(self, text: str) -> Any:
        return {"user": text}

    def results(self, calls: list[FunctionRequest], results: list[dict]) -> Any:
        self.links.extend(c.provider_call_id for c in calls)
        return {"responses": results}

    async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
        self.turns += 1
        self.requests.append({"contents": contents.copy(), "system": system, **kwargs})
        self.entered.set()
        if self.failure == "timeout":
            raise ProviderError("provider_timeout", "MOCK timeout", retryable=True)
        if self.failure == "transient" or (self.failure == "transient_once" and self.turns == 1):
            raise ProviderError("provider_error", "MOCK 429", retryable=True, status_code=429)
        if self.failure == "permanent":
            raise ProviderError("provider_error", "MOCK 401", status_code=401)
        if self.failure == "wait":
            await asyncio.sleep(60)
        if self.failure == "json" or (
            self.failure == "json_once"
            and kwargs["final"]
            and sum(r["final"] for r in self.requests) == 1
        ):
            return ProviderTurn(content={"model": "invalid"}, text="{not JSON")
        if not kwargs["final"] and (
            self.turns <= self.rounds or (self.failure == "transient_once" and self.turns == 2)
        ):
            context = json.loads(contents[0]["user"])
            signal = context["signal"]
            start = (
                datetime.fromisoformat(signal["window_start"]) - timedelta(seconds=30)
            ).isoformat()
            args = {
                "component_id": "normalize_transform",
                "start_at": start,
                "end_at": signal["window_end"],
                "limit": 3,
            }
            extras = {
                "compare_counts": {"stage_a": "eligible", "stage_b": "normalized"},
                "get_quality": {"component_id": "contract_validate", "rule_codes": ["contract"]},
                "get_source_requests": {"component_id": "source_api"},
            }
            calls = [
                FunctionRequest(
                    n,
                    args | extras.get(n, {}),
                    f"mock-call-{i}" if self.turns == 1 else f"mock-call-{self.turns}-{i}",
                )
                for i, n in enumerate(self.names)
            ]
            if self.failure == "arguments":
                calls = [FunctionRequest("get_logs", {"sql": "DROP TABLE data.logs"}, "bad-args")]
            if self.failure == "duplicate_id":
                calls[1].provider_call_id = calls[0].provider_call_id
            return ProviderTurn(
                content={"model_calls": [c.name for c in calls]},
                calls=calls,
                text=f"MOCK unverified public hypothesis round {self.turns}.",
                usage={"input_tokens": 100, "output_tokens": 50, "total_tokens": 150},
            )
        responses = [r for c in contents if isinstance(c, dict) for r in c.get("responses", [])]
        if kwargs["final"]:
            responses = json.loads(contents[0]["user"])["evidence"]
        refs = [r["evidence_ids"][0] for r in responses if r["fact_tables"]]
        if not refs:
            draft = inconclusive("MOCK source evidence unavailable").model_dump(mode="json")
        else:

            def claim(kind: str) -> dict:
                return {
                    "kind": kind,
                    "subject": "normalize_transform",
                    "predicate": "count_delta",
                    "object": {"field": "mock_contract_test", "value": 1},
                    "relation": "supports",
                    "evidence_ids": [refs[0]],
                    "statement": "MOCK-only draft referring to captured rows.",
                }

            draft = {
                "schema_version": "draft-1",
                "outcome": "candidate",
                "summary": "MOCK draft, not live RCA.",
                "candidates": [
                    {
                        "candidate_key": "leading",
                        "component_id": "normalize_transform",
                        "mechanism_code": "other",
                        "statement": "MOCK candidate",
                        "status": "candidate",
                        "claims": [claim(k) for k in ["symptom", "mechanism", "impact"]],
                        "missing_items": [],
                    },
                    {
                        "candidate_key": "alternative",
                        "component_id": "source_api",
                        "mechanism_code": "other",
                        "statement": "MOCK alternative",
                        "status": "insufficient",
                        "claims": [claim("alternative")],
                        "missing_items": ["MOCK missing observation"],
                    },
                ],
                "causal_edges": [
                    {
                        "from_component": "normalize_transform",
                        "to_component": "tracking_mart",
                        "relation": "observed_effect",
                        "evidence_ids": [refs[0]],
                        "status": "inferred",
                    }
                ],
                "missing_evidence": ["MOCK history check deferred"],
                "limitations": ["MOCK output is not diagnosis evidence."],
            }
            if self.failure == "citation":
                draft["causal_edges"][0]["evidence_ids"] = [str(uuid4())]
        return ProviderTurn(
            content={"model": "draft"},
            text=canonical(draft),
            usage={"input_tokens": 200, "output_tokens": 100, "total_tokens": 300},
        )


async def execute(
    prepared: tuple[Settings, UUID], provider: Scripted, **overrides: Any
) -> tuple[Metadata, UUID]:
    settings, incident = prepared
    settings = Settings(**(settings.model_dump() | overrides))
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    await run_once(settings, job, provider)
    return meta, job


@pytest.mark.parametrize(
    "names",
    [
        ["compare_counts", "get_changes", "get_quality"],
        ["get_source_requests", "get_pipeline_runs", "get_changes"],
    ],
)
async def test_mock_success_dynamic_selection_and_linkage(prepared: Any, names: list[str]) -> None:
    before = rows("SELECT * FROM observe.source_events ORDER BY intake_id")
    provider = Scripted(names)
    meta, job = await execute(prepared, provider)
    result = meta.export(job)
    assert result["investigation"]["state"] == "draft_complete"
    assert result["investigation"]["request_count"] == 3
    assert result["investigation"]["tool_count"] == 3
    assert [t["tool_name"] for t in result["tools"]] == names
    assert provider.links == ["mock-call-0", "mock-call-1", "mock-call-2"]
    assert result["draft"][0]["verification_state"] == "unverified"
    assert all(c["validation_state"] == "unverified" for c in result["draft"][0]["claim_refs"])
    assert rows("SELECT * FROM observe.source_events ORDER BY intake_id") == before
    assert not any("confidence" in str(d) for d in result["draft"])


async def test_multiple_gathering_rounds_then_isolated_synthesis(prepared: Any) -> None:
    provider = Scripted(rounds=2)
    meta, job = await execute(prepared, provider)
    result = meta.export(job)
    assert result["investigation"]["state"] == "draft_complete"
    assert result["investigation"]["request_count"] == 4
    assert result["investigation"]["tool_count"] == 6
    assert [r["final"] for r in provider.requests] == [False, False, False, True]
    final = provider.requests[-1]
    assert len(final["contents"]) == 1
    packet = json.loads(final["contents"][0]["user"])
    assert packet["incident_context"]["signal"]["signal_id"]
    assert len(packet["evidence"]) == 6
    assert {r["evidence_ids"][0] for r in packet["evidence"]} == {
        str(e["evidence_id"]) for e in result["evidence"]
    }
    assert all(r["source_refs"] for r in packet["evidence"])
    assert packet["hypotheses"] and not packet["repair_required"]
    assert "responses" not in final["contents"][0] and "model_calls" not in packet
    assert len(result["provider"]) == 4


async def test_two_requests_are_reserved_for_synthesis_and_repair(prepared: Any) -> None:
    provider = Scripted(rounds=5)
    meta, job = await execute(prepared, provider, job_max_requests=4)
    assert [r["final"] for r in provider.requests] == [False, False, True]
    packet = json.loads(provider.requests[-1]["contents"][0]["user"])
    assert "hypothesis round 1" in packet["hypotheses"]
    assert "hypothesis round 2" in packet["hypotheses"]
    assert meta.status(job)["state"] == "draft_complete"
    assert meta.status(job)["request_count"] == 3


async def test_unexpected_synthesis_calls_are_rejected_without_execution(prepared: Any) -> None:
    class CallsDuringSynthesis(Scripted):
        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            turn = await super().generate(contents, system, **kwargs)
            if kwargs["final"]:
                turn.calls = [FunctionRequest("get_logs", {}, "unexpected-final")]
            return turn

    provider = CallsDuringSynthesis()
    meta, job = await execute(prepared, provider)
    assert meta.status(job)["termination_code"] == "unexpected_final_function_call"
    assert meta.status(job)["request_count"] == 3
    assert meta.status(job)["tool_count"] == 3


async def test_cancellation_during_isolated_synthesis(prepared: Any) -> None:
    class WaitDuringSynthesis(Scripted):
        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            turn = await super().generate(contents, system, **kwargs)
            if kwargs["final"]:
                self.entered.set()
                await asyncio.sleep(60)
            return turn

    settings, incident = prepared
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    provider = WaitDuringSynthesis()
    task = asyncio.create_task(run_once(settings, job, provider))
    while not provider.requests or not provider.requests[-1]["final"]:
        await asyncio.sleep(0.01)
    meta.cancel(job)
    await asyncio.wait_for(task, 3)
    assert meta.status(job)["termination_code"] == "cancelled"
    assert meta.status(job)["request_count"] == 3
    assert meta.export(job)["provider"][-1]["status"] == "interrupted"


@pytest.mark.parametrize(
    "failure,expected,count",
    [
        ("transient", "provider_error", 2),
        ("timeout", "provider_timeout", 2),
        ("permanent", "provider_error", 1),
        ("json", "invalid_draft", 3),
        ("citation", "invalid_draft", 4),
        ("duplicate_id", "duplicate_function_id", 1),
    ],
)
async def test_mock_failure_is_inconclusive(
    prepared: Any, failure: str, expected: str, count: int
) -> None:
    meta, job = await execute(prepared, Scripted(failure=failure))
    assert meta.status(job)["termination_code"] == expected
    assert meta.status(job)["request_count"] == count
    assert meta.export(job)["draft"][0]["draft"]["outcome"] == "inconclusive"


@pytest.mark.parametrize("failure", ["json_once", "transient_once"])
async def test_single_bounded_repair_and_retry(prepared: Any, failure: str) -> None:
    provider = Scripted(failure=failure)
    meta, job = await execute(prepared, provider)
    assert meta.status(job)["state"] == "draft_complete"
    assert meta.status(job)["request_count"] == 4
    if failure == "json_once":
        packets = [json.loads(r["contents"][0]["user"]) for r in provider.requests if r["final"]]
        assert [p["repair_required"] for p in packets] == [False, True]
        assert packets[0]["evidence"] == packets[1]["evidence"]
        assert packets[0]["repair_errors"] == []
        assert packets[1]["repair_errors"][0]["category"] == "invalid_json"
        rejected = [t for t in meta.export(job)["trace"] if t["event_type"] == "draft_rejected"]
        assert len(rejected) == 1
        assert rejected[0]["safe_payload"]["request_id"]
        assert rejected[0]["safe_payload"]["errors"] == packets[1]["repair_errors"]
        assert "{not JSON" not in canonical(packets[1])


async def test_citation_diagnostics_and_ownership_are_scoped(prepared: Any) -> None:
    provider = Scripted(failure="citation")
    meta, job = await execute(prepared, provider)
    result = meta.export(job)
    rejected = [t["safe_payload"] for t in result["trace"] if t["event_type"] == "draft_rejected"]
    assert len(rejected) == 2
    assert all(r["errors"][0]["category"] == "invalid_evidence_reference" for r in rejected)
    assert rejected[0]["request_id"] != rejected[1]["request_id"]
    packet = json.loads(provider.requests[-1]["contents"][0]["user"])
    assert packet["repair_errors"] == rejected[0]["errors"]
    assert packet["repair_errors"][0]["path"] == ["causal_edges", 0, "evidence_ids", 0]
    ref = UUID(str(result["evidence"][0]["evidence_id"]))
    assert meta.foreign_evidence(job, {ref}) == set()
    assert meta.foreign_evidence(uuid4(), {ref}) == {ref}


async def test_reported_usage_does_not_replace_serialized_preflight(prepared: Any) -> None:
    class ExpensiveContext(Scripted):
        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            turn = await super().generate(contents, system, **kwargs)
            turn.usage["input_tokens"] = 9900
            return turn

    provider = ExpensiveContext(rounds=2)
    meta, job = await execute(prepared, provider)
    # The fresh packet is independently estimated from its complete serialized body.
    assert [r["final"] for r in provider.requests] == [False, False, False, True]
    assert meta.status(job)["termination_code"] == "draft_validated"
    assert meta.status(job)["request_count"] == 4


@pytest.mark.parametrize("text_mode", ["empty", "truncated", "complete"])
async def test_token_limited_synthesis_is_never_accepted(prepared: Any, text_mode: str) -> None:
    class TokenLimited(Scripted):
        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            turn = await super().generate(contents, system, **kwargs)
            if kwargs["final"]:
                turn.finish_reason = "FinishReason.MAX_TOKENS"
                if text_mode != "complete":
                    turn.text = "" if text_mode == "empty" else '{"schema_version":'
                turn.usage = {
                    "input_tokens": 200,
                    "output_tokens": 100,
                    "thinking_tokens": 1900,
                    "total_tokens": 2200,
                }
            return turn

    provider = TokenLimited()
    meta, job = await execute(prepared, provider)
    assert meta.status(job)["termination_code"] == "invalid_draft"
    assert meta.status(job)["request_count"] == 4
    assert sum(r["thinking_tokens"] or 0 for r in meta.export(job)["provider"]) == 3800


@pytest.mark.parametrize(
    "thinking,expected", [(3596, "draft_validated"), (3597, "reported_output_budget")]
)
async def test_synthesis_combined_token_accounting(
    prepared: Any, thinking: int, expected: str
) -> None:
    class Usage(Scripted):
        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            turn = await super().generate(contents, system, **kwargs)
            if kwargs["final"]:
                turn.usage = {
                    "input_tokens": 200,
                    "output_tokens": 500,
                    "thinking_tokens": thinking,
                    "total_tokens": 700 + thinking,
                }
            return turn

    meta, job = await execute(prepared, Usage())
    assert meta.status(job)["termination_code"] == expected
    assert meta.status(job)["request_count"] == 3


async def test_synthesis_context_overflow_stops_before_dispatch(
    prepared: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("custodian.agent.loop.synthesis_packet", lambda *args, **kw: "x" * 30000)
    provider = Scripted()
    meta, job = await execute(prepared, provider)
    assert meta.status(job)["termination_code"] == "context_budget"
    assert meta.status(job)["request_count"] == 2
    assert [r["final"] for r in provider.requests] == [False, False]


async def test_invalid_arguments_and_source_denial(prepared: Any) -> None:
    provider = Scripted(failure="arguments")
    meta, job = await execute(prepared, provider)
    assert meta.status(job)["state"] == "inconclusive"
    assert meta.export(job)["tools"][0]["error_code"] == "invalid_arguments"
    packet = json.loads(provider.requests[-1]["contents"][0]["user"])
    assert packet["evidence"][0]["status"] == "error"
    assert packet["evidence"][0]["error"]["code"] == "invalid_arguments"
    assert packet["evidence"][0]["evidence_ids"] == []


async def test_real_source_denial_after_enqueue(prepared: Any) -> None:
    settings, incident = prepared
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    settings = Settings(**(settings.model_dump() | {"logiflow_reader_dsn": dsn("custodian_meta")}))
    await run_once(settings, job, Scripted())
    result = meta.export(job)
    assert result["investigation"]["state"] == "inconclusive"
    assert not result["evidence"]
    assert all(t["error_code"] == "source_unavailable" for t in result["tools"])


@pytest.mark.parametrize(
    "overrides,code",
    [
        ({"job_max_requests": 1}, "draft_validated"),
        ({"job_max_tools": 1}, "tool_budget"),
        ({"max_context_tokens": 500}, "context_budget"),
    ],
)
async def test_server_budgets(prepared: Any, overrides: dict, code: str) -> None:
    meta, job = await execute(prepared, Scripted(), **overrides)
    assert meta.status(job)["termination_code"] == code
    assert meta.status(job)["request_count"] <= meta.status(job)["request_limit"]
    assert meta.status(job)["tool_count"] <= meta.status(job)["tool_limit"]


async def test_cancellation_during_provider(prepared: Any) -> None:
    settings, incident = prepared
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    provider = Scripted(failure="wait")
    task = asyncio.create_task(run_once(settings, job, provider))
    await provider.entered.wait()
    meta.cancel(job)
    await asyncio.wait_for(task, 3)
    assert meta.status(job)["termination_code"] == "cancelled"
    assert meta.status(job)["request_count"] == 1
    assert meta.export(job)["provider"][0]["status"] == "interrupted"


def test_duplicate_queue_restart_and_terminal_immutability(prepared: Any) -> None:
    settings, incident = prepared
    meta = Metadata(settings)
    key = uuid4()
    job = meta.enqueue(incident, key)
    assert Metadata(settings).enqueue(incident, key) == job
    with pytest.raises(InvestigationError, match="duplicate_active"):
        meta.enqueue(incident, uuid4())
    with meta.runner_lock() as locked:
        assert locked
        with Metadata(settings).runner_lock() as second:
            assert not second
        assert meta.claim(job)
    with Metadata(settings).runner_lock() as locked:
        assert locked
        Metadata(settings).recover()
    assert meta.status(job)["state"] == "interrupted"
    assert meta.status(job)["termination_code"] == "service_restart"
    with meta.connect() as conn, pytest.raises(psycopg.errors.RaiseException, match="terminal"):
        conn.execute(
            "UPDATE app.investigations SET state='running' WHERE investigation_id=%s", (job,)
        )


def test_daily_reserve_is_durable_and_all_audit_is_append_only(prepared: Any) -> None:
    settings, _ = prepared
    settings = Settings(**(settings.model_dump() | {"provider_mode": "live"}))
    for _ in range(9):
        with Metadata(settings).connect() as conn:
            conn.execute(
                """INSERT INTO app.provider_requests(request_id,model_id,operation,
                input_reserved,output_reserved,purpose,provider_mode,requested_at)
                VALUES(%s,'gemini-helium','historical',0,0,'historical','live',
                clock_timestamp()-interval '2 minutes')""",
                (uuid4(),),
            )
    assert Budget(settings).summary()["available"] == 0
    with pytest.raises(BudgetStop, match="daily_quota_reserve"):
        Budget(settings).reserve(None, 0, operation="model_lookup", purpose="preflight")
    with Metadata(settings).connect(autocommit=True) as conn:
        for table in [
            "provider_requests",
            "provider_results",
            "model_verifications",
            "investigation_drafts",
        ]:
            from psycopg import sql

            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                conn.execute(sql.SQL("DELETE FROM app.{}").format(sql.Identifier(table)))


def test_rpm_tpm_and_crash_reservation(prepared: Any) -> None:
    settings, _ = prepared
    settings = Settings(**(settings.model_dump() | {"provider_mode": "live", "gemini_rpm_cap": 1}))
    request = Budget(settings).reserve(None, 0, operation="model_lookup", purpose="preflight")
    # No result deliberately: crashed/in-flight request still consumes quota after restart.
    assert request and Budget(settings).summary()["spent"] == 1
    with pytest.raises(BudgetStop, match="rpm_budget"):
        Budget(settings).reserve(None, 0, operation="model_lookup", purpose="preflight")


def test_expired_cutoff_and_scope(prepared: Any) -> None:
    settings, incident = prepared
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    with meta.connect() as conn, pytest.raises(psycopg.errors.RaiseException, match="immutable"):
        conn.execute(
            "UPDATE app.investigations SET context=%s WHERE investigation_id=%s",
            (Jsonb({"answer": "forbidden"}), job),
        )
    # Clock fixture changes the claim-time clock only, never the immutable source cutoff.
    from unittest.mock import patch

    class Later(datetime):
        @classmethod
        def now(cls, tz: Any = None) -> datetime:
            return datetime.now(UTC) + timedelta(minutes=2)

    with patch("custodian.db.metadata.datetime", Later):
        assert meta.claim(job) is None
    assert meta.status(job)["termination_code"] == "expired_cutoff"


async def test_wall_deadline_leaves_no_provider_task(prepared: Any) -> None:
    import time

    started = time.monotonic()
    meta, job = await execute(
        prepared, Scripted(failure="wait"), job_timeout_sec=10, provider_request_timeout_sec=10
    )
    assert meta.status(job)["termination_code"] == "deadline"
    assert time.monotonic() - started < 10
    assert meta.status(job)["wall_ms"] < 10000


def test_tpm_budget_and_unverified_model(prepared: Any) -> None:
    settings, _ = prepared
    settings = Settings(
        **(settings.model_dump() | {"provider_mode": "live", "gemini_tpm_cap": 1000})
    )
    budget = Budget(settings)
    with pytest.raises(BudgetStop, match="model_not_verified"):
        budget.reserve(None, 100)
    request = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(request, "models/gemini-helium", ["generateContent"])
    budget.result(request, "ok")
    # Isolate token admission from the independent current-availability guard.
    scope = budget.execution.provider_scope
    if scope == "legacy-unverified":
        scope = "google-project/123456789"
    policy_id = uuid4()
    with psycopg.connect(dsn(database="custodian"), autocommit=True) as conn:
        conn.execute(
            "INSERT INTO app.provider_quota_policies "
            "(policy_id,provider_id,project_scope,model_id,rpm,tpm,rpd,observed_daily_used,"
            "observed_at,metadata_counts_toward_quota,free_tier_confirmed,evidence_reference,"
            "recorded_by_uid) VALUES(%s,'gemini',%s,'gemini-helium',5,50000,20,0,"
            "clock_timestamp(),true,true,'DETERMINISTIC TPM FIXTURE',1000)",
            (policy_id, scope),
        )
        conn.execute(
            "INSERT INTO app.provider_credential_bindings "
            "(binding_id,credential_profile,policy_id,recorded_by_uid) "
            "VALUES(%s,'default',%s,1000)",
            (uuid4(), policy_id),
        )
    with pytest.raises(BudgetStop, match="tpm_budget"):
        Budget(settings).reserve(None, 100)


def test_retained_source_survives_wall_clock_freshness_expiry(prepared: Any) -> None:
    settings, incident = prepared
    with psycopg.connect(dsn(), autocommit=True) as source:
        # Explicit source-readiness fixture, not a diagnosis mechanism.
        source.execute(
            "UPDATE data.pipeline_runs SET started_at=started_at-interval '5 minutes',"
            "finished_at=finished_at-interval '5 minutes'"
        )
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    assert meta.status(job)["state"] == "queued"
    meta.finish(job, "interrupted", "cancelled")


def test_competing_detector_poll_returns_busy_without_mutation(prepared: Any) -> None:
    import time

    settings, _ = prepared
    meta = Metadata(settings)
    with meta.connect() as holder:
        holder.execute("SELECT pg_advisory_xact_lock(281704)")
        before = holder.execute("SELECT count(*) AS n FROM app.detector_windows").fetchone()
        started = time.monotonic()
        result = poll(settings)
        assert result["status"] == "busy"
        assert result["windows"] == result["signals"] == 0
        assert time.monotonic() - started < 0.5
        assert holder.execute("SELECT count(*) AS n FROM app.detector_windows").fetchone() == before
    assert poll(settings)["windows"] == 0


def test_incident_cli_is_read_only_during_detector_poll(
    prepared: Any, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from custodian import cli

    settings, incident = prepared
    meta = Metadata(settings)
    monkeypatch.setattr(cli, "Settings", lambda **kwargs: settings)
    monkeypatch.setattr("sys.argv", ["custodian", "incidents"])
    with meta.connect() as holder:
        holder.execute("SELECT pg_advisory_xact_lock(281704)")
        assert cli.main() == 0
    output = json.loads(capsys.readouterr().out)
    assert str(incident) in [row["incident_id"] for row in output]


async def test_shutdown_cancels_and_drains_inflight_source_read(
    prepared: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import threading
    import time

    from custodian.agent.loop import InvestigationLoop
    from custodian.agent.tools import ToolGateway

    settings, incident = prepared
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    started = threading.Event()
    original = ToolGateway._execute

    def slow_read(self: Any, conn: Any, scope: Any, arguments: Any, name: str) -> Any:
        started.set()
        conn.execute("SELECT pg_sleep(10)")
        return original(self, conn, scope, arguments, name)

    monkeypatch.setattr(ToolGateway, "_execute", slow_read)
    with meta.runner_lock() as locked:
        assert locked
        claimed = meta.claim(job)
        assert claimed
        signal = claimed["context"]["signal"]
        arguments = {
            "component_id": "normalize_transform",
            "start_at": signal["window_start"],
            "end_at": signal["window_end"],
        }
        loop = InvestigationLoop(settings, Scripted())
        task = asyncio.create_task(loop.tool(job, "get_pipeline_runs", arguments))
        assert await asyncio.to_thread(started.wait, 2)
        cancelled_at = time.monotonic()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert time.monotonic() - cancelled_at < 1.5
        result = meta.export(job)
        assert len(result["tools"]) == 1
        assert result["tools"][0]["status"] == "timeout"
        assert not result["evidence"]
        meta.finish(job, "interrupted", "test_shutdown")


async def test_large_post_tool_protocol_switches_to_lossless_synthesis(prepared: Any) -> None:
    class ExpandedProtocol(Scripted):
        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            turn = await super().generate(contents, system, **kwargs)
            if self.turns == 1:
                turn.content["opaque_fixture"] = "x" * 24000
            return turn

    provider = ExpandedProtocol()
    meta, job = await execute(prepared, provider)
    result = meta.export(job)
    assert result["investigation"]["state"] == "draft_complete"
    assert [r["final"] for r in provider.requests] == [False, False, True]
    packet = json.loads(provider.requests[-1]["contents"][0]["user"])
    assert len(packet["evidence"]) == 3
    assert {ref for r in packet["evidence"] for ref in r["evidence_ids"]} == {
        str(e["evidence_id"]) for e in result["evidence"]
    }
    assert all(r["source_refs"] for r in packet["evidence"])
    audit = [e["safe_payload"] for e in result["trace"] if e["event_type"] == "context_prepared"]
    assert audit[-1]["history_selection"] == "fresh_synthesis"
    assert audit[-1]["omitted_evidence_ids"] == []
    assert all(0 < r["timeout"] <= 60 for r in provider.requests)


async def test_completed_protocol_can_restart_gathering_with_all_evidence(prepared: Any) -> None:
    class Expanded(Scripted):
        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            turn = await super().generate(contents, system, **kwargs)
            if self.turns == 1:
                turn.content["opaque_fixture"] = "x" * 24000
            return turn

    provider = Expanded(names=["compare_counts"], rounds=2)
    meta, job = await execute(prepared, provider)
    assert meta.status(job)["state"] == "draft_complete"
    assert [r["final"] for r in provider.requests] == [False, False, False, True]
    reset = json.loads(provider.requests[1]["contents"][0]["user"])
    assert len(reset["evidence"]) == 1
    assert "output_contract" not in reset
    assert reset["signal"]


@pytest.mark.parametrize("reason", ["tpm_budget", "rpm_budget"])
async def test_tpm_wait_through_normal_entry_preserves_request_limits(
    prepared: Any, monkeypatch: pytest.MonkeyPatch, reason: str
) -> None:
    original = Budget.reserve
    congested = False

    def reserve(self: Budget, *args: Any, **kwargs: Any) -> UUID:
        nonlocal congested
        if not congested:
            congested = True
            raise BudgetStop(reason, retry_after_sec=0.01)
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Budget, "reserve", reserve)
    provider = Scripted()
    meta, job = await execute(prepared, provider)
    result = meta.export(job)
    assert result["investigation"]["state"] == "draft_complete"
    assert result["investigation"]["timeout_seconds"] == 300
    assert result["investigation"]["request_count"] == len(provider.requests) == 3
    assert result["investigation"]["request_limit"] == 8
    assert result["investigation"]["tool_limit"] == 12
    assert sum(t["event_type"] == "provider_capacity_wait" for t in result["trace"]) == 1


@pytest.mark.parametrize("quota_reason", ["tpm_budget", "rpm_budget"])
async def test_cancel_during_quota_wait_spends_zero_requests(
    prepared: Any, monkeypatch: pytest.MonkeyPatch, quota_reason: str
) -> None:
    trace = Metadata.trace

    def congested(*args: Any, **kwargs: Any) -> UUID:
        raise BudgetStop(quota_reason, retry_after_sec=1)

    def cancel_on_wait(self: Metadata, job: UUID, kind: str, payload: dict) -> None:
        trace(self, job, kind, payload)
        if kind == "provider_capacity_wait":
            self.cancel(job)

    monkeypatch.setattr(Budget, "reserve", congested)
    monkeypatch.setattr(Metadata, "trace", cancel_on_wait)
    provider = Scripted()
    meta, job = await execute(prepared, provider)
    assert meta.status(job)["termination_code"] == "cancelled"
    assert meta.status(job)["request_count"] == 0
    assert not meta.export(job)["provider"]
    assert not provider.requests


async def test_stage_output_budget_through_validation_and_single_repair(prepared: Any) -> None:
    class LargeSynthesis(Scripted):
        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            turn = await super().generate(contents, system, **kwargs)
            if kwargs["final"]:
                # Deterministic usage fixture exercises the exact combined ceiling.
                turn.usage = {
                    "input_tokens": 200,
                    "output_tokens": 3000,
                    "thinking_tokens": 1096,
                    "total_tokens": 4296,
                }
            return turn

    provider = LargeSynthesis(failure="json_once")
    meta, job = await execute(prepared, provider)
    result = meta.export(job)
    assert result["investigation"]["state"] == "draft_complete"
    assert result["investigation"]["request_count"] == 4
    assert [r["output_tokens"] for r in provider.requests] == [2000, 2000, 4096, 4096]
    assert [r["output_reserved"] for r in result["provider"]] == [2000, 2000, 4096, 4096]
    errors = [e for e in result["trace"] if e["event_type"] == "draft_rejected"]
    assert len(errors) == 1 and not errors[0]["safe_payload"]["repair_attempt"]
    assert result["investigation"]["timeout_seconds"] == 300
    assert result["investigation"]["request_limit"] == 8
    assert result["investigation"]["tool_limit"] == 12


def test_fresh_native_admission_ignores_unfinalized_future_logical_window(prepared: Any) -> None:
    settings, incident = prepared
    with psycopg.connect(dsn(), autocommit=True) as source:
        source.execute(
            "INSERT INTO data.pipeline_runs SELECT "
            "(jsonb_populate_record(NULL::data.pipeline_runs,to_jsonb(p)||%s)).* "
            "FROM data.pipeline_runs p ORDER BY p.bucket_end DESC LIMIT 1",
            (
                Jsonb(
                    {
                        "pipeline_run_id": str(uuid4()),
                        "bucket_start": (datetime.now(UTC) + timedelta(minutes=2)).isoformat(),
                        "bucket_end": (datetime.now(UTC) + timedelta(minutes=3)).isoformat(),
                    }
                ),
            ),
        )
    job = Metadata(settings).enqueue(incident, uuid4())
    assert Metadata(settings).status(job)["state"] == "queued"
