-- Recommendation execution is distinct from the immutable source investigation.
CREATE TABLE app.recommendation_attempts (
 attempt_id uuid PRIMARY KEY,
 investigation_id uuid NOT NULL REFERENCES app.investigations,
 origin text NOT NULL CHECK(origin IN ('native','imported')),
 principal text NOT NULL,
 idempotency_key uuid NOT NULL,
 context jsonb NOT NULL CHECK(octet_length(context::text)<=2097152),
 context_sha256 char(64) NOT NULL CHECK(context_sha256 ~ '^[a-f0-9]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 deadline_at timestamptz NOT NULL,
 state text NOT NULL CHECK(state IN ('running','completed')),
 provider_mode text NOT NULL CHECK(provider_mode IN ('live','mock')),
 model_id text NOT NULL,
 execution_class text NOT NULL CHECK(execution_class IN ('production','owner_development')),
 credential_profile text NOT NULL, provider_scope text NOT NULL,
 request_limit int NOT NULL CHECK(request_limit BETWEEN 1 AND 8),
 request_count int NOT NULL DEFAULT 0 CHECK(request_count BETWEEN 0 AND 8),
 cancel_requested boolean NOT NULL DEFAULT false,
 UNIQUE(principal,idempotency_key),
 CHECK(deadline_at>created_at AND deadline_at<=created_at+interval '300 seconds'),
 CHECK(context->>'investigation_id'=investigation_id::text),
 CHECK(context->>'origin'=origin),
 CHECK((origin='native' AND principal='operator') OR (origin='imported' AND principal<>'operator'))
);
CREATE INDEX recommendation_attempts_source ON app.recommendation_attempts(investigation_id,created_at);

CREATE TABLE app.recommendations (
 recommendation_id uuid PRIMARY KEY,
 attempt_id uuid NOT NULL UNIQUE REFERENCES app.recommendation_attempts,
 result jsonb NOT NULL CHECK(octet_length(result::text)<=2097152),
 result_sha256 char(64) NOT NULL CHECK(result_sha256 ~ '^[a-f0-9]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK(result->>'schema_version'='remediation-recommendation-1'),
 CHECK(result->>'recommendation_id'=recommendation_id::text),
 CHECK(result->>'attempt_id'=attempt_id::text),
 CHECK(result->>'status'='not_applied')
);
GRANT SELECT,INSERT ON app.recommendation_attempts,app.recommendations TO custodian_meta;
GRANT UPDATE(state,request_count,cancel_requested) ON app.recommendation_attempts TO custodian_meta;

ALTER TABLE app.provider_requests ADD COLUMN recommendation_attempt uuid REFERENCES app.recommendation_attempts;
ALTER TABLE app.provider_requests DROP CONSTRAINT provider_requests_purpose_check;
ALTER TABLE app.provider_requests ADD CONSTRAINT provider_requests_purpose_check CHECK
 (purpose IN ('investigation','preflight','smoke','historical','recommendation'));
ALTER TABLE app.provider_requests ADD CONSTRAINT recommendation_request_identity CHECK
 ((recommendation_attempt IS NULL AND purpose<>'recommendation') OR
  (recommendation_attempt IS NOT NULL AND investigation_id IS NULL AND purpose='recommendation'));
CREATE INDEX provider_requests_recommendation ON app.provider_requests(recommendation_attempt)
 WHERE recommendation_attempt IS NOT NULL;
