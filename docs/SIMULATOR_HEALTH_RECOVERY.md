# Simulator health investigation

Inspected 20 December 2026 at approximately 19:55 UTC, 21 December IST. This is Phase 04 prerequisite work. The completed Phase 05 offline files retain their recorded content hashes.

The owner accepted this recovery. The later approved 168-logical-hour amendment supersedes the historical 24-hour retention review below. Current measurements, projections and requirements reconciliation are recorded in `RETENTION_AMENDMENT_REPORT.md` and `REQUIREMENTS_RECONCILIATION.md`.

## Finding

The running simulator repeatedly reports `source_backpressure`. A read-only query through its existing identity found 99,990 raw tracking rows and zero pending events. The configured source limit is 100,000 rows. Normal control is transform v1, contract 1, volume 1, capacity 0 and duplicates false. A normal tick produces 15 events. Its projected total of 100,005 exceeds the configured limit, so `Simulator.tick()` returns false before writing the batch.

The oldest and newest ingested observations are `2026-12-19T00:00:01Z` and `2026-12-19T09:11:06Z`. The last completed pipeline timestamp is `2026-12-20T02:39:48.060660Z`. At inspection the database clock was `2026-12-20T19:55:40.533995Z`. The health probe requires a completed run within the greater of ninety seconds or twice the processing bucket duration. Its stale result follows the stopped intake.

The active run is `9fe62230-1444-5ff7-83c9-dcb0c15fa972`. Current source database size is 157,013,695 bytes, including 47,792,128 bytes for the raw table and its indexes. Host free space is approximately 205 GiB. These are point-in-time measurements.

## Approved capacity amendment and implementation

At initial diagnosis, blueprint E1 specified a 100,000-row source cap and a target database footprint under 200 MB. `SimulatorSettings.source_max_rows` also validated a maximum of 100,000. Restoring continuous intake while retaining every row required an owner capacity amendment. The owner's preservation requirements ruled out the runbook's former export/reset recovery path for this incident.

The owner subsequently explicitly approved 2,000,000 source rows and a decimal 4,000,000,000-byte hard operating ceiling. The settings defaults and validation maxima, Compose environment, private local capacity settings, environment example, blueprint amendment and runbooks now consistently carry these values. The private configuration comparison verifies that all other lines, including credentials and provider settings, are preserved.

Row admission retains its existing global single-writer lock and counts raw rows, pending events and the proposed tick. Source database allocated bytes are checked before seeding, intake and every processing window. Admission stops 64 MiB below the storage ceiling. Warnings begin at 80% of either capacity and become critical at 90%. Failed storage probes close admission. Storage backpressure preserves pending finalization and reports the stop instead of advancing processing. Existing row/age guards remain effective.

The operating storage meter covers the source database's allocated tables, indexes and TOAST through `pg_database_size`. It has application write-admission authority. PostgreSQL physical allocation, WAL, temporary files, the metadata database and offline owner operations require separate monitoring and capacity management. There is no filesystem quota attached to the named Docker volume. A strict whole-volume 4 GB physical quota would require separate infrastructure work. The 64 MiB reserve provides headroom for bounded simulator work but does not establish a mathematical upper bound on physical allocations by all PostgreSQL processes.

## Actual recovery verification

The source database and retained simulator control volume were preserved. The simulator image was rebuilt and only the simulator service was recreated at approximately `2026-12-20T20:01:25Z`. The API retained `INVESTIGATION_ENABLED=false`. Its container was preserved. The `custodian-api` image was also rebuilt for the scheduled validation CLI. Existing source run identity and deterministic clock progress were resumed.

Independent queries using `custodian_reader`, without simulator reconciliation helpers, verified three consecutive complete windows beginning at `2026-12-19T09:11:00Z`, `09:11:30Z` and `09:12:00Z`. Each had 90 actual raw inputs, 90 actual normalized outputs, 90 accepted validations, zero rejects, zero duplicates, zero backlog, zero filtered records and zero invalid sequences. Completeness was 1.0 and the stored freshness metric was 5 seconds. Actual processing completion was recent, with 29.673 seconds age at the three-window capture. Logical event timestamps follow the original retained simulation clock.

The initial reader diagnostic referenced derived metric names absent from the persisted catalog and failed its assertion. The corrected diagnostic uses the actual stored metric names and independently verifies sequence counts from `observe.window_stats`. The successful result is retained in `.local/simulator-health-review/reader-recovery.json`.

