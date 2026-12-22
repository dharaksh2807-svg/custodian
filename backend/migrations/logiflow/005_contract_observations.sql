-- New observations only. Historical validation rows and manifests remain unchanged.
CREATE TABLE data.contract_observations (
 record_id uuid PRIMARY KEY,
 run_id uuid NOT NULL REFERENCES data.simulation_runs ON DELETE CASCADE,
 pipeline_run_id uuid NOT NULL,
 validator_id text NOT NULL REFERENCES data.components,
 expected_schema jsonb NOT NULL CHECK(jsonb_typeof(expected_schema)='object'),
 expected_sha256 char(64) NOT NULL,
 producer_artifact_id uuid NOT NULL REFERENCES data.artifacts,
 producer_match_count integer NOT NULL CHECK(producer_match_count>=0),
 total integer NOT NULL CHECK(total>=0),
 rejected_count integer NOT NULL CHECK(rejected_count BETWEEN 0 AND total),
 mismatch_count integer NOT NULL CHECK(mismatch_count BETWEEN 0 AND rejected_count),
 differences jsonb NOT NULL CHECK(jsonb_typeof(differences)='object'),
 observed_types jsonb NOT NULL CHECK(jsonb_typeof(observed_types)='object'),
 FOREIGN KEY(run_id,pipeline_run_id) REFERENCES data.pipeline_runs(run_id,pipeline_run_id) ON DELETE CASCADE,
 UNIQUE(run_id,pipeline_run_id)
);
GRANT SELECT,INSERT ON data.contract_observations TO logiflow_writer;
CREATE VIEW observe.contract_observations WITH (security_barrier=true) AS
 SELECT * FROM data.contract_observations;
GRANT SELECT ON observe.contract_observations TO custodian_reader;
