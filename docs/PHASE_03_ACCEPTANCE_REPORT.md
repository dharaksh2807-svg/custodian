# Phase 03 acceptance report

Verified 19 December 2026 UTC. Owner Dharaksh Kataria. Entirely synthetic local telemetry.

## A. Executive verdict

PASS. All mandatory G03 detector, tool, security and mechanism checks pass locally and in all five jobs of implementation CI run 50527030609. The documentation closure is verified by its own CI before the annotated acceptance tag is created. Phase 04 requires separate owner authorization.

The implementation provides deterministic detection and reusable evidence retrieval. Provider usage for this phase is zero. The persisted probe is an explicitly labelled metadata-only tool-contract verification, with provider mode mock and an unused model identifier. Its terminal state is interrupted with `phase03_tool_verification_complete`. It represents ten actual PostgreSQL tool calls.

## B. Starting state and exact changes

Verified clean main at `8820ff1d4d9effad44dd58980d8be8eddf9040ce`, annotated `phase-02-pass`, matching private remote `dharaksh2807-svg/custodian`. The preceding CI run `50521294754` was successful. Existing DB/API/simulator containers were healthy. Existing persistent data and migration history were preserved.

Tracker coverage is L07, L14, L16 and the detector portion of L08.

Added a fixed observation reader, fourteen-metric catalog, median/MAD detector, durable decision/cursor/signal/incident persistence, five-second API monitor, paginated signal endpoint, ten-tool schemas/templates/gateway, immutable evidence/cutoff protections, source queue throttling, duplicate aggregation and status-mapping mechanisms, unit/integration/security coverage, compatible OpenAPI additions, phase target, CI scope label and documentation.

Source migration `004_source_queue.sql` adds one operational writer-only table, backlog snapshots, safe field-type projections and component domains. Metadata migration `002_detector_evidence.sql` adds one decision table, signal basis/version/correlation, immutable investigation scope and append-only evidence/tool-call grants. Counts are seventeen source tables, twelve application tables and fourteen existing observation views. Prior migrations, dependencies, credentials, local networking and Phase 01/02 API structures remain preserved.

The exact staged file list appears below. The authoritative blueprint was checked against the starting release.

## C. Metrics, baseline and configuration

Definitions are recorded in `LOGIFLOW_DATA_PLATFORM.md` and implemented by fixed SQL in `backend/custodian/db/source_reader.py` plus `monitor/catalog.py`.

| Metric | Numerator or observed quantity | Denominator / grain |
|---|---|---|
| source_attempt_count | Actual request rows including retries | Requests |
| source_success_count | Actual 2xx request rows | Requests |
| source_429_rate | Actual 429 rows | All request rows |
| ingestion_count | Raw persisted intake rows | Intake events |
| backlog_count | Max(unvalidated intake, recorded pipeline backlog) plus final source queue snapshot | Due events |
| pipeline_error_rate | Failed finalized component runs | Attempted finalized component runs |
| rejection_rate | Distinct rejected intake IDs | Raw intake IDs |
| duplicate_rate | Raw rows minus distinct event identities | Raw rows within the bucket |
| output_count | Executed historical emitted aggregate rows | Event-level output |
| distinct_shipments | Distinct normalized shipment IDs | Shipments |
| completeness_ratio | Distinct processed event IDs | Distinct contract-accepted IDs eligible for new output |
| freshness_lag_s | Bucket end minus latest known successful event time | Seconds, including prior successful windows |
| invalid_sequence_rate | Distinct shipments with decreasing progression rank | Inspected shipments |
| latency_ms | Mean actual source request execution latency | Milliseconds |

Accepted-but-filtered identities remain eligible for completeness. Rejected intake is tracked separately. Prior normalized event identities are excluded from expected new eligible output. Output aggregation and normalized sink counts remain separate. `compare_counts` rejects comparisons between event and shipment grains. Undefined denominators and unavailable observations stay null. Missing finalized windows produce unknown ledger entries with empty metric lists.

