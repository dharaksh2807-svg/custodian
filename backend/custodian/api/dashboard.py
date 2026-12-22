"""Bounded read-only dashboard projections. No provider or source writes."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Annotated, Any, cast
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse

from custodian.api.routes import get_investigation_report, investigation_export
from custodian.config import Settings, get_settings
from custodian.db.metadata import Metadata
from custodian.db.source_reader import connect, windows
from custodian.evidence.impact import operational_context
from custodian.evidence.ledger import load_snapshot
from custodian.monitor.service import safe_json

router = APIRouter(prefix="/api/v1", tags=["dashboard"])
SettingsDep = Annotated[Settings, Depends(get_settings)]


@router.get("/investigations/{investigation_id}/impact")
def impact(investigation_id: UUID, settings: SettingsDep) -> dict[str, Any]:
    # Validate identity and stored result digests before exposing related context.
    investigation_export(investigation_id, settings)
    try:
        with Metadata(settings).connect() as conn:
            conn.read_only = True
            conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
            return operational_context(load_snapshot(investigation_id, conn))
    except (psycopg.Error, ValueError) as error:
        raise HTTPException(503, "Operational context unavailable") from error


@router.get("/incidents")
def incidents(
    settings: SettingsDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    before: datetime | None = None,
) -> dict[str, Any]:
    if not settings.custodian_meta_dsn:
        raise HTTPException(503, "Metadata unavailable")
    if before and before.utcoffset() is None:
        raise HTTPException(400, "UTC cursor required")
    try:
        with Metadata(settings).connect() as conn:
            conn.read_only = True
            rows = conn.execute(
                """SELECT i.*,s.component_id,s.metric_name,s.severity,
                s.observed,s.baseline,s.window_start,s.window_end,
                j.investigation_id,j.state AS investigation_state,j.request_count,j.tool_count,
                j.provider_mode,j.prompt_version,j.termination_code
                FROM app.incidents i JOIN app.signals s USING(signal_id)
                LEFT JOIN LATERAL (SELECT * FROM app.investigations jobs
                  WHERE jobs.incident_id=i.incident_id ORDER BY attempt DESC LIMIT 1) j ON true
                WHERE (%s::timestamptz IS NULL OR i.opened_at<%s)
                ORDER BY i.opened_at DESC,i.incident_id LIMIT %s""",
                (before, before, limit),
            ).fetchall()
        return {"items": safe_json(rows), "as_of": datetime.now(UTC)}
    except psycopg.Error as error:
        raise HTTPException(503, "Metadata unavailable") from error


@router.get("/platform")
def platform(settings: SettingsDep) -> dict[str, Any]:
    if not settings.logiflow_reader_dsn:
        raise HTTPException(503, "Source unavailable")
    try:
        with connect(settings.logiflow_reader_dsn.get_secret_value()) as conn:
            latest = conn.execute(
                """SELECT run_id,bucket_start,bucket_end,finished_at FROM observe.pipeline_runs
                WHERE finished_at IS NOT NULL ORDER BY finished_at DESC LIMIT 1"""
            ).fetchone()
            if not latest:
                return {
                    "synthetic": True,
                    "status": "empty",
                    "metrics": [],
                    "as_of": datetime.now(UTC),
                }
            observed = windows(
                conn,
                latest["run_id"],
                latest["bucket_start"],
                latest["bucket_end"],
                datetime.now(UTC),
            )
            edges = conn.execute(
                """SELECT upstream_id,downstream_id,relation FROM observe.edges
                WHERE valid_from<=%s AND (valid_to IS NULL OR valid_to>%s)
                ORDER BY upstream_id,downstream_id LIMIT 100""",
                (latest["bucket_start"], latest["bucket_start"]),
            ).fetchall()
            source_bytes = conn.execute(
                "SELECT pg_database_size(current_database()) AS bytes"
            ).fetchone()
        assert source_bytes is not None
        lag = (datetime.now(UTC) - latest["finished_at"]).total_seconds()
        correct = bool(observed) and all(
            row["status"] == "succeeded"
            and row["validation_count"] == row["raw_count"]
            and row["eligible"] == row["emitted"]
            and row["reported_window_output"] == row["emitted"]
            for row in observed
        )
        return cast(
            dict[str, Any],
            safe_json(
                {
                    "synthetic": True,
                    "status": "stale" if lag >= 90 else "healthy" if correct else "degraded",
                    "pipeline_reconciled": correct,
                    "latest_window": latest,
                    "freshness_seconds": lag,
                    "metrics": observed,
                    "dependencies": edges,
                    "source_storage_bytes": source_bytes["bytes"],
                    "as_of": datetime.now(UTC),
                }
            ),
        )
    except psycopg.Error as error:
        raise HTTPException(503, "Source unavailable") from error


@router.get("/investigations/{investigation_id}/trace")
def trace(investigation_id: UUID, settings: SettingsDep) -> dict[str, Any]:
    exported = investigation_export(investigation_id, settings)
    return {
        "investigation_id": investigation_id,
        "trace": exported["trace"],
        "tools": exported["tools"],
        "provider": exported["provider"],
    }


@router.get("/investigations/{investigation_id}/report.txt", response_class=PlainTextResponse)
def readable_report(investigation_id: UUID, settings: SettingsDep) -> str:
    report = get_investigation_report(investigation_id, settings)
    cause = report.root_cause
    lines = [
        "CUSTODIAN — read-only investigation report",
        "",
        report.outcome.upper(),
        f"Investigation {report.investigation_id}",
        f"Confidence {report.confidence.score}/100 ({report.confidence.kind})",
        cause.statement if cause else "No selected verified root cause.",
        f"Component {cause.component_id}" if cause else "",
        "",
        "Approval boundary — advisory analysis ends here. No remediation was applied.",
        "",
        "Machine-readable content",
        json.dumps(report.model_dump(mode="json"), indent=2),
    ]
    return "\n".join(lines)
