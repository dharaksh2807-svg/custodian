-- Extend logical identifiers without rewriting existing bindings, requests or jobs.
ALTER TABLE app.investigations DROP CONSTRAINT investigations_credential_profile_check;
ALTER TABLE app.investigations ADD CHECK(credential_profile ~ '^[a-z][a-z0-9_]{0,47}$');
ALTER TABLE app.provider_requests DROP CONSTRAINT provider_requests_credential_profile_check;
ALTER TABLE app.provider_requests ADD CHECK(credential_profile ~ '^[a-z][a-z0-9_]{0,47}$');
ALTER TABLE app.provider_credential_bindings
 DROP CONSTRAINT provider_credential_bindings_credential_profile_check;
ALTER TABLE app.provider_credential_bindings
 ADD CHECK(credential_profile ~ '^[a-z][a-z0-9_]{0,47}$');
ALTER TABLE app.investigations ADD COLUMN credential_revision char(64);
CREATE FUNCTION app.protect_credential_revision() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.credential_revision IS DISTINCT FROM OLD.credential_revision
 THEN RAISE EXCEPTION 'credential revision is immutable'; END IF;
 RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION app.protect_credential_revision() FROM PUBLIC;
CREATE TRIGGER investigation_credential_revision BEFORE UPDATE ON app.investigations
 FOR EACH ROW EXECUTE FUNCTION app.protect_credential_revision();
