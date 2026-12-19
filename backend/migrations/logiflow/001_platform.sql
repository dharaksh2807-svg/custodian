CREATE SCHEMA data;

CREATE SCHEMA observe;

REVOKE ALL ON SCHEMA public FROM PUBLIC;

CREATE TABLE data.simulation_runs (
    run_id uuid PRIMARY KEY,
    seed bigint NOT NULL,
    anchor_at timestamptz NOT NULL,
    started_at timestamptz NOT NULL,
    ended_at timestamptz,
    dataset_version text NOT NULL,
    status text NOT NULL CHECK(status IN ('running','stopped')),
    CHECK(ended_at IS NULL OR ended_at >= started_at)
);

CREATE INDEX simulation_runs_idx_0 ON data.simulation_runs (started_at DESC);

CREATE TABLE data.hubs (
    hub_id text PRIMARY KEY,
    name text NOT NULL,
    region text NOT NULL
);

CREATE TABLE data.shipments (
    shipment_id uuid PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES data.simulation_runs,
    origin_hub text NOT NULL REFERENCES data.hubs,
    destination_hub text NOT NULL REFERENCES data.hubs,
    created_at timestamptz NOT NULL,
    promised_at timestamptz NOT NULL CHECK(promised_at >= created_at),
    service_level text NOT NULL CHECK(service_level IN ('standard','express')),
    synthetic_route text NOT NULL,
    UNIQUE(run_id,shipment_id)
);

CREATE INDEX shipments_idx_0 ON data.shipments (run_id,created_at);

CREATE INDEX shipments_idx_1 ON data.shipments (origin_hub);

CREATE INDEX shipments_idx_2 ON data.shipments (destination_hub);

CREATE TABLE data.components (
    component_id text PRIMARY KEY,
    domain text NOT NULL,
    display_name text NOT NULL,
    kind text NOT NULL CHECK(kind IN ('source','pipeline','store','metric')),
    active boolean NOT NULL
);

CREATE INDEX components_idx_0 ON data.components (domain);

CREATE TABLE data.dependency_edges (
    edge_id uuid PRIMARY KEY,
    upstream_id text NOT NULL REFERENCES data.components,
    downstream_id text NOT NULL REFERENCES data.components,
    valid_from timestamptz NOT NULL,
    valid_to timestamptz,
    relation text NOT NULL,
    CHECK(upstream_id <> downstream_id),
    CHECK(valid_to > valid_from),
    UNIQUE(upstream_id,downstream_id,valid_from)
);

CREATE INDEX dependency_edges_idx_0 ON data.dependency_edges (upstream_id,valid_from);

CREATE INDEX dependency_edges_idx_1 ON data.dependency_edges (downstream_id,valid_from);

CREATE TABLE data.artifacts (
    artifact_id uuid PRIMARY KEY,
    component_id text NOT NULL REFERENCES data.components,
    artifact_kind text NOT NULL CHECK(artifact_kind IN ('contract','transform','config')),
    version text NOT NULL,
    sha256 char(64) NOT NULL,
    sanitized_diff text,
    approved_sql_key text,
    created_at timestamptz NOT NULL,
    UNIQUE(component_id,version,artifact_kind)
);

CREATE INDEX artifacts_idx_0 ON data.artifacts (component_id,created_at);

CREATE TABLE data.changes (
    change_id uuid PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES data.simulation_runs,
    component_id text NOT NULL REFERENCES data.components,
    previous_artifact_id uuid REFERENCES data.artifacts,
    artifact_id uuid NOT NULL REFERENCES data.artifacts,
    effective_at timestamptz NOT NULL,
    description text NOT NULL
);

CREATE INDEX changes_idx_0 ON data.changes (run_id,component_id,effective_at);

CREATE TABLE data.raw_tracking_events (
    intake_id uuid PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES data.simulation_runs,
    event_id uuid NOT NULL,
    claimed_shipment_ref text NOT NULL,
    claimed_hub_ref text NOT NULL,
    event_at timestamptz NOT NULL,
    ingested_at timestamptz NOT NULL CHECK(ingested_at >= event_at),
    source_version text NOT NULL,
    payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object'),
    source_sequence bigint NOT NULL CHECK(source_sequence >= 0),
    UNIQUE(run_id,source_sequence),
    UNIQUE(run_id,intake_id)
);

