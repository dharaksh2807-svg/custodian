# Level 2 Phase 05B reliability corrections

25 December 2026 IST. Starting commit `928275721cf7bf8fab99b8061df260b69f2f6b74`.
Main-only, one editor. This release corrects Phase 05A runtime failures. Genuine
provider reliability and fresh independent qualification belong to Phase 05C.

## Defects and corrections

| Defect and root cause | Exact correction | Verification |
| --- | --- | --- |
| Groq 400 responses conflated generated tool/schema failures with invalid requests. Nullable `kind` guidance invited file-kind values. A redundant model-contract constant could invalidate otherwise useful responses. | Plain optional record-kind enum, explicit omission guidance, host-owned contract version with historical parsing. Distinct `provider_output_invalid` and `provider_output_truncated` codes receive one bounded corrective attempt. Imported recovery completes the counted factual roster before fresh synthesis. | Mock HTTP regressions, counted recovery through PostgreSQL, historical contract parsing. |
| TPM fitting silently reduced synthesis output to 892 tokens. Duplicate facts, schemas and repair context consumed capacity. | Explicit Groq synthesis floor of 3,072 tokens and gathering floor of 2,000, bounded by the configured ceiling. Intrinsically unusable packets stop before dispatch. Shared table/string encoding retains typed observations, provenance and literal output-schema choices. Recommendation prompts omit repeated host projections already represented by captured facts. Repair packets retain the rejected selection while sharing the complete catalog. | Output admission regressions, type-preserving projection round trip, retained genuine recommendation packet measurement. |
| Snapshot retrieval used 1,024-character pages and could spend the available operations gathering an oversized conversation. | Up to 4,096 characters within the existing byte ceiling, accounting for UTF-8 and JSON escaping. Intrinsic Groq gathering-packet overflow completes the counted roster and selects fresh synthesis. Rolling RPM/TPM pressure retains bounded waiting. | Paging and provenance tests, imported scheduling and quota tests. |
| Gemini synthesis exceeded local construction bounds. Terminal verification replaced technical stop reasons. | Compact the reference-contract packet before complete-request estimation/counting and generation. Map structurally valid drafts to `verification_inconclusive` when the host abstains. Preserve underlying provider, context and invalid-draft stop codes, including when verification expires. | Context/count-reuse tests, six terminal-state/expiry regressions, retained contract packet serialization measurement. |
| A transient Gemini error closed availability before its permitted retry. Imported recovery also required the wrong freshness flag. | One trailing transient error permits one recovery operation under the existing lease, quota, deadline and job limits. Its single remaining operation stays below the three-operation start floor. Imported retry uses the actual reservation gate and bounded retry delay. | Isolated stale-lease recovery test, production-headroom and reserve tests. |
| Native collection could declare readiness without the required rate or output evidence. Throttling lacked a captured temporal operand. | Collect same-owner discriminating metrics, matched unfiltered requests and affected-output observations. Capture the first actual 429 request identity and timestamp. Bind exact metric values with `metric_value_observed`, separate from arithmetic and comparisons. Bind claims and operands to canonical observation keys. Source failures and excess duplicate output require independent matched captures. | Native throttling diagnosis regression, contract-origin workflow, typed claim/causal/security tests. |
| Imported predicate selection could compare boolean executor results directly with source sets or integers. The source format left operator semantics implicit. | Supply qualified captured binding options during synthesis. Add an optional captured `predicate` contract to source facts and reject incompatible selections. Preserve legacy typed operand checking. Publish inclusion direction, exact type vocabulary, ownership/execution binding, timestamp boundaries, healthy encoding, file limits and masking rules. | Predicate-contract regression and existing equality/set/bound/type, healthy, uncertainty and source-origin tests. |
| Exact timestamp equality rejected covering negative controls. | Require full failed-interval coverage, at most twice its duration, positive preserved output, zero rejection, succeeded/unblocked execution and complete passing checks effective by control start. Directed causal-scope exclusion and competing-failure checks remain enforced. | Boundary, partial-overlap, broad-window, control-population and temporal regressions. Revealed cases 02/04/06 pass deterministic development replay. |
| Undirected reachability and unconditional cluster extension merged distinct incidents. | Correlate compatible primary measurement families and directed downstream symptoms. Track bounded active clusters and extend only while the seed measurement remains abnormal in contiguous windows. Clean windows close correlation. | Directed/family regression and actual detector recovery/correlation tests. |
| Incomplete imported reports omitted `retrieved_records` and `limitations`, causing Level 2 `KeyError`. Recommendation errors discarded useful diagnostics. | Safe historical-field defaults plus complete new terminal projections. Retain stop reasons and missing evidence. Inconclusive results produce `needs_investigation` with zero generation. Persist masked provider message, status/category and whitelisted rate headers. Reject truncated or over-budget recommendation responses. | Historical-shape unit fixture and actual PostgreSQL recommendation → assessment → package → authenticated simulated escalation, JSON/Markdown exports and approval denial. |
| Source freshness checks conflicted with the retry interval. Profile eligibility compared Groq TPM against the full context ceiling. | Admit retained pinned observations using their exact source run/window identity and availability, preserving cutoff and retry throttling. Profile status uses viable response/input headroom. | Retained-source admission, execution-scope, quota and read-only tests. |
| The migration image stopped at 013. Historical reconciliation selected whole-history joins behind curated views. | Rebuild the local migration image through 017 without running a production migration. Bound reconciliation reads and pin its read-only snapshot. Use indexed lateral reads at the accepted-intake/event grain. | Image contains all 17 metadata migrations. Reconciliation reads 9,724 retained windows in 9.87 seconds and continues to detect count discrepancies. |

