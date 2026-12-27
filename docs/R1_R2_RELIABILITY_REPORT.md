# R1–R2 provider resilience and mapping diagnosis

28 December 2026 IST. Started on `main` at `faee939`. Read-only hosted health confirmed runtime `82652f83ebee6532f0b805ac3e8acc56d8ac86d2`.

**PARTIAL qualification.** Controlled provider recovery passes. Genuine mapping remains inconclusive, and genuine cross-provider failure recovery remains unqualified. The final mapping binding correction has offline acceptance only. Integrated verification and deployment are reserved for R4.

## Actual causes and fixes

- Recovery was inconsistent across entry points. Native investigations supported failover, imported admission rejected it, and recommendation admission prohibited it. Imported and recommendation execution now use the explicitly configured free-provider fallback, preserve captured state and record the transition. Fallback uses authorized default credentials with the existing model, quota and hosted opt-in gates.
- All three paths rejected backoff above three seconds regardless of remaining job time. Shared retry handling now honors a usable server delay, adds jitter when absent and reserves five seconds for completion. Existing transport retry and provider-transition limits remain bounded. Authentication, quota and schema errors cannot trigger failover.
- Gemini connection failures were classified as permanent generic errors. Generation and counting now classify HTTP transport disconnects and timeouts as recoverable, with redacted messages. Real-SDK in-memory transport tests reproduce the original error and verify the correction.
- Recommendation transport failures consumed the proposal repair allowance and added irrelevant schema-repair instructions. Transport retry, structural repair and the single provider transition now have separate bounds under the same aggregate attempt budget. Successful complete-request counts are reused only for the same provider and packet. Recovery uses a new recommendation attempt over the verified investigation, preserving source records and earlier results.
- The native coordinator constructed fallback credentials before the primary attempt. Construction now occurs on an eligible failure. Migration 018 binds recommendation fallback policy immutably through the metadata principal's restricted privileges. Atomic reservation enforces the permitted target and three-operation admission floor.
- Mapping evidence was already available. The retained incident contains an owner-confirmed `tracking-status-2` requirement, 60 mismatches among 90 emitted events and the matched transformation artifact. Thirty `created` inputs became `delivered`, thirty `delivered` inputs became `created`, and thirty `picked_up` events remained compliant. Eligible/output counts are 90/90 with zero duplicates, rejections and backlog. The prior model blamed the downstream mart and omitted mechanism, impact and chronology support.
- Native model output still required joins among opaque observation and time IDs. Packets now pair source values, required destinations, applied diff values and observed destinations. Role-specific schema choices separate symptom, impact and change selections. The final follow-up places exact observation and chronology references alongside each mapping comparison. Ambiguous or unavailable matches retain null references. Host causal checks and confidence gates continue to perform independent verification.

## Before and after

| Measurement | Previous sprint mapping | New genuine development mapping |
| --- | --- | --- |
| Investigation | `e2a034cb-5ef1-42a7-ae57-6a126ca2e35a` | `6ed0c3d8-90c8-47df-a7a5-c684339c08f1` |
| Host outcome | Inconclusive, 0/100 | Inconclusive, 0/100 |
| Public candidate | Wrong owner and missing support | Names `normalize_transform` and mapping mismatch |
| Rejection | Missing required claims | Rival marked insufficient with empty missing items |
| Other observed defect | Incomplete bindings | Leading mechanism selects run backlog count instead of mapping mismatches |
| External operations | 2 | 1 |
| Reported tokens | 12,526 | 5,219 |
| Stored job wall time | 101.497 s | 3.401 s |

The new run used genuine Groq `openai/gpt-oss-120b`, six read-only tools and a reduced 2,800-token output ceiling. Actual usage was 4,557 input and 662 output tokens. The 298 reasoning tokens are included in output and counted once. Runner wall time was 3.426 seconds. The longest tool query was 292 ms. The ledger records an estimated free-tier cost of USD 0.00.

This execution used `investigation-v36` and `diagnostic-references-v19`. Its original public proposal, captures and rejection remain intact. A repair was blocked before another external request with `output_budget_insufficient`. The final `investigation-v37` / `diagnostic-references-v20` follow-up adds explicit mapping observation references and insufficient-rival guidance. It has zero subsequent genuine acceptance credit. This checkpoint produced zero genuine mapping recommendations or approval packages.

## Controlled recovery and unfamiliar variation

These results use scripted providers or developer-authored selections and supply zero independent or genuine-model accuracy credit.

- A controlled imported HTTP 503 after discovery recovers through one secondary-provider transition. The discovery capture occurs once, subsequent capture arguments remain unique and the scripted result diagnoses its fixture.
- A controlled recommendation HTTP 503 recovers through a secondary provider with two accounted operations. Its verified investigation stays byte-equivalent at the stored-row projection. The grounded recommendation proceeds through assessment and approval-package creation with `not_applied` status.
- Controlled retry checks accept an eight-second delay with sixty seconds remaining and reject it with ten seconds remaining. Authentication, schema, rate-limit and exhausted-admission checks fail closed.
- Both the retained mapping capture and an unfamiliar controlled `in_transit` to `created` variation pass the complete causal verifier at 100/100. Both reject filtering and duplication selections. Two additional projection variations use `at_hub` and `out_for_delivery` destinations. These checks exercise arbitrary captured values and unchanged verifier gates. Genuine unfamiliar-incident performance remains unmeasured.

## Targeted verification

- 697 backend/security tests pass in 5.29 seconds, with two existing deprecation warnings.
- The final PostgreSQL regression run passes 65 tests in 116.70 seconds, with 245 deselected and one existing deprecation warning. Nine focused checks also passed on the final mapping-binding and recovered-package follow-up.
- Ruff, mypy across 83 source files, API contract drift, secret scan and whitespace checks pass.
- Earlier controlled runs exposed a mock-provider routing regression and a repeated test-session hash. Both were corrected before the passing regression runs. An accidentally broad disposable PostgreSQL run was stopped without claiming its completion.

## Capacity and remaining limitations

One new Groq operation and zero new Gemini or paid operations were used. Conservative combined Groq accounting is 35 requests and 172,668 tokens. The full 24,000-token demonstration provision leaves 3,332 development tokens, below the observed mapping input alone. Protected demonstrations spent remains zero.

The Groq execution used current-day registered quota and the retained shared-ledger reconciliation. Read-only production configuration confirmed Gemini selection with fallback disabled. Local TPD admission was reduced to 171,627 to subtract known hosted usage and the demonstration provision. Direct fresh hosted-ledger access was blocked by the absence of a Railway SSH key. That registration was outside this local task. Remote remaining token quota is unknown. Gemini owner admission reports zero with stale capacity evidence, and its retained latest generations returned HTTP 503.

Automatic failover remains an explicit configuration policy, with separate hosted authorization and quota gates. Required investigation token-count failures can still terminate fail closed. Process interruption retains the established new-attempt recovery semantics. Live cross-provider recovery, genuine acceptance of the final mapping interface, genuine unfamiliar mapping and mapping remediation qualification remain open. The successful provider response in this checkpoint establishes availability for that request alone.

The original mapping export was compared before and after genuine execution and is unchanged. The checkpoint adds one development investigation. Existing owner artifacts are excluded from the local commit. The original continuation stays PAUSED and all proposals and packages retain human review and `not_applied` boundaries.

[Machine-readable measurements and source digests](evidence/r1-r2-reliability.json)