CREATE INDEX raw_tracking_events_idx_0 ON data.raw_tracking_events (run_id,ingested_at);

CREATE INDEX raw_tracking_events_idx_1 ON data.raw_tracking_events (run_id,event_id);

CREATE INDEX raw_tracking_events_idx_2 ON data.raw_tracking_events (run_id,claimed_shipment_ref);

CREATE TABLE data.source_requests (
    request_id uuid PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES data.simulation_runs,
    component_id text NOT NULL REFERENCES data.components,
    occurred_at timestamptz NOT NULL,
    status_code integer NOT NULL CHECK(status_code BETWEEN 100 AND 599),
    latency_ms integer NOT NULL CHECK (latency_ms >= 0),
    attempted_count integer NOT NULL CHECK (attempted_count >= 0),
    returned_count integer NOT NULL CHECK (returned_count >= 0),
    retry_no integer NOT NULL CHECK (retry_no >= 0),
    error_code text,
    CHECK(returned_count <= attempted_count)
);

CREATE INDEX source_requests_idx_0 ON data.source_requests (run_id,component_id,occurred_at);

CREATE TABLE data.pipeline_runs (
    pipeline_run_id uuid PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES data.simulation_runs,
    component_id text NOT NULL REFERENCES data.components,
    artifact_id uuid NOT NULL REFERENCES data.artifacts,
    bucket_start timestamptz NOT NULL,
    bucket_end timestamptz NOT NULL CHECK(bucket_end > bucket_start),
    started_at timestamptz NOT NULL,
    finished_at timestamptz,
    status text NOT NULL CHECK(status IN ('running','succeeded','partial','failed')),
    input_count integer NOT NULL CHECK (input_count >= 0),
    output_count integer NOT NULL CHECK (output_count >= 0),
    rejected_count integer NOT NULL CHECK (rejected_count >= 0),
    duplicate_count integer NOT NULL CHECK (duplicate_count >= 0),
    backlog_count integer NOT NULL CHECK (backlog_count >= 0),
    duration_ms integer CHECK(duration_ms >= 0),
    UNIQUE(run_id,component_id,bucket_start),
    UNIQUE(run_id,pipeline_run_id),
    CHECK(finished_at >= started_at),
    CHECK(output_count+rejected_count+duplicate_count+backlog_count <= input_count)
);

CREATE INDEX pipeline_runs_idx_0 ON data.pipeline_runs (run_id,component_id,bucket_start DESC);

CREATE INDEX pipeline_runs_idx_1 ON data.pipeline_runs (status);

CREATE TABLE data.validation_results (
    validation_id uuid PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES data.simulation_runs,
    pipeline_run_id uuid NOT NULL,
    intake_id uuid NOT NULL,
    rule_code text NOT NULL,
    outcome text NOT NULL CHECK(outcome IN ('accept','reject','warn')),
    detail_code text,
    observed_at timestamptz NOT NULL,
    UNIQUE(pipeline_run_id,intake_id,rule_code),
    FOREIGN KEY(run_id,pipeline_run_id) REFERENCES data.pipeline_runs(run_id,pipeline_run_id),
    FOREIGN KEY(run_id,intake_id) REFERENCES data.raw_tracking_events(run_id,intake_id)
);

CREATE INDEX validation_results_idx_0 ON data.validation_results (run_id,observed_at);

CREATE INDEX validation_results_idx_1 ON data.validation_results (pipeline_run_id,outcome);

CREATE TABLE data.normalized_events (
    normalized_id uuid PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES data.simulation_runs,
    event_id uuid NOT NULL,
    intake_id uuid NOT NULL UNIQUE,
    shipment_id uuid NOT NULL,
    hub_id text NOT NULL REFERENCES data.hubs,
    pipeline_run_id uuid NOT NULL,
    event_at timestamptz NOT NULL,
    normalized_status text NOT NULL CHECK(normalized_status IN ('created','picked_up','in_transit','at_hub','out_for_delivery','delivered')),
    processed_at timestamptz NOT NULL,
    UNIQUE(run_id,event_id),
    UNIQUE(run_id,normalized_id),
    FOREIGN KEY(run_id,intake_id) REFERENCES data.raw_tracking_events(run_id,intake_id),
    FOREIGN KEY(run_id,shipment_id) REFERENCES data.shipments(run_id,shipment_id),
    FOREIGN KEY(run_id,pipeline_run_id) REFERENCES data.pipeline_runs(run_id,pipeline_run_id)
);