Threshold version `g2-v1` uses twelve preceding complete eligible windows, excluding the current window and abnormal windows. Median/MAD robust z uses `max(1.4826 × MAD, minimum scale)`. Floors are 0.02 for rates, max(3, 10% of median) for counts, 5 seconds for freshness and 5000 ms for latency. Default z is 4, with two-window persistence, twenty-observation materiality for rates and two healthy windows for rearming. Full configuration and twelve baseline metric IDs are persisted with each decision/signal. Warm-up stays unknown.

Materiality is completeness <0.90, rejection/duplicates/429 >0.10 with a rise >0.05 above baseline, freshness >60 seconds, invalid progression >0.05, backlog at least twenty and latency increase above 5000 ms. Immediate exceptions cover a failed run with nonzero input and material progression violations. Sustained observed 429s can trigger during warm-up. High severity covers failed runs or sustained completeness <0.5. Zero output with at least twenty eligible events for two windows is critical. Other persistent material degradation is medium. Candidates are low and supported false alarms info.

## D. Actual baseline and anomaly evidence

Persistent source run `9fe62230-1444-5ff7-83c9-dcb0c15fa972` retains the Phase 02 history and new executed samples. Snapshot at 18:38:04 UTC independently reconciled 137 finalized windows through the reader role. Healthy complete windows contain 90 inputs, 90 outputs, thirty shipments, zero rejects, completeness 1 and freshness 5 seconds. Baseline median/MAD for completeness is 1/0, giving scale 0.02. Count baseline 90/0 gives scale 9.

| Executed observation | Logical window(s), UTC | Actual evidence |
|---|---|---|
| T01 SQL filtering | 00:59:30, 01:00:00, 01:00:30 | Each has 90 raw/accepted inputs, 60 normalized outputs, zero rejects, thirty accepted-but-filtered events, completeness 60/90 |
| T01 signal | 01:00:00 | `20399521-852d-42be-a4f9-84fe69a330c6`, observed 0.666666666666667, baseline 1, scale 0.02, z −16.666666666666668, medium |
| T01 correlated freshness | 01:00:30 | `fa6e376b-5538-4f60-996a-94cea0f617dd`, observed 95 s, baseline 5 s, z 18 |
| T02 source schema mismatch | 01:02:30, 01:03:00, 01:03:30 | Each has 90 raw inputs, ninety actual validator rejects, zero accepted/eligible/output events |
| T02 rejection signal | 01:03:00 | `06c9d3e1-09ef-4e6c-9646-68700bb6382c`, observed 1, baseline 0, scale 0.02, z 50, medium |
| T02 output signal | 01:03:00 | `6c090d18-860e-452b-ae15-6daa42244cfd`, observed 0, baseline 90, z −10, high |
| Recovery | 01:04:00–01:05:00 and 01:07:30 onward | 90 actual inputs and outputs, zero rejects |

T02 completeness is undefined because eligible count is zero. Rejection and output observations retain the loss evidence. The detector receives observation counts and timestamps only. It reads no operator control, scenario name, hidden label or predetermined diagnosis. Actual artifact/validation details remain available through tools for subsequent investigation.

T03–T05 execute against real isolated PostgreSQL with the same simulator and pipeline code. T03 records 68 actual 429s across nineteen ticks with four attempts each, preserves at least 180 queued events, processes thirty events in a subsequent capacity-limited window and drains the queue after recovery. T04 v3 accepts 180 raw rows, emits ninety unique normalized events and computes an actual 180-row aggregate through the defective join. An independent normalized/intake join reproduces that count and detector signals are real incidents. Its clean-dedup control retains ninety outputs and produces zero real incidents. T05 v4 succeeds with ninety outputs while actual status mapping creates progression violations in thirty of thirty inspected shipments, triggering immediately. All five mechanisms are implemented and covered. Their held-out autonomous diagnosis evaluation belongs to later gates.

## E. Normal-surge results

