# Phase 05 Evidence Verification Implementation Plan

> **For agentic workers**. Use the executing-plans skill sequentially. The owner requires one editing session on `main`. Follow the explicit G04 gate before dependent work.

**Goal**. Independently verify material observations and causal support before producing a host-owned diagnosis and deterministic heuristic confidence.

**Architecture**. Load an immutable canonical evidence snapshot using existing metadata authority. Validate provenance, interpret only allowlisted structured predicates, assess each candidate and its rivals, then produce a versioned host report. Model prose remains a proposed explanation. The offline confidence component receives host-qualified assessments and has no evidence, model, database or API authority.

**Tech stack**. Python 3.12, existing Pydantic v2 contracts, psycopg 3, Pytest and repository tooling after integration. The isolated scoring component uses the standard library and unittest.

**Specification**. `docs/PHASE_00_MASTER_TECHNICAL_BLUEPRINT.md`, especially F2, G5, H1–H2, J, K, L and O Phase 05, together with the owner's Phase 05 request supplied on 20 December 2026 UTC.

## Global constraints

- All work happens on `main`. No branches, PRs or parallel editing agents.
- Preserve Phase 04 working changes and its scheduled continuation.
- Dependent Phase 05 integration and release remain gated on verified G04 PASS.
- No Gemini calls, credential inspection, billing, deployment or source-system writes.
- Keep historical evidence, cutoff, attempts, provider accounting and demonstration reserves immutable.
- No runtime ground-truth labels, arbitrary SQL, command execution or network-fetch tools.
- Phase 06, replay and Level 2 remain outside this authorization.
- Present the exact staged set and verification before release. Incomplete phases cannot be committed or tagged.

## Starting state and isolation

`main` is at `27273261596d687469738b02bd4233b45e162ea8`. The index is empty. There are 44 existing changed/untracked status entries belonging to Phase 04. G04 is PARTIAL, T02 is accepted by source review, and T01 is unaccepted. No `phase-04-pass` tag exists locally. The authorized continuation is recorded for 21 December 2026 at 13:45 IST.

Before editing, capture the SHA-256 of every existing tracked/unignored file, HEAD and index under ignored `.local/phase05-review/start.json`. Compare these after testing. Changes in that baseline require stopping and reconciling ownership.

The independent deliverable lives in `offline/phase05/`. Docker copies only `backend/custodian`, `backend/logiflow`, migrations and compiled frontend into the runtime. Backend setuptools discovery is restricted to `custodian*` and `logiflow*` under `backend/`. Existing pytest paths and runtime imports exclude the offline directory. Its tests run explicitly and require no installation or environment configuration. This isolates scoring work while the canonical-evidence adapter and final acceptance remain dependent on G04.

## Review focus

- A model can attach a correct metric to an incorrect causal claim. Typed observation verification and mechanism qualification are separate gates in Tasks 2–3.
- A repeated query can acquire a new evidence UUID. Independence follows canonical source predicates, records and windows, exercised in Tasks 1–3.
- A negative observation can disappear through truncation. Absence needs complete coverage and a matched aggregate in Tasks 2–3.
- A future graph edge can appear valid in the current graph. Dependency validity is evaluated at the observed effect in Tasks 2–3.
- An interrupted or historical investigation can lack the current draft fields. Historical drafts remain unchanged and explicitly unverified in Tasks 4–5.

## Task 1. Isolated scoring policy and testable acceptance gates

**Files**. Create `offline/phase05/confidence.py`, `offline/phase05/test_confidence.py` and `offline/phase05/README.md`.

**Interfaces**. `score_candidate(assessment, policy) -> CandidateScore` and `select_candidate(assessments, policy) -> Selection`. Input is a frozen host assessment. Output is a scoring decision, with policy version and digest, breakdown, missing categories, caps and blocking gates. This function cannot establish whether an observation or cause is true.

- [x] Write failing unittest cases for exact H2 contributions, caps, deduplicated source groups and contradictions, missing categories, vetoes, ranking, malformed host input and policy versioning.
- [x] Run `backend/.venv/bin/python -m unittest discover -s offline/phase05 -v` and record the failure before implementation.
- [x] Implement the exact default H2 formula and mandatory gates. Require symptom, mechanism, time, dependency, affected output, qualified essential claims, negative-control assessment and an independently checked alternative. Ranking needs a margin of at least 15 over every plausible rival.
- [x] Test monotonicity over all combinations of required indicators, loss of independence, additional missing coverage and contradictions. Reordering and repetition cannot increase the score.
- [x] Run offline tests, Ruff, strict mypy and a bounded local microbenchmark. Record measured results in the acceptance report. Defer commit until G05 release.

## Task 2. Canonical evidence snapshot and integrity checks, after G04

**Files**. Create `backend/custodian/evidence/ledger.py`, `backend/tests/unit/test_evidence_integrity.py` and `backend/tests/integration/test_phase05_evidence.py`.

