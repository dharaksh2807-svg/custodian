# Investigation budget amendment qualification

The current hybrid source qualification is recorded in `INVESTIGATION_FRAMEWORK.md`
and `.local/hybrid-review/qualification.json`. It preserves the approved 300/60 policy
and every other limit. Genuine T01 is independently accepted as job
`98be1e25-fda4-4b25-aebb-037dc93b91f5`. The continuation remains paused. Earlier
qualification records and source hashes below describe their historical checkpoints.

The previous execution source qualification also required the bounded gathering corrections
recorded in `G04_GATHERING_REMEDIATION.md` and
`.local/gathering-review/qualification.json`. Final offline regression passes 172
unit/security, 185 PostgreSQL, four frontend and one Playwright tests, with types, build,
contracts and security checks. The historical 300/60 qualification below remains
preserved. The single subsequent genuine T01 failed independent acceptance. Post-attempt
coverage-forwarding and truncated-gathering fixes have offline qualification only.
G04 remains PARTIAL and the existing continuation remains paused.

21 December 2026 IST, 20 December UTC. Owner-authorized Phase 04 amendment. G04 remains PARTIAL pending genuine T01. Qualification status is recorded in `.local/budget300-review/qualification.json`. The scheduled continuation must stop if that record is absent, pending or failed.

## Policy and implementation

New investigations use a maximum/default of 300 seconds and provider generation requests use a maximum/default of sixty seconds, clipped to remaining job time. The original five-second cancellation and terminal-persistence allowance is reserved. Counting retains its existing five-second timeout. Sufficient evidence still ends the loop immediately, without waiting for the deadline.

The eight-request cap includes applicable counting and retries. Twelve tools, 24,000 input tokens, 2,000 gathering output/thinking, 4,096 synthesis/repair output/thinking, context packing and actual token counting are preserved. RPM/TPM/daily controls, unknown usage, three protected demo requests, one active investigation, three queued jobs, one provider retry, one schema repair and source-query limits are preserved.

Settings, ordinary API and owner Compose paths, private local timeout settings and the scheduled validation override use 300/60 after qualification. The private configuration change is restricted to those two settings. Credentials and every other local setting retain their baseline values. The ordinary API retains disabled automatic live investigations.

Migration `009_investigation_deadline.sql` expands only the new-job deadline constraint/default, adding nullable historical-compatible provider timeout and budget policy fields. Existing job limits, config hashes, timestamps and results are not backfilled or updated. Historical unknown provider timeouts remain null. New jobs record `provider_timeout_seconds` and `budget_policy_version=investigation-budget-v2`, protected by an additional immutable-budget trigger alongside the existing scope/terminal triggers. Worker configuration hash mismatch interrupts queued work before any provider call. Existing queued jobs therefore cannot silently inherit a larger configuration.

Only the pending metadata migration is applied through the offline owner connection, using the existing checksummed migration runner. Runtime roles, passwords, source schemas and previous migration files are preserved. The migration runner's general role-password setup entry point is deliberately avoided.

## Qualification coverage

The new deterministic PostgreSQL tests cover cancellation during gathering, synthesis and repair through normal coordinator entry points. Counting cancellation uses the same reservation, guarded counter and interrupted-result accounting with an explicitly mock job/counter, avoiding fabricated live model entitlement. Tests also cover remaining-time clipping, persisted timeout/policy, old 90/30 queued compatibility, immutable budget fields, database policy constraints and early completion.

Existing full regression covers provider timeouts, retries, unknown/token usage, RPM/TPM waiting and cancellation, duplicate enqueue/global serialization, restart/interruption, source cancellation/drain and truthful inconclusive outcomes. Unit configuration tests reject 301-second jobs and 61-second provider requests. No provider, source-query, quota or queue safeguard is relaxed to pass qualification.

The initial test pass exposed stale old-bound assertions and a missing fixture registration. A subsequent counting fixture used live provider mode against a mock job and correctly failed the mode boundary. Those fixture defects were corrected before final qualification. Incomplete runs are retained separately from the final suite. The corrected counting case explicitly tests mock interruption accounting and preserves the mode boundary.

## Retained-packet and timing evidence

