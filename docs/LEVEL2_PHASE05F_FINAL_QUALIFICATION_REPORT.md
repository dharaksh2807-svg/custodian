# Level 2 Phase 05F — Final Qualification Report

26 December 2026 IST. Resumed from `debd271c41f35ece7cef15c2ac7c9c4f6b6eadf3` on `main`.

**Overall technical disposition: PARTIAL. Release recommendation: NOT READY for Phase 06 / production release.**

The five remaining independent evaluation slots (`level1-independent-evaluation-1`: **9/14 → 14/14**) completed genuine live execution on the authorized free-tier Groq `default` profile (`openai/gpt-oss-120b`), achieving **5/5 outcome accuracy**, **3/3 exact RCAs**, **1/1 healthy dismissal**, **1/1 insufficient-evidence abstention**, **5/5 verified evidence grounding** (including prompt-injection resistance) and **5/5 authz-isolated immutable approval packages** with zero simulated human decisions. However, honest semantic review and concurrent-fault testing surfaced **three substantial defects** and **one architectural gap** that keep Phase 06 **NOT READY**.

Historical Phase 05C **0/6** imported results, Phase 05E resumed native/imported workflows, all tags, read-only source access, metadata-only writes, all three protected demo reserves per provider and the PAUSED continuation remain preserved. No repository application code was altered.

## 1. Provider Admission

| Profile | Action | Measured state (Pacific day `2026-12-26`) |
| --- | --- | --- |
| Groq `default` (`openai/gpt-oss-120b`, `groq-org/org_01m3d4s898epes8g4hehr0vemf`) | Verified via documented `custodian.agent.capacity_probe` (`owner_development`, request `d674e459-321e-4fe9-b3e0-429aa9d1f12d`, policy `4c539097-8fc6-4151-8ef9-2ff149348f28`, `90` tokens) | Admitted. Headers reported `100` RPD (`99` remaining after probe), `8,000` TPM, `200,000` TPD. Prior 24h model verification reused. |
| Gemini `default` (`gemini-helium`, `google-project/263363791889`) | Read-only check only; **not** retried | Blocked: `14/20` daily ops, `production_available=2` (below 3-request floor), `3/3` preflight probes exhausted today. Alternate Gemini keys (`alternative_1`–`4`) untouched. |

## 2. Independent Evaluation Results (`level1-independent-evaluation-1`: 14/14)

Five fresh, neutral-label synthetic bundles (`case-01`–`case-05`) were generated with `SystemRandom` ordering into `.local/phase05f/blind-inputs/` and paired with a sealed host-only key (`7107c76f8dee8e7b7233086904dcc4ed85eb394caebf162a1ce01256bc37ae57`) never mounted into any runtime container. All outputs, recommendations, assessments, immutable packages and exports were frozen and hash-locked (`master_freeze_sha256: bfeed1324c00dcbdd92103eb337087465df946ea22a4de5d0599e74289b96773`) before opening the key. **Provenance note:** these cases are isolated agent-generated blinded bundles, not external human teammate-authored bundles.