At `2026-12-20T20:03:51.111650Z`, the measured source state was as follows.

| Measurement | Actual value |
|---|---|
| Raw source rows | 100,440 |
| Pending events | 0 |
| Remaining row admission | 1,899,560 |
| Source database allocated bytes | 157,734,591 |
| Remaining storage after 64 MiB reserve | 3,775,156,545 bytes |
| Age of latest pipeline completion | 4.978493 seconds |
| Additional raw rows since preservation snapshot | 450 |
| Allocated database growth from prior measurement | 720,896 bytes |
| Short-sample growth per new raw row | Approximately 1,602 bytes |
| Separate metadata database allocation | 25,310,911 bytes |
| Separately inspected PostgreSQL WAL directory | 81,932 KiB |

Extrapolating that short growth sample gives roughly 3.2 GB of source allocation at two million rows. Allocation patterns vary with indexes, maintenance, faults and workload. The actual row and storage guards remain independently enforced. Two-million-row load performance has not been exercised during recovery. Source query timeouts and storage probes retain their existing fail-closed behavior.

All three production containers reported healthy after recovery. The actual local-backend Playwright connectivity test passed. The capacity test suite covers upper/lower configuration bounds, both warning thresholds, exact reserve boundary, failed size probes and attempts to bypass storage admission through seed or processing entry points. A disposable PostgreSQL test forces storage backpressure and verifies source rows and tick progress are preserved. Complete final regression results are recorded below.

## Separate retention-age review

The default retention guard remains 24 logical hours, with the existing 1–168-hour validation bounds. It uses the oldest retained raw ingestion time and the next proposed logical tick. Recovery changed neither its comparison nor its configuration. At the measurement above, logical age was 33,215 seconds and remaining age headroom was 53,185 seconds, approximately 14 hours 46 minutes.

At the observed five-second cadence, the guard is projected to stop intake around 21 December at 16:20 IST. This is about two hours 35 minutes after the scheduled 13:45 IST continuation. Scheduling delays, CPU stalls and further operational changes can alter wall-clock timing. Source row count, logical retention age, storage usage and freshness must be rechecked in the actual acceptance environment immediately before T01. Extending retention requires a separate owner amendment.

## Preservation and regression evidence

Multiset comparison of canonical per-row hashes found zero missing or altered historical records across 99,990 raw source rows, 1,102 pipeline observations, 9,908 metric observations, 112 evidence records, 21 investigations, 18 drafts, 60 provider reservations and 56 provider results. New source and processing observations were appended normally. All five Phase 05 content hashes match their preservation snapshot. The preservation record is `.local/simulator-health-review/preservation-after-recovery.json`.

Final recovery verification passed 151 backend unit/security tests, including ten capacity-specific cases, and 170 disposable PostgreSQL integration tests in 264.71 seconds. Frontend Vitest passed four tests and Playwright passed one actual local-backend connectivity test. Ruff, mypy, frontend typecheck/compiler lint, production build, OpenAPI comparison, whitespace review and secret scanning passed. Existing deprecation warnings remain in the logs. These suites use deterministic provider fixtures and consume zero Gemini requests. Logs are retained as `recovery-check.txt`, `recovery-postgres.txt` and `recovery-playwright.txt` under the private recovery directory.

## Continuation and release boundary

The existing continuation remains ACTIVE for 21 December 2026 at 13:45 IST. Its identity, schedule, target thread and original quota preflight were verified after updating its prompt with the owner's new sequencing instructions. T01 now explicitly requires source-health qualification. After G04 acceptance, the Phase 04 release uses an explicit Phase 04 manifest, including any approved recovery change, with these exclusions.

```text
docs/PHASE_05_ACCEPTANCE_REPORT.md
docs/superpowers/plans/2026-12-20-phase05-evidence-verification.md
offline/phase05/
```

The continuation resumes Phase 05 at Task 2 only after the Phase 04 commit, push, exact-commit CI and annotated tag pass. Phase 06 remains outside scope.

Private diagnostic and preservation records are under `.local/simulator-health-review/`. Provider requests consumed during diagnosis are zero. Database resets, evidence deletions and quota-accounting changes performed during diagnosis are zero.
