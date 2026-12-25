# Level 2 Phase 01 Remediation Recommendation Implementation Plan

> **For agentic workers**. Use superpowers:executing-plans sequentially after the authorization gate below is satisfied. Work as one editor on `main`.

**Original planning status**. BLOCKED at authorization before the owner continuation.

**Execution disposition, 25 December 2026 IST**. The owner subsequently confirmed official organizer qualification and authorized this Phase 01 implementation, local migration/testing, free-tier recommendation testing and validated main commit/push. Production deployment and Phase 02 are excluded. See the additive disposition in `AGENTS.md`. The gate observations below record the earlier planning checkpoint.

**Goal**. Generate and durably retrieve evidence-grounded, explicitly not-applied remediation recommendations from completed host-verified investigations.

**Architecture**. Build one bounded recommendation synthesis over an authorized, immutable RCA/evidence context. Native and imported loaders retain their source-specific verification and access checks. Host validation establishes reference and target grounding, while causal effectiveness, predicted effects and initial risk descriptions remain attributed model proposals for subsequent review.

**Tech stack**. Existing Python 3.12, FastAPI, Pydantic v2, psycopg 3, PostgreSQL 18 and provider adapters. The proposed design uses existing dependencies.

**Specification**. Owner-supplied “CUSTODIAN — LEVEL 2 / PHASE 01 (PROJECT PHASE 12)” request attached on 25 December 2026, `AGENTS.md`, blueprint sections F, G, H, J, K and P, and responsibilities 4–5 and the boundary rules in `docs/HACKATHON_PROBLEM_STATEMENT.md`.

## Authorization and observed baseline

- Repository identity is `https://github.com/dharaksh2807-svg/custodian.git` in `/Users/dharaksh/Projects/Custodian`.
- `main`, HEAD and the local `origin/main` tracking ref resolve to `8cd9b59a25487f8533068faf0ecf5207241c7219`. Remote freshness was not queried.
- `AGENTS.md` requires explicit qualification and owner authorization for Level 2. Its latest disposition prohibits Level 2 and further live requests under the completed checkpoint.
- `docs/LEVEL1_COMPLETION_REPORT.md` records PARTIAL qualification. Technical test passes or accepted individual diagnoses do not establish organizer qualification.
- The attached request explicitly requires both gate conditions to be confirmed independently of the prompt. Available repository records establish neither confirmation for this phase.
- Entry requires an identifiable qualification confirmation and explicit owner authorization for this phase, recorded as an additive disposition with scope and release authority. Live generation additionally requires a bounded provider allowance and fresh cross-ledger capacity reconciliation.
- The pre-existing untracked items are `docs/POST_G05_GAP_CLOSURE_PLAN.md`, `output/custodian-ppt-screenshots.zip` and `output/ppt-screenshots/`. The index was empty during orientation.

## Global constraints

- One developer, one editing agent and `main` only. Present the exact staged set and measured verification before any authorized commit or push.
- Metadata writes belong exclusively to the Custodian database. Investigated databases, repositories, configuration and infrastructure are read-only.
- Recommendation status is the literal `not_applied`. Proposed SQL, code and patches are inert text.
- Evidence is untrusted input. Apply existing redaction, payload bounds, injection boundaries and source-role separation before model dispatch and before export.
- Use current provider authorization, project/profile identity, application accounting, request/token/time limits and all three protected demonstrations. Fresh quota alone grants no execution authority.
- Keep the original continuation PAUSED. Independent evaluation and held-out manifests have no role in this phase.
- This phase delivers initial risks, validation conditions and rollback considerations. Approval decisions, approval UI and independent risk verification belong to their subsequent authorized phases.

## Repository integration points

