-- Imported investigations share the native runner and provider accounting identity.
-- Their evidence and verification keep a distinct snapshot provenance contract.
ALTER TABLE app.investigations ALTER COLUMN incident_id DROP NOT NULL;
ALTER TABLE app.investigations ADD CONSTRAINT investigation_origin_required CHECK
 ((incident_id IS NOT NULL AND context->>'origin' IS DISTINCT FROM 'imported_snapshot')
 OR (incident_id IS NULL AND context->>'origin' IS NOT DISTINCT FROM 'imported_snapshot'));

CREATE TABLE app.investigation_sessions (
 session_id uuid PRIMARY KEY,
 token_sha256 char(64) NOT NULL UNIQUE CHECK(token_sha256 ~ '^[a-f0-9]{64}$'),
 client_sha256 char(64) NOT NULL CHECK(client_sha256 ~ '^[a-f0-9]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 expires_at timestamptz NOT NULL,
 CHECK(expires_at>created_at AND expires_at<=created_at+interval '24 hours')
);
CREATE INDEX investigation_sessions_client ON app.investigation_sessions(client_sha256,created_at);

CREATE TABLE app.imported_investigations (
 investigation_id uuid PRIMARY KEY REFERENCES app.investigations,
 session_id uuid NOT NULL REFERENCES app.investigation_sessions,
 input_sha256 char(64) NOT NULL CHECK(input_sha256 ~ '^[a-f0-9]{64}$'),
 bundle jsonb NOT NULL CHECK(octet_length(bundle::text)<=4194304),
 admission_kind text NOT NULL CHECK(admission_kind IN ('sample','custom')),
 admitted_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX imported_investigations_session ON app.imported_investigations(session_id,admitted_at);

CREATE TABLE app.imported_tool_calls (
 call_id uuid PRIMARY KEY,
 investigation_id uuid NOT NULL REFERENCES app.imported_investigations,
 seq int NOT NULL CHECK(seq BETWEEN 1 AND 12),
 arguments jsonb NOT NULL,
 response jsonb NOT NULL CHECK(octet_length(response::text)<=16384),
 response_sha256 char(64) NOT NULL CHECK(response_sha256 ~ '^[a-f0-9]{64}$'),
 retrieved_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(investigation_id,seq)
);

CREATE TABLE app.imported_results (
 investigation_id uuid PRIMARY KEY REFERENCES app.imported_investigations,
 result jsonb NOT NULL CHECK(octet_length(result::text)<=524288),
 result_sha256 char(64) NOT NULL CHECK(result_sha256 ~ '^[a-f0-9]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK(result->>'schema_version'='imported-report-1'),
 CHECK(result->>'investigation_id'=investigation_id::text)
);
GRANT SELECT,INSERT ON app.investigation_sessions,app.imported_investigations,
 app.imported_tool_calls,app.imported_results TO custodian_meta;
