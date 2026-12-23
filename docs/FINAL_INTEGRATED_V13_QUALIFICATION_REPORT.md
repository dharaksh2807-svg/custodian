# Final integrated v13 qualification

21 December 2026 UTC. Owner Dharaksh Kataria. All LogiFlow data is synthetic.
The two model drafts below are genuine Gemini outputs. Offline replays and later
operator diagnostic queries are identified separately.

## Disposition

**PARTIAL.** T01 now has a selected, evidence-verified host report at 100/100 after a
qualified identity-lookup correction and explicit append-only re-verification of its
unchanged genuine draft. Its original terminal state and 65-point result remain intact.
T02 remains inconclusive at 49/100 and fails independent root-cause acceptance.

All six additional external requests were consumed. Each investigation used one count,
one generation returning HTTP 503 and its single successful generation retry. There
were zero model lookups and zero schema-repair calls. Further live execution stopped.
The source-origin T02 diagnosis remains unqualified. The two-case acceptance gate remains incomplete.

## Baseline and reused qualification

The repository is `dharaksh2807-svg/custodian` on `main`, initially
`40814cc279f3d8569d5d4c187f396bc536a4fb61`. The remote annotated
`post-g05-offline-contract-qualified` tag points to that commit, with tag object
`b68ccbdda757ac3acad0cc5ae23dad74e514984a`. All seven exact-commit CI jobs succeeded.
The API and enrolled owner CLI source hashes match that qualified v13 baseline.
The earlier 267 unit/security, 204 PostgreSQL, four frontend and one Playwright results
were reused before live execution. Existing model qualification was reused within its
twenty-four-hour validity. [Baseline CI](https://github.com/dharaksh2807-svg/custodian/actions/runs/50874520295)

The fixed profile is `alternative_4` on project `OWNER_PROJECT_ALTERNATIVE_4`, project ID
`OWNER_PROJECT_ID`. Fresh read-only AI Studio inspection confirmed the enrolled
account, Free tier, five RPM, 250,000 provider TPM and twenty RPD. The all-operation
rolling total of thirteen reconciled ten preserved prior-day operations and three
current-day operations. The model-only RPD display showed two generations and omitted
the token-count operation. The registered snapshot uses all three operations. Reporting
may lag by fifteen minutes. The local TPM cap remains 50,000.

The initial ledger admitted fourteen development requests outside three protected demo
requests. Per-run CLI ceilings of six and then three enforced the six-request aggregate.
The default eight-request application maximum remains unchanged. Production health,
three complete windows, source row/storage/168-hour retention admission and zero active
investigations were checked. The separate acceptance simulator appended fresh healthy
and fault windows through its existing writer interface, retaining earlier rows.

## Genuine investigations and usage

| Case | Investigation | Job latency | Tools | External requests | Successful input / output / total tokens | Current host result |
|---|---|---|---|---|---|---|
| T01 | `8e91a12e-0989-4966-a939-47800d20dad2` | 26.185821 s | 6 | 3 | 6,940 / 1,924 / 8,864 | diagnosed 100, separate re-verification |
| T02 | `3e74ea8f-6a93-44e2-a8c3-e141ffe5b3f7` | 24.056581 s | 6 | 3 | 6,835 / 2,534 / 9,369 | inconclusive 49 |

Both genuine generations used investigation-v13/draft-2 and the original hybrid-v1 collection policy. The new hybrid-v2 collection policy is qualified offline. Both original job terminal states remain inconclusive.

Known successful-generation totals are 13,775 input, 4,458 output and 18,233 total tokens.
Thinking-token fields remain null. Billable usage for the two counting operations and
two failed generations is unknown. Both 503 attempts retain their accounting and unknown
usage. Every attempt consumed the external-request allowance. Each retry was within the
existing single-retry policy. No credential profile was switched.

## T01 independent acceptance and append-only correction

The actual applied transformation revision excludes delivered events. In the affected
window, ninety source events passed validation, sixty were normalized, and thirty delivered
events produced zero normalized rows. The other sixty events produced sixty rows. The
preceding applied revision processed the matched population normally. Dependency edges,
change/run artifact identities, event populations, zero contract violations, zero duplicates
and zero backlog agree. The genuine draft identifies `normalize_transform` as the cause
of the tracking-mart completeness loss and cites actual evidence.

All six model claims verify individually. The causal-time gate initially failed because
it compared a metric operand's metric ID with that fact's related pipeline-run ID. The
verified strict-precedence claim binds change time 02:40:30 to the affected metric start
02:41:00 UTC. Its identities and values were already present in the genuine output.

The fix reuses the existing typed `identity()` function for both causal-time operands.
A varied-UUID regression fails before the fix and passes afterward. Its negative variant
continues rejecting a run ID substituted for a metric ID. The ordinary integration fixture
now exercises metric-time operands through normal queued execution and persistence.
No scoring weight, threshold, evidence requirement or time-ordering comparison was relaxed.

After full qualification, `Metadata.reverify` appended result
`d9ec3da9-3c30-415b-8fd9-82d35872a738` under verifier-policy digest
`920840253f4e9591ea99353e0295aa2f8bc0a247b266a49f04da40fceb5e736c`.
It retains original result `c65496cb-a59c-4bc3-b141-ccb3ab9de400` and the job's
inconclusive terminal state. This qualification uses the current separate host result.
It required no additional generation, source retrieval or model-claim edit. Repeating
the assessment is idempotent. The current report is diagnosed with a selected candidate.

Confidence contributions are M +30, T +20, D +15, S +20, A +15, C 0 and U 0, giving
100/100 with no blocking gate. The contradicted contract-rejection rival scores zero.
The original raw 65 used T 0 and U −15 and remains preserved. Confidence is a host-owned,
uncalibrated evidence-strength heuristic.

| Claim | Predicate | Host decision | Evidence IDs |
|---|---|---|---|
| symptom | `metric_lt` | verified, `metric_comparison` | `70fae55f-f560-45f0-b064-60f8a56e53a5` |
| change | `artifact_change_observed` | verified, `exact_structured_observation` | `03bc5220-7660-4dd4-b40c-d0f595ede35e` |
| temporal | `precedes` | verified, `strict_precedence` | `03bc5220-7660-4dd4-b40c-d0f595ede35e`, `70fae55f-f560-45f0-b064-60f8a56e53a5` |
| mechanism | `count_delta` | verified, `matched_grain_arithmetic` | `31ba4e34-e3fa-42d3-bcca-f287b759f8bb` |
| impact | `edge_observed` | verified, `exact_structured_observation` | `bdb298a2-b91e-43cd-86a9-d600aae5cc5a` |
| alternative | `rule_violation_observed` | verified, `exact_structured_observation` | `ce782b58-cb58-4108-be82-2d75a16a48b7` |

## T02 independent rejection and bounded collection correction

Independent source observations show ninety raw events, ninety rejected events and zero
accepted or normalized events. The applied upstream `source_api` revision became effective
at 02:48:30 UTC. Its manifest is `{status:object,contract_version:2}`, with SHA-256
`1fedcccb7e7f55eaf910fcc56eabfbbc876447a59c663c879d1a0bc0cebda607`.
The source emitted the changed payload shape while the fixed validator required the
original shape. Actual validation records report `invalid_field_type_or_shape`.
The affected component is `contract_validate`. The underlying schema-origin change is upstream.

The genuine draft describes the rejection mechanism at the validator and explicitly
records missing upstream change evidence. It does not establish that upstream cause.
Its impact claim cites both a run and a count fact sharing the same run ID/field, leaving
the binding ambiguous. Its verified temporal claim orders two failed execution windows,
which does not establish mechanism-bound cause-before-effect timing. The host properly
keeps those missing qualifications and the null root cause.

Confidence contributions are M +30, T 0, D +15, S +10, A +15, C 0 and U −15, giving
raw 55. The essential-claim cap produces 49/100. Time, essential-claim and threshold gates
block selection. Complete zero-duplicate controls independently contradict that rival.
The original result is `f2407c55-1887-42e1-b4c5-9c7b22c502cc` and remains unchanged.

| Claim | Predicate | Host decision | Evidence IDs |
|---|---|---|---|
| symptom | `metric_gt` | verified, `metric_comparison` | `65ea47c4-a51d-473a-81bf-51d4f660370d` |
| mechanism | `rule_violation_observed` | verified, `exact_structured_observation` | `8e3963c2-d372-4a4f-884a-0751601b3dd2` |
| impact | `count_equal` | unverified, `record_or_component_ambiguous` | `9244a63c-f00d-4ba1-a63d-4ead51774700`, `0deb9a91-dfe9-4634-bf28-9e1927220ee0` |
| temporal | `precedes` | verified, `strict_precedence` | `9244a63c-f00d-4ba1-a63d-4ead51774700` |
| alternative | `rule_violation_observed` | verified, `exact_structured_observation` | `8e3963c2-d372-4a4f-884a-0751601b3dd2` |

The collector considered revision coverage complete after searching only the validator,
even though that search was empty. A real PostgreSQL regression reproduces the omitted
producer search. The corrected `hybrid-v2` policy requires revision searches for connected
components in the declared contract and source domains. Both readiness and query planning
use the same domain registry, included in the immutable policy snapshot. Existing initial
six plus targeted two host calls and the overall twelve-tool ceiling remain enforced.
The correction introduces no source capability or scenario-specific answer selector.

Offline replay of the exact T02 captures now exposes missing revisions and proposes the
bounded source-component revision query. An independent read-only diagnostic query finds
the actual upstream revision. Those later diagnostic facts were kept outside the original
agent capture set and its verification. The retained original draft still scores 49.
The PostgreSQL normal-entry regression passes with the producer search present.

## Remaining blockers

Fresh T02 acceptance remains pending under revised collection. It needs agent-retrieved
upstream schema evidence, unambiguous impact observations and mechanism-bound timing.
The current `contract_mismatch` registry qualifies positive violations at the rule owner.
Independent qualification of the upstream source-owned change as the underlying cause
remains unestablished. Additional typed expected-contract/source-shape evidence may be
needed. The revised collection policy alone cannot establish that causal proof.

The aggregate request allowance is exhausted, so another genuine attempt cannot proceed
within this checkpoint. New live qualification requires a new bounded owner decision,
fresh quota and the existing admission checks. Expanded requirements implementation,
Phase 06 and Level 2 remain separately gated.

## Final regression and runtime

| Check | Final measured result |
|---|---|
| Backend unit/security | 269 passed |
| Complete PostgreSQL 18 | 204 passed, 324.86 seconds |
| Frontend Vitest | Four passed |
| Actual updated API Playwright | One passed, 652ms |
| Ruff, mypy, frontend types and production build | Passed, 43 Python source files checked |
| OpenAPI contracts and secret scan | Passed |
| API and owner CLI source hashes | Match final qualified v13/hybrid-v2 source |
| Historical preservation and read-only role checks | Passed |


The second full local run follows the additional producer-search correction. Both full
runs were justified by separate reproduced implementation defects. The earlier baseline
suite and model verification were reused before those changes. Tests use deterministic
provider fixtures and isolated PostgreSQL. Existing Starlette/httpx and HTTP-422
deprecation warnings remain visible. Review used the owner's single editing-session workflow.

Runtime remains prompt investigation-v13 with new jobs using hybrid-v2 and the qualified
verifier fingerprint. Existing 300/60, eight-request maximum, twelve-tool, 24,000 owner-input,
2,000 gathering and 4,096 synthesis/repair output/thinking limits remain enforced. The disabled
ordinary API retains its 10,000-input limit. Counting, packing, cancellation, persistence,
RPM/TPM/daily accounting, queue/concurrency and SELECT-only source boundaries remain intact.

## Preservation, source integrity and release

| Case | Fourteen-view checksum, equal before and after investigation |
|---|---|
| T01 | `bffdbc316c9e0e726f906ca8d91729518cc10e2f0b4f934018d9a215a26ed961` |
| T02 | `0c4e4832de273f2db4856580864c41641f01e95693689877d62edbad0b72e0c8` |

Every historical metadata/source row hash remains present. Existing accepted T01/T02 and
the earlier v12 abstention exports compare exactly with their starting snapshots. The
new T01 draft, captures, accounting, trace, original result and terminal state remain intact
alongside its separate corrected-policy result. T02 remains unchanged. Verification results
retain SELECT/INSERT-only metadata privileges with UPDATE/DELETE denied. No applied migration
history, credentials or historical accounting was changed.

The uncommitted `docs/POST_G05_GAP_CLOSURE_PLAN.md` retains its starting digest and remains
outside this release. Original `phase-04-pass`, `phase-05-pass` and
`post-g05-offline-contract-qualified` tag objects/targets remain preserved.
The correction release uses an explicit main-only manifest, exact-commit green CI and the
annotated `post-g05-v13-qualification-partial` tag. Its annotation records the actual commit,
workflow URL and PARTIAL live disposition. The existing continuation remains PAUSED with
its original identity, 13:45 IST schedule and target thread.

All six requests are accounted, increasing the immutable request count from 73 to 79.
The current-day ledger reports eight development requests outside all three protected demo
requests. Active investigations are zero. Private genuine exports, replay outputs, quota
snapshots and release proof remain under ignored `.local/v13-live-review/`.

At 2026-12-21 19:33:36.260112+00:00, independent production reader queries confirm three complete healthy windows, each reconciling ninety source, accepted and normalized events. Physical freshness is 5.353199 seconds. Source allocation is 386,987,711 bytes for 259,830 rows. Admission headroom after the next tick is 1,740,155 rows and 3,545,903,425 bytes after the 64 MiB reserve. Retention admission has 518,451 logical seconds remaining. Metadata allocation is 45,381,311 bytes. The separate acceptance source retains its fault observations for review.

The existing 240-character sanitizer can clip long free-text summaries. Structured operands and evidence references remain available.
