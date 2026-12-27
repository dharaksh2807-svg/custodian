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
from custodian.agent.provider import (
    InvestigationProvider,
    build_investigation_provider,
)
from custodian.config import Settings
from custodian.db.metadata import InvestigationError, Metadata

logger = logging.getLogger(__name__)


async def run_once(
    settings: Settings,
    job: UUID | None = None,
    provider: InvestigationProvider | None = None,
    *,
    execution: Execution | None = None,
    fallback_provider: InvestigationProvider | None = None,
) -> bool:
    meta = Metadata(settings)
    execution = execution or Execution.resolve(
        meta,
        provider_id=settings.default_provider,
        fallback_enabled=settings.provider_fallback_enabled,
        fallback_provider=settings.provider_fallback_provider,
    )
    execution.authorize(meta)
    if settings.provider_mode == "live" and provider is None:
        selected_credential(settings, execution.credential_profile, execution.provider_id)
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
            settings, execution.credential_profile, execution.provider_id
        ):
            meta.finish(
                claimed["investigation_id"], "interrupted", "credential_configuration_changed"
            )
            return False
        primary = provider or build_investigation_provider(
            settings, execution.provider_id, execution
        )
        fallback = fallback_provider
        if (
            fallback is None
            and claimed.get("fallback_enabled")
            and claimed.get("fallback_provider") in ("gemini", "grok", "groq")
            and settings.provider_mode == "live"
        ):
            fb_id = claimed["fallback_provider"]
            if settings.is_provider_configured(fb_id) and (
                fb_id != "grok" or settings.xai_paid_authorized
            ):
                fallback = build_investigation_provider(
                    settings,
                    fb_id,
                    Execution.resolve(meta, execution.classification, "default", provider_id=fb_id),
                )
        await InvestigationLoop(
            settings,
            primary,
            execution=execution,
            fallback_provider=fallback,
        ).run(claimed)
        return True


def enqueue_observed(settings: Settings) -> None:
    if not settings.investigation_enabled:
        return
    meta = Metadata(settings)
    execution = Execution.resolve(
        meta,
        provider_id=settings.default_provider,
        fallback_enabled=settings.provider_fallback_enabled,
        fallback_provider=settings.provider_fallback_provider,
    )
    if Budget(settings, execution).summary()["available"] < 3:
        return
    with meta.connect() as conn:
        rows = conn.execute("""SELECT i.incident_id FROM app.incidents i
            WHERE i.state='open' AND NOT EXISTS
            (SELECT 1 FROM app.investigations j WHERE j.incident_id=i.incident_id)
            ORDER BY opened_at DESC LIMIT 3""").fetchall()
    for row in rows:
        try:
            meta.enqueue(row["incident_id"], uuid4(), execution=execution)
        except InvestigationError:
            continue


async def coordinate(settings: Settings, stopped: asyncio.Event) -> None:
    while not stopped.is_set():
        try:
            enqueue_observed(settings)
            if settings.investigation_enabled:
                await run_once(settings)
            else:
                # Explicit judge admission does not enable native auto-investigation.
                meta = Metadata(settings)
                with meta.connect() as conn:
                    conn.read_only = True
                    pending = conn.execute(
                        "SELECT investigation_id FROM app.investigations "
                        "WHERE state='queued' AND context->>'origin'='imported_snapshot' "
                        "AND execution_class='production' AND credential_profile='default' "
                        "AND requested_provider=%s ORDER BY queued_at LIMIT 1",
                        (
                            settings.default_provider
                            if settings.provider_mode == "live"
                            else "mock",
                        ),
                    ).fetchone()
                if pending:
                    await run_once(settings, pending["investigation_id"])
                else:
                    with meta.runner_lock() as acquired:
                        if acquired:
                            meta.recover()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.warning("Investigation coordinator unavailable")
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stopped.wait(), timeout=settings.detect_poll_sec)
