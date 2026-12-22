-- Additive dual-provider support (Gemini + Grok).
-- Historical investigations, drafts, requests, results, and verifications remain untouched.

ALTER TABLE app.investigations
  ADD COLUMN requested_provider text
    CHECK (requested_provider IS NULL OR requested_provider IN ('gemini', 'grok', 'mock')),
  ADD COLUMN actual_provider text
    CHECK (actual_provider IS NULL OR actual_provider IN ('gemini', 'grok', 'mock')),
  ADD COLUMN actual_model_id text,
  ADD COLUMN fallback_enabled boolean,
  ADD COLUMN fallback_provider text
    CHECK (fallback_provider IS NULL OR fallback_provider IN ('gemini', 'grok')),
  ADD COLUMN provider_transitions jsonb
    CHECK (
      provider_transitions IS NULL
      OR (jsonb_typeof(provider_transitions) = 'array' AND jsonb_array_length(provider_transitions) <= 1)
    ),
  ADD COLUMN provider_policy_version text;

CREATE OR REPLACE FUNCTION app.protect_provider_policy() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.requested_provider IS DISTINCT FROM OLD.requested_provider
     OR NEW.fallback_enabled IS DISTINCT FROM OLD.fallback_enabled
     OR NEW.fallback_provider IS DISTINCT FROM OLD.fallback_provider
     OR NEW.provider_policy_version IS DISTINCT FROM OLD.provider_policy_version
  THEN
    RAISE EXCEPTION 'provider policy is immutable';
  END IF;
  IF OLD.provider_transitions IS NOT NULL
     AND NEW.provider_transitions IS DISTINCT FROM OLD.provider_transitions
  THEN
    IF NEW.provider_transitions IS NULL
       OR jsonb_array_length(NEW.provider_transitions) < jsonb_array_length(OLD.provider_transitions)
    THEN
      RAISE EXCEPTION 'provider transitions are append-only';
    END IF;
    IF jsonb_array_length(OLD.provider_transitions) = 1
       AND NEW.provider_transitions->0 IS DISTINCT FROM OLD.provider_transitions->0
    THEN
      RAISE EXCEPTION 'recorded provider transition is immutable';
    END IF;
  END IF;
  RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION app.protect_provider_policy() FROM PUBLIC;
CREATE TRIGGER investigation_provider_policy BEFORE UPDATE ON app.investigations
  FOR EACH ROW EXECUTE FUNCTION app.protect_provider_policy();

ALTER TABLE app.provider_requests
  ADD COLUMN provider_id text
    CHECK (provider_id IS NULL OR provider_id IN ('gemini', 'grok', 'mock')),
  ADD COLUMN usage_kind text
    CHECK (usage_kind IS NULL OR usage_kind IN ('measured', 'estimated', 'unknown'));

ALTER TABLE app.provider_results
  ADD COLUMN cached_tokens int CHECK (cached_tokens IS NULL OR cached_tokens >= 0),
  ADD COLUMN usage_kind text
    CHECK (usage_kind IS NULL OR usage_kind IN ('measured', 'estimated', 'unknown')),
  ADD COLUMN cost_in_usd_ticks bigint CHECK (cost_in_usd_ticks IS NULL OR cost_in_usd_ticks >= 0),
  ADD COLUMN estimated_cost_usd numeric(12, 6)
    CHECK (estimated_cost_usd IS NULL OR estimated_cost_usd >= 0),
  ADD COLUMN cost_source text
    CHECK (
      cost_source IS NULL
      OR cost_source IN ('provider_reported', 'estimated_list_price', 'free_tier', 'unknown')
    );

ALTER TABLE app.provider_quota_policies
  ADD COLUMN provider_id text NOT NULL DEFAULT 'gemini'
    CHECK (provider_id IN ('gemini', 'grok'));

ALTER TABLE app.provider_quota_policies
  DROP CONSTRAINT provider_quota_policies_project_scope_check;
ALTER TABLE app.provider_quota_policies
  ADD CONSTRAINT provider_quota_policies_project_scope_check
    CHECK (project_scope LIKE 'google-project/%' OR project_scope LIKE 'xai-account/%');
