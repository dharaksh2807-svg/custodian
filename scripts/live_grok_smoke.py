"""Explicit opt-in live xAI Grok API smoke & capability check.

This script is NEVER run automatically by Pytest or CI.
Requires XAI_API_KEY in `.env` or environment, plus XAI_PAID_AUTHORIZED=true for
the two-request function-calling + structured-output check.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from custodian.agent.grok_provider import GrokLiveProvider
from custodian.agent.provider import ProviderError
from custodian.config import Settings


def main() -> int:
    settings = Settings(provider_mode="live", default_provider="grok")
    if not settings.is_provider_configured("grok"):
        print(
            json.dumps(
                {
                    "status": "BLOCKED",
                    "reason": "XAI_API_KEY is not configured in environment or .env",
                    "configured_model": settings.xai_model,
                    "requests_sent": 0,
                },
                indent=2,
            )
        )
        return 2

    try:
        provider = GrokLiveProvider(settings)
        models = provider.list_available_models()
        model_present = settings.xai_model in models
        if not model_present:
            print(
                json.dumps(
                    {
                        "status": "FAIL",
                        "error_code": "model_not_available",
                        "configured_model": settings.xai_model,
                        "available_models_count": len(models),
                        "available_models": sorted(models),
                    },
                    indent=2,
                )
            )
            return 1
        if not settings.xai_paid_authorized:
            print(
                json.dumps(
                    {
                        "status": "BLOCKED",
                        "reason": "XAI_PAID_AUTHORIZED=true required before paid smoke calls",
                        "configured_model": settings.xai_model,
                        "model_available": True,
                        "available_models_count": len(models),
                        "requests_sent": 1,
                    },
                    indent=2,
                )
            )
            return 2
        smoke = provider.run_smoke_function_call(
            metric_name="synthetic_health_ping",
            timeout_sec=settings.provider_request_timeout_sec,
        )
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "available_models_count": len(models),
                    "configured_model_present": True,
                    "smoke": smoke.model_dump(mode="json"),
                },
                indent=2,
            )
        )
        return 0
    except ProviderError as exc:
        print(
            json.dumps(
                {
                    "status": "FAIL",
                    "error_code": exc.code,
                    "category": exc.category,
                    "message": exc.message,
                    "retryable": exc.retryable,
                    "status_code": exc.status_code,
                    "configured_model": settings.xai_model,
                },
                indent=2,
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
