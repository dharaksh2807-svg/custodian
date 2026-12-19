"""API v1 routes for Phase 01 foundation."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, Response, status

from custodian.api.schemas import (
    CheckState,
    HealthResponse,
    ProviderMode,
    ReadinessChecks,
    ReadyResponse,
    ReadyStatus,
)
from custodian.config import Settings, get_settings

router = APIRouter(prefix="/api/v1", tags=["foundation"])
SettingsDep = Annotated[Settings, Depends(get_settings)]


def _probe_postgres(dsn: str | None, query: str = "SELECT 1") -> CheckState:
    """Perform a bounded read-only connectivity probe against PostgreSQL."""
    if not dsn or "replace_with_" in dsn:
        return CheckState.UNCONFIGURED
    try:
        with psycopg.connect(dsn, connect_timeout=2) as conn:
            conn.execute("SET statement_timeout = 2000")
            conn.execute(query)
        return CheckState.OK
    except Exception:
        return CheckState.UNAVAILABLE


def _probe_pipeline(dsn: str | None) -> tuple[CheckState, CheckState]:
    if not dsn or "replace_with_" in dsn:
        return CheckState.UNCONFIGURED, CheckState.UNCONFIGURED
    try:
        with psycopg.connect(dsn, connect_timeout=2) as conn:
            conn.execute("SET statement_timeout = 2000")
            conn.execute("SET TRANSACTION READ ONLY")
            row = conn.execute("""SELECT max(finished_at),
                max(finished_at) > clock_timestamp()-greatest(interval '90 seconds',
                    2*max(bucket_end-bucket_start))
                FROM observe.pipeline_runs""").fetchone()
            state = CheckState.OK if row and row[1] else CheckState.UNAVAILABLE
            return state, state
    except psycopg.Error:
        return CheckState.UNAVAILABLE, CheckState.UNAVAILABLE


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Process liveness check (no external calls)",
)
async def get_health(settings: SettingsDep) -> HealthResponse:
    """Return process liveness only. Never calls the LLM provider."""
    return HealthResponse(
        status="ok",
        version=settings.app_version,
        commit=settings.git_commit,
    )


@router.get(
    "/ready",
    response_model=ReadyResponse,
    summary="Dependency readiness check (reports honest Phase 01 state)",
)
async def get_ready(
    response: Response,
    settings: SettingsDep,
) -> ReadyResponse:
    """Report actual dependency readiness without faking unimplemented features."""
    meta_dsn = (
        settings.custodian_meta_dsn.get_secret_value()
        if settings.custodian_meta_dsn is not None
        else None
    )
    source_dsn = (
        settings.logiflow_reader_dsn.get_secret_value()
        if settings.logiflow_reader_dsn is not None
        else None
    )

    metadata_db = _probe_postgres(meta_dsn, "SELECT monitor_id FROM app.monitor_state LIMIT 1")
    source_db = _probe_postgres(source_dsn)
    provider_config = CheckState.OK if settings.provider_configured else CheckState.UNCONFIGURED

    simulator, freshness = _probe_pipeline(source_dsn)
    all_db_ok = metadata_db == CheckState.OK and source_db == CheckState.OK
    ready = (
        all_db_ok
        and provider_config == CheckState.OK
        and simulator == CheckState.OK
        and freshness == CheckState.OK
    )

    # In Phase 01, do not report ready if metadata/source DBs are unavailable or unconfigured.
    overall = ReadyStatus.READY if ready else ReadyStatus.DEGRADED
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadyResponse(
        status=overall,
        checks=ReadinessChecks(
            metadata_db=metadata_db,
            source_db=source_db,
            source_freshness=freshness,
            provider_config=provider_config,
            simulator=simulator,
        ),
        provider_mode=ProviderMode(settings.provider_mode),
        provider_model=settings.gemini_model,
        daily_request_cap=settings.gemini_daily_cap,
        implemented_features=[
            "health_endpoint",
            "readiness_endpoint",
            "typed_configuration",
            "api_v1_contracts",
            "provider_interface_and_mock",
            "structured_logging_and_errors",
            "logiflow_database_migrations_phase_02",
            "synthetic_event_simulator_phase_02",
        ],
        pending_features=[
            "anomaly_detector_and_tools_phase_03",
            "autonomous_investigation_agent_phase_04",
            "evidence_verifier_and_confidence_phase_05",
            "investigation_dashboard_phase_06",
        ],
        as_of=datetime.now(UTC),
    )
