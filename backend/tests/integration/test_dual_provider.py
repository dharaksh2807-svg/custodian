"""PostgreSQL 18 integration tests for dual-provider policy, quotas, and fallback."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from custodian.agent.budget import Budget, BudgetStop
from custodian.agent.execution import Execution, record_quota_snapshot
from custodian.agent.provider import ProviderError, ProviderTurn
from custodian.config import Settings
from custodian.db.metadata import Metadata
from custodian.monitor.coordinator import run_once
from test_phase04 import prepared as prepared
from test_platform import migrated as migrated
from test_platform import sim as sim
from test_quota_separation import quota_case as quota_case


class StubProvider:
    def __init__(
        self,
        provider_id: str,
        model_id: str,
        *,
        mode: str = "live",
        error: ProviderError | None = None,
        text: str = "",
        usage: dict[str, int | None] | None = None,
        output_tokens_include_reasoning: bool = False,
        cost_usd: float | None = None,
    ) -> None:
        self.provider_id = provider_id
        self.model_id = model_id
        self.mode = mode
        self.error = error
        self.text = text
        self.usage = usage or {"input_tokens": 200, "output_tokens": 100, "total_tokens": 300}
        self.output_tokens_include_reasoning = output_tokens_include_reasoning
        self.cost_usd = cost_usd
        self.calls = 0

    def user(self, text: str) -> dict[str, Any]:
        return {"role": "user", "content": text}

    def results(self, calls: list[Any], results: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [{"calls": len(calls), "results": results}]

    async def generate(
        self,
        contents: list[Any],
        system: str,
        *,
        final: bool,
        timeout: float,
        output_tokens: int,
    ) -> ProviderTurn:
        self.calls += 1
        if self.error is not None:
            raise self.error
        return ProviderTurn(
            content=[{"role": "assistant", "content": self.text}],
            calls=[],
            text=self.text,
            finish_reason="STOP",
            usage=self.usage,
            cost_usd=self.cost_usd,
            cost_source="provider_reported" if self.cost_usd is not None else "unknown",
            output_tokens_include_reasoning=self.output_tokens_include_reasoning,
        )


def _grok_snapshot(meta: Metadata, path: Path) -> None:
    path.write_text(
        json.dumps(
            {
                "provider_id": "grok",
                "account_id": "team_test_01",
                "model_id": "grok-4.3",
                "rpm": 5,
                "tpm": 50000,
                "rpd": 12,
                "observed_daily_used": 0,
                "observed_at": datetime.now(UTC).isoformat(),
                "metadata_counts_toward_quota": True,
                "paid_credits_confirmed": True,
                "evidence_reference": "pg-test-grok-snapshot",
            }
        )
    )
    record_quota_snapshot(meta, path, "default")


def _gemini_snapshot(meta: Metadata, path: Path) -> None:
    path.write_text(
        json.dumps(
            {
                "provider_id": "gemini",
                "project_number": "1234567890",
                "model_id": "gemini-helium",
                "rpm": 5,
                "tpm": 50000,
                "rpd": 20,
                "observed_daily_used": 0,
                "observed_at": datetime.now(UTC).isoformat(),
                "metadata_counts_toward_quota": True,
                "free_tier_confirmed": True,
                "evidence_reference": "pg-test-gemini-snapshot",
            }
        )
    )
    record_quota_snapshot(meta, path, "default")


def _verify_model(
    settings: Settings, execution: Execution, provider_id: str, model_id: str
) -> None:
    budget = Budget(settings, execution)
    req = budget.reserve(
        None,
        0,
        operation="model_lookup",
        purpose="preflight",
        provider_id=provider_id,  # type: ignore[arg-type]
        model_id=model_id,
    )
    if provider_id == "grok":
        budget.verified(
            req,
            f"xai/{model_id}",
            ["responses", "function_calling", "structured_outputs"],
            provider_id="grok",
            model_id=model_id,
        )
    else:
        budget.verified(
            req,
            f"models/{model_id}",
            ["generateContent"],
            provider_id="gemini",
            model_id=model_id,
        )
    budget.result(req, "ok", payload={"model_name": model_id})


def test_independent_gemini_and_grok_quota_ledgers_and_paid_guard(
    quota_case: Any, tmp_path: Path
) -> None:
    base, _, meta = quota_case
    _gemini_snapshot(meta, tmp_path / "gem.json")
    _grok_snapshot(meta, tmp_path / "grok.json")
    settings = Settings(
        **(
            base.model_dump()
            | {
                "provider_mode": "live",
                "gemini_rpm_cap": 1,
                "xai_rpm_cap": 5,
                "xai_paid_authorized": False,
            }
        )
    )
    gem_exec = Execution.resolve(meta, "owner_development", "default", provider_id="gemini")
    grok_exec = Execution.resolve(meta, "owner_development", "default", provider_id="grok")
    _verify_model(settings, gem_exec, "gemini", "gemini-helium")
    _verify_model(settings, grok_exec, "grok", "grok-4.3")

    # Gemini RPM=1 is now exhausted, while Grok ledger stays completely separate.
    with pytest.raises(BudgetStop, match="rpm_budget"):
        Budget(settings, gem_exec).reserve(None, 100, provider_id="gemini")

    # Grok live generation is blocked while xai_paid_authorized is False.
    with pytest.raises(BudgetStop, match="paid_provider_not_authorized"):
        Budget(settings, grok_exec).reserve(None, 100, provider_id="grok")

    paid_settings = Settings(**(settings.model_dump() | {"xai_paid_authorized": True}))
    grok_req = Budget(paid_settings, grok_exec).reserve(None, 100, provider_id="grok")
    assert grok_req
    assert Budget(paid_settings, grok_exec).summary(provider_id="grok")["spent"] == 2
    assert Budget(paid_settings, gem_exec).summary(provider_id="gemini")["spent"] == 1


def test_provider_policy_and_transition_immutability_triggers(
    quota_case: Any, tmp_path: Path
) -> None:
    base, incident, meta = quota_case
    _gemini_snapshot(meta, tmp_path / "gem.json")
    settings = Settings(
        **(
            base.model_dump()
            | {
                "provider_mode": "live",
                "gemini_api_key": "dummy-gemini",
                "xai_api_key": "xai-" + "dummy-grok-key-0123456789",
                "provider_fallback_enabled": True,
                "provider_fallback_provider": "grok",
            }
        )
    )
    meta = Metadata(settings)
    execution = Execution.resolve(
        meta,
        "owner_development",
        "default",
        provider_id="gemini",
        fallback_enabled=True,
        fallback_provider="grok",
    )
    job = meta.enqueue(incident, uuid4(), execution=execution)
    with meta.connect() as conn, pytest.raises(psycopg.errors.RaiseException, match="immutable"):
        conn.execute(
            "UPDATE app.investigations SET requested_provider='grok' WHERE investigation_id=%s",
            (job,),
        )
    with meta.connect() as conn, pytest.raises(psycopg.errors.RaiseException, match="immutable"):
        conn.execute(
            "UPDATE app.investigations SET fallback_enabled=false WHERE investigation_id=%s",
            (job,),
        )
    assert meta.claim(job, execution=execution) is not None
    one = {
        "from_provider": "gemini",
        "from_model": "gemini-helium",
        "to_provider": "grok",
        "to_model": "grok-4.3",
        "reason": "unavailable",
        "error_code": "service_unavailable",
        "status_code": 503,
        "occurred_at": datetime.now(UTC).isoformat(),
    }
    meta.record_provider_transition(job, one)
    with pytest.raises(ValueError, match="provider_transition_limit_exceeded"):
        meta.record_provider_transition(job, one)
    with meta.connect() as conn, pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            "UPDATE app.investigations SET provider_transitions=%s WHERE investigation_id=%s",
            (json.dumps([one, one]), job),
        )


async def test_authorized_fallback_single_transition_preserves_attempt_and_combined_budget(
    quota_case: Any, tmp_path: Path
) -> None:
    base, incident, _ = quota_case
    settings = Settings(
        **(
            base.model_dump()
            | {
                "provider_mode": "live",
                "gemini_api_key": "dummy-gemini",
                "xai_api_key": "xai-" + "dummy-grok-key-0123456789",
                "xai_paid_authorized": True,
                "provider_fallback_enabled": True,
                "provider_fallback_provider": "grok",
                "job_max_requests": 3,
            }
        )
    )
    meta = Metadata(settings)
    _gemini_snapshot(meta, tmp_path / "gem.json")
    _grok_snapshot(meta, tmp_path / "grok.json")
    gem_exec = Execution.resolve(
        meta,
        "owner_development",
        "default",
        provider_id="gemini",
        fallback_enabled=True,
        fallback_provider="grok",
    )
    grok_exec = Execution.resolve(meta, "owner_development", "default", provider_id="grok")
    _verify_model(settings, gem_exec, "gemini", "gemini-helium")
    _verify_model(settings, grok_exec, "grok", "grok-4.3")

    job = meta.enqueue(incident, uuid4(), execution=gem_exec)
    primary = StubProvider(
        "gemini",
        "gemini-helium",
        error=ProviderError("service_unavailable", "HTTP 503 high demand", status_code=503),
    )
    inconclusive_draft = json.dumps(
        {
            "schema_version": "draft-2",
            "outcome": "inconclusive",
            "summary": "Insufficient evidence from synthetic test.",
            "candidates": [],
            "causal_edges": [],
            "missing_evidence": ["upstream_evidence_missing"],
            "limitations": ["offline stub test"],
        }
    )
    fallback = StubProvider(
        "grok",
        "grok-4.3",
        text=inconclusive_draft,
        usage={
            "input_tokens": 500,
            "output_tokens": 4096,
            "reasoning_tokens": 1500,
            "cached_tokens": 100,
            "total_tokens": 4596,
            "cost_in_usd_ticks": 9_500_000,
        },
        output_tokens_include_reasoning=True,
        cost_usd=0.00095,
    )
    assert await run_once(
        settings, job, provider=primary, fallback_provider=fallback, execution=gem_exec
    )
    assert primary.calls == 1
    assert fallback.calls == 1

    exported = meta.export(job)
    inv = exported["investigation"]
    assert inv["requested_provider"] == "gemini"
    assert inv["actual_provider"] == "grok"
    assert inv["actual_model_id"] == "grok-4.3"
    assert inv["request_count"] == 2  # Combined across BOTH providers!
    assert len(inv["provider_transitions"]) == 1
    assert inv["provider_transitions"][0]["error_code"] == "service_unavailable"
    acct = exported["provider_accounting"]
    assert acct["usage_by_provider"]["gemini"]["unknown_requests"] == 1
    assert acct["usage_by_provider"]["grok"]["measured_requests"] == 1
    assert acct["usage_by_provider"]["grok"]["reasoning_tokens"] == 1500
    assert acct["usage_by_provider"]["grok"]["cached_tokens"] == 100
    assert acct["usage_by_provider"]["grok"]["estimated_cost_usd"] == pytest.approx(0.00095)
    # Grok reasoning_tokens are already inside output_tokens=4096 (no false budget abort).
    # `prepared` disables verification_policy for manual turn fixtures, so validated draft
    # terminates with draft_validated cleanly.
    assert inv["termination_code"] == "draft_validated"
    assert "xai-" + "dummy-grok-key" not in json.dumps(exported)


async def test_rate_limit_429_does_not_trigger_fallback(quota_case: Any, tmp_path: Path) -> None:
    base, incident, _ = quota_case
    settings = Settings(
        **(
            base.model_dump()
            | {
                "provider_mode": "live",
                "gemini_api_key": "dummy-gemini",
                "xai_api_key": "xai-" + "dummy-grok-key-0123456789",
                "xai_paid_authorized": True,
                "provider_fallback_enabled": True,
                "provider_fallback_provider": "grok",
                "provider_max_retries": 0,
            }
        )
    )
    meta = Metadata(settings)
    _gemini_snapshot(meta, tmp_path / "gem.json")
    _grok_snapshot(meta, tmp_path / "grok.json")
    gem_exec = Execution.resolve(
        meta,
        "owner_development",
        "default",
        provider_id="gemini",
        fallback_enabled=True,
        fallback_provider="grok",
    )
    grok_exec = Execution.resolve(meta, "owner_development", "default", provider_id="grok")
    _verify_model(settings, gem_exec, "gemini", "gemini-helium")
    _verify_model(settings, grok_exec, "grok", "grok-4.3")

    job = meta.enqueue(incident, uuid4(), execution=gem_exec)
    primary = StubProvider(
        "gemini",
        "gemini-helium",
        error=ProviderError("rate_limited", "HTTP 429 quota exceeded", status_code=429),
    )
    fallback = StubProvider("grok", "grok-4.3")
    assert await run_once(
        settings, job, provider=primary, fallback_provider=fallback, execution=gem_exec
    )
    assert primary.calls == 1
    assert fallback.calls == 0  # MUST NOT circumvent 429 by switching providers!
    exported = meta.export(job)
    assert exported["investigation"]["provider_transitions"] == []
    assert exported["investigation"]["actual_provider"] == "gemini"


async def test_fallback_disabled_by_default_and_single_transition_cap(
    quota_case: Any, tmp_path: Path
) -> None:
    base, incident, _ = quota_case
    # Default settings: fallback disabled even if caller passes fallback_provider object.
    s_disabled = Settings(
        **(
            base.model_dump()
            | {
                "provider_mode": "live",
                "gemini_api_key": "dummy-gemini",
                "xai_api_key": "xai-" + "dummy-grok-key-0123456789",
                "xai_paid_authorized": True,
                "provider_max_retries": 0,
            }
        )
    )
    meta_disabled = Metadata(s_disabled)
    _gemini_snapshot(meta_disabled, tmp_path / "gem1.json")
    gem_exec_disabled = Execution.resolve(
        meta_disabled, "owner_development", "default", provider_id="gemini"
    )
    _verify_model(s_disabled, gem_exec_disabled, "gemini", "gemini-helium")
    job1 = meta_disabled.enqueue(incident, uuid4(), execution=gem_exec_disabled)
    p1 = StubProvider(
        "gemini",
        "gemini-helium",
        error=ProviderError("service_unavailable", "HTTP 503", status_code=503),
    )
    f1 = StubProvider("grok", "grok-4.3")
    assert await run_once(
        s_disabled, job1, provider=p1, fallback_provider=f1, execution=gem_exec_disabled
    )
    assert p1.calls == 1
    assert f1.calls == 0

    # Authorized fallback where BOTH primary and fallback return 503: exactly 1 transition.
    s_enabled = Settings(
        **(
            s_disabled.model_dump()
            | {
                "provider_fallback_enabled": True,
                "provider_fallback_provider": "grok",
                "job_max_requests": 3,
            }
        )
    )
    meta_enabled = Metadata(s_enabled)
    _grok_snapshot(meta_enabled, tmp_path / "grok2.json")
    gem_exec2 = Execution.resolve(
        meta_enabled,
        "owner_development",
        "default",
        provider_id="gemini",
        fallback_enabled=True,
        fallback_provider="grok",
    )
    grok_exec2 = Execution.resolve(
        meta_enabled, "owner_development", "default", provider_id="grok"
    )
    _verify_model(s_enabled, grok_exec2, "grok", "grok-4.3")
    # Wait past retry_throttled (1 minute) by shifting prior job's queued_at is prohibited
    # by immutability; use a fresh signal/incident from metadata instead.
    with meta_enabled.connect() as conn:
        sig_id = uuid4()
        inc_id = uuid4()
        orig = conn.execute(
            "SELECT * FROM app.incidents WHERE incident_id=%s", (incident,)
        ).fetchone()
        assert orig is not None
        orig_sig = conn.execute(
            "SELECT * FROM app.signals WHERE signal_id=%s", (orig["signal_id"],)
        ).fetchone()
        assert orig_sig is not None
        conn.execute(
            """INSERT INTO app.signals
            (signal_id,source_run_id,component_id,metric_name,window_start,window_end,
             observed,baseline,classification,severity,reason_code,metric_source_ids,
             dedup_key,basis,created_at)
            VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,clock_timestamp())""",
            (
                sig_id,
                orig_sig["source_run_id"],
                orig_sig["component_id"],
                orig_sig["metric_name"],
                orig_sig["window_start"],
                orig_sig["window_end"],
                orig_sig["observed"],
                orig_sig["baseline"],
                orig_sig["classification"],
                orig_sig["severity"],
                orig_sig["reason_code"],
                json.dumps(orig_sig["metric_source_ids"]),
                f"dual-provider-test-{sig_id}",
                json.dumps(orig_sig["basis"]),
            ),
        )
        conn.execute(
            """INSERT INTO app.incidents
            (incident_id,signal_id,source_run_id,title,state,opened_at,updated_at)
            VALUES(%s,%s,%s,%s,'open',clock_timestamp(),clock_timestamp())""",
            (inc_id, sig_id, orig["source_run_id"], "Second synthetic test incident"),
        )
    job2 = meta_enabled.enqueue(inc_id, uuid4(), execution=gem_exec2)
    p2 = StubProvider(
        "gemini",
        "gemini-helium",
        error=ProviderError("service_unavailable", "HTTP 503", status_code=503),
    )
    f2 = StubProvider(
        "grok",
        "grok-4.3",
        error=ProviderError("service_unavailable", "HTTP 503", status_code=503),
    )
    assert await run_once(
        s_enabled, job2, provider=p2, fallback_provider=f2, execution=gem_exec2
    )
    assert p2.calls == 1
    assert f2.calls == 1
    exp2 = meta_enabled.export(job2)
    assert len(exp2["investigation"]["provider_transitions"]) == 1
    assert exp2["investigation"]["request_count"] == 2
    assert exp2["investigation"]["state"] == "inconclusive"


async def test_explicit_hosted_gemini_to_groq_fallback_keeps_combined_limits(
    quota_case: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import os

    from test_quota_separation import snapshot

    base, incident, _ = quota_case
    settings = Settings(
        **(
            base.model_dump()
            | {
                "app_env": "demo",
                "gemini_api_key": "offline-gemini",
                "groq_api_key": "offline-groq",
                "groq_org_id": "synthetic_org",
                "hosted_groq_qualification": True,
                "provider_fallback_enabled": True,
                "provider_fallback_provider": "groq",
                "job_max_requests": 3,
            }
        )
    )
    meta = Metadata(settings)
    _gemini_snapshot(meta, tmp_path / "gem.json")
    snapshot(
        meta,
        tmp_path / "groq.json",
        provider_id="groq",
        org_id="synthetic_org",
        model_id=settings.groq_model,
        tpm=8000,
    )
    monkeypatch.setattr(os, "geteuid", lambda: 65532)
    primary_execution = Execution.resolve(
        meta, provider_id="gemini", fallback_enabled=True, fallback_provider="groq"
    )
    _verify_model(settings, primary_execution, "gemini", settings.gemini_model)
    secondary_execution = Execution.resolve(meta, provider_id="groq")
    budget = Budget(settings, secondary_execution)
    request = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(
        request, "groq/" + settings.groq_model, ["chat_completions"], provider_id="groq"
    )
    budget.result(request, "ok")
    job = meta.enqueue(incident, uuid4(), execution=primary_execution)
    primary = StubProvider(
        "gemini",
        settings.gemini_model,
        error=ProviderError("service_unavailable", "OFFLINE 503", status_code=503),
    )
    fallback = StubProvider(
        "groq",
        settings.groq_model,
        text=json.dumps(
            {
                "schema_version": "draft-2",
                "outcome": "inconclusive",
                "summary": "OFFLINE transport test",
                "candidates": [],
                "causal_edges": [],
                "missing_evidence": ["Captured mechanism incomplete"],
                "limitations": ["OFFLINE fixture"],
            }
        ),
    )
    # Deterministic token estimate for this stub; real token/RPM guards have separate tests.
    fallback.estimate_tokens = lambda *args, **kwargs: 500
    assert await run_once(
        settings, job, primary, execution=primary_execution, fallback_provider=fallback
    )
    result = meta.export(job)
    assert primary.calls == fallback.calls == 1, json.dumps(
        {"inv": result["investigation"], "trace": result["trace"]}, default=str
    )
    assert result["investigation"]["request_count"] == 2
    assert result["investigation"]["actual_provider"] == "groq"
    assert len(result["investigation"]["provider_transitions"]) == 1
    assert budget.summary()["reserve"] == 3