**Interfaces**. `load_snapshot(investigation_id, connection) -> EvidenceSnapshot` loads job scope, all captures and their tool calls in one consistent metadata read. `validate_capture(capture, tool_call, scope) -> IntegrityResult` returns typed issues and eligibility. No tool calls or source writes occur.

- [ ] Add tests from matrix I below against real metadata roles and deterministic fixtures.
- [ ] Verify same investigation and source run across job, evidence, source references and tool call. Require the original cutoff everywhere, allowed component/window scope and registered query-template provenance.
- [ ] Recompute the original hash with the existing `canonical` serialization and compare both evidence and tool-call response digests. Compare `record_refs` to captured envelope references. Preserve original JSON and historical serializer version. Hashes establish captured-content integrity only.
- [ ] Validate facts against source references, actual record IDs or reproducible aggregate predicates. Validate embedded times and components, query filter restrictions, numeric finiteness, row counts, completeness and error state. Retrieval time may follow cutoff. Observations and snapshot `as_of` cannot.
- [ ] Reject citations to failed/empty/unavailable captures. Partial captures can support observed returned values within scope, but cannot establish absence or exhaustive counts. Unknown provenance or historical ambiguity remains unverified.
- [ ] Deduplicate by underlying record IDs or aggregate predicate/window/grain. Flag incompatible values for the same canonical observation. Load uncited observations too, so omitted contradictions remain visible.
- [ ] Run unit and disposable PostgreSQL integrity tests, with query-count and volume measurements. Defer commit until release.

## Task 3. Typed observations, causal support and alternatives, after G04

**Files**. Create `backend/custodian/evidence/validator.py`, `backend/custodian/evidence/confidence.py`, `backend/tests/unit/test_claim_verification.py` and `backend/tests/unit/test_causal_verification.py`. Move the reviewed offline scoring policy into the runtime only at this step, with parity tests.

**Interfaces**. `verify_claim(claim, snapshot) -> ClaimVerification` emits verified, contradicted, unverified or invalid. `assess_candidate(candidate, observations, scope) -> CandidateAssessment` creates the host-only input to the scorer. `verify_draft(draft, snapshot, policy) -> VerificationResult` evaluates every material claim and rival.

- [ ] Write positive and negative tests from matrices C, A and S before each predicate implementation.
- [ ] Reuse `Draft`, `Claim`, `ToolResponse` and the discriminated fact contracts. Treat the model's kind, status, relation, text, confidence and causal edges as untrusted proposals.
- [ ] Implement metric comparisons with exact metric ID, unit, window, denominator/grain and configured comparator. Compare expected numerator and denominator separately before ratios. Baseline comparisons require complete preceding windows and the detector's recorded baseline policy.
- [ ] Implement count equality/delta/ratio over allowlisted structured fields and matched aggregation grains. Check expected operand values and arithmetic, not just the resulting ratio. Zero/unknown denominators remain unverified. Never compare shipment counts with event counts.
- [ ] Implement exact error/rule codes, counts, run status, artifact ID/hash/time and allowlisted sample fields. Text in logs and diffs remains untrusted. A version change alone establishes a change, not a failure mechanism.
- [ ] Implement `precedes` only with two identified observations and comparable UTC times. The current `ClaimObject` has one record ID and free-form field/value slots. If a relationship cannot be expressed unambiguously, mark it unverified or introduce a tested additive draft schema version after G04. Do not infer the missing operand from prose.
- [ ] Check actual directed dependency paths at effect time, bounded to three hops. Invalid required edges veto diagnosis. Causal ordering and dependency are necessary conditions. Require a discriminating mechanism observation, affected output, symptom and relevant negative controls separately.
- [ ] Use a reviewed generic mechanism-to-fact requirement registry with no incident IDs or scenario labels. Unsupported mechanisms remain unverified. Render verified observation sentences from the host predicates. Explanations remain explicitly inferred.
- [ ] Evaluate all rivals independently as supported, contradicted, insufficient evidence or not evaluated. A rejected typed claim does not by itself refute the entire hypothesis. Absence can discriminate only with complete matching coverage. Preserve material contradictions, ambiguity and near ties.
- [ ] Build the host assessment from verified facts with source identity deduplication, then run scoring. Test an incorrect diagnosis with legitimate citations and a correctly stated mechanism with insufficient evidence. Both must abstain.

## Task 4. Versioned result, immutable persistence and API, after G04

**Files**. Create `backend/custodian/evidence/report.py`, a new sequential metadata migration after the then-current final migration, and `backend/tests/integration/test_phase05.py`. Modify `backend/custodian/db/metadata.py`, `backend/custodian/agent/loop.py`, `backend/custodian/api/routes.py` and relevant schemas only after G04 PASS. Update `docs/API_CONTRACTS.md` and `docs/openapi_v1.json` through the existing exporter.

**Interfaces**. A host-owned `VerificationResult` carries schema/policy version and digest, snapshot digest, investigation/cutoff, proposed cause, outcome, claim decisions, evidence references, rivals, missing categories, score breakdown, limitations and verification timestamp. Existing `DiagnosisReport` remains the v1 projection. Unsupported outcomes have null root cause. Model drafts retain their own immutable identity.

