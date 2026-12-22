"""xAI Grok provider adapter over the official Responses API (stateless store=false).

Uses the already-locked `httpx` client directly to avoid unnecessary SDK dependencies
and keep complete deterministic control over timeouts, retries (disabled at transport
level), secret masking, error classification, and token/cost accounting.

Verified official docs (December 2026):
- Responses API: https://docs.x.ai/developers/rest-api-reference/inference/responses
- Structured Outputs: https://docs.x.ai/developers/model-capabilities/text/structured-outputs.md
- Function Calling: https://docs.x.ai/developers/tools/function-calling
- Cost Tracking: https://docs.x.ai/developers/cost-tracking
- Security / ZDR: https://docs.x.ai/developers/faq/security
"""

from __future__ import annotations

import asyncio
import json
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
    ALLOWED_XAI_BASE_URLS,
    XAI_MODELS_ALLOWING_NONE_REASONING,
    XAI_MODELS_ALWAYS_REASONING,
    ProviderCapabilities,
    xai_model_cost_usd,
)
from custodian.config import Settings
from custodian.logging_utils import redact_text

XAI_ADAPTER_VERSION = "xai-responses-httpx-v1"
XAI_DEFAULT_SUPPORTED_ACTIONS = ("responses", "function_calling", "structured_outputs")


def _mask_secret(text: str, secret: str) -> str:
    masked = text.replace(secret, "[REDACTED]") if secret else text
    return redact_text(masked)[:240]


def _parse_retry_after(headers: httpx.Headers) -> float | None:
    raw = headers.get("retry-after", "").strip()
    if not raw:
        return None
    try:
        val = float(raw)
        return val if val >= 0 else None
    except ValueError:
        return None


