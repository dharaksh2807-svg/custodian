-- Existing usage remains legacy shared history and still charges production allowance.
ALTER TABLE app.investigations
 ADD COLUMN execution_class text NOT NULL DEFAULT 'legacy_shared'
 CHECK(execution_class IN ('production','owner_development','protected_demo','legacy_shared')),
 ADD COLUMN credential_profile text NOT NULL DEFAULT 'default'
 CHECK(credential_profile IN ('default','alternative')),
 ADD COLUMN provider_scope text NOT NULL DEFAULT 'legacy-unverified';
ALTER TABLE app.provider_requests
 ADD COLUMN execution_class text NOT NULL DEFAULT 'legacy_shared'
 CHECK(execution_class IN ('production','owner_development','protected_demo','legacy_shared')),
 ADD COLUMN credential_profile text NOT NULL DEFAULT 'default'
 CHECK(credential_profile IN ('default','alternative')),
 ADD COLUMN provider_scope text NOT NULL DEFAULT 'legacy-unverified';
ALTER TABLE app.investigations ALTER COLUMN execution_class SET DEFAULT 'production';
ALTER TABLE app.provider_requests ALTER COLUMN execution_class SET DEFAULT 'production';

-- The offline migration login alone can enroll the local operating-system owner.
CREATE TABLE app.local_owner (
 singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),
 owner_uid bigint NOT NULL CHECK(owner_uid>=0),
 enrolled_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
GRANT SELECT ON app.local_owner TO custodian_meta;

CREATE TABLE app.provider_quota_policies (
 policy_id uuid PRIMARY KEY,
 project_scope text NOT NULL CHECK(project_scope LIKE 'google-project/%'),
 model_id text NOT NULL,
 rpm integer NOT NULL CHECK(rpm>0), tpm integer NOT NULL CHECK(tpm>0),
 rpd integer NOT NULL CHECK(rpd>3),
 observed_daily_used integer NOT NULL CHECK(observed_daily_used>=0),
 observed_at timestamptz NOT NULL,
 metadata_counts_toward_quota boolean NOT NULL DEFAULT true,
 free_tier_confirmed boolean NOT NULL CHECK(free_tier_confirmed),
 evidence_reference text NOT NULL CHECK(length(evidence_reference) BETWEEN 1 AND 300),
 recorded_by_uid bigint NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE app.provider_credential_bindings (
 binding_id uuid PRIMARY KEY,
 credential_profile text NOT NULL CHECK(credential_profile IN ('default','alternative')),
 policy_id uuid NOT NULL REFERENCES app.provider_quota_policies,
 recorded_by_uid bigint NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
GRANT SELECT,INSERT ON app.provider_quota_policies,app.provider_credential_bindings
 TO custodian_meta;

CREATE FUNCTION app.protect_execution_scope() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.execution_class IS DISTINCT FROM OLD.execution_class
 OR NEW.credential_profile IS DISTINCT FROM OLD.credential_profile
 OR NEW.provider_scope IS DISTINCT FROM OLD.provider_scope
 THEN RAISE EXCEPTION 'execution scope is immutable'; END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION app.protect_execution_scope() FROM PUBLIC;
CREATE TRIGGER investigation_execution_scope BEFORE UPDATE ON app.investigations
 FOR EACH ROW EXECUTE FUNCTION app.protect_execution_scope();
