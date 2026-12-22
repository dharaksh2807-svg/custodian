-- Append-only, owner-ingested portable evidence. No source database authority.
CREATE TABLE app.portable_cases (
 case_id uuid PRIMARY KEY,
 result jsonb NOT NULL,
 result_sha256 char(64) NOT NULL CHECK(result_sha256 ~ '^[a-f0-9]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK(result->>'case_id'=case_id::text),
 CHECK(result->>'schema_version'='portable-report-1'),
 CHECK((result->'usage'->>'provider_requests')::integer=0)
);
GRANT SELECT,INSERT ON app.portable_cases TO custodian_meta;
