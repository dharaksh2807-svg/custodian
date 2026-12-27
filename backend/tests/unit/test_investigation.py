"""Provider wire/contract tests are deterministic mocks, no network or diagnosis claims."""

from __future__ import annotations

import json
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from custodian.agent.contracts import Draft, inconclusive, validate_draft
from custodian.agent.prompts import SYSTEM
from custodian.agent.provider import FunctionRequest, GeminiInvestigationProvider, ProviderError
from custodian.config import Settings
from google.genai import types
from pydantic import SecretStr, ValidationError


@pytest.fixture(autouse=True)
def block_network_transports(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("network forbidden in offline provider tests")

    async def forbidden_async(*args: object, **kwargs: object) -> None:
        forbidden()

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", forbidden)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", forbidden_async)


@pytest.mark.parametrize(
    "field,value",
    [
        ("job_max_requests", 9),
        ("job_max_tools", 13),
        ("job_timeout_sec", 301),
        ("max_context_tokens", 24001),
        ("max_output_tokens", 2001),
        ("job_max_concurrent", 2),
        ("provider_max_retries", 2),
        ("provider_request_timeout_sec", 61),
        ("gemini_daily_cap", 31),
        ("gemini_rpm_cap", 6),
        ("gemini_tpm_cap", 50001),
    ],
)
def test_hard_caps_cannot_be_raised(field: str, value: int) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **{field: value})


def test_draft_never_accepts_model_confidence_or_unanchored_causes() -> None:
    draft = inconclusive("missing observations").model_dump(mode="json")
    draft["confidence"] = 100
    with pytest.raises(ValidationError):
        Draft.model_validate(draft)
    assert (
        validate_draft(inconclusive("provider unavailable").model_dump_json(), {})[0].outcome
        == "inconclusive"
    )
    assert "UNTRUSTED DATA" in SYSTEM and "temporal correlation alone" in SYSTEM


def test_response_ids_are_preserved_exactly() -> None:
    provider = GeminiInvestigationProvider(
        Settings(_env_file=None, provider_mode="live", gemini_api_key=SecretStr("test-placeholder"))
    )
    calls = [
        FunctionRequest("get_logs", {}, str(uuid4())),
        FunctionRequest("get_metrics", {}, None),
    ]
    content = provider.results(calls, [{"status": "empty"}, {"status": "error"}])
    assert [part.function_response.id for part in content.parts] == [
        c.provider_call_id for c in calls
    ]
    assert [part.function_response.name for part in content.parts] == [c.name for c in calls]