The persistent doubled-volume control has 180 inputs and outputs, sixty shipments, zero rejects and completeness 1 at 01:06:00 and 01:06:30. At 01:06:00 the detector records three info false alarms for ingestion, output and shipment volume, with z 10. Signal IDs are `397deae4-1251-4746-affd-e507b6edb1b3`, `2c5a6d48-3847-4610-86d2-3c07a9071dd0` and `300295a2-debc-4372-8b7c-289a805d7059`. These two complete surge windows produce zero real incidents, or 0/2 window false positives. Transitions also preserve healthy counts and rates. The isolated PostgreSQL surge control likewise produces zero real incidents and three supported volume dismissals.

This is a public deterministic negative control. A held-out population false-positive rate remains unmeasured.

## F. Tool registry and actual captures

Probe investigation `f3c345f8-d7a4-4327-bd94-da36dee0578e` used source scope 00:59:00–01:00:30 UTC and immutable cutoff `2026-12-19T18:48:36.342705Z`. Every response validates the canonical version-1 envelope and strict discriminated fact schemas. Replay is excluded as P1.

| Tool | Status | Returned facts | Actual evidence UUID |
|---|---|---|---|
| get_metrics | ok | 6 | `6659026a-ec40-48f3-b2ce-521227d72eed` |
| get_pipeline_runs | ok | 3 | `2f281868-de88-4980-a2b3-6e8297d17560` |
| compare_counts | ok | 3 | `38c1edc8-14e7-4e46-87c7-23d85cf5b1f8` |
| get_quality | ok | 3 | `6e60d5be-c4a6-40cb-a92d-d1631dafa82d` |
| get_logs | ok | 3 | `b808acbc-d80e-4ade-8d22-e3c515ab3991` |
| get_source_requests | ok | 1 | `e678984f-2b56-40dc-b0d5-817edd801438` |
| get_changes | ok | 1 | `a2ac2bb4-5e11-4989-a898-76e538006540` |
| get_dependencies | ok | 1 | `a8a42879-01e9-4c0e-a0b9-bc941986760d` |
| get_event_samples | partial | 3 | `100e808f-801b-4643-8f76-5df7df596388` |
| get_evidence | ok | 6 | `6a244b71-5e27-47f4-852f-67ca78d79319` |

The event sample deliberately requests three rows from a larger actual result. Its truncation and partial completeness are explicit. `get_evidence` reproduces previously issued sanitized facts and scope within the same investigation. Tests cover raw, normalized and historical mart sample projections, known/unknown references, all argument schemas, filters, graph direction/depth, empty and partial results, immutable cutoff, source outage, SQL timeout and large output caps.

Source references retain actual pipeline/run/stat/event/log/change/edge keys or exact bounded aggregate predicates. Derived metric IDs are reproducible pipeline/catalog calculation identities. Stored evidence contains the sanitized response, canonical schema and SHA-256 of sorted-key canonical JSON. Final captures use template version v2 and quality template v3. Initial development v1 captures retain their original deterministic model-serialization digests and remain immutable. Source groups survive evidence retrieval, allowing later verification to distinguish independent observations from repeated citations.

## G. Security and SQL access proof

Actual reader grants allow SELECT on curated observe views only. The original sixteen prohibited-operation tests and nine wrong-database login tests pass. They cover DML, DDL, TEMP, source/seed/ledger access, role switching and server-file access. Additional metadata tests deny evidence/tool-call/decision updates and enforce immutable investigation cutoff. Gateway scope-override attacks execute against all ten tools. Unknown tools, arbitrary SQL, unknown identifiers, cross-job evidence, unknown shipments, mixed grains and future/out-of-run ranges fail closed.

Source queries use fixed templates and parameter binding in repeatable-read read-only transactions. Defaults enforce two-second statements, 500 ms lock waits and bounded work memory. Tool ranges cap at thirty minutes. Detail limits are twenty, requests fifty, changes ten, aggregate/metric facts two hundred, graph depth three and nodes thirty. Structured output caps at 8192 bytes and log text at 2000 characters per response. Long excerpts, row limits and unavailable data preserve partial/empty/error states.