- [ ] Test bypass, restart, concurrency, failure halfway through verification and historical compatibility before lifecycle changes.
- [ ] Add an append-only verification-result table and same-investigation constraints. Bind verified output to canonical snapshot and full policy configuration. Preserve historical drafts and results. Reverification appends a new policy-qualified record.
- [ ] Persist verification and terminal projection atomically. Ordinary API paths cannot submit assessments, set confidence, mark a draft verified or skip verification. Failed verification produces explicit inconclusive or technical failure. Keep evidence and prior attempts immutable.
- [ ] Keep old records unverified unless a separate explicit verification record exists. An additive verification detail endpoint can expose not-evaluated rivals while the frozen v1 projection uses insufficient with an explicit reason. Test old clients and every ordinary report/export route.
- [ ] Bound verifier work to the existing deadline. Check remaining time before dispatch and during bounded evaluation. No additional model requests, investigation limit increases or source privileges.

## Task 5. Acceptance, regression, staged review and release, after G04

**Files**. Complete `docs/PHASE_05_ACCEPTANCE_REPORT.md`, add Phase 05 integration/security regression tests, and update only necessary phase documentation after the prerequisite is verified.

- [ ] Verify G04 report, accepted genuine T01/T02 records, exact release commit, CI and annotated `phase-04-pass` tag. An elapsed reset time alone does not satisfy the gate.
- [ ] Read retained genuine T01/T02 evidence through the canonical adapter, assess both without another Gemini call, and record every unsupported claim. Abstention on retained evidence is an honest result that may require additional evidence before acceptance.
- [ ] Run generic incident, healthy, ambiguous and independently established held-out cases. Keep truth outside runtime and distinguish fixture, retained-live and newly-live results. New provider calls require separate authorization.
- [ ] Measure verifier latency, per-job metadata query count, bytes/records processed, memory and deadline behavior. Include malformed and maximum-size inputs and metadata outage. Separate microbenchmarks from end-to-end measurements.
- [ ] Run `make check`, `make test-postgres` and `make test-e2e` sequentially against the completed integration. Review source-role denial, before/after source checksum, OpenAPI drift and secret scanning. Resolve critical/high defects.
- [ ] Present the exact staged paths and complete measured gate results. Commit and push only the completed reviewed Phase 05 set on `main`, verify exact-commit CI, then create the annotated `phase-05-pass` tag. Phase 06 needs separate authorization.

## Deterministic test matrix

| Matrix | Cases and required assertions | Owning task |
|---|---|---|
| I, integrity | Missing UUID, foreign investigation/tool call/run, altered cutoff, embedded future timestamp, component mismatch, out-of-window row, bad template/view, altered facts/hash/source refs, duplicate and conflicting source records, empty/error/truncated capture | 2 |
| C, observations | Correct and incorrect numeric operands, wrong denominator/grain, zero denominator, unsupported prose numbers, baseline leakage, exact run status/error/rule/version/sample, reversed/equal/unknown times, historical edge validity and reverse paths | 3 |
| A, causality | Correct fully supported cause, correct incomplete cause, wrong cause with real citations, change-only correlation, disconnected component, unobserved impact, negative-control gap, uncited contradictory observation, two plausible rivals, rejected alternatives without discriminating evidence | 3 |
| S, scoring | Exact formula, score bands/threshold/margin boundaries, deduplicated groups/contradictions, missing categories, essential-claim and integrity vetoes despite high raw score, monotonic penalties, order/repetition invariance, policy reproducibility | 1 and 3 |
| F, failure and health | Malformed/adversarial model JSON, secret-bearing text, unsupported predicate, unavailable evidence, provider/metadata failure, healthy corroboration versus missing data, false alarm with measured health, inconclusive ambiguous case | 3–4 |
| R, lifecycle | Draft/final distinction, API/export bypass, historical schema compatibility, replayed verification, immutable evidence/results, repeated/concurrent completion, deadline exhaustion, atomic persistence rollback, existing backend/PostgreSQL/frontend/Playwright regressions | 4–5 |

Fixtures use generic components, varied UUIDs, times and counts. Expected results come from independently computed structured observations. T01/T02 identifiers never select rules. No held-out key enters model context.

## Execution record

Ruling. The owner explicitly authorized proceeding with safely isolated offline work, so implementation proceeds sequentially after this plan without a new approval checkpoint. Main-only and single-session rules override the skill's branch/delegation defaults.

Ruling. Task 1 is the bounded independent implementation in this session. Tasks 2–5 are dependent on canonical lifecycle contracts and G04 acceptance. Completing the numerical component cannot qualify a diagnosis or complete G05. The acceptance report records the remaining work explicitly.

Task 1 verification. 39 offline tests, Ruff and strict mypy pass. Existing regression passes 141 unit/security tests, 169 disposable PostgreSQL tests, four frontend tests and one Playwright test. The report records measured scoring latency and allocation, the preserved starting state and the simulator-health prerequisite finding. No Phase 05 release gate is inferred from these component results.
