"""Independent reader-only evidence export. No simulator summary calculations imported."""

from __future__ import annotations

import json
import os

import psycopg
from psycopg.rows import dict_row

RECONCILE = """
SELECT p.run_id, p.pipeline_run_id, p.bucket_start, a.version AS transform_version,
 p.input_count, p.output_count, p.rejected_count, p.duplicate_count,
 (SELECT array_agg(DISTINCT source_version) FROM observe.source_events r
  WHERE r.run_id=p.run_id AND r.ingested_at>=p.bucket_start
  AND r.ingested_at<p.bucket_end) AS source_versions,
 (SELECT array_agg(DISTINCT detail_code) FROM observe.validation_results v
  WHERE v.pipeline_run_id=p.pipeline_run_id AND v.outcome='reject') AS rejection_details,
 (SELECT count(*) FROM observe.source_events r WHERE r.run_id=p.run_id
  AND r.ingested_at>=p.bucket_start AND r.ingested_at<p.bucket_end) AS actual_input,
 (SELECT count(*) FROM observe.normalized_events n
  WHERE n.pipeline_run_id=p.pipeline_run_id) AS actual_output,
 (SELECT count(*) FROM observe.validation_results v
  WHERE v.pipeline_run_id=p.pipeline_run_id AND v.outcome='reject') AS actual_rejected,
 (SELECT count(*) FROM observe.validation_results v
  WHERE v.pipeline_run_id=p.pipeline_run_id AND v.outcome='accept') AS actual_accepted,
 (SELECT count(*) FROM observe.validation_results v
  JOIN LATERAL (
   SELECT r.run_id,r.intake_id,r.event_id,r.claimed_status FROM observe.source_events r
   WHERE r.run_id=v.run_id AND r.intake_id=v.intake_id OFFSET 0
  ) r ON true
  WHERE v.pipeline_run_id=p.pipeline_run_id AND v.outcome='accept'
  AND (a.version <> 'v2' OR r.claimed_status <> 'delivered')
  AND EXISTS (SELECT 1 FROM LATERAL (
   SELECT n.intake_id,n.processed_at FROM observe.normalized_events n
   WHERE n.run_id=r.run_id AND n.event_id=r.event_id OFFSET 0
  ) n WHERE n.intake_id<>r.intake_id
   AND n.processed_at<=p.finished_at)) AS actual_duplicates,
 (SELECT count(DISTINCT shipment_id) FROM observe.normalized_events n
  WHERE n.pipeline_run_id=p.pipeline_run_id) AS actual_shipments,
 w.output_rows AS window_output,w.distinct_shipments AS window_shipments,
 w.expected_eligible_count,
 (SELECT value FROM observe.metric_windows m WHERE m.run_id=p.run_id
  AND m.bucket_start=p.bucket_start AND m.metric_name='completeness') AS completeness,
 (SELECT value FROM observe.metric_windows m WHERE m.run_id=p.run_id
  AND m.bucket_start=p.bucket_start AND m.metric_name='error_rate') AS error_rate,
 (SELECT value FROM observe.metric_windows m WHERE m.run_id=p.run_id
  AND m.bucket_start=p.bucket_start AND m.metric_name='filtered_count') AS filtered,
 p.duration_ms, p.status
FROM observe.pipeline_runs p JOIN observe.artifacts a USING(artifact_id)
JOIN observe.window_stats w USING(pipeline_run_id,run_id,bucket_start)
WHERE p.pipeline_run_id=ANY(%s::uuid[])
ORDER BY p.bucket_start,p.run_id
"""


def reconcile(conn: psycopg.Connection[dict]) -> list[dict]:  # type: ignore[type-arg]
    identities = conn.execute(
        "SELECT p.pipeline_run_id FROM observe.pipeline_runs p "
        "JOIN observe.window_stats w USING(pipeline_run_id,run_id,bucket_start) "
        "ORDER BY p.bucket_start,p.run_id,p.pipeline_run_id"
    ).fetchall()
    rows = []
    # Keep each read inside the existing reader statement timeout. All retained
    # windows are still checked, with the caller's read-only snapshot and privileges.
    for offset in range(0, len(identities), 8):
        batch = [row["pipeline_run_id"] for row in identities[offset : offset + 8]]
        rows.extend(conn.execute(RECONCILE, (batch,)).fetchall())
    for row in rows:
        assert row["input_count"] == row["actual_input"]
        assert row["output_count"] == row["actual_output"] == row["window_output"]
        assert row["rejected_count"] == row["actual_rejected"]
        assert row["duplicate_count"] == row["actual_duplicates"]
        assert row["window_shipments"] == row["actual_shipments"]
        assert row["input_count"] == row["actual_accepted"] + row["actual_rejected"]
        assert row["expected_eligible_count"] == (row["actual_accepted"] - row["actual_duplicates"])
        assert row["input_count"] == (
            row["actual_output"]
            + row["actual_rejected"]
            + row["actual_duplicates"]
            + row["filtered"]
        )
        if row["input_count"]:
            assert row["completeness"] == row["actual_output"] / row["actual_input"]
            assert row["error_rate"] == row["actual_rejected"] / row["actual_input"]
    return rows


def main() -> None:
    with psycopg.connect(
        os.environ["LOGIFLOW_READER_DSN"], row_factory=dict_row, connect_timeout=3
    ) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        print(json.dumps({"reconciled_windows": reconcile(conn)}, default=str, indent=2))


if __name__ == "__main__":
    main()
