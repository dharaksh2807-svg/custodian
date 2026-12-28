"""Targeted offline unit tests for GroqCloud (console.groq.com) integration.

Clearly labelled mocked/deterministic tests; NO live Groq requests are issued.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest
from custodian.agent.credentials import credential_registry, selected_credential
from custodian.agent.execution import QuotaSnapshot
from custodian.agent.groq_provider import (
    GroqInvestigationProvider,
    GroqLiveProvider,
    build_groq_request_body,
    groq_tools_payload,
)
from custodian.agent.provider import (
    FunctionRequest,
    ProviderError,
    build_investigation_provider,
)
from custodian.agent.providers import groq_model_cost_usd, summarize_provider_accounting
from custodian.config import Settings
from custodian.logging_utils import redact_text
from pydantic import SecretStr, ValidationError

FAKE_GROQ_KEY = "gsk_" + "FakeOfflineTestGroqKey0123456789abcd"


def _groq_settings(**overrides: Any) -> Settings:
    base: dict[str, Any] = {
        "_env_file": None,
        "app_env": "test",
        "provider_mode": "live",
        "default_provider": "groq",
        "groq_api_key": SecretStr(FAKE_GROQ_KEY),
        "groq_model": "openai/gpt-oss-120b",
    }
    base.update(overrides)
    return Settings(**base)


@pytest.mark.unit
def test_groq_defaults_preserve_gemini_and_keep_grok_disabled() -> None:
    s = Settings(_env_file=None, app_env="test")
    assert s.default_provider == "gemini"
    assert s.xai_paid_authorized is False
    assert s.provider_fallback_enabled is False
    assert s.groq_model == "openai/gpt-oss-120b"
    assert s.groq_tpm_cap == 8000
    assert s.groq_tpd_cap == 200000
    assert s.groq_rpm_cap == 5
    assert s.groq_daily_cap == 12
    assert s.groq_demo_reserve == 3
    assert s.groq_reasoning_effort == "low"
    assert s.groq_response_format == "json_schema"

    with pytest.raises(ValidationError):
        Settings(_env_file=None, groq_base_url="https://evil.example.com/v1")
    with pytest.raises(ValidationError):
        Settings(_env_file=None, groq_daily_cap=13)
    assert isinstance(
        build_investigation_provider(_groq_settings(), "groq"), GroqInvestigationProvider
    )


@pytest.mark.unit
def test_groq_request_serialization_hides_reasoning_and_disables_parallel_for_gpt_oss() -> None:
    tools = groq_tools_payload()
    assert len(tools) == 11
    for tool in tools:
        assert tool["type"] == "function"
        assert tool["function"]["parameters"]["type"] == "object"

    gather = build_groq_request_body(
        model_id="openai/gpt-oss-120b",
        contents=[{"role": "user", "content": "Investigate"}],
        system="System",
        final=False,
        output_tokens=2000,
        reasoning_effort="none",  # GPT-OSS does not allow 'none'; clamps to 'low'.
    )
    assert gather["reasoning_effort"] == "low"
    assert gather["reasoning_format"] == "hidden"
    assert gather["parallel_tool_calls"] is False
    assert gather["max_completion_tokens"] == 2000
    assert len(gather["tools"]) == 11

    synth = build_groq_request_body(
        model_id="openai/gpt-oss-120b",
        contents=[{"role": "user", "content": "Synthesize"}],
        system="Synth",
        final=True,
        output_tokens=4096,
        reasoning_effort="low",
        response_format="json_object",
    )
    assert synth["response_format"] == {"type": "json_object"}
    assert synth["reasoning_format"] == "hidden"
    assert "tools" not in synth

    qwen = build_groq_request_body(
        model_id="qwen/qwen3.8-27b",
        contents=[{"role": "user", "content": "Investigate"}],
        system="System",
        final=False,
        output_tokens=2000,
        reasoning_effort="none",
    )
    assert qwen["reasoning_effort"] == "none"
    assert qwen["parallel_tool_calls"] is True


@pytest.mark.unit
async def test_groq_tool_call_usage_headers_and_hidden_reasoning() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == f"Bearer {FAKE_GROQ_KEY}"
        return httpx.Response(
            200,
            headers={
                "x-ratelimit-remaining-requests": "999",
                "x-ratelimit-remaining-tokens": "6500",
                "x-ratelimit-reset-tokens": "10s",
            },
            json={
                "choices": [
                    {
                        "finish_reason": "tool_calls",
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "reasoning": "HIDDEN_PRIVATE_REASONING_TOKEN",
                            "tool_calls": [
                                {
                                    "id": "call_groq_1",
                                    "type": "function",
                                    "function": {
                                        "name": "get_metrics",
                                        "arguments": '{"component_id":"tracking_mart"}',
                                    },
                                }
                            ],
                        },
                    }
                ],
                "usage": {
                    "prompt_tokens": 900,
                    "completion_tokens": 120,
                    "total_tokens": 1020,
                    "prompt_tokens_details": {"cached_tokens": 200},
                    "completion_tokens_details": {"reasoning_tokens": 45},
                },
            },
        )

    provider = GroqInvestigationProvider(
        _groq_settings(), async_transport=httpx.MockTransport(handler)
    )
    turn = await provider.generate(
        [provider.user("signal")], "system", final=False, timeout=10.0, output_tokens=2000
    )
    assert turn.calls == [
        FunctionRequest(
            name="get_metrics",
            arguments={"component_id": "tracking_mart"},
            provider_call_id="call_groq_1",
        )
    ]
    assert "HIDDEN_PRIVATE_REASONING_TOKEN" not in turn.text
    assert "reasoning" not in turn.content
    assert turn.output_tokens_include_reasoning is True
    assert turn.usage["input_tokens"] == 900
    assert turn.usage["output_tokens"] == 120
    assert turn.usage["cached_tokens"] == 200
    assert turn.usage["reasoning_tokens"] == 45
    assert turn.cost_usd == 0.0
    assert turn.cost_source == "free_tier"
    assert turn.rate_limit_headers["x-ratelimit-remaining-tokens"] == "6500"
    assert provider.results(turn.calls, [{"ok": True}]) == [
        {
            "role": "tool",
            "tool_call_id": "call_groq_1",
            "name": "get_metrics",
            "content": '{"ok":true}',
        }
    ]


@pytest.mark.unit
async def test_groq_errors_mask_keys_and_classify_429_413_503() -> None:
    cases = [
        (429, "rate_limited", True, False, {"retry-after": "2"}),
        (413, "context_budget", False, False, {}),
        (503, "service_unavailable", True, True, {}),
        (401, "auth_error", False, False, {}),
        (400, "provider_bad_request", False, False, {}),
    ]
    for status, expected_code, retryable, fb_eligible, headers in cases:

        def handler(
            _request: httpx.Request, code: int = status, hdrs: dict[str, str] = headers
        ) -> httpx.Response:
            return httpx.Response(
                code,
                headers=hdrs,
                json={"error": {"message": f"Groq error with {FAKE_GROQ_KEY}"}},
            )

        provider = GroqInvestigationProvider(
            _groq_settings(), async_transport=httpx.MockTransport(handler)
        )
        with pytest.raises(ProviderError) as exc:
            await provider.generate(
                [provider.user("x")], "sys", final=True, timeout=5.0, output_tokens=500
            )
        assert exc.value.code == expected_code
        assert exc.value.retryable is retryable
        assert exc.value.fallback_eligible is fb_eligible
        assert FAKE_GROQ_KEY not in exc.value.message
        assert "[REDACTED]" in exc.value.message

    assert "[REDACTED]" in redact_text(FAKE_GROQ_KEY)
    assert FAKE_GROQ_KEY not in redact_text(FAKE_GROQ_KEY)


@pytest.mark.unit
def test_groq_smoke_profiles_pricing_and_quota_snapshot() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        pytest.fail("Disabled standalone smoke must send zero HTTP requests")

    live = GroqLiveProvider(_groq_settings(), transport=httpx.MockTransport(handler))
    with pytest.raises(ProviderError, match="owner CLI") as blocked:
        live.run_smoke_function_call(metric_name="synthetic_health_ping", timeout_sec=5.0)
    assert blocked.value.code == "standalone_smoke_disabled"

    # Explicit A/B/C/D credential profiles require explicit authorization (no auto-rotation).
    s = _groq_settings(
        groq_credential_profiles=[
            {
                "name": f"groq_{label}",
                "api_key": "gsk_" + f"DummyProfileKey{label.upper()}0123456789abcd",
                "authorized": label == "a",
                "enabled": True,
                "org_id": f"org_{label}",
            }
            for label in ("a", "b", "c", "d")
        ]
    )
    assert selected_credential(s, "groq_a", provider_id="groq").authorized is True
    with pytest.raises(ValueError, match="credential_not_authorized"):
        selected_credential(s, "groq_b", provider_id="groq")
    assert len(credential_registry(s, provider_id="groq")) == 5

    # Pricing & summary.
    assert groq_model_cost_usd(
        "openai/gpt-oss-120b", input_tokens=1000, output_tokens=500, free_tier=True
    ) == (0.0, "free_tier")
    assert groq_model_cost_usd(
        "openai/gpt-oss-120b", input_tokens=1_000_000, output_tokens=1_000_000, free_tier=False
    ) == (0.75, "estimated_list_price")
    summary = summarize_provider_accounting(
        [{"model_id": "openai/gpt-oss-120b", "status": "ok", "input_tokens": 100}]
    )
    assert "groq" in summary

    # QuotaSnapshot requires org_id + free_tier_confirmed=True for Groq.
    snap = QuotaSnapshot(
        provider_id="groq",
        org_id="org_01test",
        model_id="openai/gpt-oss-120b",
        rpm=30,
        tpm=8000,
        rpd=1000,
        tpd=200000,
        observed_daily_used=0,
        observed_at=datetime.now(UTC),
        free_tier_confirmed=True,
        evidence_reference="unit-test-groq-limits",
    )
    assert snap.org_id == "org_01test"


@pytest.mark.security
def test_secret_scan_detects_groq_key_pattern() -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "secret_scan", Path(__file__).resolve().parents[3] / "scripts" / "secret_scan.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sample = "GROQ_API_KEY=" + "gsk_" + "AbCdEfGhIjKlMnOpQrStUvWxYz012345"
    assert any(label == "Groq API key" and pat.search(sample) for label, pat in mod.PATTERNS)


def test_groq_estimate_tokens_and_lossless_policy_omission() -> None:
    from custodian.agent.loop import context_estimate, synthesis_packet

    adapter = GroqInvestigationProvider(_groq_settings())
    obj_adapter = GroqInvestigationProvider(_groq_settings(groq_response_format="json_object"))
    uuid_sample = "27123048-2f20-4f2a-9ae6-f11332640988"
    sha_sample = "a" * 64
    msg = [{"role": "user", "content": f'{{"id":"{uuid_sample}","sha":"{sha_sample}"}}'}]
    est_obj = context_estimate(
        msg, "Return JSON.", with_tools=False, output_tokens=2048, provider=obj_adapter
    )
    assert 300 < est_obj < 500
    est = context_estimate(
        msg, "Return JSON.", with_tools=False, output_tokens=2048, provider=adapter
    )
    assert est > est_obj + 800
    assert est < 2200
    est_with_tools = context_estimate(
        msg, "Use tools.", with_tools=True, output_tokens=2000, provider=adapter
    )
    assert est_with_tools > est_obj

    ctx = {
        "signal": {"signal_id": uuid_sample},
        "verification_policy": {"sha256": sha_sample, "configuration": {"k": "v"}},
        "investigation_policy": {"version": "hybrid-v4", "digest": sha_sample},
    }
    pkt = json.loads(synthesis_packet(ctx, [], "", repair_required=False))
    assert pkt["incident_context"] == {"signal": {"signal_id": uuid_sample}}
    assert "verification_policy" in ctx and "investigation_policy" in ctx
    assert "output_contract" in pkt and "schema" in pkt["output_contract"]

    # Strict json_schema mode avoids duplicating schema in the user message.
    strict_body = build_groq_request_body(
        model_id="openai/gpt-oss-120b",
        contents=[{"role": "user", "content": json.dumps(pkt)}],
        system="Return JSON.",
        final=True,
        output_tokens=2048,
        reasoning_effort="low",
        response_format="json_schema",
    )
    rf = strict_body["response_format"]["json_schema"]
    assert rf["strict"] is True
    assert set(rf["schema"]["required"]) == set(rf["schema"]["properties"].keys())
    assert rf["schema"]["additionalProperties"] is False
    user_payload = json.loads(strict_body["messages"][1]["content"])
    assert "schema" not in user_payload["output_contract"]
    assert "rules" in user_payload["output_contract"]


def test_groq_estimate_reserves_non_ascii_bytes_and_unknown_model_fallback() -> None:
    from custodian.agent.loop import context_estimate
    from custodian.agent.tools import canonical

    adapter = GroqInvestigationProvider(_groq_settings())
    content = [{"role": "user", "content": "\u4e2d" * 3000}]
    assert context_estimate(content, "JSON", provider=adapter) > 9000
    other = GroqInvestigationProvider(_groq_settings(groq_model="unqualified/model"))
    wire = other.serialize_request(content, "JSON", final=False, output_tokens=2000)
    assert context_estimate(content, "JSON", provider=other) == len(canonical(wire).encode()) + 1024


def test_reference_contract_uses_compact_schema_without_internal_verifier_fields() -> None:
    from custodian.agent.diagnostic import packet

    body = build_groq_request_body(
        model_id="openai/gpt-oss-120b",
        contents=[{"role": "user", "content": packet({}, [], "", [])}],
        system="Investigate",
        final=True,
        output_tokens=4096,
        reasoning_effort="low",
        response_format="json_schema",
    )
    contract = body["response_format"]["json_schema"]
    assert contract["name"] == "custodian_diagnostic" and contract["strict"]
    assert "minItems" not in contract["schema"]["properties"]["limitations"]
    from custodian.agent.diagnostic import model_schema

    assert model_schema()["properties"]["limitations"]["minItems"] == 1
    serialized = json.dumps(contract["schema"])
    for field in ("candidate_key", "record_id", "operands", "pattern", "format"):
        assert field not in serialized
    assert "cause" in serialized and "effect" in serialized and "origin" in serialized


async def test_rejected_public_generation_is_available_for_sanitized_audit_only() -> None:
    rejected = '{"hypotheses":[{"unexpected":"public output"}]}'

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={
                "error": {
                    "message": "Generated JSON does not match the expected schema",
                    "failed_generation": rejected,
                }
            },
        )

    adapter = GroqInvestigationProvider(
        _groq_settings(), async_transport=httpx.MockTransport(handler)
    )
    with pytest.raises(ProviderError) as caught:
        await adapter.generate(
            [adapter.user("{}")], "JSON", final=True, timeout=1, output_tokens=4096
        )
    assert caught.value.diagnostic_output == rejected
    assert rejected not in str(caught.value)
    assert caught.value.retryable is False


def test_native_catalog_wire_preserves_values_and_bindings_in_one_record():
    from custodian.agent.diagnostic import VERSION

    rows = [
        dict(
            ref=0,
            owner="raw_ingest",
            complete=True,
            scope="signal_window",
            data=dict(kind="quality", violations=7, total=21),
            choices={"o1": "violations observed"},
            times={},
        ),
        dict(
            ref=1,
            owner="raw_ingest",
            complete=True,
            scope="other_window",
            data=dict(kind="quality", violations=0, total=21),
            choices={"o2": "violations observed"},
            times={},
        ),
    ]
    body = build_groq_request_body(
        model_id="openai/gpt-oss-120b",
        contents=[
            dict(
                role="user",
                content=json.dumps(
                    dict(
                        diagnostic_contract=VERSION,
                        fact_catalog=rows,
                        hypotheses="",
                        previous_model_hypotheses_untrusted=None,
                        repair_errors=[
                            dict(
                                code="unknown_observation_reference",
                                path=["hypotheses"],
                                category="diagnostic_reference",
                                expected="Generic advice",
                            )
                        ],
                    )
                ),
            )
        ],
        system="Investigate",
        final=True,
        output_tokens=4096,
        reasoning_effort="low",
        response_format="json_schema",
    )
    packet = json.loads(body["messages"][-1]["content"])
    assert "hypotheses" not in packet and "previous_model_hypotheses_untrusted" not in packet
    assert packet["repair_errors"] == [
        dict(code="unknown_observation_reference", path=["hypotheses"], expected="Generic advice")
    ]
    strings = packet["string_values"]

    def expand(value):
        if isinstance(value, str):
            return strings.get(value, value)
        if isinstance(value, dict):
            return {key: expand(item) for key, item in value.items()}
        if isinstance(value, list):
            return [expand(item) for item in value]
        return value

    actual = [
        expand(dict(table["constants"], **dict(zip(table["columns"], row, strict=True))))
        for table in packet["fact_catalog"]["records"]
        for row in table["rows"]
    ]
    assert actual == [
        dict(row["data"], **{k: v for k, v in row.items() if k != "data"}) for row in rows
    ]


def test_native_wire_and_host_preserve_exact_membership_checks():
    from custodian.agent.contracts import DraftRejected
    from custodian.agent.diagnostic import packet, parse_proposal
    from test_diagnostic_interface import interface_case

    proposal, catalog, context, _ = interface_case()
    source = packet(context, list(catalog.captures.values()), "", [], compact_selections=True)
    host_schema = json.loads(source)["output_contract"]["schema"]
    body = build_groq_request_body(
        model_id="openai/gpt-oss-120b",
        contents=[dict(role="user", content=source)],
        system="Investigate",
        final=True,
        output_tokens=3072,
        reasoning_effort="low",
        response_format="json_schema",
    )
    wire = body["response_format"]["json_schema"]["schema"]
    assert host_schema["$defs"]["DiagnosticObservationChoice"]["enum"]
    assert (
        wire["$defs"]["DiagnosticObservationChoice"]["enum"]
        == host_schema["$defs"]["DiagnosticObservationChoice"]["enum"]
    )
    assert "cause" in wire["$defs"]["DiagnosticHypothesis"]["required"]
    assert wire["$defs"]["DiagnosticCauseChoice"]["enum"]
    assert wire["$defs"]["DiagnosticHypothesis"]["properties"]["missing"]["type"] == "string"
    assert json.loads(body["messages"][-1]["content"])["string_values"] == {}
    bad = proposal.model_dump(mode="json")
    selection = bad["hypotheses"]["leading"]["claims"]["symptom"][0]
    selection.pop("fact")
    selection["observation"] = "o99999"
    with pytest.raises(DraftRejected) as rejected:
        parse_proposal(json.dumps(bad), catalog, context)
    assert rejected.value.issues[0]["code"] == "unknown_observation_reference"


def test_role_selection_wire_keeps_named_values_with_their_own_references():
    from custodian.agent.diagnostic import packet
    from test_diagnostic_interface import interface_case

    _, catalog, context, _ = interface_case()
    source = packet(context, list(catalog.captures.values()), "", [], compact_selections=True)
    body = build_groq_request_body(
        model_id="openai/gpt-oss-120b",
        contents=[dict(role="user", content=source)],
        system="Investigate",
        final=True,
        output_tokens=3072,
        reasoning_effort="low",
        response_format="json_schema",
    )
    encoded = json.loads(body["messages"][-1]["content"])
    groups = encoded["fact_catalog"]["records"]
    assert all(isinstance(row, dict) for group in groups for row in group["rows"])
    actual = [dict(group["constants"], **row) for group in groups for row in group["rows"]]
    assert len(actual) == len(catalog.data)
    assert all("ref" in row and "choices" in row for row in actual)


def test_schema_error_path_extracts_bounded_json_pointer_segments():
    from custodian.agent.loop import _schema_error_path

    msg = (
        "Generated JSON does not match the expected schema. "
        "Error: jsonschema: '/hypotheses/leading/claims/temporal/0/cause' "
        "does not validate with /properties/hypotheses/anyOf/0/$"
    )
    assert _schema_error_path(msg) == ["hypotheses", "leading", "claims", "temporal", 0, "cause"]
    assert _schema_error_path("Provider returned HTTP 400 without schema pointer") == []
    assert _schema_error_path("Error: jsonschema: '/" + "a/" * 20 + "x'") == []


def test_nullable_reference_choices_use_a_single_primitive_schema_for_groq():
    from custodian.agent.diagnostic import packet
    from test_diagnostic_interface import interface_case

    _, catalog, context, _ = interface_case()
    source = packet(context, list(catalog.captures.values()), "", [], compact_selections=True)
    body = build_groq_request_body(
        model_id="openai/gpt-oss-120b",
        contents=[dict(role="user", content=source)],
        system="Investigate",
        final=True,
        output_tokens=3072,
        reasoning_effort="medium",
        response_format="json_schema",
    )
    schema = body["response_format"]["json_schema"]["schema"]
    claims = schema["$defs"]["DiagnosticPrimaryClaims"]["properties"]
    for role, choice in claims.items():
        name = {
            "temporal": "DiagnosticChronologyChoice",
            "symptom": "DiagnosticSymptomChoice",
            "impact": "DiagnosticImpactChoice",
            "change": "DiagnosticChangeChoice",
        }.get(role, "DiagnosticObservationChoice")
        if role in ("symptom", "impact"):
            assert choice == {"$ref": "#/$defs/" + name}
        else:
            assert choice == {
                "type": ["string", "null"],
                "enum": [*schema["$defs"][name]["enum"], None],
            }
    assert "anyOf" in schema["properties"]["hypotheses"]
