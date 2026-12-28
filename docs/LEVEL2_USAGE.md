# Level 2 consolidated usage declaration

The original submission publication used zero new provider operations, evaluation cases or model-generated evidence. The subsequent final reliability sprint is declared separately below. Codex assisted implementation, analysis and documentation. Coding-assistant tokens and subscription costs are unavailable from Custodian's ledgers and are excluded.

## Inventory scope and accounting

The consolidated inventory contains 155 distinct external request IDs. It covers the retained local live-provider ledger from 25 December 2026 at 00:00 UTC through the submission export, plus three final hosted Gemini preflight records. The date-window inventory includes prerequisite investigations, recommendations, repairs, probes and model lookups. Earlier hosted Level 1 usage remains in its separate historical declaration. This inventory supplies a reproducible bounded total, rather than claiming complete lifetime project usage.

Historical requests copied to the deployment are counted once by original request_id. Counts and token values come from retained metadata. Failed and interrupted operations remain included. No new provider request was made to obtain accounting.

| Actual configured model | Operations | Operation breakdown | Provider-reported total tokens | Non-lookup operations with unknown total tokens | Conservative tokens |
| --- | --- | --- | --- | --- | --- |
| Groq openai/gpt-oss-120b | 126 | 123 generation, 3 model lookup | 347,699 | 19 | 492,195 |
| Gemini gemini-helium | 29 | 18 generation, 7 token count, 4 model lookup | 30,370 | 13 | 202,466 |
| Total | 155 | 141 generation, 7 token count, 7 model lookup | 378,069 | 32 | 694,661 |

The unknown-total column includes non-lookup operations without reported total_tokens, including count operations. A model lookup without total_tokens is not treated as generated text. Conservative accounting uses reported totals where available, otherwise the recorded input_reserved plus output_reserved. Reservations can greatly exceed actual consumption. Provider reasoning tokens already included in total_tokens are not added again. The machine-readable inventory preserves input/output counts, errors, reservations and cost attribution for inspection.

[Deduplicated request inventory and grouped totals](../submission/level2/usage-ledger.json)

## Costs and limits

Execution used existing authorized free-tier provider profiles. Retained records attribute 101 Groq and eight Gemini operations to free_tier. Other cost attribution is unknown or absent, including failed calls. The 109 records with a recorded dollar estimate sum to USD 0.00. Dollar estimates are absent for the remaining 46 records. The ledger is not a billing statement. No paid provisioning, credits or billing activation was performed during submission preparation. Unknown usage remains unknown and no dollar total is fabricated. Application estimates and free-tier attribution do not independently reconcile an account invoice. No Grok/xAI operation appears in this inventory.

At the final deployment checkpoint, five new Gemini operations comprised two successful lookups, two generation ReadTimeouts and one generation HTTP 503. Failed-token usage was unknown, reserving 64,000 tokens conservatively. Twelve theoretical daily requests remained outside three demonstrations, while fresh generation availability was unverified and the three hosted probes were exhausted. Production's 18-operation application ceiling accounts conservatively for the two same-project local operations. These are dated checkpoint balances, not current provider capacity assurances.

Groq's retained current-day checkpoint was 24/100 operations and 122,355/200,000 conservative tokens, leaving 73 requests and 53,645 development tokens after the existing three-request and 24,000-token demo provisions. Three demonstrations remained protected. No new availability probe was performed for this publication.

## Interpretation of results

Selected genuine packages establish only their captured synthetic cases. The native deployed workflow is a historical copy, with zero new qualification credit. Phase 05C's 0/6 blinded results remain preserved. Phase 05F's later 5/5 outcomes and 3/3 exact RCAs accompany only 1/3 semantically correct actionable recommendations. Revealed-case corrections, deterministic tests and historical replays supply no independent acceptance. Independent slots remain exhausted at 14/14. External human teammate evaluation remains unexecuted.

[Evaluation summary](LEVEL2_EVALUATION.md) and [deployment report](LEVEL2_FINAL_DEPLOYMENT_REPORT.md) retain cohort details, unknown usage and conditional remediation prerequisites. [Historical Level 1 declaration](LEVEL1_USAGE.md) covers earlier windows and overlapping dated snapshots that must not be added blindly to this inventory.

## Final reliability sprint appendix

28 December 2026 IST. Eighteen new external operations comprise eight hosted Gemini generations and ten Groq operations, split between six local generations, three hosted generations and one hosted model lookup. Reported totals are 54,612 tokens and conservative totals are 118,804. Three generation operations have unknown token usage, reserving 64,192 tokens. Groq contributes 37,094 measured / 45,094 conservative tokens. Gemini contributes 17,518 measured / 73,710 conservative tokens. Twelve operations have recorded USD 0.00 estimates and six have unknown or absent cost attribution. These new IDs are separate from the historical 155-request inventory.

The fresh public investigation and actionable recommendation use two Gemini operations and 6,070 reported tokens. Fresh native filtering RCA uses one Gemini operation and 3,652 tokens. Its recommendation abstains after two HTTP 503 responses, reserving 56,192 tokens. New concurrent filtering, duplication and mapping Groq regressions remain inconclusive. No new independent evaluation is performed.

Combined daily Groq usage is 34/100 operations and 167,449/200,000 conservative tokens. After three protected requests and the 24,000-token demo provision, 63 requests and 8,551 development tokens remain. Hosted lifetime usage is 10/16 and opt-in is false. Combined daily Gemini usage is 13/20, leaving four accounted operations outside demonstrations. The latest two generations returned HTTP 503. Native automatic dispatch stays paused, and further sprint calls stop at this checkpoint. Three demonstrations remain protected and unspent.

[New request inventory and exact reservations](../submission/evidence/reliability-sprint/usage-ledger.json) and [sprint outcomes, scope and limits](FINAL_RELIABILITY_SPRINT_REPORT.md)

## R1–R4 final release accounting

R1 adds one genuine Groq operation with 5,219 reported tokens, 4,557 input and 662 output. R3 and R4 add zero external provider operations and zero paid expenditure. Controlled fixture counters are excluded from actual usage. Hosted provider request/result table hashes remain unchanged across R4 deployment. Coding-assistant usage remains outside Custodian ledgers. [R1 measurements](R1_R2_RELIABILITY_REPORT.md), [R3 measurements](R3_CONCURRENT_DIAGNOSIS_REPORT.md) and [R4 release evidence](FINAL_RELIABILITY_SPRINT_REPORT.md).

## Final post-reset operational qualification

One Gemini availability probe timed out and reserves 26,000 tokens with actual usage unknown. One local Groq capacity probe used 90 tokens. Two hosted Groq recommendation generations used 8,861 tokens. These four new external operations cost USD 0.00 where the free-tier estimate is recorded. No paid service or protected demo operation is used. The completed workflow also reuses the previously declared two-operation Gemini RCA, whose successful response reports 1,806 tokens. The model-reported reasoning tokens are included once in output totals. [Final evidence](FINAL_RELIABILITY_SPRINT_REPORT.md).
