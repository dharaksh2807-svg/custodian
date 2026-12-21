-- Owner-approved synthesis/repair ceiling. Historical reservations remain immutable.
ALTER TABLE app.provider_requests DROP CONSTRAINT provider_requests_output_reserved_check;
ALTER TABLE app.provider_requests ADD CONSTRAINT provider_requests_output_reserved_check
 CHECK(output_reserved BETWEEN 0 AND 4096);