def _normalize_json_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Normalize Pydantic JSON Schema for xAI Responses API strict structured outputs.

    - Strips `title` and `default` metadata noise.
    - Guarantees `additionalProperties: false` on object nodes with `properties`.
    - Rejects empty `enum`/`anyOf`/`oneOf`/`allOf` or property schemas equal to `false`.
    """

    def visit(node: Any) -> Any:
        if isinstance(node, list):
            return [visit(item) for item in node]
        if not isinstance(node, dict):
            return node
        cleaned: dict[str, Any] = {}
        for key, value in node.items():
            if key in ("title", "default"):
                continue
            if key in ("enum", "anyOf", "oneOf", "allOf") and isinstance(value, list) and not value:
                raise ProviderError(
                    "invalid_schema_definition",
                    f"Empty {key} rejected by xAI JSON Schema rules",
                    retryable=False,
                    provider_id="grok",
                )
            if key == "properties" and isinstance(value, dict):
                normalized_props: dict[str, Any] = {}
                for prop_name, prop_schema in value.items():
                    if prop_schema is False:
                        raise ProviderError(
                            "invalid_schema_definition",
                            "Boolean false property schema rejected by xAI",
                            retryable=False,
                            provider_id="grok",
                        )
                    normalized_props[prop_name] = visit(prop_schema)
                cleaned[key] = normalized_props
            else:
                cleaned[key] = visit(value)
        if cleaned.get("type") == "object" and "properties" in cleaned:
            cleaned.setdefault("additionalProperties", False)
        return cleaned

    result = visit(schema)
    if not isinstance(result, dict):
        raise ProviderError(
            "invalid_schema_definition",
            "Root schema must be a JSON object",
            retryable=False,
            provider_id="grok",
        )
    return result


def xai_draft_schema() -> dict[str, Any]:
    """Return the normalized strict Draft JSON Schema for xAI `text.format`."""
    from custodian.agent.contracts import Draft

    return _normalize_json_schema(Draft.model_json_schema())


def xai_tools_payload() -> list[dict[str, Any]]:
    """Build Responses API custom function tool declarations from the shared registry."""
    from custodian.agent.prompts import TOOL_DESCRIPTIONS
    from custodian.agent.tools import declarations

    tools: list[dict[str, Any]] = []
    for decl in declarations():
        params = _normalize_json_schema(decl["parameters"])
        if params.get("type") != "object":
            raise ProviderError(
                "invalid_schema_definition",
                f"Tool {decl['name']!r} root parameters schema must be an object",
                retryable=False,
                provider_id="grok",
            )
        tools.append(
            {
                "type": "function",
                "name": decl["name"],
                "description": TOOL_DESCRIPTIONS[decl["name"]],
                "parameters": params,
            }
        )
    return tools


def _flatten_input(contents: list[Any]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for entry in contents:
        if isinstance(entry, list):
            for sub in entry:
                if isinstance(sub, dict):
                    items.append(sub)
        elif isinstance(entry, dict):
            items.append(entry)
    return items


def _reasoning_effort_for_model(model_id: str, configured: str) -> str | None:
    if configured == "none" and model_id in XAI_MODELS_ALWAYS_REASONING:
        return "low"
    if configured == "none" and model_id in XAI_MODELS_ALLOWING_NONE_REASONING:
        return "none"
    if configured in ("none", "low", "medium", "high", "xhigh"):
        if configured == "none":
            return "low"
        return configured
    return "low"


def _error_from_response(
    response: httpx.Response, secret: str
) -> ProviderError:
    status = response.status_code
    retry_after = _parse_retry_after(response.headers)
    detail = f"xAI HTTP {status}"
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
            provider_id="grok",
        )
    if status in (502, 503, 504):
        return ProviderError(
            "service_unavailable",
            safe_detail,
            retryable=True,
            status_code=status,
            retry_after=retry_after,
            provider_id="grok",
        )
    if status in (401, 403):
        return ProviderError(
            "auth_error",
            safe_detail,
            retryable=False,
            status_code=status,
            provider_id="grok",
        )
    if status in (400, 404, 422):
        return ProviderError(
            "provider_bad_request",
            safe_detail,
            retryable=False,
            status_code=status,
            provider_id="grok",
        )
    return ProviderError(
        "provider_error",
        safe_detail,
        retryable=status == 500,
        status_code=status,
        retry_after=retry_after,
        provider_id="grok",
    )


def _parse_responses_turn(
    payload: dict[str, Any], *, model_id: str, us_regional: bool
) -> ProviderTurn:
    output_items = payload.get("output")
    if not isinstance(output_items, list):
        raise ProviderError(
            "empty_provider_response",
            "xAI response missing output array",
            retryable=False,
            provider_id="grok",
        )
    calls: list[FunctionRequest] = []
    texts: list[str] = []
    replay_items: list[dict[str, Any]] = []

    for item in output_items:
        if not isinstance(item, dict):
            continue
        item_type = item.get("type")
        if item_type == "reasoning":
            # Never expose or log private reasoning content.
            # Keep opaque encrypted reasoning strictly in memory for stateless multi-turn models
            # that require it; never serialized to DB/trace/exports.
            enc = item.get("encrypted_content")
            if isinstance(enc, str) and enc:
                replay_item: dict[str, Any] = {"type": "reasoning", "encrypted_content": enc}
                if isinstance(item.get("id"), str):
                    replay_item["id"] = item["id"]
                replay_items.append(replay_item)
            continue
        if item_type == "function_call":
            raw_name = item.get("name")
            raw_args = item.get("arguments")
            call_id = item.get("call_id") or item.get("id")
            if not isinstance(raw_name, str) or not raw_name:
                raise ProviderError(
                    "malformed_function_call",
                    "xAI function_call missing valid name",
                    retryable=False,
                    provider_id="grok",
                )
            if isinstance(raw_args, str):
                try:
                    parsed_args = json.loads(raw_args) if raw_args.strip() else {}
                except json.JSONDecodeError as exc:
                    raise ProviderError(
                        "malformed_function_call",
                        f"xAI function_call arguments invalid JSON for {raw_name!r}",
                        retryable=False,
                        provider_id="grok",
                    ) from exc
            elif isinstance(raw_args, dict):
                parsed_args = raw_args
            else:
                raise ProviderError(
                    "malformed_function_call",
                    f"xAI function_call arguments must be JSON object for {raw_name!r}",
                    retryable=False,
                    provider_id="grok",
                )
            if not isinstance(parsed_args, dict):
                raise ProviderError(
                    "malformed_function_call",
                    f"xAI function_call arguments must decode to object for {raw_name!r}",
                    retryable=False,
                    provider_id="grok",
                )
            calls.append(
                FunctionRequest(
                    name=raw_name,
                    arguments=parsed_args,
                    provider_call_id=str(call_id) if call_id else None,
                )
            )
            replay_items.append(
                {
                    "type": "function_call",
                    "call_id": str(call_id) if call_id else "",
                    "name": raw_name,
                    "arguments": json.dumps(parsed_args, separators=(",", ":")),
                }
            )
        elif item_type == "message":
            for part in item.get("content") or []:
                if isinstance(part, dict) and part.get("type") in ("output_text", "text"):
                    chunk = part.get("text")
                    if isinstance(chunk, str):
                        texts.append(chunk)

    status = str(payload.get("status") or "")
    incomplete = payload.get("incomplete_details") or {}
    incomplete_reason = str(incomplete.get("reason") or "") if isinstance(incomplete, dict) else ""
    if status == "incomplete" and "max_output_tokens" in incomplete_reason:
        finish_reason = "MAX_TOKENS"
    elif status == "incomplete":
        finish_reason = f"INCOMPLETE:{incomplete_reason or 'unknown'}"
    elif status == "completed":
        finish_reason = "STOP"
    else:
        finish_reason = status.upper()

    usage_field = payload.get("usage")
    usage_raw: dict[str, Any] = usage_field if isinstance(usage_field, dict) else {}
    in_field = usage_raw.get("input_tokens_details")
    in_details: dict[str, Any] = in_field if isinstance(in_field, dict) else {}
    out_field = usage_raw.get("output_tokens_details")
    out_details: dict[str, Any] = out_field if isinstance(out_field, dict) else {}
    input_tokens = (
        int(usage_raw["input_tokens"]) if isinstance(usage_raw.get("input_tokens"), int) else None
    )
    output_tokens = (
        int(usage_raw["output_tokens"]) if isinstance(usage_raw.get("output_tokens"), int) else None
    )
    total_tokens = (
        int(usage_raw["total_tokens"]) if isinstance(usage_raw.get("total_tokens"), int) else None
    )
    cached_tokens = (
        int(in_details["cached_tokens"])
        if isinstance(in_details.get("cached_tokens"), int)
        else None
    )
    reasoning_tokens = (
        int(out_details["reasoning_tokens"])
        if isinstance(out_details.get("reasoning_tokens"), int)
        else None
    )
    ticks_raw = usage_raw.get("cost_in_usd_ticks")
    cost_ticks = int(ticks_raw) if isinstance(ticks_raw, int) and ticks_raw >= 0 else None
    cost_usd, cost_source = xai_model_cost_usd(
        model_id,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_tokens=cached_tokens,
        cost_in_usd_ticks=cost_ticks,
        us_regional=us_regional,
    )

    text_out = "".join(texts)
    if text_out and not calls:
        replay_items.append({"role": "assistant", "content": text_out})

    return ProviderTurn(
        content=replay_items,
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
            "cost_in_usd_ticks": cost_ticks,
        },
        cost_usd=cost_usd,
        cost_source=cost_source,
        output_tokens_include_reasoning=True,
    )


def build_grok_request_body(
    *,
    model_id: str,
    contents: list[Any],
    system: str,
    final: bool,
    output_tokens: int,
    reasoning_effort: str,
) -> dict[str, Any]:
    """Serialize one stateless Responses API payload."""
    input_items = _flatten_input(contents)
    body: dict[str, Any] = {
        "model": model_id,
        "instructions": system,
        "input": input_items,
        "temperature": 0.0,
        "max_output_tokens": output_tokens,
        "store": False,
    }
    effort = _reasoning_effort_for_model(model_id, reasoning_effort)
    if effort is not None:
        body["reasoning"] = {"effort": effort}
    if final:
        body["text"] = {
            "format": {
                "type": "json_schema",
                "name": "custodian_draft",
                "strict": True,
                "schema": xai_draft_schema(),
            }
        }
    else:
        body["tools"] = xai_tools_payload()
        body["tool_choice"] = "auto"
        body["parallel_tool_calls"] = True
    return body


class GrokLiveProvider(LLMProvider):
    """Live xAI Grok API adapter over HTTPS Responses API (`store: false`)."""

    provider_id: Literal["grok"] = "grok"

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
            if execution is not None and execution.provider_id == "grok"
            else "default"
        )
        try:
            profile = selected_credential(settings, profile_name, provider_id="grok")
        except ValueError as error:
            raise ProviderError(
                "unconfigured",
                "Selected Grok credential is unavailable",
                retryable=False,
                provider_id="grok",
            ) from error
        secret = profile.api_key
        if (
            secret is None
            or not secret.get_secret_value().strip()
            or secret.get_secret_value().startswith(("replace_with_", "PLACEHOLDER"))
        ):
            raise ProviderError(
                code="unconfigured",
                message="XAI_API_KEY is not configured for live Grok requests",
                retryable=False,
                provider_id="grok",
            )
        if settings.xai_base_url not in ALLOWED_XAI_BASE_URLS:
            raise ProviderError(
                code="unconfigured",
                message="xai_base_url is not an approved official xAI HTTPS endpoint",
                retryable=False,
                provider_id="grok",
            )
        self._api_key = secret.get_secret_value().strip()
        self._settings = settings
        self.base_url = settings.xai_base_url.rstrip("/")
        self.us_regional = self.base_url.startswith("https://us.api.x.ai")
        self.model_id = profile.model
        self._reasoning_effort = settings.xai_reasoning_effort
        self._default_timeout = settings.provider_request_timeout_sec
        self._transport = transport

    def capabilities(self) -> ProviderCapabilities:
        ctx = 500_000 if self.model_id in XAI_MODELS_ALWAYS_REASONING else 1_000_000
        return ProviderCapabilities(
            provider_id="grok",
            model_id=self.model_id,
            supports_function_calling=True,
            supports_structured_output=True,
            supports_json_schema=True,
            supports_token_count=False,
            supports_reasoning_control=True,
            output_tokens_include_reasoning=True,
            context_window_tokens=ctx,
            supported_apis=("responses", "models"),
            data_retention_note="Stateless store=false sent; no training without explicit opt-in; "
            "default 30-day audit retention unless ZDR enabled at team level.",
        )

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def list_available_models(self, timeout_sec: float | None = None) -> list[str]:
        """Read-only GET /v1/models check against the authorized xAI account."""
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
                "xAI models lookup timed out",
                retryable=True,
                provider_id="grok",
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderError(
                "provider_connection_error",
                _mask_secret(type(exc).__name__, self._api_key),
                retryable=True,
                provider_id="grok",
            ) from exc
        if response.status_code != 200:
            raise _error_from_response(response, self._api_key)
        try:
            body = response.json()
            ids = [
                str(item["id"])
                for item in (body.get("data") or [])
                if isinstance(item, dict) and isinstance(item.get("id"), str)
            ]
        except (ValueError, TypeError) as exc:
            raise ProviderError(
                "invalid_structured_response",
                "xAI /models returned malformed JSON",
                retryable=False,
                provider_id="grok",
            ) from exc
        return ids

    def verify_configured_model(self, timeout_sec: float | None = None) -> dict[str, Any]:
        """Accounted verification that configured xai_model is available to the account."""
        from custodian.agent.budget import Budget

        budget = Budget(self._settings, self.execution)
        request = budget.reserve(
            None,
            0,
            operation="model_lookup",
            purpose="preflight",
            provider_id="grok",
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
                    f"Configured Grok model {self.model_id!r} not in authorized account models",
                    retryable=False,
                    provider_id="grok",
                )
            available_name = f"xai/{self.model_id}"
            budget.verified(
                request,
                available_name,
                list(XAI_DEFAULT_SUPPORTED_ACTIONS),
                provider_id="grok",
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
                provider_id="grok",
            ) from exc

    def _smoke_post(self, body: dict[str, Any], timeout_sec: float) -> dict[str, Any]:
        if not self._settings.xai_paid_authorized:
            raise ProviderError(
                "paid_provider_not_authorized",
                "xAI paid API consumption requires XAI_PAID_AUTHORIZED=true",
                retryable=False,
                provider_id="grok",
            )
        try:
            with httpx.Client(
                timeout=httpx.Timeout(timeout_sec),
                transport=self._transport,
                follow_redirects=False,
            ) as client:
                response = client.post(
                    f"{self.base_url}/responses", headers=self._headers(), json=body
                )
        except httpx.TimeoutException as exc:
            raise ProviderError(
                "provider_timeout",
                "xAI smoke request timed out",
                retryable=True,
                provider_id="grok",
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderError(
                "provider_connection_error",
                _mask_secret(type(exc).__name__, self._api_key),
                retryable=True,
                provider_id="grok",
            ) from exc
        if response.status_code != 200:
            raise _error_from_response(response, self._api_key)
        try:
            parsed = response.json()
        except ValueError as exc:
            raise ProviderError(
                "invalid_structured_response",
                "xAI response body was not valid JSON",
                retryable=False,
                provider_id="grok",
            ) from exc
        if not isinstance(parsed, dict):
            raise ProviderError(
                "invalid_structured_response",
                "xAI response body must be a JSON object",
                retryable=False,
                provider_id="grok",
            )
        return parsed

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
        effort = _reasoning_effort_for_model(self.model_id, self._reasoning_effort)
        first_body: dict[str, Any] = {
            "model": self.model_id,
            "input": [{"role": "user", "content": prompt}],
            "tools": [
                {
                    "type": "function",
                    "name": "get_smoke_test_metric",
                    "description": "Return a deterministic synthetic smoke-test metric value.",
                    "parameters": _normalize_json_schema(SmokeMetricRequest.model_json_schema()),
                }
            ],
            "tool_choice": "auto",
            "temperature": 0.0,
            "max_output_tokens": 512,
            "store": False,
        }
        if effort is not None:
            first_body["reasoning"] = {"effort": effort}
        first_raw = self._smoke_post(first_body, timeout_sec)
        first_turn = _parse_responses_turn(
            first_raw, model_id=self.model_id, us_regional=self.us_regional
        )
        if not first_turn.calls:
            raise ProviderError(
                "missing_function_call",
                "Grok model did not emit the requested function call",
                retryable=False,
                provider_id="grok",
            )
        call = first_turn.calls[0]
        tool_output = execute_smoke_tool(call.name, call.arguments)

        second_input: list[dict[str, Any]] = [
            {"role": "user", "content": prompt},
            *first_turn.content,
            {
                "type": "function_call_output",
                "call_id": call.provider_call_id or "",
                "output": json.dumps({"result": tool_output}, separators=(",", ":")),
            },
        ]
        second_body: dict[str, Any] = {
            "model": self.model_id,
            "input": second_input,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "smoke_structured_response",
                    "strict": True,
                    "schema": _normalize_json_schema(SmokeStructuredResponse.model_json_schema()),
                }
            },
            "temperature": 0.0,
            "max_output_tokens": 512,
            "store": False,
        }
        if effort is not None:
            second_body["reasoning"] = {"effort": effort}
        second_raw = self._smoke_post(second_body, timeout_sec)
        second_turn = _parse_responses_turn(
            second_raw, model_id=self.model_id, us_regional=self.us_regional
        )
        try:
            structured = SmokeStructuredResponse.model_validate_json(second_turn.text)
        except ValidationError as exc:
            raise ProviderError(
                "invalid_structured_response",
                "Final Grok response failed SmokeStructuredResponse validation",
                retryable=False,
                provider_id="grok",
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
            sdk_version=XAI_ADAPTER_VERSION,
            request_count=2,
            function_called=call.name,
            function_args=call.arguments,
            structured_response=structured,
            latency_ms=elapsed_ms,
            input_tokens=_sum_usage("input_tokens"),
            output_tokens=_sum_usage("output_tokens"),
            total_tokens=_sum_usage("total_tokens"),
        )


class GrokInvestigationProvider:
    """Provider-independent investigation adapter backed by xAI Grok Responses API."""

    mode = "live"
    provider_id: Literal["grok"] = "grok"

    def __init__(
        self,
        settings: Settings,
        execution: Execution | None = None,
        *,
        async_transport: httpx.AsyncBaseTransport | None = None,
        sync_transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.settings = settings
        self.legacy = GrokLiveProvider(settings, execution, transport=sync_transport)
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
                "type": "function_call_output",
                "call_id": call.provider_call_id or "",
                "output": json.dumps(result, separators=(",", ":"), default=str),
            }
            for call, result in zip(calls, results, strict=True)
        ]

    def serialize_request(
        self, contents: list[Any], system: str, *, final: bool, output_tokens: int
    ) -> dict[str, Any]:
        return build_grok_request_body(
            model_id=self.model_id,
            contents=contents,
            system=system,
            final=final,
            output_tokens=output_tokens,
            reasoning_effort=self.settings.xai_reasoning_effort,
        )

    async def generate(
        self,
        contents: list[Any],
        system: str,
        *,
        final: bool,
        timeout: float,
        output_tokens: int,
    ) -> ProviderTurn:
        if not self.settings.xai_paid_authorized:
            raise ProviderError(
                "paid_provider_not_authorized",
                "xAI paid API consumption requires XAI_PAID_AUTHORIZED=true",
                retryable=False,
                provider_id="grok",
            )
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
                provider_id="grok",
            )
        body = self.serialize_request(
            contents, system, final=final, output_tokens=output_tokens
        )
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
                    f"{self.legacy.base_url}/responses",
                    headers=self.legacy._headers(),
                    json=body,
                )
        except (TimeoutError, httpx.TimeoutException) as exc:
            raise ProviderError(
                "provider_timeout",
                "Grok provider request timed out",
                retryable=True,
                provider_id="grok",
            ) from exc
        except (httpx.ConnectError, httpx.RemoteProtocolError, httpx.NetworkError) as exc:
            raise ProviderError(
                "provider_connection_error",
                _mask_secret(type(exc).__name__, self.legacy._api_key),
                retryable=True,
                provider_id="grok",
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderError(
                "provider_error",
                _mask_secret(type(exc).__name__, self.legacy._api_key),
                retryable=False,
                provider_id="grok",
            ) from exc
        if response.status_code != 200:
            raise _error_from_response(response, self.legacy._api_key)
        try:
            payload = response.json()
        except ValueError as exc:
            raise ProviderError(
                "invalid_structured_response",
                "xAI response body was not valid JSON",
                retryable=False,
                provider_id="grok",
            ) from exc
        if not isinstance(payload, dict):
            raise ProviderError(
                "invalid_structured_response",
                "xAI response body must be a JSON object",
                retryable=False,
                provider_id="grok",
            )
        return _parse_responses_turn(
            payload, model_id=self.model_id, us_regional=self.legacy.us_regional
        )