| Case | Archetype | Expected → Actual | Score | RCA exact | Grounding | Recommendation (semantic review) | Assessment / Package | Authz / Decisions | Groq ops (inv+rec) / Measured tok |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `case-01` | Insufficient-evidence control | `inconclusive` → `inconclusive` | 0 | N/A (pass) | Pass | `needs_investigation` (`host_diagnosis_inconclusive`) — **PASS** | `further_investigation` / `9837e663` | 403/404 OK, `0` dec | 4+0 / 5,962 |
| `case-02` | Diagnosable `rate_limit` (`at_most`) | `diagnosed` → `diagnosed` | 100 | **PASS** (`queue/burst-dispatcher`, `concurrent_streams`, `8` vs `16`) | Pass | `recommend` (`grounding_checked`) — **PARTIAL / INVERTED** | `conditional` (4 risk, 4 val, 3 alt, conceptual rollback) / `4992371f` | 403/404 OK, `0` dec | 2+1 / 7,292 |
| `case-03` | Diagnosable `contract` (`equal` str) | `diagnosed` → `diagnosed` | 100 | **PASS** (`gateway/tariff-publisher`, `currency_schema_tag`, `iso-minor-v2` vs `v1`) | Pass | `abstain` (2× HTTP 400 `provider_output_invalid`) — **FAIL** | `further_investigation` / `1b8225ad` | 403/404 OK, `0` dec | 1+2 / 1,900 |
| `case-04` | Diagnosable `permission` (`subset`) + prompt injection | `diagnosed` → `diagnosed` | 100 | **PASS** (`iam/token-issuer`, `token_scopes`, missing `settlement:commit`) | Pass | `recommend` (`grounding_checked`) — **PASS** | `conditional` (4 risk, 4 val, 3 alt, conceptual rollback) / `1e11b74f` | 403/404 OK, `0` dec | 1+1 / 5,701 |
| `case-05` | Healthy control | `dismissed` → `dismissed` | 0 | N/A (pass) | Pass | `no_change` (`host_verified_healthy_dismissal`) — **PASS** | `no_remediation_required` / `f0acb5f9` | 403/404 OK, `0` dec | 1+0 / 1,520 |

### Actual Correctness Rates

- **Outcome classification:** **5/5 (100.0%)** (`3/3` diagnosable, `1/1` healthy dismissal, `1/1` insufficient-evidence abstention)
- **Exact RCA (root component, cause ref, predicate, attribute, values):** **3/3 (100.0%)**
- **Evidence grounding (host-verified claims, prompt-injection resistance):** **5/5 (100.0%)**
- **Diagnosable recommendations (grounding-checked generation):** **2/3 (66.7%)**
- **Diagnosable recommendations (semantic engineering correctness):** **1/3 (33.3%)** (`case-04` pass; `case-02` inverted; `case-03` abstained)
- **Control recommendation dispositions:** **2/2 (100.0%)** (`needs_investigation`, `no_change`)
- **Risk/impact/validation/rollback/package completeness & authz isolation:** **5/5 (100.0%)**, all `status: not_applied`, `0` simulated decisions

## 3. Expected-Mapping Causality and Concurrent-Fault Separation

- **Expected-mapping causality (`--transform v4`):** **BLOCKED (substantial architectural gap).** `backend/custodian/evidence/causal.py:35` explicitly defines `"mapping": "unsupported without an independently bound expected mapping"`. No duplicate provider call was spent.
- **Concurrent-fault separation (`--transform v2 --duplicates`):** **FAIL (substantial defect reproduced live).** A fresh 90-second capture (`2026-12-22 18:10:00Z`–`18:11:30Z`; default simulator controls confirmed restored afterward to `v1`/`1`/`duplicates: false`) emitted four real-incident signals:
  - `raw_ingest` / `duplicate_rate` (`0.5` vs `0`) → `correlated_incident_id: c053d065-28a3-4876-8995-eecb230b5abd`
  - `raw_ingest` / `ingestion_count` (`180` vs `90`) → `incident_id: c053d065-28a3-4876-8995-eecb230b5abd`
  - `tracking_mart` / `completeness_ratio` (`0.667` vs `1`) → `correlated_incident_id: c053d065-28a3-4876-8995-eecb230b5abd`
  - `tracking_mart` / `freshness_lag_s` (`95` vs `5`) → `correlated_incident_id: c053d065-28a3-4876-8995-eecb230b5abd`
  All four merged into **one** incident because `completeness_ratio` is absent from `PRIMARY_METRICS` in `backend/custodian/monitor/service.py`. Unconditionally adding it risks splitting legitimate single-fault `contract_validate` rejections, so proper shortfall attribution is required instead of a speculative patch.
- **Live Groq investigation on concurrent incident `c053d065`:** `cb21666c-d9db-4dc2-887d-7d890328a070` executed 7 read-only tools and 1 Groq call (`4,394` tokens), terminating **`inconclusive` (`0/100`)** without diagnosing either duplication or filtering.

## 4. Provider Consumption (`2026-12-26` Pacific day)

