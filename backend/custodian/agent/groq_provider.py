"""GroqCloud (console.groq.com) adapter over OpenAI-compatible Chat Completions REST.

Uses already-locked `httpx` directly with no new SDK dependencies, zero hidden
HTTP retries, explicit `reasoning_format: "hidden"` (never exposing private
reasoning), rate-limit header capture, and strict credential masking.

Verified official docs (December 2026):
- Models: https://console.groq.com/docs/models.md
- Rate Limits: https://console.groq.com/docs/rate-limits.md
- Tool Use: https://console.groq.com/docs/tool-use/overview.md
- Structured Outputs: https://console.groq.com/docs/structured-outputs.md
- Reasoning: https://console.groq.com/docs/reasoning.md
"""

from __future__ import annotations

import asyncio
import json
import math
import re
import time
from typing import Any, Literal

import httpx
from pydantic import ValidationError

from custodian.agent.credentials import selected_credential
from custodian.agent.execution import Execution
from custodian.agent.provider import (
    FunctionRequest,
    LLMProvider,
    ProviderError,
    ProviderTurn,
    SmokeMetricRequest,
    SmokeStructuredResponse,
    SmokeToolResult,
    execute_smoke_tool,
)
from custodian.agent.providers import (
    ALLOWED_GROQ_BASE_URLS,
    GROQ_MODELS_ALLOWING_NONE_REASONING,
    GROQ_MODELS_NO_PARALLEL_TOOLS,
    ProviderCapabilities,
    groq_model_cost_usd,
)
from custodian.config import Settings
from custodian.logging_utils import redact_text

GROQ_ADAPTER_VERSION = "groq-chat-httpx-v1"
GROQ_SUPPORTED_ACTIONS = ("chat_completions", "function_calling", "structured_outputs")
_HEX64_RE = re.compile(r"\b[0-9a-f]{64}\b", re.IGNORECASE)
_UUID_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.IGNORECASE
)
_RATE_LIMIT_HEADERS = (
    "retry-after",
    "x-ratelimit-limit-requests",
    "x-ratelimit-limit-tokens",
    "x-ratelimit-remaining-requests",
    "x-ratelimit-remaining-tokens",
    "x-ratelimit-reset-requests",
    "x-ratelimit-reset-tokens",
)


def _mask_secret(text: str, secret: str) -> str:
    masked = text.replace(secret, "[REDACTED]") if secret else text
    return redact_text(masked)[:240]


def _extract_rate_limit_headers(headers: httpx.Headers) -> dict[str, str]:
    return {name: headers[name][:64] for name in _RATE_LIMIT_HEADERS if headers.get(name)}


def _parse_retry_after(headers: httpx.Headers) -> float | None:
    raw = headers.get("retry-after", "").strip()
    if not raw:
        return None
    try:
        val = float(raw)
        return val if val >= 0 else None
    except ValueError:
        return None


def _reasoning_effort_for_groq(model_id: str, configured: str) -> str | None:
    if configured == "none":
        return "none" if model_id in GROQ_MODELS_ALLOWING_NONE_REASONING else "low"
    if configured in ("low", "medium", "high"):
        return configured
    return "low"


def _supports_reasoning(model_id: str) -> bool:
    return (
        model_id.startswith("openai/gpt-oss-")
        or model_id.startswith("qwen/qwen3")
        or model_id == "meta-models/muse-spark-open"
    )


def groq_tools_payload() -> list[dict[str, Any]]:
    """Build Chat Completions function tools from the shared 11-tool registry."""
    from custodian.agent.prompts import TOOL_DESCRIPTIONS
    from custodian.agent.tools import declarations

    return [
        {
            "type": "function",
            "function": {
                "name": decl["name"],
                "description": TOOL_DESCRIPTIONS[decl["name"]],
                "parameters": decl["parameters"],
            },
        }
        for decl in declarations()
    ]


def _flatten_messages(contents: list[Any], system: str) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = [{"role": "system", "content": system}]
    for entry in contents:
        if isinstance(entry, list):
            for sub in entry:
                if isinstance(sub, dict):
                    messages.append(sub)
        elif isinstance(entry, dict):
            messages.append(entry)
    return messages


