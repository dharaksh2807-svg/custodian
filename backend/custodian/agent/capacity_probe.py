"""Accounted, bounded availability checks using already authorized provider credentials."""

from __future__ import annotations

import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from custodian.agent.budget import Budget, production_verification_limit
from custodian.agent.credentials import GeminiCredential, GroqCredential, selected_credential
from custodian.agent.execution import Execution, record_quota_snapshot
from custodian.agent.groq_provider import GroqLiveProvider, _error_from_response, _parse_chat_turn
from custodian.agent.provider import ProviderError
from custodian.config import Settings
from custodian.db.metadata import Metadata


def verify_capacity(settings: Settings, profile: str = "default") -> dict[str, Any]:
    if settings.provider_mode != "live":
        raise ValueError("live_verification_required")
    meta = Metadata(settings)
    execution = Execution.resolve(meta, "owner_development", profile, provider_id="groq")
    credential = selected_credential(settings, profile, "groq")
    assert isinstance(credential, GroqCredential)
    budget = Budget(settings, execution)
    with meta.connect() as conn:
        conn.read_only = True
        prior = conn.execute(
            "SELECT free_tier_confirmed FROM app.provider_quota_policies "
            "WHERE provider_id='groq' AND project_scope=%s "
            "ORDER BY recorded_at DESC LIMIT 1",
            (execution.provider_scope,),
        ).fetchone()
        verified = conn.execute(
            "SELECT 1 FROM app.model_verifications v JOIN app.provider_requests q "
            "USING(request_id) WHERE v.model_id=%s AND v.available_name=%s "
            "AND q.provider_id='groq' AND q.provider_scope=%s "
            "AND q.credential_profile=%s "
            "AND v.verified_at>clock_timestamp()-interval '24 hours' LIMIT 1",
            (credential.model, f"groq/{credential.model}", execution.provider_scope, profile),
        ).fetchone()
    if not prior or not prior["free_tier_confirmed"]:
        return {"status": "tier_attestation_required"}
    if not verified:
        GroqLiveProvider(settings, execution).verify_configured_model(timeout_sec=30)
    request = budget.reserve(
        None, 1024, purpose="preflight", provider_id="groq", owner_verification=True
    )
    assert credential.api_key is not None
    try:
        with httpx.Client(timeout=30, follow_redirects=False) as client:
            response = client.post(
                settings.groq_base_url + "/chat/completions",
                headers={"Authorization": "Bearer " + credential.api_key.get_secret_value()},
                json={
                    "model": credential.model,
                    "messages": [{"role": "user", "content": "Reply OK."}],
                    "max_completion_tokens": 128,
                    "reasoning_effort": "low",
                    "reasoning_format": "hidden",
                },
            )
        headers = {
            k: v
            for k, v in response.headers.items()
            if k.lower().startswith("x-ratelimit-") or k.lower() == "retry-after"
        }
        if response.status_code != 200:
            error = _error_from_response(response, credential.api_key.get_secret_value())
            budget.result(
                request,
                "error",
                error=error.code,
                payload={"status": response.status_code, "rate_headers": headers},
            )
            return {
                "status": "unavailable",
                "request_id": str(request),
                "code": error.code,
                "headers": headers,
            }
        turn = _parse_chat_turn(
            response.json(), model_id=credential.model, free_tier=True, rate_limit_headers=headers
        )
        budget.result(
            request,
            "ok",
            usage=turn.usage,
            payload={"owner_capacity_verification": True, "rate_headers": headers},
        )
    except (httpx.HTTPError, ValueError, TypeError, ProviderError) as error:
        budget.result(request, "error", error=type(error).__name__)
        raise
    required = [
        "x-ratelimit-limit-requests",
        "x-ratelimit-remaining-requests",
        "x-ratelimit-limit-tokens",
    ]
    if not all(k in headers for k in required):
        return {
            "status": "remaining_capacity_unknown",
            "request_id": str(request),
            "headers": headers,
        }
    limit, remaining, tpm = (int(headers[k]) for k in required)
    if not 0 <= remaining <= limit or remaining < settings.groq_demo_reserve:
        return {
            "status": "protected_reserve_unavailable",
            "request_id": str(request),
            "headers": headers,
        }
    document = {
        "provider_id": "groq",
        "org_id": credential.org_id,
        "model_id": credential.model,
        "rpm": settings.groq_rpm_cap,
        "tpm": tpm,
        "rpd": limit,
        "observed_daily_used": limit - remaining,
        "observed_at": datetime.now(UTC).isoformat(),
        "free_tier_confirmed": True,
        "metadata_counts_toward_quota": True,
        "evidence_reference": "Accounted genuine Groq response "
        + str(request)
        + ". RPD/TPM from headers. RPM is capped by the application. "
        "Existing free-tier attestation retained.",
    }
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "quota.json"
        path.write_text(json.dumps(document))
        policy = record_quota_snapshot(meta, path, profile)
    return {
        "status": "verified",
        "request_id": str(request),
        "policy_id": policy,
        "usage": turn.usage,
        "headers": headers,
        "quota": budget.summary(provider_id="groq"),
    }


