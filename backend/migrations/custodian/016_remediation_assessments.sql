-- Deterministic, immutable advisory assessments. No source-system grants or writes.
CREATE TABLE app.remediation_assessments (
 assessment_id uuid PRIMARY KEY,
 recommendation_id uuid NOT NULL REFERENCES app.recommendations,
 policy_version text NOT NULL,
 result jsonb NOT NULL CHECK(octet_length(result::text)<=2097152),
 result_sha256 char(64) NOT NULL CHECK(result_sha256 ~ '^[a-f0-9]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(recommendation_id,policy_version),
 CHECK(result->>'schema_version'='remediation-assessment-1'),
 CHECK(result->>'assessment_id'=assessment_id::text),
 CHECK(result->>'recommendation_id'=recommendation_id::text),
 CHECK(result->'provenance'->>'policy_version'=policy_version),
 CHECK(result->>'status'='not_applied')
);
GRANT SELECT,INSERT ON app.remediation_assessments TO custodian_meta;
