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

At a row, allocated-database storage or logical age limit, the simulator applies safe backpressure and retains evidence and foreign keys. The owner-approved defaults and maxima are 2,000,000 raw rows and 4,000,000,000 source-database bytes. Pending events and the proposed tick count against row admission. Storage admission checks run before seeding, intake and each processing window, reserving 64 MiB below the ceiling. Warnings begin at 80% and become critical at 90%. Failed size probes prevent further simulator writes. The owner-approved retention admission horizon is 168 logical hours, within the existing 1–168-hour validation bounds. The age comparison remains active, preserves historical records and is measured independently from wall-clock processing freshness. No automatic deletion occurs. During Phase 04 recovery, historical rows and evidence must be preserved. PostgreSQL WAL, temporary files, metadata storage and owner operations require separate inspection because the simulator's database-size admission guard has no filesystem-quota authority. See `SIMULATOR_HEALTH_RECOVERY.md` for measured storage and remaining capacity.

## Phase 03 boundary

Stable run IDs, bucket boundaries, artifact/change history, component edges, source/validation/output records and finalized metric windows are available through `observe`. API runtime credentials remain reader-only for the source. Metadata tables are ready for future detector/tool persistence. Phase 03 requires separate owner authorization.

## Phase 03 observations and mechanisms

Migration `004_source_queue.sql` adds a simulator-only pending-batch queue and an observed backlog snapshot on source requests. Delivered queue payloads are cleared after intake commits. Pending batches survive restarts and source retention limits include their event counts. The source enforces a per-window request capacity when configured. Four bounded attempts per tick produce actual 429 outcomes after capacity is consumed. Recovery serves up to four pending batches per tick until the queue drains. Resume position comes from the largest persisted logical request time, preserving Phase 02 runs with one request per tick.

The existing source-event projection now includes JSON type names for status and contract version. Payloads remain within the writer boundary. Component domains use source, ingestion, contract, transformation and data_quality. Existing source migrations remain checksummed and unchanged.

Duplicate intake repeats event identities under distinct intake IDs and sequences. Version v1 deduplicates successfully. Version v3 actually executes a join between normalized output and intake by event identity for the historical aggregate. Repeated intake inflates that aggregate while the normalized sink remains unique. `compare_counts` exposes the discrepancy between aggregate output and independently counted normalized output.

Version v4 actually maps created to delivered and delivered to created. Validation accepts the structurally valid source data and the pipeline succeeds. Event-time ordering then reveals shipment progression violations. Artifact hashes describe the executed fixed aggregate SQL or mapping.

### G2 metric definitions

All metrics are derived from finalized thirty-second windows through fixed SQL in `custodian/db/source_reader.py`. Complete observations can describe degraded processing. A partial pipeline status therefore differs from incomplete evidence. Derived metric UUIDs identify the pipeline-run/catalog calculation and can be resolved through the detector ledger. Source references identify actual view records and aggregate predicates.

| Metric | Calculation and grain |
|---|---|
| source_attempt_count | Recorded source requests, including bounded retries |
| source_success_count | Recorded requests with a 2xx outcome |
| source_429_rate | Requests returning 429 divided by all recorded requests |
| ingestion_count | Actual raw intake rows, including repeated event identities |
| backlog_count | Maximum of unvalidated raw intake and recorded pipeline backlog, plus the last source-queue snapshot in the window |
| pipeline_error_rate | Failed finalized component runs divided by attempted finalized component runs in the processing window |
| rejection_rate | Distinct rejected intake IDs divided by raw intake IDs |
| duplicate_rate | Raw intake rows minus distinct event IDs, divided by raw intake rows within the window |
| output_count | Actual historical emitted aggregate row count, computed by the running implementation and persisted in window_stats |
| distinct_shipments | Distinct shipment IDs in the normalized sink for that window |
| completeness_ratio | Distinct normalized event identities divided by distinct accepted event identities eligible for new output, excluding identities already normalized before this run attempt |
| freshness_lag_s | Logical bucket end minus latest successfully processed event time known by finalization, including preceding windows |
| invalid_sequence_rate | Shipments with a decreasing status rank in event-time/ingestion order divided by inspected shipments |
| latency_ms | Mean measured source-request execution latency in milliseconds |

`compare_counts` retains normalized sink counts separately from emitted aggregate counts. It also exposes accepts, rejects, raw duplicates, unprocessed backlog and accepted-but-unemitted identities. The Phase 02 output/raw `completeness` and reject/raw `error_rate` observations retain their original definitions.

Zero denominators produce null values with `undefined_denominator`. Absent request observations produce unavailable source metrics. Missing finalized windows have empty metric lists and explicit unknown decisions. Count zero is returned only for an observed scope with no matching records. Event and shipment grains are separated by tool contracts.

### Deterministic decisions

`g2-v1` uses the preceding twelve eligible complete windows, median and MAD. The scale floor is 0.02 for rates, max(3, 0.1 × median) for counts, 5 seconds for freshness and 5000 milliseconds for source latency. Threshold z is 4 with two consecutive windows and materiality. The detector records its full configuration, preceding metric IDs, observed value, scale, z, candidate metrics, component domain and source IDs.

Material thresholds are completeness below 0.90 with twenty eligible events, rejection/duplicates/429 above 0.10 with twenty observations and a rise over baseline exceeding 0.05, freshness above sixty seconds and shipment progression violations above 0.05 with twenty inspected shipments. Failed runs with nonzero input and material progression violations trigger immediately. Sustained actual 429 outcomes can trigger during warm-up. Missing readings break persistence.

A sustained completeness ratio below 0.5 or failed processing is high severity. Zero downstream output with twenty eligible events in two windows is critical. Other material persistent degradation is medium, candidates are low and supported false alarms are info. Warm-up and insufficient history remain unknown. Positive volume deviations require corroborating health before dismissal as demand surge. Fully effective deduplication is separately recorded as a false alarm. Abnormal windows stay outside every baseline series.

The monitor persists cursor, history, active episodes, recovery and missing-window states atomically with decisions and signals. An advisory lock serializes polls. Two healthy windows rearm a metric. Actual dependency edges and overlapping time clusters correlate related signals into an incident. Incident state stays open for later investigation lifecycle handling. Phase 03 creates no provider jobs automatically.
