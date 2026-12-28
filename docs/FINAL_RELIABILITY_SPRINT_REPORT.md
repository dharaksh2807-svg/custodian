# Final hackathon reliability sprint

## Final operational qualification — 28 December 2026

The frozen runtime `79939d1` now completes a genuine hosted Level 2 workflow. Public sample `4c5a088c-e45d-4394-9bf2-dbf9775e296d` has a Gemini-backed host-verified quorum diagnosis, a Groq-backed grounded recommendation, conditional engineering assessment and immutable package `68dd5858-9755-4f34-b54a-d9b96e23f7ec`. The package hash is `f03daf208fb9413d018ee0609066a84b9a333e0915db9f2d8dea09811b07baa3`. Review is pending and status remains `not_applied`. The selected correction changes observed quorum 1 toward authoritative requirement 3, with source-review, capacity, validation and compliant-rollback prerequisites. The complete workflow spans the Pacific daily reset and reuses its genuine RCA.

The RCA took 64.729 seconds, three tools and two Gemini operations, including HTTP 503 recovery. The successful response reports 1,806 tokens, while failed-response usage remains unknown. Recommendation generation took 63.336 seconds and two Groq operations, including one host-feedback repair, with 8,861 measured tokens. The combined measured workflow total is 10,667 tokens plus the unknown failed response. No general accuracy rate or independent evaluation credit is inferred.

The existing 500 MB volume is preserved. A reversible simulator configuration adjustment raises only its operating ceiling from 300,000,000 to 306,000,000 bytes. The 67,108,864-byte reserve, historical data, row/age limits and rollback configuration remain intact. At admission, physical free space of 84,869,120 bytes supported the maximum additional source allocation of 5,986,753 bytes while retaining 78,882,367 physical bytes. Subsequent checks confirm continuous source growth and readiness. This finite headroom bounds the demo window and must be rechecked before judging. No paid capacity or data deletion is used.

After the configured reset, one Gemini preflight timed out. A single local default-profile Groq probe succeeded, reported 99 requests remaining and used 90 tokens. Hosted qualification then used the already authorized default Groq profile, with local dispatch paused. Existing hosted lifetime usage is 12/16, leaving four operations. Combined current-day Groq use is three operations and 8,951 tokens. There are 94 provider requests outside three protected requests, but hosted lifetime admission limits effective access to four operations. The hosted TPD ceiling of 175,910 subtracts the local probe and full 24,000-token demo provision, leaving 167,049 development tokens after the recommendation. Gemini has 14 application operations outside reserves, with generation availability unestablished after its timeout. Zero protected demonstrations are spent.

All production readiness checks pass after the storage adjustment. Public sample discovery, authenticated package JSON/Markdown exports, canonical package integrity and the historical recording remain accessible. API configuration deployment `75570200-753b-43ce-b7fa-4828d9cf22a4` retains the frozen runtime and selects Groq. No diagnostic code changes or additional regression suite are introduced.

An optional mapping fixture initially supplied incomplete simulator controls and was rejected. The prior healthy control state was restored through the existing simulator workflow, and readiness rechecked. This capture produced zero mapping provider dispatch and zero new mapping acceptance. Genuine mapping and concurrent-fault qualification remain open. Four hosted operations are retained for judge access instead of spending their remaining recovery headroom. The original R1–R4 limitations and cohort scores remain recorded below.

[Credential-free genuine Level 2 package](../submission/evidence/reliability-sprint/final-level2-package.md) · [Projected RCA, tools, recommendation, assessment and package](../submission/evidence/reliability-sprint/final-level2-qualification.json)


## R4 final integrated release and freeze — 28 December 2026

Runtime `79939d1593f40e87e6ba8e1a047fa2ff2b4027de` is deployed through the existing Railway workflow. All seven exact-runtime CI jobs pass. R4 adds one release-blocking correction in `backend/pyproject.toml` so shared R3 test helpers load through the repository's ordinary pytest entry point. Development is frozen at this runtime with PARTIAL qualification.

