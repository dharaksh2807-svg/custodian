# Phase 05G resumed live native qualification

27 December 2026 IST. Resumed on `main` from commit `8b4b220bd5e352e4104d0f87c5ab5c4edbf512fa`
(`8b4b220`) after the Pacific quota rollover (`2026-12-27T08:00:00Z`, `America/Los_Angeles`).

## Summary disposition

- **Overall technical outcome:** `PARTIAL` — fresh Groq `default` capacity and model
  verification succeeded cleanly, and all `3` reproducible host/interface defects
  identified during execution were resolved and verified offline and against isolated
  PostgreSQL. Across all `13` bounded live `owner_development` runs executed against
  the three outstanding native incidents (`filtering`, `duplication`, `mapping`) on
  `groq/openai/gpt-oss-120b` (`reasoning_effort=low`, `8,000 TPM`), `0/3` reached
  `diagnosed` (all ended `inconclusive` at host fail-closed validation/budget gates).
- **Remediation & approvals:** `0` new remediation recommendations, assessments, or
  approval packages were generated because none of the `2026-12-27` native runs reached
  `diagnosed`. Retained historical diagnoses (`16` native, `46` imported),
  recommendations (`34`), assessments (`26`), immutable approval packages (`25/25`
  `not_applied`), and human decisions (`18/18` `not_applied`) remain preserved intact.
- **Reserves & boundaries:** `demo_spent = 0` across all providers; `3`-request demo
  reserves and the `24,000`-token Groq demonstration provision remain untouched;
  `independent_used = 14/14` unchanged; read-only source access (`custodian_reader`),
  `not_applied` status, single-editor `main`, no paid services, no credential switching,
  no deployment, and no remediation execution were preserved throughout.

## Owner capacity and model verification

- Reconciled a cross-day deadlock where `app.model_verifications` (24-hour TTL) had
  expired alongside the daily snapshot rollover: `verify_capacity` previously failed
  with `model_not_verified` while `verify-model` required an active snapshot unless
  `owner_verification=True` was enabled.
