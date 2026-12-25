# Level 2 Phase 05D — Core intelligence recovery

26 December 2026 IST. Starting commit `b257512e27f885ca58b6d563fd9bcf70a6f017c0`.

**PARTIAL implementation recovery. Genuine recovery remains unqualified. Phase 06 readiness remains NOT READY.**

## Genuine results and admission

| Measure | Retained Phase 05C result | Phase 05D genuine execution |
| --- | --- | --- |
| Imported blinded correctness | 0/6, including four technical failures | 0 cases executed. New score undefined |
| Native source-correct RCA | Filtering job `d791042b-0ee1-414d-bdaf-cc247876b2b6` diagnosed after revealed-case correction | 0 new investigations |
| Accepted actionable recommendations on retained source | 0/2 attempts on one retained source | 0 new recommendations |
| Fresh filtering RCA through actionable recommendation | 0/1 complete actionable workflow | 0 new genuine workflows |
| External independently authenticated human review | Unexecuted | Unexecuted |
| Independent allowance | 9/14 used | 9/14 used, five slots preserved |

Both normal availability checks stopped before dispatch. Gemini returned `verification_budget_exhausted`. Groq returned `owner_verification_budget`. Before/after ledger reads show **zero new external operations and zero new provider tokens**. The original Phase 05C grades and outputs retain their original attribution. [Phase 05C report](LEVEL2_PHASE05C_EVALUATION_REPORT.md)

| Default profile, accounting day 25 December in America/Los_Angeles | Daily operations | Conservative tokens | Requests outside three protected requests | Further admission |
| --- | --- | --- | --- | --- |
| Groq | 61 | 195,943 / 200,000 | 36 | 4,057 tokens remain. The configured synthesis output reservation alone is 4,096, before input. All three recorded preflight operations exceed the existing two-operation owner-preflight allowance |
| Gemini | 10 | 63,599, including unknown-usage reservations | 7 nominal provider requests | Owner availability is zero because the availability lease expired and no current quota snapshot exists. Production has two available requests, below the three-request start floor. All three daily production preflight operations are used |

No demonstration request was consumed. Provider limits, output reservations, admission floors, accounts and credentials retain their existing settings. The availability checks used the already configured default profiles.

Execution requires fresh capacity evidence on the authorized default profile, sufficient reconciled provider request/token headroom, and successful existing admission. The configured local accounting day next changes at 26 December 08:00 UTC. Actual provider capacity still requires verification. The two authorized recovery-import slots are available through the enrolled-owner qualification CLI using `--qualification recovery`. The native and imported genuine actionable workflows must qualify before any remaining independent slot is spent.

## Failure traces and architecture correction

The investigation used the retired Phase 05C outputs and captured source bundles. A failed imported proposal selected `at_least` for an incompatible captured rate-limit relation. Another proposal named the reporting reader while its actual fact belonged to an upstream producer. Healthy and transformation cases overlooked complete captured relationships. The model-facing contract required independently choosing operands, predicates, producer labels and duplicate observation references. Those combinations are software-verifiable.

The new imported decision contract offers context-bound `B` choices. Each choice contains a verified comparison, exact required/actual operands, producer, reporting component, execution, population, source time and dependency scope. Compatible passing rivals are linked mechanically. AI chooses the causal explanation and competing mechanisms, or selects dismissal/insufficient evidence. Software expands its selections into the existing diagnosis contract. The existing independent source-integrity, execution, temporal, control, impact and causal verification still decides acceptance. Healthy selections receive deterministic complete passing comparisons and remain subject to every existing healthy-scope requirement.

Imported live investigation first captures the snapshot inventory and complete typed roster through the ordinary bounded, counted, immutable read tools. This removes model calls for mechanical discovery. A bounded investigation loopback can still retrieve missing contextual evidence. Original captures, raw permitted public output, translation and provenance remain separately retained. Historical proposal parsing remains available.

Native `diagnostic-references-v9` offers short observation and time-choice IDs. Software expands those IDs into the existing strict grouped proposal and then into `draft-2`. It retains fact-owner attribution, the eight-claim total, numeric operands, dependencies and independent confidence policy. Top-level malformed output reaches structured repair. Valid partial hypotheses survive unrelated top-level repair errors. The shorter synthesis instructions replace repeated mechanical instructions. Historical model selections continue to parse.

## Remediation and review

`remediation-v6` exposes captured change/actual-source scopes as intervention choices. Required contract facts supply comparison context while actual producer/change observations establish eligible targets. AI supplies the intervention and justification, expected effects, assumptions, alternatives, risks and rollback reasoning. It selects a captured target through `intervention_id` and supplied evidence labels through `validation_refs`. Software binds the target and references before the existing grounding, literal, patch-preimage and source checks.

A choice establishes the intervention scope. Semantic correctness and engineering safety still require review. Missing source or a missing eligible target requires qualified escalation or further investigation. Existing contexts, recommendations, assessments and immutable package histories retain their representations. Packages and human decisions remain `not_applied`.