| Original weakness | Measured result after R1–R4 |
| --- | --- |
| Intermittent provider failure lost recovery opportunities | Controlled imported and recommendation 503 recovery, bounded cross-provider transition and preserved evidence pass integrated regression. Fresh hosted controlled retry handling passes. Genuine cross-provider recovery remains unqualified. |
| Mapping investigation inconclusive | Retained and unfamiliar controlled mapping populations pass independent causal checks. The R1 genuine follow-up remained inconclusive after one Groq operation and 5,219 tokens. Final mapping bindings have controlled acceptance only. |
| Concurrent investigation inconclusive | Controlled retained-source filtering plus raw duplication qualifies both causes in 6.854 s with seven tools. Fresh isolated mapping plus duplication qualifies in 0.764 s. Recommendations cover both targets and produce conditional immutable packages. Genuine autonomous multi-root execution remains unqualified. |

[Runtime CI](https://github.com/dharaksh2807-svg/custodian/actions/runs/52224687573) passes 713 backend/security, 22 frontend, 316 PostgreSQL and three browser tests. Local make check passes, local browser tests pass three with three environment-dependent skips, and all 316 PostgreSQL checks pass in the existing CI groups, 141 platform in 111.79 s, 130 investigations in 273.28 s and 45 quota in 187.00 s. The initial unsplit database exhausted its disposable environment after 199 passes when its checkpointer was killed by signal 9, producing 117 downstream setup errors. Fresh databases in the established groups complete the suite. No application limits were raised.

Migration deployment `9dd3bbbe-1c27-476d-a92e-95cfd8f97905` succeeds with credential preservation and 15 isolation checks. API deployment `17c6845f-c73f-44d8-8635-176a63ed14e3` succeeds. Fresh health reports the exact runtime commit. Hosted source-module hashes match local source. Dashboard and judge workspace return 200. Browser rendering has zero page errors. Native recommendation access returns 403 anonymously and 200 with existing operator authority. The source principal has zero raw-table grants and zero write grants. Original hashes across ten evidence/history tables match before and after deployment, including provider ledgers. Two native packages export with valid immutable hashes and retained decisions. The imported package correctly rejects an operator-principal export because its owning judge session is required. Its archived JSON and readable package remain publicly accessible.

The hosted smoke executes bounded retry logic, the coexisting-cause/report contracts and residual measurement over captured genuine history. It verifies deployment functionality with zero fresh model accuracy credit. R4 uses zero external provider operations and zero paid expenditure. Provider token usage is unavailable because no new provider request runs. R1 used one genuine operation and R3 used zero. Full R1 and R3 measurements remain in their existing reports.

**Fresh live demonstration readiness is blocked.** Readiness is 503 both before and after deployment. The simulator reports source backpressure at 232,912,575 bytes against its 300,000,000-byte operating ceiling with 67,108,864-byte headroom. The existing PostgreSQL volume has only 68,128,768 bytes available. Existing source history is retained. Fresh provider admission is also closed by stale capacity evidence and exhausted verification admission. Hosted Gemini accounting reports four available application operations, but its machine-verification allowance is zero. Local reconciled Groq development headroom remains 3,332 tokens after protected reserves. Fresh generation, mapping accuracy and concurrent accuracy cannot be claimed. The deployed provider selection and paused automatic dispatch retain their existing settings.

Rollback runtime `82652f8` and deployment `1f3366cc-d57b-4b57-8f9c-7cb33ee45294` remain recorded, with pushed tag `r4-rollback-82652f8`. Fresh private backups of both databases and global roles have checksum receipts. The earlier successful isolated restore and application rollback exercise are reused. R4 performs no new production restore or rollback exercise. Fresh hosted checks reveal no new material regression, so the validated runtime is retained. Temporary task SSH access is removed after verification.

The public source, one-command setup, four-page design, trace examples, usage declaration, JSON/readable approval packages and existing demonstration recording are present. Ten public artifact downloads match local SHA-256 hashes anonymously. [The organizer listing](https://api.unstop.com/hackathons/shaastra-fedex-hackathon-2027-iit-madras-1866058) confirms these deliverable categories and the human approval boundary. Presentation and final portal fields require owner verification. The supplied submission deadline is 29 December 2026 at 23:59 IST. The presentation is preserved. The owner must confirm artifact links and licensing, privately provide scoped judge access where needed and submit through the portal. A fresh live demonstration additionally requires an authorized storage decision and fresh provider admission.

**Verdict — PARTIAL technical qualification.** Hosted historical evidence and review workflows are accessible. Unattended fresh live demonstration readiness remains blocked. Submission materials preserve genuine, controlled and unverified results separately. No general reliability rate or new independent evaluation credit is claimed. Development is frozen after this release verification.


28 December 2026 IST. Work continues on `main` from `89368d7` under the attached owner authorization. One editor performed the sprint. Historical results retain their original qualification status.

## Disposition

Fresh hosted Gemini execution has completed a genuine Level 2 workflow through a verified diagnosis, semantically checked recommendation, deterministic risk/impact assessment, validation and rollback material, immutable package and authenticated review access. Human review remains pending and the package remains `not_applied`.

Concurrent native filtering, duplication and authoritative mapping remain unqualified. The compact diagnostic interface passes deterministic verification and reduces model joins. A fresh hosted native Gemini filtering case now passes 100/100. Its new Groq concurrent development executions still abstain. These revealed cases receive zero independent credit. The independent allowance remains exhausted at 14/14.

## Defects and corrections

| Observed defect and root cause | Implemented correction | Measured qualification |
| --- | --- | --- |
| Hosted Groq admission could appear available while its lifetime qualification allowance or opt-in blocked dispatch | Admission now includes opt-in and remaining lifetime operations. The sprint authorizes ten additional hosted operations, sixteen lifetime including six historical operations | Quota separation tests and exact-commit CI. Four new hosted Groq operations used. Opt-in is closed after switching to recovered Gemini |
| Native auto-queue resolved the default Gemini scope even when another provider was configured | Queue admission resolves the configured provider, profile and scope and retains the three-operation floor | Deterministic and PostgreSQL regression coverage. Automatic dispatch remains subject to operational qualification |
| Native synthesis required repeated joins between facts, operands, predicates, times and origin IDs | Captured facts expose context-bound `o` observations and true `p` chronology pairs. Compatible populations are scoped. The model selects a component and at most one reference per claim role. Translation constructs structural metadata from captured facts | The deterministic fixture compiles to the same independently verified 100/100 result. There is no incident-ID answer table. Host standards and the eight-claim ceiling remain enforced |
| First hosted native Gemini candidate exceeded the unchanged eight-claim ceiling, including after repair | Six scalar/null claim roles bound new model output to at most six claims per hypothesis. Legacy arrays remain supported under existing bounds | Genuine first failure is preserved. Fresh hosted native requalification passes 100/100 in one generation, recorded below |
| Groq accepted an empty limitations array that violated host constraints | Compact native and imported wire contracts use a required limitation string. Existing public list contracts are preserved on translation | Fresh hosted public workflow succeeds. A compatibility regression affecting short legacy limitation lists was caught and fixed before its release |
| Groq rejected the new nullable reference union with HTTP 400 before generation | The Groq adapter encodes primitive reference choices using a nullable type and enum, preserving the exact reference/null domain | Regression first failed, then passed. Subsequent genuine Groq generations accepted the schema |
| Some imported abstention output lost public provenance during validation | Valid scalar-format abstentions retain their model output and original hashes | Focused persistence tests pass. Earlier schema-invalid imported outputs retain their original hashes. Their discarded text cannot be reconstructed |

The nullable type encoding follows the provider's published strict-schema representation. [Groq structured-output schema requirements](https://console.groq.com/docs/structured-outputs)

## Fresh hosted public workflow

Normal session-scoped HTTP execution used Gemini on runtime `619f848cdae7075983f021cd612d93831ccc1928`.

| Stage | Actual result |
| --- | --- |
| Investigation | `35153ff4-80b7-4fe3-9d28-57ee3b4295ff`, diagnosed, evidence verified, 100/100 uncalibrated heuristic |
| Evidence and cause | Three captured tools. `warehouse/loader` observed `replica_quorum=1`, authoritative required value `3`, with 43/43 inspected failures and a passing service-reachability control |
| Investigation usage | One genuine Gemini generation, 1,878 reported tokens, 5.543 seconds |
| Recommendation | `453b658d-46bb-4a6e-990d-d6af29f1433e`, `recommend`, grounding checked, one genuine Gemini generation, 4,192 reported tokens and 4.735 seconds |
| Semantic review | Correct the actual producer quorum from 1 to 3 while preserving required 3 and unrelated guards. Alternatives and proposed rollback preserve that requirement |
| Assessment | `fea08c59-0778-47a9-85af-18a65669177a`, conditional, four risks and four assessment validation steps |
| Immutable package | `89217c46-5e13-4555-8abb-b9b5a6a9bc60`, SHA-256 `b6223169edb83d7c1a3d35595fbcd43dcc5e08868dba2b051114380776bd8635` |
| Access and review | Authenticated review and JSON/Markdown exports return 200. Unauthenticated package access returns 403. Human decision count added by the sprint is zero |
| Engineering limits | Full live source, change actor and recoverable compliant preimage remain unverified. Future intervention, validation and rollback are unexecuted. Status remains `not_applied` |

The public sample is a synthetic imported snapshot. Its source describes observations supplied to the investigator. It supplies no live cloud attestation or unfamiliar-case accuracy estimate. Investigation plus recommendation uses two operations and 6,070 reported tokens.

[Credential-free fresh package, report and trace](../submission/evidence/reliability-sprint/README.md)

## Preserved first hosted failures

The initial hosted Groq sample `d7bd7714-72c4-402d-a4b3-5a90e9abfe0c` ended inconclusive after two generations, 4,279 reported tokens and 61.779 seconds. Both drafts supplied an empty limitations array. Existing schema-invalid imported provenance retained output hashes and discarded the invalid public text. The later scalar-format correction is tested and the fresh Gemini public workflow succeeds.

Initial hosted native Gemini `51fb955e-06e7-4d72-99c5-08efaf1ac8c5` ended inconclusive after two generations, 7,741 reported tokens, six tools and 24.592 seconds. It proposed the filtering mechanism but supplied ten claims and then fifteen against the unchanged eight-claim ceiling. Its original public proposals, source captures and host rejection remain preserved. The new scalar-role interface addresses that specific defect.

## Targeted native development results

These are new genuine executions over retained, revealed source windows. The model receives incident IDs and captured observations through the normal investigator. Expected diagnoses below are host-side engineering comparisons and are excluded from model instructions.

| Case | Expected evidence-backed attribution | Actual host result | External operations / reported tokens / wall time |
| --- | --- | --- | --- |
| Initial local nullable schema | Filtering in `normalize_transform` | `c8784e7c-564d-4007-ac2d-9f4142cbee87`, inconclusive, Groq HTTP 400 schema rejection | 1 / unknown, 8,000 reserved conservatively / 2.694 s |
| Concurrent filtering after schema correction | Affected runs contain 180 accepted raw intakes, 90 raw repeats, 90 unique eligible events, 60 outputs and 30 unique-event losses | `c4295ec1-b46b-4232-b223-50c4ef2ca3a1`, inconclusive 0/100 after repair, unsupported causal-origin binding | 2 / 13,204 / 65.943 s |
| Concurrent duplication | `raw_ingest` duplicate production is distinct from the 30 unique-event filtering losses | `6c2d6410-bf54-4417-a894-1640f0e7a643`, inconclusive 0/100. Model named raw_ingest but omitted required mechanism support. Repair admission stopped at output capacity | 1 / 6,991 / 51.023 s |
| Authoritative mapping | `normalize_transform` violates owner-confirmed `tracking-status-2`, with 60 mismatches among 90 events and matched applied artifact | `e2a034cb-5ef1-42a7-ae57-6a126ca2e35a`, inconclusive 0/100 after repair, missing required support | 2 / 12,526 / 101.497 s |

The duplication case includes a preceding 165-intake window with 75 repeats and 90 unique outputs, followed by the concurrent 180/90/60 window. Denominators remain separate. Mapping counts include 30 created-to-delivered and 30 delivered-to-created violations, alongside 30 compliant picked_up events. The preserved versioned owner requirement supplies authority for this synthetic check.

No actionable recommendation was generated from these inconclusive reports. Their diagnostic or remediation acceptance stays open. Original public model proposals, captures, repair errors, provider traces and host decisions remain inspectable in the new evidence folder. TPM waiting is included in reported wall time. No unchanged failed configuration was repeatedly retried beyond its existing single repair.

## Mandatory requirements reconciliation

| Requirement group | Implemented entry point and measured coverage | Demonstrated scope and limits |
| --- | --- | --- |
| Signal ingestion, detection, grouping, domain and severity | Continuous synthetic intake, detector, durable incident coordinator, typed signal context and dashboard. Detector/framework and PostgreSQL tests pass | Fresh investigation carries classified source-bound signals. Concurrent diagnostic acceptance remains open |
| Autonomous collection, hypotheses, timeline, dependencies, what/where/why and symptom separation | Fixed read-only tools, immutable cutoff, two-hypothesis interface, chronology references, directed dependencies and independent causal verifier | Fresh public verified cause and retained genuine native workflow. Broader mechanisms retain honest abstention |
| Confidence, uncertainty, grounding and sensitive/untrusted data | Evidence-strength scoring, compatible operands and populations, canonical hashes, recursive masking, foreign-reference checks and prompt-injection/security regressions | Confidence remains an uncalibrated heuristic. Current native failures remain inconclusive |
| Minimal recommendation, risk, business impact, affected components, validation, rollback and alternatives | Grounded recommendation service, requirement-preserving interventions, deterministic assessment and immutable package | Fresh public quorum correction checked semantically. Future engineering actions remain unexecuted and conditional |
| Machine/human readable packages, authenticated approve/reject/request-investigation, append-only history and traceability | JSON/Markdown exports, review API, digest/head/idempotency checks, package/decision integration tests and preserved actual historical human decisions | Fresh package is pending. Automated tests use explicitly authenticated test principals. Shared capability does not identify an individual engineer |
| Read-only source and absolute human gate | Reader-only curated views, separate metadata principal and inert proposal contracts | Actual production privilege checks and all package/decision `not_applied` checks pass. The investigator has no execution tool |
| Reusable framework, nine failure classes and generic fallback | Versioned playbooks for pipeline, contract, transformation, GCP service, access, configuration, dependency API, data quality and application, plus generic fallback | Class routing and portable typed evidence are implemented. Live GCP/IAM/cloud integration and universal nine-class accuracy remain unestablished |
| Usage and reproducibility | Every lookup, probe, generation and failure recorded, cross-ledger snapshots, source/translation hashes, frozen original histories and dated usage declaration | Development results are separate from preserved independent cohorts. Coding-assistant tokens are unavailable |

## Release, capacity and preservation

Final runtime checks, exact-commit CI, provider balances and artifact checks are recorded in the accompanying machine-readable evidence. The original continuation remains PAUSED with its original identity, schedule and target thread.

The annotated `reliability-sprint-rollback-20261227` tag preserves repository checkpoint `89368d7`. Original runtime `653964a` remains a retained successful Railway rollback candidate. Private mode-0600 backups of both databases and global roles restored successfully in an isolated PostgreSQL 18 container with networking disabled. Sixteen investigations and 4,292 pipeline runs were verified in that restore. No production database restore was performed during this sprint.

Before/after row-multiset checks preserve every original row in eleven investigation/evidence/recommendation/assessment/package/decision tables in both local and hosted metadata. Appended records remain separate. Original two hosted decisions and eighteen local decisions are unchanged. Historical artifacts, recorded fallback and presentation/video bytes remain preserved.

Protected demonstrations remain unspent. Local Groq dispatch stopped after the bounded regression set. Hosted Groq opt-in is false. Gemini remains the selected production provider after a genuine successful availability probe and hosted generations. Paid Grok/xAI dispatch remains disabled. No alternate account or key was used.

[Machine-readable sprint evidence](evidence/final-reliability-sprint.json)

## Verified runtime release

Runtime `82652f83ebee6532f0b805ac3e8acc56d8ac86d2` passes all seven mandatory CI jobs in run `52165562597`. Exact-commit results include 676 backend/security tests, 22 frontend tests, 308 PostgreSQL tests split into 141 platform, 45 quota and 122 investigation checks, and three Playwright tests. Ruff, mypy, TypeScript, production build, contract drift, secret scan and Compose validation pass. Local `make check` also passes. These automated tests use deterministic provider fixtures and supply zero live-model credit.

Railway API deployment `1f3366cc-d57b-4b57-8f9c-7cb33ee45294` reaches SUCCESS at this runtime. HTTP health returns its exact revision and readiness returns 200 with metadata, source, freshness, provider configuration and simulator checks healthy. The deployed diagnostic module SHA-256 matches the verified source. The existing source simulator, volume, credentials and migrations retain their prior configuration.

[Exact-runtime seven-job CI](https://github.com/dharaksh2807-svg/custodian/actions/runs/52165562597)

## Fresh hosted native result and remaining provider failure

On the verified deployed runtime, native `5ea1c9e3-ee60-453a-af5e-0ec9b2eeb90f` completes with `diagnosed`, `evidence_verified` and 100/100. Its leading filtering candidate passes mechanism, chronology, directed effect, negative controls and alternative checks. The selected component is `normalize_transform`. The isolated affected window contains 30 unique eligible events, 20 outputs, ten filtered/unemitted events and zero duplicates. Matched zero contract violations contradict the contract-mismatch rival. One genuine Gemini generation reports 3,652 tokens. Six tools and 29.991 seconds complete the investigation.

This fresh execution resolves the revealed hosted claim-cardinality defect for this native case. It supplies no concurrent-fault or mapping acceptance.

Native recommendation `4f5a62d3-8bbb-4258-9c27-ca92d73c0023` then abstains after two HTTP 503 responses in 122.701 seconds. Actual token usage is unknown and 56,192 tokens are reserved conservatively. Its immutable package `ee683889-a727-4582-b737-7022d7740055` has digest `b97fdeb5e9d065d8ad2eaef89a9448e44099ea3018005f1f65014481900ece47` and requests further investigation. It contains zero actionable risks or validation steps. Authenticated review and JSON/Markdown export pass, unauthenticated access returns 403, human review is pending and status remains `not_applied`.

Gemini generation is intermittent. Fresh public and native RCA successes coexist with the latest two provider failures. Four accounted Gemini operations remain outside the three demonstrations. The 18-operation production ceiling accounts for two same-project local operations. Normal session and public-job limits remain enforced. Authorized custom validation passes on the final runtime with zero provider calls and unauthorized validation returns 403. Fresh custom generation is deferred to preserve the remaining judge allowance. Native automatic dispatch remains paused because provider reliability and concurrent acceptance are incomplete. Explicit guarded public execution remains enabled.

## Final usage and disposition

| Provider | New external operations | Reported tokens | Conservative tokens |
| --- | --- | --- | --- |
| Groq default, openai/gpt-oss-120b | 10, comprising six local and four hosted | 37,094 | 45,094 |
| Gemini default, gemini-helium | 8 hosted | 17,518 | 73,710 |
| Total | 18, comprising seventeen generations and one model lookup | 54,612 | 118,804 |

Three non-lookup operations have unknown actual token usage. Conservative accounting adds their recorded input/output reservations. Reasoning tokens already included in totals are counted once. Twelve requests have recorded USD 0.00 free-tier estimates. Cost attribution is absent or unknown for six operations. No billing total is inferred. Coding-assistant usage is unavailable and excluded.

Combined Groq current-day usage is 34/100 requests and 167,449/200,000 conservative tokens. Sixty-three requests remain outside three demonstrations, but only 8,551 development tokens remain after the 24,000-token demo provision. Hosted TPD is reduced to 12,924 to account for local usage and that provision. Hosted Groq daily application configuration increased from 9 to the existing validated ceiling of 12 during bounded qualification. Its registered provider ceiling remains 100 and opt-in is now false. Hosted Groq lifetime usage is 10/16 and opt-in is false. Local Groq dispatch is stopped. Combined Gemini current-day usage is 13/20 requests, leaving four outside demonstrations. Its remote remaining quota is unknown and its latest two generations failed with HTTP 503.

Final production checks find zero writable source relations, zero raw-table read privileges for the source principal, metadata access isolated from the source database and zero source-writer credentials in the API environment. All three hosted packages and both preserved decisions remain `not_applied`. Both new packages have pending human review. Original history comparisons find zero missing or modified rows. The temporary Railway SSH registration and four key files were removed. The isolated restore container was removed after successful verification. Private backups remain available to the owner.

The final submission is prepared with a genuine fresh complete public workflow, a fresh verified native RCA, preserved original human-reviewed history, credential-free exports and the existing recorded fallback. Technical qualification remains PARTIAL and Phase 06 remains NOT READY. Concurrent native attribution, authoritative mapping, native actionable remediation under current provider conditions, actual human review and broader nine-class acceptance remain open. Portal submission remains an owner action.

The original four-page design PDF remains a historical submission baseline. The updated Markdown design and this sprint report carry the current runtime and measured outcomes. The documentation/evidence commit follows the runtime release and its exact-commit CI is checked after push.
