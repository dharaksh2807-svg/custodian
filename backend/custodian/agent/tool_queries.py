"""Static SQL templates and typed projections. No caller-provided SQL or identifiers."""

from __future__ import annotations

from typing import Any

LOGS = """SELECT l.log_id,l.occurred_at,l.component_id,l.level,l.event_code,
 l.message AS sanitized_message FROM observe.logs l
 LEFT JOIN observe.pipeline_runs p USING(run_id,pipeline_run_id)
 WHERE l.run_id=%s AND l.component_id=%s AND l.occurred_at<=%s
 AND coalesce(p.bucket_start,l.occurred_at)>=%s
 AND coalesce(p.bucket_end,l.occurred_at)<=%s
 AND (%s::text[]='{}' OR l.level=ANY(%s))
 AND (%s::text[]='{}' OR l.event_code=ANY(%s))
 ORDER BY l.occurred_at,l.log_id LIMIT %s"""
REQUESTS = """WITH scoped AS (
 SELECT * FROM observe.source_requests WHERE run_id=%s AND component_id=%s
 AND occurred_at>=%s AND occurred_at<%s AND occurred_at<=%s
 AND (%s::text IS NULL OR
 (%s='success' AND status_code BETWEEN 200 AND 299) OR
 (%s='4xx' AND status_code BETWEEN 400 AND 499) OR
 (%s='429' AND status_code=429) OR (%s='5xx' AND status_code>=500)))
 SELECT count(*) AS total,
 (SELECT jsonb_object_agg(status_code,n) FROM
  (SELECT status_code,count(*) n FROM scoped GROUP BY status_code) s) AS statuses,
 count(*) FILTER(WHERE status_code=429)::float/nullif(count(*),0) AS rate_429,
 count(*) FILTER(WHERE retry_no>0) AS retries,avg(latency_ms)::float AS latency_ms,
 (SELECT request_id FROM scoped WHERE status_code=429 ORDER BY occurred_at,request_id LIMIT 1)
 AS record_id,
 (SELECT occurred_at FROM scoped WHERE status_code=429 ORDER BY occurred_at,request_id LIMIT 1)
 AS first_429_at,
 ARRAY(SELECT request_id FROM scoped ORDER BY occurred_at,request_id LIMIT %s)
 AS sample_request_ids FROM scoped"""
CHANGES = """SELECT c.change_id,c.effective_at,c.component_id,c.previous_artifact_id,
 c.artifact_id,a.version,a.sha256,a.sanitized_diff,
 previous.sanitized_diff AS previous_manifest,previous.sha256 AS previous_sha256
 FROM observe.changes c
 JOIN observe.artifacts a USING(artifact_id)
 LEFT JOIN observe.artifacts previous ON previous.artifact_id=c.previous_artifact_id
 WHERE c.run_id=%s AND c.component_id=%s AND c.effective_at>=%s AND c.effective_at<%s
 AND c.effective_at<=%s AND (%s::text IS NULL OR a.artifact_kind=%s)
 ORDER BY c.effective_at,c.change_id LIMIT %s"""
EDGES = """SELECT edge_id,upstream_id,downstream_id,valid_from,valid_to,relation
 FROM observe.edges WHERE valid_from<=%s AND (valid_to IS NULL OR valid_to>%s)
 ORDER BY upstream_id,downstream_id,edge_id LIMIT 201"""
SAMPLES_RAW = """SELECT r.intake_id AS record_id,r.intake_id,r.event_id,
 r.claimed_shipment_ref AS shipment_ref,r.event_at,r.ingested_at,
 r.claimed_status AS status,r.source_version,r.status_data_type,r.contract_data_type
 FROM observe.source_events r
 WHERE r.run_id=%s AND r.ingested_at>=%s AND r.ingested_at<%s AND r.ingested_at<=%s
 AND (%s::text IS NULL OR r.claimed_shipment_ref=%s)
 ORDER BY r.ingested_at,r.source_sequence,r.intake_id LIMIT %s"""
SAMPLES_NORMALIZED = """SELECT n.normalized_id AS record_id,r.intake_id,r.event_id,
 n.shipment_id::text AS shipment_ref,n.event_at,r.ingested_at,
 n.normalized_status AS status,r.source_version,r.status_data_type,r.contract_data_type
 FROM observe.normalized_events n
 JOIN observe.source_events r USING(run_id,intake_id)
 JOIN observe.pipeline_runs p USING(run_id,pipeline_run_id)
 WHERE n.run_id=%s AND p.bucket_start>=%s AND p.bucket_end<=%s AND p.finished_at<=%s
 AND (%s::text IS NULL OR n.shipment_id::text=%s)
 ORDER BY n.event_at,r.source_sequence,n.normalized_id LIMIT %s"""