Groq schema handling follows its current required-field and object-boundary contract.
[Groq structured-output documentation](https://console.groq.com/docs/structured-outputs)

## Measured verification

- Backend unit/security run under the CI environment passed **595 tests**. All model
  responses in automated tests are deterministic or mocked.
- Ruff, mypy over 80 source files, OpenAPI drift, generated portable schema comparison,
  secret scan, Compose validation and whitespace checks passed.
- Frontend typecheck, 22 Vitest tests and production build passed. Vite retains its
  existing chunk-size warning.
- Local Playwright passed three tests. Three persisted/genuine-data checks were
  skipped by their existing environment gates. Interactive review/isolation ran.
- The initial correction passed **284 PostgreSQL tests** in fresh isolated projects matching CI's
  partitions, with 124 platform, 117 investigation and 43 quota tests. An earlier
  combined run overlapped teardown and was superseded by these clean runs.
- Nine focused PostgreSQL correction tests also passed. The release SHA and
  exact-commit CI completion are recorded in the final handover.

Final review of initial commit `355e092ecf13b8d1b8637b10728f94f87200bf08` found a
terminal-code mismatch. The loop emits `draft_validated`, while persistence checked
the state label `draft_complete`. A six-case regression reproduced ordinary host
abstention mislabeling and loss of technical stop reasons during explicitly simulated
verifier expiry. All six pass after the targeted correction. Unit/security, lint and
types were rerun successfully. The complete platform partition also passed all 130
tests with the correction. The final source adds these six tests to the original
284 PostgreSQL cases, for 290 total cases in final CI.

The retained Phase 05A `N-F2` export was used only for offline packet sizing. Its
serialized Gemini estimate is approximately 16.6k, inside the 20k construction
allowance for the local 10k context configuration. Complete-request token counting
remains required before generation when the estimate exceeds the 10k input ceiling.

Retained genuine recommendation source `1b519247-2f11-491f-ad73-dcca26f87d08` loads
with its original diagnosis and hashes. Offline Groq estimation leaves approximately
3.2k output tokens inside 8k TPM after compaction. This is an estimate, not measured
provider usage or a new genuine recommendation.

All six revealed Phase 05A bundles were used only for offline sizing. Their corrected
recovery packets leave approximately 3.7k–5.6k output headroom before applying the
4,096-token output ceiling. Cases 02/04/06 satisfy the deterministic host's bounded
control test at 100 points. These are development regressions.

## Capacity and limitations

Ledger-only inspection for 25 December Pacific time used zero new external operations.
Groq remains at 40 requests and 135,072 conservative daily tokens, leaving **57
requests outside three protected requests** and **64,928 conservative daily tokens**.
Gemini remains at three requests, leaving 14 outside protected reserves, but its
capacity verification is stale and current owner dispatch availability is zero.
All three protected demonstrations remain unspent. Fresh reconciliation and provider
availability checks remain necessary for Phase 05C.

The large retained source database has six `v3` output mismatches. The first has
pipeline/actual output 90 and reported window output 180. Reconciliation correctly
raises on these observations. Historical source rows, findings and evidence remain
preserved. Read performance is corrected, while full source reconciliation remains
unsatisfied by those captured values.

Real-provider schema adherence, latency and completed recommendations after these
corrections remain unqualified. Large packets can still fail closed when the output
floor cannot fit. Unsupported mechanisms and missing source contracts still abstain.
Broader native duplication/mapping attribution and multi-fault live acceptance still
require qualification with captured temporal/transformation contracts.
Expired judge sessions retain their authentication boundary. New supported judge
workflows establish a fresh session.

The six reserved Phase 05C bundles and their sealed key were not opened. No independent
evaluation, production deployment, remediation execution, paid service, additional
coding agent or Phase 06 work ran. Historical tags/results, the original Phase 05
artifacts and PAUSED continuation remain preserved. The three pre-existing untracked
owner artifacts remain excluded from this release.

## Initial correction staged file set

```text
AGENTS.md
backend/custodian/agent/budget.py
backend/custodian/agent/contracts.py
backend/custodian/agent/credentials.py
backend/custodian/agent/diagnostic.py
backend/custodian/agent/framework.py
backend/custodian/agent/groq_provider.py
backend/custodian/agent/imported.py
backend/custodian/agent/imported_diagnostic.py
backend/custodian/agent/imported_facts.py
backend/custodian/agent/imported_runtime.py
backend/custodian/agent/loop.py
backend/custodian/agent/provider.py
backend/custodian/agent/tool_contracts.py
backend/custodian/agent/tool_queries.py
backend/custodian/agent/tools.py
backend/custodian/db/imported.py
backend/custodian/db/metadata.py
backend/custodian/evidence/causal.py
backend/custodian/evidence/ledger.py
backend/custodian/evidence/validator.py
backend/custodian/monitor/service.py
backend/custodian/portable_workflow.py
backend/custodian/remediation/context.py
backend/custodian/remediation/engine.py
backend/custodian/remediation/service.py
backend/logiflow/verify.py
backend/tests/integration/test_hybrid.py
backend/tests/integration/test_phase04.py
backend/tests/integration/test_phase05b_reliability.py
backend/tests/integration/test_quota_separation.py
backend/tests/integration/test_remediation.py
backend/tests/unit/test_phase05b_reliability.py
docs/LEVEL2_PHASE05B_ACCEPTANCE_REPORT.md
docs/PORTABLE_EVIDENCE.md
docs/schemas/portable-facts-1.schema.json
```

## Terminal-status follow-up staged file set

```text
backend/custodian/db/metadata.py
backend/tests/integration/test_phase05b_reliability.py
docs/LEVEL2_PHASE05B_ACCEPTANCE_REPORT.md
```
