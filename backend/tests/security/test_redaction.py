"""Security tests for credential redaction in logs and error messages."""

from __future__ import annotations

import pytest
from custodian.logging_utils import redact_text


@pytest.mark.security
def test_redact_dsn_password() -> None:
    raw = "Connecting to postgresql://custodian_reader:SuperSecretPass123@db:5432/logiflow"
    sanitized = redact_text(raw)
    assert "SuperSecretPass123" not in sanitized
    assert "[REDACTED]" in sanitized


@pytest.mark.security
def test_redact_api_keys_and_tokens() -> None:
    raw = (
        "api_key=AIzaSyDummyFakeKeyForTesting1234567890abcd "
        "token=ghp_DummyTokenForTesting1234567890123456"
    )
    sanitized = redact_text(raw)
    assert "AIzaSyDummyFakeKeyForTesting" not in sanitized
    assert "ghp_DummyTokenForTesting" not in sanitized
    assert "[REDACTED]" in sanitized
