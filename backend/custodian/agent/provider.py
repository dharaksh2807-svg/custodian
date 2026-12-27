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
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from custodian.agent.credentials import selected_credential
from custodian.agent.execution import Execution
from custodian.agent.providers import (
    CostSource,
    ErrorCategory,
    LiveProviderId,
    ProviderCapabilities,
    ProviderId,
    classify_error_category,
)
from custodian.config import Settings


class ProviderError(Exception):
    """Structured provider failure with retryability and fallback classification."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        retryable: bool | None = None,
        status_code: int | None = None,
        retry_after: float | None = None,
        provider_id: ProviderId | None = None,
        fallback_eligible: bool | None = None,
        diagnostic_output: str | None = None,
    ) -> None:
        super().__init__(message)
        category, default_retryable, default_fallback = classify_error_category(code, status_code)
        self.code = code
        self.message = message
        self.category: ErrorCategory = category
        self.retryable = default_retryable if retryable is None else retryable
        self.fallback_eligible = (
            default_fallback if fallback_eligible is None else fallback_eligible
        )
        self.status_code = status_code
        self.retry_after = retry_after
        self.provider_id = provider_id
        self.diagnostic_output = diagnostic_output
        self.rate_limit_headers: dict[str, str] = {}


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

    provider_id: Literal["gemini"] = "gemini"

    def __init__(self, settings: Settings, execution: Execution | None = None) -> None:
        self.execution = execution
        if execution is not None:
            from custodian.db.metadata import Metadata

            execution.authorize(Metadata(settings))
        try:
            profile = selected_credential(
                settings, execution.credential_profile if execution else "default"
            )
        except ValueError as error:
            raise ProviderError(
                "unconfigured", "Selected Gemini credential is unavailable"
            ) from error
        secret = profile.api_key
        if (
            secret is None
            or not secret.get_secret_value().strip()
            or secret.get_secret_value().startswith("replace_with_")
        ):
            raise ProviderError(
                code="unconfigured",
                message="GEMINI_API_KEY is not configured for live provider requests",
                retryable=False,
            )
        self._api_key = secret.get_secret_value()
        self._settings = settings
        self.model_id = settings.gemini_model
        self._default_timeout = settings.provider_request_timeout_sec

    def _build_client(self, timeout_sec: float) -> tuple[Any, Any, str]:
        import google.genai as genai
        from google.genai import types

        timeout_ms = max(1000, int(timeout_sec * 1000))
        client = genai.Client(
            api_key=self._api_key,
            http_options=types.HttpOptions(
                timeout=timeout_ms, retry_options=types.HttpRetryOptions(attempts=1)
            ),
        )
        sdk_version = getattr(genai, "__version__", "unknown")
        return client, types, sdk_version

    def list_available_models(self, timeout_sec: float | None = None) -> list[str]:
        """Bounded, accounted verification of the already configured model only."""
        from custodian.agent.budget import Budget

        budget = Budget(self._settings, self.execution)
        request = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
        client, _types, _sdk_version = self._build_client(timeout_sec or self._default_timeout)
        try:
            with client:
                model = client.models.get(model=self.model_id)
            budget.verified(request, model.name, list(model.supported_actions or []))
            budget.result(request, "ok", payload={"model_name": model.name})
            return [str(model.name)]
        except Exception as exc:
            budget.result(request, "error", error="model_verification_failed")
            raise ProviderError(
                "model_verification_failed", "Configured model unavailable"
            ) from exc

    def _smoke_generate(self, client: Any, **kwargs: Any) -> Any:
        from custodian.agent.budget import Budget

        budget = Budget(self._settings, self.execution)
        request = budget.reserve(None, 1000, purpose="smoke")
        try:
            response = client.models.generate_content(**kwargs)
        except Exception:
            budget.result(request, "error", error="smoke_request_failed")
            raise
        usage = response.usage_metadata
        budget.result(
            request,
            "ok",
            usage={
                "input_tokens": getattr(usage, "prompt_token_count", None),
                "output_tokens": getattr(usage, "candidates_token_count", None),
                "thinking_tokens": getattr(usage, "thoughts_token_count", None),
                "total_tokens": getattr(usage, "total_token_count", None),
            },
        )
        return response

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
            first_response = self._smoke_generate(
                client,
                model=self.model_id,
                contents=prompt,
                config=types.GenerateContentConfig(
                    tools=[tool_decl],
                    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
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
        if fn_response_part.function_response:
            fn_response_part.function_response.id = getattr(call, "id", None)

        response_schema = {
            k: v
            for k, v in SmokeStructuredResponse.model_json_schema().items()
            if k != "additionalProperties"
        }
        try:
            second_response = self._smoke_generate(
                client,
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
            raise ProviderError(
                code="provider_followup_failed",
                message="Gemini follow-up structured request failed",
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


# Phase 04 manual turn interface. Opaque provider Content stays in memory only so
# function IDs and provider signatures survive without exporting private thoughts.


@dataclass
class FunctionRequest:
    name: str
    arguments: dict[str, Any]
    provider_call_id: str | None = None


@dataclass
class ProviderTurn:
    content: Any
    calls: list[FunctionRequest] = field(default_factory=list)
    text: str = ""
    usage: dict[str, int | None] = field(default_factory=dict)
    finish_reason: str = ""
    cost_usd: float | None = None
    cost_source: CostSource | None = None
    output_tokens_include_reasoning: bool = False
    rate_limit_headers: dict[str, str] = field(default_factory=dict)


class InvestigationProvider(Protocol):
    mode: str

    async def generate(
        self, contents: list[Any], system: str, *, final: bool, timeout: float, output_tokens: int
    ) -> ProviderTurn: ...

    def user(self, text: str) -> Any: ...

    def results(self, calls: list[FunctionRequest], results: list[dict[str, Any]]) -> Any: ...


def investigation_config(
    system: str,
    *,
    final: bool,
    output_tokens: int,
    tool_declarations: list[dict[str, Any]] | None = None,
) -> Any:
    """One config source for estimation, complete-request counting and generation."""
    from google.genai import types

    from custodian.agent.prompts import TOOL_DESCRIPTIONS
    from custodian.agent.tools import declarations

    config: dict[str, Any] = {
        "system_instruction": system,
        "temperature": 0.0,
        "max_output_tokens": output_tokens,
        "automatic_function_calling": types.AutomaticFunctionCallingConfig(disable=True),
        "thinking_config": types.ThinkingConfig(
            include_thoughts=False, thinking_level=types.ThinkingLevel.MINIMAL
        ),
    }
    if final:
        config["thinking_config"] = types.ThinkingConfig(
            include_thoughts=False, thinking_level=types.ThinkingLevel.MINIMAL
        )
        # The full draft schema is in the synthesis packet and enforced by the host.
        # Provider constrained decoding rejects its nested candidate/claim bounds.
        config["response_mime_type"] = "application/json"
    else:
        config["tools"] = [
            types.Tool(
                function_declarations=[
                    types.FunctionDeclaration(
                        name=d["name"],
                        description=d.get("description", TOOL_DESCRIPTIONS.get(d["name"], "")),
                        parameters_json_schema=d["parameters"],
                    )
                    for d in (declarations() if tool_declarations is None else tool_declarations)
                ]
            )
        ]
    return types.GenerateContentConfig(**config)


def investigation_request(
    contents: list[Any],
    system: str,
    *,
    final: bool,
    output_tokens: int = 2000,
    tool_declarations: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Serialize through the pinned SDK converter, verified against its HTTP body."""
    from google.genai import _common, models, types

    config = investigation_config(
        system, final=final, output_tokens=output_tokens, tool_declarations=tool_declarations
    )
    if not all(isinstance(content, types.Content) for content in contents):
        # Deterministic fixture providers have their own text-only envelope.
        return {"contents": contents, "config": config.model_dump(mode="json", exclude_none=True)}
    parameters = types._GenerateContentParameters(contents=contents, config=config)
    wire = models._GenerateContentParameters_to_mldev(
        None,  # type: ignore[arg-type]
        parameters,
        None,
        parameters,
    )
    wire.pop("config", None)
    return dict(_common.encode_unserializable_types(_common.convert_to_dict(wire)))


