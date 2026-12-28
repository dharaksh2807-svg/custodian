# R3 concurrent-fault diagnosis

28 December 2026. Continued on `main` from R1–R2 commit `4ab93fb69c7c9b9a1ea430ef9d4aa07eeff1ee91`. This is local R3 implementation and targeted qualification. R4, deployment and push are unexecuted.

**PARTIAL qualification:** controlled concurrent diagnosis, evidence attribution and approval workflows are demonstrated. Autonomous genuine-provider concurrent diagnosis and recommendation correctness remain unqualified because admissible provider capacity is unavailable. These results receive zero independent evaluation credit.

## Failure causes and changes

The retained sprint investigation `c4295ec1-b46b-4232-b223-50c4ef2ca3a1` rejected both genuine Groq proposals for unbound causal origins: first the leading component, then the rival. Its source evidence was available. The capture contains 180 accepted raw events, 90 raw repeats, 90 unique eligible events and 60 outputs: 30 unique eligible outputs are missing independently of the repeated inputs. The applied transformation excludes `delivered`, while the preceding artifact contains `WHERE TRUE`. Contract violations and backlog are zero. Raw duplicate counts and pipeline-stage duplicate counts have different grains and must not be substituted for one another.

Beyond the binding errors, the software could represent only a leading hypothesis and competing alternatives, select one cause against one trigger, and finish at the first valid draft. Collection treated positive duplicate controls as adequate coverage without measuring their separate symptom. Mapping qualification also required zero duplicates even when a complete reconciliation separated raw repeats from incorrect emitted values.

The correction adds one optional coexisting hypothesis within the existing three-candidate limit. Each cause must qualify against a distinct complete captured anomaly, with its own mechanism, chronology, directed path, effect, negative controls and rival comparison. Existing score weights and gates are unchanged. A graph edge, correlation, reused primary symptom, unsupported owner or repeated cause cannot independently qualify another root.

The host gathers missing residual measurements within the existing eight-call collection allowance and twelve-tool job limit. Packets expose reconciliation grain and exact observation bindings. Missing secondary evidence permits an explicitly partial draft only when all original primary requirements are met. The verifier reports unexplained measured anomalies and unavailable residual measurements separately.

One residual review can reuse the existing proposal-repair allowance and captured evidence. It is skipped if the initial draft covers the measured anomalies, time is insufficient, or only unavailable measurements remain. A failed provider operation, invalid response, explicit abstention or replacement that drops a qualified first cause retains the supported partial conclusion. Aggregate provider, time, credential and token limits remain enforced; no new retry allowance or provider configuration is introduced.

Recommendations bind interventions to every selected cause. Captured mapping requirements render the correction for that component; plain-language advice for other components remains unverified model prose. Assessments preserve residual prerequisites. Immutable packages and readable exports include all qualified roots, their claim references and diagnostic scope. Historical recommendation/package serialization retains original hashes, authenticated review stays pending, and all packages remain `not_applied`.

## Measured outcomes

The retained-source replay uses scripted selections through the ordinary investigation, verification, recommendation, assessment and package paths. Its read-only tools retrieve real retained local source data; no source fixture is inserted or edited for this replay. The original investigation's canonical export hash is unchanged.

| Case | Result | Investigation latency | Tools | Scripted investigation turns |
| --- | --- | --- | --- | --- |
| Previous genuine concurrent filtering | Inconclusive, 0/100; invalid origin bindings | 65.943 s | 6 | 2 genuine operations |
| Retained-source controlled replay | Filtering at `normalize_transform`; raw duplicate input production at `raw_ingest` | 6.854 s | 7 | 2 |
| Fresh filtering + duplicates | Both observed causes qualified; conditional package | 0.617 s | 7 | 2 |
| Unfamiliar mapping + duplicates | Mapping at `normalize_transform` and repeated intake at `raw_ingest`; conditional package | 0.764 s | 7 | 2 |

Retained replay `2f6eec92-f39f-4d2e-9c49-9a61d5ff0245` qualifies both captured causes at the existing 100/100 **uncalibrated evidence-strength heuristic**, not an accuracy probability. It creates conditional recommendation/assessment and immutable package `f6e49f60-6324-41bf-a4a5-969cde260555`, hash `fb0edca82610e4ab3b45e9f6386fd60db60cf77635ee82567e42ae9bc7ceb6d5`. No human decision is synthesized. The private local exports are `.local/r3/retained-export.json` and `.local/r3/retained-package.json`; their file hashes are recorded in the measurement artifact.

