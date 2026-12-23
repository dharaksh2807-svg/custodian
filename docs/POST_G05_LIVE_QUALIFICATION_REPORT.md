# Post-G05 live integrated qualification

21 December 2026 UTC. Owner Dharaksh Kataria. LogiFlow telemetry is synthetic.
The investigation below uses a genuine Gemini response. Constructed proposals and
provider fixtures are labelled separately.

## Disposition

**PARTIAL.** Genuine v12 T01 proposed the independently correct underlying cause and
component, but the host verifier returned inconclusive at 49/100. Four material claims
remain unverified. The v13 correction has offline qualification only. This checkpoint
has used two of its four external requests. Two remain, below the existing three-request
minimum for safely starting another investigation. Fresh T02 remains gated by T01.

The checkpoint ended at the live admission boundary. Further live qualification needs
a new bounded owner decision and fresh preflight. Existing phase releases retain their
accepted disposition.

## Released baseline and preservation

Repository `dharaksh2807-svg/custodian`, branch `main`, began at
`5efe3cb91ae86ecb790103a3be5a7f0b45cec440`. Remote annotated `phase-04-pass` resolves
to `cd59c28eb47ca09cacdb291ae2ee16726b1b88ba`, with all seven exact-commit checks
successful. Remote annotated `phase-05-pass` resolves to the starting commit, also with
all seven checks successful. Both remote tag objects were independently checked.
[G04 workflow](https://github.com/dharaksh2807-svg/custodian/actions/runs/50836144087),
[G05 workflow](https://github.com/dharaksh2807-svg/custodian/actions/runs/50855597159)

The uncommitted gap-closure proposal retains its starting bytes and remains outside this
checkpoint's release manifest. All five original Phase 05 files, the runtime scorer,
verifier, schemas, migrations and budget implementation retain their starting bytes.
Historical accepted T01/T02 reports, exports, original drafts and separate host abstentions
compare exactly before and after this checkpoint. Original phase tags remain preserved.

Private before/after records, canonical replay, failing/passing tests, source hashes,
quota evidence and API projections are retained under `.local/postg05-live-review/`.
These files are excluded from the runtime build context and the release commit.

## Preflight and request admission

The ordinary API and enrolled OS-owner CLI were matched to the released implementation.
New investigations retain immutable hybrid and verification policies. The current verifier
policy digest is `e4791145648bff483a92c783bcd34734d2226cabbdb901d95ac520d9f8607b96`.
The initial focused suite passed ninety tests. An explicitly constructed draft-2 proposal
over retained actual captures verified at 100/100, with typed operands, a qualified
mechanism, strict timing, directed dependencies, complete negative controls and a
separately contradicted rival. This was an offline feasibility check.

Read-only Chrome inspection confirmed the enrolled account's selected project number
`OWNER_PROJECT_ALTERNATIVE_4`, ID `OWNER_PROJECT_ID`, Free tier and Gemini Helium limits of
five RPM, 250,000 provider TPM and twenty RPD. The current-day RPD display was one.
The all-operation rolling overview showed eleven, reconciling ten previously attributed
prior-day requests and the one accepted hybrid T01. The dashboard declares up to fifteen
minutes of reporting lag. The new nonsecret snapshot was registered append-only through
the enrolled owner CLI. Its ledger admitted sixteen development requests outside three
protected demo requests. The local 50,000 TPM safeguard remains enforced.

Existing model verification from 20 December 21:31:18 UTC was still within twenty-four
hours and reused. The checkpoint made no model lookup. The existing CLI `--max-requests 4`
option recorded a lower immutable ceiling for this new job, enforcing the checkpoint's
aggregate allowance. Default eight-request application policy remains intact. Counts,
retries and repair share that ceiling. Further execution cannot fit the remaining
allowance under the existing three-request admission floor.

Production simulator health was checked through independent reader queries. The separate
manually stepped acceptance source appended 78 healthy and 19 fault ticks through the
existing simulator operator interface. Prior rows were retained. At 18:38:48 UTC, reader
queries verified three consecutive complete healthy preceding windows, each with ninety
actual normalized rows and no rejects or duplicates. Latest physical pipeline age was
3.253114 seconds. The source held 29,130 rows and 53,376,703 allocated bytes, with logical
age 9,209 seconds. Existing row, storage-reserve and 168-hour retention checks passed.
The fresh fault observations were retained for independent review.

## Genuine T01 and actual source observations

| Field | Actual observation |
|---|---|
| Investigation | `43329867-def5-4b02-8cfc-313c1f0a6c10` |
| Incident | `f5e23c42-5a30-4791-b04c-83af08a9e71a` |
| Runtime and generated schema | investigation-v12, draft-2 |
| Start / end UTC | 18:39:00.201175 / 18:39:07.079236 |
| Complete job latency | 6.878061 seconds |
| Source tools | Six, all host-collected through the existing gateway |
| External requests | One complete token count and one synthesis generation |
| Retries / repair / model lookup | Zero / zero / zero |
| Generation usage | 6,919 input, 1,793 output, 8,712 total tokens |
| Thinking usage | Unknown, provider field null |
| Token-count result | 6,919 input tokens, billable usage unknown |
| Technical draft status | draft_validated |
| Host outcome | inconclusive, verification_inconclusive |
| Verification result | `0dd72a9f-96d9-49b2-8872-376124439f2c` |

The applied `normalize_transform` v2 artifact has SHA-256
`7fc2be6b1ce6468709425bfc50ddff568ce0889738b92058ce47eaec525c211f` and captured predicate
`WHERE r.payload->>'status' <> 'delivered'`. Its revision became effective at 02:32:30 UTC
logical time. The incident window was 02:33:00–02:33:30 UTC. Its actual run accepted ninety
events and normalized sixty, with zero rejects, duplicates and backlog. Independent source
joins show thirty delivered events accepted and zero normalized, while the other sixty
accepted events produced sixty normalized rows. The observed dependency connects the
transform to the affected tracking mart. These observations support the proposed cause.

The model cited existing evidence and the correct source identities, artifact and values.
Its leading candidate named filtering at `normalize_transform`. Its contract-rejection
rival was independently contradicted by complete matched zero-violation controls.
The host qualified mechanism, dependency, negative controls and rival assessment.

Four leading material claims fail the typed contract. The symptom omits numerator and
denominator operands. The temporal claim omits both explicit identified time operands
and its second comparison time. The count delta omits both operands and supplies an
unsupported comparison value. The impact uses `count_ratio` against a metric fact,
which the verifier does not support. The original draft and its abstention remain intact.

Host confidence contributions are M +30, T 0, D +15, S +20, A +15, C 0 and U −30,
giving raw 50. The essential-claim and symptom caps yield 49. Missing time and affected
output plus the essential-claim gates prevent selection. The contradicted rival scores
zero. Confidence comes entirely from the host. The API report exposes a null root cause.
The checkpoint therefore lacks a verified live diagnosis despite a correct proposed cause.

All fourteen source views compare exactly before and after the investigation, with aggregate
SHA-256 `22c836a9804f43694a5cd497091cf6cf9f9d867099df3037577e47c6b1a19fcf`.
Report, verification detail and export agree with the stored result, whose content hash
recomputes correctly. Actual metadata-role privileges permit SELECT/INSERT and deny
UPDATE/DELETE on verification results. The active-job count is zero.

## Root cause and bounded correction

The hybrid readiness gate reached synthesis before any gathering generation. The loop
builds its final system instruction with `synthesis_prompt()`. The v12 explicit-operand
instructions existed only in `system_prompt()`, which this path never dispatched.
The synthesis schema made operands optional and its rule map omitted predicate-specific
binding semantics. Consequently, structural draft validation passed while strict host
verification rejected missing operands and an incompatible fact/predicate pairing.

Prompt `investigation-v13` shares one case-independent evidence-instruction block across
gathering, synthesis and repair. It describes record identities, exact signal binding,
metric operands and comparators, arithmetic operand order, strict temporal operands,
null arithmetic comparison values and supported predicate/fact fields. The normal hybrid
entry-point regression checks these instructions in the first final provider request.
No incident identifiers, expected fault values or answers appear in the new instructions.

Three regression cases fail before the correction and pass afterward. Offline replay of
the genuine failed draft still produces the same 49/100 and identical claim decisions.
A separately constructed complete draft over the same actual six captures verifies at
100/100. This establishes operand availability and preserved verification strictness.
A future genuine response remains necessary to establish v13 generation quality.

The initial correction expanded the synthesis instruction from 2,118 to 4,174 UTF-8 bytes. Its retained-packet conservative estimate became 24,989 against the unchanged 24,000 limit, and normal offline fixtures failed closed. That disposable run was stopped after the failures, with its logs retained. A new byte-footprint regression fails before the refinement. The final instruction is 2,083 bytes and the same packet estimates 22,898. The final serialized regression run qualifies this frozen version. No input ceiling or accounting safeguard was raised.

## Qualification, release and remaining blocker

| Check | Final measured result |
|---|---|
| Backend unit/security | 267 passed |
| Complete serialized PostgreSQL 18 | 204 passed, 356.01 seconds |
| Frontend Vitest | Four passed |
| Actual updated API Playwright | One passed, 800 ms |
| Ruff, mypy, frontend types and production build | Passed, 43 Python source files checked |
| OpenAPI contract and secret scans | Passed |
| API and enrolled owner runtime hashes | Match final qualified v13 source |
| Historical rows and retained API exports | Preserved |
| Provider accounting | 71 historical requests retained, two new requests, total 73 |

Existing Starlette/httpx and HTTP-422 deprecation warnings remain visible.


The application change is limited to the versioned shared prompt contract and its
regressions. Existing 300/60, eight-request maximum, twelve-tool, input/output/thinking,
counting, retry, cancellation, persistence, RPM/TPM/daily, queue, demo and read-only
boundaries retain their implementations and validation. Existing migration history
and all historical job policies/results are preserved. Review used one editing session
under the owner's prohibition on additional coding agents.

The correction uses a separate reviewed main commit and the annotated
`post-g05-offline-contract-qualified` tag after every exact-commit CI job succeeds.
The annotation records the actual commit and workflow URL and explicitly records the
live checkpoint as PARTIAL. Existing phase tags retain their original targets.

Fourteen development requests and all three protected demo requests remain under the
registered current-day ledger. Two of this checkpoint's four requests were consumed.
The original scheduled continuation stays PAUSED with its original identity, 13:45 IST
time and target thread. The remaining blocker is a fresh genuine v13 T01 that reaches
host diagnosis, followed by genuine T02, under a new bounded owner authorization.

At 2026-12-21 18:54:18.558833+00:00, independent production reader queries confirm three complete healthy windows, each reconciling ninety source, accepted and normalized events. Freshness is 19.408771 seconds. Source allocation is 377,534,143 bytes for 252,765 rows. Admission headroom after the next tick is 1,747,220 rows and 3,555,356,993 bytes after the 64 MiB reserve. Retention admission has 520,806 logical seconds remaining. Active investigations remain zero. The separate manually stepped acceptance source retains the fault for review.