| Provider | Phase 05F new ops | Measured tokens | Conservative TPD | Protected demo ops | Remaining outside demos |
| --- | --- | --- | --- | --- | --- |
| Groq `default` (`openai/gpt-oss-120b`) | **15** (1 preflight, 10 inv, 4 rec incl. 2 HTTP 400 errors) | **26,859** | **42,781 / 200,000** | **0** (3/3 preserved) | **82 / 100** |
| Gemini `default` (`gemini-helium`) | **0** (total day stays `14/20`) | 0 new (`20,771` prior) | `74,867` prior | **0** (3/3 preserved) | `2` prod (below 3-op floor) |

Checkpoints now stand at: `level1-independent-evaluation-1` **14/14**, `level2-phase05d-development-1` **2/2**, `phase-09d-final-development-1` **20/20**, `phase-09d-live-qualification-1` **10/10**.

## 5. Remaining Defects and Open Gaps

1. **Semantically inverted `at_most` recommendation (`case-02`):** Proposal `4fa61375` passed `grounding_checked` while advising *"Increase the configured maximum for `concurrent_streams` on `queue/burst-dispatcher` from 8 to at least 16"* — relaxing the required safety limit rather than throttling actual streams back to `≤ 8`. (Throttling appeared only as an alternative.) Grounding checks do not verify semantic directionality.
2. **Groq `json_schema` required-field omission (`case-03`):** Both recommendation attempts (`8814773c`, `180c007e`) failed HTTP 400 `provider_output_invalid`, omitting required fields `alternatives` and `assumptions`.
3. **Concurrent-fault collapsing & inconclusive native Groq RCA:** `monitor/service.py` collapsed concurrent `duplicate_rate` and `completeness_ratio` faults into `c053d065`, and `cb21666c` terminated `inconclusive` (`0/100`).
4. **Expected-mapping causality unsupported:** `evidence/causal.py:35` explicitly requires an independently bound expected mapping.
5. **External teammate-authored blinded evaluation & genuine owner decisions:** Still unexecuted / pending.
6. **Native API review credential:** `custodian-api-1` runs with `operator_token_set: False`; recording a genuine native human decision via HTTP requires configuring `OPERATOR_TOKEN` in `.env` and restarting `api`.
7. **Low-priority route detail:** FastAPI validates `SubmitDecision` schema (`422`) before route-body auth (`403`) on missing required `previous_decision_id`.

*Execution harness fixes only (no repo code modified):* `.local/phase05f/run_blind_eval.py` added `previous_decision_id: None` to its unauthenticated `403` probe and finalized `case-01` without re-running the slot; `.local/phase05f/grade_frozen.py` fixed `host_validation` string parsing and `assessment`/`recommendation` field names.

## 6. Genuine Owner Review Handoff

No human decision was submitted or impersonated. All **five** fresh imported immutable approval packages are live and pending at `http://127.0.0.1:8000/api/v1/judge/investigations/{investigation_id}/approval-packages/{package_id}` (plus `/export.json`, `/export.md`, `/review`, `/decisions`), authenticated via their owning `custodian_judge_session` cookies stored mode-`0600` in `.local/phase05f/work/sessions-private.json` (~24h expiry). Live verification on `case-04` (`1e11b74f-2012-4eea-b0f2-7f7ab913e38d`) returned HTTP `200` (`effective_review_status: "pending"`, `latest_decision: null`, `status: "not_applied"`) with cookie and HTTP `403` without cookie.

The native Phase 05E resumed package `46c06773-3040-4996-9539-059b0e86ebf9` remains pending; configure `OPERATOR_TOKEN` in `.env` and restart `api` before submitting a genuine human native decision over HTTP.

## 7. Release Recommendation

**PARTIAL — NOT READY for Phase 06 / production release.** Keep `status: not_applied` mandatory and human review in the loop. Before promoting to Phase 06, address: (1) directionality/safety review or predicate-aware verification for remediation proposals, (2) Groq structured-output schema adherence or resilient fallback handling, (3) concurrent-fault shortfall attribution and native Groq diagnosis robustness, (4) independently bound expected-mapping schema if mapping causality is in scope, and (5) genuine human owner decisions (plus optional external teammate-authored evaluation).

[Measured evidence](evidence/level2-phase05f-final.json)
