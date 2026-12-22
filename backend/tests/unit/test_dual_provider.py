"""Offline dual-provider qualification tests (clearly labelled mocked/deterministic).

NO live external API requests are issued by this module.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
import pytest
from custodian.agent.contracts import Draft, DraftRejected, validate_draft
from custodian.agent.execution import QuotaSnapshot
from custodian.agent.grok_provider import (
    GrokInvestigationProvider,
    GrokLiveProvider,
    build_grok_request_body,
    xai_draft_schema,
    xai_tools_payload,
)
from custodian.agent.provider import (
    FunctionRequest,
    GeminiInvestigationProvider,
    ProviderError,
    build_investigation_provider,
)
from custodian.agent.providers import (
    classify_error_category,
    estimate_xai_worst_case_usd,
    fallback_allowed_for_error,
    summarize_provider_accounting,
    usage_kind_from_usage,
    xai_model_cost_usd,
)
from custodian.config import Settings
from custodian.evidence.report import verify_draft
from pydantic import SecretStr, ValidationError
from test_causal_verification import causal_case

FAKE_XAI_KEY = "xai-" + "FakeOfflineTestKey0123456789abcdef"


def _grok_settings(**overrides: Any) -> Settings:
    base: dict[str, Any] = {
        "_env_file": None,
        "app_env": "test",
        "provider_mode": "live",
        "default_provider": "grok",
        "xai_api_key": SecretStr(FAKE_XAI_KEY),
        "xai_model": "grok-4.3",
        "xai_paid_authorized": True,
    }
    base.update(overrides)
    return Settings(**base)


@pytest.mark.unit
def test_dual_provider_defaults_and_fallback_disabled_by_default() -> None:
    s = Settings(_env_file=None, app_env="test", provider_fallback_provider="")  # type: ignore[arg-type]
    assert s.default_provider == "gemini"
    assert s.provider_fallback_enabled is False
    assert s.provider_fallback_provider is None
    assert s.xai_model == "grok-4.3"
    assert s.xai_paid_authorized is False
    assert s.xai_daily_cap == 12
    assert s.xai_rpm_cap == 5
    assert s.xai_tpm_cap == 50000
    assert s.xai_demo_reserve == 3

    with pytest.raises(ValidationError):
        Settings(_env_file=None, provider_fallback_enabled=True)
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            default_provider="gemini",
            provider_fallback_enabled=True,
            provider_fallback_provider="gemini",
        )
    with pytest.raises(ValidationError):
        Settings(_env_file=None, xai_base_url="http://api.x.ai/v1")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, xai_base_url="https://evil.example.com/v1")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, xai_daily_cap=13)


@pytest.mark.unit
def test_xai_paid_guard_blocks_provider_configured_until_authorized() -> None:
    s = Settings(
        _env_file=None,
        app_env="test",
        provider_mode="live",
        default_provider="grok",
        xai_api_key=SecretStr(FAKE_XAI_KEY),
        xai_paid_authorized=False,
    )
    assert s.is_provider_configured("grok") is True
    assert s.provider_configured is False
    s_auth = _grok_settings()
    assert s_auth.provider_configured is True


@pytest.mark.unit
def test_xai_request_serialization_stateless_and_schema_valid() -> None:
    draft_schema = xai_draft_schema()
    assert draft_schema["type"] == "object"
    assert draft_schema["additionalProperties"] is False
    assert "$defs" in draft_schema
    assert "definitions" not in draft_schema

    tools = xai_tools_payload()
    assert len(tools) == 11
    for tool in tools:
        assert tool["type"] == "function"
        assert tool["parameters"]["type"] == "object"
        assert tool["parameters"].get("additionalProperties") is False

    gather = build_grok_request_body(
        model_id="grok-4.3",
        contents=[{"role": "user", "content": "Investigate incident"}],
        system="System rules",
        final=False,
        output_tokens=2000,
        reasoning_effort="low",
    )
    assert gather["store"] is False
    assert gather["reasoning"] == {"effort": "low"}
    assert "presence_penalty" not in gather
    assert "frequency_penalty" not in gather
    assert "stop" not in gather
    assert len(gather["tools"]) == 11
    assert "text" not in gather

    # grok-4.7 cannot disable reasoning; 'none' clamps to 'low'.
    synth = build_grok_request_body(
        model_id="grok-4.7",
        contents=[{"role": "user", "content": "Synthesize"}],
        system="Synth rules",
        final=True,
        output_tokens=4096,
        reasoning_effort="none",
    )
    assert synth["store"] is False
    assert synth["reasoning"] == {"effort": "low"}
    assert synth["text"]["format"]["type"] == "json_schema"
    assert synth["text"]["format"]["strict"] is True
    assert "tools" not in synth


@pytest.mark.unit
async def test_grok_function_call_normalization_and_hidden_reasoning_isolation() -> None:
    captured_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_requests.append(request)
        assert request.headers["authorization"] == f"Bearer {FAKE_XAI_KEY}"
        body = json.loads(request.content.decode())
        assert body["store"] is False
        return httpx.Response(
            200,
            json={
                "id": "resp_1",
                "status": "completed",
                "output": [
                    {
                        "type": "reasoning",
                        "id": "rs_1",
                        "summary": [{"type": "summary_text", "text": "PRIVATE_THOUGHT_SECRET"}],
                        "encrypted_content": "OPAQUE_CIPHERTEXT_123",
                    },
                    {
                        "type": "function_call",
                        "call_id": "call_abc",
                        "name": "get_metrics",
                        "arguments": json.dumps({"component_id": "tracking_mart"}),
                    },
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": "Checking tracking_mart."}],
                    },
                ],
                "usage": {
                    "input_tokens": 1000,
                    "output_tokens": 200,
                    "total_tokens": 1200,
                    "input_tokens_details": {"cached_tokens": 250},
                    "output_tokens_details": {"reasoning_tokens": 120},
                    "cost_in_usd_ticks": 16_000_000,
                },
            },
        )

    provider = GrokInvestigationProvider(
        _grok_settings(),
        async_transport=httpx.MockTransport(handler),
    )
    turn = await provider.generate(
        [provider.user("signal")],
        "system",
        final=False,
        timeout=10.0,
        output_tokens=2000,
    )
    assert len(captured_requests) == 1
    assert len(turn.calls) == 1
    assert turn.calls[0] == FunctionRequest(
        name="get_metrics",
        arguments={"component_id": "tracking_mart"},
        provider_call_id="call_abc",
    )
    # Private reasoning summary MUST NOT appear in visible text.
    assert "PRIVATE_THOUGHT_SECRET" not in turn.text
    assert turn.text == "Checking tracking_mart."
    assert turn.finish_reason == "STOP"
    assert turn.output_tokens_include_reasoning is True
    assert turn.usage["input_tokens"] == 1000
    assert turn.usage["output_tokens"] == 200
    assert turn.usage["cached_tokens"] == 250
    assert turn.usage["reasoning_tokens"] == 120
    assert turn.usage["cost_in_usd_ticks"] == 16_000_000
    assert turn.cost_usd == pytest.approx(0.0016)
    assert turn.cost_source == "provider_reported"

    # Follow-up results flatten cleanly into stateless Responses API input.
    results_items = provider.results(turn.calls, [{"status": "ok"}])
    assert results_items == [
        {
            "type": "function_call_output",
            "call_id": "call_abc",
            "output": '{"status":"ok"}',
        }
    ]
    serialized = provider.serialize_request(
        [provider.user("signal"), turn.content, results_items],
        "system",
        final=False,
        output_tokens=2000,
    )
    assert any(item.get("type") == "function_call_output" for item in serialized["input"])


@pytest.mark.unit
async def test_grok_malformed_tool_args_and_invalid_json_body() -> None:
    def bad_args(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "status": "completed",
                "output": [
                    {
                        "type": "function_call",
                        "call_id": "c1",
                        "name": "get_metrics",
                        "arguments": "{not valid json",
                    }
                ],
            },
        )

    p1 = GrokInvestigationProvider(_grok_settings(), async_transport=httpx.MockTransport(bad_args))
    with pytest.raises(ProviderError) as exc1:
        await p1.generate([p1.user("x")], "sys", final=False, timeout=5.0, output_tokens=500)
    assert exc1.value.code == "malformed_function_call"
    assert exc1.value.fallback_eligible is False

    def bad_body(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"<html>not json</html>")

    p2 = GrokInvestigationProvider(_grok_settings(), async_transport=httpx.MockTransport(bad_body))
    with pytest.raises(ProviderError) as exc2:
        await p2.generate([p2.user("x")], "sys", final=True, timeout=5.0, output_tokens=500)
    assert exc2.value.code == "invalid_structured_response"
    assert exc2.value.fallback_eligible is False


@pytest.mark.unit
async def test_grok_error_classification_and_credential_masking() -> None:
    cases = [
        (503, "service_unavailable", True, True, {"Retry-After": "2"}),
        (502, "service_unavailable", True, True, {}),
        (504, "service_unavailable", True, True, {}),
        (429, "rate_limited", True, False, {"Retry-After": "3"}),
        (401, "auth_error", False, False, {}),
        (403, "auth_error", False, False, {}),
        (400, "provider_bad_request", False, False, {}),
        (422, "provider_bad_request", False, False, {}),
    ]
    for status_code, expected_code, retryable, fb_eligible, headers in cases:

        def handler(
            _request: httpx.Request,
            code: int = status_code,
            hdrs: dict[str, str] = headers,
        ) -> httpx.Response:
            return httpx.Response(
                code,
                headers=hdrs,
                json={"error": {"message": f"failed with {FAKE_XAI_KEY}"}},
            )

        provider = GrokInvestigationProvider(
            _grok_settings(), async_transport=httpx.MockTransport(handler)
        )
        with pytest.raises(ProviderError) as exc:
            await provider.generate(
                [provider.user("x")], "sys", final=True, timeout=5.0, output_tokens=500
            )
        assert exc.value.code == expected_code
        assert exc.value.status_code == status_code
        assert exc.value.retryable is retryable
        assert exc.value.fallback_eligible is fb_eligible
        assert FAKE_XAI_KEY not in exc.value.message
        assert "[REDACTED]" in exc.value.message

    # Timeout and connection errors are fallback-eligible.
    def timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    p_timeout = GrokInvestigationProvider(
        _grok_settings(), async_transport=httpx.MockTransport(timeout_handler)
    )
    with pytest.raises(ProviderError) as t_exc:
        await p_timeout.generate(
            [p_timeout.user("x")], "sys", final=True, timeout=5.0, output_tokens=500
        )
    assert t_exc.value.code == "provider_timeout"
    assert t_exc.value.fallback_eligible is True

    def conn_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"conn failed {FAKE_XAI_KEY}")

    p_conn = GrokInvestigationProvider(
        _grok_settings(), async_transport=httpx.MockTransport(conn_handler)
    )
    with pytest.raises(ProviderError) as c_exc:
        await p_conn.generate(
            [p_conn.user("x")], "sys", final=True, timeout=5.0, output_tokens=500
        )
    assert c_exc.value.code == "provider_connection_error"
    assert c_exc.value.fallback_eligible is True
    assert FAKE_XAI_KEY not in c_exc.value.message


@pytest.mark.unit
async def test_grok_incomplete_response_maps_to_max_tokens() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "status": "incomplete",
                "incomplete_details": {"reason": "max_output_tokens"},
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": '{"outcome":"cand'}],
                    }
                ],
                "usage": {"input_tokens": 500, "output_tokens": 4096, "total_tokens": 4596},
            },
        )

    provider = GrokInvestigationProvider(
        _grok_settings(), async_transport=httpx.MockTransport(handler)
    )
    turn = await provider.generate(
        [provider.user("x")], "sys", final=True, timeout=5.0, output_tokens=4096
    )
    assert turn.finish_reason == "MAX_TOKENS"
    assert turn.usage["output_tokens"] == 4096


@pytest.mark.unit
def test_grok_smoke_rejects_unpaid_and_unknown_tool() -> None:
    unpaid = _grok_settings(xai_paid_authorized=False)
    live = GrokLiveProvider(unpaid)
    with pytest.raises(ProviderError, match="XAI_PAID_AUTHORIZED"):
        live.run_smoke_function_call(metric_name="synthetic_health_ping", timeout_sec=5.0)

    def unknown_tool(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "status": "completed",
                "output": [
                    {
                        "type": "function_call",
                        "call_id": "c9",
                        "name": "drop_database",
                        "arguments": "{}",
                    }
                ],
            },
        )

    paid = GrokLiveProvider(_grok_settings(), transport=httpx.MockTransport(unknown_tool))
    with pytest.raises(ProviderError) as exc:
        paid.run_smoke_function_call(metric_name="synthetic_health_ping", timeout_sec=5.0)
    assert exc.value.code == "invalid_tool_name"


@pytest.mark.unit
def test_grok_smoke_valid_round_trip_and_models_lookup() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if request.method == "GET" and request.url.path.endswith("/models"):
            return httpx.Response(
                200, json={"object": "list", "data": [{"id": "grok-4.3"}, {"id": "grok-4.7"}]}
            )
        if calls == 2:
            return httpx.Response(
                200,
                json={
                    "status": "completed",
                    "output": [
                        {
                            "type": "function_call",
                            "call_id": "c1",
                            "name": "get_smoke_test_metric",
                            "arguments": '{"metric_name":"synthetic_health_ping"}',
                        }
                    ],
                    "usage": {"input_tokens": 50, "output_tokens": 20, "total_tokens": 70},
                },
            )
        return httpx.Response(
            200,
            json={
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "content": [
                            {
                                "type": "output_text",
                                "text": json.dumps(
                                    {
                                        "metric_name": "synthetic_health_ping",
                                        "observed_value": 42.0,
                                        "unit": "ratio",
                                        "status": "ok",
                                    }
                                ),
                            }
                        ],
                    }
                ],
                "usage": {"input_tokens": 80, "output_tokens": 30, "total_tokens": 110},
            },
        )

    live = GrokLiveProvider(_grok_settings(), transport=httpx.MockTransport(handler))
    assert "grok-4.3" in live.list_available_models()
    smoke = live.run_smoke_function_call(metric_name="synthetic_health_ping", timeout_sec=5.0)
    assert smoke.function_called == "get_smoke_test_metric"
    assert smoke.structured_response.observed_value == 42.0
    assert smoke.input_tokens == 130
    assert smoke.output_tokens == 50
    assert smoke.total_tokens == 180


@pytest.mark.unit
def test_fallback_policy_matrix_and_cost_accounting() -> None:
    assert (
        fallback_allowed_for_error(
            fallback_enabled=False,
            transition_used=False,
            error_code="service_unavailable",
            status_code=503,
        )
        is False
    )
    assert (
        fallback_allowed_for_error(
            fallback_enabled=True,
            transition_used=True,
            error_code="service_unavailable",
            status_code=503,
        )
        is False
    )
    assert (
        fallback_allowed_for_error(
            fallback_enabled=True,
            transition_used=False,
            error_code="service_unavailable",
            status_code=503,
        )
        is True
    )
    assert fallback_allowed_for_error(
        fallback_enabled=True, transition_used=False, error_code="provider_timeout"
    ) is True
    assert fallback_allowed_for_error(
        fallback_enabled=True, transition_used=False, error_code="rate_limited", status_code=429
    ) is False
    assert fallback_allowed_for_error(
        fallback_enabled=True, transition_used=False, error_code="auth_error", status_code=401
    ) is False
    assert classify_error_category("invalid_draft")[2] is False

    # Cost math: reported ticks take precedence; short (<200k) and long (>=200k) context tiers.
    assert xai_model_cost_usd(
        "grok-4.3", input_tokens=1000, output_tokens=500, cost_in_usd_ticks=37_756_000
    ) == (0.003776, "provider_reported")
    # Short context (<200k prompt): 80k*$1.25 + 20k*$0.20 + 100k*$2.50 per 1M = $0.354
    assert xai_model_cost_usd(
        "grok-4.3", input_tokens=100_000, output_tokens=100_000, cached_tokens=20_000
    ) == (0.354, "estimated_list_price")
    # Long context (>=200k prompt): 800k*$2.50 + 200k*$0.40 + 1M*$5.00 per 1M = $7.08
    assert xai_model_cost_usd(
        "grok-4.3", input_tokens=1_000_000, output_tokens=1_000_000, cached_tokens=200_000
    ) == (7.08, "estimated_list_price")
    assert xai_model_cost_usd("grok-4.3", input_tokens=None, output_tokens=None) == (
        None,
        "unknown",
    )
    assert xai_model_cost_usd("unknown-grok-model", input_tokens=100, output_tokens=50) == (
        None,
        "unknown",
    )
    worst = estimate_xai_worst_case_usd(
        "grok-4.3", input_tokens_upper=24_000, output_tokens_upper=4_096
    )
    assert worst is not None and worst < 0.05

    assert usage_kind_from_usage({"input_tokens": 100}) == "measured"
    assert usage_kind_from_usage({"counted_input_tokens": 100}) == "estimated"
    assert usage_kind_from_usage({}) == "unknown"

    summary = summarize_provider_accounting(
        [
            {
                "provider_id": "gemini",
                "model_id": "gemini-helium",
                "status": "error",
                "input_tokens": None,
                "output_tokens": None,
                "total_tokens": None,
                "thinking_tokens": None,
                "cached_tokens": None,
                "usage_kind": "unknown",
                "estimated_cost_usd": None,
                "cost_source": "unknown",
            },
            {
                "provider_id": "grok",
                "model_id": "grok-4.3",
                "status": "ok",
                "input_tokens": 900,
                "output_tokens": 300,
                "total_tokens": 1200,
                "thinking_tokens": 80,
                "cached_tokens": 100,
                "cost_in_usd_ticks": 18_000_000,
                "estimated_cost_usd": 0.0018,
                "usage_kind": "measured",
                "cost_source": "provider_reported",
            },
        ]
    )
    assert summary["gemini"]["unknown_requests"] == 1
    assert summary["gemini"]["input_tokens"] is None
    assert summary["grok"]["measured_requests"] == 1
    assert summary["grok"]["reasoning_tokens"] == 80
    assert summary["grok"]["cached_tokens"] == 100
    assert summary["grok"]["estimated_cost_usd"] == pytest.approx(0.0018)


@pytest.mark.unit
def test_provider_factory_and_invalid_draft_rejection() -> None:
    s = Settings(
        _env_file=None,
        app_env="test",
        provider_mode="live",
        gemini_api_key=SecretStr("AIza" + "DummyKeyForUnitTesting1234567890"),
        xai_api_key=SecretStr(FAKE_XAI_KEY),
    )
    assert isinstance(build_investigation_provider(s, "gemini"), GeminiInvestigationProvider)
    assert isinstance(build_investigation_provider(s, "grok"), GrokInvestigationProvider)

    with pytest.raises(DraftRejected):
        validate_draft("{not-json", {})
    # Missing operands fails host verification even if syntactically valid draft-2.
    draft, snapshot = causal_case()
    draft.candidates[0].claims[0].object.operands = None
    data = snapshot.data
    data["job"] = dict(
        investigation_id=snapshot.scope.investigation_id,
        model_id="grok-4.3",
        provider_mode="live",
        prompt_version="investigation-v14",
        request_count=1,
        tool_count=6,
        input_tokens=100,
        output_tokens=50,
        wall_ms=100,
        requested_provider="grok",
        actual_provider="grok",
        actual_model_id="grok-4.3",
        fallback_enabled=False,
        fallback_provider=None,
        provider_transitions=[],
        provider_policy_version="dual-provider-v1",
    )
    data["draft"] = dict(
        investigation_id=snapshot.scope.investigation_id,
        draft=draft.model_dump(mode="json"),
        claim_refs=[],
    )
    from custodian.evidence.ledger import EvidenceSnapshot

    res = verify_draft(draft, EvidenceSnapshot.from_data(data))
    assert res.report.outcome == "inconclusive"
    assert res.data["provider"]["actual_provider"] == "grok"


@pytest.mark.unit
def test_verification_parity_between_gemini_and_grok_drafts() -> None:
    from custodian.evidence.ledger import EvidenceSnapshot

    draft, snapshot = causal_case()
    results = []
    for provider_id, model_id in (("gemini", "gemini-helium"), ("grok", "grok-4.3")):
        data = snapshot.data
        data["job"] = dict(
            investigation_id=snapshot.scope.investigation_id,
            model_id=model_id,
            provider_mode="live",
            prompt_version="investigation-v14",
            request_count=1,
            tool_count=6,
            input_tokens=500,
            output_tokens=200,
            wall_ms=500,
            requested_provider=provider_id,
            actual_provider=provider_id,
            actual_model_id=model_id,
            fallback_enabled=False,
            fallback_provider=None,
            provider_transitions=[],
            provider_policy_version="dual-provider-v1",
        )
        data["draft"] = dict(
            investigation_id=snapshot.scope.investigation_id,
            draft=draft.model_dump(mode="json"),
            claim_refs=[],
        )
        results.append(
            verify_draft(
                Draft.model_validate(draft.model_dump(mode="json")),
                EvidenceSnapshot.from_data(data),
            )
        )
    # Host outcome, root cause, confidence score, and claim decisions must match exactly.
    assert results[0].report.outcome == results[1].report.outcome == "diagnosed"
    assert results[0].report.root_cause == results[1].report.root_cause
    assert results[0].report.confidence == results[1].report.confidence
    assert results[0].data["claims"] == results[1].data["claims"]


@pytest.mark.unit
def test_quota_snapshot_validates_gemini_and_grok_separately() -> None:
    from datetime import UTC, datetime

    now = datetime.now(UTC)
    gem = QuotaSnapshot(
        provider_id="gemini",
        project_number="123456789",
        model_id="gemini-helium",
        rpm=5,
        tpm=250000,
        rpd=20,
        observed_daily_used=0,
        observed_at=now,
        free_tier_confirmed=True,
        evidence_reference="unit-test-gemini",
    )
    assert gem.provider_id == "gemini"

    grok = QuotaSnapshot(
        provider_id="grok",
        account_id="team_default",
        model_id="grok-4.3",
        rpm=5,
        tpm=50000,
        rpd=12,
        observed_daily_used=0,
        observed_at=now,
        paid_credits_confirmed=True,
        evidence_reference="unit-test-grok",
    )
    assert grok.provider_id == "grok"

    with pytest.raises(ValidationError):
        QuotaSnapshot(
            provider_id="grok",
            account_id="team_default",
            model_id="grok-4.3",
            rpm=5,
            tpm=50000,
            rpd=12,
            observed_daily_used=0,
            observed_at=now,
            paid_credits_confirmed=False,
            evidence_reference="must-fail-without-paid-confirm",
        )


@pytest.mark.security
def test_secret_scan_detects_xai_key_pattern(tmp_path: Path) -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "secret_scan", Path(__file__).resolve().parents[3] / "scripts" / "secret_scan.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sample = "XAI_API_KEY=" + "xai-" + "AbCdEfGhIjKlMnOpQrStUvWxYz012345"
    assert any(label == "xAI API key" and pat.search(sample) for label, pat in mod.PATTERNS)
    assert uuid4()