A scripted PostgreSQL regression exercises the normal imported worker, one synthesis operation, recommendation generation, risk/impact assessment, validation, rollback, immutable package creation, owning-session FastAPI review and JSON export. The review principal is explicitly `authenticated_test`. It receives **zero genuine-provider, independent-evaluation or real-human acceptance credit**.

## Detector corrections

The `g2-v2` policy admits a complete small sequence population when its violation rate exceeds 5% and at least three observed violations exist. The existing denominator-at-least-twenty path remains supported. I selected the three-violation minimum to distinguish repeated observed invariant failures from one small-population event. Historical `g2-v1` records retain explicit strict configuration and baseline verification. Unknown or inconsistent configurations still fail verification.

A deterministic replay of the three captured concurrent-fault windows now marks their actual **10/10 sequence violations as real incidents in 3/3 windows**. The second and third windows also retain a separate source-429 signal. No simulator control or historical signal was rewritten. Directed incident correlation can associate downstream intake-count symptoms with an upstream request incident while preserving separate primary sequence measurements. Generic causal diagnosis of the mapping mechanism remains open because the native verifier still requires an independently bound expected mapping.

## Measured offline evidence

All results in this section use deterministic software or scripted transports.

| Retired imported source | Prior genuine outcome | Scripted comparison-selection replay | Legacy packet bytes | Choice packet bytes |
| --- | --- | --- | --- | --- |
| holdout-01 | Output-budget technical failure | diagnosed | 10,408 | 4,723 |
| holdout-02 | Capacity technical failure | inconclusive | 9,595 | 4,678 |
| holdout-03 | Invalid-draft technical failure | diagnosed | 10,548 | 4,920 |
| holdout-04 | Output-budget technical failure | diagnosed | 10,830 | 5,775 |
| holdout-05 | inconclusive | dismissed | 11,130 | 4,803 |
| holdout-06 | inconclusive | diagnosed | 10,268 | 4,666 |

These are six revealed-source compiler/verifier regressions. A host-only replay script selected failed comparisons and passing rivals directly from the captured data. They measure the software translation path and provide no new AI correctness score. No answer key entered runtime or model context. All 256 previously frozen evidence files still match their retained hashes.

The byte comparison reconstructs legacy-format and choice-format synthesis packets from the same retained captures and includes their response schemas. Imported packets shrink by approximately 47–57%. The retained native filtering packet changes from 13,071 to 13,037 bytes, essentially unchanged. Native response fields are reduced by short choice selection. Live provider token savings remain unmeasured. The wire projections preserve underlying evidence in immutable host captures.

## Qualification and release

- `make check` passes, including Ruff, mypy over 80 source files, **616 backend unit/security tests**, frontend typecheck, **22 Vitest tests**, production build, API-contract drift and secret scanning.
- The initial complete PostgreSQL run recorded **294 passed and one failed**. The failure was the new recovery-allowance test, which lacked the enrolled-owner fixture. The correction reuses the existing owner/quota fixture. The corrected affected PostgreSQL subset passes **26/26**, including the normal compact workflow, exact translation-version audit, owner-only two-case ceiling, historical imported admission and native diagnostic persistence. The release's associated exact-commit CI supplies the final complete-suite gate.
- Browser verification against the local current-source FastAPI passes **3/3 executed tests**, with **3 configured-evidence tests skipped**. Interactive review uses explicit scripted fixtures. Genuine retained dashboard/review-browser qualification remains unexecuted in this checkpoint.
- Earlier development runs exposed a historical detector-policy compatibility defect and a partial-hypothesis repair regression. Both were corrected. A review also corrected the imported translation audit to record its actual decision-contract version. Obsolete complete PostgreSQL runs were stopped while corrections were being completed. Their partial outputs supply no full-suite acceptance.
- The frontend build retains its existing large-chunk warning. Two backend dependency deprecation warnings remain.
- Work uses one editor on `main` with the existing owner Git identity. Existing untracked gap-proposal and screenshot artifacts are excluded from release.

A separate **two-import** owner-only Phase 05D recovery allowance resolves the exhausted historical development checkpoint without changing its twenty retained cases, public admission or the fourteen-case independent ledger. I chose the two-case bound for the immediate imported prerequisite and one essential follow-up. Existing callers keep the original development mode. Provider and per-job safeguards still control every request.

## Remaining hackathon impact

Genuine unfamiliar RCA, healthy dismissal and appropriate abstention remain unqualified on the new architecture. Genuine actionable remediation and independently authenticated human review remain unproven. The mandatory live RCA-to-actionable-package outcomes therefore remain open. Native mapping causality and full concurrent causal separation still need independent source-contract support and actual qualification. Provider service availability and usable free-tier capacity block the next genuine checkpoint.

The software now removes demonstrated mechanical selection burdens and preserves strict verification. The available evidence supports releasing these bounded reliability changes with a **PARTIAL / NOT READY** disposition. Phase 06 readiness requires the requested genuine native and imported actionable workflows followed by fresh frozen-before-grading independent cases. [Portable recovery evidence](evidence/level2-phase05d-recovery.json)
