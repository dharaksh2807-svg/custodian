# Phase 02 acceptance report

Date of local verification 19 December 2026 UTC. Owner Dharaksh Kataria. Entirely synthetic local telemetry. This report records actual local execution and the successful implementation CI run. The acceptance tag identifies the final verified release commit.

## A. Executive verdict

PASS. All twenty G02 gates pass for the implementation commit and its successful GitHub Actions run. Phase 03 requires a separate authorization. Organizer acceptance of synthetic data, hidden evaluation format and private judge access remain unconfirmed. Team registration was confirmed by the owner.

## B. Implementation summary

Implemented two-database migrations, runtime role isolation, deterministic continuous ingestion, recurring transactional transformation, validation, current shipment mart, historical window statistics, metrics, two distinct operator-only sample interventions, recovery, healthy volume control, safe reset, reader-only reconciliation, Docker integration, real PostgreSQL CI and documentation.

Phase 03 detector/tools and subsequent investigation, scoring, dashboard, replay and Level 2 features remain deferred. No live Gemini calls, deployment, paid services or customer data were used for Phase 02.

## C. Database architecture

- `logiflow.data` has all sixteen F1 tables. `observe` has fourteen curated explicit-column views. Required indexes, count/finite constraints, canonical statuses and cross-run foreign keys are implemented.
- `custodian.app` has all eleven P0 F2 application tables. Composite investigation foreign keys and active-attempt uniqueness are present. Owner-only ledgers are in a dedicated `migration` schema in both databases. This is the documented placement deviation from the F2 table listing.
- Versioned migrations `001` per database and additive evidence projections `002`/`003` is transactional and checksummed. A cluster session lock serializes bootstrap, and per-database transaction locks serialize ledger application. Existing Phase 01 databases were upgraded in place without resetting volumes. Fresh tests use a separate tmpfs cluster.
- Runtime identities are `logiflow_writer`, `custodian_reader` and `custodian_meta`. Offline `bootstrap_owner` owns migrations. The API has reader/meta credentials only. Writer updates are restricted to run state, processing state and current mart. Audit/event history is append-only to metadata runtime credentials.

See `DATABASE_SECURITY.md` for the full grants and observation boundary.

## D. Normal baseline evidence

The persisted public sample run is `9fe62230-1444-5ff7-83c9-dcb0c15fa972`. Initial seeding through the same live path created twelve finalized windows. At the first independent snapshot, seventeen windows were reconciled, including fifteen healthy windows and the two sample interventions. Healthy windows each contained 90 actual source rows, 90 normalized rows, zero rejects and zero duplicates. Completeness was 1 and error rate 0.

At a subsequent snapshot, 27 finalized windows were reconciled, with 2,520 raw rows, 840 shipments and 2,310 normalized outputs. Finalized inputs totaled 2,430, leaving 90 raw rows in the in-progress window. Finalized outputs totaled 2,310, with 90 schema rejects and 30 filtered rows. Thus 2,430 = 2,310 + 90 + 30. Continuous operation naturally changes current totals.

Healthy doubled-volume windows also pass through real PostgreSQL in the automated suite. A separate wall-paced doubled-volume window was independently reconciled at 180 actual inputs, 180 outputs, completeness 1 and error rate 0. The local reviewer export contains it.

## E. Transformation sample evidence

At logical bucket `2026-12-19 00:06:30+00:00`, transform version `v2` executed its actual SQL predicate excluding delivered events. Source version remained `1`. Actual input was 90, contract rejects 0 and output 60. Thirty accepted records were excluded by the predicate. Completeness became 2/3, with error rate 0. Version history preserves the actual predicate diff/hash. There is no fabricated failure log or precomputed diagnosis.

The next source-schema sample reverted the transformation to `v1`. Later recovery windows again produced 90 of 90 outputs from valid source contracts. Historical samples remain unchanged.

## F. Schema sample evidence

At logical bucket `2026-12-19 00:07:00+00:00`, source revision `2` changed the status field from a string to an object. Transform revision was `v1`. Actual input was 90, output 0 and contract rejects 90. The validator recorded `invalid_field_type_or_shape` from the normal strict validation path. Completeness was 0 and error rate 1. Reverting source revision to `1` restored subsequent windows to full output without erasing prior rejects.

## G. Security evidence

Sixteen actual reader permission-denial cases pass using TCP password-authenticated `custodian_reader` connections. They include INSERT, UPDATE, DELETE, TRUNCATE, CREATE table/schema/TEMP, ALTER, DROP, underlying source access, migration access, seed table access, SET ROLE, COPY-to-file and pg_read_file. Each raises PostgreSQL InsufficientPrivilege. Wrong-database connections for reader/writer/meta are denied. Tests also verify role flags, absence of memberships, cross-run constraints, metadata audit mutation denial and writer evidence mutation/deletion denial.

