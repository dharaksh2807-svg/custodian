"""Minimal provider interface, deterministic mock provider, and Gemini live adapter.

Phase 01 scope:
- Define the minimal interface required for live and deterministic test providers.
- Provide a deterministic mock provider for automated tests and CI (never presented
  as live AI evidence).
- Provide a bounded Gemini Developer API adapter using the official `google-genai` SDK
  for the explicit `make live-smoke` verification script.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from custodian.config import Settings


class ProviderError(Exception):
    """Structured provider failure with retryability classification."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        retryable: bool = False,
        status_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable
        self.status_code = status_code


class SmokeMetricRequest(BaseModel):
    """Harmless deterministic test function arguments for Phase 01 smoke check."""

    model_config = ConfigDict(extra="forbid")

    metric_name: Literal["synthetic_health_ping", "synthetic_latency_sample"]


class SmokeStructuredResponse(BaseModel):
    """Validated structured output expected from the Phase 01 function-call round trip."""

    model_config = ConfigDict(extra="forbid")

    metric_name: str
    observed_value: float
    unit: str
    status: Literal["ok"]


class SmokeToolResult(BaseModel):
    """Result returned by the provider smoke-test round trip."""

    model_config = ConfigDict(extra="forbid")

    provider_mode: Literal["live", "mock"]
    model_id: str
    sdk_version: str
    request_count: int = Field(ge=1)
    function_called: str
    function_args: dict[str, Any]
    structured_response: SmokeStructuredResponse
    latency_ms: int = Field(ge=0)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    total_tokens: int | None = Field(default=None, ge=0)


_ALLOWED_SMOKE_FUNCTIONS: dict[str, Callable[[SmokeMetricRequest], dict[str, Any]]] = {
    "get_smoke_test_metric": lambda args: {
        "metric_name": args.metric_name,
        "observed_value": 42.0 if args.metric_name == "synthetic_health_ping" else 125.0,
        "unit": "ratio" if args.metric_name == "synthetic_health_ping" else "ms",
        "status": "ok",
    }
}


def execute_smoke_tool(name: str, raw_args: dict[str, Any]) -> dict[str, Any]:
    """Validate and execute the harmless local deterministic smoke function."""
    handler = _ALLOWED_SMOKE_FUNCTIONS.get(name)
    if handler is None:
        raise ProviderError(
            code="invalid_tool_name",
            message=f"Rejected disallowed tool call: {name!r}",
            retryable=False,
        )
    try:
        parsed = SmokeMetricRequest.model_validate(raw_args)
    except ValidationError as exc:
        raise ProviderError(
            code="invalid_tool_args",
            message=f"Invalid tool arguments for {name!r}",
            retryable=False,
        ) from exc
    return handler(parsed)


class LLMProvider(ABC):
    """Minimal provider boundary for live and deterministic test providers."""

    @abstractmethod
    def run_smoke_function_call(
        self,
        *,
        metric_name: Literal["synthetic_health_ping", "synthetic_latency_sample"],
        timeout_sec: float,
    ) -> SmokeToolResult:
        """Execute a minimal function-call round trip and validate structured output."""


class MockProvider(LLMProvider):
    """Deterministic mock provider for unit tests and CI.

    Mock responses MUST never be reported as live AI investigations.
    """

    def __init__(
        self,
        *,
        model_id: str = "mock-deterministic-v1",
        simulate_invalid_tool: bool = False,
        simulate_invalid_args: bool = False,
        simulate_timeout: bool = False,
        simulate_transient_error: bool = False,
        simulate_permanent_error: bool = False,
    ) -> None:
        self.model_id = model_id
        self.simulate_invalid_tool = simulate_invalid_tool
        self.simulate_invalid_args = simulate_invalid_args
        self.simulate_timeout = simulate_timeout
        self.simulate_transient_error = simulate_transient_error
        self.simulate_permanent_error = simulate_permanent_error

    def run_smoke_function_call(
        self,
        *,
        metric_name: Literal["synthetic_health_ping", "synthetic_latency_sample"],
        timeout_sec: float,
    ) -> SmokeToolResult:
        started = time.perf_counter()
        if timeout_sec <= 0:
            raise ProviderError("timeout", "Timeout budget exhausted", retryable=True)
        if self.simulate_timeout:
            raise ProviderError("timeout", "Simulated provider timeout", retryable=True)
        if self.simulate_transient_error:
            raise ProviderError(
                "rate_limited",
                "Simulated transient 429 provider error",
                retryable=True,
                status_code=429,
            )
        if self.simulate_permanent_error:
            raise ProviderError(
                "auth_error",
                "Simulated permanent authentication error",
                retryable=False,
                status_code=401,
            )

        requested_name = (
            "drop_all_tables" if self.simulate_invalid_tool else "get_smoke_test_metric"
        )
        requested_args: dict[str, Any] = (
            {"metric_name": "invalid_metric", "extra": True}
            if self.simulate_invalid_args
            else {"metric_name": metric_name}
        )
        tool_output = execute_smoke_tool(requested_name, requested_args)
        structured = SmokeStructuredResponse.model_validate(tool_output)
        elapsed_ms = int((time.perf_counter() - started) * 1000)

        return SmokeToolResult(
            provider_mode="mock",
            model_id=self.model_id,
            sdk_version="mock-local",
            request_count=2,
            function_called=requested_name,
            function_args=requested_args,
            structured_response=structured,
            latency_ms=elapsed_ms,
            input_tokens=None,
            output_tokens=None,
            total_tokens=None,
        )


