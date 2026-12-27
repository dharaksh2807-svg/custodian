"""Unit tests for typed configuration and provider budget invariants."""

from __future__ import annotations

import pytest
from custodian.config import Settings
from pydantic import SecretStr, ValidationError


@pytest.mark.unit
def test_default_safety_budgets_match_owner_amended_blueprint() -> None:
    settings = Settings(app_env="test")
    assert settings.job_max_requests == 8
    assert settings.job_max_tools == 12
    assert settings.job_timeout_sec == 300
    assert settings.provider_request_timeout_sec == 60
    assert settings.job_max_concurrent == 1
    assert settings.job_max_queue == 3
    assert settings.max_context_tokens == 24000
    assert settings.max_output_tokens == 2000
    assert settings.gemini_daily_cap == 12
    assert settings.replay_enabled is False


@pytest.mark.parametrize("daily_cap", [13, 17, 30])
def test_owner_approved_production_daily_allowance_preserves_other_limits(daily_cap: int) -> None:
    settings = Settings(_env_file=None, gemini_daily_cap=daily_cap)
    assert settings.gemini_daily_cap == daily_cap
    assert settings.gemini_demo_reserve == 3
    assert settings.gemini_rpm_cap == 5 and settings.gemini_tpm_cap == 50000
    assert settings.job_max_requests == 8 and settings.job_max_tools == 12


@pytest.mark.unit
def test_demo_env_rejects_mock_provider() -> None:
    with pytest.raises(ValidationError):
        Settings(app_env="demo", provider_mode="mock")


@pytest.mark.unit
def test_request_timeout_cannot_exceed_job_timeout() -> None:
    with pytest.raises(ValidationError):
        Settings(app_env="test", job_timeout_sec=15, provider_request_timeout_sec=20.0)


@pytest.mark.parametrize("values", [{"job_timeout_sec": 301}, {"provider_request_timeout_sec": 61}])
def test_owner_deadline_policy_bounds(values: dict) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **values)


def test_sprint_hosted_opt_in_is_bounded_and_keeps_default_disabled():
    settings = Settings(_env_file=None, hosted_groq_operation_limit=16)
    assert settings.hosted_groq_qualification is False
    assert settings.groq_demo_reserve == 3
    with pytest.raises(ValidationError):
        Settings(_env_file=None, hosted_groq_operation_limit=17)


@pytest.mark.unit
def test_wildcard_cors_rejected() -> None:
    settings = Settings(app_env="test", cors_origins="*")
    with pytest.raises(ValueError, match="Wildcard CORS"):
        _ = settings.cors_origin_list


@pytest.mark.unit
def test_placeholder_api_key_treated_as_unconfigured() -> None:
    settings = Settings(
        app_env="test",
        provider_mode="live",
        gemini_api_key=SecretStr("replace_with_your_gemini_api_key"),
    )
    assert settings.provider_configured is False


@pytest.mark.unit
def test_config_hash_is_deterministic() -> None:
    s1 = Settings(app_env="test", provider_mode="mock")
    s2 = Settings(app_env="test", provider_mode="mock")
    assert s1.config_hash() == s2.config_hash()
    assert len(s1.config_hash()) == 64


def test_synthesis_budget_is_separate_and_bounded():
    settings = Settings(_env_file=None)
    assert settings.max_output_tokens == 2000
    assert settings.synthesis_max_output_tokens == 4096
    with pytest.raises(ValidationError):
        Settings(_env_file=None, synthesis_max_output_tokens=4097)
    assert (
        settings.config_hash()
        != Settings(_env_file=None, synthesis_max_output_tokens=2000).config_hash()
    )