SAMPLES_MART = """WITH parameters AS (
 SELECT %s::uuid AS run_id,%s::timestamptz AS start_at,%s::timestamptz AS end_at,
 %s::timestamptz AS cutoff_at,%s::text AS shipment_filter,%s::text AS shipment_filter_again),
 affected AS (
 SELECT DISTINCT n.shipment_id FROM observe.normalized_events n
 JOIN observe.pipeline_runs p USING(run_id,pipeline_run_id) CROSS JOIN parameters scope
 WHERE n.run_id=scope.run_id AND p.bucket_start>=scope.start_at
 AND p.bucket_end<=scope.end_at AND p.finished_at<=scope.cutoff_at
 AND (scope.shipment_filter IS NULL OR n.shipment_id::text=scope.shipment_filter_again)),
 scoped AS (
 SELECT n.normalized_id AS record_id,r.intake_id,r.event_id,
 n.shipment_id::text AS shipment_ref,n.event_at,r.ingested_at,
 n.normalized_status AS status,r.source_version,r.status_data_type,r.contract_data_type,
 n.processed_at,r.source_sequence
 FROM observe.normalized_events n JOIN affected USING(shipment_id)
 JOIN observe.source_events r USING(run_id,intake_id)
 JOIN observe.pipeline_runs p USING(run_id,pipeline_run_id) CROSS JOIN parameters scope
 WHERE n.run_id=scope.run_id AND p.bucket_end<=scope.end_at AND p.finished_at<=scope.cutoff_at)
 SELECT DISTINCT ON (shipment_ref) record_id,intake_id,event_id,shipment_ref,event_at,
 ingested_at,status,source_version,status_data_type,contract_data_type FROM scoped
 ORDER BY shipment_ref,(status='delivered') DESC,
 CASE WHEN status='delivered' THEN processed_at END ASC,
 CASE WHEN status='delivered' THEN source_sequence END ASC,
 event_at DESC,source_sequence DESC,record_id DESC LIMIT %s
"""


def counts(row: dict[str, Any], stage_a: str, stage_b: str) -> dict[str, Any]:
    stages = {
        "raw": row["raw_count"],
        "accepted": row["accepted"],
        "eligible": row["eligible"],
        "normalized": row["output_distinct"],
        "shipments": row["shipments"],
    }
    return {
        "kind": "count",
        "pipeline_run_id": row["pipeline_run_id"],
        "upstream_count": stages[stage_a],
        "downstream_count": stages[stage_b],
        "distinct_count": row["output_distinct"],
        "rejected_count": row["rejected"],
        "duplicate_count": row["raw_count"] - row["raw_distinct"],
        "backlog_count": max(row["backlog_count"], row["raw_count"] - row["validation_count"]),
        "accepted_count": row["accepted"],
        "filtered_or_unemitted_count": row["eligible"] - row["output_distinct"],
        "delta": stages[stage_b] - stages[stage_a],
        "expected_reconciliation": row["raw_count"] == row["accepted"] + row["rejected"]
        and row["reported_window_output"] == row["emitted"],
        "reported_window_output": row["reported_window_output"],
    }


RUNS = """SELECT pipeline_run_id,component_id,artifact_id,bucket_start,bucket_end,status,
 input_count,output_count,rejected_count,duplicate_count,backlog_count,duration_ms
 FROM observe.pipeline_runs WHERE run_id=%s AND component_id=%s AND bucket_start>=%s
 AND bucket_end<=%s AND finished_at<=%s AND status<>'running'
 AND (%s::text IS NULL OR status=%s)
 ORDER BY bucket_start,pipeline_run_id LIMIT %s"""

