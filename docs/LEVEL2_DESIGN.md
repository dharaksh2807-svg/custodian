# CUSTODIAN Level 2 design

## 1. Architecture and trust boundaries

Custodian converts observed pipeline anomalies into independently checked diagnoses and inert engineering proposals. LogiFlow is a synthetic monitored platform. Its simulator performs actual intake, validation, transformation, deduplication and downstream writes. Custodian observes the resulting data through bounded SELECT queries. Level 2 adds evidence-grounded remediation, engineering assessment and authenticated human review.

The deployed runtime is 82652f8. The original submission evidence baseline is 80a031f. The dated reliability-sprint report records the newer genuine hosted workflows. React, TypeScript and Vite provide the dashboard. FastAPI and Pydantic define typed backend contracts. PostgreSQL 18 stores source observations separately from Custodian metadata. Official Google Gen AI SDK and a bounded Groq adapter provide recorded model interactions. There is no agent orchestration framework.

Data flows from simulator and pipeline to curated observe views, deterministic detector, bounded investigation coordinator, evidence verifier, recommendation generator, deterministic assessment, immutable approval package and human decision history. The API serves the dashboard and exports. Provider credentials stay server-side.

Role separation constrains every stage. logiflow_writer belongs to the simulator. custodian_reader has SELECT on curated source views. custodian_meta persists application metadata. bootstrap_owner performs offline migrations. The investigator has fixed typed tools and no arbitrary SQL, shell, network-fetch or remediation-execution tool. Logs and payloads remain untrusted observations, including text that resembles instructions.

Native investigation and imported snapshots share verification concepts. Custom imports require a dedicated capability and an owning judge session. Public samples establish a scoped session without granting custom-import or operator authority. Package review requires the existing native operator capability or the owning imported session. Shared credentials establish capability possession and provide no individual-engineer identity assurance.

The authoritative project specification remains docs/PHASE_00_MASTER_TECHNICAL_BLUEPRINT.md, supplemented by the dated Level 2 authorizations in AGENTS.md. Existing migrations, captures and terminal results are preserved.

<!-- page -->

## 2. Investigation and causal verification

The detector compares bounded source windows with retained baselines, classifies signals and correlates related symptoms into incidents. The coordinator fixes an observation cutoff and captures an immutable context. Autonomous investigation chooses bounded read-only evidence queries for metrics, counts, quality, runs, changes, logs, source requests, contracts and dependencies.

The manual function-call loop enforces request, tool, context, output, timeout, concurrency and queue budgets. Requests, failures, retries and provider metadata lookups are accounted. Default investigation ceilings include 300 seconds, twelve tools and eight external operations, subject to stricter job policies and actual admission. Provider timeouts are clipped to remaining time. Three demonstration reserves remain protected. No fallback credential transition occurs automatically.

Model statements are proposals. Host verification binds claims to captured source identifiers, exact populations, required and observed operands, supported predicates, chronology and dependency paths. Canonical hashes bind original observations, tools, drafts and verification policy. Partial, stale, truncated or missing captures constrain acceptance. Host confidence is an uncalibrated evidence-strength heuristic, not a probability of correctness.

Causal support requires a compatible mechanism, observed downstream effect, appropriate baseline and controls, temporal support and checks against competing explanations. Raw intake duplicates and residual loss of unique eligible events are separate populations. A captured mapping artifact needs an independently bound, versioned expected mapping with source-window authority. Owner-confirmed synthetic identity requirements are prospective and preserve historical versions.

Unsupported hypotheses retain missing-evidence explanations and safe abstention. A report distinguishes the original terminal execution from a separately selected host verification. Corrections append history and preserve original failures. Ground truth for blinded evaluation stays outside source databases, metadata, model packets and runtime images.

The compact native interface presents typed captured observation and chronology references, compatible populations and at most one reference per claim role. Deterministic translation supplies structural metadata while independent verification retains its original causal, control, chronology and confidence requirements. Fresh hosted native Gemini filtering now passes 100/100 in one generation. Concurrent Groq filtering/duplication and authoritative mapping remain unqualified. Offline mechanical witnesses supply verifier coverage only.

<!-- page -->

## 3. Remediation, assessment and human approval

Recommendation generation begins from an authorized immutable diagnosis and its captured evidence. A separate bounded provider attempt proposes targets, interventions, expected effects, assumptions, alternatives, missing information, risks, validation and rollback. An inconclusive diagnosis produces needs_investigation. A verified healthy dismissal produces no_change. Unsupported actionable proposals abstain.

