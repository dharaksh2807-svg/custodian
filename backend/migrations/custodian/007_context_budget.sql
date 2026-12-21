-- Owner-approved Phase 04 input ceiling. Preserve all prior requests and results.
ALTER TABLE app.provider_requests DROP CONSTRAINT provider_requests_input_reserved_check;
ALTER TABLE app.provider_requests ADD CONSTRAINT provider_requests_input_reserved_check
 CHECK(input_reserved BETWEEN 0 AND 24000);
ALTER TABLE app.provider_requests DROP CONSTRAINT provider_requests_operation_check;
ALTER TABLE app.provider_requests ADD CONSTRAINT provider_requests_operation_check
 CHECK(operation IN ('generate','count_tokens','model_lookup','historical'));
