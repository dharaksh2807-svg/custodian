"""Shared provider-independent contracts, capability metadata, and pricing rules.

Official documentation references (verified December 2026):
- Google Gemini models & pricing: https://ai.google.dev/gemini-api/docs/models
- xAI models & pricing: https://docs.x.ai/developers/pricing
- xAI cost tracking (1 USD = 10^10 ticks): https://docs.x.ai/developers/cost-tracking
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

ProviderId = Literal["gemini", "grok", "groq", "mock"]
LiveProviderId = Literal["gemini", "grok", "groq"]
UsageKind = Literal["measured", "estimated", "unknown"]
CostSource = Literal["provider_reported", "estimated_list_price", "free_tier", "unknown"]
ErrorCategory = Literal[
    "unavailable",
    "timeout",
    "connection",
    "rate_limited",
    "quota_exhausted",
    "auth",
    "bad_request",
    "invalid_output",
    "unconfigured",
    "internal",
]

PROVIDER_POLICY_VERSION = "dual-provider-v1"
SUPPORTED_LIVE_PROVIDERS: tuple[LiveProviderId, ...] = ("gemini", "grok", "groq")
ALLOWED_XAI_BASE_URLS: frozenset[str] = frozenset(
    {
        "https://api.x.ai/v1",
        "https://us.api.x.ai/v1",
    }
)
ALLOWED_GROQ_BASE_URLS: frozenset[str] = frozenset(
    {
        "https://api.groq.com/openai/v1",
    }
)
# Official Groq list prices (USD per 1M tokens) for Developer plan reference only.
# Source: https://console.groq.com/docs/models.md (verified December 2026).
# Free tier requests are billed $0; exact org tier is attested in quota snapshot.
GROQ_MODEL_PRICING_PER_1M: dict[str, dict[str, float]] = {
    "openai/gpt-oss-120b": {"input": 0.15, "output": 0.60},
    "openai/gpt-oss-20b": {"input": 0.075, "output": 0.30},
}
GROQ_MODELS_NO_PARALLEL_TOOLS: frozenset[str] = frozenset(
    {"openai/gpt-oss-120b", "openai/gpt-oss-20b", "openai/gpt-oss-safeguard-20b"}
)
GROQ_MODELS_ALLOWING_NONE_REASONING: frozenset[str] = frozenset({"qwen/qwen3.8-27b"})
USD_TICKS_PER_DOLLAR = 10_000_000_000
MAX_PROVIDER_TRANSITIONS = 1

# Short-context (<200k prompt tokens) and long-context (>=200k) USD prices per 1M tokens.
# Source: https://docs.x.ai/developers/pricing (verified December 2026).
# Only models with verified official pricing are included; unknown models return None.
XAI_MODEL_PRICING_PER_1M: dict[str, dict[str, float]] = {
    "grok-4.3": {
        "short_input": 1.25,
        "short_cached": 0.20,
        "short_output": 2.50,
        "long_input": 2.50,
        "long_cached": 0.40,
        "long_output": 5.00,
    },
    "grok-4.20-0309-reasoning": {
        "short_input": 1.25,
        "short_cached": 0.20,
        "short_output": 2.50,
        "long_input": 2.50,
        "long_cached": 0.40,
        "long_output": 5.00,
    },
    "grok-4.20-0309-non-reasoning": {
        "short_input": 1.25,
        "short_cached": 0.20,
        "short_output": 2.50,
        "long_input": 2.50,
        "long_cached": 0.40,
        "long_output": 5.00,
    },
    "grok-4.5": {
        "short_input": 2.00,
        "short_cached": 0.30,
        "short_output": 6.00,
        "long_input": 4.00,
        "long_cached": 0.60,
        "long_output": 12.00,
    },
    "grok-4.6": {
        "short_input": 2.00,
        "short_cached": 0.50,
        "short_output": 6.00,
        "long_input": 4.00,
        "long_cached": 1.00,
        "long_output": 12.00,
    },
    "grok-4.7": {
        "short_input": 2.00,
        "short_cached": 0.50,
        "short_output": 6.00,
        "long_input": 4.00,
        "long_cached": 1.00,
        "long_output": 12.00,
    },
}

# Models that support `reasoning.effort = "none"` (docs.x.ai/developers/models/grok-4.3).
XAI_MODELS_ALLOWING_NONE_REASONING: frozenset[str] = frozenset(
    {"grok-4.3", "grok-4.20-0309-non-reasoning"}
)
# Models that always emit encrypted reasoning items and do not allow disabling reasoning.
XAI_MODELS_ALWAYS_REASONING: frozenset[str] = frozenset({"grok-4.5", "grok-4.6", "grok-4.7"})


@dataclass(frozen=True)
class ProviderCapabilities:
    """Explicit feature matrix reported by each provider adapter."""

    provider_id: ProviderId
    model_id: str
    supports_function_calling: bool
    supports_structured_output: bool
    supports_json_schema: bool
    supports_token_count: bool
    supports_reasoning_control: bool
    output_tokens_include_reasoning: bool
    context_window_tokens: int
    supported_apis: tuple[str, ...]
    data_retention_note: str


def xai_model_cost_usd(
    model_id: str,
    *,
    input_tokens: int | None,
    output_tokens: int | None,
    cached_tokens: int | None = None,
    cost_in_usd_ticks: int | None = None,
    us_regional: bool = False,
) -> tuple[float | None, CostSource]:
    """Return (cost_usd, cost_source) without fabricating unknown measurements."""
    if isinstance(cost_in_usd_ticks, int) and cost_in_usd_ticks >= 0:
        return round(cost_in_usd_ticks / USD_TICKS_PER_DOLLAR, 6), "provider_reported"
    if input_tokens is None or output_tokens is None:
        return None, "unknown"
    pricing = XAI_MODEL_PRICING_PER_1M.get(model_id)
    if pricing is None:
        return None, "unknown"
    prefix = "long_" if input_tokens >= 200_000 else "short_"
    cached = min(max(0, cached_tokens or 0), input_tokens)
    uncached = max(0, input_tokens - cached)
    cost = (
        uncached * pricing[f"{prefix}input"]
        + cached * pricing[f"{prefix}cached"]
        + max(0, output_tokens) * pricing[f"{prefix}output"]
    ) / 1_000_000.0
    if us_regional:
        cost *= 1.1
    return round(cost, 6), "estimated_list_price"


def estimate_xai_worst_case_usd(
    model_id: str,
    *,
    input_tokens_upper: int,
    output_tokens_upper: int,
    us_regional: bool = False,
) -> float | None:
    """Conservative upper-bound USD estimate before admitting a paid xAI call."""
    cost, source = xai_model_cost_usd(
        model_id,
        input_tokens=input_tokens_upper,
        output_tokens=output_tokens_upper,
        cached_tokens=0,
        us_regional=us_regional,
    )
    return cost if source == "estimated_list_price" else None


def groq_model_cost_usd(
    model_id: str,
    *,
    input_tokens: int | None,
    output_tokens: int | None,
    free_tier: bool = True,
) -> tuple[float | None, CostSource]:
    """Return (cost_usd, cost_source) for Groq usage without fabricating unknowns."""
    if input_tokens is None or output_tokens is None:
        return None, "unknown"
    if free_tier:
        return 0.0, "free_tier"
    pricing = GROQ_MODEL_PRICING_PER_1M.get(model_id)
    if pricing is None:
        return None, "unknown"
    cost = (
        max(0, input_tokens) * pricing["input"] + max(0, output_tokens) * pricing["output"]
    ) / 1_000_000.0
    return round(cost, 6), "estimated_list_price"


def classify_error_category(
    code: str, status_code: int | None = None
) -> tuple[ErrorCategory, bool, bool]:
    """Return (category, retryable, fallback_eligible).

    Strictly prevents fallback from circumventing rate limits (429), quotas,
    authentication errors, invalid schemas, or host-verification outcomes.
    """
    if status_code == 429 or code in ("rate_limited", "rpm_budget", "tpm_budget"):
        return "rate_limited", True, False
    if status_code in (401, 403) or code in ("auth_error", "paid_provider_not_authorized"):
        return "auth", False, False
    if status_code in (400, 404, 413, 422) or code in (
        "invalid_tool_name",
        "invalid_tool_args",
        "malformed_function_call",
        "invalid_synthesis_context",
        "model_verification_failed",
        "context_budget",
    ):
        return "bad_request", False, False
    if code in ("unconfigured", "credential_unavailable", "credential_not_authorized"):
        return "unconfigured", False, False
    if code in ("provider_timeout", "timeout"):
        return "timeout", True, True
    if code in ("provider_connection_error", "connection_error"):
        return "connection", True, True
    if status_code in (502, 503, 504) or code == "service_unavailable":
        return "unavailable", True, True
    if status_code == 500:
        return "internal", True, False
    if code in ("invalid_structured_response", "empty_provider_response"):
        return "invalid_output", False, False
    return "internal", False, False


def usage_kind_from_usage(usage: dict[str, Any] | None) -> UsageKind:
    if not usage:
        return "unknown"
    if isinstance(usage.get("input_tokens"), int) or isinstance(usage.get("output_tokens"), int):
        return "measured"
    if isinstance(usage.get("counted_input_tokens"), int):
        return "estimated"
    return "unknown"


def fallback_allowed_for_error(
    *,
    fallback_enabled: bool,
    transition_used: bool,
    error_code: str,
    status_code: int | None = None,
) -> bool:
    """Single policy gate deciding whether an error may transition providers."""
    if not fallback_enabled or transition_used:
        return False
    _, _, eligible = classify_error_category(error_code, status_code)
    return eligible


def summarize_provider_accounting(
    requests: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build per-provider token, attempt, and cost totals without fabricating nulls."""
    by_provider: dict[str, dict[str, Any]] = {}
    for req in requests:
        model_id = str(req.get("model_id") or "")
        provider_id = req.get("provider_id")
        if not provider_id:
            if req.get("provider_mode") == "mock":
                provider_id = "mock"
            elif model_id.startswith("grok"):
                provider_id = "grok"
            elif "/" in model_id or model_id.startswith("llama-"):
                provider_id = "groq"
            else:
                provider_id = "gemini"
        bucket = by_provider.setdefault(
            str(provider_id),
            {
                "provider_id": str(provider_id),
                "models": [],
                "requests": 0,
                "ok_requests": 0,
                "error_requests": 0,
                "measured_requests": 0,
                "estimated_requests": 0,
                "unknown_requests": 0,
                "input_tokens": None,
                "output_tokens": None,
                "reasoning_tokens": None,
                "cached_tokens": None,
                "total_tokens": None,
                "cost_in_usd_ticks": None,
                "estimated_cost_usd": None,
                "cost_sources": [],
            },
        )
        if model_id and model_id not in bucket["models"]:
            bucket["models"].append(model_id)
        bucket["requests"] += 1
        status = req.get("status")
        if status == "ok":
            bucket["ok_requests"] += 1
        elif status in ("error", "interrupted"):
            bucket["error_requests"] += 1
        usage_kind = req.get("usage_kind") or usage_kind_from_usage(
            {
                "input_tokens": req.get("input_tokens"),
                "output_tokens": req.get("output_tokens"),
                "counted_input_tokens": (req.get("safe_response") or {}).get(
                    "counted_input_tokens"
                ),
            }
        )
        bucket[f"{usage_kind}_requests"] += 1
        for field in (
            "input_tokens",
            "output_tokens",
            "cached_tokens",
            "total_tokens",
            "cost_in_usd_ticks",
        ):
            val = req.get(field)
            if isinstance(val, int):
                bucket[field] = (bucket[field] or 0) + val
        reasoning = req.get("thinking_tokens")
        if isinstance(reasoning, int):
            bucket["reasoning_tokens"] = (bucket["reasoning_tokens"] or 0) + reasoning
        cost = req.get("estimated_cost_usd")
        if cost is not None:
            bucket["estimated_cost_usd"] = round(
                float(bucket["estimated_cost_usd"] or 0.0) + float(cost), 6
            )
        src = req.get("cost_source")
        if src and src not in bucket["cost_sources"]:
            bucket["cost_sources"].append(src)
    return by_provider