QUALITY_CONTRACT = """SELECT p.pipeline_run_id,
 CASE %s WHEN 'status' THEN coalesce(r.claimed_status,'unavailable')
 WHEN 'component' THEN 'contract_validate' ELSE 'contract' END AS "group",
 count(DISTINCT r.intake_id) AS total,
 count(DISTINCT r.intake_id) FILTER(WHERE v.outcome='reject') AS violations,
 (array_agg(DISTINCT v.intake_id) FILTER(WHERE v.outcome='reject'))[1:3] AS sample_ids,
 array_agg(DISTINCT v.detail_code) FILTER(WHERE v.detail_code IS NOT NULL) AS detail_codes
 FROM observe.pipeline_runs p
 JOIN LATERAL (
  SELECT * FROM observe.validation_results v
  WHERE v.run_id=p.run_id AND v.pipeline_run_id=p.pipeline_run_id OFFSET 0
 ) v ON true
 JOIN LATERAL (
  SELECT intake_id,claimed_status FROM observe.source_events r
  WHERE r.run_id=p.run_id AND r.intake_id=v.intake_id OFFSET 0
 ) r ON true
 WHERE p.run_id=%s AND p.component_id='normalize_transform' AND p.bucket_start>=%s
 AND p.bucket_end<=%s AND p.finished_at<=%s AND p.status<>'running'
 GROUP BY p.pipeline_run_id,p.bucket_start,2
 ORDER BY p.bucket_start,2,p.pipeline_run_id LIMIT %s"""
QUALITY_DUPLICATE = """SELECT p.pipeline_run_id,
 CASE %s WHEN 'status' THEN coalesce(r.claimed_status,'unavailable')
 WHEN 'component' THEN 'raw_ingest' ELSE 'duplicate' END AS "group",
 count(*) AS total,count(*)-count(DISTINCT r.event_id) AS violations,
 min(r.ingested_at) FILTER(WHERE r.event_ordinal>1) AS first_violation_at
 FROM observe.pipeline_runs p JOIN LATERAL (
 SELECT r.*,row_number() OVER(PARTITION BY event_id
 ORDER BY ingested_at,source_sequence,intake_id) AS event_ordinal
 FROM observe.source_events r WHERE r.run_id=p.run_id
 AND r.ingested_at>=p.bucket_start AND r.ingested_at<p.bucket_end OFFSET 0) r ON true
 WHERE p.run_id=%s AND p.component_id='normalize_transform' AND p.bucket_start>=%s
 AND p.bucket_end<=%s AND p.finished_at<=%s AND p.status<>'running'
 GROUP BY p.pipeline_run_id,p.bucket_start,2
 ORDER BY p.bucket_start,2,p.pipeline_run_id LIMIT %s"""
QUALITY_SEQUENCE = """WITH scope AS (
 SELECT %s::uuid AS run_id,%s::timestamptz AS cutoff,%s::text AS grouping,
 %s::uuid AS selected_run,%s::timestamptz AS start_at,%s::timestamptz AS end_at,
 %s::timestamptz AS finished_cutoff,%s::int AS row_limit
), selected AS MATERIALIZED (
 SELECT p.* FROM observe.pipeline_runs p,scope s
 WHERE p.run_id=s.selected_run AND p.bucket_start>=s.start_at
 AND p.bucket_end<=s.end_at AND p.finished_at<=s.finished_cutoff AND p.status<>'running'
), shipments AS MATERIALIZED (
 SELECT DISTINCT n.shipment_id FROM selected p,scope s,
 LATERAL (SELECT shipment_id FROM observe.normalized_events n
 WHERE n.run_id=s.run_id AND n.pipeline_run_id=p.pipeline_run_id
 AND n.processed_at<=s.cutoff OFFSET 0) n
), ordered AS (
 SELECT n.pipeline_run_id,n.shipment_id,n.normalized_status,
 array_position(ARRAY['created','picked_up','in_transit','at_hub','out_for_delivery',
 'delivered'],n.normalized_status) AS rank,
 lag(array_position(ARRAY['created','picked_up','in_transit','at_hub','out_for_delivery',
 'delivered'],n.normalized_status)) OVER
 (PARTITION BY n.shipment_id ORDER BY n.event_at,r.source_sequence,n.normalized_id) AS prior
 FROM shipments t,scope s,
 LATERAL (SELECT * FROM observe.normalized_events n
 WHERE n.run_id=s.run_id AND n.shipment_id=t.shipment_id
 AND n.processed_at<=s.cutoff OFFSET 0) n,
 LATERAL (SELECT source_sequence FROM observe.source_events r
 WHERE r.run_id=n.run_id AND r.intake_id=n.intake_id OFFSET 0) r
)
 SELECT p.pipeline_run_id,
 CASE s.grouping WHEN 'status' THEN o.normalized_status
 WHEN 'component' THEN 'tracking_mart' ELSE 'sequence' END AS "group",
 count(DISTINCT shipment_id) AS total,
 count(DISTINCT shipment_id) FILTER(WHERE rank<prior) AS violations,
 (array_agg(DISTINCT shipment_id) FILTER(WHERE rank<prior))[1:3] AS sample_ids
 FROM ordered o JOIN selected p USING(pipeline_run_id) CROSS JOIN scope s
 GROUP BY p.pipeline_run_id,p.bucket_start,2
 ORDER BY p.bucket_start,2,p.pipeline_run_id LIMIT (SELECT row_limit FROM scope)"""


