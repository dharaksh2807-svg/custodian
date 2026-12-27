"""Controlled resilience checks. No external provider requests."""

import pytest
from custodian.agent.provider import ProviderError


def test_retry_after_uses_remaining_deadline_instead_of_three_second_cutoff():
    from custodian.agent.recovery import retry_delay

    error = ProviderError("service_unavailable", "HTTP 503", status_code=503, retry_after=8)
    assert retry_delay(error, 60) == 8
    assert retry_delay(error, 10) is None


@pytest.mark.parametrize("delay", [float("inf"), float("nan"), -1])
def test_invalid_retry_headers_cannot_create_unbounded_wait(delay):
    from custodian.agent.recovery import retry_delay

    error = ProviderError("service_unavailable", "HTTP 503", status_code=503, retry_after=delay)
    assert retry_delay(error, 60) is None


@pytest.mark.parametrize("status", [400, 401, 403, 429])
def test_failure_cannot_escalate_credentials_or_bypass_provider_limit(status):
    from custodian.agent.recovery import fallback_execution

    error = ProviderError(
        "http_error",
        "controlled failure",
        status_code=status,
        retryable=True,
        fallback_eligible=True,
    )
    assert fallback_execution(None, None, None, error, used=False) is None


@pytest.mark.parametrize(
    "available,confirmed,transition_used,accepted",
    [
        (3, True, False, True),
        (2, True, False, False),
        (3, False, False, False),
        (3, True, True, False),
    ],
)
def test_configured_fallback_requires_current_authority_and_admission(
    monkeypatch, available, confirmed, transition_used, accepted
):
    from types import SimpleNamespace

    from custodian.agent.execution import Execution
    from custodian.agent.recovery import fallback_execution
    from custodian.config import Settings
    from pydantic import SecretStr

    settings = Settings(
        _env_file=None,
        groq_api_key=SecretStr("test-placeholder"),
        groq_org_id="org-test",
        provider_fallback_enabled=True,
        provider_fallback_provider="groq",
    )
    execution = Execution(
        classification="owner_development", fallback_enabled=True, fallback_provider="groq"
    )
    target = Execution(classification="owner_development", provider_id="groq")
    resolved = []

    def resolve(meta, classification, profile, **kwargs):
        resolved.append((classification, profile, kwargs["provider_id"]))
        return target

    monkeypatch.setattr("custodian.agent.recovery.Execution.resolve", resolve)
    monkeypatch.setattr(
        "custodian.agent.recovery.Budget",
        lambda *a: SimpleNamespace(
            summary=lambda: dict(available=available, production_policy_confirmed=confirmed)
        ),
    )
    result = fallback_execution(
        settings,
        None,
        execution,
        ProviderError("service_unavailable", "CONTROLLED 503", status_code=503),
        used=transition_used,
    )
    assert (result is target) is accepted
    if not transition_used:
        assert resolved == [("owner_development", "default", "groq")]