async def test_sdk_manual_mode_zero_hidden_retries_and_opaque_content(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorded = []
    content = types.Content(
        role="model",
        parts=[
            types.Part(
                function_call=types.FunctionCall(name="get_logs", args={}, id="provider-id-7"),
                thought_signature=b"opaque-signature",
            )
        ],
    )

    class Client:
        def __init__(self, **kwargs: object):
            recorded.append(kwargs)
            self.aio = self
            self.models = self

        async def __aenter__(self) -> Client:
            return self

        async def __aexit__(self, *args: object) -> None:
            pass

        async def generate_content(self, **kwargs: object) -> object:
            recorded.append(kwargs)
            return SimpleNamespace(
                candidates=[SimpleNamespace(content=content, finish_reason="STOP")],
                usage_metadata=SimpleNamespace(
                    prompt_token_count=123,
                    candidates_token_count=11,
                    thoughts_token_count=9,
                    total_token_count=143,
                ),
            )

    monkeypatch.setattr("google.genai.Client", Client)
    provider = GeminiInvestigationProvider(
        Settings(_env_file=None, provider_mode="live", gemini_api_key=SecretStr("test-placeholder"))
    )
    turn = await provider.generate(
        [provider.user("observed signal")],
        "instructions",
        final=False,
        timeout=2,
        output_tokens=2000,
    )
    assert turn.content is content
    assert turn.calls[0].provider_call_id == "provider-id-7"
    assert turn.usage["thinking_tokens"] == 9
    assert recorded[0]["http_options"].retry_options.attempts == 1
    config = recorded[1]["config"]
    assert config.automatic_function_calling.disable
    assert config.max_output_tokens == 2000
    assert len(config.tools[0].function_declarations) == 11
    assert not config.thinking_config.include_thoughts
    linked = provider.results(turn.calls, [{"status": "empty"}])
    await provider.generate(
        [turn.content, linked], "instructions", final=False, timeout=2, output_tokens=2000
    )
    assert recorded[3]["contents"][0] is content
    assert recorded[3]["contents"][1].parts[0].function_response.id == "provider-id-7"


async def test_sdk_serializes_fresh_synthesis_without_function_protocol(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from google import genai

    requests = []
    real_client = genai.Client

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(json.loads(request.content))
        parts = [{"text": inconclusive("offline observation missing").model_dump_json()}]
        if len(requests) == 1:
            parts = [{"functionCall": {"name": "get_logs", "args": {}, "id": "wire-1"}}]
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"role": "model", "parts": parts}, "finishReason": "STOP"}
                ],
                "usageMetadata": {
                    "promptTokenCount": 12,
                    "candidatesTokenCount": 8,
                    "totalTokenCount": 20,
                },
            },
        )

    def client(**kwargs: object) -> object:
        kwargs["http_options"].async_client_args = {"transport": httpx.MockTransport(respond)}
        return real_client(**kwargs)

    monkeypatch.setattr(genai, "Client", client)
    provider = GeminiInvestigationProvider(
        Settings(_env_file=None, provider_mode="live", gemini_api_key=SecretStr("test-placeholder"))
    )
    initial = provider.user("observed signal")
    first = await provider.generate(
        [initial], "gather evidence", final=False, timeout=2, output_tokens=2000
    )
    history = [initial, first.content, provider.results(first.calls, [{"status": "empty"}])]
    second = await provider.generate(
        history, "gather evidence", final=False, timeout=2, output_tokens=2000
    )
    assert not second.calls  # Historical calls in the request are never newly returned calls.
    await provider.generate(
        [provider.user('{"evidence":[],"incident_context":{"signal":"observed"}}')],
        "synthesize evidence",
        final=True,
        timeout=2,
        output_tokens=4096,
    )
    assert len(requests) == 3
    assert len(requests[0]["tools"][0]["functionDeclarations"]) == 11
    paired = requests[1]["contents"]
    assert paired[1]["parts"][0]["functionCall"]["id"] == "wire-1"
    assert paired[2]["parts"][0]["functionResponse"]["id"] == "wire-1"
    final = requests[2]
    assert requests[0]["generationConfig"]["thinkingConfig"] == {
        "include_thoughts": False,
        "thinking_level": "MINIMAL",
    }
    assert requests[1]["generationConfig"]["thinkingConfig"] == {
        "include_thoughts": False,
        "thinking_level": "MINIMAL",
    }
    assert final["generationConfig"]["thinkingConfig"] == {
        "include_thoughts": False,
        "thinking_level": "MINIMAL",
    }
    assert final["generationConfig"]["maxOutputTokens"] == 4096
    assert "tools" not in final and "toolConfig" not in final
    assert final["generationConfig"]["responseMimeType"] == "application/json"
    assert "responseJsonSchema" not in final["generationConfig"]
    assert len(final["contents"]) == 1 and final["contents"][0]["role"] == "user"
    assert all(set(part) == {"text"} for part in final["contents"][0]["parts"])


@pytest.mark.parametrize("status", [200, 400])
async def test_sdk_empty_token_limit_and_unsupported_thinking(
    monkeypatch: pytest.MonkeyPatch, status: int
) -> None:
    from google import genai

    real_client = genai.Client
    dispatched = []

    def respond(request: httpx.Request) -> httpx.Response:
        dispatched.append(json.loads(request.content))
        payload = {
            "error": {
                "code": 400,
                "message": "Unsupported thinking level",
                "status": "INVALID_ARGUMENT",
            }
        }
        if status == 200:
            payload = {
                "candidates": [{"finishReason": "MAX_TOKENS"}],
                "usageMetadata": {
                    "promptTokenCount": 50,
                    "thoughtsTokenCount": 2000,
                    "totalTokenCount": 2050,
                },
            }
        return httpx.Response(status, json=payload)

    def client(**kwargs: object) -> object:
        kwargs["http_options"].async_client_args = {"transport": httpx.MockTransport(respond)}
        return real_client(**kwargs)

    monkeypatch.setattr(genai, "Client", client)
    provider = GeminiInvestigationProvider(
        Settings(_env_file=None, provider_mode="live", gemini_api_key=SecretStr("test-placeholder"))
    )
    if status == 400:
        with pytest.raises(ProviderError) as error:
            await provider.generate(
                [provider.user("evidence")], "synthesize", final=True, timeout=2, output_tokens=2000
            )
        assert error.value.status_code == 400 and not error.value.retryable
    else:
        turn = await provider.generate(
            [provider.user("evidence")], "synthesize", final=True, timeout=2, output_tokens=2000
        )
        assert not turn.text and not turn.calls
        assert turn.usage["thinking_tokens"] == 2000
        assert turn.finish_reason.endswith("MAX_TOKENS")
    assert len(dispatched) == 1


