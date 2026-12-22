"""Explicit opt-in live GroqCloud API smoke check (console.groq.com).

This script is NEVER run automatically by Pytest or CI.
Requires GROQ_API_KEY in `.env` or environment (optional --credential-profile).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from custodian.agent.credentials import selected_credential
from custodian.agent.groq_provider import GroqLiveProvider
from custodian.agent.provider import ProviderError
from custodian.config import Settings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--credential-profile", default="default")
    args = parser.parse_args()

    settings = Settings(provider_mode="live", default_provider="groq")
    try:
        profile = selected_credential(settings, args.credential_profile, provider_id="groq")
    except ValueError as exc:
        print(
            json.dumps(
                {
                    "status": "BLOCKED",
                    "reason": str(exc),
                    "credential_profile": args.credential_profile,
                    "configured_model": settings.groq_model,
                    "requests_sent": 0,
                },
                indent=2,
            )
        )
        return 2

    try:
        provider = GroqLiveProvider(settings)
        # Allow inspecting a named owner profile without touching database state.
        if args.credential_profile != "default" and profile.api_key is not None:
            provider._api_key = profile.api_key.get_secret_value().strip()
            provider.model_id = profile.model
        models = provider.list_available_models()
        if provider.model_id not in models:
            print(
                json.dumps(
                    {
                        "status": "FAIL",
                        "error_code": "model_not_available",
                        "configured_model": provider.model_id,
                        "available_models_count": len(models),
                        "available_models": sorted(models),
                    },
                    indent=2,
                )
            )
            return 1
        smoke = provider.run_smoke_function_call(
            metric_name="synthetic_health_ping",
            timeout_sec=settings.provider_request_timeout_sec,
        )
        print(
            json.dumps(
                {
                    "status": "PASS",
                    "credential_profile": args.credential_profile,
                    "available_models_count": len(models),
                    "configured_model_present": True,
                    "rate_limit_headers": provider.last_rate_limit_headers,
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
                    "rate_limit_headers": getattr(provider, "last_rate_limit_headers", {}),
                    "configured_model": settings.groq_model,
                },
                indent=2,
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
