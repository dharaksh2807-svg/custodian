"""Unit tests for provider interface, deterministic mock provider, and error handling."""

from __future__ import annotations

import pytest
from custodian.agent.provider import (
    MockProvider,
    ProviderError,
    build_provider,
    execute_smoke_tool,
)
from custodian.config import Settings


@pytest.mark.unit
def test_mock_provider_smoke_round_trip() -> None:
    provider = build_provider(Settings(app_env="test", provider_mode="mock"))
    result = provider.run_smoke_function_call(
        metric_name="synthetic_health_ping",
        timeout_sec=10.0,
    )
    assert result.provider_mode == "mock"
    assert result.function_called == "get_smoke_test_metric"
    assert result.structured_response.metric_name == "synthetic_health_ping"
    assert result.structured_response.observed_value == 42.0
    assert result.structured_response.status == "ok"


@pytest.mark.unit
def test_invalid_tool_name_rejected() -> None:
    provider = MockProvider(simulate_invalid_tool=True)
    with pytest.raises(ProviderError) as exc_info:
        provider.run_smoke_function_call(
            metric_name="synthetic_health_ping",
            timeout_sec=10.0,
        )
    assert exc_info.value.code == "invalid_tool_name"
    assert exc_info.value.retryable is False


@pytest.mark.unit
def test_invalid_tool_args_rejected() -> None:
    provider = MockProvider(simulate_invalid_args=True)
    with pytest.raises(ProviderError) as exc_info:
        provider.run_smoke_function_call(
            metric_name="synthetic_health_ping",
            timeout_sec=10.0,
        )
    assert exc_info.value.code == "invalid_tool_args"
    assert exc_info.value.retryable is False


@pytest.mark.unit
def test_timeout_error_classification() -> None:
    provider = MockProvider(simulate_timeout=True)
    with pytest.raises(ProviderError) as exc_info:
        provider.run_smoke_function_call(
            metric_name="synthetic_health_ping",
            timeout_sec=10.0,
        )
    assert exc_info.value.code == "timeout"
    assert exc_info.value.retryable is True


@pytest.mark.unit
def test_transient_and_permanent_errors() -> None:
    transient = MockProvider(simulate_transient_error=True)
    with pytest.raises(ProviderError) as t_exc:
        transient.run_smoke_function_call(
            metric_name="synthetic_health_ping",
            timeout_sec=10.0,
        )
    assert t_exc.value.retryable is True
    assert t_exc.value.status_code == 429

    permanent = MockProvider(simulate_permanent_error=True)
    with pytest.raises(ProviderError) as p_exc:
        permanent.run_smoke_function_call(
            metric_name="synthetic_health_ping",
            timeout_sec=10.0,
        )
    assert p_exc.value.retryable is False
    assert p_exc.value.status_code == 401


@pytest.mark.unit
def test_execute_smoke_tool_rejects_arbitrary_sql() -> None:
    with pytest.raises(ProviderError) as exc_info:
        execute_smoke_tool("run_sql", {"query": "SELECT 1"})
    assert exc_info.value.code == "invalid_tool_name"


def test_investigation_gathering_uses_bounded_minimal_thinking():
    from custodian.agent.provider import investigation_config

    gathering = investigation_config("Read-only evidence", final=False, output_tokens=2000)
    synthesis = investigation_config("Read-only evidence", final=True, output_tokens=4096)
    assert gathering.thinking_config.thinking_level.value == "MINIMAL"
    assert synthesis.thinking_config.thinking_level.value == "MINIMAL"
    assert gathering.thinking_config.include_thoughts is False
    assert synthesis.thinking_config.include_thoughts is False
    assert gathering.max_output_tokens == 2000
    assert synthesis.max_output_tokens == 4096
    assert gathering.tools and synthesis.tools is None
