CREATE SCHEMA app;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
CREATE TABLE app.monitor_state (
 monitor_id text PRIMARY KEY, run_id uuid NOT NULL, cursor_at timestamptz NOT NULL,
 state jsonb NOT NULL, updated_at timestamptz NOT NULL
);
CREATE TABLE app.signals (
 signal_id uuid PRIMARY KEY, source_run_id uuid NOT NULL, component_id text NOT NULL,
 metric_name text NOT NULL, window_start timestamptz NOT NULL, window_end timestamptz NOT NULL CHECK(window_end > window_start),
 observed numeric NOT NULL CHECK(observed > '-Infinity'::numeric AND observed < 'Infinity'::numeric),
 baseline numeric CHECK(baseline > '-Infinity'::numeric AND baseline < 'Infinity'::numeric),
 threshold numeric CHECK(threshold > '-Infinity'::numeric AND threshold < 'Infinity'::numeric),
 classification text NOT NULL CHECK(classification IN ('candidate','real_incident','false_alarm','unknown')),
 severity text NOT NULL CHECK(severity IN ('info','low','medium','high','critical')),
 reason_code text NOT NULL, metric_source_ids jsonb NOT NULL, dedup_key text NOT NULL UNIQUE, created_at timestamptz NOT NULL
);
CREATE INDEX signals_run_time ON app.signals(source_run_id,created_at DESC);
CREATE INDEX signals_classification ON app.signals(classification);
CREATE TABLE app.incidents (
 incident_id uuid PRIMARY KEY, signal_id uuid NOT NULL UNIQUE REFERENCES app.signals, source_run_id uuid NOT NULL,
 opened_at timestamptz NOT NULL, state text NOT NULL CHECK(state IN ('open','investigating','resolved_diagnosis','inconclusive','dismissed','interrupted')),
 updated_at timestamptz NOT NULL, title text NOT NULL
);
CREATE INDEX incidents_state_time ON app.incidents(state,opened_at DESC);
CREATE TABLE app.investigations (
 investigation_id uuid PRIMARY KEY, incident_id uuid NOT NULL REFERENCES app.incidents,
 attempt integer NOT NULL CHECK(attempt >= 1), state text NOT NULL CHECK(state IN ('queued','running','diagnosed','inconclusive','dismissed','failed','interrupted')),
 queued_at timestamptz NOT NULL, start_at timestamptz, end_at timestamptz, cutoff_at timestamptz NOT NULL,
 model_id text NOT NULL, prompt_version text NOT NULL, config_hash char(64) NOT NULL, termination_code text,
 provider_mode text NOT NULL CHECK(provider_mode IN ('live','mock')),
 request_count integer NOT NULL CHECK(request_count >= 0), tool_count integer NOT NULL CHECK(tool_count >= 0),
 input_tokens integer CHECK(input_tokens >= 0), output_tokens integer CHECK(output_tokens >= 0), total_tokens integer CHECK(total_tokens >= 0),
 wall_ms integer CHECK(wall_ms >= 0), UNIQUE(incident_id,attempt), CHECK(end_at >= start_at)
);
CREATE INDEX investigations_state_time ON app.investigations(state,queued_at);
CREATE UNIQUE INDEX investigations_active ON app.investigations(incident_id) WHERE state IN ('queued','running');
CREATE TABLE app.tool_calls (
 call_id uuid PRIMARY KEY, investigation_id uuid NOT NULL REFERENCES app.investigations,
 seq integer NOT NULL CHECK(seq >= 1), tool_name text NOT NULL, arguments jsonb NOT NULL,
 started_at timestamptz NOT NULL, finished_at timestamptz, status text NOT NULL CHECK(status IN ('ok','invalid','timeout','error')),
 error_code text, row_count integer NOT NULL CHECK(row_count >= 0), duration_ms integer CHECK(duration_ms >= 0),
 query_template_id text NOT NULL, response_sha256 char(64), UNIQUE(investigation_id,seq), UNIQUE(call_id,investigation_id)
);
CREATE TABLE app.evidence (
 evidence_id uuid PRIMARY KEY, investigation_id uuid NOT NULL REFERENCES app.investigations, call_id uuid NOT NULL,
 fact_kind text NOT NULL, source_system text NOT NULL, source_run_id uuid NOT NULL, component_id text,
 window_start timestamptz, window_end timestamptz, retrieved_at timestamptz NOT NULL, as_of timestamptz NOT NULL,
 record_refs jsonb NOT NULL, facts jsonb NOT NULL, result_hash char(64) NOT NULL, source_group text NOT NULL,
 validity text NOT NULL CHECK(validity IN ('valid','stale','invalid','partial')),
 completeness text NOT NULL CHECK(completeness IN ('complete','partial','unavailable')),
 sanitized_excerpt text, truncated boolean NOT NULL, UNIQUE(evidence_id,investigation_id),
 FOREIGN KEY(call_id,investigation_id) REFERENCES app.tool_calls(call_id,investigation_id), CHECK(window_end >= window_start)
);
CREATE INDEX evidence_job_call ON app.evidence(investigation_id,call_id);
CREATE INDEX evidence_group ON app.evidence(source_group);
CREATE TABLE app.hypotheses (
 hypothesis_id uuid PRIMARY KEY, investigation_id uuid NOT NULL REFERENCES app.investigations,
 rank integer NOT NULL CHECK(rank >= 1), component_id text NOT NULL, mechanism_code text NOT NULL, statement text NOT NULL,
 status text NOT NULL CHECK(status IN ('candidate','supported','contradicted','insufficient')),
 score numeric NOT NULL CHECK(score BETWEEN 0 AND 100), score_breakdown jsonb NOT NULL, missing_items jsonb NOT NULL,
 UNIQUE(investigation_id,rank), UNIQUE(hypothesis_id,investigation_id)
);
CREATE INDEX hypotheses_score ON app.hypotheses(investigation_id,score DESC);
CREATE TABLE app.claim_links (
 claim_id uuid PRIMARY KEY, hypothesis_id uuid NOT NULL, investigation_id uuid NOT NULL REFERENCES app.investigations,
 claim_kind text NOT NULL, subject jsonb NOT NULL, predicate text NOT NULL, object jsonb NOT NULL,
 relation text NOT NULL CHECK(relation IN ('supports','contradicts','context')), evidence_id uuid NOT NULL,
 validation_state text NOT NULL CHECK(validation_state IN ('verified','unverified','invalid')), validation_reason text NOT NULL,
 FOREIGN KEY(hypothesis_id,investigation_id) REFERENCES app.hypotheses(hypothesis_id,investigation_id),
 FOREIGN KEY(evidence_id,investigation_id) REFERENCES app.evidence(evidence_id,investigation_id)
);
CREATE INDEX claim_links_hypothesis ON app.claim_links(hypothesis_id,relation);
CREATE INDEX claim_links_evidence ON app.claim_links(evidence_id);
CREATE TABLE app.diagnoses (
 investigation_id uuid PRIMARY KEY REFERENCES app.investigations,
 outcome text NOT NULL CHECK(outcome IN ('diagnosed','inconclusive','false_alarm','technical_failure')),
 domain text NOT NULL, severity text NOT NULL, root_component_id text, root_mechanism_code text,
 confidence integer NOT NULL CHECK(confidence BETWEEN 0 AND 100), confidence_band text NOT NULL,
 confidence_type text NOT NULL CHECK(confidence_type='heuristic'), summary text NOT NULL, causal_chain jsonb NOT NULL,
 alternative_ids jsonb NOT NULL, missing_evidence jsonb NOT NULL, validated_claims jsonb NOT NULL, schema_version text NOT NULL, created_at timestamptz NOT NULL
);
CREATE INDEX diagnoses_outcome ON app.diagnoses(outcome);
CREATE TABLE app.investigation_events (
 event_id bigserial PRIMARY KEY, investigation_id uuid NOT NULL REFERENCES app.investigations,
 occurred_at timestamptz NOT NULL, event_type text NOT NULL, safe_payload jsonb NOT NULL,
 seq integer NOT NULL CHECK(seq >= 1), UNIQUE(investigation_id,seq)
);
CREATE TABLE app.audit_events (
 audit_id bigserial PRIMARY KEY, occurred_at timestamptz NOT NULL, action text NOT NULL,
 actor_type text NOT NULL CHECK(actor_type IN ('system','operator','agent')),
 investigation_id uuid REFERENCES app.investigations, target text NOT NULL, outcome text NOT NULL, details jsonb NOT NULL
);
CREATE INDEX audit_events_time ON app.audit_events(occurred_at);
CREATE INDEX audit_events_job ON app.audit_events(investigation_id);
GRANT USAGE ON SCHEMA app TO custodian_meta;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA app TO custodian_meta;
REVOKE UPDATE ON app.audit_events, app.investigation_events FROM custodian_meta;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA app TO custodian_meta;
ALTER DEFAULT PRIVILEGES IN SCHEMA app REVOKE ALL ON TABLES FROM PUBLIC;
