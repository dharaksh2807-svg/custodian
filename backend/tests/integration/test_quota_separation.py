"""Offline quota reservations in throwaway PostgreSQL. No live provider requests."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from custodian.agent.budget import Budget, BudgetStop
from custodian.agent.execution import Execution, OwnerDenied, record_quota_snapshot
from custodian.agent.provider import GeminiLiveProvider
from custodian.config import Settings
from custodian.db.metadata import Metadata
from pydantic import SecretStr
from test_phase04 import prepared as prepared
from test_platform import dsn
from test_platform import migrated as migrated
from test_platform import sim as sim

pytestmark = pytest.mark.integration


@pytest.fixture
def quota_case(prepared: Any) -> Any:
    settings, incident = prepared
    settings = Settings(**(settings.model_dump() | {"provider_mode": "live"}))
    with psycopg.connect(dsn(database="custodian"), autocommit=True) as admin:
        admin.execute("TRUNCATE app.provider_quota_policies CASCADE")
        admin.execute("TRUNCATE app.local_owner")
        admin.execute("INSERT INTO app.local_owner(owner_uid) VALUES(%s)", (os.geteuid(),))
    yield settings, incident, Metadata(settings)
    with psycopg.connect(dsn(database="custodian"), autocommit=True) as admin:
        admin.execute("TRUNCATE app.provider_quota_policies CASCADE")
        admin.execute("TRUNCATE app.local_owner")


def snapshot(meta: Metadata, path: Path, profile: str = "default", **overrides: Any) -> None:
    fixture = {
        "project_number": "123456789",
        "model_id": "gemini-helium",
        "rpm": 5,
        "tpm": 50000,
        "rpd": 100,
        "observed_daily_used": 0,
        "observed_at": datetime.now(UTC).isoformat(),
        "free_tier_confirmed": True,
        "metadata_counts_toward_quota": True,
        "evidence_reference": "DETERMINISTIC MOCK QUOTA FIXTURE, no provider verification",
    } | overrides
    path.write_text(json.dumps(fixture))
    record_quota_snapshot(meta, path, profile)


def history(meta: Metadata, count: int, execution: Execution | None = None) -> None:
    execution = execution or Execution()
    with meta.connect() as conn:
        for _ in range(count):
            conn.execute(
                """INSERT INTO app.provider_requests
                (request_id,model_id,operation,input_reserved,output_reserved,purpose,
                provider_mode,execution_class,credential_profile,provider_scope,requested_at)
                VALUES(%s,'gemini-helium','historical',0,0,'historical','live',%s,%s,%s,
                clock_timestamp()-interval '2 minutes')""",
                (
                    uuid4(),
                    execution.classification,
                    execution.credential_profile,
                    execution.provider_scope,
                ),
            )


@pytest.mark.parametrize(
    "quota_overrides,expected_stages",
    [
        ({}, [False] * 6 + [True]),
        ({"tpm": 30000}, [False] * 6 + [True]),
        ({"rpd": 20, "observed_daily_used": 13}, [False, True]),
    ],
)
async def test_synthesis_retains_real_rate_token_and_daily_capacity(
    quota_case: Any, tmp_path: Path, quota_overrides: dict, expected_stages: list[bool]
) -> None:
    from custodian.monitor.coordinator import run_once
    from test_phase04 import Scripted

    settings, incident, meta = quota_case
    snapshot(meta, tmp_path / "quota.json", **quota_overrides)
    owner = Execution.resolve(meta, "owner_development")
    budget = Budget(settings, owner)
    verification = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(verification, "models/gemini-helium", ["generateContent"])
    budget.result(verification, "ok")
    provider = Scripted(names=["compare_counts"], rounds=5)
    provider.mode = "live"  # Deterministic transport, real durable live-budget accounting only.
    job = meta.enqueue(incident, uuid4(), execution=owner)
    await run_once(settings, job, provider, execution=owner)
    assert meta.status(job)["state"] == "draft_complete"
    assert meta.status(job)["request_limit"] == 8
    assert [request["final"] for request in provider.requests] == expected_stages
    result = meta.export(job)
    if "observed_daily_used" not in quota_overrides:
        # Rolling limits wait and reopen. They do not assert evidence readiness.
        assert any(e["event_type"] == "provider_capacity_wait" for e in result["trace"])
        assert result["investigation"]["request_count"] == 7
    else:
        assert result["investigation"]["request_count"] == 2
    assert budget.summary()["reserve"] == 3
    assert budget.summary()["production_spent"] == 0


def test_production_boundary_and_owner_exemption_are_independent(
    quota_case: Any, tmp_path: Path
) -> None:
    settings, _, meta = quota_case
    history(meta, 9)
    snapshot(meta, tmp_path / "quota.json")
    production = Budget(settings)
    assert production.summary()["daily_cap"] == 12
    assert production.summary()["production_available"] == 0
    with pytest.raises(BudgetStop, match="daily_quota_reserve"):
        production.reserve(None, 0, operation="model_lookup", purpose="preflight")
    owner = Execution.resolve(meta, "owner_development")
    request = Budget(settings, owner).reserve(
        None, 0, operation="model_lookup", purpose="preflight"
    )
    restarted = Budget(settings, Execution.resolve(Metadata(settings), "owner_development"))
    assert restarted.summary()["production_spent"] == 9
    assert restarted.summary()["provider_daily_used"] == 10
    with meta.connect() as conn:
        row = conn.execute(
            "SELECT * FROM app.provider_requests WHERE request_id=%s", (request,)
        ).fetchone()
        assert row["execution_class"] == "owner_development"
        assert row["provider_scope"] == "google-project/123456789"


def test_owner_has_no_application_daily_count_limit(quota_case: Any, tmp_path: Path) -> None:
    settings, _, meta = quota_case
    snapshot(meta, tmp_path / "quota.json")
    owner = Execution.resolve(meta, "owner_development")
    history(meta, 20, owner)
    assert Budget(settings, owner).summary()["production_spent"] == 0
    assert Budget(settings, owner).reserve(None, 0, operation="model_lookup", purpose="preflight")
    assert Budget(settings, owner).summary()["provider_daily_used"] == 21


def test_unknown_provider_capacity_still_fails_closed(quota_case: Any) -> None:
    settings, _, meta = quota_case
    owner = Execution.resolve(meta, "owner_development")
    with pytest.raises(BudgetStop, match="provider_capacity_unverified"):
        Budget(settings, owner).reserve(None, 0, operation="model_lookup", purpose="preflight")
    assert Budget(settings).summary()["provider_daily_cap"] == 12
    assert Budget(settings).summary()["spent"] == 0


def test_demo_reserve_is_shared_and_protected(quota_case: Any, tmp_path: Path) -> None:
    settings, _, meta = quota_case
    snapshot(meta, tmp_path / "quota.json", observed_daily_used=97)
    owner = Execution.resolve(meta, "owner_development")
    demo = Execution.resolve(meta, "protected_demo")
    with pytest.raises(BudgetStop, match="provider_daily_reserve"):
        Budget(settings, owner).reserve(None, 0, operation="model_lookup", purpose="preflight")
    for _ in range(3):
        Budget(settings, demo).reserve(None, 0, operation="model_lookup", purpose="smoke")
    with pytest.raises(BudgetStop, match="provider_daily_reserve"):
        Budget(settings, demo).reserve(None, 0, operation="model_lookup", purpose="smoke")
    assert Budget(settings).summary()["reserve"] == 0
    assert Budget(settings).summary()["production_spent"] == 0


def test_shared_project_aliases_cannot_bypass_provider_rpm(quota_case: Any, tmp_path: Path) -> None:
    settings, _, meta = quota_case
    snapshot(meta, tmp_path / "default.json", rpm=1)
    snapshot(meta, tmp_path / "alternative.json", "alternative", rpm=1)
    owner = Execution.resolve(meta, "owner_development")
    alternative = Execution.resolve(meta, "owner_development", "alternative")
    assert owner.provider_scope == alternative.provider_scope
    Budget(settings, owner).reserve(None, 0, operation="model_lookup", purpose="preflight")
    for execution in [Execution.resolve(meta), owner, alternative]:
        with pytest.raises(BudgetStop, match="rpm_budget"):
            Budget(settings, execution).reserve(
                None, 0, operation="model_lookup", purpose="preflight"
            )


def test_shared_project_rpd_and_unbound_keys_cannot_bypass_history(
    quota_case: Any, tmp_path: Path
) -> None:
    settings, _, meta = quota_case
    snapshot(meta, tmp_path / "quota.json", rpd=13, observed_daily_used=10)
    alternative = Execution.resolve(meta, "owner_development", "alternative")
    assert alternative.provider_scope == "legacy-unverified"
    with pytest.raises(BudgetStop, match="provider_capacity_unverified"):
        Budget(settings, alternative).reserve(
            None, 0, operation="model_lookup", purpose="preflight"
        )
    snapshot(meta, tmp_path / "alternative.json", "alternative", rpd=13, observed_daily_used=10)
    alternative = Execution.resolve(meta, "owner_development", "alternative")
    with pytest.raises(BudgetStop, match="provider_daily_reserve"):
        Budget(settings, alternative).reserve(
            None, 0, operation="model_lookup", purpose="preflight"
        )


def test_unauthorized_uid_cannot_activate_owner_or_demo(
    quota_case: Any, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    settings, _, meta = quota_case
    uid = os.geteuid()
    monkeypatch.setattr("custodian.agent.execution.os.geteuid", lambda: uid + 10000)
    for classification, profile in [
        ("owner_development", "default"),
        ("protected_demo", "default"),
        ("production", "alternative"),
    ]:
        with pytest.raises(OwnerDenied, match="local_owner_required"):
            Execution.resolve(meta, classification, profile)
    with pytest.raises(OwnerDenied):
        snapshot(meta, tmp_path / "quota.json")
    assert Budget(settings).summary()["spent"] == 0
    with meta.connect() as conn, pytest.raises(psycopg.errors.InsufficientPrivilege):
        conn.execute("UPDATE app.local_owner SET owner_uid=%s", (uid + 10000,))


def test_worker_and_request_classification_cannot_be_changed(
    quota_case: Any, tmp_path: Path
) -> None:
    settings, incident, meta = quota_case
    snapshot(meta, tmp_path / "quota.json")
    owner = Execution.resolve(meta, "owner_development")
    job = meta.enqueue(incident, uuid4(), execution=owner)
    assert meta.claim(job) is None
    with meta.runner_lock() as locked:
        assert locked
        assert meta.claim(job, execution=owner)
        with pytest.raises(BudgetStop, match="execution_scope_mismatch"):
            Budget(settings).reserve(job, 0, operation="model_lookup", purpose="preflight")
        request = Budget(settings, owner).reserve(
            job, 0, operation="model_lookup", purpose="preflight"
        )
        with (
            meta.connect() as conn,
            pytest.raises(psycopg.errors.RaiseException, match="immutable"),
        ):
            conn.execute(
                "UPDATE app.investigations SET execution_class='production' "
                "WHERE investigation_id=%s",
                (job,),
            )
        with meta.connect() as conn, pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute(
                "UPDATE app.provider_requests SET execution_class='production' WHERE request_id=%s",
                (request,),
            )
        meta.finish(job, "interrupted", "offline_fixture_complete")


def test_model_metadata_and_generation_accounting_rules(quota_case: Any, tmp_path: Path) -> None:
    settings, _, meta = quota_case
    snapshot(meta, tmp_path / "quota.json", metadata_counts_toward_quota=False)
    owner = Execution.resolve(meta, "owner_development")
    Budget(settings, owner).reserve(None, 0, operation="model_lookup", purpose="preflight")
    summary = Budget(settings, owner).summary()
    assert summary["spent"] == summary["model_lookups"] == 1
    assert summary["generation_requests"] == summary["provider_daily_used"] == 0
    assert summary["production_spent"] == 0


def test_history_survives_credential_and_project_changes(quota_case: Any, tmp_path: Path) -> None:
    settings, _, meta = quota_case
    history(meta, 2)
    with meta.connect() as conn:
        before = conn.execute("SELECT * FROM app.provider_requests ORDER BY request_id").fetchall()
    snapshot(meta, tmp_path / "default.json")
    snapshot(meta, tmp_path / "alternative.json", "alternative", project_number="987654321")
    assert (
        Execution.resolve(meta).provider_scope
        != Execution.resolve(meta, "owner_development", "alternative").provider_scope
    )
    with Metadata(settings).connect() as conn:
        assert (
            conn.execute("SELECT * FROM app.provider_requests ORDER BY request_id").fetchall()
            == before
        )
    assert (
        Budget(settings, Execution.resolve(meta, "owner_development", "alternative")).summary()[
            "provider_daily_used"
        ]
        == 2
    )
    assert Budget(settings).summary()["production_spent"] == 2


def test_alternative_key_is_explicit_and_never_changes_default(quota_case: Any) -> None:
    settings, _, meta = quota_case
    settings = Settings(
        **(
            settings.model_dump()
            | {
                "gemini_api_key": SecretStr("test-default-placeholder"),
                "gemini_alternative_api_key": SecretStr("test-alternative-placeholder"),
            }
        )
    )
    assert GeminiLiveProvider(settings)._api_key == "test-default-placeholder"
    owner = Execution.resolve(meta, "owner_development", "alternative")
    assert GeminiLiveProvider(settings, owner)._api_key == "test-alternative-placeholder"
    assert "test-alternative-placeholder" not in repr(settings)


def test_owner_tpm_and_per_investigation_limits_remain_enforced(
    quota_case: Any, tmp_path: Path
) -> None:
    settings, incident, _ = quota_case
    settings = Settings(**(settings.model_dump() | {"job_max_requests": 1}))
    meta = Metadata(settings)
    snapshot(meta, tmp_path / "quota.json", tpm=1000)
    owner = Execution.resolve(meta, "owner_development")
    budget = Budget(settings, owner)
    verification = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(verification, "models/gemini-helium", ["generateContent"])
    with pytest.raises(BudgetStop, match="tpm_budget"):
        budget.reserve(None, 100)
    job = meta.enqueue(incident, uuid4(), execution=owner)
    with meta.runner_lock() as locked:
        assert locked
        with Metadata(settings).runner_lock() as another:
            assert not another
        assert meta.claim(job, execution=owner)
        budget.reserve(job, 0, operation="model_lookup", purpose="preflight")
        with pytest.raises(BudgetStop, match="request_budget"):
            budget.reserve(job, 0, operation="model_lookup", purpose="preflight")
        meta.finish(job, "interrupted", "offline_fixture_complete")


def test_stale_capacity_snapshot_blocks_owner_live_requests(
    quota_case: Any, tmp_path: Path
) -> None:
    settings, _, meta = quota_case
    from zoneinfo import ZoneInfo

    pacific = datetime.now(ZoneInfo("America/Los_Angeles"))
    previous_day = pacific.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(
        microseconds=1
    )
    snapshot(meta, tmp_path / "quota.json", observed_at=previous_day.isoformat())
    owner = Execution.resolve(meta, "owner_development")
    with pytest.raises(BudgetStop, match="provider_capacity_unverified"):
        Budget(settings, owner).reserve(None, 0, operation="model_lookup", purpose="preflight")


@pytest.mark.parametrize("entry_point", ["main", "upgrade"])
def test_owner_enrollment_is_offline_idempotent_and_cannot_be_reassigned(
    quota_case: Any, monkeypatch: pytest.MonkeyPatch, entry_point: str
) -> None:
    from logiflow import migrate

    main = getattr(migrate, entry_point)
    _, _, meta = quota_case
    uid = os.geteuid()
    monkeypatch.setenv("CUSTODIAN_OWNER_UID", str(uid))
    main()
    monkeypatch.setenv("CUSTODIAN_OWNER_UID", str(uid + 1))
    with pytest.raises(ValueError, match="existing authority"):
        main()
    with meta.connect() as conn:
        assert conn.execute("SELECT owner_uid FROM app.local_owner").fetchone()["owner_uid"] == uid


def test_legacy_shared_usage_continues_charging_production(quota_case: Any) -> None:
    settings, _, meta = quota_case
    # Explicit legacy-format fixture, created only in the disposable test cluster.
    with meta.connect() as conn:
        conn.execute(
            """INSERT INTO app.provider_requests
            (request_id,model_id,operation,input_reserved,output_reserved,purpose,
             provider_mode,execution_class)
            VALUES(%s,'gemini-helium','historical',0,0,'historical','live','legacy_shared')""",
            (uuid4(),),
        )
    summary = Budget(settings).summary()
    assert summary["legacy_shared_requests"] == 1
    assert summary["production_spent"] == 1
    assert summary["production_available"] == 8


def test_verified_zero_capacity_denies_every_execution_class(
    quota_case: Any, tmp_path: Path
) -> None:
    settings, _, meta = quota_case
    snapshot(meta, tmp_path / "quota.json", rpm=0, tpm=0, rpd=0)
    for classification in ["production", "owner_development", "protected_demo"]:
        execution = Execution.resolve(meta, classification)
        assert Budget(settings, execution).summary()["provider_daily_cap"] == 0
        with pytest.raises(BudgetStop, match="provider_daily_reserve"):
            Budget(settings, execution).reserve(
                None, 0, operation="model_lookup", purpose="preflight"
            )
    assert Budget(settings).summary()["spent"] == 0


def test_count_operations_reserve_24000_tokens_and_charge_provider_capacity(
    quota_case: Any, tmp_path: Path
) -> None:
    settings, _, meta = quota_case
    snapshot(meta, tmp_path / "quota.json")
    owner = Execution.resolve(meta, "owner_development")
    budget = Budget(settings, owner)
    count = budget.reserve(None, 22000, operation="count_tokens")
    assert budget.summary()["tpm"] == 24000
    assert budget.summary()["provider_daily_used"] == 1
    budget.result(count, "ok", payload={"counted_input_tokens": 11000})
    # Charge the measured payload plus margin to TPM without claiming billed usage.
    assert budget.summary()["tpm"] == 12612
    with meta.connect() as conn:
        row = conn.execute(
            "SELECT * FROM app.provider_requests WHERE request_id=%s", (count,)
        ).fetchone()
    assert row["input_reserved"] == 24000 and row["output_reserved"] == 0


async def test_complete_count_rejects_overflow_before_generation(
    quota_case: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from custodian.monitor.coordinator import run_once
    from test_phase04 import Scripted

    settings, incident, meta = quota_case
    snapshot(meta, tmp_path / "quota.json")
    owner = Execution.resolve(meta, "owner_development")
    budget = Budget(settings, owner)
    verification = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(verification, "models/gemini-helium", ["generateContent"])
    budget.result(verification, "ok")

    class Counted(Scripted):
        async def count_tokens(self, *args: Any, **kwargs: Any) -> int:
            return 24000  # Deterministic complete-request count fixture, no network.

    monkeypatch.setattr("custodian.agent.loop.context_estimate", lambda *args, **kwargs: 22000)
    provider = Counted(rounds=0)
    provider.mode = "live"  # Mock transport with genuine ledger checks.
    job = meta.enqueue(incident, uuid4(), execution=owner)
    await run_once(settings, job, provider, execution=owner)
    assert meta.status(job)["termination_code"] == "context_budget"
    assert len(provider.requests) == 1
    result = meta.export(job)
    assert [r["operation"] for r in result["provider"]] == ["generate", "count_tokens"]
    assert result["provider"][-1]["safe_response"]["complete_request"] is True


def test_known_generation_usage_reconciles_reservation_without_rewriting_history(
    quota_case: Any, tmp_path: Path
) -> None:
    settings, _, meta = quota_case
    snapshot(meta, tmp_path / "quota.json")
    owner = Execution.resolve(meta, "owner_development")
    budget = Budget(settings, owner)
    verification = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(verification, "models/gemini-helium", ["generateContent"])
    budget.result(verification, "ok")
    request = budget.reserve(None, 12000)
    assert budget.summary()["tpm"] == 24000
    budget.result(request, "ok", usage={"input_tokens": 12345})
    assert budget.summary()["tpm"] == 12345
    with meta.connect() as conn:
        assert (
            conn.execute(
                "SELECT input_reserved FROM app.provider_requests WHERE request_id=%s", (request,)
            ).fetchone()["input_reserved"]
            == 24000
        )


async def test_insufficient_capacity_preserves_synthesis_and_repair_allowance(
    quota_case: Any, tmp_path: Path
) -> None:
    from custodian.monitor.coordinator import run_once
    from test_phase04 import Scripted

    settings, incident, meta = quota_case
    snapshot(meta, tmp_path / "quota.json", rpd=20, observed_daily_used=15)
    owner = Execution.resolve(meta, "owner_development")
    provider = Scripted()
    provider.mode = "live"
    job = meta.enqueue(incident, uuid4(), execution=owner)
    await run_once(settings, job, provider, execution=owner)
    assert meta.status(job)["termination_code"] == "insufficient_provider_capacity"
    assert not provider.requests
    assert Budget(settings, owner).summary()["reserve"] == 3


async def test_oversized_empirical_estimate_is_counted_before_dispatch(
    quota_case: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from custodian.monitor.coordinator import run_once
    from test_phase04 import Scripted

    settings, incident, meta = quota_case
    snapshot(meta, tmp_path / "quota.json")
    owner = Execution.resolve(meta, "owner_development")
    budget = Budget(settings, owner)
    verification = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(verification, "models/gemini-helium", ["generateContent"])
    budget.result(verification, "ok")

    class Counted(Scripted):
        async def count_tokens(self, *args: Any, **kwargs: Any) -> int:
            return 11000  # Deterministic full-request tokenizer fixture.

    monkeypatch.setattr("custodian.agent.loop.context_estimate", lambda *args, **kwargs: 28000)
    provider = Counted(rounds=0)
    provider.mode = "live"
    job = meta.enqueue(incident, uuid4(), execution=owner)
    await run_once(settings, job, provider, execution=owner)
    result = meta.export(job)
    assert result["investigation"]["termination_code"] == "draft_validated"
    assert [r["operation"] for r in result["provider"]] == [
        "count_tokens",
        "generate",
        "count_tokens",
        "generate",
    ]
    generated = [r for r in result["provider"] if r["operation"] == "generate"]
    assert all(r["input_reserved"] == 12612 for r in generated)
    assert Budget(settings, owner).summary()["tpm"] > 25000
    requested = [
        t["safe_payload"] for t in result["trace"] if t["event_type"] == "provider_requested"
    ]
    assert [r["complete_request_counted"] for r in requested] == [False, True, False, True]


async def test_tpm_wait_expires_ledger_entries_without_rewriting_them(
    quota_case: Any, tmp_path: Path
) -> None:
    import time

    from custodian.agent.loop import InvestigationLoop
    from test_phase04 import Scripted

    settings, incident, meta = quota_case
    snapshot(meta, tmp_path / "quota.json")
    owner = Execution.resolve(meta, "owner_development")
    job = meta.enqueue(incident, uuid4(), execution=owner)
    assert meta.claim(job, execution=owner)
    identities = [uuid4() for _ in range(3)]
    with meta.connect() as conn:
        for identity, tokens, age in zip(
            identities, [0, 24000, 24000], [58.5, 57.8, 5], strict=True
        ):
            conn.execute(
                """INSERT INTO app.provider_requests
                (request_id,model_id,operation,input_reserved,output_reserved,purpose,
                provider_mode,execution_class,credential_profile,provider_scope,requested_at)
                VALUES(%s,'gemini-helium','historical',%s,0,'historical','live',
                'owner_development','default',%s,clock_timestamp()-%s*interval '1 second')""",
                (identity, tokens, owner.provider_scope, age),
            )
        before = conn.execute("SELECT * FROM app.provider_requests ORDER BY request_id").fetchall()
    loop = InvestigationLoop(settings, Scripted(), execution=owner)
    budget = Budget(settings, owner)
    with pytest.raises(BudgetStop) as denied:
        budget.reserve(job, 22000, operation="count_tokens")
    assert denied.value.code == "tpm_budget"
    assert 0 < denied.value.retry_after_sec <= 1.5
    request = await loop.reserve(job, 22000, time.monotonic() + 10, operation="count_tokens")
    with meta.connect() as conn:
        after = conn.execute(
            "SELECT * FROM app.provider_requests WHERE request_id<>%s ORDER BY request_id",
            (request,),
        ).fetchall()
        assert after == before
        assert conn.execute("SELECT count(*) AS n FROM app.provider_results").fetchone()["n"] == 0
    assert meta.status(job)["request_count"] == 1
    assert meta.status(job)["tool_count"] == 0
    assert budget.summary()["spent"] == 4
    assert budget.summary()["reserve"] == 3
    assert budget.summary()["tpm"] == 48000
    trace = [t for t in meta.export(job)["trace"] if t["event_type"] == "provider_capacity_wait"]
    assert trace
    assert all(t["safe_payload"]["operation"] == "count_tokens" for t in trace)
    meta.finish(job, "inconclusive", "offline_wait_fixture")


async def test_rpm_wait_expires_without_rewriting_accounting(
    quota_case: Any, tmp_path: Path
) -> None:
    import time

    from custodian.agent.loop import InvestigationLoop
    from test_phase04 import Scripted

    settings, incident, meta = quota_case
    snapshot(meta, tmp_path / "quota.json")
    owner = Execution.resolve(meta, "owner_development")
    job = meta.enqueue(incident, uuid4(), execution=owner)
    assert meta.claim(job, execution=owner)
    with meta.connect() as conn:
        for age in (59, 30, 20, 10, 5):
            conn.execute(
                """INSERT INTO app.provider_requests
                (request_id,model_id,operation,input_reserved,output_reserved,purpose,
                 provider_mode,execution_class,credential_profile,provider_scope,requested_at)
                VALUES(%s,'gemini-helium','historical',0,0,'historical','live',
                 'owner_development','default',%s,clock_timestamp()-%s*interval '1 second')""",
                (uuid4(), owner.provider_scope, age),
            )
        before = conn.execute("SELECT * FROM app.provider_requests ORDER BY request_id").fetchall()
    budget = Budget(settings, owner)
    with pytest.raises(BudgetStop) as denied:
        budget.reserve(job, 22000, operation="count_tokens")
    assert denied.value.code == "rpm_budget" and 0 < denied.value.retry_after_sec <= 1
    loop = InvestigationLoop(settings, Scripted(), execution=owner)
    request = await loop.reserve(job, 22000, time.monotonic() + 10, operation="count_tokens")
    with meta.connect() as conn:
        after = conn.execute(
            "SELECT * FROM app.provider_requests WHERE request_id<>%s ORDER BY request_id",
            (request,),
        ).fetchall()
        assert before == after
    assert meta.status(job)["request_count"] == 1
    assert budget.summary()["rpm"] == 5 and budget.summary()["reserve"] == 3
    waits = [
        e["safe_payload"]
        for e in meta.export(job)["trace"]
        if e["event_type"] == "provider_capacity_wait"
    ]
    assert waits and all(e["reason"] == "rpm_budget" for e in waits)
    meta.finish(job, "inconclusive", "offline_rate_fixture")


def test_output_ceiling_upgrade_preserves_history_and_stage_reservations(
    quota_case: Any, tmp_path: Path
) -> None:
    import psycopg
    from logiflow.migrate import MIGRATIONS
    from test_platform import dsn

    settings, _, meta = quota_case
    snapshot(meta, tmp_path / "quota.json")
    owner = Execution.resolve(meta, "owner_development")
    old = uuid4()
    with psycopg.connect(dsn(database="custodian")) as conn:
        conn.execute(
            "ALTER TABLE app.provider_requests "
            "DROP CONSTRAINT provider_requests_output_reserved_check"
        )
        conn.execute(
            "ALTER TABLE app.provider_requests "
            "ADD CONSTRAINT provider_requests_output_reserved_check "
            "CHECK(output_reserved BETWEEN 0 AND 2000)"
        )
        conn.execute(
            """INSERT INTO app.provider_requests
        (request_id,model_id,operation,input_reserved,output_reserved,purpose,provider_mode,
         execution_class,credential_profile,provider_scope,requested_at)
        VALUES(%s,'gemini-helium','historical',24000,2000,'historical','live',
         'owner_development','default',%s,clock_timestamp()-interval '1 hour')""",
            (old, owner.provider_scope),
        )
    with meta.connect() as conn:
        before = conn.execute(
            "SELECT * FROM app.provider_requests WHERE request_id=%s", (old,)
        ).fetchone()
    with psycopg.connect(dsn(database="custodian")) as conn:
        conn.execute((MIGRATIONS / "custodian" / "008_synthesis_output_budget.sql").read_text())
    budget = Budget(settings, owner)
    lookup = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(lookup, "models/gemini-helium", ["generateContent"])
    budget.result(lookup, "ok")
    gathering = budget.reserve(None, 1000)
    synthesis = budget.reserve(None, 1000, synthesis=True)
    with meta.connect() as conn:
        after = conn.execute(
            "SELECT * FROM app.provider_requests WHERE request_id=%s", (old,)
        ).fetchone()
        assert before == after
        assert (
            conn.execute(
                "SELECT output_reserved FROM app.provider_requests WHERE request_id=%s",
                (gathering,),
            ).fetchone()["output_reserved"]
            == 2000
        )
        assert (
            conn.execute(
                "SELECT output_reserved FROM app.provider_requests WHERE request_id=%s",
                (synthesis,),
            ).fetchone()["output_reserved"]
            == 4096
        )
    assert budget.summary()["reserve"] == 3
    with pytest.raises(BudgetStop, match="invalid_synthesis_reservation"):
        budget.reserve(None, 1000, operation="count_tokens", synthesis=True)


@pytest.mark.parametrize(
    "usage,expected_tpm",
    [
        (None, 7996),
        ({"input_tokens": 1000}, 5096),
        ({"input_tokens": 1000, "output_tokens": 3000, "total_tokens": 4000}, 4000),
    ],
)
def test_groq_tpm_includes_completion_and_unknown_reservations(
    quota_case: Any, tmp_path: Path, usage: dict | None, expected_tpm: int
) -> None:
    settings, _, meta = quota_case
    settings = Settings(**(settings.model_dump() | {"default_provider": "groq"}))
    snapshot(
        meta,
        tmp_path / "quota.json",
        provider_id="groq",
        org_id="synthetic_org",
        model_id=settings.groq_model,
        tpm=8000,
    )
    execution = Execution.resolve(meta, "owner_development", provider_id="groq")
    budget = Budget(settings, execution)
    lookup = budget.reserve(None, 0, operation="model_lookup")
    budget.verified(lookup, f"groq/{settings.groq_model}", ["chat_completions"], provider_id="groq")
    budget.result(lookup, "ok")
    request = budget.reserve(None, 3900, synthesis=True)
    if usage is not None:
        budget.result(request, "ok", usage=usage, payload={"provider_api_key": "synthetic-private"})
        with meta.connect() as conn:
            safe = conn.execute(
                "SELECT safe_response FROM app.provider_results WHERE request_id=%s", (request,)
            ).fetchone()["safe_response"]
        assert safe["provider_api_key"] == "[REDACTED]"
    assert budget.summary()["tpm"] == expected_tpm
    assert budget.summary()["reserve"] == 3
    if expected_tpm > 4000:
        with pytest.raises(BudgetStop, match="tpm_budget") as stopped:
            budget.reserve(None, 2000)
        assert stopped.value.retry_after_sec is not None
    else:
        budget.reserve(None, 2000)
        assert budget.summary()["tpm"] == 8000


def test_groq_large_diagnostic_rejects_unusable_output_without_dispatch(
    quota_case: Any, tmp_path: Path
) -> None:
    settings, _, meta = quota_case
    settings = Settings(**(settings.model_dump() | {"default_provider": "groq"}))
    snapshot(
        meta,
        tmp_path / "quota.json",
        provider_id="groq",
        org_id="synthetic_org",
        model_id=settings.groq_model,
        tpm=8000,
    )
    budget = Budget(settings, Execution.resolve(meta, "owner_development", provider_id="groq"))
    lookup = budget.reserve(None, 0, operation="model_lookup")
    budget.verified(lookup, f"groq/{settings.groq_model}", ["chat_completions"], provider_id="groq")
    budget.result(lookup, "ok")
    with pytest.raises(BudgetStop, match="output_budget_insufficient"):
        budget.reserve(None, 6316, synthesis=True)
    request = budget.reserve(None, 4500, synthesis=True)
    with meta.connect() as conn:
        row = conn.execute(
            "SELECT input_reserved,output_reserved FROM app.provider_requests WHERE request_id=%s",
            (request,),
        ).fetchone()
    assert row == {"input_reserved": 4500, "output_reserved": 3500}
    assert budget.summary()["tpm"] == 8000
    with pytest.raises(BudgetStop, match="output_budget_insufficient") as stopped:
        budget.reserve(None, 8000, synthesis=True)
    assert stopped.value.retry_after_sec is None


async def test_groq_loop_rejects_unusable_output_before_provider(
    quota_case: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from custodian.monitor.coordinator import run_once
    from test_phase04 import Scripted

    settings, incident, _ = quota_case
    settings = Settings(**(settings.model_dump() | {"default_provider": "groq"}))
    meta = Metadata(settings)
    snapshot(
        meta,
        tmp_path / "quota.json",
        provider_id="groq",
        org_id="synthetic_org",
        model_id=settings.groq_model,
        tpm=8000,
    )
    execution = Execution.resolve(meta, "owner_development", provider_id="groq")
    budget = Budget(settings, execution)
    lookup = budget.reserve(None, 0, operation="model_lookup")
    budget.verified(lookup, f"groq/{settings.groq_model}", ["chat_completions"], provider_id="groq")
    budget.result(lookup, "ok")
    provider = Scripted(failure="permanent")
    provider.mode = "live"  # Deterministic provider, actual isolated ledger accounting.
    provider.provider_id = "groq"
    provider.model_id = settings.groq_model
    monkeypatch.setattr("custodian.agent.loop.context_estimate", lambda *args, **kwargs: 6316)
    job = meta.enqueue(incident, uuid4(), execution=execution)
    await run_once(settings, job, provider, execution=execution)
    assert len(provider.requests) == 0
    exported = meta.export(job)
    assert exported["provider"] == []
    assert exported["investigation"]["termination_code"] == "output_budget_insufficient"
    assert exported["investigation"]["state"] == "inconclusive"
    assert budget.summary()["reserve"] == 3


def test_bounded_owner_verification_reserves_without_fresh_snapshot(
    quota_case: Any, tmp_path: Path
) -> None:
    settings, _, meta = quota_case
    snapshot(
        meta,
        tmp_path / "quota.json",
        observed_at=(datetime.now(UTC) - timedelta(hours=12)).isoformat(),
    )
    execution = Execution.resolve(meta, "owner_development")
    budget = Budget(settings, execution)
    for _ in range(2):
        request = budget.reserve(
            None, 0, operation="model_lookup", purpose="preflight", owner_verification=True
        )
        budget.result(request, "error", error="OFFLINE verification fixture")
    with pytest.raises(BudgetStop, match="owner_verification_budget"):
        budget.reserve(
            None, 0, operation="model_lookup", purpose="preflight", owner_verification=True
        )
    with pytest.raises(BudgetStop, match="invalid_owner_verification"):
        Budget(settings).reserve(
            None, 0, operation="model_lookup", purpose="preflight", owner_verification=True
        )


def test_accounted_availability_is_bounded_and_does_not_fabricate_quota(
    quota_case: Any, tmp_path: Path
) -> None:
    settings, _, meta = quota_case
    snapshot(meta, tmp_path / "quota.json")
    with psycopg.connect(dsn(database="custodian"), autocommit=True) as admin:
        admin.execute(
            "UPDATE app.provider_quota_policies SET observed_at=clock_timestamp()-interval '2 days'"
        )
    owner = Execution.resolve(meta, "owner_development")
    budget = Budget(settings, owner)
    lookup = budget.reserve(
        None, 0, operation="model_lookup", purpose="preflight", owner_verification=True
    )
    budget.verified(lookup, "models/gemini-helium", ["generateContent"])
    budget.result(lookup, "ok")
    proof = budget.reserve(None, 128, purpose="preflight", owner_verification=True)
    budget.result(
        proof, "ok", usage={"total_tokens": 40}, payload={"owner_capacity_verification": True}
    )
    summary = budget.summary()
    assert not summary["capacity_snapshot_current"]
    assert summary["machine_verification_current"]
    assert summary["remote_remaining_known"] is False
    assert summary["available"] == settings.job_max_requests
    assert summary["reserve"] == 3
    request = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    assert budget.summary()["available"] == 0  # An unresolved dispatch closes admission.
    budget.result(request, "ok")
    assert budget.summary()["available"] == settings.job_max_requests - 1
    request = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.result(request, "error", error="quota_exhausted")
    assert not budget.summary()["machine_verification_current"]
    with pytest.raises(BudgetStop, match="provider_capacity_unverified"):
        budget.reserve(None, 0, operation="model_lookup", purpose="preflight")


def test_production_dispatch_uses_confirmed_policy_without_manual_availability_lease(
    quota_case: Any, tmp_path: Path
) -> None:
    settings, _, meta = quota_case
    snapshot(meta, tmp_path / "quota.json")
    owner = Execution.resolve(meta, "owner_development")
    budget = Budget(settings, owner)
    request = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(request, "models/gemini-helium", ["generateContent"])
    budget.result(request, "ok")
    with psycopg.connect(dsn(database="custodian"), autocommit=True) as admin:
        admin.execute(
            "UPDATE app.provider_quota_policies SET observed_at=clock_timestamp()-interval '2 days'"
        )
    production = Budget(settings, Execution.resolve(meta))
    assert production.summary()["production_policy_confirmed"]
    assert not production.summary()["capacity_snapshot_current"]
    admitted = production.reserve(None, 128, counted=True)
    production.result(admitted, "ok", usage={"total_tokens": 40})

    # Historical availability probes remain recorded independently of admission.
    proof = budget.reserve(None, 128, purpose="preflight", owner_verification=True)
    budget.result(
        proof, "ok", usage={"total_tokens": 40}, payload={"owner_capacity_verification": True}
    )
    request = production.reserve(None, 0, operation="model_lookup")
    production.result(request, "error", error="service_unavailable")
    admitted = production.reserve(None, 128, counted=True)
    production.result(admitted, "ok", usage={"total_tokens": 40})
    assert production.summary()["reserve"] == 3


def test_availability_lease_permits_one_trailing_transient_recovery(
    quota_case: Any, tmp_path: Path
):
    settings, _, meta = quota_case
    snapshot(meta, tmp_path / "quota.json")
    with psycopg.connect(dsn(database="custodian"), autocommit=True) as admin:
        admin.execute(
            "UPDATE app.provider_quota_policies SET observed_at=clock_timestamp()-interval '2 days'"
        )
    owner = Execution.resolve(meta, "owner_development")
    budget = Budget(settings, owner)
    lookup = budget.reserve(
        None, 0, operation="model_lookup", purpose="preflight", owner_verification=True
    )
    budget.verified(lookup, "models/gemini-helium", ["generateContent"])
    budget.result(lookup, "ok")
    proof = budget.reserve(None, 128, purpose="preflight", owner_verification=True)
    budget.result(
        proof, "ok", usage={"total_tokens": 40}, payload={"owner_capacity_verification": True}
    )
    request = budget.reserve(None, 128, counted=True)
    budget.result(request, "error", error="service_unavailable")
    capacity = budget.summary()
    assert capacity["available"] == 1 and capacity["reserve"] == 3
    assert not capacity["capacity_snapshot_current"] and not capacity["remote_remaining_known"]
    recovered = budget.reserve(None, 128, counted=True)
    budget.result(recovered, "ok", usage={"total_tokens": 40})
    assert budget.summary()["available"] == 0
    with pytest.raises(BudgetStop, match="provider_capacity_unverified"):
        budget.reserve(None, 128, counted=True)


@pytest.mark.parametrize("daily_cap,verification_limit", [(12, 3), (17, 4)])
def test_production_verification_allows_one_refresh_within_unchanged_reserves(
    quota_case: Any, tmp_path: Path, daily_cap: int, verification_limit: int
) -> None:
    settings, _, meta = quota_case
    settings = Settings(**(settings.model_dump() | {"gemini_daily_cap": daily_cap}))
    snapshot(meta, tmp_path / "quota.json")
    budget = Budget(settings)
    lookup = budget.reserve(None, 0, operation="model_lookup", purpose="preflight")
    budget.verified(lookup, "models/gemini-helium", ["generateContent"])
    budget.result(lookup, "ok")
    for _ in range(verification_limit - 1):
        proof = budget.reserve(None, 128, purpose="preflight")
        budget.result(
            proof,
            "ok",
            usage={"input_tokens": 37, "total_tokens": 40},
            payload={"owner_capacity_verification": True},
        )
    with pytest.raises(BudgetStop, match="production_verification_budget"):
        budget.reserve(None, 128, purpose="preflight")
    summary = budget.summary()
    assert summary["production_spent"] == verification_limit
    assert summary["production_available"] == settings.gemini_daily_cap - 3 - verification_limit
    assert summary["reserve"] == 3


def test_approved_application_increase_remains_limited_by_provider_and_demos(
    quota_case: Any, tmp_path: Path
) -> None:
    settings, _, meta = quota_case
    settings = Settings(**(settings.model_dump() | {"gemini_daily_cap": 30}))
    snapshot(meta, tmp_path / "quota.json", rpd=20)
    execution = Execution.resolve(meta)
    budget = Budget(settings, execution)
    assert budget.summary()["available"] == 17
    history(meta, 17, execution)
    assert budget.summary()["production_available"] == 10
    assert budget.summary()["available"] == 0
    assert budget.summary()["reserve"] == 3
    with pytest.raises(BudgetStop, match="provider_daily_reserve"):
        budget.reserve(None, 0, operation="model_lookup")


@pytest.mark.parametrize("lifetime", [7, 9, 16])
def test_hosted_groq_authority_and_operation_lifetime_ceiling(
    quota_case: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, lifetime: int
) -> None:
    settings, _, meta = quota_case
    settings = Settings(
        **(
            settings.model_dump()
            | {
                "app_env": "demo",
                "hosted_groq_qualification": True,
                "hosted_groq_operation_limit": lifetime,
                "groq_daily_cap": min(12, lifetime + 3),
            }
        )
    )
    meta = Metadata(settings)
    snapshot(
        meta,
        tmp_path / "groq.json",
        provider_id="groq",
        org_id="synthetic_org",
        model_id=settings.groq_model,
        tpm=8000,
    )
    monkeypatch.setattr(os, "geteuid", lambda: 65532)
    hosted = Execution.resolve(meta, provider_id="groq")
    budget = Budget(settings, hosted)
    for _ in range(lifetime):
        request = budget.reserve(None, 0, operation="model_lookup")
        budget.result(request, "ok")
        with psycopg.connect(dsn(database="custodian"), autocommit=True) as admin:
            admin.execute(
                "UPDATE app.provider_requests "
                "SET requested_at=clock_timestamp()-interval '2 days' "
                "WHERE request_id=%s",
                (request,),
            )
    assert budget.summary()["reserve"] == 3
    assert budget.summary()["available"] == 0
    assert budget.summary()["hosted_operations_remaining"] == 0
    fallback = Execution.resolve(
        meta, provider_id="gemini", fallback_enabled=True, fallback_provider="groq"
    )
    assert fallback.classification == "production"
    with pytest.raises(BudgetStop, match="hosted_groq_qualification_budget"):
        budget.reserve(None, 0, operation="model_lookup")
    with pytest.raises(OwnerDenied):
        Execution.resolve(meta, "owner_development", provider_id="groq")
    with pytest.raises(OwnerDenied):
        Execution.resolve(
            Metadata(Settings(**(settings.model_dump() | {"hosted_groq_qualification": False}))),
            provider_id="groq",
        )


def test_production_manual_lease_removal_preserves_policy_and_daily_reserve(
    quota_case: Any, tmp_path: Path
) -> None:
    settings, _, meta = quota_case
    budget = Budget(settings)
    with pytest.raises(BudgetStop, match="provider_policy_unconfirmed"):
        budget.reserve(None, 0, operation="model_lookup")
    snapshot(meta, tmp_path / "quota.json", rpd=3)
    budget = Budget(settings)
    with psycopg.connect(dsn(database="custodian"), autocommit=True) as admin:
        admin.execute(
            "UPDATE app.provider_quota_policies SET observed_at=clock_timestamp()-interval '2 days'"
        )
    assert budget.summary()["production_policy_confirmed"]
    assert budget.summary()["available"] == 0
    with pytest.raises(BudgetStop, match="provider_daily_reserve"):
        budget.reserve(None, 0, operation="model_lookup")


def test_native_automatic_admission_uses_the_configured_provider_scope(
    quota_case: Any, tmp_path: Path
) -> None:
    from custodian.monitor.coordinator import enqueue_observed

    settings, incident, _ = quota_case
    settings = Settings(
        **(
            settings.model_dump()
            | {
                "app_env": "demo",
                "default_provider": "groq",
                "investigation_enabled": True,
                "hosted_groq_qualification": True,
            }
        )
    )
    meta = Metadata(settings)
    snapshot(
        meta,
        tmp_path / "groq.json",
        provider_id="groq",
        org_id="synthetic_org",
        model_id=settings.groq_model,
        tpm=8000,
    )
    enqueue_observed(settings)
    with meta.connect() as conn:
        job = conn.execute(
            "SELECT requested_provider,provider_scope FROM app.investigations WHERE incident_id=%s",
            (incident,),
        ).fetchone()
    assert job is not None
    assert job["requested_provider"] == "groq"
    assert job["provider_scope"] == "groq-org/synthetic_org"
