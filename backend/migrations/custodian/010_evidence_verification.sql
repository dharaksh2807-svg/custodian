-- Additive host verification. Historical drafts, job limits and results remain intact.
ALTER TABLE app.investigation_drafts DROP CONSTRAINT investigation_drafts_schema_version_check;
ALTER TABLE app.investigation_drafts ADD CONSTRAINT investigation_drafts_schema_version_check
 CHECK(schema_version IN ('draft-1','draft-2'));

CREATE TABLE app.verification_results (
 verification_id uuid PRIMARY KEY,
 investigation_id uuid NOT NULL REFERENCES app.investigation_drafts(investigation_id),
 schema_version text NOT NULL CHECK(schema_version='verification-1'),
 policy_version text NOT NULL, policy_sha256 char(64) NOT NULL,
 snapshot_sha256 char(64) NOT NULL, result_sha256 char(64) NOT NULL,
 result jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(investigation_id,policy_sha256,snapshot_sha256),
 CHECK(result->>'investigation_id'=investigation_id::text),
 CHECK(result->>'policy_sha256'=policy_sha256),
 CHECK(result->>'snapshot_sha256'=snapshot_sha256),
 CHECK(result->>'schema_version'=schema_version),
 CHECK(result->'report'->>'investigation_id'=investigation_id::text)
);
CREATE INDEX verification_results_job ON app.verification_results(investigation_id,created_at);
GRANT SELECT,INSERT ON app.verification_results TO custodian_meta;
REVOKE UPDATE ON app.hypotheses,app.claim_links,app.diagnoses FROM custodian_meta;
-- Correlation may attach a signal to its incident, while detector observations stay immutable.
REVOKE UPDATE ON app.signals FROM custodian_meta;
GRANT UPDATE(correlated_incident_id) ON app.signals TO custodian_meta;
