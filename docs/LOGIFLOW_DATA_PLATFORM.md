# LogiFlow data platform

Entirely synthetic logistics telemetry for CUSTODIAN. No real people, addresses, tracking APIs or proprietary FedEx data are used. The Phase 00 blueprint remains authoritative.

## Data flow and clock

An independent Python process writes an in-process synthetic scan source to PostgreSQL. Every default five-second tick creates five fictional shipments and three historical scans per shipment. Scans describe creation, pickup and delivery over two logical hours. Origins and destinations differ across three fictional hubs. Seeded variation selects routes and standard or express service. Arrival follows event time. This is a delayed scan intake model, with a compressed simulation clock and synthetic source request measurements.

The same generator and processor populate twelve historical thirty-second windows on initial `run` or `seed`. Live execution then advances one tick per wall-clock interval. UUIDv5 identifiers depend on the public seed, UTC anchor, tick and record sequence. Restart derives the next tick from committed request rows. Seed and anchor are operator configuration and are absent from observation views. Clock geometry is stored as dataset version and incompatible clock changes for an existing run are rejected.

Ingestion windows use aligned UTC boundaries and a five-second watermark. Event time and ingestion time are distinct. The mart picks the latest event by event time then ingestion sequence. Once delivered, a shipment cannot regress. A later arrival with an older event timestamp remains in its own ingestion window and cannot rewrite finalized history.

## Database contracts

`logiflow.data` implements all sixteen Section F1 tables. `logiflow.observe` contains fourteen explicit projection views. Source events omit JSON payloads and expose a bounded canonical status projection to support independent filtering checks. Simulation runs, seed, administrative state and migration history are excluded. Hub references remain visible through shipment/source records. Every table containing both a run and a referenced per-run row uses a composite foreign key to prevent cross-run attachment.

`custodian.app` implements the eleven P0 Section F2 application tables, with investigation isolation constraints and a partial unique index for active attempts. These tables provide persistence contracts for subsequent authorized phases. Owner-only migration ledgers live in the separate `migration` schema in both databases. This placement consistently protects both ledgers through schema privileges. P1 replay and Level 2 persistence are deferred.

Each migration file is immutable after application. Its filename and SHA-256 checksum are recorded transactionally under an advisory lock. Missing, reordered or edited history causes failure. Repeated execution checks the full history. Existing Phase 01 volumes are upgraded by the explicit migration service, independently of Docker initialization scripts.

## Execution and failure semantics

Intake and each pipeline window have separate explicit transactions. Window processing reads persisted raw rows, validates strict JSON types, status, contract version and references, executes the selected fixed SQL predicate, writes unique normalized events, updates shipment summaries and records real window results. No arbitrary SQL enters through configuration. Duplicate event IDs preserve intake rows and are counted when the unique sink skips them.

A transaction failure rolls back all window effects. A separate sanitized SQLSTATE log records the failure. Restart retries the still-unfinalized window with the same deterministic identifiers. A crash between intake and processing leaves persisted intake available for retry. A crash after commit cannot duplicate a finalized window. A session advisory lock excludes concurrent simulator processes, including processes targeting different runs.

No synthetic success row is created on failure. Pipeline `partial` means actual rejection or filtering. `backlog_count` is zero for a committed window because every input received a disposition. Intake in unfinalized windows remains queryable as pending data. Empty explicit windows produce zero count metrics and omit undefined ratios and freshness.

## Metric definitions

All metrics describe one actual ingestion window and its recorded pipeline version.

| Metric | Definition | Unit |
|---|---|---|
| input_count | Raw rows within the run and half-open ingestion bucket | rows |
| output_count | Persisted normalized rows referencing the pipeline run | rows |
| rejected_count | Contract validation rows with reject outcome | rows |
| duplicate_count | Eligible intake skipped by unique run/event identity | rows |
| filtered_count | Accepted intake excluded by the selected SQL predicate | rows |
| completeness | Output divided by raw input, omitted for empty input | ratio |
| error_rate | Rejected divided by raw input, omitted for empty input | ratio |
| duration_ms | Actual monotonic processing time before final summary writes and commit | ms |
| freshness_sec | Logical bucket end minus newest output event timestamp, omitted without output | seconds |
| distinct_shipments | Distinct shipment IDs among actual window output | rows |
| invalid_sequence_count | Canonical status rank regressions in event-time/ingestion-sequence order | rows |

Ratios are constrained to [0,1]. Counts and durations are nonnegative. Finite checks reject NaN and infinity. Completeness includes transformation filtering and schema rejection. The mart statistic hash covers persisted normalized business fields. Source request latency measures the actual in-process generation and ingestion work, excluding final transaction commit. No external logistics API is contacted.

## Public sample interventions

These are disclosed sample mechanisms, with no hidden case manifest.

- Transformation revision `v2` actually adds `WHERE status <> 'delivered'`. Validation still accepts the source contract. Output drops by one-third and the current mart remains at pickup for affected new shipments. The stored artifact hash and diff describe the executed predicate.
- Source revision `2` changes a string status to an object. The strict version-1 validator encounters and rejects the incompatible payload shape. Source versions, rejection detail codes and output counts provide separate operational evidence.
- Volume multiplier `2` doubles intake through the same processing path. Healthy completeness and error rate stay at 1 and 0 respectively. Anomaly classification remains Phase 03 work.

Revisions take effect at the next aligned bucket boundary. A recovery revision affects subsequent intake. Historical rejects and filtered rows remain preserved, rather than being retroactively rewritten.

## Independent verification and retention

`python -m logiflow.verify` runs only with reader credentials. Its fixed SQL independently counts source events, normalized outputs, rejects, accepted rows, duplicate identities and distinct shipments, then checks recorded summaries and ratios. The runbook provides commands and a sanitized reviewer export. No teammate verification is claimed.

At the global raw row limit or logical age limit, ingestion pauses with a backpressure event. Default limits are 100,000 raw rows and 24 logical hours. This intentionally preserves evidence and all foreign keys. There is no automatic deletion of incident windows. Retained rows also bound supporting run/window records generated by the simulator. Operators export evidence and explicitly reset an unreferenced stopped run to resume after capacity exhaustion. Disk footprint is measured separately and may grow through PostgreSQL WAL or manual owner operations. App metadata retention is an operator policy until its producing features are authorized.

## Phase 03 boundary

Stable run IDs, bucket boundaries, artifact/change history, component edges, source/validation/output records and finalized metric windows are available through `observe`. API runtime credentials remain reader-only for the source. Metadata tables are ready for future detector/tool persistence. Phase 03 requires separate owner authorization.
