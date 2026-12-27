"""Bounded recovery using explicit provider authority and the shared quota ledger."""

import math
import secrets

from custodian.agent.budget import Budget
from custodian.agent.credentials import selected_credential
from custodian.agent.execution import Execution
from custodian.agent.provider import ProviderError
from custodian.agent.providers import classify_error_category
from custodian.config import Settings
from custodian.db.metadata import Metadata


def retry_delay(error: ProviderError, remaining: float) -> float | None:
    """Honor server backoff when a useful response can still fit the job deadline."""
    if not error.retryable:
        return None
    delay = error.retry_after
    if delay is not None and (not math.isfinite(delay) or delay < 0):
        return None
    delay = max(1.0, delay) if delay is not None else 1.0 + secrets.randbelow(1001) / 1000
    return delay if delay + 5 < remaining else None


def fallback_execution(
    settings: Settings,
    meta: Metadata,
    execution: Execution,
    error: ProviderError,
    *,
    used: bool,
) -> Execution | None:
    # Reclassify here so a provider's retry hint cannot bypass credential/quota errors.
    if (
        used
        or not error.fallback_eligible
        or not classify_error_category(error.code, error.status_code)[2]
    ):
        return None
    if not execution.fallback_enabled or execution.fallback_provider not in {"gemini", "groq"}:
        return None
    target = execution.fallback_provider
    if not settings.is_provider_configured(target):
        return None
    try:
        resolved = Execution.resolve(meta, execution.classification, "default", provider_id=target)
        selected_credential(settings, "default", target)
    except (ValueError, ProviderError):
        return None
    capacity = Budget(settings, resolved).summary()
    if capacity["available"] < 3 or not capacity["production_policy_confirmed"]:
        return None
    if (
        target == "groq"
        and execution.classification == "production"
        and not settings.hosted_groq_qualification
    ):
        return None
    return resolved
