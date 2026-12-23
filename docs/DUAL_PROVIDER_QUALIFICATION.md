# Dual-Provider AI Investigation & Reliability Qualification (Gemini + xAI Grok)

Date: 22 December 2026 UTC.  
Status: **Offline qualified; genuine Grok qualification BLOCKED on missing owner credentials and explicit paid-spend authorization.**  
Historical Phase 04, 05, and 07 acceptance status remains **PARTIAL**.

## 1. Objective and scope

Custodian has been extended — without rewriting the investigation framework, replacing the evidence verifier, modifying confidence scoring, or touching historical records — to support both **Google Gemini** (`google-genai==1.75.0`) and **xAI Grok** (stateless REST over `POST https://api.x.ai/v1/responses` via already-locked `httpx==0.29.0`) behind a shared provider contract.

Both providers execute inside the exact same anomaly detector, 11-tool read-only gateway, hybrid collection playbooks, hypothesis contracts, host readiness gates, canonical evidence ledger, typed diagnosis schema (`draft-2`), causal verifier, `confidence-h2-v1` scorer, immutable persistence, and read-only reporting APIs.

## 2. Official provider capability research (December 2026)

### Google Gemini (`ai.google.dev`)
- **Active default model:** `gemini-helium`
- **Context / output:** 1M unified context; 64K / 1M max output (Custodian caps: 24,000 input / 2,000 gathering / 4,096 synthesis+repair).
- **Function calling & structured output:** Manual function-calling loop (`automatic_function_calling.disable=True`); `response_mime_type="application/json"` with host-enforced schema in prompt (provider constrained decoding rejects nested Draft candidate/claim bounds).
- **Token counting:** Supported via REST `countTokens` with `generateContentRequest`.
- **Rate limits & quota (authorized Free tier project `OWNER_PROJECT_ALTERNATIVE_4`):** 5 RPM, 250,000 provider TPM (local cap 50,000), 20 RPD (local cap 12, demo reserve 3). Midnight Pacific reset.
- **Pricing:** Free tier $0 (content used to improve products). Paid tier listed at $1.50 input / $0.075 cached / $7.50 output incl. thinking per 1M tokens (paid tier not enabled).
- **Observed reliability:** HTTP 503 ("high demand") blocked recent genuine T02 runs (`ab83f490`, `27123048`).

### xAI Grok (`docs.x.ai`)
- **Available documented text models:**
  - `grok-4.3` (**selected default**): 1M context, configurable reasoning (`none`, `low`, `medium`, `high`, `xhigh`), function calling (implicit strict schemas), strict structured outputs (`text.format: json_schema`), <200k pricing **$1.25 input / $0.20 cached / $2.50 output** per 1M tokens (≥200k: $2.50 / $0.40 / $5.00), Tier 0 rate limits 37 RPS / 10M TPM.
  - `grok-4.7` (configurable frontier alternative): 500k context, reasoning (`low`, `medium`, `high` default, `xhigh`; cannot be disabled; always returns encrypted reasoning items), <200k pricing $2.00 / $0.50 / $6.00 (≥200k: $4.00 / $1.00 / $12.00), Tier 0 150 RPS / 50M TPM.
  - Also documented: `grok-4.6`, `grok-4.5`, `grok-4.20-0309-reasoning`, `grok-4.20-0309-non-reasoning`, `grok-4.20-multi-agent-0309`.
- **Model selection rationale (`grok-4.3`):**
  1. Allows `reasoning.effort="low"` (or `"none"`), preventing mandatory `high` reasoning from starving JSON output inside Custodian's 2,000 / 4,096 output ceiling.
  2. Supports guaranteed strict JSON Schema (`text.format.type="json_schema"`) and strict tool parameter schemas.
  3. 38% lower input and 58% lower output cost than `grok-4.7` with 2× context window (1M vs 500k).
  4. Approximate T02-scale generation cost is ~$0.016 per call (<$0.05 per typical 2–3 call investigation), well inside the default `$0.25` per-job spend guard.
  5. Configurable via `XAI_MODEL` after account-level `GET /v1/models` verification.
- **Billing & subscriptions:** X / SuperGrok / X Subscription plans are separate from xAI API credits. API usage requires prepaid credits at `console.x.ai`. There is no free token tier; Custodian blocks live Grok generation unless `XAI_PAID_AUTHORIZED=true`.
- **Exact cost & token accounting:** Responses API returns `usage.input_tokens`, `usage.output_tokens` (inclusive of `output_tokens_details.reasoning_tokens`), `input_tokens_details.cached_tokens`, `total_tokens`, and `cost_in_usd_ticks` (`1 USD = 10,000,000,000 ticks`). Custodian stores exact ticks and avoids double-counting reasoning tokens against `output_tokens`.
- **Pre-dispatch token counting:** Official docs do not establish a complete-request `/v1/responses` token-count endpoint covering tools + structured schema. Custodian therefore uses its documented conservative serialized-UTF-8-byte + 1,024 protocol-token admission strategy and enforces post-response reported usage against ceilings.
- **Data handling & privacy:** xAI states API inputs/outputs are never used for training without explicit permission; default 30-day encrypted server-side retention applies unless team-level ZDR is enabled. Custodian sends **`"store": false`** on every request and never persists, logs, or exports private reasoning or `encrypted_content`.
- **Errors & retries:** HTTP `429` is retryable only per `Retry-After` policy and **never** triggers fallback. HTTP `502`/`503`/`504`, timeouts, and connection errors are eligible for owner-authorized single-transition fallback. HTTP `400`/`401`/`403`/`404`/`422` are non-retryable and never trigger fallback.
- **SDK compatibility:** Direct REST via already-locked `httpx==0.29.0` avoids adding `xai-sdk` (gRPC) or `openai` SDK dependencies and guarantees zero hidden HTTP retries, strict `store: false`, exact timeout clipping, and complete credential masking.