CREATE INDEX normalized_events_idx_0 ON data.normalized_events (run_id,shipment_id,event_at);

CREATE INDEX normalized_events_idx_1 ON data.normalized_events (pipeline_run_id);

CREATE TABLE data.mart_shipment_status (
    shipment_id uuid PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES data.simulation_runs,
    last_normalized_id uuid NOT NULL,
    current_status text NOT NULL CHECK(current_status IN ('created','picked_up','in_transit','at_hub','out_for_delivery','delivered')),
    event_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL,
    pipeline_run_id uuid NOT NULL,
    delivered_at timestamptz,
    is_late boolean NOT NULL,
    FOREIGN KEY(run_id,shipment_id) REFERENCES data.shipments(run_id,shipment_id),
    FOREIGN KEY(run_id,last_normalized_id) REFERENCES data.normalized_events(run_id,normalized_id),
    FOREIGN KEY(run_id,pipeline_run_id) REFERENCES data.pipeline_runs(run_id,pipeline_run_id)
);

CREATE INDEX mart_shipment_status_idx_0 ON data.mart_shipment_status (run_id,current_status);

CREATE INDEX mart_shipment_status_idx_1 ON data.mart_shipment_status (run_id,updated_at);

CREATE TABLE data.mart_window_stats (
    stat_id uuid PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES data.simulation_runs,
    pipeline_run_id uuid NOT NULL,
    component_id text NOT NULL REFERENCES data.components,
    bucket_start timestamptz NOT NULL,
    output_rows integer NOT NULL CHECK (output_rows >= 0),
    distinct_shipments integer NOT NULL CHECK (distinct_shipments >= 0),
    invalid_sequence_count integer NOT NULL CHECK (invalid_sequence_count >= 0),
    expected_eligible_count integer NOT NULL CHECK (expected_eligible_count >= 0),
    payload_hash char(64) NOT NULL,
    UNIQUE(run_id,component_id,bucket_start),
    FOREIGN KEY(run_id,pipeline_run_id) REFERENCES data.pipeline_runs(run_id,pipeline_run_id)
);

CREATE INDEX mart_window_stats_idx_0 ON data.mart_window_stats (run_id,bucket_start);

CREATE TABLE data.logs (
    log_id uuid PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES data.simulation_runs,
    component_id text NOT NULL REFERENCES data.components,
    pipeline_run_id uuid,
    occurred_at timestamptz NOT NULL,
    level text NOT NULL CHECK(level IN ('info','warn','error')),
    event_code text NOT NULL,
    message text NOT NULL,
    attributes jsonb NOT NULL CHECK(jsonb_typeof(attributes)='object'),
    FOREIGN KEY(run_id,pipeline_run_id) REFERENCES data.pipeline_runs(run_id,pipeline_run_id)
);

CREATE INDEX logs_idx_0 ON data.logs (run_id,component_id,occurred_at);

CREATE INDEX logs_idx_1 ON data.logs (pipeline_run_id);

CREATE TABLE data.metric_windows (
    metric_id uuid PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES data.simulation_runs,
    component_id text NOT NULL REFERENCES data.components,
    bucket_start timestamptz NOT NULL,
    bucket_end timestamptz NOT NULL CHECK(bucket_end > bucket_start),
    metric_name text NOT NULL CHECK(metric_name IN ('input_count','output_count','rejected_count','duplicate_count','filtered_count','duration_ms','freshness_sec','completeness','error_rate')),
    value double precision NOT NULL CHECK(value >= 0 AND value < 'Infinity'::float8),
    numerator double precision CHECK(numerator >= 0 AND numerator < 'Infinity'::float8),
    denominator double precision CHECK(denominator > 0 AND denominator < 'Infinity'::float8),
    unit text NOT NULL,
    finalized_at timestamptz NOT NULL,
    quality text NOT NULL CHECK(quality IN ('complete','partial')),
    UNIQUE(run_id,component_id,metric_name,bucket_start),
    CHECK(metric_name NOT IN ('completeness','error_rate') OR value <= 1)
);