CONTRACTS = """SELECT o.*,p.bucket_start,p.bucket_end,c.component_id,c.change_id,
 c.effective_at,c.artifact_id,c.previous_artifact_id,a.sanitized_diff AS producer_manifest,
 previous.sanitized_diff AS previous_manifest
 FROM observe.contract_observations o
 JOIN observe.pipeline_runs p USING(run_id,pipeline_run_id)
 JOIN LATERAL (SELECT * FROM observe.changes changes
  WHERE changes.run_id=p.run_id AND changes.component_id=%s
   AND changes.effective_at<=p.bucket_start
  ORDER BY changes.effective_at DESC,changes.change_id LIMIT 1) c ON true
 JOIN observe.artifacts a ON a.artifact_id=c.artifact_id
 LEFT JOIN observe.artifacts previous ON previous.artifact_id=c.previous_artifact_id
 WHERE c.artifact_id=o.producer_artifact_id AND p.run_id=%s
 AND p.bucket_start>=%s AND p.bucket_end<=%s AND p.finished_at<=%s
 ORDER BY p.bucket_start DESC,p.pipeline_run_id LIMIT %s"""

MAPPINGS = """SELECT p.pipeline_run_id AS record_id,p.pipeline_run_id,p.component_id,
 p.bucket_start,p.bucket_end,p.artifact_id,c.contract_id,c.contract_version,
 c.authority_ref,c.authority_role,c.issued_at,c.valid_from,c.expected_mapping,c.expected_sha256,
 jsonb_object_agg(o.claimed_status,o.counts) AS observed_counts,
 sum(o.total)::integer AS total,sum(o.mismatches)::integer AS mismatch_count,
 min(o.first_violation_at) AS first_violation_at
 FROM observe.pipeline_runs p
 JOIN LATERAL (SELECT * FROM observe.mapping_contracts c
 WHERE c.component_id=p.component_id AND c.valid_from<=p.bucket_start AND c.issued_at<=%s
 ORDER BY c.valid_from DESC LIMIT 1) c ON true
 JOIN LATERAL (
 SELECT pairs.claimed_status,jsonb_object_agg(pairs.normalized_status,pairs.n) AS counts,
 sum(pairs.n) AS total,
 sum(pairs.n) FILTER(WHERE pairs.normalized_status IS DISTINCT FROM
 c.expected_mapping->>pairs.claimed_status) AS mismatches,
 min(pairs.first_at) FILTER(WHERE pairs.normalized_status IS DISTINCT FROM
 c.expected_mapping->>pairs.claimed_status) AS first_violation_at
 FROM (SELECT r.claimed_status,n.normalized_status,count(*) AS n,min(r.ingested_at) AS first_at
 FROM observe.normalized_events n JOIN LATERAL (
 SELECT claimed_status,ingested_at FROM observe.source_events r
 WHERE r.run_id=p.run_id AND r.intake_id=n.intake_id OFFSET 0) r ON true
 WHERE n.run_id=p.run_id AND n.pipeline_run_id=p.pipeline_run_id AND n.processed_at<=%s
 GROUP BY r.claimed_status,n.normalized_status) pairs
 GROUP BY pairs.claimed_status) o ON true
 WHERE p.run_id=%s AND p.component_id=%s AND p.bucket_start>=%s AND p.bucket_end<=%s
 AND p.finished_at<=%s AND p.status<>'running'
 GROUP BY p.pipeline_run_id,p.component_id,p.bucket_start,p.bucket_end,p.artifact_id,
 c.contract_id,c.contract_version,c.authority_ref,c.authority_role,c.issued_at,c.valid_from,
 c.expected_mapping,c.expected_sha256
 ORDER BY p.bucket_start DESC,p.pipeline_run_id LIMIT %s"""