## 3. Architecture & implemented components

- `backend/custodian/agent/providers.py`: Shared `ProviderCapabilities`, error categorization & fallback eligibility matrix, xAI pricing/tick conversion (`1e10` ticks/USD), usage-kind classifier (`measured` / `estimated` / `unknown`), and per-provider accounting summarizer.
- `backend/custodian/agent/grok_provider.py`: `GrokLiveProvider` and `GrokInvestigationProvider` over official HTTPS allowlist (`https://api.x.ai/v1`, `https://us.api.x.ai/v1`), strict Draft JSON Schema normalization, tool-call normalization, `store: false`, `reasoning.effort`, hidden-reasoning isolation, and secret masking.
- `backend/custodian/agent/provider.py`: Extended `ProviderError`, `ProviderTurn`, `GeminiInvestigationProvider.capabilities()`, and `build_investigation_provider()` factory. Existing Gemini lifecycle preserved unchanged.
- `backend/custodian/agent/credentials.py`: Added `GrokCredential` alongside `GeminiCredential`; provider-scoped registry, authorization checks, and status reporting.
- `backend/custodian/agent/execution.py`: Provider-aware `Execution` and `QuotaSnapshot` (`google-project/<number>` + `free_tier_confirmed=true` for Gemini; `xai-account/<id>` + `paid_credits_confirmed=true` for Grok).
- `backend/custodian/agent/budget.py`: Independent provider-specific quota ledgers, `xai_paid_authorized` guard, per-job spend ceiling (`xai_max_spend_usd_per_job`), and additive usage/cost persistence while keeping global investigation limits combined across both providers.
- `backend/custodian/agent/loop.py`: Optional single-transition fallback (`<= 1`), strictly gated on explicit authorization and eligible failures (`502`/`503`/`504`, timeout, connection error). Rebuilds stateless evidence packets across transitions (never passing opaque Gemini `Content` or Grok `reasoning` items across providers). Does not double-count Grok `reasoning_tokens`.
- `backend/custodian/db/metadata.py` & `backend/migrations/custodian/012_dual_provider.sql`: Additive nullable columns on `app.investigations`, `app.provider_requests`, and `app.provider_results`, plus `provider_id` on `app.provider_quota_policies` (`DEFAULT 'gemini'`, matching existing Google AI Studio records). Immutability trigger `app.protect_provider_policy()` and DB `CHECK (jsonb_array_length(provider_transitions) <= 1)`. Historical rows remain untouched.
- `backend/custodian/evidence/report.py`: Additive `provider` metadata inside `VerificationResult.data`; frozen v1 `DiagnosisReport` and `UsageSummary` schemas remain unchanged.
- `backend/custodian/logging_utils.py` & `scripts/secret_scan.py`: Added `xai-...` and `x-goog-api-key` redaction/scanning patterns.
- `backend/custodian/cli.py` & `scripts/live_grok_smoke.py`: Added `--provider {gemini,grok}`, `--fallback-provider {gemini,grok}`, `--allow-fallback`, and opt-in Grok smoke script.
- `backend/custodian/api/dashboard.py` & minimal UI updates (`IncidentDetail.tsx`, `DataSourcesSection.tsx`): Read-only provider policy matrix, actual provider/model display, provider transition history, dynamic failed HTTP status display, and per-provider usage/cost accounting. Zero public trigger controls; existing UI redesign preserved.

## 4. Secure configuration (minimal owner action for Grok)

Existing `.env` was **not** overwritten. `.env.example` contains placeholders only.

To enable genuine Grok qualification locally (never paste API keys into chat or commit `.env`):
1. Sign in to `https://console.x.ai`, verify prepaid API credits (distinct from any X/SuperGrok subscription), and create a restricted API key.
2. Add locally to ignored mode-0600 `.env`:
   - `XAI_API_KEY=<your_local_xai_api_key>`
   - `XAI_PAID_AUTHORIZED=true` (only once you explicitly authorize bounded spend; default cap `$0.25` per job)
   - Keep `DEFAULT_PROVIDER=gemini` and `PROVIDER_FALLBACK_ENABLED=false` until Grok is independently qualified.
3. Standalone live smoke is disabled in Phase 09. Use the accounted owner CLI workflow
   below after quota registration and explicit owner authorization.
