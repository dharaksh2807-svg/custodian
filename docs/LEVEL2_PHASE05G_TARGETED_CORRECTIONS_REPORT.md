# Level 2 Phase 05G targeted corrections

Resumed from `a71dd56063df9c564c6ca5b36c0613cbd90b4574` on `main`, 26 December 2026.
The owner authorized targeted implementation, necessary schemas, local validation,
free-tier development regression qualification and validated direct-main release.

## Corrections and measured scope

| Defect | Correction | Qualification |
| --- | --- | --- |
| Requirement weakening | Bound required and actual operands, predicate-specific producer corrections for all five supported predicates, typed alternatives and requirement-preserving rollback. Unsupported patches and secondary requirement changes fail closed. | Both revealed imported failures now have semantically accepted inert recommendations. Five predicate directions, inverted directions, unsafe rollback and alternatives have focused regressions. |
| Groq required-field omissions | Provider-compatible object schemas retain every substantive required field. Host-only bounds remain enforced after generation. Provider-rejected public JSON is audited, and one bounded model recovery requests missing fields without filling them. Local native configuration uses `json_schema`. | Corrected schema-tag and ceiling recommendations each complete in one final Groq call. Initial provider/semantic failures remain retained. Native qualification has additional limitations below. |
| Concurrent-fault grouping | Group by reconciled unique eligible-output shortfall and measurement family. Duplicate intake and ingestion growth share one incident. Independent output loss and freshness share another. No primary metrics were added. Prior baselines containing benign duplicates need their own count reconciliation. | Fresh capture has two incidents across four symptoms. Isolated PostgreSQL controls retain one contract-rejection incident and benign duplicate-only dismissal. Final native RCA outcomes are recorded below. |
| Expected-mapping causality | New immutable, versioned, source-owned mapping contracts are separate from applied artifacts and observed counts. Verification recomputes mapping violations, binds the applied run and revision, checks controls, timing, scope and source provenance, and abstains without authority. | Source-role denial, immutability, independent hash/count checks, applied-artifact mismatch and absent-authority regressions pass. Final genuine mapping outcome is recorded below. |

The expected contract is a **new prospective implementation-authored identity mapping**
for the six canonical tracking statuses. Its specification basis is blueprint section
E1. It is an internal domain contract under the development authorization, with owner
review still pending. It supplies no recovered external attestation. Its manifest is
`docs/source-contracts/tracking-status-1.json`. Migration 006 records actual issuance
and the prospective logical source boundary. Historical investigation cutoffs continue
to exclude subsequently issued contracts. Runtime reader/writer roles cannot modify it.

A native binding defect also offered `first_violation_at` while the diagnostic time
contract rejected it. The contract now accepts that verified timestamp. A regression
checks parity between every offered time field and the typed contract. The Groq packet
keeps observation values and choices in the same reconstructed record, with lossless
shared constants. Original captures and independent host verification remain intact.

The sequence-control query now scopes history to shipments appearing in the requested
windows, retaining their full prior event history, cutoff, event-time ordering and tie
breakers. It matches the independent full-history query in integration testing. A real
retained source window returned in 11.5 ms under the unchanged two-second limit.

## Genuine imported regression workflows

| Revealed case | Recommendation | Semantic disposition | Package |
| --- | --- | --- | --- |
| Ceiling case-02 | `c2a3162e-025b-44ae-bba2-99465356abef` | Reduce actual concurrency from 16 to at most 8. Preserve the required ceiling of 8, unrelated guards and compliant recovery constraints. | `fab0c545-65b6-4739-ad08-c7bdae71fd4d` |
| Schema-tag case-03 | `d4c6e4ea-e38f-4951-809d-2cc3b3e0e047` | Correct the producer from `iso-minor-v1` to required `iso-minor-v2`. Alternatives and rollback preserve the requirement. | `b4b1ef26-9445-40ae-9c48-f3d02670ff14` |

Both have deterministic **conditional** assessments and immutable packages created
through the real authenticated local HTTP interfaces. Full live source/configuration
review and independently verified compliant recovery remain prerequisites. These are
development regressions over retained genuine RCA results. Their earlier RCA was not
rerun and they receive zero new independent evaluation credit.

Initial follow-ups exposed unsafe restoration of the prior violating state and an
alternative that made consumers accept the violating schema tag. Those recommendations
remain immutable and receive no final semantic acceptance. A later ceiling follow-up
requested more source evidence, exposing a null-selection handling defect that was
corrected. Every attempt and actual provider operation remains accounted.

## Native regression outcomes

