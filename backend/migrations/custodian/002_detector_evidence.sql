-- Immutable detector decisions retain null readings without inventing signal values.
CREATE TABLE app.detector_windows (
 source_run_id uuid NOT NULL, bucket_start timestamptz NOT NULL,
 bucket_end timestamptz NOT NULL, threshold_version text NOT NULL,
 configuration jsonb NOT NULL, metrics jsonb NOT NULL, decisions jsonb NOT NULL,
 observed_at timestamptz NOT NULL, PRIMARY KEY(source_run_id,bucket_start)
);
GRANT SELECT, INSERT ON app.detector_windows TO custodian_meta;
ALTER TABLE app.signals ADD COLUMN basis jsonb NOT NULL DEFAULT '{}';
ALTER TABLE app.signals ADD COLUMN threshold_version text NOT NULL DEFAULT 'g2-v1';
ALTER TABLE app.signals ADD COLUMN correlated_incident_id uuid REFERENCES app.incidents;
-- Captured tool results are append-only, including against the metadata login.
REVOKE UPDATE ON app.evidence, app.tool_calls FROM custodian_meta;
CREATE FUNCTION app.protect_investigation_scope() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.cutoff_at IS DISTINCT FROM OLD.cutoff_at OR NEW.incident_id IS DISTINCT FROM OLD.incident_id
 THEN RAISE EXCEPTION 'investigation scope is immutable'; END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION app.protect_investigation_scope() FROM PUBLIC;
CREATE TRIGGER investigation_scope BEFORE UPDATE ON app.investigations
 FOR EACH ROW EXECUTE FUNCTION app.protect_investigation_scope();