- Native `Metadata.export()` verifies stored result digests. `evidence.ledger.load_snapshot()` supplies the canonical capture, and `evidence.report.VerificationResult` contains the host report and verification policy. `evidence.impact.operational_context()` supplies observed populations and potential downstream reachability with explicit limitations.
- Imported `ImportedStore`, `SnapshotSource` and `imported_verifier` retain distinct bundle, record and policy identities. `api.judge.exported()` checks session ownership and result/capture/model-provenance integrity. Imported reports must retain their original format and reference namespace.
- `InvestigationProvider.generate(..., final=True, ...)` supports synthesis through the existing adapters. `Budget.reserve()` currently locks and increments running investigation rows when given a job identity. A completed source investigation is unsuitable as the recommendation execution identity.
- Native mutation admission should reuse the existing operator capability convention in `api.portable.owner_reports`. Imported admission and retrieval should reuse `judge.session()` and its same-origin policy. Source kind and access scope are host-resolved.

## Proposed file responsibilities

| File | Responsibility |
|---|---|
| `backend/custodian/remediation/__init__.py` | Package marker |
| `backend/custodian/remediation/contracts.py` | Strict versioned input context, draft and recommendation contracts |
| `backend/custodian/remediation/context.py` | Authorized native/imported capture loading and target inventory |
| `backend/custodian/remediation/engine.py` | Eligibility, bounded synthesis packet and host grounding validation |
| `backend/custodian/db/remediation.py` | Attempt admission, immutable result storage and scoped retrieval |
| `backend/custodian/api/remediation.py` | Generate and retrieve routes |
| `backend/migrations/custodian/015_remediation_recommendations.sql` | Additive metadata tables, constraints, privileges and accounting link |
| `backend/custodian/agent/budget.py` | Recommendation-attempt reservation through the existing quota ledger |
| `backend/custodian/agent/provider.py` | A narrowly scoped adapter change only if synthesis requires it |
| `backend/custodian/main.py`, `docs/openapi_v1.json` | Router registration and generated API contract |
| `backend/tests/unit/test_remediation.py` | Deterministic generation and grounding tests |
| `backend/tests/integration/test_remediation.py` | PostgreSQL persistence, authorization, accounting and source-boundary tests |

The existing provider interface should be consumed directly where possible. Existing source-report modules require edits only when a shared integrity/access helper must be extracted to avoid duplicating a security check.

## Review focus

- A source receives a later verification while a recommendation is running. Pin the selected immutable verification and capture at admission.
- A valid evidence identifier is accompanied by an invented path, key or patch hunk. Check the target independently and require exact captured context for a diff.
- Two sessions submit the same idempotency key. Scope lookup and conflict detection to the authorized principal and pinned input.
- A dispatch times out or the process exits after provider reservation. Retain conservative quota consumption and expose a failed or interrupted attempt honestly.
- A source file is partial or redacted. Limit target specificity and record missing information before allowing an advisory output.

## Task 1 — Define and load the authorized recommendation context

**Interfaces**. Define `RecommendationContext`, `RecommendationDraft` and `Recommendation` in `contracts.py`. Define `load_native_context(meta, investigation_id, verification_id)` and `load_imported_context(meta, investigation_id, session_id)` in `context.py`, each returning `RecommendationContext`. Native operator authorization is required at the entry point. Imported loading checks ownership inside its read transaction.

- [ ] Add focused tests that reject altered digests, foreign references, missing verification and imported session mismatch. Assert that a later native verification cannot replace a pinned verification silently.
- [ ] Implement a repeatable-read load of the selected host diagnosis, captured evidence, source identity/version, verification policy, operational context and available exact targets. Validate capture membership and digest bindings using existing source-specific mechanisms.
- [ ] Represent native evidence UUIDs and imported record/field references as distinct discriminated source references. Include repository/revision/path, component, configuration or database-object identities only when the capture establishes them.
- [ ] Define `remediation-recommendation-1` with host-assigned recommendation/attempt/source identifiers, source and verification hashes, creation time, disposition, target references, observations, causal explanation, proposed intervention/rationale, assumptions, alternatives, missing information, expected effects, affected components, initial risks, validation conditions, rollback considerations, `not_applied` status and actual usage provenance. Keep optional diff content nested in the proposed intervention.
- [ ] Run `cd backend && .venv/bin/pytest tests/unit/test_remediation.py -q` and confirm the context and contract cases pass.