| Final regression | Investigation | Result | Groq operations |
| --- | --- | --- | --- |
| Filtering with concurrent duplicates | `8d6c4804-a352-4eb7-9948-d068ed044a4d` | Inconclusive, 0/100 | 1 |
| Duplicate intake with independent filtering | `283f1157-f477-4407-9a24-1bce79b29b8f` | Inconclusive, 0/100 | 1 |
| Expected mapping after bounded-repair compaction | `6945a7eb-7141-4dfd-ac1f-4255589375c5` | First HTTP 400, then valid inconclusive output, 0/100 | 2 |

**Zero of the three native RCA prerequisites received new genuine acceptance.**
The model requested evidence already present in the complete captures or failed to bind
it into a supported causal proposal. The host retained abstention. The mapping follow-up
entered recovery within the existing output floor after repair compaction, but still
returned no eligible candidate. Earlier native output-contract failures, incorrect
proposals, a zero-call quality timeout and a zero-call output-capacity stop remain
recorded. No new native recommendation was admitted from an inconclusive diagnosis.

Fresh concurrent incidents are `48266776-7d17-4255-998e-96cb81481744` for duplicate
intake and `099421f1-960b-42ff-beda-12a7fcf83a2a` for independent unique-output loss.
The mapping incident is `51d6109d-8d17-437f-b1a2-c5ae0fb39357`. Fault controls were
restored after each capture. These are developer-controlled revealed regressions.

Retained captured-evidence replays establish each new mechanical proof with no capture
integrity failure. They are offline verifier checks and supply no genuine-model RCA
acceptance. One development attempt was interrupted by a policy-hash change during
editing. Queued follow-ups were cancelled before dispatch when the timestamp contract
mismatch was identified. Zero-operation stops and failed model outputs remain retained.

## Manual authenticated review

Local operator authentication was configured in the protected, ignored environment
file. The token and imported session cookies were never displayed or committed.
The manual review helper uses normal scoped cookie/operator authentication, prints the
package and live review state, and requires interactive human entry before a decision.
Only its read-only display mode was executed by the agent.

From the repository directory, the owner can run either command.

```sh
backend/.venv/bin/python .local/phase05g/owner_review.py case-02-v10-retry
backend/.venv/bin/python .local/phase05g/owner_review.py case-03-v9
```

Human review remains pending. Existing authentication identifies a scoped session or
shared operator credential. It does not establish individual engineer identity. All
new packages remain `not_applied`. Approval has no remediation execution path.

## Verification and resource accounting

Local `make check` passes Ruff, mypy across 82 source files, **645 unit/security tests**,
frontend types, **22 Vitest tests**, production build, OpenAPI contract drift and secret
scan. The focused source integration suite passes **5/5**, including full-history
sequence equivalence. The isolated PostgreSQL groups passed 137 core, 122 investigation
and 43 quota tests during development. The sequence-query refinement was then checked
by the five-test focused suite. Mandatory exact-commit CI runs the final complete suite,
including all 303 PostgreSQL tests and Playwright.

Deterministic/mock provider tests receive no genuine-provider acceptance credit.

This checkpoint used **24 Groq generation operations**, **78,954 measured tokens**
and **118,954 conservatively accounted tokens**. Five provider-error operations lack
usage and retain 8,000-token reservations each. No operation, retry or interrupted
attempt was omitted. The current-day ledger moves from 15 to **39/100 operations** and
from 42,781 to **161,735/200,000 conservative tokens**. It retains **58 requests outside
three demonstration requests** and 38,265 total conservative token headroom. No new
model lookup, availability probe, key switch or Gemini operation occurred.

The independent allowance remains **14/14 used**, with zero new independent cases,
counter resets or relabeled regression credit. Gemini received zero new operations or
probes. All three demonstrations and the original PAUSED continuation are preserved.
No paid service, public deployment, submission or remediation execution occurred.

## Release disposition

**PARTIAL / NOT READY for Phase 06.**

The semantic recommendation corrections have genuine acceptance on the two revealed
imported regressions. Detection/grouping, source authority and independent verifier
corrections pass their measured local tests. Genuine native synthesis remains
unqualified for all three targeted mechanisms. Groq can still return HTTP 400 on native
structured output and over-abstain after recovery. Manual owner review, confirmation of
the newly authored domain contract and external human/unfamiliar-case qualification
remain open. Three predicate directions have synthetic local coverage without fresh
provider runs. Independent evaluation is exhausted and no additional credit is claimed.

The final source set preserves source-system read-only enforcement, session isolation,
immutable history, human approval and `not_applied`.

The exact staged set and measured local verification are presented before direct-main
commit/push. Exact-commit mandatory CI results are reported with the final release SHA
and workflow link in the task response. Historical results, reports, migrations and tags,
the uncommitted gap proposal and unrelated output artifacts remain preserved.
