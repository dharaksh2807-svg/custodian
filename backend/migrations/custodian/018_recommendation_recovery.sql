-- Preserve historical attempts while binding new recovery to explicit provider authority.
ALTER TABLE app.recommendation_attempts
 ADD COLUMN fallback_enabled boolean NOT NULL DEFAULT false,
 ADD COLUMN fallback_provider text,
 ADD CONSTRAINT recommendation_fallback_policy CHECK (
   (NOT fallback_enabled AND fallback_provider IS NULL)
   OR (fallback_enabled AND fallback_provider IN ('gemini','groq'))
 );
