"""Explicit opt-in live Gemini API smoke test (Phase 01 acceptance gate).

This script is NEVER run automatically by Pytest or CI.
Run via `make live-smoke` only when GEMINI_API_KEY is configured and authorized.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from custodian.agent.provider import GeminiLiveProvider, ProviderError
from custodian.config import Settings


def main() -> int:
    settings = Settings(provider_mode="live")
    if not settings.provider_configured:
        result = {
            "status": "BLOCKED",
            "reason": "GEMINI_API_KEY is not configured in environment or .env",
            "configured_model": settings.gemini_model,
            "requests_sent": 0,
        }
        print(json.dumps(result, indent=2))
        return 2

    try:
        provider = GeminiLiveProvider(settings)
        models = provider.list_available_models()
        smoke = provider.run_smoke_function_call(
            metric_name="synthetic_health_ping",
            timeout_sec=settings.provider_request_timeout_sec,
        )
        result = {
            "status": "PASS",
            "available_models_count": len(models),
            "configured_model_present": any(
                settings.gemini_model in m for m in models
            ),
            "smoke": smoke.model_dump(mode="json"),
        }
        print(json.dumps(result, indent=2))
        return 0
    except ProviderError as exc:
        result = {
            "status": "FAIL",
            "error_code": exc.code,
            "message": exc.message,
            "retryable": exc.retryable,
            "configured_model": settings.gemini_model,
        }
        print(json.dumps(result, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