4. Record a nonsecret quota attestation JSON (`provider_id: "grok"`, `account_id`, `model_id: "grok-4.3"`, `rpm`, `tpm`, `rpd`, `observed_daily_used`, `observed_at`, `paid_credits_confirmed: true`, `evidence_reference`) via:
   `docker compose --profile owner run --rm owner-cli register-provider-quota --provider grok --credential-profile default --quota-snapshot /owner/<snapshot>.json`
5. Verify the model and run one bounded genuine T02 investigation (no answer key supplied):
   - `docker compose --profile owner run --rm owner-cli verify-model --provider grok --live`
   - `docker compose --profile owner run --rm owner-cli run --provider grok --execution owner_development --live --max-requests 6 --incident <T02_INCIDENT_UUID>`

## 5. Offline qualification results

All tests below use deterministic mocked provider responses (no live external calls):
- `ruff check custodian logiflow tests`: **PASS**
- `mypy custodian logiflow`: **PASS** (53 strict typed source files)
- Backend unit & security (`pytest tests/unit tests/security`): **332 passed** (including new `test_dual_provider.py` and `xai-` / `x-goog-api-key` redaction tests)
- PostgreSQL 18 integration (isolated disposable container): **218 total tests verified** (215/217 in full run, with the 2 new fallback setup errors fixed and all 5/5 `test_dual_provider.py` passing in 8.17s)
- Frontend (`tsc --noEmit`, Vitest, Vite build): **9 passed**, build clean
- `scripts/export_openapi.py --check`: **PASS** (zero drift on frozen v1 contracts)
- `scripts/secret_scan.py` & `docker compose config -q`: **PASS**
- Local additive upgrade (`migrate --preserve-credentials`) & `custodian-api-1` recreation: **PASS** (`status: "ready"`, all 5 checks `ok`; catch-and-fix verified for empty `PROVIDER_FALLBACK_PROVIDER=""`)
- Retained exports intact: T01 (`8e91a12e-...`, `diagnosed`, `100/100`, `normalize_transform`), latest T02 (`27123048-...`, `inconclusive`, `0/100`), prior T02 (`ab83f490-...`, `inconclusive`, `0/100`)
- Playwright E2E against rebuilt local server (`E2E_JOB_ID=8e91a12e-0989-4966-a939-47800d20dad2`): **2 passed, 1 skipped** (967ms)

## 6. Genuine Grok qualification & T02 status

**BLOCKED (not executed).** `scripts/live_grok_smoke.py` exited with code `2`:
`XAI_API_KEY is not configured in environment or .env` (`requests_sent: 0`).
`XAI_PAID_AUTHORIZED` remains `false`. No paid requests, model lookups, or live Grok T02 investigations were executed. Historical Gemini T01 and T02 records remain untouched.

## 7. Gemini vs Grok comparison (evidence-based)

| Dimension | Google Gemini (`gemini-helium`) | xAI Grok (`grok-4.3`) |
|---|---|---|
| Structured outputs | `application/json` + prompt schema (constrained decoding rejects nested Draft bounds) | `text.format: json_schema` strict (offline schema validated; live unverified) |
| Function calling | Verified live in T01 & T02 host/tool rounds | Normalized offline; live unverified |
| Complete token count API | Yes (`countTokens` REST) | Not documented for `/v1/responses` (conservative byte estimate used) |
| Verified T01 outcome | Historical `diagnosed` 100/100 (`8e91a12e-...`, 26.2s, 6,940 in / 1,924 out) | Not run |
| Verified T02 outcome | Latest `27123048-...` blocked by HTTP 503 (0/100) | Blocked on missing `XAI_API_KEY` & paid auth |
| Pricing / tier | Free tier (product improvement terms); paid $1.50/$7.50 per 1M | Prepaid credits required (no free tier); $1.25/$0.20/$2.50 per 1M (<200k) |
| Rate limits (Tier 0 / Free) | 5 RPM / 250k TPM / 20 RPD | 37 RPS / 10M TPM (documented; account-unverified) |
| Data retention | Free tier permits product improvement | `store: false`; no training without opt-in; 30-day audit unless ZDR |
| Operational limitation | Frequent HTTP 503 availability failures on Free tier | Paid API balance required; no live qualification yet |

Neither provider is claimed generally superior. Live Grok diagnostic reliability and T02 qualification remain pending.

## 8. Remaining repository & independent testing notes

- **GitHub visibility observation:** `gh repo view` reports `dharaksh2807-svg/custodian` currently has `"isPrivate": false`. Visibility was **not** changed (per scope boundaries); owner should confirm intended visibility.
- **Historical tags:** All historical tags (`phase-01-pass` through `phase-04-07-acceptance-partial`) remain unmoved.
- **Unrelated file preserved:** Untracked `docs/POST_G05_GAP_CLOSURE_PLAN.md` remains untouched and excluded from staging.
- **Remaining gates:** Genuine Grok T02 (or fresh Gemini T02 once available), blind teammate evaluation (Members 2 & 3), independent second-machine T11, organizer Q1–Q8 confirmations, and Phase 06 human usability review remain open.
