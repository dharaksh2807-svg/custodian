# Requirements reconciliation and revised execution roadmap

## Consolidated implementation addendum, 22 December 2026

The owner authorized the consolidated remaining Level 1 scope, Phase 06 and Phases
07–10. Earlier review-only gates below are historical. The typed expected-contract
slice, connected portable snapshot workflow, coarse past-case retrieval, scoped impact,
security projection, actual dashboard/exports and submission preparation are implemented.
M05–M19 and M25–M38 now have the qualified coverage and explicit limitations in the
consolidated completion report. Original matrix rows below remain a dated baseline.

Fresh genuine T02 collected the required typed source evidence but both synthesis
operations returned HTTP 503. Its immutable result remains inconclusive. Retained
T01's separate selected 100/100 host assessment and original abstention remain intact.
Nine inventories and a narrow portable mechanism have deterministic evaluation.
Class-wide genuine/cloud and hidden-incident acceptance remain unestablished. Repository
snapshots support bounded reads. Arbitrary program semantics remain unsupported.
Scoped SLA/ownership metadata is optional and unknown when absent. Past-case similarity
is exact domain overlap only, with no current-claim authority.

The Level 1 implementation and submission-preparation record is PARTIAL. Remaining
organizer Q1–Q8, independent teammate/second-machine evaluation, safe genuine T02
admission and owner submission/license decisions remain explicit. The original gap
proposal is preserved unmodified and excluded from the commit. Level 2 remains outside
scope. [Consolidated measured report](LEVEL1_COMPLETION_REPORT.md)


Reviewed 21 December 2026 IST, 20 December UTC. Repository `dharaksh2807-svg/custodian`, `main`, HEAD `27273261596d687469738b02bd4233b45e162ea8`, with unreleased Phase 04 and separately preserved Phase 05 work. This is a requirements review and roadmap. Additional implementation that changes Phase 05 scope requires owner review of this matrix.

## Reference authority and provenance

