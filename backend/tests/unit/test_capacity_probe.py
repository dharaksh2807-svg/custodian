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


@pytest.mark.parametrize(
    "probes,daily_cap,expected_calls", [(2, 12, 1), (3, 12, 0), (3, 17, 1), (4, 17, 0)]
)
def test_runtime_refresh_reuses_model_and_retains_bounded_verification(
    monkeypatch, probes, daily_cap, expected_calls
):
    events = []

    class Meta:
        @contextmanager
        def connect(self):
            yield self

        def execute(self, query, *args):
            self.query = query
            return self

        def fetchone(self):
            if "free_tier_confirmed" in self.query:
                return {"free_tier_confirmed": True}
            if "model_verifications" in self.query:
                return {"verified": True}
            return {"n": probes}

    class Budget:
        def __init__(self, *args):
            pass

        def summary(self):
            return {"machine_verification_current": False, "reserve": 3}

        def reserve(self, *args, **kwargs):
            events.append("reserved")
            return uuid4()

        def result(self, request, status, **kwargs):
            assert status == "ok"
            events.append("accounted")

    def respond(request):
        assert events == ["reserved"]
        events.append("dispatched")
        return httpx.Response(200, json={"usageMetadata": {"totalTokenCount": 40}})

    client = httpx.Client
    monkeypatch.setattr(probe, "Metadata", lambda settings: Meta())
    monkeypatch.setattr(probe, "Budget", Budget)
    monkeypatch.setattr(
        probe.Execution, "resolve", lambda *args: SimpleNamespace(provider_scope="test")
    )
    monkeypatch.setattr(
        probe.httpx,
        "Client",
        lambda **kwargs: client(transport=httpx.MockTransport(respond), **kwargs),
    )
    result = probe.verify_gemini_capacity(
        Settings(
            _env_file=None,
            provider_mode="live",
            gemini_daily_cap=daily_cap,
            gemini_api_key=SecretStr("offline-value"),
        )
    )
    assert events.count("dispatched") == expected_calls
    if expected_calls:
        assert result["remote_remaining_known"] is False
        assert events[-1] == "accounted"
    else:
        assert result["status"] == "verification_budget_exhausted"


def test_groq_capacity_probe_verifies_expired_model_first_with_owner_verification(monkeypatch):
    events = []
    request_id = uuid4()

    class Meta:
        @contextmanager
        def connect(self):
            yield self

        def execute(self, query, *args):
            self.query = query
            return self

        def fetchone(self):
            if "free_tier_confirmed" in self.query:
                return {"free_tier_confirmed": True}
            if "model_verifications" in self.query:
                return None
            return None

    class Budget:
        def __init__(self, *args):
            pass

        def summary(self, **_kwargs):
            return {"capacity_snapshot_current": False}

        def reserve(self, *args, **kwargs):
            events.append(
                ("reserve", kwargs.get("operation", "generate"), kwargs.get("owner_verification"))
            )
            return request_id

        def verified(self, request, name, actions, **_kwargs):
            events.append(("verified", name))

        def result(self, request, status, **_kwargs):
            events.append(("result", status))

    def respond(request):
        if request.url.path.endswith("/models"):
            events.append(("http", "models"))
            return httpx.Response(200, json={"data": [{"id": "openai/gpt-oss-120b"}]})
        events.append(("http", "chat"))
        return httpx.Response(429, json={"error": {"message": "Rate limit"}})

    client = httpx.Client
    monkeypatch.setattr(probe, "Metadata", lambda settings: Meta())
    monkeypatch.setattr("custodian.db.metadata.Metadata", lambda settings: Meta())
    monkeypatch.setattr(probe, "Budget", Budget)
    monkeypatch.setattr("custodian.agent.budget.Budget", Budget)
    monkeypatch.setattr(
        probe.Execution,
        "resolve",
        lambda *a, **k: SimpleNamespace(
            classification="owner_development",
            credential_profile="default",
            provider_scope="groq-org/test",
            provider_id="groq",
            authorize=lambda _meta: None,
        ),
    )
    monkeypatch.setattr(
        probe.httpx,
        "Client",
        lambda **kwargs: client(**(kwargs | {"transport": httpx.MockTransport(respond)})),
    )
    settings = Settings(
        _env_file=None, provider_mode="live", groq_api_key=SecretStr("offline-placeholder")
    )
    result = probe.verify_capacity(settings)
    assert result["status"] == "unavailable"
    assert events == [
        ("reserve", "model_lookup", True),
        ("http", "models"),
        ("verified", "groq/openai/gpt-oss-120b"),
        ("result", "ok"),
        ("reserve", "generate", True),
        ("http", "chat"),
        ("result", "error"),
    ]