Actual Docker environment inspection passed. The API contains no writer DSN, bootstrap password, simulation seed or control path. The simulator contains no provider key, reader DSN, metadata DSN or bootstrap password. PostgreSQL remains unpublished and the API is bound to `127.0.0.1:8000`.

Local ignored `.env` runtime placeholders were replaced with generated passwords and matching DSNs, preserving mode 0600. Credentials were never printed. Secret scanning and a staged-content check precede the commit.

## H. Independent reconciliation

Executed `docker compose exec -T api python -m logiflow.verify` with exit 0. The `RECONCILE` query independently reads source, output, validation and version views. It verifies counts, duplicates by event identity, accepted/rejected accounting, window statistics and completeness/error ratios. All seventeen initial and all 27 later finalized windows reconciled without discrepancies. The query source is `backend/logiflow/verify.py`.

The runbook's aggregate inspection command and the following owner measurement query provided additional actual state checks.

```sql
SELECT pg_size_pretty(pg_database_size('logiflow')) AS database_size,
 (SELECT count(*) FROM data.raw_tracking_events) AS raw_rows,
 (SELECT count(*) FROM data.shipments) AS shipments,
 (SELECT count(*) FROM data.normalized_events) AS normalized;
SELECT count(*),min(duration_ms),avg(duration_ms),max(duration_ms),sum(input_count)
FROM data.pipeline_runs;
```

Observed snapshot was 13 MB, 2,520 raw rows, 840 shipments, 2,310 normalized events and 27 pipeline runs. Processing duration min/mean/max was 8 / 50.185 / 82 ms. Finalized inputs totaled 2,430.

A sanitized package is prepared under ignored `.local/review` with JSON reader evidence and these review documents. Member 2 review remains pending. No teammate verification is claimed.

## I. Automated verification

| Exact command | Exit | Observed result |
|---|---|---|
| `make check` | 0 | Ruff, strict mypy, 23 backend tests, four frontend tests, TypeScript, production build, unchanged OpenAPI snapshot and secret scan pass |
| `scripts/test_postgres.sh` | 0 | 45 real PostgreSQL integration/security cases pass in the final local gate |
| `npm --prefix e2e run test:e2e` | 0 | One live Chromium test passed, 593 ms total |
| `docker compose config -q` | 0 | Compose validates with isolated service credentials |
| `docker compose run --rm migrate` | 0 | Existing-volume and repeated migration verification pass |
| `docker compose exec -T api python -m logiflow.verify` | 0 | All finalized windows reconcile |

The integration suite covers fresh/repeated migrations, edited/missing history, schema/index existence, seed/clock identity, idempotent history initialization, real repeated windows, doubled volume, distinct sample faults/recovery, restart, empty windows, rollback/retry, duplicate accounting, terminal status guards, row/age backpressure, stale readiness, reset/pinning, unknown references and role denial.

During implementation, initial assertions expected twelve app tables and seven change rows. Inspection confirmed eleven P0 app tables plus the separate ledger, and six actual revision changes. These new assertions were corrected to the blueprint and executed behavior. Lint line-length/import issues were corrected. Staged review found a missing artifact hash projection, which was restored in additive migration 003 and regression-checked. Existing test coverage is preserved, with expected UI labels and readiness states updated for Phase 02.

## J. Runtime resource measurements

Three successive `docker stats --no-stream` samples during normal operation measured the following ranges. These are instantaneous samples including polling and batch bursts.

| Container | CPU | Memory |
|---|---|---|
| Simulator | 0–25.38% | 30.63–30.80 MiB of 256 MiB |
| API | 0.17–16.90% | 47.35–47.44 MiB of 512 MiB |
| PostgreSQL | 1.49–2.07% | 78.73–79.19 MiB of 512 MiB |

Startup from stopped API/simulator to both container health checks passing took 6.836 seconds with images already built and existing history. Database size and batch-duration measurements appear in section H. Default source production is measured as fifteen committed rows per five-second tick, with 90 rows per thirty-second window. Tests verify pausing at a thirty-row cap and at an aged-record retention limit without deleting evidence. This is bounded backpressure, with explicit reset required to reclaim retained source capacity. Long-duration capacity benchmarks and automatic evidence pruning are deferred. GitHub reports non-blocking runtime deprecation warnings for the existing action versions.

## K. Repository and CI evidence

Preflight matched `main`, clean tree, commit `9d5d96160e7184ca79d35ea52c9d52c3ca012c27` and annotated `phase-01-pass`. GitHub visibility was PRIVATE. Phase 01 CI run `50515782933` was independently checked as successful at that same SHA. Docker 29.8.1 and the existing PostgreSQL 18.7 volume were available. Both logical databases existed without source platform tables. No existing volume was deleted.

