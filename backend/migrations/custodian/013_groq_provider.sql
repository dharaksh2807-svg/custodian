-- Additive Groq (console.groq.com) provider support.
-- Existing records and historical migrations 001-012 remain untouched.

ALTER TABLE app.investigations
  DROP CONSTRAINT investigations_requested_provider_check,
  DROP CONSTRAINT investigations_actual_provider_check,
  DROP CONSTRAINT investigations_fallback_provider_check;
ALTER TABLE app.investigations
  ADD CONSTRAINT investigations_requested_provider_check
    CHECK (requested_provider IS NULL OR requested_provider IN ('gemini', 'grok', 'groq', 'mock')),
  ADD CONSTRAINT investigations_actual_provider_check
    CHECK (actual_provider IS NULL OR actual_provider IN ('gemini', 'grok', 'groq', 'mock')),
  ADD CONSTRAINT investigations_fallback_provider_check
    CHECK (fallback_provider IS NULL OR fallback_provider IN ('gemini', 'grok', 'groq'));

ALTER TABLE app.provider_requests
  DROP CONSTRAINT provider_requests_provider_id_check;
ALTER TABLE app.provider_requests
  ADD CONSTRAINT provider_requests_provider_id_check
    CHECK (provider_id IS NULL OR provider_id IN ('gemini', 'grok', 'groq', 'mock'));

ALTER TABLE app.provider_quota_policies
  DROP CONSTRAINT provider_quota_policies_provider_id_check,
  DROP CONSTRAINT provider_quota_policies_project_scope_check;
ALTER TABLE app.provider_quota_policies
  ADD CONSTRAINT provider_quota_policies_provider_id_check
    CHECK (provider_id IN ('gemini', 'grok', 'groq')),
  ADD CONSTRAINT provider_quota_policies_project_scope_check
    CHECK (
      project_scope LIKE 'google-project/%'
      OR project_scope LIKE 'xai-account/%'
      OR project_scope LIKE 'groq-org/%'
    );