Host checks require exact evidence membership and target binding. Predicate-aware corrections preserve authoritative requirements for equal, at_most, at_least, subset and type_is. An at_most ceiling correction must change the violating producer state toward compliance. It cannot relax the required ceiling. Alternatives and rollback are checked against the same requirement-preservation rules. Model text cannot grant execution authority.

A deterministic assessment separates observed impact from inferred consequences. It retains affected populations and their denominators, avoids adding overlapping populations, identifies risks and missing prerequisites, and assigns conditional readiness. Its provenance binds the recommendation, context, source capture and policy version. Risk categories cover compatibility, disruption, irreversibility, data loss, unintended inclusion, duplicates, contracts, ordering, security and resources where evidence supports them.

The immutable package binds diagnosis, recommendation, assessment, risk and impact, validation steps, rollback disposition, alternatives, questions and review conditions. Canonical digests and explicit revision/supersession relationships preserve history. Metadata storage admission and source-integrity checks apply before persistence and export.

An authenticated human may approve, reject or request further investigation. Endorsement requires acknowledgment of published conditions as understood. Acknowledgment does not resolve those conditions. Decisions bind package digest, prior decision head, principal and idempotency key. Conflicting retries and stale heads fail. Append-only decisions preserve reconsideration reasons and identity-assurance limits.

Every recommendation, package and decision remains not_applied. Approval records advisory intent. No remediation execution endpoint or tool exists. Follow-up dispatch is a manual handoff. Test principals and simulated decisions are explicitly labeled separately from actual runtime human decisions.

<!-- page -->

## 4. Validation, rollback and demonstrated scope

Validation plans specify evidence-bound preconditions, checks, expected results and consumer-safety requirements. Future checks are marked unexecuted. A rollback proposal identifies recoverable contents, restoration prerequisites, reconciliation needs and uncertainty. Referencing an artifact does not establish recoverability. Restoring a known violating state is rejected. The retained native recommendation remains conditional while the human requests business eligibility, full SQL, event reconciliation and recoverable rollback evidence.

Application rollback is separate from a proposed remediation rollback. The Level 2 release exercised a Railway image rollback while preserving metadata. Both production databases and global roles restored successfully in an isolated PostgreSQL container. Additive migrations preserved credentials and verified fifteen role/database boundaries with zero source-reader write privileges. Production data was preserved throughout.

The existing 500 MB volume remains in use. The simulator enforces a 300 MB operating ceiling with 64 MiB headroom, a two-million-row ceiling and a 168-hour retention-age admission horizon. Historical rows are retained. The API also reports the architectural 4 GB maximum. Storage admission may stop intake safely as finite limits are reached.

A retained genuine native filtering execution demonstrates the full deployed review workflow with six captured tools, a host-selected 100/100 diagnosis, genuine conditional recommendation, ten risk dimensions, nine validation steps, immutable package and actual human send-back. Its 67-row historical copy preserves IDs, timestamps and hashes. The recorded deployed workflow and public sanitized exports provide the fallback.

Evaluation remains mixed. Phase 05C's six blinded imported cases scored 0/6. A later five-case isolated agent-generated blinded cohort scored 5/5 outcomes and 3/3 exact RCAs, but only 1/3 semantically correct actionable recommendations. Subsequent revealed-case repairs are development regressions. External human teammate evaluation remains unexecuted. Fourteen independent slots are exhausted.

The earlier deployment checkpoint used five Gemini operations, including two successful lookups and three failed generations. A subsequent successful probe and fresh hosted public/native investigations establish genuine execution within the remaining guarded allowance. The public case has a genuine grounded recommendation, conditional assessment and immutable package. The fresh native recommendation abstains after two provider HTTP 503 responses. Gemini availability remains intermittent and native automatic dispatch stays paused to retain judge headroom. Historical replay and deterministic tests receive zero new genuine or independent credit. The reliability sprint has a separate usage declaration.

Supporting records are docs/LEVEL2_EVALUATION.md, docs/LEVEL2_USAGE.md, docs/LEVEL2_FINAL_DEPLOYMENT_REPORT.md and docs/FINAL_RELIABILITY_SPRINT_REPORT.md. Public packages, original traces and the existing recording are indexed at submission/level2/README.md.
