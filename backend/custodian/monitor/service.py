"""Restart-safe polling and metadata-only signal persistence. No provider calls."""

from __future__ import annotations

import argparse
import json
import logging
from copy import deepcopy
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from custodian.config import Settings
from custodian.db.source_reader import connect, windows
from custodian.monitor.catalog import metrics
from custodian.monitor.detector import CONFIG, VERSION, decide

logger = logging.getLogger(__name__)

# Measurement families, independent of incident IDs and simulator fault labels.
PRIMARY_METRICS = {
    "source_attempt_count": "requests",
    "source_success_count": "requests",
    "source_429_rate": "requests",
    "latency_ms": "requests",
    "ingestion_count": "intake",
    "duplicate_rate": "intake",
    "rejection_rate": "contract",
    "invalid_sequence_rate": "sequence",
}


def correlates(
    cluster: dict[str, Any],
    component: str,
    metric: str,
    edges: list[dict[str, Any]],
    *,
    row: dict[str, Any] | None = None,
) -> bool:
    seed = cluster.get("family", PRIMARY_METRICS.get(cluster["metric"], cluster["metric"]))
    family = observation_family(metric, row)
    if component == cluster["component"] and seed == family:
        return True
    if family == "eligible_output" or seed == "eligible_output":
        return False
    # A distinct primary measurement opens its own incident even when connected.
    if metric in PRIMARY_METRICS and not (seed == "requests" and metric == "ingestion_count"):
        return False
    reachable = {cluster["component"]}
    for _ in range(5):
        reachable |= {edge["downstream_id"] for edge in edges if edge["upstream_id"] in reachable}
    return component in reachable


def observation_family(metric: str, row: dict[str, Any] | None = None) -> str:
    if (
        row is not None
        and metric in {"completeness_ratio", "output_count", "freshness_lag_s"}
        and row.get("stat_id") is not None
        and row["validation_count"] == row["raw_count"]
        and row["reported_window_output"] == row["emitted"]
        and row["backlog_count"] == 0
        and row["eligible"] > row["output_distinct"] >= 0
    ):
        return "eligible_output"
    return PRIMARY_METRICS.get(metric, metric)


def safe_json(value: Any) -> Any:
    return json.loads(json.dumps(value, default=str))