The staged implementation file list is presented to the owner before the authorized commit. Implementation commit `e047c9e0a339a21b636d4ebb9e2775c29832b3b5` was pushed directly to private main. All five jobs in [GitHub Actions run 50521070709](https://github.com/dharaksh2807-svg/custodian/actions/runs/50521070709) completed successfully, including actual PostgreSQL role-security tests and Playwright. No CI remediation was required. The subsequent acceptance closure updates this report only and is checked by its own CI before the `phase-02-pass` tag is pushed. Resolve the final release SHA using `git rev-parse phase-02-pass^{commit}`.

The implementation changed exactly these files.

```text
.env.example
.github/workflows/ci.yml
AGENTS.md
Dockerfile
Makefile
README.md
backend/custodian/api/routes.py
backend/logiflow/health.py
backend/logiflow/migrate.py
backend/logiflow/reset.py
backend/logiflow/simulator.py
backend/logiflow/verify.py
backend/migrations/custodian/001_metadata.sql
backend/migrations/logiflow/001_platform.sql
backend/migrations/logiflow/002_source_status.sql
backend/migrations/logiflow/003_artifact_hash.sql
backend/tests/integration/test_platform.py
backend/tests/unit/test_app_health.py
compose.test.yaml
compose.yaml
docs/API_CONTRACTS.md
docs/DATABASE_SECURITY.md
docs/ENVIRONMENT_SETUP.md
docs/LOGIFLOW_DATA_PLATFORM.md
docs/PHASE_02_ACCEPTANCE_REPORT.md
docs/SIMULATOR_RUNBOOK.md
e2e/foundation.spec.ts
frontend/src/app/App.tsx
frontend/tests/App.test.tsx
scripts/test_postgres.sh
```

## L. G02 gate matrix

| Gate | Status | Evidence |
|---|---|---|
| G02-01 starting state | PASS | Expected commit/tag, private main and successful G01 CI verified |
| G02-02 fresh migrations | PASS | Fresh isolated PostgreSQL cluster tests |
| G02-03 repeat migrations/seed | PASS | Repeated checksummed migration and history-seed tests |
| G02-04 schemas/roles | PASS | Sixteen source tables, eleven app tables, fourteen views and owner ledgers |
| G02-05 continuous ingestion | PASS | Wall-paced simulator commits persisted intake |
| G02-06 processing windows | PASS | Twelve prehistory and continued live windows |
| G02-07 healthy baseline | PASS | 90/90/0 healthy windows and healthy doubled-volume test |
| G02-08 transformation fault | PASS | 90 inputs, 60 outputs, 0 rejects, real v2 SQL filter |
| G02-09 schema mismatch | PASS | 90 inputs, 0 outputs, 90 actual validator rejects |
| G02-10 reconciliation | PASS | Independent reader queries and zero discrepancies |
| G02-11 reader write denial | PASS | Sixteen actual PostgreSQL permission-denial cases |
| G02-12 restricted data/truth isolation | PASS | Explicit views exclude payload/seed/ledger, private manifest absent |
| G02-13 credential isolation | PASS | Actual Docker environment-key inspection |
| G02-14 G01 regression | PASS | 23 backend, four frontend, one Playwright test and frozen contract |
| G02-15 P02 tests | PASS | 45 actual PostgreSQL cases |
| G02-16 resources/retention | PASS | Recorded measurements and cap/age backpressure tests |
| G02-17 Docker/health | PASS | DB/API/simulator healthy, readiness ok, local-only API |
| G02-18 secrets | PASS | Secret scan, ignored mode-0600 environment, precommit staged review |
| G02-19 documentation | PASS | Platform, security, runbook, setup, README and report |
| G02-20 push/CI | PASS | Private main pushed, all five jobs successful in run 50521070709 |

## M. Risks, limitations and decisions

Organizer synthetic-data acceptance, held-out format and private judge access remain unresolved external risks. Teammate review and independent second-machine reproduction have not occurred. Current telemetry comes from the local in-process fictional scan source. Source request latency measures that actual process and database work. No external carrier API is involved.

Implementation choices made within the authorized scope include separate owner-only migration schemas, UUIDv5 business identifiers, historical delayed scans, bucket-aligned revision activation, a simulator-only atomic control file and conservative backpressure. Bootstrap retains its existing administrative identity exclusively offline. PUBLIC CONNECT/TEMP on the dedicated cluster’s postgres/template1 databases is revoked to complete runtime connection isolation. The health response keeps the frozen Phase 01 literal while readiness and UI report current capabilities. Durations and wall times are actual measurements and are excluded from deterministic business comparisons.

Backpressure preserves retained evidence instead of automatically deleting old runs. Operator reset refuses application-referenced runs and preserves global topology/artifacts. Unfinalized intake remains persisted until its watermark and processing. The generic sample controls are public examples. No private evaluation mapping exists in runtime storage or the exported reviewer package.

## N. Phase 03 boundary

Source observation contracts, component topology, change/artifact history, finalized metric windows, validation/output traceability and app persistence are available for the next phase. Phase 03 is technically ready at the G02 integration boundary. Beginning it requires separate explicit owner authorization.