R1 is the complete owner-supplied organizer text, preserved verbatim. Its provenance is independently unauthenticated. R2 is the organizer's public Unstop listing, retrieved in full through the public API-hosted page during this review. R3 is the authoritative Phase 00 blueprint with explicitly approved amendments. R4 is the actual working code, tests and retained acceptance evidence. The detailed matrix below derives requirement wording from R1 and the owner's reconciliation checklist. [R1 supplied statement](HACKATHON_PROBLEM_STATEMENT.md), [R2 public listing](https://api.unstop.com/hackathons/shaastra-fedex-hackathon-2027-iit-madras-1866058), [R3 blueprint](PHASE_00_MASTER_TECHNICAL_BLUEPRINT.md)

The public listing corroborates the read-only incident investigation objective, evidence and confidence, generalization, sensitive-data handling, usage/reproducibility requirements and the two-level structure. It provides no numerical investigation deadline. The detailed statement adds a proposed fifteen-minute allowance and more specific capability requirements. [Public organizer listing](https://api.unstop.com/hackathons/shaastra-fedex-hackathon-2027-iit-madras-1866058)

The complete supplied text is now available for reconciliation. Authentication of that supplied document, organizer clarifications and the exact evaluation interface remain open. The original blueprint's public-source summary omitted detailed obligations now visible in R1, particularly class playbooks, past-incident retrieval, repository/code analysis and arbitrary incident-bundle instructions. The existing implementation is narrower than that detailed scope.

## Discrepancies, interpretations and organizer questions

| ID | Comparison | Review disposition |
|---|---|---|
| Q1 | R1 broadly asks for a recommendation and approval package for every incident, while its outcomes section and R2 split diagnosis into Level 1 and recommendations/approval into Level 2 | The current owner authorization and blueprint preserve that level split. Obtain organizer confirmation of the Level 1 package fields and whether a decision gate is required before qualification. Level 2 implementation remains prohibited |
| Q2 | R1 explicitly requires reusable class templates/playbooks, a generic fallback and an extension procedure. R2 has a broader reusable-framework requirement | Confirmed requirement in the supplied reference. Existing generic prompts alone leave this deliverable incomplete |
| Q3 | R1 describes bundle compatibility and analysis of repositories, configuration and past incidents. Existing blueprint focuses on a local synthetic live connector | Obtain the actual incident-bundle schema, sample, allowed repository snapshot format and hidden-evaluation interface. Owner review is needed before scope changes. Synthetic eligibility and GCP expectations remain organizer questions |
| Q4 | R1 suggests fifteen minutes without making it strict. Existing 90-second budget is an internal blueprint choice | Review 300/60 below. A longer limit needs explicit owner approval and tested configuration/migration changes |
| Q5 | R1 leaves dates unconfirmed. The repository plans for December 24, with an 18:00 IST internal target and a 23:59 IST working submission cutoff | Use both dates as planning assumptions. Verify actual portal cutoff and judge access with the organizer. Public registration timing does not establish submission timing |
| Q6 | R1 requires attempted writes to be logged and penalised, and injection attempts to be flagged. R2 emphasizes the trust boundary | Tool denial/audit exists. Explicit injection detection and evaluation penalties remain incomplete. Define a testable flagging policy without treating text detection as a substitute for permission boundaries |
| Q7 | R1 lists nine open-ended failure classes. The blueprint's five synthetic mechanisms cover only a subset | Five working mechanisms cannot establish nine-class acceptance. Actual GCP integration and broad infrastructure/auth/framework investigation are gaps. Scope and proof method need owner/organizer review |
| Q8 | R1 permits public models with compatible licences and an approved data environment | Verify attribution, model terms and which external services/environments organizers approve. Existing masking and owner-authorized Gemini use establish only the current project boundary |

No direct contradiction changes the read-only boundary. The new detailed obligations require explicit reconciliation with the project specification rather than silently treating the original narrower plan as complete.

## Status definitions

- **Independently verified** means supported by independent source queries or actual role/SQL integration checks in this repository's recorded evidence. It is scoped to synthetic LogiFlow and is not third-party organizer acceptance.
- **Implemented** means a working code path exists, with the cited verification limitations.
- **Partially implemented** means a material subset exists and the remaining requirement is stated.
- **Missing** means the inspected runtime/deliverable has no sufficient implementation. A frozen schema or planned task alone does not satisfy it.

Recorded genuine live acceptance consists of T02, investigation `668b72b0-dec4-4e02-a8f0-101d9c2b9159`. It remains `draft_complete`, `draft_validated`, provider mode live, three requests and seven tools. G04 is PARTIAL because T01 remains unaccepted. Fixture tests are deterministic and are labelled separately from genuine live evidence. [Phase 04 evidence](PHASE_04_ACCEPTANCE_REPORT.md)

## Requirements-to-implementation matrix

L1 denotes diagnosis-stage scope under the current level interpretation. L2 denotes conditional work requiring qualification and authorization. Evidence keys are resolved below the tables.

| ID | Requirement and R1 reference | Status | Actual implementation and proof | Gap and phase disposition |
|---|---|---|---|---|
| M01 | L1 live alerts, logs, metrics and run/change observation, Responsibility 1 | Independently verified | E1/E2, actual generated source records, fourteen derived detector metrics and ten typed tools, source reconciliation and retained live T02 | Connector remains LogiFlow-specific. Bundle/cloud sources need reviewed adapters |
| M02 | L1 anomaly detection and false-alarm handling, Responsibility 1 | Independently verified | E1/E2, robust baseline, persistence/materiality checks, incomplete data becomes unknown. Actual healthy surge and clean dedup controls pass PostgreSQL tests | Broad real-world false-positive rate and healthy LLM final-report acceptance remain unestablished |
| M03 | L1 related-alert grouping, Responsibility 1 | Independently verified | E1, `monitor/service.py` groups same-run signals across observed connected dependencies and a sixty-second window. `test_recovery_rearms_and_correlates_actual_signals` covers persisted grouping | A connected alert cluster provides no proof of a common cause. Broader simultaneous-incident/overlapping-path grading remains needed |
| M04 | L1 failure-domain classification, Responsibility 1 | Partially implemented | E1/E3, registered component domains and proposed candidate component IDs | Final independently verified causal-domain refinement awaits Phase 05 |
| M05 | L1 severity justified by business impact, SLA and downstream spread, Responsibility 1 | Partially implemented | E1, measured count/rate/freshness thresholds yield severity bands | Current severity is primarily signal-based. Business/SLA/spread rationale is incomplete and requires owner-reviewed scope allocation |
| M06 | L1 business impact and affected records, Responsibilities 1–3 | Partially implemented | E2/E3, count reconciliation, quality counts and required draft impact claim | Operational counts exist. Validated business impact and bounded affected-record attribution await verification and any approved richer impact scope |
| M07 | L1 SLA-breach justification, Responsibility 1 | Partially implemented | E1/E2, freshness signal, synthetic shipment promises and current-mart lateness data | No complete configured SLA evaluation/rationale reaches a verified diagnosis. SLA semantics and evidence coverage need definition |
| M08 | L1 first affected component, Responsibility 1 | Partially implemented | E2/E3, proposed root component, timestamped changes/runs and graph observations | No verified earliest-affected-component derivation. Signal component and proposed cause can differ |
| M09 | L1 autonomous hypotheses and investigation loops, Responsibility 2 | Partially implemented | E3/E4, model-selected tools, multiple gathering rounds, structured rivals, bounded repair, durable loop events. Genuine T02 used two gathering rounds | T01 live gate pending. Hypothesis lifecycle and class-wide generalization remain incomplete |
| M10 | L1 timeline reconstruction, Responsibility 2 | Partially implemented | E2/E3, timestamped facts, changes and inferred causal edges | Host-verified temporal relations and a consolidated timeline await Phase 05. Some draft temporal operands are ambiguous |
| M11 | L1 dependency tracing, Responsibility 2 | Independently verified | E2, time-valid edges, bounded direction/depth and graph tool with actual PostgreSQL source checks | General cloud/repository dependency adapters remain absent |
| M12 | L1 blast radius and cross-component correlation, Scope | Partially implemented | E1/E2, graph paths, cluster association and downstream observations | Bounded measured blast-radius/impact report and causal attribution remain incomplete |
| M13 | L1 logs, metrics, metadata and execution history, Responsibility 2 | Independently verified | E2, scoped append-only runs/logs/metrics and typed quality/count observations | Coverage is the curated local source catalog |
| M14 | L1 source-data inspection, Responsibility 2 | Independently verified | E2, bounded raw/normalized/history samples, stable IDs, predicates, counts and completeness flags | Full arbitrary bundle schemas need a reviewed adapter |
| M15 | L1 configuration and recent-change analysis, Responsibility 2 and Scope | Partially implemented | E2, artifact IDs/hashes, versions and sanitized diffs | Complete configuration snapshots, permission/config semantics and change-to-code links are absent |
| M16 | L1 read-only Git repository and code analysis, Scope | Missing | The ten-tool runtime registry has no bounded repository snapshot/file/diff reader | Owner-reviewed source adapter and provenance/redaction design required. Use approved immutable snapshot IDs and allowlisted references, preserving the prohibition on arbitrary paths, SQL, shell and network tools |
| M17 | L1 past-incident comparison, Responsibility 2 | Missing | Historical investigations are retained in metadata, but there is no investigation tool for scoped past-case retrieval | Prevent ground-truth leakage and stale analogies in any approved retrieval design |
| M18 | L1 reusable class playbooks and extension procedure, Rule 5 | Missing | Generic tool registry, prompts and mechanism enums exist, without nine class playbooks or a documented class-extension contract | High-priority framework gap for owner review, with discriminating observations and evidence gaps instead of answer templates |
| M19 | L1 generic fallback for unseen classes, Rule 5 | Partially implemented | E3, `other`, insufficient-evidence drafts and a bounded generic loop | Closed five-component/metric catalogs constrain novel inputs. Safe abstention exists, broad novel-class investigation is unproven |
| M20 | L1 symptom/cause separation, causal chain and grounded confidence, Responsibility 3 | Partially implemented | E3/E5, typed draft claims/edges, stored captures and isolated deterministic scorer | Runtime canonical/semantic/causal verification and host-produced score await existing Phase 05 Tasks 2–5 |
| M21 | L1 every material claim grounded in retrieved evidence, Rule 4 | Partially implemented | E2/E3, immutable captures, scoped UUID checks and unavailable-citation rejection | Citation validity does not establish truth. Recomputed integrity and independent numerical/semantic checks remain pending |
| M22 | L1 contradictions, low confidence and missing evidence, Responsibility 3 and Rule 8 | Partially implemented | E3/E5, model gaps/alternatives and scorer penalties/caps | Independent contradiction search and honest alternative qualification await Phase 05. Model certainty cannot supply host indicators |
| M23 | L1 read-only investigation and denied-write audit, Rule 1 | Independently verified | E2/E4, restricted real DB roles, curated views, fixed parameterized SQL, scope denial/audit and source preservation checks | Broader adapters must preserve these boundaries. Evaluation penalty accounting for attempted writes remains undefined |
| M24 | L1 untrusted data handling, Rule 6 | Implemented | E2/E3/E4, data labels, restricted dispatch, sanitization, deterministic injection/boundary tests | Actual model resistance across adversarial held-out cases needs independent evaluation |
| M25 | L1 prompt-injection detection/flagging, Rule 6 | Missing | All retrieved text is marked untrusted, but there is no dedicated suspicious-content finding or injection flag policy | Add only after reviewed scope allocation. Continue permission enforcement independently of detection |
| M26 | L1 sensitive-data protection, Rule 7 | Partially implemented | E2/E4, curated source fields and masking of keys, tokens, DSNs and email patterns before context/export | Broad personal-data/config secrets and approved-environment policy require review, especially before repository/bundle adapters |
| M27 | L1 machine-readable diagnosis package, Required Outputs | Partially implemented | E3/E6, CLI JSON export with draft, evidence, trace, usage and frozen v1 report schema | Verified report projection, ordinary API/export integration and package completeness await Phase 05. L2 fields are conditional |
| M28 | L1 human-readable summary with evidence detail, Required Outputs | Missing | E6 frontend currently displays connectivity/readiness. Draft summaries exist inside JSON | A readable report/summary renderer is still required. Phase 06 implementation remains unauthorized |
| M29 | L1 exported incident trace and recorded loops, Deliverable 4 | Partially implemented | E3/E6, tool/provider events and exported sequence-ordered trace | Explicit hypotheses opened/closed, loop reasons and decision-linked verification events need completion. Export must remain a concise operational trace |
| M30 | L1 model/prompt/seed/config reproducibility, Rule 10 | Partially implemented | E3/E6, prompt version, job config hash, SDK/model fields, deterministic simulator and owner-held seed/anchor configuration | Consolidated per-case manifest, resolved-model/alias limitations and repeat-run variability declaration remain incomplete |
| M31 | L1 token/tool accounting and declared services, Rule 9 and Deliverable 6 | Independently verified | E4, append-only reservations/results, counted requests, unknown usage retention, shared-project quotas and protected demo reserves | Publish a consolidated usage declaration. Preserve unknown thinking/token fields honestly |
| M32 | L1 bounded time, cost, cancellation and concurrency, Rule 9 | Implemented | E3/E4, 90-second jobs, thirty-second provider cap, one running job, bounded queue/retries and cancellation drain | 300/60 is reviewed below and remains unauthorized. Efficiency needs final per-case reporting |
| M33 | L1 one-command setup, Deliverable 1 | Implemented | E6, configured `.env` plus Compose, migrations and simulator startup; actual disposable DB and local image checks | Independent second-machine reproduction remains outstanding |
| M34 | L1 arbitrary incident-bundle compatibility, Deliverable 1 | Missing | There is no incident-bundle ingestion/schema/normalization entry point | Obtain official schema and sample. Owner review required before adapter implementation |
| M35 | L1 original work, attribution and licences, Rule 11 | Partially implemented | E6, greenfield source history and locked dependencies | No complete attribution/model licence inventory, usage declaration or explicit project licence was found in inspected root/docs paths. Confirm organizer-compatible publication terms |
| M36 | L1 design document up to four pages, Deliverable 3 | Missing | The long blueprint and acceptance reports document architecture | A concise four-page deliverable covering framework extension, tools and guardrails remains to be produced |
| M37 | L1 working demo and per-case output, Deliverables 2 and 5 | Partially implemented | Genuine retained T02 plus actual local live pipeline and role proofs | T01, verified reports, broader failure cases, held-out grading and a coherent final demo remain pending |
| M38 | L1 hidden-incident generalization, Rule 3 | Partially implemented | E2/E3, dynamic tool selection, generic predicates and varying synthetic fixtures; no inspected scenario-ID-to-answer lookup | Closed catalogs and missing class adapters constrain coverage. Blind evaluation is pending; known demonstration cases cannot qualify the full requirement |
| M39 | L2 proposed remediation, risks, impact, validation and rollback, Responsibility 4 | Missing | Deferred by the current level gate | Conditional Level 2 only. No recommendation engine or source mutation authority is authorized |
| M40 | L2 approval/reject/send-back package and gate, Responsibility 5 | Missing | No Level 2 approval package or decision workflow exists. The investigator has no execution tool | Resolve Q1. Implement only following qualification and explicit owner authorization; approval grants no execution authority |

### Evidence index

E1 covers deterministic detection and graph-based grouping, with normal/surge, gap, dedup and correlation checks in `test_detector.py` and `test_phase03.py`. [Detector](../backend/custodian/monitor/detector.py), [monitor persistence](../backend/custodian/monitor/service.py), [PostgreSQL detector/tool tests](../backend/tests/integration/test_phase03.py)

E2 covers the ten-tool registry, provenance/cutoff/row bounds and actual role, fault, integrity and source-preservation tests. [Tool contracts](../backend/custodian/agent/tool_contracts.py), [gateway](../backend/custodian/agent/tools.py), [platform tests](../backend/tests/integration/test_platform.py), [database boundary](DATABASE_SECURITY.md)

E3 covers the model loop, trusted host versus untrusted draft contract, prompt and genuine T02 evidence. E4 covers persistent accounting, execution classes, cancellation and deterministic provider/credential tests. [Loop](../backend/custodian/agent/loop.py), [draft contract](../backend/custodian/agent/contracts.py), [prompt](../backend/custodian/agent/prompts.py), [budget](../backend/custodian/agent/budget.py), [Phase 04 tests](../backend/tests/integration/test_phase04.py), [quota tests](../backend/tests/integration/test_quota_separation.py), [accepted/failing live evidence](PHASE_04_ACCEPTANCE_REPORT.md)

E5 is the isolated trusted-assessment scoring component. Its 39 tests establish arithmetic and veto behavior; canonical-evidence truth qualification is pending. E6 covers the CLI JSON export, frozen report schema, current UI, setup and existing CI. [Offline scorer](../offline/phase05/confidence.py), [existing Phase 05 plan](superpowers/plans/2026-12-20-phase05-evidence-verification.md), [CLI](../backend/custodian/cli.py), [metadata export](../backend/custodian/db/metadata.py), [report schema](../backend/custodian/api/schemas.py), [current UI](../frontend/src/app/App.tsx), [setup](ENVIRONMENT_SETUP.md), [CI](../.github/workflows/ci.yml)

## All nine failure classes

These are assessments of actual investigation coverage, not evidence that every member of a class is solved. No GCP resources or real GCP integration are present.

| Class | Status | Actual mechanism/evidence | Acceptance gap |
|---|---|---|---|
| 1. Data pipeline failures | Partially implemented | Actual processing rollback/failure recording, stale pipeline detection, run/count/log observations and retry tests | Broad stalled/dependency/failed-load causal diagnoses need class playbook and blind cases |
| 2. Schema/data-contract changes | Independently verified | Real type/shape change causes validation rejection, source samples and artifact change support accepted live T02 | One genuine case plus deterministic variants establish a bounded subset, not arbitrary schema evolution |
| 3. SQL/transformation errors | Partially implemented | Actual allowlisted transform change filters valid events; independent source count tests pass | T01 live acceptance remains pending. Full repository/SQL change analysis is absent |
| 4. GCP degradation/misconfiguration | Missing | No actual GCP observation adapter, IAM/config/service evidence or GCP incident acceptance | A hypothetical synthetic scenario would remain explicitly synthetic and would not establish integration |
| 5. Authentication/permissions/connectivity | Missing | Permission-denial and connectivity-outage tests protect the tool/runtime boundary | Those security tests do not implement source auth/IAM/network incident RCA. Relevant observations/adapters are missing |
| 6. Infrastructure/configuration changes | Partially implemented | Versioned artifact/change inspection supports local transformation/contract changes | No general infrastructure/configuration snapshot comparison or deployment lineage diagnosis |
| 7. API failures/rate limits/dependencies | Partially implemented | Actual local token-bucket 429s, retry/backlog observations, directed graph and deterministic detector tests | External API/cloud dependencies and genuine model-driven throttling acceptance remain unverified |
| 8. Data-quality/unexpected source data | Independently verified | Actual duplicate/sequence/mapping/contract mechanisms, reconciliation and clean-dedup control pass independent PostgreSQL checks | Genuine live diagnosis coverage is limited. Arbitrary source schemas/compositions need held-out assessment |
| 9. Framework/application-code defects | Partially implemented | First-party mapping/aggregation regression mechanisms execute real changed logic | Framework/runtime failure investigation, code/repository evidence and general defect diagnosis are absent |

The blueprint's original five-mechanism test lab is a useful implemented subset. R1's nine-class scope and open-ended framework requirement create material gaps requiring an owner-reviewed plan. Current evidence does not support claiming full Level 1 readiness.

## Investigation budget decision

**Recommendation**. A 300-second investigation ceiling with a provider timeout up to sixty seconds is reasonable to submit for explicit owner approval and offline qualification. Preserve the current 90/30 settings for the scheduled T01 unless a separately authorized amendment is implemented and tested first. The supplied statement's proposed fifteen minutes permits review of a five-minute bound, while efficiency still requires measurement.

Actual recorded T02 completed in 23.810 seconds. Recorded T01 attempts ended at 8.160, 10.441, 14.811, 75.524, 67.933 and 22.765 seconds. Limits differed across these historical attempts. Several failures were context or quota constraints. The 75.524-second path had substantial rolling-budget waits and a truncated synthesis. The 22.765-second path hit the former output ceiling and RPM repair denial. The later increased-output timing stress fixture fails closed at the existing deadline. These records justify timing headroom analysis, but they do not demonstrate that 300/60 fixes synthesis or produces a correct cause. [Recorded timings and limits](PHASE_04_ACCEPTANCE_REPORT.md)

| Area | Effect of a future approved 300/60 policy | Required implementation/verification |
|---|---|---|
| Deadline and provider timeout | Total runtime ceiling grows by 3.33 times; a single generation can occupy up to twice its previous time, clipped to remaining job time | Update validated settings, immutable new-job policy/config hashes, Compose examples/owner path and an additive migration. Migration 003 currently restricts `timeout_seconds` to 90. Preserve old job limits and results |
| Cancellation | More allowed wait does not justify slower operator cancellation | Retain guarded status checks, async provider cancellation, source query cancellation/drain and the five-second terminal-persistence allowance. Test cancellation during counting, generation, tool work and RPM/TPM waits |
| Concurrency and queue | One active job and three queued jobs imply up to fifteen minutes waiting behind three full jobs, versus 4.5 minutes under 90 seconds. Four full jobs can occupy twenty minutes | Preserve serialization, advisory locks, queue caps and responsive status. Test restart/interruption and concurrent enqueue/cancel |
| Accounting and quotas | No increase in request, token or daily entitlement. Longer jobs can span more natural RPM/TPM expiry windows | Keep eight external requests including counts/retries, twelve tools, 24,000 input, 2,000 gathering, 4,096 synthesis/repair and all project/demo safeguards. Preserve unknown usage and append-only history. No automatic credential switching |
| Failure behavior | A sixty-second request can still timeout before synthesis or repair completes | Test deadline clipping, timeout/cancel accounting, exhausted budgets and truthful inconclusive status with deterministic clocks. Establish latency percentiles for retained-compatible packets; new live calls need authorization |
| Official expectations | Proposed fifteen minutes is flexible in R1; the public listing gives no numeric bound | Declare the chosen budget, actual usage and efficiency. Obtain organizer clarification only if an evaluated interface requires another bound |

Current settings remain 90 seconds and thirty seconds. This task changes no request, tool, context, output, provider quota, concurrency or deadline policy.

Runtime qualification detail. The ordinary API currently has a 90-second job limit and a twenty-second provider setting, with live investigation disabled. Its rendered Compose environment also retains twenty seconds. The scheduled owner CLI's existing private `compose.architecture.yaml` explicitly overrides the provider timeout to thirty seconds. Code validation permits at most thirty. This task preserves all three observations. Scheduled qualification must inspect the actual owner execution path rather than infer it from the ordinary API container.

## Revised execution sequence within existing phases

| Priority | Existing phase and gate | Work and evidence | Authorization/dependency |
|---|---|---|---|
| P0 now | Phase 04 operational prerequisite | Approved 168-hour retention, preserved capacity guards, independent three-window/source preservation checks, requirements matrix and budget review | This task only. Stop after the report |
| P0 next scheduled | Phase 04 G04 | At 13:45 IST verify actual source/retention/row/storage/freshness and current-day provider quota. Preserve accepted T02. Attempt T01 only under original preflight and stop rules | Existing scheduled continuation. Current available development counts 4/7/6 are historical evidence, not fresh reset capacity. Selected alternative_3 requires eight available at preflight outside demo reserve |
| P0 after accepted T01 | Phase 04 release | Complete regression and explicit staged manifest, include approved operational/documentation changes, exclude all five Phase 05 files, commit/push main, verify exact-commit CI and annotated `phase-04-pass` | Existing authorization, all G04 gates required |
| P0 owner review | Requirements reconciliation checkpoint | Review M05–M19, M25–M38, all nine classes, Q1–Q8 and the 300/60 recommendation. Decide approved scope, interface and budget amendments | Mandatory before additional implementation changing Phase 05 scope. No entire-roadmap implementation in this task |
| P0 after G04 | Phase 05, existing Task 2 then Tasks 3–5 | Canonical integrity, semantic/causal checks, host report/confidence, persistence/API, retained T01/T02 assessment, adversarial tests and release. Reuse completed scorer | Task 2 remains the next implementation task. Preserve the five offline files. Owner-reviewed amendments are prerequisites for any added scope |
| P0 proposed allocation | Phase 05/07 approved-scope follow-up | If approved, add bounded repository/config and incident-bundle adapters, past-case retrieval, class playbooks/generic fallback, injection flags and impact/SLA/first-component evidence. Add all necessary schema/security tests | Proposed allocation only. Avoid hiding these material gaps inside unreviewed verifier work. Actual bundle schema and owner/organizer decisions can change this sequence |
| P0 after G05 and owner authorization | Phase 06 | Minimum human-readable verified incident/evidence report using working backend data | Phase 06 remains unauthorized |
| P0 after relevant earlier gates | Phase 07 | One-command and adapter integration, all-class coverage evidence, no-source-write/no-label-leak checks, fault/failure handling and independent clean install | Separately gated implementation |
| P0 overlapping review only until authorized | Phase 08 | Independent hidden/healthy/ambiguous evaluation, accuracy/abstention/unsupported-claim denominators and declared capacity cost | Ground truth stays outside runtime. Reuse retained genuine investigations before spending new requests |
| P0 final | Phases 09–10 | Resolve critical/high gaps, freeze tested candidate, concise design document, attribution/usage declaration, demo, judge access and verified submission | Work back from the December 24 planning target. Confirm actual portal deadline and deliverables |
| Conditional | Future Level 2 phases | Remediation proposals, risk/validation/rollback and human approve/reject/send-back package only | Qualification and separate owner authorization required. No execution authority |
| Optional | P1 only after mandatory gates | Replay, enhanced challenger, richer graph/UI and hosted deployment if explicitly needed | Current gaps consume priority. Paid services remain prohibited |

At the review start, approximately 88 hours remain to the December 24 18:00 IST internal target. This is elapsed calendar time, not developer effort or provider availability. G04, the entire integrated verifier, framework/source coverage gaps, readable reports and evaluation remain substantial. The prior blueprint's three-hour Phase 05 estimate predates this reconciliation and is inadequate evidence for a delivery promise. A full nine-class/general-bundle implementation plus acceptance cannot honestly be declared feasible from current tests and quota. Owner decisions on required coverage and approved interfaces are on the critical path. Request organizer clarification promptly through the owner, without lowering grounding or read-only requirements.

## Explicit stop and review boundary

This task implements only the retention amendment and its tests/configuration. It preserves existing scoring work and live acceptance scheduling. The matrix, proposed budget and additional framework/adapter work require owner review. Any unapproved scope or budget change is a blocker for that dependent work. T01 remains assigned to the existing continuation. Phase 06 and Level 2 remain outside the current implementation authorization.


## Implementation update after hybrid G04 and original G05 qualification

21 December 2026. This dated update supersedes implementation status in the earlier
retention checkpoint. The original requirements, provenance distinctions and Q1–Q8
organizer questions remain the planning authority.

| Area | Current evidence | Remaining scope |
|---|---|---|
| Reusable framework and class extension, M18 | G04 hybrid-v1 supplies nine class playbooks, generic fallback, deterministic collection, targeted retrieval and host readiness. Its annotated release and exact-commit CI are verified | Broad nine-class scenario acceptance requires additional source interfaces and independent cases |
| RCA, confidence and uncertainty, M20–M22 | Original Phase 05 implements canonical integrity, typed observations, causal qualification, controls/rivals, deterministic confidence and immutable report APIs | Retained v1 claims with missing operands or IDs abstain. New v12/draft-2 generation has deterministic qualification |
| Evidence and history | Migration 010 adds append-only results. Historical T01/T02, source rows, captures, accounting and prior migration records remain preserved | Additional adapters require owner-approved provenance, scope and privacy contracts |
| Output | Structured v1 report and additive verification/export detail are available through read-only APIs | The human-readable dashboard remains separately gated Phase 06 work |
| Operational controls | Source 2,000,000 rows, decimal 4,000,000,000-byte admission, 64 MiB reserve and 168 logical hours remain enforced. Investigation 300/60 and all other budgets remain enforced | Retention admission, WAL, metadata and host storage require continuing operating measurements |

The Phase 05 acceptance report contains actual tests and preserved-live assessments.
G05 release acceptance is tied to the annotated `phase-05-pass` target and its
successful exact-commit CI. Additional bundle/repository/configuration readers,
past-incident retrieval, impact/SLA evidence, injection flags and all-class proof need
an owner-reviewed gap-closure decision. The supplied statement's level split and
organizer interfaces remain unresolved. Phase 06 and Level 2 require their own
implementation authorizations.