CREATE INDEX metric_windows_idx_0 ON data.metric_windows (run_id,component_id,metric_name,bucket_start DESC);

CREATE VIEW observe.shipments WITH (security_barrier=true) AS SELECT shipment_id, run_id, origin_hub, destination_hub, created_at, promised_at, service_level, synthetic_route FROM data.shipments;

CREATE VIEW observe.components WITH (security_barrier=true) AS SELECT component_id, domain, display_name, kind, active FROM data.components;

CREATE VIEW observe.artifacts WITH (security_barrier=true) AS SELECT artifact_id, component_id, artifact_kind, version, sanitized_diff, approved_sql_key, created_at FROM data.artifacts;

CREATE VIEW observe.changes WITH (security_barrier=true) AS SELECT change_id, run_id, component_id, previous_artifact_id, artifact_id, effective_at, description FROM data.changes;

CREATE VIEW observe.source_requests WITH (security_barrier=true) AS SELECT request_id, run_id, component_id, occurred_at, status_code, latency_ms, attempted_count, returned_count, retry_no, error_code FROM data.source_requests;

CREATE VIEW observe.pipeline_runs WITH (security_barrier=true) AS SELECT pipeline_run_id, run_id, component_id, artifact_id, bucket_start, bucket_end, started_at, finished_at, status, input_count, output_count, rejected_count, duplicate_count, backlog_count, duration_ms FROM data.pipeline_runs;

CREATE VIEW observe.validation_results WITH (security_barrier=true) AS SELECT validation_id, run_id, pipeline_run_id, intake_id, rule_code, outcome, detail_code, observed_at FROM data.validation_results;

CREATE VIEW observe.normalized_events WITH (security_barrier=true) AS SELECT normalized_id, run_id, event_id, intake_id, shipment_id, hub_id, pipeline_run_id, event_at, normalized_status, processed_at FROM data.normalized_events;

CREATE VIEW observe.logs WITH (security_barrier=true) AS SELECT log_id, run_id, component_id, pipeline_run_id, occurred_at, level, event_code, message, attributes FROM data.logs;

CREATE VIEW observe.metric_windows WITH (security_barrier=true) AS SELECT metric_id, run_id, component_id, bucket_start, bucket_end, metric_name, value, numerator, denominator, unit, finalized_at, quality FROM data.metric_windows;

CREATE VIEW observe.source_events WITH (security_barrier=true) AS SELECT intake_id, run_id, event_id, claimed_shipment_ref, claimed_hub_ref, event_at, ingested_at, source_version, source_sequence FROM data.raw_tracking_events;

CREATE VIEW observe.edges WITH (security_barrier=true) AS SELECT edge_id, upstream_id, downstream_id, valid_from, valid_to, relation FROM data.dependency_edges;

CREATE VIEW observe.current_mart WITH (security_barrier=true) AS SELECT shipment_id, run_id, last_normalized_id, current_status, event_at, updated_at, pipeline_run_id, delivered_at, is_late FROM data.mart_shipment_status;

CREATE VIEW observe.window_stats WITH (security_barrier=true) AS SELECT stat_id, run_id, pipeline_run_id, component_id, bucket_start, output_rows, distinct_shipments, invalid_sequence_count, expected_eligible_count, payload_hash FROM data.mart_window_stats;

GRANT USAGE ON SCHEMA data TO logiflow_writer;

GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA data TO logiflow_writer;

GRANT UPDATE ON data.simulation_runs, data.pipeline_runs, data.mart_shipment_status TO logiflow_writer;

GRANT USAGE ON SCHEMA observe TO custodian_reader;

GRANT SELECT ON ALL TABLES IN SCHEMA observe TO custodian_reader;

ALTER DEFAULT PRIVILEGES IN SCHEMA data REVOKE ALL ON TABLES FROM PUBLIC;

ALTER DEFAULT PRIVILEGES IN SCHEMA observe REVOKE ALL ON TABLES FROM PUBLIC;
