# Level 1 measured usage declaration

23 December 2026. Values below are read from retained metadata, with scope separated
between this release-preparation session and historical investigations. Account and
project identifiers are omitted from this shareable declaration.

## Phase 09B preparation

This session issued zero live provider requests and added zero native tool-ledger calls.
The native ledger remains at 101 request reservations, 234 tool calls and zero protected
demo requests consumed. The two new synthetic CLI samples use ten snapshot operations
in total, outside the native ledger. Tests may repeat those deterministic operations.
They incur zero provider operations. Three protected demo requests remain reserved.

The owner CLI's current Groq capacity view reports an attested daily cap of 100, used
capacity of 17, a reserve of three and 80 available outside that reserve. This is a
point-in-time ledger calculation in the America/Los_Angeles quota day. It is not live
quota discovery or approval to execute. Earlier checkpoint ceilings and a fresh bounded
owner decision still govern live qualification. The original continuation stays PAUSED.

## Accepted retained investigations

| Record | Model and prompt | Requests | Tools | Known input | Known output | Known total |
| --- | --- | --- | --- | --- | --- | --- |
| T01 `8e91a12e…` | Gemini `gemini-helium`, `investigation-v13` | 3 | 6 | 6,940 | 1,924 | 8,864 |
| T02 `1b519247…` | Groq `openai/gpt-oss-120b`, `investigation-v21` | 1 | 8 | 4,931 | 1,103 | 6,034 |

T01 has one count operation, one failed generation and one measured successful generation.
Its known totals cover the successful response. Usage for the failed generation remains
unknown. Legacy provider/model identity is preserved through the export's provider
accounting projection because newer job identity columns are null on this older record.
T02 has one measured generation with 80 reasoning tokens included in its 1,103 output
tokens. Its reported free-tier estimated cost is zero. Neither record establishes a
complete billable-token total for all historical development activity.

## Historical request ledger

| Provider/model | Operation | Requests | Unknown total usage | Known input | Known output | Known total |
| --- | --- | --- | --- | --- | --- | --- |
| Gemini `gemini-helium` | generation | 54 | 9 | 326,128 | 31,022 | 392,651 |
| Gemini `gemini-helium` | token counting | 22 | 22 | unknown | unknown | unknown |
| Gemini `gemini-helium` | model lookup | 6 | 6 | unknown | unknown | unknown |
| Gemini `gemini-helium` | historical reservation | 4 | 4 | unknown | unknown | unknown |
| Groq `openai/gpt-oss-120b` | generation | 14 | 6 | 41,310 | 10,354 | 51,664 |
| Groq `openai/gpt-oss-120b` | model lookup | 1 | 1 | unknown | unknown | unknown |

Gemini's known generation total includes 35,501 separately reported thinking tokens.
Groq's known output already includes its 2,975 reported reasoning tokens. Known sums
exclude unknown usage. Counting results, reservations and measured generation usage
remain distinct. The four historical reservations have no provider-result row.
Reported/attested capacity can include provider activity outside this local ledger.

## External services and reproduction

Gemini uses the official `google-genai` SDK. Groq and xAI use the existing bounded HTTP
adapters. Each exported job retains its actual model, prompt and configuration evidence.
Local PostgreSQL, Docker/Compose and the SPA support runtime execution. GitHub hosts the
public source and CI. Public package registries support installation. The optional
xAI adapter has no genuine generation qualification. Portable snapshot execution is
local and deterministic. Phase 09B performs no external model dispatch of sample data.

Machine-readable measured usage is in
`.local/submission-phase09b/usage-declaration.json`, with accepted reports, traces and
provider-operation detail. That package retains actual unknown values and historical
records. Hidden-case results, independent teammate testing and new genuine external
AI qualification remain unexecuted.