The quiescent persistent probe hashed every row from all fourteen observation views before and after ten tools. Both digests were exactly

`bc6a871127afc6b99e5282709d54dd9f62f82d6a0dd50b98f86694743ec59bb3`.

Malicious log tests retain instruction-like strings as explicitly untrusted data, redact secrets and email addresses, reject unauthorized tool dispatch and preserve source records. No Gemini call or prompt-selection script participates. Actual API/simulator credentials remain service-specific, database ports stay unpublished and API exposure stays `127.0.0.1:8000`.

## H. Independent queries and reproducibility

Executed `docker compose exec -T api python -m logiflow.verify`, which independently reconciled all 137 source windows. Its complete SQL is `RECONCILE` in `backend/logiflow/verify.py`. A separate actual count query used for the probe was

```sql
SELECT p.bucket_start, p.pipeline_run_id, p.input_count, p.output_count,
 p.rejected_count, w.output_rows, w.distinct_shipments,
 (SELECT count(DISTINCT v.intake_id) FROM observe.validation_results v
  WHERE v.pipeline_run_id=p.pipeline_run_id AND v.outcome='accept') AS actual_accepted,
 (SELECT count(*) FROM observe.normalized_events n
  WHERE n.pipeline_run_id=p.pipeline_run_id) AS actual_normalized
FROM observe.pipeline_runs p
JOIN observe.window_stats w USING(run_id,pipeline_run_id)
WHERE p.run_id=%s ORDER BY p.bucket_start DESC LIMIT 30;
```

The T04 independent aggregate comparison is

```sql
SELECT count(*) FROM observe.normalized_events n
JOIN observe.source_events r USING(run_id,event_id)
WHERE n.pipeline_run_id=%s AND r.ingested_at>=%s AND r.ingested_at<%s;
```

Parameters are bound run/pipeline UUIDs and actual window timestamps. Tool templates and argument models are committed source. Sanitized local exports are retained in ignored `.local/phase03-review/evidence.json` and `reconciliation.json`. Persistent evidence, source keys, query versions, predicates and hashes also remain in the metadata database. Reproducible automated proofs run in the isolated tmpfs cluster. Independent teammate or second-machine verification remains pending.

## I. Verification and resources

| Command | Actual result |
|---|---|
| `make check-phase03` | Exit 0, Ruff, strict mypy, 57 backend unit/security tests, four Vitest tests, TypeScript, production build, OpenAPI drift check, secrets and 95 actual PostgreSQL cases |
| `make test-e2e` | Exit 0, one Chromium test, 697 ms total |
| `docker compose build` and repeated migration startup | Exit 0, preserved existing volume and historical migration checksums |
| `docker compose config -q` | Exit 0 |
| `python -m logiflow.verify` inside API | Exit 0, 137 reconciled windows |
| Ten-tool persistent probe | Actual evidence UUIDs, bounded schemas and identical source checksums |

PostgreSQL test count increased from 45 to 95 while retaining the earlier cases. Existing fixture assertions now include the additive table/migration counts, use explicit signal columns and isolate app metadata between throwaway source runs. Deterministic unit inputs and incomplete-observation fixtures are explicitly labelled. Actual simulator/SQL execution supplies primary acceptance evidence.

One post-recovery sample measured PostgreSQL 28 MB with 137 pipeline windows, processing min/mean/max 7/63.788/142 ms. Container CPU/memory snapshot was simulator 0% / 31.12 MiB, API 1.13% / 50.68 MiB and PostgreSQL 3.85% / 225.1 MiB, within existing limits. These are point-in-time observations. Query and storage limits remain enforced independently of those measurements.

## J. Corrections, limitations and decisions

