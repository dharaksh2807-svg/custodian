"""Deterministic profile accounting over disposable PostgreSQL. No external API."""

import json
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from custodian.agent.budget import Budget, BudgetStop
from custodian.agent.credentials import profile_status
from custodian.agent.execution import Execution, OwnerDenied
from custodian.agent.provider import GeminiLiveProvider
from custodian.config import Settings
from custodian.db.metadata import Metadata
from custodian.monitor.coordinator import run_once
from test_phase04 import prepared as prepared
from test_platform import migrated as migrated
from test_platform import sim as sim
from test_quota_separation import quota_case as quota_case
from test_quota_separation import snapshot


def configured(settings: Settings) -> Settings:
    return Settings(
        **(
            settings.model_dump()
            | {
                "gemini_api_key": "dummy-default",
                "gemini_credential_profiles": [
                    {"name": name, "api_key": "dummy-" + name, "authorized": True}
                    for name in ["teammate_1", "teammate_2", "alternative_1", "alternative_2"]
                ],
            }
        )
    )


def test_shared_and_independent_profiles_and_safe_status(quota_case: Any, tmp_path: Path) -> None:
    original, _, meta = quota_case
    settings = configured(original)
    snapshot(meta, tmp_path / "a.json", "teammate_1", rpm=1)
    snapshot(meta, tmp_path / "b.json", "teammate_2", rpm=1)
    snapshot(meta, tmp_path / "c.json", "alternative_1", project_number="987654321", rpm=1)
    one = Execution.resolve(meta, "owner_development", "teammate_1")
    two = Execution.resolve(meta, "owner_development", "teammate_2")
    independent = Execution.resolve(meta, "owner_development", "alternative_1")
    Budget(settings, one).reserve(None, 0, operation="model_lookup", purpose="preflight")
    with pytest.raises(BudgetStop, match="rpm_budget"):
        Budget(settings, two).reserve(None, 0, operation="model_lookup", purpose="preflight")
    Budget(settings, independent).reserve(None, 0, operation="model_lookup", purpose="preflight")
    before = Budget(settings).summary()["spent"]
    status = profile_status(settings)
    assert Budget(settings).summary()["spent"] == before
    assert "dummy-" not in json.dumps(status)
    assert {"default", "teammate_1", "teammate_2", "alternative_1", "alternative_2"} <= {
        p["name"] for p in status
    }
    assert next(p for p in status if p["name"] == "alternative_2")["status"] == "unverified"
    assert GeminiLiveProvider(settings, one)._api_key == "dummy-teammate_1"


def test_owner_profiles_cannot_be_selected_by_other_uid(quota_case: Any, monkeypatch: Any) -> None:
    import os

    settings, _, meta = quota_case
    settings = configured(settings)
    uid = os.geteuid()
    monkeypatch.setattr("custodian.agent.execution.os.geteuid", lambda: uid + 1)
    for name in ["teammate_1", "teammate_2", "alternative_1", "alternative_2"]:
        with pytest.raises(OwnerDenied):
            Execution.resolve(meta, "production", name)
    with pytest.raises(OwnerDenied):
        profile_status(settings)


async def test_queued_key_change_is_interrupted_without_dispatch(quota_case: Any) -> None:
    original, incident, _ = quota_case
    settings = configured(original)
    meta = Metadata(settings)
    execution = Execution.resolve(meta, "owner_development", "teammate_1")
    job = meta.enqueue(incident, uuid4(), execution=execution)
    changed = Settings(
        **(
            settings.model_dump()
            | {
                "gemini_credential_profiles": [
                    {"name": "teammate_1", "api_key": "dummy-changed", "authorized": True}
                ]
            }
        )
    )
    assert not await run_once(changed, job, execution=execution)
    report = meta.export(job)
    assert report["investigation"]["termination_code"] == "credential_configuration_changed"
    assert report["investigation"]["request_count"] == 0
    assert "credential_revision" not in report["investigation"]
    assert "dummy-" not in json.dumps(report)
