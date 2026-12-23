"""Offline transport fixtures for bounded verification. No genuine requests."""

import json
from contextlib import contextmanager
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from custodian.agent import capacity_probe as probe
from custodian.config import Settings
from pydantic import SecretStr


@pytest.mark.parametrize(
    "status,code", [(429, "rate_limited"), (503, "service_unavailable"), (401, "auth_error")]
)
def test_probe_accounts_failure_once_and_preserves_retry_headers(monkeypatch, status, code):
    events = []
    request_id = uuid4()

    class Meta:
        @contextmanager
        def connect(self):
            yield self

        def execute(self, *args):
            return self

        def fetchone(self):
            return {"free_tier_confirmed": True}

    class Budget:
        def __init__(self, *args):
            pass

        def reserve(self, *args, **kwargs):
            assert kwargs["owner_verification"] is True
            events.append("reserved")
            return request_id

        def result(self, request, result, **kwargs):
            assert request == request_id
            events.append((result, kwargs))

    def respond(request):
        assert events == ["reserved"]
        events.append("dispatched")
        return httpx.Response(
            status, json={"error": {"message": "Unavailable"}}, headers={"retry-after": "30"}
        )

    client = httpx.Client
    monkeypatch.setattr(probe, "Metadata", lambda settings: Meta())
    monkeypatch.setattr(probe, "Budget", Budget)
    monkeypatch.setattr(
        probe.Execution, "resolve", lambda *a, **k: SimpleNamespace(provider_scope="groq-org/test")
    )
    monkeypatch.setattr(
        probe.httpx,
        "Client",
        lambda **kwargs: client(transport=httpx.MockTransport(respond), **kwargs),
    )
    settings = Settings(
        _env_file=None, provider_mode="live", groq_api_key=SecretStr("offline-placeholder")
    )
    result = probe.verify_capacity(settings)
    assert result["status"] == "unavailable"
    assert result["code"] == code
    assert result["headers"]["retry-after"] == "30"
    assert len(events) == 3
    assert events[-1][0] == "error"
    assert "offline-placeholder" not in json.dumps(result)


@pytest.mark.parametrize("verify", [probe.verify_capacity, probe.verify_gemini_capacity])
def test_verification_requires_explicit_live_mode(verify):
    with pytest.raises(ValueError, match="live_verification_required"):
        verify(Settings(_env_file=None, provider_mode="mock"))
