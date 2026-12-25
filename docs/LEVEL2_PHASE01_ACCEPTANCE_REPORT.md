# Level 2 Phase 01 recommendation engine

## Disposition

25 December 2026 IST. Official organizer qualification and Phase 01 implementation,
local migration/testing, free-tier generation and validated main release are confirmed
by the owner's additive authorization in `AGENTS.md`. Historical PARTIAL Level 1
technical findings retain their original meaning.

Phase 01 implements recommendation generation and retrieval over host-verified RCA.
The measured genuine case is ready for subsequent independent risk/impact review.
Class-wide efficacy, independent review and genuine imported recommendation generation
remain unqualified. Phase 02 requires its own authorization.

## Implementation

- Strict `remediation-recommendation-1` contracts separate captured observations and
  source provenance from the model's intervention, rationale, predictions and assumptions.
- Native loading binds the selected verification to eligible canonical captures.
  Imported loading checks the owning live session, bundle/result digests, exact captured
  queries and original record references. Their source namespaces remain distinct.
- Bounded synthesis reuses the existing provider adapters. Host checks evidence membership,
  target identities, required content and exact captured preimages for inert replacements.
  Unsupported references fail closed. Healthy and inconclusive outcomes skip generation.
- Migration 015 adds scoped attempts and immutable results in the Custodian metadata
  database. Request reservations share the provider ledger, quota lock and runner lock.
  Source-investigation usage and source-system records are read-only in this path.
- Atomic idempotency, execution-scope checks, eight-request and existing time/token limits,
  three-request live admission and protected demonstrations apply. Interrupted attempts
  preserve consumed reservations. Capture storage shares the existing 32 MiB admission guard.
- Native generation/retrieval requires the existing operator capability remotely.
  Imported routes require the owning same-origin judge session. Outputs are `not_applied`.

The implementation adds a service module to keep pure grounding separate from dispatch
and persistence. The existing CLI gains an owner-usable `recommend` command.

## Genuine retained-RCA recommendation

The actual immutable output is preserved in
[evidence/level2-phase01-native-recommendation.json](evidence/level2-phase01-native-recommendation.json).

| Identity | Value |
|---|---|
| Starting commit | `8cd9b59a25487f8533068faf0ecf5207241c7219` |
| Source investigation | `8e91a12e-0989-4966-a939-47800d20dad2` |
| Selected source verification | `d9ec3da9-3c30-415b-8fd9-82d35872a738` |
| Recommendation | `93bbdba3-8778-437e-aba4-07f0634d6892` |
| Recommendation digest | `feef3b57dfe0e95e1080665833dd0020b115a212428909d1b7fe939878a581e0` |
| Actual provider/model | Groq `openai/gpt-oss-120b` |
| Generation request | `0a2a2d1f-eb58-4013-b648-f904920350ee` |

The recommendation identifies the exclusion of delivered records in
`normalize_transform` and proposes removing or relaxing that exclusion. The captured
change contains `WHERE r.payload->>'status' <> 'delivered'`. Evidence capture
`03bc5220-7660-4dd4-b40c-d0f595ede35e` establishes the change. Count capture
`31ba4e34-e3fa-42d3-bcca-f287b759f8bb` records 90 accepted inputs and 60 downstream
outputs, with 30 filtered/unemitted and a prior 90/90 control. Captured dependency
and metric observations connect this to downstream completeness.

The model proposes checking matched-window output counts and downstream completeness,
and retaining the previous reviewed transformation for rollback. It explicitly lists
an unavailable SQL file path and full query as missing information and emits no patch.
Earlier development outputs included a broad replacement example, an unsupported
placeholder citation and a patch without a complete preimage. Their original records
are retained. The final generic guards reject unsupported code context, preserve a
redacted candidate audit and use the existing bounded retry policy for host feedback.
The selected final attempt rejected its first patch and accepted the repaired description.

The final model's alternatives and predicted completeness improvement remain unverified
advice. They require source/business-policy review. Structural grounding establishes
reference support, not semantic safety or future performance.

The owner CLI produced this output without rerunning Level 1. The normal native GET
interface returned HTTP 200 with the exact persisted JSON and digest.

## Actual external usage

Seven Groq operations were used with the existing default free-tier profile. One model
lookup and one small accounted generation refreshed availability/capacity. Five further
generations exercised recommendations, including two generations in the selected final
attempt. Lookup token usage is unknown. The six generations measured 24,527 tokens in
aggregate, including the 90-token capacity probe.

The final attempt measured 9,615 tokens across two generations. The accepted repair used
4,033 input and 744 output tokens, totaling 4,777, with 79 reasoning tokens included in
output accounting. Its first, host-rejected generation used 4,838 tokens. These are actual
provider measurements. Recommendation generations recorded free-tier USD 0.000000.
No paid credits were enabled.

Fresh response headers reported 100 daily requests and 8,000 TPM. Cross-ledger
reconciliation conservatively counts all seven operations, leaving 90 requests outside
all three unused demonstration reserves. The provider lookup is counted even though
the generation response's daily-request header reflected generation usage. No
unattributed excess usage was observed at this checkpoint. No fallback or credential
switch occurred.

## Interfaces

- `POST /api/v1/investigations/{id}/recommendations` accepts `idempotency_key` and optional
  `verification_id`. Native GET appends `/{recommendation_id}`.
- Judge-owned equivalents use `/api/v1/judge/investigations/{id}/recommendations`.
- Local native owner generation uses `python -m custodian.cli recommend --live --job ID
  --execution owner_development --provider groq --idempotency-key KEY`. Existing local
  OS-owner enrollment, selected-profile authorization, fresh quota and free-tier
  attestation are prerequisites. Provider choice remains an explicit owner operation.
- Apply the additive metadata migration before starting the updated backend.
  Local migration 015 was applied using the offline bootstrap role against Custodian only.

## Verification and limits

Local verification completed with the following measured outcomes.

| Gate | Actual result |
|---|---|
| Backend lint and mypy | PASS, 72 source files type checked |
| Current backend unit/security suite | 537 passed, two dependency deprecation warnings |
| Full PostgreSQL 18 regression | 268 passed, three warnings, 484.30 seconds |
| Follow-up PostgreSQL imported/recommendation suites after final corrections | 28 passed, 243 deselected, one warning |
| Frontend TypeScript, Vitest and production build | PASS, 19 tests in five files |
| Playwright | Two passed, two fixture-dependent checks skipped |
| OpenAPI drift and secret scanning | PASS |
| Genuine selected recommendation retrieval | HTTP 200, exact persisted JSON/digest |

The full PostgreSQL run preceded the storage/audit/repair corrections. The follow-up
covers their affected imported and recommendation pathways, including all ten new
integration cases. Final source lint, types, unit/security and contract checks passed.
Exact-commit GitHub Actions results are supplied in the release handover.
Development tests use explicitly scripted providers against isolated PostgreSQL 18.
The genuine output above is separate from those deterministic fixtures.

No independent reviewer or held-out evaluation was executed. Imported API provenance
and session isolation are exercised with scripted providers. Full repository paths,
uncaptured configuration keys and complete source text require additional authorized
read-only evidence before an exact operational change can be proposed. Read-only source
checks and role denials protect the investigated system. Human decision persistence,
approval UI and independent risk verification belong to subsequent phases.
