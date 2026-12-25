# Level 2 Phase 02 engineering assessment

## Disposition

25 December 2026 IST. The owner's additive authorization in `AGENTS.md` covers
project Phase 13 implementation, metadata migration, local qualification and a
validated main-only release. Starting SHA is
`77730ed4965093ed61ba6d6533766860c4b35a82`. Its exact-commit CI 51778608273 was
rechecked as successful. Ending SHA and exact-commit CI are reported in the release
handover.

This phase implements deterministic engineering assessment of immutable remediation
recommendations. The retained genuine recommendation receives an actual persisted
assessment. Its disposition is **conditional**. It needs business-policy, complete-source,
current-state, event-eligibility and recovery evidence before a responsible engineer
can resolve the proposed intervention's prerequisites.

## Implementation and interfaces

- `remediation/assessment_contracts.py` defines `remediation-assessment-1`. Findings
  distinguish observed facts, host calculations, evidence-supported conclusions,
  model proposals, unverified assumptions, missing evidence and conditional advice.
  All results carry `not_applied`.
- `remediation/assessment_impact.py` calculates per-population counts, output/input
  ratios and matched-comparison metric deviations. Native arithmetic uses accepted
  inputs and distinct emitted events. A downstream count can have shipment grain and
  cannot silently substitute for emitted events. Captured filtered/unemitted counts
  bound the native conditional recovery scenario. Previously emitted or duplicate
  inputs do not become recovery estimates. Populations are never summed.
- Dated graph traversal begins at the proposed component, uses captured validity at
  explicit observation boundaries and returns a path with evidence references.
  Historical reachability establishes potential change reach only. Missing topology
  and the current dependency state remain limitations.
- `remediation/assessment.py` assesses applicable risk dimensions, measurable
  comparisons and checks, rollback artifacts, alternatives and readiness. Risks have
  unknown severity and likelihood. Incident severity and RCA confidence stay separate.
  Source fragments, model predictions and complete captured preimages retain distinct
  meanings. Re-injection and missing-data tolerance receive separate trade-offs.
- `db/assessments.py` loads the exact authorized recommendation and its original
  context, validates identity and digests, and persists atomically under the shared
  metadata admission lock. One result per recommendation/policy makes retries and
  concurrent requests idempotent. New policy versions preserve prior results.
  Retrieval rechecks recommendation, investigation, verification, source, context,
  policy and assessment bindings. Imported access requires the owning unexpired
  session. Native access retains the operator boundary.
- Migration 016 adds only `app.remediation_assessments` in Custodian metadata.
  Runtime grants allow SELECT and INSERT. Assessment storage participates in the
  existing capture guard, including pending-job reserves. The local offline metadata
  upgrade advanced 15 to 16 migrations and preserved every previous checksum.
- POST `/api/v1/investigations/{investigation_id}/recommendations/{recommendation_id}/assessments`
  generates or returns the current-policy assessment without a request body.
  GET appends `/{assessment_id}`. The owning-session equivalents add `/judge` after
  `/api/v1`. Both preserve same-origin checks and `Cache-Control: no-store`.

The source reader and provider dispatch paths are unnecessary for assessment generation.
The engine consumes the pinned context rather than regenerating RCA or recommendation.

## Actual assessment of the retained genuine case

The result is exported in
[evidence/level2-phase02-native-assessment.json](evidence/level2-phase02-native-assessment.json).
The corresponding original context is exported in
[evidence/level2-phase02-native-context.json](evidence/level2-phase02-native-context.json)
for reproducible offline replay. The original Phase 01 recommendation file is unchanged.

| Identity | Value |
|---|---|
| Assessment | `6e7f862e-36ae-4399-927d-772d9ff324b1` |
| Assessment digest | `fc6b50d018598d865b58eed755f853ec8fa035c43cfa8ea3e25c380c1663bc39` |
| Assessment policy | `engineering-assessment-1` |
| Recommendation | `93bbdba3-8778-437e-aba4-07f0634d6892` |
| Recommendation digest | `feef3b57dfe0e95e1080665833dd0020b115a212428909d1b7fe939878a581e0` |
| Investigation | `8e91a12e-0989-4966-a939-47800d20dad2` |
| Selected verification | `d9ec3da9-3c30-415b-8fd9-82d35872a738` |

The host derives 90 accepted inputs and 60 distinct emitted outputs in each of two
separate affected runs. Each has an observed gap of 30 and an output/input ratio of
66.67%. The separate balanced comparison is 90/90, or 100%. Captured completeness
observations agree. Their deviation from the matched comparison is approximately
−33.33 percentage points. These populations remain separate, including their run
identities. Some count records omit their component/window bindings. The assessment
preserves that limitation and uses the independently captured metric windows explicitly
in the comparison steps.