class GeminiInvestigationProvider:
    mode = "live"
    provider_id: Literal["gemini"] = "gemini"
    diagnostic_contract = True
    tool_declarations: list[dict[str, Any]] | None = None

    def serialize_request(
        self, contents: list[Any], system: str, *, final: bool, output_tokens: int
    ) -> dict[str, Any]:
        return investigation_request(
            contents,
            system,
            final=final,
            output_tokens=output_tokens,
            tool_declarations=self.tool_declarations,
        )

    def __init__(self, settings: Settings, execution: Execution | None = None):
        self.settings = settings
        self.legacy = GeminiLiveProvider(settings, execution)
        self.model_id = settings.gemini_model

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider_id="gemini",
            model_id=self.model_id,
            supports_function_calling=True,
            supports_structured_output=True,
            supports_json_schema=False,
            supports_token_count=True,
            supports_reasoning_control=True,
            output_tokens_include_reasoning=False,
            context_window_tokens=1_048_576,
            supported_apis=("generateContent", "countTokens", "models.get"),
            data_retention_note="Free tier permits product improvement; paid tier does not "
            "(paid tier not enabled in Custodian).",
        )

    def user(self, text: str) -> Any:
        from google.genai import types

        return types.Content(role="user", parts=[types.Part.from_text(text=text)])

    def results(self, calls: list[FunctionRequest], results: list[dict[str, Any]]) -> Any:
        from google.genai import types

        return types.Content(
            role="user",
            parts=[
                types.Part(
                    function_response=types.FunctionResponse(
                        id=call.provider_call_id, name=call.name, response=result
                    )
                )
                for call, result in zip(calls, results, strict=True)
            ],
        )

    async def count_tokens(
        self, contents: list[Any], system: str, *, final: bool, timeout: float, output_tokens: int
    ) -> int:
        """Count the complete REST request through the SDK's supported extra body option.

        The pinned SDK's ordinary CountTokensConfig rejects system/tools on Developer
        API. The documented REST generateContentRequest includes both. No contents-only
        count is treated as complete. The caller reserves this external operation first.
        """
        import asyncio

        import httpx
        from google import genai
        from google.genai import types

        body = self.serialize_request(contents, system, final=final, output_tokens=output_tokens)
        body["model"] = "models/" + self.settings.gemini_model
        try:
            async with genai.Client(
                api_key=self.legacy._api_key,
                http_options=types.HttpOptions(
                    timeout=max(1, int(timeout * 1000)),
                    retry_options=types.HttpRetryOptions(attempts=1),
                ),
            ).aio as client:
                async with asyncio.timeout(timeout):
                    response = await client.models.count_tokens(
                        model=self.settings.gemini_model,
                        contents="Complete generation request supplied below.",
                        config=types.CountTokensConfig(
                            http_options=types.HttpOptions(
                                extra_body={"generateContentRequest": body}
                            )
                        ),
                    )
            count = response.total_tokens
            if not isinstance(count, int) or count <= 0:
                raise ValueError("missing_complete_count")
            return count
        except (TimeoutError, httpx.TimeoutException) as exc:
            raise ProviderError(
                "provider_timeout", "Provider token counting timed out", provider_id="gemini"
            ) from exc
        except httpx.TransportError as exc:
            raise ProviderError(
                "provider_connection_error", "Provider connection failed", provider_id="gemini"
            ) from exc
        except Exception as exc:
            from custodian.logging_utils import redact_text

            detail = redact_text(
                str(getattr(exc, "message", type(exc).__name__)).replace(
                    self.legacy._api_key, "[REDACTED]"
                )
            )[:240]
            status = getattr(exc, "code", None)
            raise ProviderError(
                "token_count_unavailable",
                detail,
                status_code=status if isinstance(status, int) else None,
            ) from exc

    async def generate(
        self, contents: list[Any], system: str, *, final: bool, timeout: float, output_tokens: int
    ) -> ProviderTurn:
        import asyncio

        import httpx
        from google import genai
        from google.genai import types

        if final and (
            len(contents) != 1
            or not isinstance(contents[0], types.Content)
            or contents[0].role != "user"
            or not contents[0].parts
            or any(
                set(part.model_dump(exclude_none=True)) != {"text"} for part in contents[0].parts
            )
        ):
            raise ProviderError(
                "invalid_synthesis_context", "Synthesis requires one fresh text-only user message"
            )
        config = investigation_config(
            system,
            final=final,
            output_tokens=output_tokens,
            tool_declarations=self.tool_declarations,
        )
        try:
            async with genai.Client(
                api_key=self.legacy._api_key,
                http_options=types.HttpOptions(
                    timeout=max(1, int(timeout * 1000)),
                    retry_options=types.HttpRetryOptions(attempts=1),
                ),
            ).aio as client:
                async with asyncio.timeout(timeout):
                    response = await client.models.generate_content(
                        model=self.settings.gemini_model,
                        contents=contents,
                        config=config,
                    )
        except (TimeoutError, httpx.TimeoutException) as exc:
            raise ProviderError(
                "provider_timeout",
                "Provider request timed out",
                retryable=True,
                provider_id="gemini",
            ) from exc
        except httpx.TransportError as exc:
            raise ProviderError(
                "provider_connection_error", "Provider connection failed", provider_id="gemini"
            ) from exc
        except Exception as exc:
            status = getattr(exc, "code", None)
            from custodian.logging_utils import redact_text

            detail = redact_text(
                str(getattr(exc, "message", type(exc).__name__)).replace(
                    self.legacy._api_key, "[REDACTED]"
                )
            )[:240]
            headers = getattr(getattr(exc, "response", None), "headers", {})
            retry_header = str(headers.get("Retry-After", ""))
            retry_after = float(retry_header) if retry_header.isdigit() else None
            code = (
                "rate_limited"
                if status == 429
                else "service_unavailable"
                if status in {502, 503, 504}
                else "auth_error"
                if status in {401, 403}
                else "provider_error"
            )
            raise ProviderError(
                code,
                detail,
                retryable=status in {429, 500, 502, 503, 504},
                status_code=status if isinstance(status, int) else None,
                retry_after=retry_after,
                provider_id="gemini",
            ) from exc
        if not response.candidates:
            raise ProviderError("empty_provider_response", "Provider returned no candidate")
        content = response.candidates[0].content or types.Content(role="model", parts=[])
        calls = []
        texts = []
        for part in content.parts or []:
            if part.function_call:
                call = part.function_call
                calls.append(FunctionRequest(call.name or "", dict(call.args or {}), call.id))
            elif part.text and not part.thought:
                texts.append(part.text)
        usage = response.usage_metadata
        return ProviderTurn(
            content=content,
            calls=calls,
            text="".join(texts),
            finish_reason=str(response.candidates[0].finish_reason or ""),
            usage={
                key: getattr(usage, attribute, None)
                for key, attribute in {
                    "input_tokens": "prompt_token_count",
                    "output_tokens": "candidates_token_count",
                    "thinking_tokens": "thoughts_token_count",
                    "total_tokens": "total_token_count",
                }.items()
            },
            cost_usd=0.0 if usage is not None else None,
            cost_source="free_tier" if usage is not None else "unknown",
            output_tokens_include_reasoning=False,
        )


def build_investigation_provider(
    settings: Settings,
    provider_id: LiveProviderId | None = None,
    execution: Execution | None = None,
) -> InvestigationProvider:
    """Extensible factory creating the authorized provider adapter."""
    target = provider_id or (execution.provider_id if execution else settings.default_provider)
    if target == "groq":
        from custodian.agent.groq_provider import GroqInvestigationProvider

        return GroqInvestigationProvider(settings, execution)
    if target == "grok":
        from custodian.agent.grok_provider import GrokInvestigationProvider

        return GrokInvestigationProvider(settings, execution)
    if target == "gemini":
        return GeminiInvestigationProvider(settings, execution)
    raise ProviderError(
        "unsupported_provider",
        f"Unsupported investigation provider: {target!r}",
        retryable=False,
    )