class GeminiLiveProvider(LLMProvider):
    """Live Gemini Developer API adapter using the official `google-genai` SDK."""

    def __init__(self, settings: Settings) -> None:
        if settings.gemini_api_key is None or not settings.provider_configured:
            raise ProviderError(
                code="unconfigured",
                message="GEMINI_API_KEY is not configured for live provider requests",
                retryable=False,
            )
        self._api_key = settings.gemini_api_key.get_secret_value()
        self.model_id = settings.gemini_model
        self._default_timeout = settings.provider_request_timeout_sec

    def _build_client(self, timeout_sec: float) -> tuple[Any, Any, str]:
        import google.genai as genai
        from google.genai import types

        timeout_ms = max(1000, int(timeout_sec * 1000))
        client = genai.Client(
            api_key=self._api_key,
            http_options=types.HttpOptions(timeout=timeout_ms),
        )
        sdk_version = getattr(genai, "__version__", "unknown")
        return client, types, sdk_version

    def list_available_models(self, timeout_sec: float | None = None) -> list[str]:
        """Discover available Gemini model identifiers for the configured API project."""
        client, _types, _sdk_version = self._build_client(timeout_sec or self._default_timeout)
        models: list[str] = []
        for model in client.models.list():
            name = getattr(model, "name", None)
            if isinstance(name, str) and name:
                models.append(name)
        return models

    def run_smoke_function_call(
        self,
        *,
        metric_name: Literal["synthetic_health_ping", "synthetic_latency_sample"],
        timeout_sec: float,
    ) -> SmokeToolResult:
        started = time.perf_counter()
        client, types, sdk_version = self._build_client(timeout_sec)

        tool_decl = types.Tool(
            function_declarations=[
                types.FunctionDeclaration(
                    name="get_smoke_test_metric",
                    description="Return a deterministic synthetic smoke-test metric value.",
                    parameters_json_schema=SmokeMetricRequest.model_json_schema(),
                )
            ]
        )

        prompt = (
            f"Call the function get_smoke_test_metric with metric_name='{metric_name}'. "
            "Do not invent values."
        )

        try:
            first_response = client.models.generate_content(
                model=self.model_id,
                contents=prompt,
                config=types.GenerateContentConfig(
                    tools=[tool_decl],
                    temperature=0.0,
                    max_output_tokens=512,
                ),
            )
        except Exception as exc:
            raise ProviderError(
                code="provider_request_failed",
                message=f"Gemini initial request failed: {type(exc).__name__}",
                retryable=False,
            ) from exc

        function_calls = getattr(first_response, "function_calls", None) or []
        if not function_calls:
            raise ProviderError(
                code="missing_function_call",
                message="Model did not emit the requested function call",
                retryable=False,
            )

        call = function_calls[0]
        call_name = str(getattr(call, "name", ""))
        call_args = dict(getattr(call, "args", {}) or {})
        tool_output = execute_smoke_tool(call_name, call_args)

        model_content = first_response.candidates[0].content
        fn_response_part = types.Part.from_function_response(
            name=call_name,
            response={"result": tool_output},
        )

        response_schema = {
            k: v
            for k, v in SmokeStructuredResponse.model_json_schema().items()
            if k != "additionalProperties"
        }
        try:
            second_response = client.models.generate_content(
                model=self.model_id,
                contents=[
                    types.Content(role="user", parts=[types.Part.from_text(text=prompt)]),
                    model_content,
                    types.Content(role="user", parts=[fn_response_part]),
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    temperature=0.0,
                    max_output_tokens=512,
                ),
            )
        except Exception as exc:
            status_code = getattr(exc, "code", None)
            err_msg = str(getattr(exc, "message", "") or type(exc).__name__)[:200]
            raise ProviderError(
                code="provider_followup_failed",
                message=(
                    f"Gemini follow-up structured request failed ({type(exc).__name__}): {err_msg}"
                ),
                retryable=status_code in {429, 500, 502, 503, 504},
                status_code=int(status_code) if isinstance(status_code, int) else None,
            ) from exc

        raw_text = getattr(second_response, "text", None) or ""
        try:
            structured = SmokeStructuredResponse.model_validate_json(raw_text)
        except ValidationError as exc:
            raise ProviderError(
                code="invalid_structured_response",
                message="Final Gemini response failed SmokeStructuredResponse validation",
                retryable=False,
            ) from exc

        usage_first = getattr(first_response, "usage_metadata", None)
        usage_second = getattr(second_response, "usage_metadata", None)

        def _sum_usage(attr: str) -> int | None:
            v1 = getattr(usage_first, attr, None)
            v2 = getattr(usage_second, attr, None)
            if v1 is None and v2 is None:
                return None
            return int(v1 or 0) + int(v2 or 0)

        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return SmokeToolResult(
            provider_mode="live",
            model_id=self.model_id,
            sdk_version=sdk_version,
            request_count=2,
            function_called=call_name,
            function_args=call_args,
            structured_response=structured,
            latency_ms=elapsed_ms,
            input_tokens=_sum_usage("prompt_token_count"),
            output_tokens=_sum_usage("candidates_token_count"),
            total_tokens=_sum_usage("total_token_count"),
        )


def build_provider(settings: Settings) -> LLMProvider:
    """Create the configured provider adapter."""
    if settings.provider_mode == "mock":
        return MockProvider()
    return GeminiLiveProvider(settings)
