"""Deterministic ingestion transport and security boundary regressions."""

import copy
from contextlib import contextmanager

import pytest
from custodian.api import incident_import as module
from custodian.config import Settings
from custodian.main import create_app
from fastapi.testclient import TestClient

TOKEN = "synthetic-import-capability-1234567890"


@pytest.fixture
def client(monkeypatch):
    class Meta:
        def __init__(self, settings):
            pass

        @contextmanager
        def runner_lock(self):
            yield True

    monkeypatch.setattr(module, "Metadata", Meta)
    monkeypatch.setattr(module, "persist", lambda value, settings: value)
    with TestClient(
        create_app(Settings(_env_file=None, app_env="test", portable_import_token=TOKEN))
    ) as c:
        yield c


def post(client, value, token=TOKEN):
    return client.post("/api/v1/import/investigate", json=value, headers={"X-Import-Token": token})


def test_transport_success_abstention_auth_and_masking(client):
    value = client.get("/api/v1/import/sample/warehouse-quorum").json()
    assert post(client, value, "wrong").status_code == 403
    response = post(client, value)
    assert response.status_code == 200
    report = response.json()
    assert report["outcome"] == "diagnosed"
    assert report["usage"]["provider_requests"] == 0
    assert "synthetic-private-release-value" not in response.text
    assert (
        post(client, client.get("/api/v1/import/sample/unfamiliar-cache").json()).json()["outcome"]
        == "inconclusive"
    )
    assert (
        client.post(
            "/api/v1/import/investigate", content="{", headers={"X-Import-Token": TOKEN}
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/v1/import/investigate",
            content="x" * (module.MAX_REQUEST + 1),
            headers={"X-Import-Token": TOKEN},
        ).status_code
        == 413
    )


@pytest.mark.parametrize("defect", ["missing", "traversal", "digest", "depth", "oversize"])
def test_import_rejects_unsafe_inputs(client, defect):
    value = copy.deepcopy(client.get("/api/v1/import/sample/warehouse-quorum").json())
    if defect == "missing":
        value["files"].pop("telemetry.json")
    elif defect == "traversal":
        value["files"]["../telemetry.json"] = value["files"].pop("telemetry.json")
        value["manifest"]["files"][0]["path"] = "../telemetry.json"
    elif defect == "digest":
        value["files"]["telemetry.json"] = "{}"
    elif defect == "depth":
        value["files"]["telemetry.json"] = "[" * 40 + "0" + "]" * 40
    else:
        value["files"]["telemetry.json"] = "x" * 65537
    assert post(client, value).status_code == 422


def test_cross_origin_and_busy_execution_are_rejected(client):
    value = client.get("/api/v1/import/sample/warehouse-quorum").json()
    assert (
        client.post(
            "/api/v1/import/investigate",
            json=value,
            headers={"X-Import-Token": TOKEN, "Origin": "https://untrusted.invalid"},
        ).status_code
        == 403
    )
    with module.SLOT:
        assert post(client, value).status_code == 409


@pytest.mark.parametrize("defect", ["control", "contradiction"])
def test_imported_incomplete_or_conflicting_telemetry_abstains(client, defect):
    import hashlib
    import json

    value = client.get("/api/v1/import/sample/warehouse-quorum").json()
    telemetry = json.loads(value["files"]["telemetry.json"])
    if defect == "control":
        telemetry["executions"].pop()
    else:
        telemetry["checks"][2].update(observed=False, failed=43)
    text = json.dumps(telemetry)
    value["files"]["telemetry.json"] = text
    value["manifest"]["files"][0]["sha256"] = hashlib.sha256(text.encode()).hexdigest()
    response = post(client, value)
    assert response.status_code == 200
    assert response.json()["outcome"] == "inconclusive"
