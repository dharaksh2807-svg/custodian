# Level 2 Phase 03 approval packages and human review

## Release disposition

25 December 2026 IST. Owner authorization is recorded additively in `AGENTS.md`.
Starting commit is `94c4471267372df2be0b182e8d49d5d58f907a1d`. Its exact-commit
CI 51785630471 was rechecked as successful. Ending commit and exact-commit CI are
provided in the release handover.

This phase implements immutable engineering approval packages and authenticated,
append-only review decisions. The genuine retained case has an actual persisted
package and three explicitly simulated authenticated decisions. Engineering readiness
stays conditional. Its effective review status is `test_decision_only`.

## Implementation

- `remediation/approval_contracts.py` defines `approval-package-1`,
  `approval-decision-1` and `approval-export-1`, with source digests, policy versions,
  actor assurance, conditions, lineage and manual follow-up handoffs.
- `remediation/approval.py` assembles decision-oriented summaries and review conditions
  from the original verified RCA, recommendation and assessment. It retains separate
  observed populations, conditional improvement, risks, alternatives, validation and
  rollback, together with causal evidence and historical provider usage. Markdown
  presents count tables, metric comparisons, prioritized conditions, validation steps
  and decision history. Untrusted text is escaped. Code spans preserve exact reference
  and acknowledgment identifiers.
- `db/approvals.py` checks the complete recommendation/assessment/context binding and
  package digest. Natural idempotency is scoped to assessment and package policy.
  Versions form a linear investigation/principal series. Supersession requires the
  expected previous package and rejects older source assessments. Currentness compares
  recorded recommendations, assessments, native verification/capture or imported input
  and result integrity. It describes recorded evidence, with live deployment state
  retained as an unresolved prerequisite.
- Decision writes serialize under the existing metadata lock. They bind the exact
  package digest, authenticated actor, database-server timestamp, rationale, acknowledged
  conditions and previous decision identity/digest. Idempotency keys support exact
  retries. Concurrent submissions against one head produce one accepted record and a
  conflict. Reconsideration requires an explicit prior decision and reason.
- Endorsement requires all published condition acknowledgments. Acknowledgment means
  understood, with resolution still pending. Conditional readiness persists. Healthy,
  inconclusive and abstained/unsupported states retain their non-remediation package
  outcomes and reject remediation endorsement. Follow-up requests preserve selected
  unresolved questions and additional reviewer questions in a source-bound manual handoff.
- Native decisions require the existing operator credential, including local/test mode.
  Empty credentials are rejected. Operator identity is accurately shared. Imported
  decisions require the owning unexpired judge session. Caller-supplied actor/time/status
  fields are rejected. Existing authentication has shared capabilities and sessions,
  with individual-engineer assurance explicitly false. Authenticated test records have
  a distinct effective status and cannot establish runtime review completion.
- Migration 017 adds only `app.approval_packages` and `app.approval_decisions`, with
  append-only runtime grants, unique lineage constraints and metadata storage admission
  using existing pending-job reserves. The actual local upgrade advanced Custodian
  from 16 to 17 migrations while preserving previous checksums and credentials.

All package and decision contracts retain `not_applied`. The implementation uses
metadata reads and inserts. Source reader access, provider dispatch and remediation
execution are absent from the workflow. The PAUSED continuation and three protected
demonstration reserves were preserved.

## Interfaces

The native base is `/api/v1/investigations/{investigation_id}/approval-packages`.
The imported base adds `/judge` after `/api/v1` and requires its owning session.

| Method and suffix | Interface |
|---|---|
| POST base | Create using recommendation ID, assessment ID and required nullable `expected_previous_package_id` |
| GET base | Immutable package version identities and digests |
| GET `/{package_id}` | Bound immutable package |
| GET `/{package_id}/review` | Currentness, latest decision and effective review status |
| POST `/{package_id}/decisions` | Authenticated approve, reject or request_investigation |
| GET `/{package_id}/decisions` | Verified append-only history |
| GET `/{package_id}/export.json` | Package, digest, review snapshot and decision history |
| GET `/{package_id}/export.md` | Engineer-readable export of the same material |

Decision submission requires `idempotency_key`, `package_sha256`, `decision`, `rationale`
and nullable `previous_decision_id`. Reconsideration adds `reconsideration_reason`.
Approvals acknowledge every published `condition_id`. Investigation requests select
`question_ids` or supply `additional_questions`. Same-origin checks, scoped authorization,
redaction and `Cache-Control: no-store` apply. Creation/retrieval/export headers expose
`X-Package-SHA256`. Exports use attachment filenames and Markdown has `nosniff`.

