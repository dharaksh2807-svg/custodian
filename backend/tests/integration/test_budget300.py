"""300/60 qualification with deterministic providers and disposable PostgreSQL only."""

import asyncio
import time
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from custodian.agent.budget import BudgetStop
from custodian.agent.loop import InvestigationLoop
from custodian.agent.provider import ProviderTurn
from custodian.config import Settings
from custodian.db.metadata import Metadata
from custodian.monitor.coordinator import run_once
from psycopg import sql
from test_phase04 import Scripted, execute
from test_phase04 import prepared as prepared
from test_platform import migrated as migrated
from test_platform import sim as sim

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("stage", ["counting", "gathering", "synthesis", "repair"])
async def test_cancellation_in_each_provider_stage(
    prepared: Any, monkeypatch: Any, stage: str
) -> None:
    class Blocked(Scripted):
        mode = "mock"

        def __init__(self) -> None:
            super().__init__(failure="json_once" if stage == "repair" else None)
            self.blocked = asyncio.Event()

        async def count_tokens(self, *args: Any, **kwargs: Any) -> int:
            self.blocked.set()
            await asyncio.Event().wait()
            return 100

        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            finals = sum(r["final"] for r in self.requests)
            if (
                (stage == "gathering" and not kwargs["final"])
                or (stage == "synthesis" and kwargs["final"])
                or (stage == "repair" and kwargs["final"] and finals)
            ):
                self.blocked.set()
                await asyncio.Event().wait()
            return await super().generate(contents, system, **kwargs)

    settings, incident = prepared
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    provider = Blocked()

    async def counted_fixture() -> None:
        # Same reservation, guarded counter and interruption accounting as the live branch,
        # with a deterministic counter and mock job so no model entitlement is fabricated.
        meta.claim(job)
        loop = InvestigationLoop(settings, provider)
        deadline = time.monotonic() + 295
        request = await loop.reserve(job, 24000, deadline, operation="count_tokens")
        with pytest.raises(BudgetStop, match="cancelled"):
            await loop.guarded(provider.count_tokens(), job, deadline)
        loop.budget.result(request, "interrupted", error="cancelled_or_deadline")
        meta.finish(job, "interrupted", "cancelled")

    task = asyncio.create_task(
        counted_fixture() if stage == "counting" else run_once(settings, job, provider)
    )
    await asyncio.wait_for(provider.blocked.wait(), 10)
    meta.cancel(job)
    await asyncio.wait_for(task, 3)
    result = meta.export(job)
    assert result["investigation"]["termination_code"] == "cancelled"
    assert result["investigation"]["request_count"] <= 8
    assert result["provider"][-1]["status"] == "interrupted"


async def test_remaining_deadline_and_persisted_timeout(prepared: Any) -> None:
    settings, incident = prepared
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    with meta.connect() as conn:
        conn.execute(
            "UPDATE app.investigations SET state='running',start_at=clock_timestamp(),"
            "deadline_at=clock_timestamp()+interval '20 seconds' WHERE investigation_id=%s",
            (job,),
        )
    from custodian.agent.loop import InvestigationLoop

    provider = Scripted()
    await InvestigationLoop(settings, provider).run(meta.status(job))
    assert provider.requests
    assert all(0 < r["timeout"] <= 15 for r in provider.requests)
    status = meta.status(job)
    assert status["timeout_seconds"] == 300 and status["provider_timeout_seconds"] == 60
    assert status["state"] == "inconclusive"


async def test_changed_configuration_cannot_resume_queued_job(prepared: Any) -> None:
    settings, incident = prepared
    old = Settings(
        **(settings.model_dump() | {"job_timeout_sec": 90, "provider_request_timeout_sec": 30})
    )
    meta = Metadata(old)
    job = meta.enqueue(incident, uuid4())
    assert not await run_once(settings, job, Scripted())
    status = meta.status(job)
    assert status["timeout_seconds"] == 90 and status["provider_timeout_seconds"] == 30
    assert status["termination_code"] == "investigation_configuration_changed"
    assert status["request_count"] == 0


async def test_policy_immutable_and_deadline_database_bounds(prepared: Any) -> None:
    meta, job = await execute(prepared, Scripted())
    status = meta.status(job)
    assert status["budget_policy_version"] == "investigation-budget-v2"
    assert (status["deadline_at"] - status["start_at"]).total_seconds() == 300
    assert datetime.now(UTC) < status["deadline_at"] - timedelta(seconds=250)
    for column, value in [
        ("timeout_seconds", 301),
        ("provider_timeout_seconds", 61),
        ("provider_timeout_seconds", 30),
        ("budget_policy_version", None),
    ]:
        with meta.connect() as conn, pytest.raises(psycopg.Error):
            conn.execute(
                sql.SQL("UPDATE app.investigations SET {}=%s WHERE investigation_id=%s").format(
                    sql.Identifier(column)
                ),
                (value, job),
            )