def _error_from_response(response: httpx.Response, secret: str) -> ProviderError:
    status = response.status_code
    retry_after = _parse_retry_after(response.headers)
    detail = f"Groq HTTP {status}"
    try:
        body = response.json()
        if isinstance(body, dict):
            err = body.get("error")
            if isinstance(err, dict) and err.get("message"):
                detail = str(err["message"])
            elif isinstance(err, str):
                detail = err
    except (ValueError, TypeError):
        pass
    safe_detail = _mask_secret(detail, secret)
    if status == 429:
        return ProviderError(
            "rate_limited",
            safe_detail,
            retryable=True,
            status_code=status,
            retry_after=retry_after,
            provider_id="groq",
        )
    if status == 413:
        return ProviderError(
            "context_budget",
            safe_detail,
            retryable=False,
            status_code=status,
            provider_id="groq",
        )
    if status in (502, 503, 504):
        return ProviderError(
            "service_unavailable",
            safe_detail,
            retryable=True,
            status_code=status,
            retry_after=retry_after,
            provider_id="groq",
        )
    if status in (401, 403):
        return ProviderError(
            "auth_error",
            safe_detail,
            retryable=False,
            status_code=status,
            provider_id="groq",
        )
    if status in (400, 404, 422):
        return ProviderError(
            "provider_bad_request",
            safe_detail,
            retryable=False,
            status_code=status,
            provider_id="groq",
        )
    return ProviderError(
        "provider_error",
        safe_detail,
        retryable=status == 500,
        status_code=status,
        retry_after=retry_after,
        provider_id="groq",
    )


def _parse_chat_turn(
    payload: dict[str, Any],
    *,
    model_id: str,
    free_tier: bool,
    rate_limit_headers: dict[str, str],
) -> ProviderTurn:
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise ProviderError(
            "empty_provider_response",
            "Groq response missing choices array",
            retryable=False,
            provider_id="groq",
        )
    choice = choices[0]
    message = choice.get("message")
    if not isinstance(message, dict):
        raise ProviderError(
            "empty_provider_response",
            "Groq choice missing message object",
            retryable=False,
            provider_id="groq",
        )

    raw_tool_calls = message.get("tool_calls") or []
    calls: list[FunctionRequest] = []
    replay_calls: list[dict[str, Any]] = []
    if isinstance(raw_tool_calls, list):
        for tc in raw_tool_calls:
            if not isinstance(tc, dict):
                continue
            fn = tc.get("function")
            if not isinstance(fn, dict):
                raise ProviderError(
                    "malformed_function_call",
                    "Groq tool_call missing function object",
                    retryable=False,
                    provider_id="groq",
                )
            raw_name = fn.get("name")
            raw_args = fn.get("arguments")
            call_id = tc.get("id")
            if not isinstance(raw_name, str) or not raw_name:
                raise ProviderError(
                    "malformed_function_call",
                    "Groq tool_call missing valid function name",
                    retryable=False,
                    provider_id="groq",
                )
            if isinstance(raw_args, str):
                try:
                    parsed_args = json.loads(raw_args) if raw_args.strip() else {}
                except json.JSONDecodeError as exc:
                    raise ProviderError(
                        "malformed_function_call",
                        f"Groq tool_call arguments invalid JSON for {raw_name!r}",
                        retryable=False,
                        provider_id="groq",
                    ) from exc
            elif isinstance(raw_args, dict):
                parsed_args = raw_args
            else:
                raise ProviderError(
                    "malformed_function_call",
                    f"Groq tool_call arguments must be JSON object for {raw_name!r}",
                    retryable=False,
                    provider_id="groq",
                )
            if not isinstance(parsed_args, dict):
                raise ProviderError(
                    "malformed_function_call",
                    f"Groq tool_call arguments must decode to object for {raw_name!r}",
                    retryable=False,
                    provider_id="groq",
                )
            calls.append(
                FunctionRequest(
                    name=raw_name,
                    arguments=parsed_args,
                    provider_call_id=str(call_id) if call_id else None,
                )
            )
            replay_calls.append(
                {
                    "id": str(call_id) if call_id else "",
                    "type": "function",
                    "function": {
                        "name": raw_name,
                        "arguments": json.dumps(parsed_args, separators=(",", ":")),
                    },
                }
            )

    # Never expose or store private `reasoning` field from response.
    raw_content = message.get("content")
    text_out = raw_content if isinstance(raw_content, str) else ""
    assistant_msg: dict[str, Any] = {"role": "assistant", "content": text_out or None}
    if replay_calls:
        assistant_msg["tool_calls"] = replay_calls

    raw_finish = str(choice.get("finish_reason") or "").lower()
    if raw_finish == "length":
        finish_reason = "MAX_TOKENS"
    elif raw_finish == "stop":
        finish_reason = "STOP"
    else:
        finish_reason = raw_finish.upper()

    usage_field = payload.get("usage")
    usage_raw: dict[str, Any] = usage_field if isinstance(usage_field, dict) else {}
    prompt_details_field = usage_raw.get("prompt_tokens_details")
    prompt_details: dict[str, Any] = (
        prompt_details_field if isinstance(prompt_details_field, dict) else {}
    )
    comp_details_field = usage_raw.get("completion_tokens_details")
    comp_details: dict[str, Any] = (
        comp_details_field if isinstance(comp_details_field, dict) else {}
    )
    input_tokens = (
        int(usage_raw["prompt_tokens"]) if isinstance(usage_raw.get("prompt_tokens"), int) else None
    )
    output_tokens = (
        int(usage_raw["completion_tokens"])
        if isinstance(usage_raw.get("completion_tokens"), int)
        else None
    )
    total_tokens = (
        int(usage_raw["total_tokens"]) if isinstance(usage_raw.get("total_tokens"), int) else None
    )
    cached_tokens = (
        int(prompt_details["cached_tokens"])
        if isinstance(prompt_details.get("cached_tokens"), int)
        else None
    )
    reasoning_tokens = (
        int(comp_details["reasoning_tokens"])
        if isinstance(comp_details.get("reasoning_tokens"), int)
        else None
    )
    cost_usd, cost_source = groq_model_cost_usd(
        model_id,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        free_tier=free_tier,
    )
    return ProviderTurn(
        content=assistant_msg,
        calls=calls,
        text=text_out,
        finish_reason=finish_reason,
        usage={
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "thinking_tokens": reasoning_tokens,
            "reasoning_tokens": reasoning_tokens,
            "cached_tokens": cached_tokens,
            "total_tokens": total_tokens,
        },
        cost_usd=cost_usd,
        cost_source=cost_source,
        output_tokens_include_reasoning=True,
        rate_limit_headers=rate_limit_headers,
    )


