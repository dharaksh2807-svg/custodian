# Retention amendment and reconciliation completion report

Verified 21 December 2026 IST, 20 December UTC. Entirely synthetic telemetry. The owner accepted the prior simulator recovery and explicitly authorized this retention-admission extension.

## Verdict and starting state

The 168-logical-hour retention amendment is implemented and running, with the age guard retained. Independent source checks and regression pass. G04 remains PARTIAL pending scheduled live T01 acceptance. The requirements review identifies substantial incomplete Level 1 coverage and requires owner review before additional implementation changes Phase 05 scope.

Repository identity is `https://github.com/dharaksh2807-svg/custodian.git`, branch `main`, HEAD `27273261596d687469738b02bd4233b45e162ea8`. Starting status contained 52 modified/untracked entries. The accepted recovery report and preservation records were inspected. A new per-file baseline is retained in `.local/retention-review/start.json`. All five Phase 05 hashes matched at entry and after the amendment.

Accepted genuine T02, investigation `668b72b0-dec4-4e02-a8f0-101d9c2b9159`, was read from metadata with state `draft_complete`, code `draft_validated`, provider mode live, three requests and seven tools. Its independent manual acceptance remains recorded in the Phase 04 report. The task consumed zero Gemini requests. [Accepted recovery](SIMULATOR_HEALTH_RECOVERY.md), [Phase 04 acceptance](PHASE_04_ACCEPTANCE_REPORT.md)

## Authorized changes

`SOURCE_RETENTION_HOURS` now defaults to 168 in simulator settings, Compose and the environment example. The ignored mode-0600 local configuration was changed only for this setting. Validation remains 1–168 hours. The existing comparison between the next proposed logical tick and the oldest retained raw ingestion timestamp remains active. At the horizon it applies backpressure and retains historical records.

The two-million-row ceiling, decimal four-billion-byte source-database admission ceiling, 64 MiB reserve and 80%/90% capacity warnings are preserved. Credential, provider-accounting and demonstration-reserve settings are preserved. Investigation deadlines and provider timeout policy were reviewed without modification.

The simulator and owner-CLI image were rebuilt, then only the simulator service was recreated using its retained database and control volume at `2026-12-20T20:15:56Z`. The same run, seed, anchor and normal controls resumed. The API container remained on its existing configuration with live investigation disabled. [Settings](../backend/logiflow/simulator.py), [Compose](../compose.yaml), [blueprint amendment](PHASE_00_MASTER_TECHNICAL_BLUEPRINT.md)

## Independent post-amendment observations

The existing reader-only diagnostic was reused with the amendment restart timestamp. It uses actual curated source counts, normalized rows, validation results, metric rows and window statistics, independently of simulator reconciliation helpers.

| Pipeline observation | Logical window start | Actual raw/accepted/normalized rows | Quality |
|---|---|---|---|
| `55c258d5-38ea-5970-b658-0c905d28094a` | 19 December 09:25:30 UTC | 90 / 90 / 90 | Complete, succeeded |
| `df75097d-ac85-5769-a3ec-367cd65a170f` | 19 December 09:26:00 UTC | 90 / 90 / 90 | Complete, succeeded |
| `93ac0eb9-5024-5964-8667-b0bb0a7ad2f1` | 19 December 09:26:30 UTC | 90 / 90 / 90 | Complete, succeeded |

All three consecutive thirty-second windows had zero rejected, duplicate, backlogged, filtered or invalid-sequence records. Completeness was 1.0 and the stored logical freshness metric was five seconds. The capture at `2026-12-20T20:17:21.124860Z` found the latest pipeline completion 4.188822 seconds old. All three production containers subsequently reported healthy. Raw detail is retained in `.local/retention-review/reader.json`.

Logical window timestamps follow the original retained simulation clock. Recent processing completion establishes current pipeline activity. Wall-clock age of the oldest record and the simulated admission age are separate measurements.

## Capacity and physical-storage measurements

The following source measurements were captured at `2026-12-20T20:20:54.339726Z`. Metadata, WAL and host/VM free-space probes were taken immediately afterward through their separate existing access paths.

