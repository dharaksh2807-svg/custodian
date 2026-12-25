"""Local operator CLI. Takes incident/job IDs only, never diagnosis hints or source controls."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from custodian.agent.budget import Budget
from custodian.agent.credentials import profile_status, selected_credential
from custodian.agent.execution import Execution, record_quota_snapshot
from custodian.agent.grok_provider import GrokLiveProvider
from custodian.agent.groq_provider import GroqLiveProvider
from custodian.agent.provider import GeminiLiveProvider
from custodian.config import Settings
from custodian.db.metadata import Metadata
from custodian.monitor.coordinator import run_once
from custodian.monitor.service import safe_json


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=[
            "incidents",
            "run",
            "enqueue",
            "cancel",
            "show",
            "quota",
            "verify-model",
            "register-provider-quota",
            "profiles",
            "recommend",
        ],
    )
    parser.add_argument("--incident", type=UUID)
    parser.add_argument("--job", type=UUID)
    parser.add_argument("--idempotency-key", type=UUID)
    parser.add_argument(
        "--live", action="store_true", help="Explicitly authorize bounded live provider calls"
    )
    parser.add_argument("--max-requests", type=int, choices=range(1, 9))
    parser.add_argument(
        "--execution",
        choices=["production", "owner_development", "protected_demo"],
        default="production",
    )
    parser.add_argument("--provider", choices=["gemini", "grok", "groq"], default=None)
    parser.add_argument("--fallback-provider", choices=["gemini", "grok", "groq"], default=None)
    parser.add_argument(
        "--allow-fallback",
        action="store_true",
        help="Explicitly authorize at most one provider transition on eligible failures",
    )
    parser.add_argument("--credential-profile", default="default")
    parser.add_argument("--quota-snapshot", type=Path)
    args = parser.parse_args()
    overrides: dict[str, Any] = {}
    if args.live:
        overrides["provider_mode"] = "live"
    if args.max_requests:
        overrides["job_max_requests"] = args.max_requests
    if args.provider:
        overrides["default_provider"] = args.provider
    if args.allow_fallback:
        overrides["provider_fallback_enabled"] = True
        overrides["provider_fallback_provider"] = args.fallback_provider
    settings = Settings(**overrides)
    target_provider = args.provider or settings.default_provider
    fallback_enabled = bool(args.allow_fallback and args.fallback_provider)
    fallback_provider = args.fallback_provider if fallback_enabled else None
    meta = Metadata(settings)
    result: Any
    try:
        execution = Execution.resolve(
            meta,
            args.execution,
            args.credential_profile,
            provider_id=target_provider,
            fallback_enabled=fallback_enabled,
            fallback_provider=fallback_provider,
        )
        budget = Budget(settings, execution)
        if args.command == "profiles":
            result = profile_status(settings, provider_id=target_provider)
        elif args.command == "quota":
            result = budget.summary(provider_id=target_provider)
        elif args.command == "register-provider-quota":
            if not args.quota_snapshot:
                parser.error("supply --quota-snapshot with nonsecret verified provider details")
            policy = record_quota_snapshot(meta, args.quota_snapshot, args.credential_profile)
            result = {"policy_id": policy, "status": "recorded", "live_requests": 0}
        elif args.command == "incidents":
            with meta.connect() as conn:
                result = conn.execute(
                    "SELECT i.incident_id,i.state,s.component_id,s.metric_name,\n"
                    "                    "
                    "s.observed,s.baseline,s.window_start,s.window_end FROM "
                    "app.incidents i\n"
                    "                    JOIN app.signals s USING(signal_id) "
                    "ORDER BY i.opened_at DESC LIMIT 20"
                ).fetchall()
        elif args.command == "verify-model":
            selected_credential(settings, args.credential_profile, provider_id=target_provider)
            if not args.live:
                parser.error("verify-model requires --live")
            if target_provider == "grok":
                grok = GrokLiveProvider(settings, execution)
                verified = grok.verify_configured_model(settings.provider_request_timeout_sec)
                result = verified | {"quota": budget.summary(provider_id="grok")}
            elif target_provider == "groq":
                groq = GroqLiveProvider(settings, execution)
                verified = groq.verify_configured_model(settings.provider_request_timeout_sec)
                result = verified | {"quota": budget.summary(provider_id="groq")}
            else:
                request = budget.reserve(
                    None,
                    0,
                    operation="model_lookup",
                    purpose="preflight",
                    provider_id="gemini",
                    model_id=settings.gemini_model,
                )
                try:
                    provider = GeminiLiveProvider(settings, execution)
                    client, _, _ = provider._build_client(settings.provider_request_timeout_sec)
                    with client:
                        model = client.models.get(model=settings.gemini_model)
                    budget.verified(
                        request,
                        model.name,
                        list(model.supported_actions or []),
                        provider_id="gemini",
                        model_id=settings.gemini_model,
                    )
                    budget.result(request, "ok", payload={"model_name": model.name})
                    result = {
                        "verified_model": model.name,
                        "request_id": str(request),
                        "quota": budget.summary(provider_id="gemini"),
                    }
                except Exception:
                    budget.result(request, "error", error="model_verification_failed")
                    raise
        elif args.command == "recommend":
            from custodian.remediation.context import load_native_context
            from custodian.remediation.service import generate

            if not args.job or not args.live:
                parser.error("recommend requires --job and explicit --live")
            context = load_native_context(meta, args.job)
            result = asyncio.run(
                generate(
                    settings,
                    context,
                    "operator",
                    args.idempotency_key or uuid4(),
                    execution=execution,
                )
            ).model_dump(mode="json")
        elif args.command in ("run", "enqueue"):
            selected_credential(settings, args.credential_profile, provider_id=target_provider)
            if fallback_enabled and fallback_provider is not None:
                selected_credential(settings, "default", provider_id=fallback_provider)
            if not args.live:
                parser.error("investigation trigger requires --live")
            if not args.job and not args.incident:
                parser.error("supply --incident or an existing --job")
            job = args.job or meta.enqueue(
                args.incident, args.idempotency_key or uuid4(), execution=execution
            )
            if args.command == "run":
                asyncio.run(run_once(settings, job, execution=execution))
            result = meta.export(job)
        else:
            if not args.job:
                parser.error("supply --job")
            if args.command == "cancel":
                meta.cancel(args.job)
            result = meta.export(args.job)
        print(json.dumps(safe_json(result), indent=2))
        return 0
    except Exception as error:
        # No exception text, response body, key or DSN is safe by default.
        code = (
            str(error)
            if isinstance(error, ValueError) and len(str(error)) < 80
            else type(error).__name__
        )
        print(json.dumps({"status": "blocked", "error_code": code}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
