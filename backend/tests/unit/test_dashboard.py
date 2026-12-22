"""Dashboard reads fail closed without databases and expose no mutation route."""

from custodian.config import Settings
from custodian.main import create_app
from fastapi.testclient import TestClient


def test_dashboard_unconfigured_data_is_explicitly_unavailable() -> None:
    with TestClient(
        create_app(Settings(_env_file=None, app_env="test", provider_mode="mock"))
    ) as c:
        assert c.get("/api/v1/incidents").status_code == 503
        assert c.get("/api/v1/platform").status_code == 503
        assert c.get("/api/v1/platform/history").status_code == 503
        assert c.post("/api/v1/incidents", json={}).status_code == 405
        assert c.post("/api/v1/platform/history", json={}).status_code == 405
        assert c.post("/api/v1/data-sources", json={}).status_code == 405
        assert c.get("/api/v1/incidents?limit=0").status_code == 422
        assert c.get("/api/v1/incidents?run_scope=invalid").status_code == 422
        assert c.get("/api/v1/platform/history?limit=0").status_code == 422
        assert c.get("/api/v1/platform/history?limit=121").status_code == 422


def test_data_sources_honestly_reports_unconfigured_and_unimplemented() -> None:
    with TestClient(
        create_app(Settings(_env_file=None, app_env="test", provider_mode="mock"))
    ) as c:
        response = c.get("/api/v1/data-sources")
        assert response.status_code == 200
        body = response.json()
        assert body["source"]["status"] == "unconfigured"
        assert body["source"]["read_only_enforced"] is True
        assert body["metadata"]["status"] == "unconfigured"
        assert body["runtime_policy"]["auto_investigation_enabled"] is False
        assert body["runtime_policy"]["replay_enabled"] is False
        assert len(body["tools"]) == 11
        assert all(tool["mode"] == "read_only" for tool in body["tools"])
        assert all(
            item["status"] in {"not_implemented", "disabled"}
            for item in body["unimplemented_integrations"]
        )
        assert "gemini_api_key" not in str(body).lower()
        assert "password" not in str(body).lower()