| Measurement | Actual value |
|---|---|
| Raw rows / pending events | 103,500 / 0 |
| Remaining row admission | 1,896,500 |
| Source database allocated bytes | 162,305,727 |
| Source admission ceiling / reserve | 4,000,000,000 / 67,108,864 bytes |
| Remaining source-storage admission | 3,770,585,409 bytes |
| Metadata database allocation | 25,687,743 bytes |
| WAL directory allocation | 81,932 KiB |
| Entire PostgreSQL data directory | 289,956 KiB |
| Host filesystem free space | 219,993,444,352 bytes, approximately 205 GiB |
| Container filesystem available space | 886,498,036 KiB |
| Latest pipeline completion age | 7.308732 seconds |
| Next proposed logical tick | 19 December 09:30:40 UTC |
| Oldest retained ingestion | 19 December 00:00:01 UTC |
| Logical admission age | 34,239 seconds, approximately 9.51 hours |
| Wall-clock age of oldest ingestion | 159,653.34 seconds, approximately 44.35 hours |
| Retention horizon / remaining logical time | 168 hours / 570,561 seconds, approximately 158.49 hours |

Since the prior recovery measurement at `20:03:51Z`, 3,060 additional raw rows accompanied 4,571,136 additional allocated source bytes over 1,023.23 seconds. That short sample averages about 1,494 allocated bytes per new raw row. It includes supporting tables/indexes and maintenance effects. It is an empirical local growth observation with limited extrapolation validity.

The application meter is source-database write admission. PostgreSQL WAL, temporary allocation, metadata storage and owner activity have separate growth behavior. The named Docker volume has no physical 4 GB filesystem quota. The 64 MiB reserve creates admission headroom and does not guarantee a whole-volume bound against allocations by every PostgreSQL process. Full two-million-row load performance remains unmeasured. Raw measurements are retained in `.local/retention-review/measurements-and-projections.json` and `postgres-space.txt`.

## Projected horizon through December 24

Planning uses the existing internal target of December 24 at 18:00 IST and the working submission cutoff of 23:59 IST. The supplied statement leaves dates unconfirmed, so actual portal timing remains an organizer question. The projection starts at the measurement above. It assumes continuous normal cadence, fifteen raw records per five-second tick, one-to-one logical/wall-clock advance and the observed short-sample allocation rate. These are estimates, with capacity admission still enforced on actual observations.

| Planning target | Intake rate | Projected raw plus pending rows | Projected source bytes | Projected logical age | Admission assessment |
|---|---|---|---|---|---|
| 24 December 18:00 IST | Normal, 3 rows/s | 1,055,537 | 1,584,492,199 | 97.66 h | Within row, storage/reserve and age limits |
| 24 December 23:59 IST | Normal, 3 rows/s | 1,120,157 | 1,681,023,836 | 103.65 h | Within row, storage/reserve and age limits |
| 24 December 18:00 IST | Sustained doubled intake, 6 rows/s | 2,007,574 | 3,006,678,671 | 97.66 h | Row admission would have stopped earlier |
| 24 December 23:59 IST | Sustained doubled intake, 6 rows/s | 2,136,814 | 3,199,741,945 | 103.65 h | Row admission would have stopped earlier |

At normal cadence the revised age guard is projected to close admission around 27 December at 16:20 IST. Sustained doubled intake reaches the row cap around 24 December at 17:39 IST, before the internal target. A combined doubled-volume/duplicate workload would consume row admission faster. Fault runs, accelerated operator stepping, allocation variability and additional retained runs require fresh projections. Row, age and allocated-database admission remain independent limits. Actual source/metadata/WAL and host headroom must be rechecked before T01 and final demo.

## Preservation verification

Per-row hash multiset comparisons found zero missing or changed prior records across 102,075 raw source rows, 1,125 pipeline observations, 10,115 metric observations, 112 evidence captures, 21 investigations, 18 drafts, 60 provider reservations and 56 provider results. New source records were appended through the normal simulator. Both provider table counts remained exactly 60 and 56. All five Phase 05 hashes match. Private configuration comparison preserves every line except the authorized retention setting. Credential, budget, loop, provider and execution-module hashes match the starting baseline.