The exclusion predicate is retained as an observed change fragment in
`normalize_transform`. The captured dated dependency establishes potential reach to
`tracking_mart` at the recorded boundaries. It does not establish the complete current
topology or actual impact on every consumer.

The assessment separately qualifies the model's advice.

- Thirty additional outputs per affected population is a conditional scenario.
  Recovery requires business eligibility, causal sufficiency, retained source,
  event-level reconciliation and safe idempotent replay. Future recovery is unverified.
- Delivered-record business policy, the complete SQL query and the exact editable
  source file are unavailable. Relaxing the filter can admit invalid or duplicate
  records and change consumer expectations.
- The completeness comparison of 1.0 is a conditional validation target. The plan
  specifies current and baseline values, matched windows, prerequisites and failure
  conditions. Every future validation has `not_executed` status.
- Zero captured contract, sequence and duplicate violations covers only those
  retained rules and populations. Newly admitted records need their own checks.
- Previous artifact `4355f3f7-8f9c-5e87-8113-3b811e9738a7` is referenced, with no captured
  prior digest or recoverable contents. Rollback is
  `referenced_recoverability_unverified`. Restoration requires separately established
  source, backup/data-reconciliation prerequisites and a reviewed procedure.
  Reapplying a filter cannot undo already emitted data or restore missing records.
- Downstream re-injection can duplicate events, bypass validation and introduce
  ordering and consistency hazards. Tolerating missing records may preserve consumer
  operation while leaving incomplete or biased data. Both require further review.

Qualification used the normal native POST and GET implementation through FastAPI's
local TestClient against the actual metadata store, with provider dispatch disabled
and the source DSN absent. POST, repeated POST and GET all returned HTTP 200 with the
same immutable result. Recommendation contents, source job row and selected verification
were unchanged. Provider request counts remained 209 before and after, with zero
protected-demo requests in both snapshots. Phase 02 used **zero external provider
operations**. The original continuation and all three demo reserves were preserved.

## Measured verification

Local execution used Node.js 22.23.2, Python 3.12.14 and PostgreSQL 18.7.

| Gate | Result |
|---|---|
| Ruff | PASS |
| mypy | PASS, 76 source files |
| Backend unit/security | 563 passed |
| New focused deterministic assessment coverage | 26 passed, included above |
| Frontend Vitest | 19 passed across five files |
| Frontend typecheck/build | PASS |
| OpenAPI drift and secret scan | PASS |
| Focused actual PostgreSQL assessment paths | 3 passed |
| Full PostgreSQL 18 and role gate | 274 passed in 698.21 seconds |
| Playwright | 2 passed, 2 skipped |
| Exact-commit release CI | Reported in final release handover |

The two browser skips require retained-investigation and portable-report environment
inputs. The enabled tests cover foundation connectivity and judge workspace modes.
The established suite reports Starlette deprecations for the FastAPI/httpx TestClient
and the HTTP 422 constant. These warnings are retained in the measured test logs.

The deterministic cases cover zero denominators, excess output, conflicting operands,
duplicate captures, stage/population boundaries, expired dependencies, hostile model
claims, provenance substitution, missing source and rollback artifacts, captured
preimages, healthy/inconclusive/provider-failed states and configuration/schema/
permissions/infrastructure interventions. PostgreSQL cases exercise both API namespaces,
session expiry, wrong recommendation/investigation identities, concurrent idempotency,
policy-version retention, storage backpressure, digest tampering, append-only permissions,
provider non-dispatch and source-system read-only boundaries.

## Limits and next gate

The retained recommendation is the sole genuine recommendation qualification in this
phase. Additional cases use deterministic fixtures and scripted providers in the isolated
PostgreSQL environment. They establish implementation behavior without establishing
class-wide genuine remediation efficacy or independent human evaluation.

The policy conservatively retains actionable proposals as conditional while business
eligibility and current state remain unconfirmed. Artifact capture establishes a
preimage's identity, while restoration safety and deployability require separate review.
Historical count records with incomplete stage/window metadata retain explicit scope
limitations. Business losses, customer counts, SLA, cost and recovery duration remain
unestablished.

The backend assessment contract and generation/retrieval paths are available for the
separately authorized Phase 03 approval-package work. Human decisions, approval workflow,
frontend assessment UI and production deployment require their own authorized scope.
