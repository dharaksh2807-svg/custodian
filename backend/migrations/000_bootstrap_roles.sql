-- CUSTODIAN Phase 01 — Database Bootstrap & Role Separation Plan
-- Creates the two logical databases (`logiflow` and `custodian`) only.
-- Full schema tables, `observe` views, role passwords, and DENY/SELECT privilege
-- enforcement tests are implemented in Phase 02 (bootstrap_owner offline only).
--
-- Planned roles (Phase 02):
--   1. bootstrap_owner   : both DBs, offline migrations only (never runtime)
--   2. logiflow_writer   : logiflow DB only, limited DML on `data` schema
--   3. custodian_reader  : logiflow DB only, SELECT on curated `observe` views only
--   4. custodian_meta    : custodian DB only, app-owned metadata tables only
--   5. independent_eval  : external evaluator boundary (never mounted in runtime)
--
-- NOTE: In Phase 01, read-only SQL privilege enforcement is PENDING Phase 02.

CREATE DATABASE logiflow;
CREATE DATABASE custodian;