def poll(settings: Settings) -> dict[str, Any]:
    assert settings.logiflow_reader_dsn and settings.custodian_meta_dsn
    now = datetime.now(UTC)
    count = signals = 0
    with psycopg.connect(
        settings.custodian_meta_dsn.get_secret_value(), row_factory=dict_row, connect_timeout=2
    ) as meta:
        # Serialize cursor, decisions, dedup and incident updates across retries/processes.
        lock = meta.execute("SELECT pg_try_advisory_xact_lock(281704) AS acquired").fetchone()
        if not lock or not lock["acquired"]:
            return {"windows": 0, "signals": 0, "status": "busy", "as_of": now.isoformat()}
        with connect(settings.logiflow_reader_dsn.get_secret_value()) as source:
            runs = source.execute(
                """SELECT run_id,min(bucket_start) FILTER(WHERE bucket_end<=%s) AS first,
                max(finished_at) AS latest,
                max(bucket_end) FILTER(WHERE bucket_end<=%s) AS last_window
                FROM observe.pipeline_runs WHERE finished_at<=%s
                GROUP BY run_id HAVING max(bucket_end) FILTER(WHERE bucket_end<=%s) IS NOT NULL
                ORDER BY run_id LIMIT 100""",
                (now, now, now, now),
            ).fetchall()
            for run in runs:
                key = f"g2/{run['run_id']}"
                saved = meta.execute(
                    "SELECT * FROM app.monitor_state WHERE monitor_id=%s", (key,)
                ).fetchone()
                state = deepcopy(saved["state"]) if saved else {}
                config = CONFIG | {
                    "windows": settings.detect_window_count,
                    "z": settings.detect_mad_z,
                }
                state["config"] = config
                start = saved["cursor_at"] if saved else run["first"]
                # Earlier cursors may have advanced into an unfinalized window.
                # Replay its complete captured scope while retaining prior decisions.
                overlap = source.execute(
                    "SELECT min(bucket_start) AS start FROM observe.pipeline_runs "
                    "WHERE run_id=%s AND bucket_start<%s AND bucket_end>%s "
                    "AND bucket_end<=%s AND finished_at<=%s",
                    (run["run_id"], start, start, now, now),
                ).fetchone()
                if overlap and overlap["start"] is not None:
                    start = overlap["start"]
                # One bounded chunk per run/poll, continue at the persisted cursor.
                end = min(start + timedelta(minutes=30), now, run["last_window"])

                def record_missing(
                    gap_start: datetime,
                    gap_end: datetime,
                    *,
                    run_id: UUID = run["run_id"],
                    run_config: dict[str, Any] = config,
                    run_state: dict[str, Any] = state,
                ) -> None:
                    missing = {
                        "classification": "unknown",
                        "reason": "missing_finalized_window",
                        "observed": None,
                        "start": gap_start.isoformat(),
                        "end": gap_end.isoformat(),
                    }
                    meta.execute(
                        """INSERT INTO app.detector_windows VALUES
                        (%s,%s,%s,%s,%s,'[]',%s,%s) ON CONFLICT DO NOTHING""",
                        (
                            run_id,
                            gap_start,
                            gap_end,
                            VERSION,
                            Jsonb(run_config),
                            Jsonb([missing]),
                            now,
                        ),
                    )
                    run_state.setdefault("missing_windows", []).append(missing)
                    run_state["missing_windows"] = run_state["missing_windows"][-60:]
                    run_state["last_decisions"] = [missing]

                for row in windows(source, run["run_id"], start, end, now):
                    while start < row["bucket_start"]:
                        gap_end = min(start + timedelta(seconds=30), row["bucket_start"])
                        record_missing(start, gap_end)
                        start = gap_end
                    points = metrics(row)
                    decisions = decide(
                        points,
                        state,
                        row["raw_count"],
                        row["reported_window_output"] == row["emitted"],
                    )
                    # Prefer the already-primary direct duplicate observation when its
                    # correlated intake-count symptom is emitted in the same window.
                    decisions.sort(key=lambda decision: decision.metric != "duplicate_rate")
                    clusters = [
                        cluster
                        for cluster in state.get("clusters", [])
                        if datetime.fromisoformat(cluster["end"]) == row["bucket_start"]
                        and any(
                            d.classification == "real_incident"
                            and d.component == cluster["component"]
                            and d.metric == cluster["metric"]
                            for d in decisions
                        )
                    ]
                    for cluster in clusters:
                        cluster["end"] = row["bucket_end"].isoformat()
                    meta.execute(
                        """INSERT INTO app.detector_windows VALUES
                        (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                        (
                            run["run_id"],
                            row["bucket_start"],
                            row["bucket_end"],
                            VERSION,
                            Jsonb(config),
                            Jsonb(safe_json([p.fact() for p in points])),
                            Jsonb([asdict(d) for d in decisions]),
                            now,
                        ),
                    )
                    for d in decisions:
                        if not d.emit:
                            continue
                        signal = uuid4()
                        dedup = f"{run['run_id']}/{d.component}/{d.metric}/{row['bucket_start']}"
                        domain = source.execute(
                            "SELECT domain FROM observe.components WHERE component_id=%s",
                            (d.component,),
                        ).fetchone()
                        basis = asdict(d) | {
                            "correlation_policy": "shortfall-attribution-v1",
                            "correlation_family": observation_family(d.metric, row),
                            "shortfall_attribution": {
                                key: row[key]
                                for key in (
                                    "eligible",
                                    "output_distinct",
                                    "rejected",
                                    "raw_count",
                                    "raw_distinct",
                                    "validation_count",
                                    "backlog_count",
                                )
                            },
                            "domain": domain["domain"] if domain else "unknown",
                            "config": config,
                            "candidate_metrics": [
                                asdict(x)
                                for x in decisions
                                if x.classification in ("candidate", "real_incident", "false_alarm")
                            ],
                        }
                        meta.execute(
                            """INSERT INTO app.signals
                            (signal_id,source_run_id,component_id,metric_name,window_start,
                            window_end,observed,baseline,threshold,classification,severity,
                            reason_code,metric_source_ids,dedup_key,created_at,basis,threshold_version)
                            VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                            ON CONFLICT(dedup_key) DO NOTHING""",
                            (
                                signal,
                                run["run_id"],
                                d.component,
                                d.metric,
                                row["bucket_start"],
                                row["bucket_end"],
                                d.observed,
                                d.baseline,
                                settings.detect_mad_z,
                                d.classification,
                                d.severity,
                                d.reason,
                                Jsonb(
                                    {
                                        "pipeline_run_id": str(row["pipeline_run_id"]),
                                        "metric_id": str(
                                            next(p.metric_id for p in points if p.name == d.metric)
                                        ),
                                        "stat_id": str(row["stat_id"]),
                                    }
                                ),
                                dedup,
                                now,
                                Jsonb(basis),
                                VERSION,
                            ),
                        )
                        signals += 1
                        if d.classification == "real_incident":
                            edges = source.execute(
                                """SELECT upstream_id,downstream_id
                                    FROM observe.edges WHERE valid_from<=%s AND
                                    (valid_to IS NULL OR valid_to>=%s) LIMIT 200""",
                                (row["bucket_start"], row["bucket_end"]),
                            ).fetchall()
                            cluster = next(
                                (
                                    c
                                    for c in reversed(clusters)
                                    if correlates(c, d.component, d.metric, edges, row=row)
                                ),
                                None,
                            )
                            if cluster is None:
                                incident = uuid4()
                                meta.execute(
                                    """INSERT INTO app.incidents VALUES
                                    (%s,%s,%s,%s,'open',%s,%s)""",
                                    (
                                        incident,
                                        signal,
                                        run["run_id"],
                                        now,
                                        now,
                                        f"{d.component} {d.metric} degradation",
                                    ),
                                )
                                cluster = {
                                    "id": str(incident),
                                    "component": d.component,
                                    "metric": d.metric,
                                    "family": observation_family(d.metric, row),
                                }
                                clusters.append(cluster)
                            assert cluster is not None
                            cluster["end"] = row["bucket_end"].isoformat()
                            meta.execute(
                                "UPDATE app.signals SET correlated_incident_id=%s "
                                "WHERE signal_id=%s",
                                (UUID(cluster["id"]), signal),
                            )
                    state["clusters"] = clusters[-32:]
                    state.pop("cluster", None)
                    start = row["bucket_end"]
                    count += 1
                # Progress over an entirely missing chunk when later finalized evidence exists.
                while start < end:
                    gap_end = min(start + timedelta(seconds=30), end)
                    record_missing(start, gap_end)
                    start = gap_end
                state["source_status"] = (
                    "stale" if now - run["latest"] > timedelta(seconds=90) else "live"
                )
                if saved and saved["cursor_at"] == start and saved["state"] == state:
                    continue
                meta.execute(
                    """INSERT INTO app.monitor_state VALUES(%s,%s,%s,%s,%s)
                    ON CONFLICT(monitor_id) DO UPDATE SET cursor_at=excluded.cursor_at,
                    state=excluded.state,updated_at=excluded.updated_at""",
                    (key, run["run_id"], start, Jsonb(state), now),
                )
    return {"windows": count, "signals": signals, "as_of": now.isoformat()}


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(poll(Settings())))


if __name__ == "__main__":
    main()
