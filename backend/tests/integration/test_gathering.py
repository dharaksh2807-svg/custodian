"""Incident-aware retrieval and progression over real PostgreSQL, MOCK model only."""

import json
from typing import Any
from uuid import uuid4

import pytest
from custodian.agent.budget import Budget, BudgetStop
from custodian.agent.provider import ProviderTurn
from custodian.agent.tool_contracts import MetricFact
from custodian.db.metadata import Metadata
from custodian.monitor.coordinator import run_once
from test_phase03 import gateway
from test_phase04 import Scripted
from test_phase04 import prepared as prepared
from test_platform import migrated as migrated
from test_platform import sim as sim

pytestmark = pytest.mark.integration


def test_sql_and_bytes_preserve_incident_and_preceding_window(prepared: Any) -> None:
    settings, incident = prepared
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    context = meta.status(job)["context"]
    signal = context["signal"]
    response = gateway().call(
        job,
        "get_metrics",
        {
            "component_id": "tracking_mart",
            "start_at": context["allowed_start"],
            "end_at": context["allowed_end"],
            "limit": 60,
            "metric_names": [
                "completeness_ratio",
                "output_count",
                "distinct_shipments",
                "freshness_lag_s",
                "invalid_sequence_rate",
            ],
        },
    )
    assert response.status == "partial" and response.truncated
    assert response.coverage.affected_complete and response.coverage.preceding_complete
    assert response.coverage.omitted_facts > 0
    assert len(response.model_dump_json().encode()) <= 8192
    assert any(
        isinstance(f, MetricFact) and f.end.isoformat() == signal["window_end"]
        for f in response.facts
    )
    fetched = gateway().call(job, "get_evidence", {"evidence_id": str(response.evidence_ids[0])})
    assert fetched.coverage == response.coverage and fetched.facts == response.facts


async def test_rolling_rpm_wait_resumes_gathering_with_slots_for_final(
    prepared: Any, monkeypatch: Any
) -> None:
    settings, incident = prepared
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    original = Budget.reserve
    blocked = False

    def reserve(self: Budget, *args: Any, **kwargs: Any) -> Any:
        nonlocal blocked
        if not blocked and meta.status(job)["request_count"] == 1:
            blocked = True
            raise BudgetStop("rpm_budget", retry_after_sec=0.01)
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Budget, "reserve", reserve)
    provider = Scripted(rounds=2)
    await run_once(settings, job, provider)
    assert [r["final"] for r in provider.requests] == [False, False, False, True]
    result = meta.export(job)
    assert result["investigation"]["state"] == "draft_complete"
    assert result["investigation"]["request_count"] == 4
    assert any(e["event_type"] == "provider_capacity_wait" for e in result["trace"])
    stages = [e["safe_payload"] for e in result["trace"] if e["event_type"] == "stage_selected"]
    assert stages[-1]["reason"] == "model_ready"
    assert json.loads(provider.requests[-1]["contents"][0]["user"])["evidence"]


@pytest.mark.parametrize("partial_text", ["", "Unfinished hypothesis"])
async def test_truncated_gathering_cannot_signal_readiness(
    prepared: Any, partial_text: str
) -> None:
    class Truncated(Scripted):
        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            turn = await super().generate(contents, system, **kwargs)
            if self.turns == 2:
                return ProviderTurn(
                    content={"model": "MOCK incomplete gathering"},
                    text=partial_text,
                    usage={"input_tokens": 100, "thinking_tokens": 2000, "output_tokens": None},
                    finish_reason="FinishReason.MAX_TOKENS",
                )
            return turn

    settings, incident = prepared
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    provider = Truncated()
    await run_once(settings, job, provider)
    result = meta.export(job)
    assert result["investigation"]["state"] == "inconclusive"
    assert result["investigation"]["termination_code"] == "gathering_truncated"
    assert result["investigation"]["request_count"] == 2
    assert not any(request["final"] for request in provider.requests)
    assert result["draft"][0]["draft"]["outcome"] == "inconclusive"
