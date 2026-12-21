-- Phase 04 stores drafts only. No confidence/diagnosis acceptance is implemented here.
ALTER TABLE app.investigations DROP CONSTRAINT investigations_state_check;
ALTER TABLE app.investigations ADD CONSTRAINT investigations_state_check CHECK
 (state IN ('queued','running','draft_complete','diagnosed','inconclusive','dismissed','failed','interrupted'));
ALTER TABLE app.investigations ADD COLUMN context jsonb NOT NULL DEFAULT '{}';
ALTER TABLE app.investigations ADD COLUMN deadline_at timestamptz;
ALTER TABLE app.investigations ADD COLUMN cancel_requested boolean NOT NULL DEFAULT false;
ALTER TABLE app.investigations ADD COLUMN request_limit int NOT NULL DEFAULT 8 CHECK(request_limit BETWEEN 1 AND 8);
ALTER TABLE app.investigations ADD COLUMN tool_limit int NOT NULL DEFAULT 12 CHECK(tool_limit BETWEEN 1 AND 12);
ALTER TABLE app.investigations ADD COLUMN timeout_seconds int NOT NULL DEFAULT 90 CHECK(timeout_seconds BETWEEN 1 AND 90);
ALTER TABLE app.investigations ADD COLUMN idempotency_key uuid UNIQUE;
CREATE UNIQUE INDEX investigation_single_running ON app.investigations((true)) WHERE state='running';

CREATE TABLE app.provider_requests (
 request_id uuid PRIMARY KEY, investigation_id uuid REFERENCES app.investigations,
 requested_at timestamptz NOT NULL DEFAULT clock_timestamp(), model_id text NOT NULL,
 operation text NOT NULL CHECK(operation IN ('generate','model_lookup','historical')),
 input_reserved int NOT NULL CHECK(input_reserved BETWEEN 0 AND 10000),
 output_reserved int NOT NULL CHECK(output_reserved BETWEEN 0 AND 2000),
 purpose text NOT NULL CHECK(purpose IN ('investigation','preflight','smoke','historical')),
 provider_mode text NOT NULL CHECK(provider_mode IN ('live','mock'))
);
CREATE INDEX provider_requests_time ON app.provider_requests(requested_at);
CREATE TABLE app.provider_results (
 request_id uuid PRIMARY KEY REFERENCES app.provider_requests,
 completed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 status text NOT NULL, error_code text, input_tokens int CHECK(input_tokens>=0),
 output_tokens int CHECK(output_tokens>=0), thinking_tokens int CHECK(thinking_tokens>=0),
 total_tokens int CHECK(total_tokens>=0), safe_response jsonb NOT NULL
);
CREATE TABLE app.model_verifications (
 verification_id uuid PRIMARY KEY, request_id uuid NOT NULL UNIQUE REFERENCES app.provider_requests,
 model_id text NOT NULL, verified_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 available_name text NOT NULL, supported_actions jsonb NOT NULL
);
CREATE TABLE app.investigation_drafts (
 investigation_id uuid PRIMARY KEY REFERENCES app.investigations,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 schema_version text NOT NULL CHECK(schema_version='draft-1'),
 technical_status text NOT NULL,
 draft jsonb NOT NULL, claim_refs jsonb NOT NULL,
 verification_state text NOT NULL DEFAULT 'unverified' CHECK(verification_state='unverified')
);
GRANT SELECT,INSERT ON app.provider_requests,app.provider_results,
 app.model_verifications,app.investigation_drafts TO custodian_meta;

CREATE OR REPLACE FUNCTION app.protect_investigation_scope() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.cutoff_at IS DISTINCT FROM OLD.cutoff_at OR NEW.incident_id IS DISTINCT FROM OLD.incident_id
 OR NEW.context IS DISTINCT FROM OLD.context OR NEW.request_limit IS DISTINCT FROM OLD.request_limit
 OR NEW.tool_limit IS DISTINCT FROM OLD.tool_limit OR NEW.timeout_seconds IS DISTINCT FROM OLD.timeout_seconds
 OR NEW.model_id IS DISTINCT FROM OLD.model_id OR NEW.provider_mode IS DISTINCT FROM OLD.provider_mode
 OR NEW.prompt_version IS DISTINCT FROM OLD.prompt_version OR NEW.config_hash IS DISTINCT FROM OLD.config_hash
 OR NEW.idempotency_key IS DISTINCT FROM OLD.idempotency_key
 OR (OLD.deadline_at IS NOT NULL AND NEW.deadline_at IS DISTINCT FROM OLD.deadline_at)
 THEN RAISE EXCEPTION 'investigation scope is immutable'; END IF;
 IF OLD.state NOT IN ('queued','running') AND NEW IS DISTINCT FROM OLD
 THEN RAISE EXCEPTION 'terminal investigation is immutable'; END IF;
 IF NEW.request_count < OLD.request_count OR NEW.tool_count < OLD.tool_count
 THEN RAISE EXCEPTION 'usage is monotonic'; END IF;
 RETURN NEW;
END $$;