def _strict_schema_node(node: Any) -> Any:
    """Make compact Pydantic JSON Schema satisfy Groq strict:true rules."""
    if isinstance(node, dict):
        result: dict[str, Any] = {}
        for key, value in node.items():
            if key in ("title", "default"):
                continue
            result[key] = _strict_schema_node(value)
        props = result.get("properties")
        if isinstance(props, dict):
            result["required"] = sorted(props.keys())
            result["additionalProperties"] = False
        return result
    if isinstance(node, list):
        return [_strict_schema_node(item) for item in node]
    return node


def _strip_duplicate_contract_schema(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Avoid paying prompt tokens twice for Draft schema when sent in response_format."""
    out: list[dict[str, Any]] = []
    for msg in messages:
        content = msg.get("content")
        if msg.get("role") == "user" and isinstance(content, str) and content.startswith("{"):
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError:
                parsed = None
            if (
                isinstance(parsed, dict)
                and isinstance(parsed.get("output_contract"), dict)
                and "schema" in parsed["output_contract"]
            ):
                contract = {k: v for k, v in parsed["output_contract"].items() if k != "schema"}
                updated = {**parsed, "output_contract": contract}
                out.append({**msg, "content": json.dumps(updated, separators=(",", ":"))})
                continue
        out.append(msg)
    return out


def build_groq_request_body(
    *,
    model_id: str,
    contents: list[Any],
    system: str,
    final: bool,
    output_tokens: int,
    reasoning_effort: str,
    response_format: str = "json_object",
) -> dict[str, Any]:
    """Serialize one Groq OpenAI-compatible Chat Completions request body."""
    messages = _flatten_messages(contents, system)
    supplied_schema = None
    if final and response_format == "json_schema":
        try:
            supplied_schema = json.loads(messages[-1]["content"])["output_contract"]["schema"]
        except (ValueError, KeyError, TypeError):
            supplied_schema = None
        messages = _strip_duplicate_contract_schema(messages)
    body: dict[str, Any] = {
        "model": model_id,
        "messages": messages,
        "temperature": 0.0,
        "max_completion_tokens": output_tokens,
    }
    if _supports_reasoning(model_id):
        effort = _reasoning_effort_for_groq(model_id, reasoning_effort)
        if effort is not None:
            body["reasoning_effort"] = effort
        # Required by Groq when using tool calling or JSON mode; hides private reasoning.
        body["reasoning_format"] = "hidden"
    if final:
        if response_format == "json_schema":
            from custodian.agent.contracts import Draft
            from custodian.agent.diagnostic import VERSION, model_schema

            try:
                proposal = json.loads(messages[-1]["content"])
            except (ValueError, KeyError, TypeError):
                proposal = None
            reference_contract = (
                isinstance(proposal, dict) and proposal.get("diagnostic_contract") == VERSION
            )

            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "custodian_diagnostic" if reference_contract else "custodian_draft",
                    "strict": True,
                    "schema": (supplied_schema or model_schema())
                    if reference_contract
                    else _strict_schema_node(Draft.model_json_schema()),
                },
            }
        else:
            body["response_format"] = {"type": "json_object"}
    else:
        body["tools"] = groq_tools_payload()
        body["tool_choice"] = "auto"
        body["parallel_tool_calls"] = model_id not in GROQ_MODELS_NO_PARALLEL_TOOLS
    return body


class GroqLiveProvider(LLMProvider):
    """Live GroqCloud API adapter (`https://api.groq.com/openai/v1`)."""

    provider_id: Literal["groq"] = "groq"

    def __init__(
        self,
        settings: Settings,
        execution: Execution | None = None,
        *,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.execution = execution
        if execution is not None:
            from custodian.db.metadata import Metadata

            execution.authorize(Metadata(settings))
        profile_name = (
            execution.credential_profile
            if execution is not None and execution.provider_id == "groq"
            else "default"
        )
        try:
            profile = selected_credential(settings, profile_name, provider_id="groq")
        except ValueError as error:
            raise ProviderError(
                "unconfigured",
                "Selected Groq credential is unavailable",
                retryable=False,
                provider_id="groq",
            ) from error
        secret = profile.api_key
        if (
            secret is None
            or not secret.get_secret_value().strip()
            or secret.get_secret_value().startswith(("replace_with_", "PLACEHOLDER"))
        ):
            raise ProviderError(
                code="unconfigured",
                message="GROQ_API_KEY is not configured for live Groq requests",
                retryable=False,
                provider_id="groq",
            )
        if settings.groq_base_url not in ALLOWED_GROQ_BASE_URLS:
            raise ProviderError(
                code="unconfigured",
                message="groq_base_url must be the official Groq HTTPS endpoint",
                retryable=False,
                provider_id="groq",
            )
        self._api_key = secret.get_secret_value().strip()
        self._settings = settings
        self.base_url = settings.groq_base_url.rstrip("/")
        self.model_id = profile.model
        self._reasoning_effort = settings.groq_reasoning_effort
        self._response_format = settings.groq_response_format
        self._default_timeout = settings.provider_request_timeout_sec
        self._transport = transport
        self.last_rate_limit_headers: dict[str, str] = {}

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider_id="groq",
            model_id=self.model_id,
            supports_function_calling=True,
            supports_structured_output=True,
            supports_json_schema=self.model_id
            in {
                "openai/gpt-oss-120b",
                "openai/gpt-oss-20b",
                "qwen/qwen3.8-27b",
                "meta-models/muse-spark-open",
            },
            supports_token_count=False,
            supports_reasoning_control=_supports_reasoning(self.model_id),
            output_tokens_include_reasoning=True,
            context_window_tokens=131_072,
            supported_apis=("chat_completions", "models"),
            data_retention_note="Usage metadata retained; customer data retention governed by "
            "GroqCloud Data Controls settings.",
        )

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def list_available_models(self, timeout_sec: float | None = None) -> list[str]:
        timeout = timeout_sec or self._default_timeout
        try:
            with httpx.Client(
                timeout=httpx.Timeout(timeout),
                transport=self._transport,
                follow_redirects=False,
            ) as client:
                response = client.get(f"{self.base_url}/models", headers=self._headers())
        except httpx.TimeoutException as exc:
            raise ProviderError(
                "provider_timeout",
                "Groq models lookup timed out",
                retryable=True,
                provider_id="groq",
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderError(
                "provider_connection_error",
                _mask_secret(type(exc).__name__, self._api_key),
                retryable=True,
                provider_id="groq",
            ) from exc
        if response.status_code != 200:
            raise _error_from_response(response, self._api_key)
        try:
            body = response.json()
            return [
                str(item["id"])
                for item in (body.get("data") or [])
                if isinstance(item, dict) and isinstance(item.get("id"), str)
            ]
        except (ValueError, TypeError) as exc:
            raise ProviderError(
                "invalid_structured_response",
                "Groq /models returned malformed JSON",
                retryable=False,
                provider_id="groq",
            ) from exc

    def verify_configured_model(self, timeout_sec: float | None = None) -> dict[str, Any]:
        from custodian.agent.budget import Budget

        budget = Budget(self._settings, self.execution)
        request = budget.reserve(
            None,
            0,
            operation="model_lookup",
            purpose="preflight",
            provider_id="groq",
            model_id=self.model_id,
        )
        try:
            available = self.list_available_models(timeout_sec)
            if self.model_id not in available:
                budget.result(
                    request,
                    "error",
                    error="model_verification_failed",
                    payload={"configured_model": self.model_id, "available_count": len(available)},
                )
                raise ProviderError(
                    "model_verification_failed",
                    f"Configured Groq model {self.model_id!r} not in authorized org models",
                    retryable=False,
                    provider_id="groq",
                )
            available_name = f"groq/{self.model_id}"
            budget.verified(
                request,
                available_name,
                list(GROQ_SUPPORTED_ACTIONS),
                provider_id="groq",
                model_id=self.model_id,
            )
            budget.result(
                request,
                "ok",
                payload={"model_name": available_name, "available_count": len(available)},
            )
            return {
                "verified_model": available_name,
                "request_id": str(request),
                "available_models": available,
            }
        except ProviderError:
            raise
        except Exception as exc:
            budget.result(request, "error", error="model_verification_failed")
            raise ProviderError(
                "model_verification_failed",
                _mask_secret(type(exc).__name__, self._api_key),
                retryable=False,
                provider_id="groq",
            ) from exc

    def _smoke_post(self, body: dict[str, Any], timeout_sec: float) -> tuple[dict[str, Any], Any]:
        try:
            with httpx.Client(
                timeout=httpx.Timeout(timeout_sec),
                transport=self._transport,
                follow_redirects=False,
            ) as client:
                response = client.post(
                    f"{self.base_url}/chat/completions", headers=self._headers(), json=body
                )
        except httpx.TimeoutException as exc:
            raise ProviderError(
                "provider_timeout",
                "Groq smoke request timed out",
                retryable=True,
                provider_id="groq",
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderError(
                "provider_connection_error",
                _mask_secret(type(exc).__name__, self._api_key),
                retryable=True,
                provider_id="groq",
            ) from exc
        rl_headers = _extract_rate_limit_headers(response.headers)
        self.last_rate_limit_headers = rl_headers
        if response.status_code != 200:
            raise _error_from_response(response, self._api_key)
        try:
            parsed = response.json()
        except ValueError as exc:
            raise ProviderError(
                "invalid_structured_response",
                "Groq response body was not valid JSON",
                retryable=False,
                provider_id="groq",
            ) from exc
        if not isinstance(parsed, dict):
            raise ProviderError(
                "invalid_structured_response",
                "Groq response body must be a JSON object",
                retryable=False,
                provider_id="groq",
            )
        return parsed, rl_headers

    def run_smoke_function_call(
        self,
        *,
        metric_name: Literal["synthetic_health_ping", "synthetic_latency_sample"],
        timeout_sec: float,
    ) -> SmokeToolResult:
        started = time.perf_counter()
        prompt = (
            f"Call the function get_smoke_test_metric with metric_name='{metric_name}'. "
            "Do not invent values."
        )
        first_body: dict[str, Any] = {
            "model": self.model_id,
            "messages": [{"role": "user", "content": prompt}],
            "tools": [
                {
                    "type": "function",
                    "function": {
                        "name": "get_smoke_test_metric",
                        "description": "Return a deterministic synthetic smoke-test metric value.",
                        "parameters": SmokeMetricRequest.model_json_schema(),
                    },
                }
            ],
            "tool_choice": "auto",
            "parallel_tool_calls": False,
            "temperature": 0.0,
            "max_completion_tokens": 512,
        }
        if _supports_reasoning(self.model_id):
            first_body["reasoning_effort"] = _reasoning_effort_for_groq(
                self.model_id, self._reasoning_effort
            )
            first_body["reasoning_format"] = "hidden"
        first_raw, first_rl = self._smoke_post(first_body, timeout_sec)
        first_turn = _parse_chat_turn(
            first_raw, model_id=self.model_id, free_tier=True, rate_limit_headers=first_rl
        )
        if not first_turn.calls:
            raise ProviderError(
                "missing_function_call",
                "Groq model did not emit the requested function call",
                retryable=False,
                provider_id="groq",
            )
        call = first_turn.calls[0]
        tool_output = execute_smoke_tool(call.name, call.arguments)

        second_body: dict[str, Any] = {
            "model": self.model_id,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Return JSON only matching keys: metric_name (str), "
                        "observed_value (float), unit (str), status ('ok')."
                    ),
                },
                {"role": "user", "content": prompt},
                first_turn.content,
                {
                    "role": "tool",
                    "tool_call_id": call.provider_call_id or "",
                    "name": call.name,
                    "content": json.dumps({"result": tool_output}, separators=(",", ":")),
                },
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.0,
            "max_completion_tokens": 512,
        }
        if _supports_reasoning(self.model_id):
            second_body["reasoning_effort"] = _reasoning_effort_for_groq(
                self.model_id, self._reasoning_effort
            )
            second_body["reasoning_format"] = "hidden"
        second_raw, second_rl = self._smoke_post(second_body, timeout_sec)
        second_turn = _parse_chat_turn(
            second_raw, model_id=self.model_id, free_tier=True, rate_limit_headers=second_rl
        )
        try:
            structured = SmokeStructuredResponse.model_validate_json(second_turn.text)
        except ValidationError as exc:
            raise ProviderError(
                "invalid_structured_response",
                "Final Groq response failed SmokeStructuredResponse validation",
                retryable=False,
                provider_id="groq",
            ) from exc

        def _sum_usage(key: str) -> int | None:
            v1 = first_turn.usage.get(key)
            v2 = second_turn.usage.get(key)
            if v1 is None and v2 is None:
                return None
            return int(v1 or 0) + int(v2 or 0)

        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return SmokeToolResult(
            provider_mode="live",
            model_id=self.model_id,
            sdk_version=GROQ_ADAPTER_VERSION,
            request_count=2,
            function_called=call.name,
            function_args=call.arguments,
            structured_response=structured,
            latency_ms=elapsed_ms,
            input_tokens=_sum_usage("input_tokens"),
            output_tokens=_sum_usage("output_tokens"),
            total_tokens=_sum_usage("total_tokens"),
        )


class GroqInvestigationProvider:
    """Provider-independent investigation adapter backed by GroqCloud."""

    mode = "live"
    provider_id: Literal["groq"] = "groq"
    diagnostic_contract = True

    def __init__(
        self,
        settings: Settings,
        execution: Execution | None = None,
        *,
        async_transport: httpx.AsyncBaseTransport | None = None,
        sync_transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.settings = settings
        self.legacy = GroqLiveProvider(settings, execution, transport=sync_transport)
        self.model_id = self.legacy.model_id
        self._async_transport = async_transport

    def capabilities(self) -> ProviderCapabilities:
        return self.legacy.capabilities()

    def user(self, text: str) -> dict[str, Any]:
        return {"role": "user", "content": text}

    def results(
        self, calls: list[FunctionRequest], results: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        return [
            {
                "role": "tool",
                "tool_call_id": call.provider_call_id or "",
                "name": call.name,
                "content": json.dumps(result, separators=(",", ":"), default=str),
            }
            for call, result in zip(calls, results, strict=True)
        ]

    def serialize_request(
        self, contents: list[Any], system: str, *, final: bool, output_tokens: int
    ) -> dict[str, Any]:
        return build_groq_request_body(
            model_id=self.model_id,
            contents=contents,
            system=system,
            final=final,
            output_tokens=output_tokens,
            reasoning_effort=self.settings.groq_reasoning_effort,
            response_format=self.settings.groq_response_format,
        )

    def estimate_tokens(
        self, contents: list[Any], system: str, *, final: bool, output_tokens: int
    ) -> int:
        """Estimate model input without counting JSON transport escaping twice.

        This empirical estimate is not a tokenizer. For the qualified GPT-OSS
        family reserve ASCII at three bytes/token, SHA-256 digests at 36 tokens,
        UUIDs at 18, and non-ASCII at one UTF-8 byte/token, plus framing headroom.
        Other models retain the shared conservative serialized-byte fallback.
        Measured usage remains authoritative and is checked after every response.
        """
        from custodian.agent.tools import canonical

        wire = self.serialize_request(contents, system, final=final, output_tokens=output_tokens)
        if not self.model_id.startswith("openai/gpt-oss-"):
            return len(canonical(wire).encode("utf-8")) + 1024
        chunks: list[str] = []
        for msg in wire.get("messages", []):
            content = msg.get("content")
            if isinstance(content, str):
                chunks.append(content)
            if msg.get("tool_calls"):
                chunks.append(canonical(msg["tool_calls"]))
        if wire.get("tools"):
            chunks.append(canonical(wire["tools"]))
        rf = wire.get("response_format")
        if isinstance(rf, dict) and rf.get("type") == "json_schema":
            chunks.append(canonical(rf))
        combined = "\n".join(chunks)
        hex_count = len(_HEX64_RE.findall(combined))
        stripped = _HEX64_RE.sub("", combined)
        uuid_count = len(_UUID_RE.findall(stripped))
        stripped = _UUID_RE.sub("", stripped)
        ascii_bytes = sum(character.isascii() for character in stripped)
        non_ascii_bytes = len(stripped.encode("utf-8")) - ascii_bytes
        return math.ceil(ascii_bytes / 3) + non_ascii_bytes + uuid_count * 18 + hex_count * 36 + 256

    async def generate(
        self,
        contents: list[Any],
        system: str,
        *,
        final: bool,
        timeout: float,
        output_tokens: int,
    ) -> ProviderTurn:
        if final and (
            len(contents) != 1
            or not isinstance(contents[0], dict)
            or contents[0].get("role") != "user"
            or not isinstance(contents[0].get("content"), str)
        ):
            raise ProviderError(
                "invalid_synthesis_context",
                "Synthesis requires one fresh text-only user message",
                retryable=False,
                provider_id="groq",
            )
        body = self.serialize_request(contents, system, final=final, output_tokens=output_tokens)
        try:
            async with (
                asyncio.timeout(timeout),
                httpx.AsyncClient(
                    timeout=httpx.Timeout(timeout),
                    transport=self._async_transport,
                    follow_redirects=False,
                ) as client,
            ):
                response = await client.post(
                    f"{self.legacy.base_url}/chat/completions",
                    headers=self.legacy._headers(),
                    json=body,
                )
        except (TimeoutError, httpx.TimeoutException) as exc:
            raise ProviderError(
                "provider_timeout",
                "Groq provider request timed out",
                retryable=True,
                provider_id="groq",
            ) from exc
        except (httpx.ConnectError, httpx.RemoteProtocolError, httpx.NetworkError) as exc:
            raise ProviderError(
                "provider_connection_error",
                _mask_secret(type(exc).__name__, self.legacy._api_key),
                retryable=True,
                provider_id="groq",
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderError(
                "provider_error",
                _mask_secret(type(exc).__name__, self.legacy._api_key),
                retryable=False,
                provider_id="groq",
            ) from exc
        rl_headers = _extract_rate_limit_headers(response.headers)
        self.legacy.last_rate_limit_headers = rl_headers
        if response.status_code != 200:
            error = _error_from_response(response, self.legacy._api_key)
            if final and response.status_code == 400:
                try:
                    failed = response.json().get("error", {}).get("failed_generation")
                    if isinstance(failed, str) and len(failed.encode()) <= 24000:
                        json.loads(failed)
                        error.diagnostic_output = failed
                except (ValueError, AttributeError):
                    pass
            raise error
        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderError(
                "invalid_structured_response",
                "Groq response body was not valid JSON",
                retryable=False,
                provider_id="groq",
            ) from exc
        if not isinstance(payload, dict):
            raise ProviderError(
                "invalid_structured_response",
                "Groq response body must be a JSON object",
                retryable=False,
                provider_id="groq",
            )
        return _parse_chat_turn(
            payload,
            model_id=self.model_id,
            free_tier=True,
            rate_limit_headers=rl_headers,
        )
