"""API v1 routes for Phase 01 foundation."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any, Literal
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Response, status

from custodian.api.schemas import (
    CheckState,
    DiagnosisReport,
    HealthResponse,
    ProviderMode,
    ReadinessChecks,
    ReadyResponse,
    ReadyStatus,
    VerificationDetail,
)
from custodian.config import Settings, get_settings
from custodian.db.metadata import InvestigationError, Metadata
from custodian.evidence.ledger import digest

router = APIRouter(prefix="/api/v1", tags=["foundation"])
SettingsDep = Annotated[Settings, Depends(get_settings)]


def investigation_export(job: UUID, settings: Settings) -> dict[str, Any]:
    try:
        return Metadata(settings).export(job)
    except InvestigationError as error:
        raise HTTPException(
            404 if str(error) == "unknown_investigation" else 503, "Investigation unavailable"
        ) from error
    except psycopg.Error as error:
        raise HTTPException(503, "Metadata unavailable") from error


@router.get("/investigations/{investigation_id}/export")
def export_investigation(investigation_id: UUID, settings: SettingsDep) -> dict[str, Any]:
    return investigation_export(investigation_id, settings)


@router.get("/investigations/{investigation_id}/verification", response_model=VerificationDetail)
def get_verification(investigation_id: UUID, settings: SettingsDep) -> VerificationDetail:
    exported = investigation_export(investigation_id, settings)
    records = exported["verification"]
    if not records:
        return VerificationDetail(
            investigation_id=investigation_id, verification_state="unverified"
        )
    record = records[-1]
    if digest(record["result"]) != record["result_sha256"]:
        raise HTTPException(503, "Verification integrity unavailable")
    return VerificationDetail(
        investigation_id=investigation_id,
        verification_state="evaluated",
        verification_id=record["verification_id"],
        result=record["result"],
    )


@router.get("/investigations/{investigation_id}/report", response_model=DiagnosisReport)
def get_investigation_report(investigation_id: UUID, settings: SettingsDep) -> DiagnosisReport:
    detail = get_verification(investigation_id, settings)
    if detail.result is None:
        raise HTTPException(409, "No host verification result")
    return DiagnosisReport.model_validate(detail.result["report"])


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
    summary="Dependency readiness with separate full-system and judge scopes",
)
async def get_ready(
    response: Response,
    settings: SettingsDep,
    scope: Literal["full", "judge"] = "full",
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
        and settings.sim_generation_enabled
    )

    # Historical review and imported workspaces use metadata independently of live intake.
    if scope == "judge":
        ready = metadata_db == CheckState.OK
    overall = ReadyStatus.READY if ready else ReadyStatus.DEGRADED
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadyResponse(
        status=overall,
        scope=scope,
        source_generation_enabled=settings.sim_generation_enabled,
        checks=ReadinessChecks(
            metadata_db=metadata_db,
            source_db=source_db,
            source_freshness=freshness,
            provider_config=provider_config,
            simulator=simulator,
        ),
        provider_mode=ProviderMode(settings.provider_mode),
        provider_model=settings.model_for_provider(settings.default_provider),
        daily_request_cap=settings.provider_caps(settings.default_provider)["daily_cap"],
        implemented_features=[
            "health_endpoint",
            "readiness_endpoint",
            "typed_configuration",
            "api_v1_contracts",
            "provider_interface_and_mock",
            "structured_logging_and_errors",
            "logiflow_database_migrations_phase_02",
            "synthetic_event_simulator_phase_02",
            "anomaly_detector_and_tools_phase_03",
            "autonomous_investigation_agent_phase_04",
            "evidence_verifier_and_confidence_phase_05",
            "investigation_dashboard_phase_06",
            "level2_remediation_recommendations",
            "level2_engineering_assessment",
            "level2_approval_packages_and_review",
            "level2_dashboard_integration",
        ],
        pending_features=[
            "genuine_t02_integrated_acceptance",
            "genuine_imported_review_qualification",
            "individual_engineer_identity_provider",
            "independent_level2_evaluation",
        ],
        as_of=datetime.now(UTC),
    )
