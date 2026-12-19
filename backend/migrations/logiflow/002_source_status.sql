-- A bounded canonical source status helps investigators compare accepted intake
-- with transformation output, while withholding arbitrary JSON/text payloads.
CREATE OR REPLACE VIEW observe.source_events WITH (security_barrier=true) AS
SELECT intake_id, run_id, event_id, claimed_shipment_ref, claimed_hub_ref,
 event_at, ingested_at, source_version, source_sequence,
 CASE WHEN jsonb_typeof(payload->'status')='string' AND payload->>'status' IN
 ('created','picked_up','in_transit','at_hub','out_for_delivery','delivered')
 THEN payload->>'status' END AS claimed_status
FROM data.raw_tracking_events;