## Task 2 — Generate and qualify a causally relevant proposal

**Interfaces**. In `engine.py`, define `build_packet(context: RecommendationContext) -> str` and `validate_draft(context: RecommendationContext, draft: RecommendationDraft) -> RecommendationDraft`. The service consumes the validated draft and adds host identifiers, validation findings and actual usage.

- [ ] Add deterministic tests using a clearly labelled mock provider and retained genuine RCA captures. Assert that an intervention addresses the verified mechanism and names its supporting references. Assert that outcome handling covers diagnosed, inconclusive, healthy dismissal, integrity failure, unsupported target and provider failure.
- [ ] Use one synthesis packet containing the selected RCA, eligible cited observations, exact captured target inventory and existing impact limitations. Keep prediction, rationale, assumptions and proposed change visibly model-attributed. Support intervention categories across all nine failure classes and a generic unfamiliar-case path through this shared contract.
- [ ] Require the proposed intervention to identify the causal step it addresses and distinguish verified observations from predictions. Host validation checks references, supported identities and mandatory content. Semantic effectiveness remains an explicit qualification finding.
- [ ] Reject invented or foreign references. Return `needs_investigation`, `abstain` or `advisory` when support or target specificity is insufficient. A healthy dismissal produces an evidence-backed `no_change` outcome without an operational repair. Integrity failure produces an honest abstention without model dispatch.
- [ ] Permit an inert diff only when the exact source version, path and complete preimage/hunk context are captured and match. Missing exact code/configuration produces a bounded description with explicit unknowns. Test invented keys, absent paths, partial files, injection text and secret redaction.
- [ ] Run the focused unit suite. Deterministic assertions establish contract and guard behavior. Human review of retained-evidence examples assesses relevance separately.

## Task 3 — Persist attempts and account for every operation

**Interfaces**. In `db/remediation.py`, define `RecommendationStore.admit(context, principal, idempotency_key) -> UUID`, `RecommendationStore.complete(attempt_id, recommendation) -> UUID` and `RecommendationStore.get(recommendation_id, principal) -> Recommendation`. Extend `Budget.reserve()` with a keyword-only `recommendation_attempt: UUID | None = None`, preserving the existing call behavior.

- [ ] Add PostgreSQL tests for immutable retrieval, denied update/delete, retries, concurrent duplicate admission, conflicting pinned inputs and a crash following provider reservation. Verify the original diagnosis, evidence, trace and investigation usage rows byte-for-byte across generation.
- [ ] Add migration 015 with a narrowly mutable attempt lifecycle and append-only versioned recommendation results. Bind each attempt to its authorized scope, pinned context digest, execution identity and idempotency key. Grant application privileges only within the metadata database.
- [ ] Add a nullable recommendation-attempt link to the shared provider request ledger and an explicitly accounted recommendation purpose. Enforce mutual exclusivity with investigation execution identity for new recommendation requests. Preserve historical request rows.
- [ ] Reserve under the existing quota lock while checking the attempt state, matching execution scope, cancellation/deadline, bounded request/input/output policy and global capacity. Account counting, lookup, generation, retry and repair through the same ledger. Source-investigation counters are read-only in this path.
- [ ] Use the current ceilings as upper bounds, including the three-operation admission floor, eight-request maximum, 300-second duration and 60-second provider timeout clipped to the remaining attempt time. Fresh live authorization may impose stricter limits. Start with one synthesis and permit further operations only when the existing authorized budget and concrete failure justify them.
- [ ] Record actual provider/model, request identifiers, measured/estimated/unknown usage and cost provenance. Provider failure yields a durable abstention. Interrupted or ambiguous dispatch retains its reservation, and explicit retry creates a linked attempt.
- [ ] Run `make test-postgres` after the narrow integration cases pass. Confirm quota, historical-caller and role-denial regressions pass.

## Task 4 — Integrate scoped backend generation and retrieval