- Updated [`capacity_probe.py`](file:///Users/dharaksh/Projects/Custodian/backend/custodian/agent/capacity_probe.py)
  and [`groq_provider.py`](file:///Users/dharaksh/Projects/Custodian/backend/custodian/agent/groq_provider.py)
  so `verify_capacity` re-verifies expired configured models for `owner_development`
  before reserving the `generate` preflight, and records failed model lookups in budget
  accounting.
- Live preflight succeeded on `groq` (`default` profile, `groq-org/org_01m3d4s898epes8g4hehr0vemf`):
  - `model_lookup` `abce5b68-95b0-4578-b69b-ac6403d81617`: `ok` (`groq/openai/gpt-oss-120b`).
  - `generate` `421211b4-d466-4222-b98b-80a930d65f28`: `ok` (`74` input, `16` output /
    `5` reasoning, `90` total tokens, policy `bf6cd6bb-38a0-4f70-80c9-b58a365eb2d9`,
    headers `x-ratelimit-limit-requests=100`, `x-ratelimit-remaining-requests=99`,
    `x-ratelimit-limit-tokens=8000`, `x-ratelimit-remaining-tokens=7798`).

## Material reproducible defects fixed

1. **Preflight rollover deadlock:** Fixed in
   [`capacity_probe.py`](file:///Users/dharaksh/Projects/Custodian/backend/custodian/agent/capacity_probe.py),
   [`groq_provider.py`](file:///Users/dharaksh/Projects/Custodian/backend/custodian/agent/groq_provider.py),
   and [`test_capacity_probe.py`](file:///Users/dharaksh/Projects/Custodian/backend/tests/unit/test_capacity_probe.py).
2. **Mapping input token overrun & duplicate gathering queries:** Baseline `mapping`
   run `a39f452b` exceeded Groq's `4,928`-token input budget (`0` calls,
   `output_budget_insufficient`) due to duplicate `get_quality(rule_codes=["mapping"])`,
   redundant `get_metrics(output_count)` on `invalid_sequence_rate`, duplicate
   `start_at == window_start` queries, and verbose schema/encoding text. Fixed in
   [`framework.py`](file:///Users/dharaksh/Projects/Custodian/backend/custodian/agent/framework.py)
   (`hybrid-v7`),
   [`loop.py`](file:///Users/dharaksh/Projects/Custodian/backend/custodian/agent/loop.py),
   [`groq_provider.py`](file:///Users/dharaksh/Projects/Custodian/backend/custodian/agent/groq_provider.py)
   (`groq-chat-httpx-v4`),
   [`diagnostic.py`](file:///Users/dharaksh/Projects/Custodian/backend/custodian/agent/diagnostic.py),
   [`test_framework.py`](file:///Users/dharaksh/Projects/Custodian/backend/tests/unit/test_framework.py),
   and [`test_hybrid.py`](file:///Users/dharaksh/Projects/Custodian/backend/tests/integration/test_hybrid.py),
   reducing `mapping` prompts to `3,946–4,096` actual input tokens.
3. **Provider schema error paths & temporal/choice disambiguation:** Groq HTTP 400
   `json_validate_failed` responses previously dropped their JSON pointer (`path=[]`),
   and mixed `o`-IDs into `temporal` caused schema rejections, while alphabetical
   `TIME_FIELDS` ordering assigned smaller `t`-IDs to `end`/`bucket_end` than
   `start`/`bucket_start`. Added bounded `_schema_error_path` extraction in
   [`loop.py`](file:///Users/dharaksh/Projects/Custodian/backend/custodian/agent/loop.py),
   disjoint `t0..tN` `DiagnosticTimeChoice` enums, chronological `TIME_FIELD_ORDER`, and
   trimmed `"rule_code"` noise from `quality` choices in
   [`diagnostic.py`](file:///Users/dharaksh/Projects/Custodian/backend/custodian/agent/diagnostic.py)
   (`diagnostic-references-v15`), plus concise causal/repair guidance in
   [`prompts.py`](file:///Users/dharaksh/Projects/Custodian/backend/custodian/agent/prompts.py)
   (`investigation-v32`), covered by unit tests in
   [`test_diagnostic_interface.py`](file:///Users/dharaksh/Projects/Custodian/backend/tests/unit/test_diagnostic_interface.py)
   and [`test_groq_provider.py`](file:///Users/dharaksh/Projects/Custodian/backend/tests/unit/test_groq_provider.py).
   In `v32`, HTTP 400 `provider_output_invalid` failures and inverted timestamps
   dropped to `0/3`.

## Executed live native investigations (`2026-12-27`, `groq/openai/gpt-oss-120b`)

| Incident | Investigation ID | Prompt | Terminal code | Reqs | Input / Output / Total tokens | Model diagnostic errors |
| --- | --- | --- | --- | ---: | --- | --- |
| Filtering (`099421f1`) | `b7ceafd0-64a6-4a65-9d08-3bceb953e8d2` | `v27` | `invalid_draft` | 2 | `7948 / 1605 / 9553` | `unbound_causal_origin`, `unbound_causal_origin` |
| Duplication (`48266776`) | `f93c8426-5f5f-4210-9d0b-45ec234e2c67` | `v27` | `verification_inconclusive` | 1 | `4210 / 433 / 4643` | Model abstained (`change` claim gap) |
| Mapping (`863a1e41`) | `a39f452b-6069-43ff-8999-3bdf50d0edda` | `v27` | `output_budget_insufficient` | 0 | `—` | Token budget exceeded before call (`8` tools) |
| Mapping (`863a1e41`) | `8d820125-7208-4086-bb2f-4ff277e59c10` | `v28` | `invalid_draft` | 2 | `8087 / 1712 / 9799` | `incomplete_alternative`, `incomplete_alternative` |
| Filtering (`099421f1`) | `d4536f40-16d2-4258-bd30-3730b7e155fc` | `v28` | `provider_output_invalid` | 2 | unmeasured (`2` HTTP 400s) | Temporal `o`-ID rejected (`provider_output_invalid` x2) |
| Duplication (`48266776`) | `04ce460a-a784-45ce-9f72-9c2b5580382b` | `v28` | `provider_output_invalid` | 2 | unmeasured (`2` HTTP 400s) | Temporal `o`-ID rejected (`provider_output_invalid` x2) |
| Mapping (`863a1e41`) | `748dbc74-c4d2-4ca6-9f59-e70c2bff1b82` | `v29` | `invalid_draft` | 2 | `8077 / 1583 / 9660` | `unbound_causal_origin`, `unbound_causal_origin` |
| Mapping (`863a1e41`) | `36399af8-a633-4cd0-b2bc-914c1abe07db` | `v30` | `output_budget_insufficient` | 1 | `4096 / 877 / 4973` | `incomplete_alternative`; Turn 2 estimated `5005 > 4928` |
| Filtering (`099421f1`) | `6a28fe86-9658-4530-97c0-10f28014fa76` | `v31` | `invalid_draft` | 2 | `3848 / 948 / 4796` | `provider_output_invalid` (repaired path), `too_short` (`limitations`) |
| Duplication (`48266776`) | `dc9e5720-a8ef-44fc-afd1-8ed48fd32d96` | `v31` | `invalid_draft` | 2 | `8185 / 1754 / 9939` | `unbound_causal_origin`, `too_short` (`limitations`) |
| Filtering (`099421f1`) | `46955932-4c79-4b03-af3b-c9161dda6e24` | `v32` | `invalid_draft` | 2 | `7522 / 1580 / 9102` | `unbound_causal_origin`, `too_short` (`limitations`) |
| Duplication (`48266776`) | `927cccae-2e2c-48ce-9ece-bd7d4cec6db7` | `v32` | `invalid_draft` | 2 | `8150 / 1835 / 9985` | `incomplete_alternative`, `too_short` (`limitations`) |
| Mapping (`863a1e41`) | `44470260-6435-4419-9ea0-60572fdb13e7` | `v32` | `invalid_draft` | 2 | `8116 / 1699 / 9815` | `unbound_causal_origin`, `too_short` (`limitations`) |

## Remaining limitations & provider accounting

- **Model capability limitation under configured Groq free tier:** With
  `openai/gpt-oss-120b` (`reasoning_effort=low`, `8,000` TPM / `4,928`-token input
  cap), Groq's strict `json_schema` strips `minItems` and repair packets pass
  `{code, path}` without `expected` prose. On Turn 2 repair, `5/5` runs across
  `v31` and `v32` emitted `"limitations": []` (`too_short`), alongside semantic
  binding errors (`other_window` refs `6`/`9`, swapped adjacent `quality` rows,
  `total` instead of `violations`, missing `missing_evidence` in duplication, and
  `filtering` misattribution on `mapping-v32`).
- **Provider ledger (`2026-12-27`, `America/Los_Angeles`):**
  - Groq `default` (`owner_development`, `openai/gpt-oss-120b`): `24 / 100` daily
    operations used (`1` `model_lookup` ok + `18` `generate` ok totaling `82,355`
    measured tokens + `5` `generate` errors reserving `40,000` conservative tokens),
    `122,355 / 200,000` conservative TPD (`53,645` development tokens remaining
    outside the `24,000`-token demo provision), `73` development requests remaining
    outside `3` protected demo requests, `demo_spent = 0`.
  - Gemini `default`: `0` requests used (`available = 0`, `demo_spent = 0`).
  - xAI Grok `default`: `0` requests used (`paid_authorized = false`, `demo_spent = 0`).
- **Verification and release readiness:** Local static/unit/frontend gate (`make check`)
  and all three isolated PostgreSQL CI matrix groups (`140 + 43 + 122 = 305`
  integration tests) pass after the final code edit (re-run after final docs/AGENTS
  edits before push). Hackathon core-workflow readiness remains **conditional** on
  disclosed model/capacity limitations; production deployment and automated execution
  remain out of scope and unauthorized.

Measured records and digests are stored in
[level2-phase05g-resumed.json](file:///Users/dharaksh/Projects/Custodian/docs/evidence/level2-phase05g-resumed.json).