The final reset guard serializes with detector polling and preserves source runs referenced by monitor cursors or decision evidence. Missing ranges longer than thirty minutes advance in bounded chunks while recording unknown buckets. Metadata connection and transaction failures return canonical error envelopes. Immediate severe failures and sustained throttling retain distinct auditable reason codes. These boundary regressions pass in real PostgreSQL. The open reproducible Phase 03 defect count after final verification is zero.

Final review tightened quality retrieval to each rule's registered component and added actual status/component grouping. Quality template v3 rejects cross-component requests. Earlier captures retain their original predicates and a nullable per-rule component field for schema compatibility. The final gateway sanitizes every serialized fact and source reference centrally, including source event text and graph relations. Additional real PostgreSQL regressions prove quality scoping/grouping and event-field redaction without source mutation.

Development tests exposed a missing-observation persistence reset, an output-cap status-length edge, insufficient queue drainage and a clean-dedup intake-volume false positive. Each was corrected and the full suite rerun. API pagination assertions were corrected to compare real signals without assuming metric sort order. Dependency source references were updated when its typed payload became a graph summary.

An earlier development-only freshness signal `79cb1d58-b133-421d-abf4-7be3c076ad3d` used current-window output and overstated lag as 3605 seconds. The final calculation includes prior successful event observations and independently yields 65 seconds for that window. Its original observed value and immutable decision ledger remain preserved. The signal is now unknown/info with reason `superseded_metric_calculation`, and an append-only correction audit records 65 seconds, source pipeline key and correction timestamp. Accepted fresh proof uses windows beginning 00:59:30 and the corrected calculation.

Implementation choices within scope include the writer-only persistent source queue, separate unique-sink versus emitted-aggregate counts, reconstructed historical mart samples from immutable normalized records, stable opaque signal cursors and an 8 KiB structured-response cap with a separate 2 KiB log budget. Threshold values follow the blueprint defaults. Legacy Phase 02 metric semantics remain intact.

Organizer acceptance of synthetic telemetry, hidden evaluation format and private judge access remain external uncertainties. Independent teammate review, second-machine install and held-out diagnosis evaluation are later-phase work. Production detection accuracy remains unevaluated beyond the disclosed public synthetic cases. SDK/HTTP status deprecation warnings remain non-blocking. Autonomous Gemini investigation, confidence verification, full dashboard, replay and Level 2 remain gated by their separate authorizations.

## K. G03 gate matrix

| Gate | Status | Evidence |
|---|---|---|
| G03-01 starting commit/tag/private main/clean state | PASS | Recorded preflight and preceding successful CI |
| G03-02 blueprint and prior implementation review | PASS | Complete blueprint, reports, security/platform/runbook/migrations/tests read |
| G03-03 full fourteen-metric catalog | PASS | Actual finalized observations and metric contracts |
| G03-04 denominators/grains/missing data | PASS | Independent SQL, null and mixed-grain tests |
| G03-05 twelve-window median/MAD and exclusions | PASS | Ledger configuration, IDs and unit/PostgreSQL tests |
| G03-06 warm-up/incomplete/stale state | PASS | Unknown states, missing ledger windows, source freshness/readiness |
| G03-07 materiality/persistence/severity | PASS | Actual T01/T02 and severity/exception regressions |
| G03-08 healthy surge | PASS | Persistent 0/2 false-positive windows and SQL control |
| G03-09 dedup/correlation/recovery/rearming | PASS | Atomic cursor/state and two real repeated episodes |
| G03-10 actual T01/T02 detection | PASS | Persistent signal IDs and independent 90/60/0 and 90/0/90 counts |
| G03-11 actual T03/T04/T05 mechanisms | PASS | Real queue/429, join inflation, clean control and mapping SQL tests |
| G03-12 all ten tools and typed schemas | PASS | Actual persistent captures and per-tool PostgreSQL tests |
| G03-13 fixed SQL/binding/identifiers | PASS | Registry source and injection/scope override tests |
| G03-14 time/cutoff/run/reference scope | PASS | RFC3339, range, immutable cutoff, cross-job/unknown-reference tests |
| G03-15 row/time/output/resource bounds | PASS | Actual timeout, large-result and excerpt tests |
| G03-16 canonical envelope/evidence persistence | PASS | Gateway UUIDs, source references, hashes and append-only storage |
| G03-17 read-only/source integrity | PASS | Role denials and equal fourteen-view checksums |
| G03-18 untrusted logs/truth/secrets isolation | PASS | Injection/redaction, curated views and secret scans |
| G03-19 Phase 01/02 regressions/API compatibility | PASS | Retained earlier cases, frontend/e2e and additive OpenAPI |
| G03-20 docs/Makefile/CI integration | PASS | Exact implementation file set and phase target |
| G03-21 local full suite/runtime resources | PASS | 57 backend, 95 PostgreSQL, four frontend, one Playwright |
| G03-22 authorized push/final CI/tag | PASS | Private main, all five implementation CI jobs pass, acceptance tag gated on closure CI |
| G03-23 Phase 04 technical interface readiness | PASS | Generic tool declarations, evidence and persisted signals available |
| G03-24 Phase 04 start authorization | DEFERRED | Separate owner authorization required |

