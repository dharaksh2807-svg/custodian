"""Fixed, reader-only observation queries shared by detector and tool gateway."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

# Every aggregate is at event/intake grain unless explicitly shipment-grain.
# Prior normalized identity is excluded from expected NEW eligible output.
WINDOWS = """
SELECT p.*, r.raw_count, r.raw_distinct, v.rejected, v.accepted,
 v.eligible, v.validation_count, v.reject_ids, v.reject_details,
 n.emitted, n.output_distinct, n.shipments,
 (SELECT max(last.event_at) FROM observe.normalized_events last
 WHERE last.run_id=p.run_id AND last.processed_at<=p.finished_at) AS latest_event,
 q.inspected, q.invalid_shipments,
 (SELECT count(*) FROM observe.pipeline_runs attempted WHERE attempted.run_id=p.run_id
 AND attempted.bucket_start=p.bucket_start AND attempted.finished_at<=p.finished_at
 AND attempted.status<>'running') AS attempted_runs,
 (SELECT count(*) FROM observe.pipeline_runs failed WHERE failed.run_id=p.run_id
 AND failed.bucket_start=p.bucket_start AND failed.finished_at<=p.finished_at
 AND failed.status='failed') AS failed_runs,
 s.attempts, s.successes, s.throttled, s.attempted_records, s.returned_records,
 s.latency, s.request_ids, s.source_backlog, w.stat_id, w.output_rows AS reported_window_output,
 w.expected_eligible_count AS reported_eligible
FROM observe.pipeline_runs p
LEFT JOIN observe.window_stats w USING(run_id,pipeline_run_id,bucket_start)
CROSS JOIN LATERAL (
 SELECT count(*) AS raw_count,count(DISTINCT event_id) AS raw_distinct
 FROM observe.source_events r WHERE r.run_id=p.run_id
 AND r.ingested_at>=p.bucket_start AND r.ingested_at<p.bucket_end
) r
CROSS JOIN LATERAL (
 SELECT count(DISTINCT v.intake_id) FILTER(WHERE outcome='reject') AS rejected,
 count(DISTINCT v.intake_id) FILTER(WHERE outcome='accept') AS accepted,
 count(DISTINCT v.intake_id) AS validation_count,
 (array_agg(DISTINCT v.intake_id) FILTER(WHERE outcome='reject'))[1:3] AS reject_ids,
 array_agg(DISTINCT v.detail_code) FILTER(WHERE outcome='reject') AS reject_details,
 count(DISTINCT r.event_id) FILTER(WHERE outcome='accept' AND NOT EXISTS (
  SELECT 1 FROM observe.normalized_events prior WHERE prior.run_id=p.run_id
  AND prior.event_id=r.event_id AND prior.processed_at<p.started_at)) AS eligible
 FROM observe.validation_results v
 JOIN LATERAL (
  SELECT intake_id,event_id FROM observe.source_events r
  WHERE r.run_id=p.run_id AND r.intake_id=v.intake_id OFFSET 0
 ) r ON true
 WHERE v.run_id=p.run_id AND v.pipeline_run_id=p.pipeline_run_id
) v
CROSS JOIN LATERAL (
 SELECT count(*) AS emitted,count(DISTINCT event_id) AS output_distinct,
 count(DISTINCT shipment_id) AS shipments,max(event_at) AS latest_event
 FROM observe.normalized_events n WHERE n.run_id=p.run_id
 AND n.pipeline_run_id=p.pipeline_run_id
) n
CROSS JOIN LATERAL (
 WITH ordered AS (
 SELECT n.shipment_id,n.pipeline_run_id,
 array_position(ARRAY['created','picked_up','in_transit','at_hub',
 'out_for_delivery','delivered'],n.normalized_status) AS rank,
 lag(array_position(ARRAY['created','picked_up','in_transit','at_hub',
 'out_for_delivery','delivered'],n.normalized_status)) OVER
 (PARTITION BY n.shipment_id ORDER BY n.event_at,r.source_sequence,n.normalized_id) AS prior
 FROM (SELECT DISTINCT shipment_id FROM observe.normalized_events affected
  WHERE affected.run_id=p.run_id AND affected.pipeline_run_id=p.pipeline_run_id) affected
 JOIN LATERAL (
  SELECT * FROM observe.normalized_events n
  WHERE n.run_id=p.run_id AND n.shipment_id=affected.shipment_id
  AND n.processed_at<=p.finished_at OFFSET 0
 ) n ON true
 JOIN LATERAL (
  SELECT source_sequence FROM observe.source_events r
  WHERE r.run_id=p.run_id AND r.intake_id=n.intake_id OFFSET 0
 ) r ON true)
 SELECT count(DISTINCT shipment_id) AS inspected,
 count(DISTINCT shipment_id) FILTER(WHERE rank<prior) AS invalid_shipments
 FROM ordered WHERE pipeline_run_id=p.pipeline_run_id
) q
CROSS JOIN LATERAL (
 SELECT count(*) AS attempts,count(*) FILTER(WHERE status_code BETWEEN 200 AND 299) AS successes,
 count(*) FILTER(WHERE status_code=429) AS throttled,sum(attempted_count) AS attempted_records,
 sum(returned_count) AS returned_records,avg(latency_ms) AS latency,
 array_agg(request_id ORDER BY occurred_at,request_id) AS request_ids,
 (array_agg(backlog_count ORDER BY occurred_at DESC,retry_no DESC,request_id DESC))[1]
 AS source_backlog
 FROM observe.source_requests s WHERE s.run_id=p.run_id
 AND s.occurred_at>=p.bucket_start AND s.occurred_at<p.bucket_end
) s
WHERE p.component_id='normalize_transform' AND p.run_id=%s
AND p.bucket_start>=%s AND p.bucket_end<=%s
AND p.finished_at<=%s AND p.status<>'running'
ORDER BY p.bucket_start,p.pipeline_run_id LIMIT 61
"""


def connect(dsn: str) -> psycopg.Connection[dict[str, Any]]:
    conn = psycopg.connect(
        dsn,
        row_factory=dict_row,
        connect_timeout=2,
        options="-c statement_timeout=2000 -c lock_timeout=500 -c work_mem=4MB -c jit=off",
    )
    conn.read_only = True
    conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
    return conn


def windows(
    conn: psycopg.Connection[dict[str, Any]],
    run: UUID,
    start: datetime,
    end: datetime,
    cutoff: datetime,
) -> list[dict[str, Any]]:
    return conn.execute(WINDOWS, (run, start, end, cutoff)).fetchall()
