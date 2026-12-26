-- Prospective owner-approved domain contract. Runtime roles cannot modify requirements.
CREATE TABLE data.mapping_contracts (
 contract_id uuid PRIMARY KEY,
 component_id text NOT NULL,
 contract_version text NOT NULL,
 authority_ref text NOT NULL,
 authority_role text NOT NULL DEFAULT current_user CHECK(authority_role='bootstrap_owner'),
 issued_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 valid_from timestamptz NOT NULL,
 expected_mapping jsonb NOT NULL CHECK(jsonb_typeof(expected_mapping)='object'),
 canonical_manifest text NOT NULL,
 expected_sha256 char(64) NOT NULL,
 CHECK(expected_mapping=canonical_manifest::jsonb),
 CHECK(expected_sha256=encode(sha256(convert_to(canonical_manifest,'UTF8')),'hex')),
 UNIQUE(component_id,contract_version),UNIQUE(component_id,valid_from)
);
INSERT INTO data.mapping_contracts
(contract_id,component_id,contract_version,authority_ref,valid_from,
 expected_mapping,canonical_manifest,expected_sha256)
VALUES ('dcefa724-13d2-40f2-b6b5-7845ee20473a','normalize_transform','tracking-status-1',
 'custodian/source-contracts/tracking-status-1',
 coalesce((SELECT max(bucket_end) FROM data.pipeline_runs),'2020-01-01T00:00:00Z'),
 '{"at_hub":"at_hub","created":"created","delivered":"delivered","in_transit":"in_transit","out_for_delivery":"out_for_delivery","picked_up":"picked_up"}'::jsonb,'{"at_hub":"at_hub","created":"created","delivered":"delivered","in_transit":"in_transit","out_for_delivery":"out_for_delivery","picked_up":"picked_up"}','4a49fc8e369a6c92360d808e0aa9cb9e3038ad07fb37314b8b9fb33d20b97c69');
CREATE FUNCTION data.immutable_mapping_contract() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'mapping contracts are immutable; append a new version offline'; END $$;
CREATE TRIGGER mapping_contract_immutable BEFORE UPDATE OR DELETE ON data.mapping_contracts
FOR EACH ROW EXECUTE FUNCTION data.immutable_mapping_contract();
REVOKE ALL ON data.mapping_contracts FROM PUBLIC,logiflow_writer,custodian_reader,custodian_meta;
CREATE VIEW observe.mapping_contracts WITH(security_barrier=true) AS
 SELECT contract_id,component_id,contract_version,authority_ref,authority_role,
 issued_at,valid_from,expected_mapping,expected_sha256 FROM data.mapping_contracts;
GRANT SELECT ON observe.mapping_contracts TO custodian_reader;