The full supplied statement was saved verbatim in `HACKATHON_PROBLEM_STATEMENT.md`, with owner-supplied provenance explicitly distinguished from authentication. Its 145-line verbatim body was programmatically compared with the received text. Body SHA-256 is `e618e1220c8fa95f289bcfca4759d4d93e46d10c5d571cb427420398d1a64e9a`. [Preserved supplied statement](HACKATHON_PROBLEM_STATEMENT.md)

## Regression results

| Verification | Actual result |
|---|---|
| Initial retention-default regression | Failed at the old value 24, then passed with 168 |
| Capacity unit tests | Ten passed, including retained row/storage bounds and guard checks |
| Complete backend unit/security | 151 passed, one existing deprecation warning |
| Disposable PostgreSQL suite | 173 passed, two existing warnings, 169.55 seconds |
| Retention admission regression | 25-hour history admitted, one second below 168-hour boundary admitted, exact boundary and beyond blocked with prior rows/progress preserved |
| Ruff / strict backend mypy | Passed |
| Frontend type/compiler lint and production build | Passed |
| Frontend Vitest | Four passed |
| Playwright with actual local backend | One passed, 684 ms total reported run |
| OpenAPI comparison / secret scan / whitespace review | Passed |

The suites use deterministic provider fixtures. No Gemini operation was invoked. Logs are under `.local/retention-review/` as `red.txt`, `check.txt`, `postgres.txt` and `playwright.txt`. Accepted recovery implementation was reused with the small retention-default/configuration amendment and targeted boundary coverage.

## Requirements and budget disposition

The complete matrix covers forty requirements plus all nine failure classes, with implementation status, concrete evidence, limits and proposed phase allocation. The public statement and supplied detailed text agree on the overall split, while universal approval-package wording, bundle interface, nine-class expectations, exact dates and approved data environment need organizer clarification. The supplied document's provenance remains independently unauthenticated. [Complete matrix and revised phase roadmap](REQUIREMENTS_RECONCILIATION.md)

A future 300-second investigation ceiling and provider timeout up to sixty seconds are reasonable to submit for explicit approval and offline qualification. The recommendation preserves request/token/quota/cancellation safeguards and requires additive metadata compatibility work. Recorded failures include truncation, context and quota blockers, so added time alone provides no correctness guarantee. The scheduled owner CLI retains its current 90/30 policy. The ordinary API retains its existing 90/20 setting and disabled live investigations. No investigation deadline or timeout setting changed.

## Scheduled continuation and release

Continuation `ffc025b0-a0bd-48e4-bb83-5cea2e6c5553` remains ACTIVE for 21 December 2026 at 13:45 IST, on target thread `01a292c7-4446-7641-a575-5e501578eb8d`. Identity, kind, name, status, schedule and target thread compare equal to the starting snapshot. The prompt now requires actual source health, three fresh complete windows, logical retention, row/pending admission, storage/reserve, separate physical-space checks and fresh verified provider quota before T01. Original selected profile, eight-request development preflight, protected demo reserve and repeated-failure stop rules are retained. T02 is preserved and receives no duplicate run.

After T01 and every G04 gate pass, the existing continuation completes the Phase 04 explicit staged manifest, main commit/push, exact-commit CI and annotated tag. Approved recovery, retention and reconciliation documentation belong to that release. The staged set is currently empty. All five Phase 05 files are explicitly excluded. The existing Task 2 remains next after G04 release, with owner review of the requirements matrix mandatory before any added Phase 05 scope. The current task stops after this report. T01 remains assigned solely to the scheduled continuation. Phase 06 remains unauthorized.

## Remaining limitations and decisions

Source storage admission has the physical-allocation limits described above. Normal-rate deadline projections are estimates. Sustained elevated intake can exhaust row admission before the deadline. Full-capacity performance and blind all-class diagnosis remain unverified. The repository has material framework/adaptor/report/evaluation gaps and cannot claim complete Level 1 acceptance today.

Implementation decisions in this task include setting the approved value as both simulator/Compose/example default, preserving the existing guard comparison and range, using normal/doubled-intake projection scenarios and keeping the supplied statement verbatim alongside a separate analysis. Additional roadmap implementation, investigation-budget changes, G04 release and Phase 05 scope expansion remain at their explicit gates.
