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
        assert c.post("/api/v1/incidents", json={}).status_code == 405
        assert c.get("/api/v1/incidents?limit=0").status_code == 422
