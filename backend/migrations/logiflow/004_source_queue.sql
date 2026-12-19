-- Operational source queue, available only to the simulator. No evaluator labels.
CREATE TABLE data.source_pending_batches (
 batch_id uuid PRIMARY KEY, run_id uuid NOT NULL REFERENCES data.simulation_runs,
 tick bigint NOT NULL, created_at timestamptz NOT NULL, events jsonb NOT NULL,
 event_count integer NOT NULL CHECK(event_count>=0), delivered_at timestamptz,
 UNIQUE(run_id,tick)
);
GRANT SELECT, INSERT, UPDATE ON data.source_pending_batches TO logiflow_writer;
ALTER TABLE data.source_requests ADD COLUMN backlog_count integer NOT NULL DEFAULT 0
 CHECK(backlog_count>=0);
CREATE OR REPLACE VIEW observe.source_requests WITH (security_barrier=true) AS
SELECT request_id,run_id,component_id,occurred_at,status_code,latency_ms,
 attempted_count,returned_count,retry_no,error_code,backlog_count FROM data.source_requests;
-- Safe type names let tools inspect contract shape without raw payload access.
CREATE OR REPLACE VIEW observe.source_events WITH (security_barrier=true) AS
SELECT intake_id,run_id,event_id,claimed_shipment_ref,claimed_hub_ref,event_at,ingested_at,
 source_version,source_sequence,
 CASE WHEN jsonb_typeof(payload->'status')='string' AND payload->>'status' IN
 ('created','picked_up','in_transit','at_hub','out_for_delivery','delivered')
 THEN payload->>'status' END AS claimed_status,
 jsonb_typeof(payload->'status') AS status_data_type,
 jsonb_typeof(payload->'contract_version') AS contract_data_type
FROM data.raw_tracking_events;

UPDATE data.components SET domain=CASE component_id
 WHEN 'source_api' THEN 'source' WHEN 'raw_ingest' THEN 'ingestion'
 WHEN 'contract_validate' THEN 'contract' WHEN 'normalize_transform' THEN 'transformation'
 WHEN 'tracking_mart' THEN 'data_quality' ELSE domain END;