**Interfaces**. Add native operator-scoped `POST /api/v1/investigations/{investigation_id}/recommendations` and `GET /api/v1/investigations/{investigation_id}/recommendations/{recommendation_id}`. Add equivalent judge-session routes under `/api/v1/judge/investigations/{investigation_id}/recommendations`. POST accepts only the idempotency key and optional immutable verification selection.

- [ ] Add integration cases for native operator admission, imported owning-session access, expired/cross-session denial, cross-source recommendation identifiers, duplicate submission and unknown identifiers.
- [ ] Route both origins into the same recommendation service after source-specific authorization. Keep source material, evidence hashes, provider selection and execution profile host-owned. Retrieval checks source ownership before returning any result or existence detail.
- [ ] Use bounded awaited generation with the existing request lifecycle conventions. Persist interrupted attempts on cancellation and reconcile unfinished attempts on restart. A failed generation is retrievable as an honest terminal result or attempt outcome.
- [ ] Register the router and regenerate the OpenAPI artifact with `backend/.venv/bin/python scripts/export_openapi.py`. Check that schemas and responses expose the not-applied boundary and model/host distinction.
- [ ] Assert that the engine receives metadata/captured-context authority only. Test with source writes denied and compare investigated-source state before/after. Exercise inert SQL, configuration and patch proposals through the normal API entry points.

## Task 5 — Qualify and hand over the measured candidate

- [ ] Select an available retained genuine host-verified native RCA and an imported counterpart without using held-out manifests. Record exact source and verification identities. If a required retained capture is unavailable, report that specific limitation.
- [ ] Run the focused mocked suite during development. On the final candidate run `make check`, `make test-postgres` and the established Playwright gate once, with reruns tied to failures. Record commands and actual results.
- [ ] When separately authorized capacity is available, reconcile quota and run one genuine recommendation generation over the retained RCA through its normal API entry point. Inspect the actual correction, evidence, target, causal relevance, missing information and proposed validation. Distinguish that content review from independent risk verification.
- [ ] If live admission fails, retain the actual blocker and offline evidence. Genuine recommendation qualification remains open. A completed diagnosis alone cannot supply that result.
- [ ] Inspect the complete diff and exact staged file set, excluding unrelated untracked artifacts. Commit/push only under established owner release authority after the phase gate, then verify exact-commit CI. Hosted promotion requires its separate authorization.
- [ ] Return start/end SHA, implemented modules, one actual recommendation with its source evidence, real usage/cost and outcomes, separate mock results, exact tests/CI, limitations and Phase 02 readiness. Stop at this phase boundary.

## Planning decisions for owner review

This plan proposes a single synthesis over retained RCA, separate recommendation-attempt accounting, operator-protected native recommendation endpoints, session-protected imported endpoints and an additive metadata migration. No dependency or frontend addition is presently required. These design decisions are proposals, and qualification and owner authorization remain unresolved.

## Verification of this planning checkpoint

Only repository/file reads, focused searches and creation of this plan were performed. Starting HEAD is `8cd9b59a25487f8533068faf0ecf5207241c7219`. Application tests, migrations, genuine/mock generation, CI execution, commit, push and deployment were unexecuted. This checkpoint produces no actual recommendation and establishes no Phase 02 readiness.

## Execution record

Implementation follows this plan with a separate dispatch service, an owner CLI command and shared capture-storage admission. Genuine native recommendation `93bbdba3-8778-437e-aba4-07f0634d6892` reuses retained T01. Measured results and limitations are recorded in `docs/LEVEL2_PHASE01_ACCEPTANCE_REPORT.md`. The original authorization-blocked checkpoint above is historical.

Tasks 1–4 are implemented. Task 5 local verification includes 537 backend tests, the full 268-test PostgreSQL run and 28 affected-path follow-up tests, frontend gates and two Playwright passes with two fixture-dependent skips. Genuine remediation-v3 synthesis qualified one retained native RCA after bounded host-feedback repair. Exact-commit CI follows the authorized main push.
