# Judge provider readiness and retained-result access

24 December 2026. This judge-readiness pass performs zero provider operations. The [retained genuine reading room](../submission/evidence/judge-gallery/README.md) requires no credentials, session or fresh admission, and consumes zero provider requests to view.

## What is verified

The live application is healthy on `e20ee4f`, with Gemini application cap 20, five requests/minute, 50,000 input tokens/minute and three protected requests. Backend code and the last measured ledgers distinguish these constraints.

| Constraint | Last verified measurement | Evaluation consequence |
| --- | --- | --- |
| Gemini provider/application cap | Registered provider cap 20/day. Application cap 20. At 14:00 UTC, 13 operations were accounted, leaving 4 outside 3 reserves. | This permits a bounded job on quota grounds when other gates admit it. It does not establish future service availability. |
| Gemini availability | Genuine native request at 13:56 UTC returned HTTP 503 high demand. Its token usage is unknown. | A provider outage is separate from quota exhaustion and diagnostic failure. No repeated availability probe is issued in this pass. |
| Public imported jobs | 6 of 6 in the rolling 24-hour window at 14:00 UTC. | Fresh sample/custom admission was closed even with provider request headroom. |
| Session limits | Two jobs/session, four sessions/client, 24-hour session ownership. | A retained public copy grants no access to another live session's original record. |
| Hosted Groq allowance | Six of seven lifetime operations used. One remains below the unchanged three-operation admission floor. Hosted opt-in remains false. | Hosted Groq needs a new explicit bounded allowance and fresh combined reconciliation before execution. A daily reset alone does not extend this lifetime allowance. |
| Shared Groq accounting | Last reconciled total 46/100 requests, including nine earlier unattributed operations. Conservative token headroom 5,779 after reserving 72,000 unknown tokens. | Request headroom does not imply enough token capacity for a complete case. The prior repair was blocked by the preserved token-per-day guard. |

These are timestamped application and ledger measurements. Exact current remote account balances are unavailable from the public read-only API. No paid resources, paid allowance, credentials, provider profiles or reserves were changed in this pass.

## Reset policies

Custodian's daily provider-accounting window uses `America/Los_Angeles`. On 24 December the next application day boundary is **25 December 2026, 08:00 UTC / 13:30 IST**. Gemini documents its RPD reset at midnight Pacific time. Actual active model/account limits remain provider-controlled. [Gemini rate-limit documentation](https://ai.google.dev/gemini-api/docs/rate-limits)

Groq documents RPD, TPM and TPD separately. Its response reset headers identify the applicable request/token reset duration. This pass has no fresh Groq response headers and does not assert an exact remote reset instant or synchronize it with the application's accounting boundary. [Groq rate-limit documentation](https://console.groq.com/docs/rate-limits)

Public import admission uses **rolling 24-hour timestamps**, independently of provider accounting. Each admitted import leaves that window after 24 hours. The current public API does not expose a global next-slot timestamp, so an exact reopening time is unverified here. Session expiry and provider-day reset do not themselves reopen the six-import allowance.

## Judge experience during evaluation

Evaluation timing and future provider availability are unconfirmed. Sufficient fresh capacity cannot be guaranteed. The primary inspection path is the [three retained genuine case reports](../submission/evidence/judge-gallery/README.md), with recorded evidence, hypotheses, causal assessment, traces and usage. The [live dashboard](https://custodian-production-aa92298d.up.railway.app) separately shows actual platform state and preserved native history.

Fresh provider-backed qualification remains conditional on authorized safe capacity. This pass prioritizes retained-result access. External independent evaluation remains outstanding because the owner confirmed no new teammate-authored bundle is available.
