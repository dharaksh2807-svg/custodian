"""Unit tests for application initialization, health, readiness, and error envelopes."""

from __future__ import annotations

from uuid import UUID

import pytest
from custodian.api.schemas import CheckState
from custodian.config import Settings
from custodian.main import create_app
from fastapi.testclient import TestClient


@pytest.mark.unit
def test_health_endpoint_ok_and_correlation_id() -> None:
    app = create_app(Settings(app_env="test", provider_mode="mock"))
    client = TestClient(app)

    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["version"] == "0.1.0"
    assert payload["phase"] == "phase-01"
    assert "X-Request-ID" in response.headers
    UUID(response.headers["X-Request-ID"])


@pytest.mark.unit
def test_ready_reports_503_when_databases_unconfigured() -> None:
    app = create_app(
        Settings(
            app_env="test",
            provider_mode="mock",
            custodian_meta_dsn=None,
            logiflow_reader_dsn=None,
        )
    )
    client = TestClient(app)

    response = client.get("/api/v1/ready")
    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["checks"]["metadata_db"] == "unconfigured"
    assert payload["checks"]["source_db"] == "unconfigured"
    assert payload["checks"]["simulator"] == "unconfigured"
    assert payload["checks"]["source_freshness"] == "unconfigured"
    assert payload["checks"]["provider_config"] == "ok"
    assert payload["provider_mode"] == "mock"
    assert payload["daily_request_cap"] == 12


@pytest.mark.unit
def test_ready_reports_unconfigured_live_provider_key() -> None:
    app = create_app(
        Settings(
            app_env="test",
            provider_mode="live",
            gemini_api_key=None,
        )
    )
    client = TestClient(app)

    response = client.get("/api/v1/ready")
    assert response.status_code == 503
    payload = response.json()
    assert payload["checks"]["provider_config"] == "unconfigured"


@pytest.mark.parametrize("scope,http_status", [("full", 503), ("judge", 200)])
@pytest.mark.parametrize("pipeline_state", [CheckState.OK, CheckState.UNAVAILABLE])
def test_judge_readiness_survives_source_backpressure(
    monkeypatch: pytest.MonkeyPatch, scope: str, http_status: int, pipeline_state: CheckState
) -> None:
    monkeypatch.setattr("custodian.api.routes._probe_postgres", lambda *args: CheckState.OK)
    monkeypatch.setattr(
        "custodian.api.routes._probe_pipeline",
        lambda *args: (pipeline_state, pipeline_state),
    )
    app = create_app(Settings(app_env="test", sim_generation_enabled=False))
    response = TestClient(app).get(f"/api/v1/ready?scope={scope}")
    assert response.status_code == http_status
    payload = response.json()
    assert payload["scope"] == scope
    assert payload["source_generation_enabled"] is False
    assert payload["checks"]["source_freshness"] == pipeline_state


def test_judge_readiness_requires_metadata() -> None:
    app = create_app(Settings(app_env="test", custodian_meta_dsn=None))
    response = TestClient(app).get("/api/v1/ready?scope=judge")
    assert response.status_code == 503


@pytest.mark.unit
def test_not_found_uses_structured_error_envelope() -> None:
    app = create_app(Settings(app_env="test", provider_mode="mock"))
    client = TestClient(app)

    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    payload = response.json()
    assert payload["error"]["code"] == "not_found"
    assert payload["error"]["retryable"] is False
    UUID(payload["error"]["request_id"])


@pytest.mark.unit
def test_level2_route_remains_unimplemented() -> None:
    app = create_app(Settings(app_env="test", provider_mode="mock"))
    client = TestClient(app)

    response = client.get("/api/v1/remediations")
    assert response.status_code == 404
