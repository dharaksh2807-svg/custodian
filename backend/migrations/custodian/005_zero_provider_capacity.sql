-- A verified disabled provider quota must be recorded and fail closed for all classes.
ALTER TABLE app.provider_quota_policies
 DROP CONSTRAINT provider_quota_policies_rpm_check,
 DROP CONSTRAINT provider_quota_policies_tpm_check,
 DROP CONSTRAINT provider_quota_policies_rpd_check,
 ADD CHECK(rpm>=0), ADD CHECK(tpm>=0), ADD CHECK(rpd>=0);