def verify_gemini_capacity(settings: Settings) -> dict[str, Any]:
    """One explicit default-runtime preflight, within production and provider caps.

    A response establishes availability only. No remaining-quota value is invented.
    The metadata ledger grants a short bounded lease and retains all existing caps.
    """
    from custodian.agent.provider import GeminiLiveProvider

    if settings.provider_mode != "live":
        raise ValueError("live_verification_required")
    meta = Metadata(settings)
    execution = Execution.resolve(meta)
    budget = Budget(settings, execution)
    credential = selected_credential(settings, "default", "gemini")
    assert isinstance(credential, GeminiCredential)
    capacity = budget.summary()
    if capacity["machine_verification_current"]:
        return {"status": "availability_verified", "reused": True, "quota": capacity}
    with meta.connect() as conn:
        conn.read_only = True
        prior = conn.execute(
            "SELECT free_tier_confirmed FROM app.provider_quota_policies "
            "WHERE provider_id='gemini' AND project_scope=%s AND model_id=%s "
            "ORDER BY recorded_at DESC LIMIT 1",
            (execution.provider_scope, credential.model),
        ).fetchone()
        verified = conn.execute(
            "SELECT 1 FROM app.model_verifications v JOIN app.provider_requests q "
            "USING(request_id) WHERE v.model_id=%s AND q.provider_scope=%s "
            "AND q.credential_profile='default' "
            "AND v.verified_at>clock_timestamp()-interval '24 hours' LIMIT 1",
            (credential.model, execution.provider_scope),
        ).fetchone()
        probes = conn.execute(
            "SELECT count(*) AS n FROM app.provider_requests "
            "WHERE provider_mode='live' AND provider_id='gemini' "
            "AND credential_profile='default' AND purpose='preflight' "
            "AND requested_at>=date_trunc('day',clock_timestamp() AT TIME ZONE "
            "'America/Los_Angeles') AT TIME ZONE 'America/Los_Angeles'"
        ).fetchone()
    if not prior or not prior["free_tier_confirmed"]:
        return {"status": "tier_attestation_required"}
    if probes and probes["n"] + (1 if verified else 2) > production_verification_limit(settings):
        return {"status": "verification_budget_exhausted"}
    if not verified:
        GeminiLiveProvider(settings, execution).list_available_models(timeout_sec=30)
    request = budget.reserve(None, 128, purpose="preflight")
    assert credential.api_key is not None
    try:
        with httpx.Client(timeout=30, follow_redirects=False) as client:
            response = client.post(
                "https://generativelanguage.googleapis.com/v1beta/models/"
                + credential.model
                + ":generateContent",
                headers={"x-goog-api-key": credential.api_key.get_secret_value()},
                json={
                    "contents": [{"parts": [{"text": "Reply OK."}]}],
                    "generationConfig": {
                        "maxOutputTokens": 128,
                        "thinkingConfig": {"thinkingLevel": "MINIMAL"},
                    },
                },
            )
        if response.status_code != 200:
            budget.result(
                request,
                "error",
                error="provider_http_" + str(response.status_code),
                payload={
                    "status": response.status_code,
                    "retry_after": response.headers.get("retry-after"),
                },
            )
            return {
                "status": "unavailable",
                "http_status": response.status_code,
                "request_id": str(request),
            }
        metadata = response.json().get("usageMetadata", {})
        usage = {
            "input_tokens": metadata.get("promptTokenCount"),
            "output_tokens": metadata.get("candidatesTokenCount"),
            "thinking_tokens": metadata.get("thoughtsTokenCount"),
            "total_tokens": metadata.get("totalTokenCount"),
        }
        budget.result(
            request,
            "ok",
            usage=usage,
            payload={"owner_capacity_verification": True, "remaining_quota_known": False},
        )
    except (httpx.HTTPError, ValueError, TypeError, ProviderError) as error:
        budget.result(request, "error", error=type(error).__name__)
        raise
    return {
        "status": "availability_verified",
        "request_id": str(request),
        "usage": usage,
        "remote_remaining_known": False,
        "quota": budget.summary(),
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-gemini", action="store_true")
    args = parser.parse_args()
    settings = Settings(provider_mode="live")
    result = verify_gemini_capacity(settings) if args.runtime_gemini else verify_capacity(settings)
    print(json.dumps(result, indent=2, default=str))
    if result["status"] not in {"verified", "availability_verified"}:
        raise SystemExit(1)
