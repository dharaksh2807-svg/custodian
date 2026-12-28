"""Bounded read-only dashboard projections. No provider or source writes."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Annotated, Any, Literal, cast
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse

from custodian.agent.tool_contracts import ARGUMENTS
from custodian.api.routes import get_investigation_report, investigation_export
from custodian.config import Settings, get_settings
from custodian.db.metadata import Metadata
from custodian.db.source_reader import connect, windows
from custodian.evidence.impact import operational_context
from custodian.evidence.ledger import load_snapshot
from custodian.monitor.service import safe_json

router = APIRouter(prefix="/api/v1", tags=["dashboard"])
SettingsDep = Annotated[Settings, Depends(get_settings)]

# Approved operational ceilings from LogiFlow simulator defaults (read-only display constants).
SOURCE_STORAGE_CEILING_BYTES = 4_000_000_000
SOURCE_STORAGE_RESERVE_BYTES = 64 * 1024 * 1024
SOURCE_ROW_CEILING = 2_000_000
SOURCE_RETENTION_HOURS_LIMIT = 168

TOOL_SUMMARIES: dict[str, str] = {
    "get_metrics": "Read bounded G2 metric series for a component and time window.",
    "get_pipeline_runs": "Inspect finalized pipeline run executions, status, and counts.",
    "compare_counts": "Reconcile raw, accepted, eligible, normalized, and emitted counts.",
    "get_quality": "Check contract validation, duplicate intake, and sequence invariants.",
    "get_logs": "Read sanitized operational log rows with bounded free-text length.",
    "get_source_requests": "Summarize upstream source API attempts, statuses, and latency.",
    "get_changes": "Inspect recorded artifact revisions and sanitized diffs.",
    "get_contracts": "Compare expected validator schema against observed payload types.",
    "get_dependencies": "Traverse time-valid upstream and downstream component edges.",
    "get_event_samples": "Sample bounded raw, normalized, or mart event records.",
    "get_evidence": "Re-read previously captured immutable evidence within the same job.",
}

UNIMPLEMENTED_INTEGRATIONS: list[dict[str, str]] = [
    {
        "id": "gcp_connector",
        "name": "Direct GCP Cloud Connector",
        "category": "Cloud",
        "status": "not_implemented",
        "reason": "No authenticated GCP API connector is wired; bounded telemetry snapshots only.",
    },
    {
        "id": "git_repository",
        "name": "Live Git Repository Connector",
        "category": "Source Control",
        "status": "not_implemented",
        "reason": "Custodian inspects recorded artifact diffs in LogiFlow, not external Git repos.",
    },
    {
        "id": "ticketing_paging",
        "name": "Alerting / Ticketing Webhooks",
        "category": "Operations",
        "status": "not_implemented",
        "reason": "No Slack, PagerDuty, Jira, or outbound webhook integration is implemented.",
    },
    {
        "id": "duckdb_replay",
        "name": "DuckDB Time Machine Replay",
        "category": "Replay (P1 Optional)",
        "status": "disabled",
        "reason": "Optional P1 replay is disabled in Level 1 (REPLAY_ENABLED=false).",
    },
]


def _ratio(numerator: int | float | None, denominator: int | float | None) -> float | None:
    if numerator is None or denominator is None or denominator <= 0:
        return None
    return float(numerator) / float(denominator)


def _metadata_overview(settings: Settings) -> dict[str, Any]:
    empty: dict[str, Any] = {
        "active_run_id": None,
        "monitor_updated_at": None,
        "monitor_cursor_at": None,
        "monitor_source_status": None,
        "active_jobs": None,
        "queued_jobs": None,
        "total_incidents": None,
        "total_signals": None,
        "total_investigations": None,
        "total_verifications": None,
        "total_portable_cases": None,
    }
    if not settings.custodian_meta_dsn:
        return empty
    try:
        with Metadata(settings).connect() as conn:
            conn.read_only = True
            monitor = conn.execute(
                """SELECT run_id, updated_at, cursor_at,
                          state->>'source_status' AS source_status
                   FROM app.monitor_state
                   ORDER BY updated_at DESC LIMIT 1"""
            ).fetchone()
            counts = conn.execute(
                """SELECT
                    (SELECT count(*)::int FROM app.investigations
                     WHERE state='running') AS active_jobs,
                    (SELECT count(*)::int FROM app.investigations
                     WHERE state='queued') AS queued_jobs,
                    (SELECT count(*)::int FROM app.incidents) AS total_incidents,
                    (SELECT count(*)::int FROM app.signals) AS total_signals,
                    (SELECT count(*)::int FROM app.investigations) AS total_investigations,
                    (SELECT count(*)::int FROM app.verification_results) AS total_verifications,
                    (SELECT count(*)::int FROM app.portable_cases) AS total_portable_cases"""
            ).fetchone()
        return {
            "active_run_id": str(monitor["run_id"]) if monitor else None,
            "monitor_updated_at": monitor["updated_at"] if monitor else None,
            "monitor_cursor_at": monitor["cursor_at"] if monitor else None,
            "monitor_source_status": monitor["source_status"] if monitor else None,
            "active_jobs": counts["active_jobs"] if counts else 0,
            "queued_jobs": counts["queued_jobs"] if counts else 0,
            "total_incidents": counts["total_incidents"] if counts else 0,
            "total_signals": counts["total_signals"] if counts else 0,
            "total_investigations": counts["total_investigations"] if counts else 0,
            "total_verifications": counts["total_verifications"] if counts else 0,
            "total_portable_cases": counts["total_portable_cases"] if counts else 0,
        }
    except (psycopg.Error, ValueError):
        return empty


def _build_component_summaries(
    components: list[dict[str, Any]],
    latest_row: dict[str, Any],
    lag_seconds: float,
    freshness_sec: float | None,
) -> list[dict[str, Any]]:
    raw_count = int(latest_row["raw_count"] or 0)
    raw_distinct = int(latest_row["raw_distinct"] or 0)
    dup_count = max(0, raw_count - raw_distinct)
    rejected = int(latest_row["rejected"] or 0)
    accepted = int(latest_row["accepted"] or 0)
    eligible = int(latest_row["eligible"] or 0)
    emitted = int(latest_row["emitted"] or 0)
    output_distinct = int(latest_row["output_distinct"] or 0)
    reported_output = latest_row["reported_window_output"]
    attempts = int(latest_row["attempts"] or 0)
    successes = int(latest_row["successes"] or 0)
    throttled = int(latest_row["throttled"] or 0)
    source_backlog = int(latest_row["source_backlog"] or 0)
    pipeline_backlog = int(latest_row["backlog_count"] or 0)
    invalid_shipments = int(latest_row["invalid_shipments"] or 0)
    inspected = int(latest_row["inspected"] or 0)
    latency = float(latest_row["latency"]) if latest_row["latency"] is not None else None
    stale = lag_seconds >= 90

    def status_for(comp_id: str) -> str:
        if stale:
            return "stale"
        if comp_id == "source_api":
            if throttled > 0 or source_backlog > 0:
                return "degraded"
            return "healthy" if attempts > 0 else "empty"
        if comp_id == "raw_ingest":
            if pipeline_backlog > 0 or source_backlog > 0:
                return "degraded"
            return "healthy" if raw_count > 0 else "empty"
        if comp_id == "contract_validate":
            return "degraded" if rejected > 0 else "healthy"
        if comp_id == "normalize_transform":
            if latest_row["status"] != "succeeded" or output_distinct != eligible:
                return "degraded"
            return "healthy"
        if comp_id == "tracking_mart":
            if invalid_shipments > 0 or reported_output != emitted or output_distinct != eligible:
                return "degraded"
            return "healthy"
        return "healthy"

    reject_rate_label = (
        f"{(_ratio(rejected, raw_count) or 0.0) * 100:.1f}%" if raw_count > 0 else "—"
    )
    mart_emitted = emitted if reported_output is None else int(reported_output)
    metrics_by_component: dict[str, list[dict[str, str]]] = {
        "source_api": [
            {"label": "Requests", "value": f"{successes}/{attempts}", "unit": "ok/total"},
            {"label": "429 throttled", "value": str(throttled), "unit": "req"},
            {
                "label": "Avg latency",
                "value": f"{latency:.1f}" if latency is not None else "—",
                "unit": "ms",
            },
        ],
        "raw_ingest": [
            {"label": "Raw events", "value": str(raw_count), "unit": "rows"},
            {"label": "Duplicates", "value": str(dup_count), "unit": "rows"},
            {"label": "Backlog", "value": str(pipeline_backlog + source_backlog), "unit": "rows"},
        ],
        "contract_validate": [
            {"label": "Accepted", "value": str(accepted), "unit": "rows"},
            {"label": "Rejected", "value": str(rejected), "unit": "rows"},
            {"label": "Reject rate", "value": reject_rate_label, "unit": "%"},
        ],
        "normalize_transform": [
            {"label": "Status", "value": str(latest_row["status"]), "unit": "run"},
            {"label": "Eligible → out", "value": f"{eligible}→{emitted}", "unit": "rows"},
            {
                "label": "Duration",
                "value": str(latest_row["duration_ms"])
                if latest_row["duration_ms"] is not None
                else "—",
                "unit": "ms",
            },
        ],
        "tracking_mart": [
            {"label": "Emitted", "value": str(mart_emitted), "unit": "rows"},
            {"label": "Shipments", "value": str(int(latest_row["shipments"] or 0)), "unit": "rows"},
            {
                "label": "Invalid seq",
                "value": f"{invalid_shipments}/{inspected}",
                "unit": "shipments",
            },
        ],
    }
    if freshness_sec is not None:
        metrics_by_component["tracking_mart"].append(
            {"label": "Event lag", "value": f"{freshness_sec:.1f}", "unit": "s"}
        )

    return [
        {
            "component_id": str(comp["component_id"]),
            "display_name": comp["display_name"],
            "domain": comp["domain"],
            "kind": comp["kind"],
            "status": status_for(str(comp["component_id"])),
            "metrics": metrics_by_component.get(str(comp["component_id"]), []),
        }
        for comp in components
    ]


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
    severity: Literal["info", "low", "medium", "high", "critical"] | None = None,
    component_id: Annotated[str | None, Query(max_length=64)] = None,
    outcome: Literal["diagnosed", "inconclusive", "unverified", "open", "interrupted"]
    | None = None,
    run_scope: Literal["all", "active", "historical"] = "all",
    q: Annotated[str | None, Query(max_length=120)] = None,
) -> dict[str, Any]:
    if not settings.custodian_meta_dsn:
        raise HTTPException(503, "Metadata unavailable")
    if before and before.utcoffset() is None:
        raise HTTPException(400, "UTC cursor required")
    active_run_id: UUID | None = None
    if settings.logiflow_reader_dsn:
        try:
            with connect(settings.logiflow_reader_dsn.get_secret_value()) as src:
                row = src.execute(
                    """SELECT run_id FROM observe.pipeline_runs
                       WHERE finished_at IS NOT NULL
                       ORDER BY finished_at DESC LIMIT 1"""
                ).fetchone()
                if row:
                    active_run_id = row["run_id"]
        except psycopg.Error:
            active_run_id = None
    search_pattern = f"%{q.strip()}%" if q and q.strip() else None
    try:
        with Metadata(settings).connect() as conn:
            conn.read_only = True
            if active_run_id is None:
                mon = conn.execute(
                    """SELECT run_id FROM app.monitor_state
                       ORDER BY updated_at DESC LIMIT 1"""
                ).fetchone()
                if mon:
                    active_run_id = mon["run_id"]
            rows = conn.execute(
                """WITH enriched AS (
                    SELECT i.*,
                           s.component_id, s.metric_name, s.severity,
                           s.observed, s.baseline, s.window_start, s.window_end,
                           s.reason_code,
                           coalesce(s.basis->>'domain', 'unknown') AS domain,
                           j.investigation_id, j.state AS investigation_state,
                           j.request_count, j.tool_count, j.provider_mode,
                           j.prompt_version, j.model_id AS investigation_model_id,
                           j.requested_provider, j.actual_provider, j.actual_model_id,
                           j.fallback_enabled, j.provider_transitions,
                           j.input_tokens, j.output_tokens, j.wall_ms,
                           j.termination_code,
                           v.verification_id AS latest_verification_id,
                           v.result->'report'->>'outcome' AS latest_verification_outcome,
                           (v.result->'report'->'confidence'->>'score')::int
                               AS latest_confidence_score,
                           v.result->'report'->'confidence'->>'band'
                               AS latest_confidence_band,
                           v.result->'report'->'root_cause'->>'component_id'
                               AS latest_root_component,
                           v.result->'report'->'root_cause'->>'mechanism_code'
                               AS latest_root_mechanism,
                           coalesce((v.result->>'retrospective')::boolean, false)
                               AS latest_retrospective,
                           coalesce(vc.cnt, 0) AS verification_count,
                           coalesce(sc.cnt, 1) AS correlated_signal_count,
                           (%s::uuid IS NOT NULL AND i.source_run_id = %s::uuid)
                               AS is_active_run
                    FROM app.incidents i
                    JOIN app.signals s USING(signal_id)
                    LEFT JOIN LATERAL (
                        SELECT * FROM app.investigations jobs
                        WHERE jobs.incident_id = i.incident_id
                        ORDER BY attempt DESC LIMIT 1
                    ) j ON true
                    LEFT JOIN LATERAL (
                        SELECT * FROM app.verification_results vr
                        WHERE vr.investigation_id = j.investigation_id
                        ORDER BY vr.created_at DESC, vr.verification_id DESC LIMIT 1
                    ) v ON j.investigation_id IS NOT NULL
                    LEFT JOIN LATERAL (
                        SELECT count(*)::int AS cnt FROM app.verification_results vr2
                        WHERE vr2.investigation_id = j.investigation_id
                    ) vc ON j.investigation_id IS NOT NULL
                    LEFT JOIN LATERAL (
                        SELECT count(*)::int AS cnt FROM app.signals s2
                        WHERE s2.correlated_incident_id = i.incident_id
                    ) sc ON true
                )
                SELECT *, count(*) OVER () AS total_matching
                FROM enriched
                WHERE (%s::timestamptz IS NULL OR opened_at < %s)
                  AND (%s::text IS NULL OR severity = %s)
                  AND (%s::text IS NULL OR component_id = %s)
                  AND (%s::text IS NULL OR (
                        (%s = 'diagnosed' AND latest_verification_outcome = 'diagnosed')
                        OR (%s = 'inconclusive' AND (
                            latest_verification_outcome = 'inconclusive'
                            OR (latest_verification_outcome IS NULL
                                AND investigation_state = 'inconclusive')
                        ))
                        OR (%s = 'unverified' AND investigation_id IS NOT NULL
                            AND latest_verification_outcome IS NULL
                            AND investigation_state NOT IN ('inconclusive', 'interrupted'))
                        OR (%s = 'open' AND investigation_id IS NULL)
                        OR (%s = 'interrupted' AND investigation_state = 'interrupted')
                  ))
                  AND (%s = 'all'
                       OR (%s = 'active' AND is_active_run)
                       OR (%s = 'historical' AND NOT is_active_run))
                  AND (%s::text IS NULL OR (
                        title ILIKE %s
                        OR component_id ILIKE %s
                        OR metric_name ILIKE %s
                        OR coalesce(latest_root_component, '') ILIKE %s
                        OR coalesce(investigation_id::text, '') ILIKE %s
                        OR incident_id::text ILIKE %s
                        OR source_run_id::text ILIKE %s
                  ))
                ORDER BY opened_at DESC, incident_id
                LIMIT %s""",
                (
                    active_run_id,
                    active_run_id,
                    before,
                    before,
                    severity,
                    severity,
                    component_id,
                    component_id,
                    outcome,
                    outcome,
                    outcome,
                    outcome,
                    outcome,
                    outcome,
                    run_scope,
                    run_scope,
                    run_scope,
                    search_pattern,
                    search_pattern,
                    search_pattern,
                    search_pattern,
                    search_pattern,
                    search_pattern,
                    search_pattern,
                    search_pattern,
                    limit,
                ),
            ).fetchall()
        total_matching = int(rows[0]["total_matching"]) if rows else 0
        for row in rows:
            row.pop("total_matching", None)
        return {
            "items": safe_json(rows),
            "active_run_id": str(active_run_id) if active_run_id else None,
            "total_matching": total_matching,
            "as_of": datetime.now(UTC),
        }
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
            components = conn.execute(
                """SELECT component_id, display_name, domain, kind
                FROM observe.components WHERE active ORDER BY component_id LIMIT 30"""
            ).fetchall()
            run_bounds = conn.execute(
                """SELECT min(bucket_start) AS first_bucket,
                          count(*)::int AS total_windows,
                          coalesce(sum(input_count), 0)::bigint AS processed_rows
                   FROM observe.pipeline_runs
                   WHERE run_id=%s AND component_id='normalize_transform'
                     AND finished_at IS NOT NULL""",
                (latest["run_id"],),
            ).fetchone()
            freshness_row = conn.execute(
                """SELECT value FROM observe.metric_windows
                   WHERE run_id=%s AND component_id='normalize_transform'
                     AND bucket_start=%s AND metric_name='freshness_sec'
                   LIMIT 1""",
                (latest["run_id"], latest["bucket_start"]),
            ).fetchone()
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
        freshness_sec = (
            float(freshness_row["value"])
            if freshness_row and freshness_row["value"] is not None
            else None
        )
        meta_overview = _metadata_overview(settings)
        component_summaries = (
            _build_component_summaries(components, observed[0], lag, freshness_sec)
            if observed
            else []
        )
        return cast(
            dict[str, Any],
            safe_json(
                {
                    "synthetic": True,
                    "status": "stale" if lag >= 90 else "healthy" if correct else "degraded",
                    "pipeline_reconciled": correct,
                    "run_id": latest["run_id"],
                    "run_first_bucket": run_bounds["first_bucket"] if run_bounds else None,
                    "total_windows": run_bounds["total_windows"] if run_bounds else 0,
                    "processed_row_count": run_bounds["processed_rows"] if run_bounds else 0,
                    "row_ceiling": SOURCE_ROW_CEILING,
                    "latest_window": latest,
                    "freshness_seconds": lag,
                    "event_freshness_seconds": freshness_sec,
                    "metrics": observed,
                    "dependencies": edges,
                    "components": component_summaries,
                    "source_storage_bytes": source_bytes["bytes"],
                    "storage_ceiling_bytes": SOURCE_STORAGE_CEILING_BYTES,
                    "storage_reserve_bytes": SOURCE_STORAGE_RESERVE_BYTES,
                    "retention_hours_limit": SOURCE_RETENTION_HOURS_LIMIT,
                    "monitor": meta_overview,
                    "as_of": datetime.now(UTC),
                }
            ),
        )
    except psycopg.Error as error:
        raise HTTPException(503, "Source unavailable") from error


@router.get("/platform/history")
def platform_history(
    settings: SettingsDep,
    limit: Annotated[int, Query(ge=1, le=120)] = 48,
    run_id: UUID | None = None,
) -> dict[str, Any]:
    if not settings.logiflow_reader_dsn:
        raise HTTPException(503, "Source unavailable")
    try:
        with connect(settings.logiflow_reader_dsn.get_secret_value()) as conn:
            if run_id is None:
                latest_run = conn.execute(
                    """SELECT run_id, min(bucket_start) AS first_bucket,
                              max(bucket_end) AS last_bucket,
                              max(finished_at) AS latest_finished_at,
                              count(*)::int AS total_windows,
                              coalesce(sum(input_count), 0)::bigint AS processed_rows
                       FROM observe.pipeline_runs
                       WHERE component_id='normalize_transform' AND finished_at IS NOT NULL
                       GROUP BY run_id
                       ORDER BY max(finished_at) DESC
                       LIMIT 1"""
                ).fetchone()
            else:
                latest_run = conn.execute(
                    """SELECT run_id, min(bucket_start) AS first_bucket,
                              max(bucket_end) AS last_bucket,
                              max(finished_at) AS latest_finished_at,
                              count(*)::int AS total_windows,
                              coalesce(sum(input_count), 0)::bigint AS processed_rows
                       FROM observe.pipeline_runs
                       WHERE run_id=%s AND component_id='normalize_transform'
                         AND finished_at IS NOT NULL
                       GROUP BY run_id""",
                    (run_id,),
                ).fetchone()
            if not latest_run:
                return {
                    "synthetic": True,
                    "run_id": str(run_id) if run_id else None,
                    "windows": [],
                    "as_of": datetime.now(UTC),
                }
            rows = conn.execute(
                """SELECT p.pipeline_run_id, p.run_id, p.bucket_start, p.bucket_end,
                          p.finished_at, p.status, p.input_count, p.output_count,
                          p.rejected_count, p.duplicate_count,
                          p.backlog_count AS pipeline_backlog_count, p.duration_ms,
                          w.output_rows AS reported_window_output,
                          w.distinct_shipments, w.invalid_sequence_count,
                          w.expected_eligible_count,
                          s.attempts, s.successes, s.throttled, s.latency_ms,
                          s.source_backlog,
                          m.freshness_sec, m.completeness_p2, m.error_rate_p2,
                          m.filtered_count
                   FROM (
                       SELECT * FROM observe.pipeline_runs
                       WHERE run_id=%s AND component_id='normalize_transform'
                         AND finished_at IS NOT NULL
                       ORDER BY bucket_start DESC LIMIT %s
                   ) p
                   LEFT JOIN observe.window_stats w USING(run_id, pipeline_run_id, bucket_start)
                   LEFT JOIN LATERAL (
                       SELECT count(*)::int AS attempts,
                              count(*) FILTER (WHERE status_code BETWEEN 200 AND 299)::int
                                  AS successes,
                              count(*) FILTER (WHERE status_code = 429)::int AS throttled,
                              round(avg(latency_ms)::numeric, 1)::float AS latency_ms,
                              (array_agg(backlog_count ORDER BY occurred_at DESC,
                                  retry_no DESC, request_id DESC))[1] AS source_backlog
                       FROM observe.source_requests sr
                       WHERE sr.run_id=p.run_id
                         AND sr.occurred_at>=p.bucket_start
                         AND sr.occurred_at<p.bucket_end
                   ) s ON true
                   LEFT JOIN LATERAL (
                       SELECT max(value) FILTER (WHERE metric_name='freshness_sec')
                                  AS freshness_sec,
                              max(value) FILTER (WHERE metric_name='completeness')
                                  AS completeness_p2,
                              max(value) FILTER (WHERE metric_name='error_rate')
                                  AS error_rate_p2,
                              max(value) FILTER (WHERE metric_name='filtered_count')
                                  AS filtered_count
                       FROM observe.metric_windows mw
                       WHERE mw.run_id=p.run_id
                         AND mw.component_id='normalize_transform'
                         AND mw.bucket_start=p.bucket_start
                   ) m ON true
                   ORDER BY p.bucket_start ASC""",
                (latest_run["run_id"], limit),
            ).fetchall()
            source_bytes = conn.execute(
                "SELECT pg_database_size(current_database()) AS bytes"
            ).fetchone()
        assert source_bytes is not None
        now = datetime.now(UTC)
        series: list[dict[str, Any]] = []
        for row in rows:
            raw = int(row["input_count"] or 0)
            rejected = int(row["rejected_count"] or 0)
            duplicates = int(row["duplicate_count"] or 0)
            emitted = int(row["output_count"] or 0)
            reported = row["reported_window_output"]
            attempts = int(row["attempts"] or 0)
            throttled = int(row["throttled"] or 0)
            shipments = int(row["distinct_shipments"] or 0)
            invalid_seq = int(row["invalid_sequence_count"] or 0)
            p_backlog = int(row["pipeline_backlog_count"] or 0)
            s_backlog = int(row["source_backlog"] or 0)
            series.append(
                {
                    "pipeline_run_id": row["pipeline_run_id"],
                    "bucket_start": row["bucket_start"],
                    "bucket_end": row["bucket_end"],
                    "finished_at": row["finished_at"],
                    "status": row["status"],
                    "input_count": raw,
                    "output_count": emitted,
                    "reported_window_output": int(reported) if reported is not None else emitted,
                    "rejected_count": rejected,
                    "duplicate_count": duplicates,
                    "filtered_count": int(row["filtered_count"] or 0),
                    "pipeline_backlog_count": p_backlog,
                    "source_backlog_count": s_backlog,
                    "backlog_count": p_backlog + s_backlog,
                    "distinct_shipments": shipments,
                    "expected_eligible_count": row["expected_eligible_count"],
                    "invalid_sequence_count": invalid_seq,
                    "source_attempts": attempts,
                    "source_successes": int(row["successes"] or 0),
                    "source_429_count": throttled,
                    "latency_ms": float(row["latency_ms"])
                    if row["latency_ms"] is not None
                    else None,
                    "duration_ms": row["duration_ms"],
                    "freshness_sec": float(row["freshness_sec"])
                    if row["freshness_sec"] is not None
                    else None,
                    "completeness_ratio": float(row["completeness_p2"])
                    if row["completeness_p2"] is not None
                    else _ratio(emitted, raw),
                    "rejection_rate": _ratio(rejected, raw),
                    "duplicate_rate": _ratio(duplicates, raw),
                    "source_429_rate": _ratio(throttled, attempts),
                    "invalid_sequence_rate": _ratio(invalid_seq, shipments),
                }
            )
        logical_age_hours = (
            latest_run["last_bucket"] - latest_run["first_bucket"]
        ).total_seconds() / 3600.0
        return cast(
            dict[str, Any],
            safe_json(
                {
                    "synthetic": True,
                    "data_origin": "live_synthetic_pipeline",
                    "run_id": latest_run["run_id"],
                    "window_seconds": 30,
                    "total_windows": latest_run["total_windows"],
                    "returned_windows": len(series),
                    "latest_finished_at": latest_run["latest_finished_at"],
                    "freshness_seconds": (now - latest_run["latest_finished_at"]).total_seconds(),
                    "logical_age_hours": round(logical_age_hours, 2),
                    "retention_hours_limit": SOURCE_RETENTION_HOURS_LIMIT,
                    "source_storage_bytes": source_bytes["bytes"],
                    "storage_ceiling_bytes": SOURCE_STORAGE_CEILING_BYTES,
                    "storage_reserve_bytes": SOURCE_STORAGE_RESERVE_BYTES,
                    "processed_row_count": latest_run["processed_rows"],
                    "row_ceiling": SOURCE_ROW_CEILING,
                    "windows": series,
                    "as_of": now,
                }
            ),
        )
    except psycopg.Error as error:
        raise HTTPException(503, "Source unavailable") from error


@router.get("/data-sources")
def data_sources(settings: SettingsDep) -> dict[str, Any]:
    now = datetime.now(UTC)
    source_section: dict[str, Any]
    if not settings.logiflow_reader_dsn:
        source_section = {
            "id": "logiflow_postgres",
            "name": "LogiFlow Synthetic Data Platform",
            "kind": "PostgreSQL 18 (curated observe schema)",
            "synthetic": True,
            "status": "unconfigured",
            "read_only_enforced": True,
            "views": [],
            "components": [],
            "artifacts": [],
            "recent_changes": [],
        }
    else:
        try:
            with connect(settings.logiflow_reader_dsn.get_secret_value()) as conn:
                identity = conn.execute(
                    """SELECT current_database() AS database_name,
                              current_user AS db_role,
                              current_setting('transaction_read_only') AS tx_read_only"""
                ).fetchone()
                grants = conn.execute(
                    """SELECT table_name::text AS table_name,
                              array_agg(DISTINCT privilege_type::text ORDER BY privilege_type::text)
                                  AS privileges
                       FROM information_schema.role_table_grants
                       WHERE grantee = current_user AND table_schema = 'observe'
                       GROUP BY table_name
                       ORDER BY table_name"""
                ).fetchall()
                latest = conn.execute(
                    """SELECT run_id, min(bucket_start) AS first_bucket,
                              max(bucket_end) AS last_bucket,
                              max(finished_at) AS latest_finished_at,
                              count(*)::int AS total_windows,
                              coalesce(sum(input_count), 0)::bigint AS processed_rows
                       FROM observe.pipeline_runs
                       WHERE component_id='normalize_transform' AND finished_at IS NOT NULL
                       GROUP BY run_id
                       ORDER BY max(finished_at) DESC
                       LIMIT 1"""
                ).fetchone()
                components = conn.execute(
                    """SELECT component_id, display_name, domain, kind, active
                       FROM observe.components ORDER BY component_id LIMIT 30"""
                ).fetchall()
                artifacts = conn.execute(
                    """SELECT DISTINCT ON (component_id, artifact_kind)
                              component_id, artifact_kind, version, approved_sql_key,
                              left(sha256, 16) AS sha256_prefix, created_at
                       FROM observe.artifacts
                       ORDER BY component_id, artifact_kind, created_at DESC"""
                ).fetchall()
                recent_changes = conn.execute(
                    """SELECT change_id, component_id, effective_at, description
                       FROM observe.changes
                       ORDER BY effective_at DESC LIMIT 10"""
                ).fetchall()
                source_bytes = conn.execute(
                    "SELECT pg_database_size(current_database()) AS bytes"
                ).fetchone()
            lag = (
                (now - latest["latest_finished_at"]).total_seconds()
                if latest and latest["latest_finished_at"]
                else None
            )
            logical_age = (
                (latest["last_bucket"] - latest["first_bucket"]).total_seconds() / 3600.0
                if latest and latest["first_bucket"] and latest["last_bucket"]
                else None
            )
            source_section = {
                "id": "logiflow_postgres",
                "name": "LogiFlow Synthetic Data Platform",
                "kind": "PostgreSQL 18 (curated observe schema)",
                "synthetic": True,
                "status": "stale"
                if lag is not None and lag >= 90
                else "ok"
                if latest
                else "empty",
                "database_name": identity["database_name"] if identity else None,
                "db_role": identity["db_role"] if identity else None,
                "read_only_enforced": (identity["tx_read_only"] == "on" if identity else True),
                "run_id": latest["run_id"] if latest else None,
                "last_observed_at": latest["latest_finished_at"] if latest else None,
                "freshness_seconds": lag,
                "logical_age_hours": round(logical_age, 2) if logical_age is not None else None,
                "retention_hours_limit": SOURCE_RETENTION_HOURS_LIMIT,
                "total_windows": latest["total_windows"] if latest else 0,
                "processed_row_count": latest["processed_rows"] if latest else 0,
                "row_ceiling": SOURCE_ROW_CEILING,
                "source_storage_bytes": source_bytes["bytes"] if source_bytes else None,
                "storage_ceiling_bytes": SOURCE_STORAGE_CEILING_BYTES,
                "storage_reserve_bytes": SOURCE_STORAGE_RESERVE_BYTES,
                "views": grants,
                "components": components,
                "artifacts": artifacts,
                "recent_changes": recent_changes,
            }
        except psycopg.Error:
            source_section = {
                "id": "logiflow_postgres",
                "name": "LogiFlow Synthetic Data Platform",
                "kind": "PostgreSQL 18 (curated observe schema)",
                "synthetic": True,
                "status": "unavailable",
                "read_only_enforced": True,
                "views": [],
                "components": [],
                "artifacts": [],
                "recent_changes": [],
            }

    meta_overview = _metadata_overview(settings)
    meta_status = (
        "unconfigured"
        if not settings.custodian_meta_dsn
        else "ok"
        if meta_overview["total_incidents"] is not None
        else "unavailable"
    )
    tools = [
        {
            "name": name,
            "mode": "read_only",
            "summary": TOOL_SUMMARIES.get(name, "Bounded read-only observation query."),
        }
        for name in ARGUMENTS
    ]
    return cast(
        dict[str, Any],
        safe_json(
            {
                "source": source_section,
                "metadata": {
                    "id": "custodian_metadata",
                    "name": "Custodian Metadata Store",
                    "kind": "PostgreSQL 18 (app schema — separate DB)",
                    "status": meta_status,
                    "role_scope": "custodian_meta (app metadata only, zero source writes)",
                    **meta_overview,
                },
                "tools": tools,
                "runtime_policy": {
                    "provider_mode": settings.provider_mode,
                    "default_provider": settings.default_provider,
                    "provider_model": settings.model_for_provider(settings.default_provider),
                    "provider_fallback_enabled": settings.provider_fallback_enabled,
                    "provider_fallback_provider": settings.provider_fallback_provider,
                    "providers": [
                        {
                            "provider_id": "gemini",
                            "model": settings.gemini_model,
                            "configured": settings.is_provider_configured("gemini"),
                            "paid_authorized": True,
                            "billing_mode": "free_tier",
                            "daily_request_cap": settings.gemini_daily_cap,
                            "demo_reserve": settings.gemini_demo_reserve,
                            "rpm_cap": settings.gemini_rpm_cap,
                            "tpm_cap": settings.gemini_tpm_cap,
                            "supports_token_count": True,
                            "supports_json_schema": False,
                        },
                        {
                            "provider_id": "grok",
                            "model": settings.xai_model,
                            "configured": settings.is_provider_configured("grok"),
                            "paid_authorized": settings.xai_paid_authorized,
                            "billing_mode": "prepaid_credits",
                            "daily_request_cap": settings.xai_daily_cap,
                            "demo_reserve": settings.xai_demo_reserve,
                            "rpm_cap": settings.xai_rpm_cap,
                            "tpm_cap": settings.xai_tpm_cap,
                            "supports_token_count": False,
                            "supports_json_schema": True,
                        },
                        {
                            "provider_id": "groq",
                            "model": settings.groq_model,
                            "configured": settings.is_provider_configured("groq"),
                            "paid_authorized": True,
                            "billing_mode": "free_tier",
                            "daily_request_cap": settings.groq_daily_cap,
                            "demo_reserve": settings.groq_demo_reserve,
                            "rpm_cap": settings.groq_rpm_cap,
                            "tpm_cap": settings.groq_tpm_cap,
                            "supports_token_count": False,
                            "supports_json_schema": True,
                        },
                    ],
                    "auto_monitoring_enabled": bool(
                        settings.app_env in {"local", "demo"}
                        and settings.logiflow_reader_dsn
                        and settings.custodian_meta_dsn
                    ),
                    "detect_poll_sec": settings.detect_poll_sec,
                    "auto_investigation_enabled": settings.investigation_enabled,
                    "daily_request_cap": settings.provider_caps(settings.default_provider)[
                        "daily_cap"
                    ],
                    "demo_reserve": settings.provider_caps(settings.default_provider)[
                        "demo_reserve"
                    ],
                    "rpm_cap": settings.provider_caps(settings.default_provider)["rpm_cap"],
                    "tpm_cap": settings.provider_caps(settings.default_provider)["tpm_cap"],
                    "job_timeout_sec": settings.job_timeout_sec,
                    "job_max_requests": settings.job_max_requests,
                    "job_max_tools": settings.job_max_tools,
                    "provider_max_retries": settings.provider_max_retries,
                    "replay_enabled": settings.replay_enabled,
                    "operator_decision_auth_configured": bool(
                        settings.operator_token
                        and settings.operator_token.get_secret_value().strip()
                    ),
                },
                "unimplemented_integrations": UNIMPLEMENTED_INTEGRATIONS,
                "as_of": now,
            }
        ),
    )


@router.get("/investigations/{investigation_id}/trace")
def trace(investigation_id: UUID, settings: SettingsDep) -> dict[str, Any]:
    exported = investigation_export(investigation_id, settings)
    return {
        "investigation_id": investigation_id,
        "provider_accounting": exported.get("provider_accounting"),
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
        f"Diagnosis scope {report.diagnosis_scope}",
        *[
            f"Additional cause {root.component_id}: {root.statement}"
            for root in report.additional_root_causes
        ],
        *[
            f"Unresolved anomaly {row.get('metric_name')}: {row.get('reason')}"
            for row in report.residual_anomalies
        ],
        "",
        "Approval boundary — advisory analysis ends here. No remediation was applied.",
        "",
        "Machine-readable content",
        json.dumps(report.model_dump(mode="json"), indent=2),
    ]
    return "\n".join(lines)