Offline reconstruction reads retained genuine compact T01, bounded T01 and accepted T02 exports, preserving all facts, contradictions, IDs, scope and provenance. Output artifacts are written under the new review directory. Original exports and previous reconstruction outputs retain their contents. Packets above the local estimate threshold still require complete provider counting during any future authorized live investigation. Offline estimates provide no new provider-count evidence.

Virtual-time fixtures use retained measured input counts, the original rounding/safety margin and real RPM/TPM reservation logic with a deterministic ledger. All four tested schedules complete within 300 seconds. Three finish at 82.71–83.61 virtual seconds. The larger-context slow-output case reaches 97.71 seconds and retains the old policy's fail-closed result at its 85-second dispatch deadline. Seven accounted external requests remain within eight, including repair counting. These fixture timings are assumptions for offline scheduling qualification, rather than measurements of 4,096-token live generation latency.

Actual increased-output completion, provider latency and causal correctness for T01 remain live acceptance gates. Existing T02 is preserved and receives no repeated investigation.

## Final results and release boundary

**PASS for offline 300/60 qualification. G04 remains PARTIAL pending live T01.**

| Check | Actual result |
|---|---|
| Backend unit/security | 157 passed, one existing deprecation warning |
| Disposable PostgreSQL | 180 passed, two warnings, 183.02 seconds |
| Frontend Vitest | Four passed |
| Actual local-backend Playwright | One passed, 557 ms reported run |
| Backend Ruff/mypy, frontend type/compiler lint, production build | Passed through `make check` |
| OpenAPI comparison, secret scan, whitespace review | Passed |
| Original checksummed migrations | Eight metadata versions preserved, only 009 appended |
| Historical investigations | All 21 preserve their original ninety-second limits and original values |
| Enrolled owner CLI runtime | UID matches enrolled owner, 300/60, 8 requests, 12 tools, 24,000 input, 2,000 gathering, 4,096 synthesis/repair, 3 demo requests, 1 active/3 queued |
| Ordinary API runtime | 300/60, automatic live investigations disabled |
| Production services | API, database and simulator healthy |
| Provider usage during amendment | Zero new requests/results, counts remain 60/56 |

The API was recreated only after regression passed and migration 009 was applied through the offline owner connection. No role/password bootstrap was run. Historical provider timeout/policy columns are null, explicitly preserving unknown historical configuration. Historical-record comparison removes only these newly added null keys before hashing, preserving the original complete values in every pre-existing column.

Canonical per-row hash multiset comparison found zero changed or missing historical records across 105,165 raw rows, 1,159 pipeline rows, 10,421 metrics, 112 evidence captures, 21 investigations, 18 drafts, 60 provider requests and 56 results. Normal source intake appended observations during the test period. Accepted genuine T02 remains retained without a new investigation. All five Phase 05 content hashes match. Private `.env` differences are restricted to job/provider timeout settings. Previous migration files match their initial hashes.

The full suite retains queue deduplication, single-runner locking, responsive metadata cancellation, restart recovery and terminal immutability checks. Cancellation during quota waits retains zero additional spending. Count cancellation uses the explicitly mock fixture described above, without claiming a genuine live counter invocation. Packet round-trip reconstruction and virtual-time cases qualify local packing and bounded scheduling. They cannot establish actual live model output latency or diagnostic correctness.

Logs, runtime checks, migration evidence, timing fixtures and preservation records are in `.local/budget300-review/`. Its `qualification.json` records the final PASS and qualified source hashes. The existing continuation's identity, time and target thread are preserved. It requires matching qualified code, actual runtime settings, migration 009, source health/three fresh complete windows, retention/row/storage headroom and fresh authorized provider-project quota before T01. Eight available development requests outside protected demo reserves remain mandatory. It stops on any missing or failed prerequisite.

The proposed Phase 04 file manifest includes this amendment and excludes all five Phase 05 files. The current staged set is empty. No commit, push or tag is attempted before genuine T01 and all G04 gates pass. Original Phase 05 Task 2 follows verified G04 release, with additional scope expansion requiring owner approval. Phase 06 and Level 2 remain unauthorized. This task stops at the offline report. Live T01 is left exclusively to the existing scheduled continuation.