@pytest.mark.parametrize("protocol", ["function_call", "function_response"])
async def test_synthesis_rejects_historical_protocol_before_dispatch(
    protocol: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden_client(**kwargs: object) -> None:
        raise AssertionError("network dispatch forbidden in offline tests")

    monkeypatch.setattr("google.genai.Client", forbidden_client)
    provider = GeminiInvestigationProvider(
        Settings(_env_file=None, provider_mode="live", gemini_api_key=SecretStr("test-placeholder"))
    )
    part = types.Part(**{protocol: {"name": "get_logs"}})
    with pytest.raises(ProviderError, match="text-only"):
        await provider.generate(
            [types.Content(role="user", parts=[part])],
            "synthesize",
            final=True,
            timeout=0.01,
            output_tokens=128,
        )


def test_context_estimate_counts_tools_only_for_gathering() -> None:
    from custodian.agent.loop import context_estimate

    assert context_estimate([{"text": "signal"}], "instructions", with_tools=False) < 1500
    assert context_estimate([{"text": "signal"}], "instructions") > 1000


def test_model_fact_tables_preserve_values_scope_and_reduce_repeated_keys() -> None:
    from datetime import UTC, datetime

    from custodian.agent.loop import model_evidence, synthesis_packet
    from custodian.agent.tool_contracts import ToolResponse
    from custodian.agent.tools import canonical

    facts = [
        {
            "kind": "count",
            "pipeline_run_id": str(uuid4()),
            "upstream_count": 90,
            "downstream_count": 60,
            "distinct_count": 60,
            "rejected_count": 0,
            "duplicate_count": 0,
            "backlog_count": 0,
            "accepted_count": 90,
            "filtered_or_unemitted_count": 30,
            "delta": -30,
            "expected_reconciliation": True,
            "reported_window_output": 60,
        }
        for _ in range(12)
    ]
    capture = ToolResponse.model_validate(
        {
            "call_id": uuid4(),
            "status": "partial",
            "evidence_ids": [uuid4()],
            "facts": facts,
            "source_refs": [],
            "row_count": len(facts),
            "truncated": True,
            "as_of": datetime.now(UTC),
        }
    )
    packed = model_evidence(capture)
    restored = [
        table["constant_columns"] | dict(zip(table["columns"], row, strict=True))
        for table in packed["fact_tables"]
        for row in table["rows"]
    ]
    assert restored == capture.model_dump(mode="json")["facts"]
    assert packed["evidence_ids"] == capture.model_dump(mode="json")["evidence_ids"]
    assert packed["status"] == "partial" and packed["truncated"]
    assert packed["row_count"] == 12
    assert len(canonical(packed)) < len(capture.model_dump_json()) * 0.6
    hypotheses = "Unverified observation requiring a discriminating check. " * 8
    packet = json.loads(
        synthesis_packet(
            {"signal": {"signal_id": "offline-signal"}},
            [capture, capture],
            hypotheses,
            repair_required=True,
        )
    )
    assert len(packet["evidence"]) == 1
    assert packet["evidence"][0] == packed
    assert packet["incident_context"] == {"signal": {"signal_id": "offline-signal"}}
    assert packet["hypotheses"] == hypotheses
    assert packet["repair_required"]


@pytest.mark.parametrize("field", ["execution_class", "owner_development", "credential_profile"])
def test_public_retry_contract_rejects_execution_overrides(field: str) -> None:
    from custodian.api.schemas import RetryInvestigationRequest

    with pytest.raises(ValidationError):
        RetryInvestigationRequest.model_validate(
            {"reason": "operator_retry", field: "owner_development"}
        )


def test_owner_approved_phase04_budget_revision() -> None:
    settings = Settings(_env_file=None)
    assert settings.max_context_tokens == 24000
    assert settings.provider_request_timeout_sec == 60


def test_full_request_estimate_includes_tool_descriptions_and_configuration() -> None:
    from custodian.agent.loop import context_estimate
    from custodian.agent.prompts import TOOL_DESCRIPTIONS
    from custodian.agent.tools import canonical

    provider = GeminiInvestigationProvider(
        Settings(_env_file=None, gemini_api_key=SecretStr("test-placeholder"))
    )
    contents = [provider.user("x" * 12000)]
    estimate = context_estimate(contents, "system")
    # The previous bytes/3 estimate admitted the retained over-budget requests.
    assert estimate >= 12000 + len(canonical(TOOL_DESCRIPTIONS)) + 1024


@pytest.mark.parametrize("final,output_tokens", [(False, 2000), (True, 4096)])
async def test_complete_request_count_matches_generation_wire(
    monkeypatch: pytest.MonkeyPatch,
    final: bool,
    output_tokens: int,
) -> None:
    from custodian.agent.provider import investigation_request
    from google import genai

    real_client = genai.Client
    requests = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append((request.url.path, json.loads(request.content)))
        if request.url.path.endswith(":countTokens"):
            return httpx.Response(200, json={"totalTokens": 5000})
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {"role": "model", "parts": [{"text": "ready"}]},
                        "finishReason": "STOP",
                    }
                ]
            },
        )

    def client(**kwargs: object) -> object:
        kwargs["http_options"].async_client_args = {"transport": httpx.MockTransport(respond)}
        return real_client(**kwargs)

    monkeypatch.setattr(genai, "Client", client)
    provider = GeminiInvestigationProvider(
        Settings(_env_file=None, gemini_api_key=SecretStr("test-placeholder"))
    )
    content = types.Content(
        role="model",
        parts=[
            types.Part(
                function_call=types.FunctionCall(name="get_logs", args={}, id="linked"),
                thought_signature=b"opaque",
            )
        ],
    )
    contents = [
        provider.user("signal"),
        content,
        provider.results([FunctionRequest("get_logs", {}, "linked")], [{"status": "empty"}]),
    ]
    if final:
        contents = [provider.user("complete synthesis evidence packet")]
    assert (
        await provider.count_tokens(
            contents, "system", final=final, timeout=2, output_tokens=output_tokens
        )
        == 5000
    )
    await provider.generate(contents, "system", final=final, timeout=2, output_tokens=output_tokens)
    counted = requests[0][1]["generateContentRequest"]
    assert counted.pop("model") == "models/gemini-helium"
    assert (
        counted
        == requests[1][1]
        == investigation_request(contents, "system", final=final, output_tokens=output_tokens)
    )
    assert "systemInstruction" in counted and ("tools" in counted) is (not final)
    assert counted["generationConfig"]["maxOutputTokens"] == output_tokens
    if not final:
        assert counted["contents"][1]["parts"][0]["thoughtSignature"]


