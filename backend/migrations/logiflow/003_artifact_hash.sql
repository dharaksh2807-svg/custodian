-- Append the stored source artifact digest to the curated evidence projection.
CREATE OR REPLACE VIEW observe.artifacts WITH (security_barrier=true) AS
SELECT artifact_id, component_id, artifact_kind, version, sanitized_diff,
 approved_sql_key, created_at, sha256
FROM data.artifacts;
