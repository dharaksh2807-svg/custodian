"""One durable queue and globally serialized worker; no automatic live retries."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from uuid import UUID, uuid4

from custodian.agent.budget import Budget
from custodian.agent.credentials import credential_revision, selected_credential
from custodian.agent.execution import Execution
from custodian.agent.loop import InvestigationLoop
from custodian.agent.provider import GeminiInvestigationProvider, InvestigationProvider
from custodian.config import Settings
from custodian.db.metadata import InvestigationError, Metadata

logger = logging.getLogger(__name__)


async def run_once(
    settings: Settings,
    job: UUID | None = None,
    provider: InvestigationProvider | None = None,
    *,
    execution: Execution | None = None,
) -> bool:
    meta = Metadata(settings)
    execution = execution or Execution.resolve(meta)
    execution.authorize(meta)
    if settings.provider_mode == "live" and provider is None:
        selected_credential(settings, execution.credential_profile)
    if job is not None and not execution.matches(meta.status(job)):
        raise InvestigationError("execution_scope_mismatch")
    with meta.runner_lock() as acquired:
        if not acquired:
            raise InvestigationError("worker_busy")
        meta.recover()
        claimed = meta.claim(job, execution=execution)
        if not claimed:
            return False
        if claimed["config_hash"] != settings.config_hash():
            meta.finish(
                claimed["investigation_id"], "interrupted", "investigation_configuration_changed"
            )
            return False
        if claimed.get("credential_revision") != credential_revision(
            settings, execution.credential_profile
        ):
            meta.finish(
                claimed["investigation_id"], "interrupted", "credential_configuration_changed"
            )
            return False
        await InvestigationLoop(
            settings,
            provider or GeminiInvestigationProvider(settings, execution),
            execution=execution,
        ).run(claimed)
        return True


def enqueue_observed(settings: Settings) -> None:
    if not settings.investigation_enabled:
        return
    meta = Metadata(settings)
    if Budget(settings).summary()["available"] < 2:
        return
    with meta.connect() as conn:
        rows = conn.execute("""SELECT i.incident_id FROM app.incidents i
            WHERE i.state='open' AND NOT EXISTS
            (SELECT 1 FROM app.investigations j WHERE j.incident_id=i.incident_id)
            ORDER BY opened_at DESC LIMIT 3""").fetchall()
    for row in rows:
        try:
            meta.enqueue(row["incident_id"], uuid4())
        except InvestigationError:
            continue


async def coordinate(settings: Settings, stopped: asyncio.Event) -> None:
    while not stopped.is_set():
        try:
            enqueue_observed(settings)
            await run_once(settings)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.warning("Investigation coordinator unavailable")
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stopped.wait(), timeout=settings.detect_poll_sec)