def test_repeated_fact_columns_are_lossless_constants() -> None:
    from custodian.agent.loop import model_evidence
    from custodian.agent.tool_contracts import ToolResponse

    rows = [
        {
            "kind": "count",
            "pipeline_run_id": str(uuid4()),
            "upstream_count": 90,
            "downstream_count": downstream,
            "distinct_count": downstream,
            "rejected_count": 0,
            "duplicate_count": 0,
            "backlog_count": 0,
            "accepted_count": 90,
            "filtered_or_unemitted_count": 90 - downstream,
            "delta": downstream - 90,
            "expected_reconciliation": True,
            "reported_window_output": downstream,
        }
        for downstream in (90, 60, 90)
    ]
    capture = ToolResponse.model_validate(
        {
            "call_id": uuid4(),
            "status": "ok",
            "evidence_ids": [uuid4()],
            "facts": rows,
            "source_refs": [],
            "row_count": 3,
            "truncated": False,
            "as_of": "2026-12-20T00:00:00Z",
        }
    )
    table = model_evidence(capture)["fact_tables"][0]
    assert table["constant_columns"]["upstream_count"] == 90
    assert "downstream_count" in table["columns"]
    restored = [
        table["constant_columns"] | dict(zip(table["columns"], row, strict=True))
        for row in table["rows"]
    ]
    assert restored == capture.model_dump(mode="json")["facts"]


@pytest.mark.parametrize("operation", ["generate", "count_tokens"])
async def test_gemini_transport_failure_remains_recoverable_and_redacted(monkeypatch, operation):
    """SDK transport simulation only. Hidden SDK retries remain disabled."""
    from google import genai

    real_client = genai.Client

    def disconnected(request):
        raise httpx.ConnectError("CONTROLLED disconnect test-placeholder", request=request)

    def client(**kwargs):
        kwargs["http_options"].async_client_args = {"transport": httpx.MockTransport(disconnected)}
        return real_client(**kwargs)

    monkeypatch.setattr(genai, "Client", client)
    provider = GeminiInvestigationProvider(
        Settings(_env_file=None, provider_mode="live", gemini_api_key=SecretStr("test-placeholder"))
    )
    with pytest.raises(ProviderError) as caught:
        await getattr(provider, operation)(
            [provider.user("captured observations")],
            "read-only investigation",
            final=True,
            timeout=2,
            output_tokens=1000,
        )
    assert caught.value.code == "provider_connection_error"
    assert caught.value.retryable and caught.value.fallback_eligible
    assert "test-placeholder" not in caught.value.message