## L. Repository closure

The initial implementation commit `b3eabe29531d1aea3a77411d9138ca5bedec6fcb` used the requested message and passed [CI run 50525245802](https://github.com/dharaksh2807-svg/custodian/actions/runs/50525245802). Quality-scope and sanitization corrections in `a5427ebf38322ddffa9b9e167fe0a19f422cd7b1` passed [CI run 50525919676](https://github.com/dharaksh2807-svg/custodian/actions/runs/50525919676). Source-reset pinning in `a9b69036db69dc2a4a02ac16e4cf890491897f18` passed [CI run 50526266448](https://github.com/dharaksh2807-svg/custodian/actions/runs/50526266448).

Final implementation commit `a92d0c8e9696c3251396ec03c9ec4d5d4b057b08` passed all five jobs in [CI run 50527030609](https://github.com/dharaksh2807-svg/custodian/actions/runs/50527030609). It includes the bounded long-gap cursor, typed metadata-outage response and immediate-failure reason codes. The final local gate passed 57 backend tests, 95 PostgreSQL cases, four frontend tests and one Playwright case. Actual credential-key inspection confirmed API/writer separation. Source services were rebuilt, migrations reverified and all three containers were healthy.

The documentation-only closure changes this report. Its own CI must pass before `phase-03-pass` is created and pushed. The annotated tag records the final CI run and exact release commit. Resolve the release with `git rev-parse phase-03-pass^{commit}`. The complete Phase 03 file set follows. Phase 04 awaits separate owner authorization.

### Exact staged file set

```text
.github/workflows/ci.yml
AGENTS.md
Makefile
README.md
backend/custodian/agent/tool_contracts.py
backend/custodian/agent/tool_queries.py
backend/custodian/agent/tools.py
backend/custodian/api/routes.py
backend/custodian/api/signals.py
backend/custodian/db/__init__.py
backend/custodian/db/source_reader.py
backend/custodian/logging_utils.py
backend/custodian/main.py
backend/custodian/monitor/__init__.py
backend/custodian/monitor/catalog.py
backend/custodian/monitor/detector.py
backend/custodian/monitor/service.py
backend/logiflow/reset.py
backend/logiflow/simulator.py
backend/migrations/custodian/002_detector_evidence.sql
backend/migrations/logiflow/004_source_queue.sql
backend/tests/integration/test_phase03.py
backend/tests/integration/test_platform.py
backend/tests/unit/test_detector.py
backend/tests/unit/test_tools.py
docs/API_CONTRACTS.md
docs/DATABASE_SECURITY.md
docs/LOGIFLOW_DATA_PLATFORM.md
docs/PHASE_03_ACCEPTANCE_REPORT.md
docs/SIMULATOR_RUNBOOK.md
docs/openapi_v1.json
```
