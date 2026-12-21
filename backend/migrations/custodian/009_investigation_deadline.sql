-- Owner-approved 300/60 policy for new jobs. Historical values remain untouched.
ALTER TABLE app.investigations DROP CONSTRAINT investigations_timeout_seconds_check;
ALTER TABLE app.investigations ADD CONSTRAINT investigations_timeout_seconds_check
 CHECK(timeout_seconds BETWEEN 1 AND 300);
ALTER TABLE app.investigations ALTER COLUMN timeout_seconds SET DEFAULT 300;
ALTER TABLE app.investigations ADD COLUMN provider_timeout_seconds double precision
 CHECK(provider_timeout_seconds BETWEEN 1 AND 60);
ALTER TABLE app.investigations ADD COLUMN budget_policy_version text
 CHECK(budget_policy_version = 'investigation-budget-v2');
ALTER TABLE app.investigations ADD CONSTRAINT investigation_budget_policy_pair CHECK
 ((provider_timeout_seconds IS NULL) = (budget_policy_version IS NULL));

CREATE FUNCTION app.protect_investigation_budget() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.provider_timeout_seconds IS DISTINCT FROM OLD.provider_timeout_seconds
 OR NEW.budget_policy_version IS DISTINCT FROM OLD.budget_policy_version
 THEN RAISE EXCEPTION 'investigation budget is immutable'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER investigation_budget_immutable BEFORE UPDATE ON app.investigations
 FOR EACH ROW EXECUTE FUNCTION app.protect_investigation_budget();