## Genuine-case qualification

The normal native POST/GET and decision interfaces were exercised through a local
FastAPI TestClient against the actual metadata database. The source DSN was absent
and provider dispatch disabled. An ephemeral operator credential authenticated an
explicit test principal in the test-configured app. The package uses the retained
genuine material, while every recorded decision is a simulated workflow exercise.

| Record | Identity |
|---|---|
| Package revision | `3d35bc62-ac12-432e-b410-ab2f785dc04b`, revision 1 |
| Package SHA-256 | `b1ffff4a76aceaff9cf53a1240c7c73342b627145e72a4b71c8c6e0e074ac88d` |
| Investigation | `8e91a12e-0989-4966-a939-47800d20dad2` |
| Selected verification | `d9ec3da9-3c30-415b-8fd9-82d35872a738` |
| Recommendation | `93bbdba3-8778-437e-aba4-07f0634d6892` |
| Assessment | `6e7f862e-36ae-4399-927d-772d9ff324b1` |
| Simulated conditional endorsement | `b108a947-ff3d-47f3-8ff1-fbb45c612d04` |
| Simulated reconsideration/rejection | `d4412d23-6894-476e-a8d1-f0c50db7024d` |
| Simulated further-investigation request | `0eedc983-87da-48ad-aa2f-f212530c9943` |

Creation, repeated creation, retrieval, decision submission/retries, history, versions
and both exports returned HTTP 200. The three decisions share an explicit hash-linked
lineage. The final manual handoff contains ten source-bound questions. All actors are
`shared_operator`, `authenticated_test`, with individual-engineer assurance false.

The package communicates two separate 90-to-60 populations with a 30-record shortfall
and 66.67% output/input ratio per affected population, plus the separate 90/90 comparison.
Metric deviation is approximately −33.33 percentage points. Recovery of 30 outputs is
conditional on eligibility, causal sufficiency, retained source and safe idempotent
reconciliation. Business policy, complete SQL/source, current state and recoverable
rollback artifacts remain unresolved. Historical zero quality violations leave future
quality unverified. Re-injection retains duplication, validation and ordering hazards.
The original terminal state and the selected verified diagnosis remain separately visible.

Historical attribution includes three live RCA ledger operations with recorded model
`gemini-helium` and missing provider identifiers, plus two live recommendation operations
explicitly attributed to Groq `openai/gpt-oss-120b`. Missing historical provider identifiers
stay unknown. Package generation and decision qualification used **zero new external AI
operations**. Actual provider requests remained 209 before and after, with zero
protected-demo requests in both snapshots. The recommendation, assessment, source job
and selected verification were checked for exact preservation.

- [JSON export](evidence/level2-phase03-native-package.json)
- [Engineer Markdown export](evidence/level2-phase03-native-package.md)
- [Authenticated simulated-decision evidence](evidence/level2-phase03-decision-workflow.json)

## Measured verification and limits

| Gate | Measured result |
|---|---|
| Ruff and mypy | PASS, 80 source files type checked |
| Backend unit/security | 573 passed, including ten focused package tests |
| Focused PostgreSQL 18 and role checks | 8 passed, 270 deselected, 13.64 seconds |
| Frontend Vitest | 19 passed across five files |
| Typecheck, build, OpenAPI and secret scan | PASS |
| Playwright | 2 passed, 2 environment-dependent tests skipped |
| Exact-commit release CI | Reported in final release handover |

The eight PostgreSQL cases cover four new workflow paths, three related assessment
regressions and fresh/repeated migration. They exercise native/imported scope,
authenticated simulated decisions, effective runtime-status behavior in an isolated
fixture, concurrent heads, explicit reconsideration, supersession, backward-version
rejection, independent new-package review, exports, expiry, credential/actor spoofing,
immutable privileges, tamper detection, storage pressure and non-dispatch boundaries.
A fast-test expiry fixture in the related assessment suite was corrected by backdating
its fixture creation time before expiry, preserving the database TTL constraint.

The browser skips require retained-investigation and portable-report environment inputs.
Existing Starlette/httpx and HTTP 422 deprecation warnings remain in the measured logs.
Additional cases use deterministic fixtures and scripted providers. Genuine imported
review qualification and independent human evaluation remain open. Individual engineer
identity is unavailable under the current shared-capability/session authentication.

Phase 04 dashboard integration can consume these backend interfaces after its separate
owner authorization. This release completes the Phase 03 backend scope and preserves
the genuine intervention's unresolved engineering prerequisites.