The fresh filtering and unfamiliar mapping cases each use one additional scripted recommendation turn; recommendation, assessment and package creation take 0.112 s and 0.114 s respectively. A complete first proposal needs one investigation turn (0.532 s). Controlled residual-review HTTP 503, explicit abstention and loss of the first cause preserve the supported first diagnosis with explicit residuals in 0.452 s, 0.446 s and 0.574 s. No successful tool call is repeated in these workflows.

The unfamiliar combination is a fresh isolated PostgreSQL simulator capture of mapping revision `v4` plus repeated intake. A separate unit variation uses `in_transit → created` values. These are developer-controlled combinations, not blinded holdouts or autonomous model successes. Per-cause claim IDs and symptom metric IDs remain distinct; shared reconciliation evidence is explicitly reused. The mapping intervention preserves the captured identity requirement, while the duplicate advice preserves deduplication and requires reviewing the upstream producer before changing it.

Duplicate input production is localized to the observed raw-intake population. Its upstream source-code defect and downstream duplicate emission are **not established**. The established benign-duplicate-only control remains dismissed. Two observed problems do not establish two independent business impacts, and captured dependency edges do not prove ordering between corrections. Full source, event membership, current deployed state and safe replay still require human engineering review.

All new provider responses in these demonstrations are scripted. R3 uses **zero external operations, zero paid expenditure and zero protected demonstration operations**. Actual R3 provider token usage is not applicable; fixture token counters are synthetic and excluded from usage claims. The earlier genuine failure used 8,984 input plus 4,220 output tokens (13,204 total). Scripted latency must not be compared with provider latency as a measured model speedup.

## Verification and limitations

- 713 backend/security tests pass in 5.22 s, with two existing deprecation warnings.
- 80 targeted PostgreSQL tests pass in 146.22 s; 236 are deselected. The two warnings concern existing Starlette deprecations. Coverage includes the six concurrent workflows, mapping requirements and query boundaries, single filtering/contract investigations, benign duplicates, genuine-history compatibility, imported provider recovery, immutable evidence, recommendation recovery, assessment and authenticated approval isolation.
- Ruff, mypy across 84 source files, API contract drift, secret scanning and whitespace checks pass. No frontend, deployed-runtime or final integrated R4 check is claimed.
- Adversarial controls reject additional causes with the wrong owner, the primary symptom, missing chronology or the same cause. An unavailable residual measurement retains primary requirements. Historical native and imported approval-package round trips retain their exact canonical hashes.
- The first broad regression run exposed three single-fault repair requests exceeding the context ceiling because population data was repeated, plus an outdated policy-version assertion. Population joins are now projected only for possible co-faults; complete facts and context limits are unchanged. The five focused repair/version checks and the final 80-test set pass.

An initial retained replay stopped at `context_budget` before any provider turn. A subsequent replay reached verification but failed because source files were edited while mounted into the running container. Both failed metadata records remain intact. The successful replay used frozen code, preceding the final repair-headroom and partial-retention refinements covered by the final targeted suite. The already committed R1 metadata migration 018 was applied locally through the credential-preserving migration entry point before recommendation recovery; R3 introduces no migration.

Capacity reconciliation retains 35 combined Groq requests and 172,668 conservative tokens. After the complete 24,000-token demonstration reserve, only 3,332 development tokens remain, insufficient for normal investigation input plus output. Gemini owner availability is zero with stale capacity evidence. No fresh probe, model lookup, generation, alternate account or credential switch was attempted. Fresh hosted-ledger access remains unavailable as recorded in R1–R2. All three demonstrations and the PAUSED continuation are preserved.

The implementation supports at most two qualified causes. Unsupported mechanisms and unavailable causal evidence remain partial/inconclusive; this is not general arbitrary-cardinality multi-root reasoning. Native investigations receive the new multi-root contract; imported investigation contracts retain their previous capabilities. Residual recovery preserves a completed draft during handled failures, not across process crashes or cancellation. The original absolute deadline still applies to final verification. Genuine model selection, genuine unfamiliar-combination performance, genuine recommendations and production behavior remain open for an authorized future checkpoint with capacity. R4 has not started.

[Machine-readable measurements](evidence/r3-concurrent-diagnosis.json)
