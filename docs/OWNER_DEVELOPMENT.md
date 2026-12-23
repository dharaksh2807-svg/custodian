# Local owner execution and provider quotas

## Consolidated checkpoint, 22 December 2026

The latest fresh T02 used four provider operations after one required model lookup.
Both synthesis generations returned HTTP 503. Five SDK operations are accounted, with
one unattributed UI operation conservatively reserved against the aggregate eight.
The latest ledger retains eleven development requests outside all three demo requests.
Only two checkpoint operations are safely usable, below the unchanged three-request
admission floor. No further live attempt is admitted. Hybrid-v4 exact-request count
reuse has offline qualification. The original continuation remains PAUSED with identity,
time, prompt and target thread preserved. Earlier quota counts below are historical.
[Complete current evidence and limits](LEVEL1_COMPLETION_REPORT.md)


## Latest hybrid acceptance

The owner authorized the hybrid framework and one genuine T01 after offline qualification
and fresh quota verification. The read-only AI Studio overview showed ten rolling-day
requests, all accounted for by six requests on 20 December at 13:00 UTC-8 and four at
23:00 UTC-8. Current-day usage was zero, corroborated by a zero current-day chart bucket
and Helium RPD display. Free-tier limits remain five RPM, 250,000 provider TPM and twenty
RPD. The local TPM safeguard remains 50,000. The append-only current-day snapshot and
ledger qualified seventeen development requests outside three demo requests. Existing
model qualification was reused.

T01 `98be1e25-fda4-4b25-aebb-037dc93b91f5` passed independent acceptance in 6.771286
seconds with six read-only tools and one generation. It reports 5,759 input, 1,714 output
and 7,473 total tokens, with thinking usage unknown. Sixteen development requests and
all three demo requests remain. T02 and all historical accounting remain preserved.
The continuation remains PAUSED with original identity/time/thread to prevent duplicate
execution. Release and conditional Phase 05 sequencing follow the exact-commit CI/tag
gate in `PHASE_04_ACCEPTANCE_REPORT.md`. See `INVESTIGATION_FRAMEWORK.md`.

## Earlier targeted remediation disposition

The owner authorized a bounded gathering/RPM correction and exactly one further
alternative_4 attempt. Fresh current-day-covered AI Studio evidence and the ledger
confirmed eleven development requests outside three demo requests. Existing model
qualification was reused. Job `3b7d6b3e-8ead-4d25-ae29-b27cb799d5d3` used four requests
and returned an unverified candidate that failed independent T01 acceptance. The ledger
now leaves seven development requests and all three demo requests. Accepted T02 and
historical accounting remain preserved. The continuation is PAUSED with original
identity/time/thread and updated actual stop instructions. Post-attempt coverage
forwarding and truncated-gathering fail-closed fixes have offline qualification only.
Read `G04_GATHERING_REMEDIATION.md`. Every historical quota snapshot remains retained.

## Earlier overnight disposition

The owner explicitly authorized the new fixed profile alternative_4 for project OWNER_PROJECT_ALTERNATIVE_4. UI project/key association, Free tier and current-day-covered usage were verified, its snapshot registered and one accounted model lookup confirmed Helium. The single T01 attempt ended inconclusive, leaving G04 PARTIAL. Six external requests were used including that lookup. The captured ledger retains eleven development requests and three protected demo requests. The existing continuation is PAUSED with identity/time/thread preserved to prevent a duplicate attempt. No retry or profile switch is authorized by unused capacity. Read `OVERNIGHT_EXECUTION_REPORT.md` for the blocker and owner decision. Earlier ACTIVE/default-profile continuation statements below describe historical plans.

## Approved 300/60 budget qualification

The owner approved 300-second jobs and sixty-second provider generation timeouts, clipped to remaining deadline with the original cancellation/persistence reserve. Migration 009 records new immutable job policy and leaves historical limits unchanged. All other quotas, requests, tools, tokens, output/thinking and demo protections are preserved. The existing continuation uses this policy only when `.local/budget300-review/qualification.json` records PASS and actual owner CLI runtime/migration checks agree. Any failed or pending check stops live acceptance. See `INVESTIGATION_BUDGET_QUALIFICATION.md`. Earlier 90/30 recommendation paragraphs below describe the prior review and are superseded by this explicit approval after qualification.

## Post-recovery operational preflight

The owner-approved retention horizon is now 168 logical hours. The two-million-row admission ceiling, decimal four-billion-byte source-database ceiling, 64 MiB reserve and 80%/90% warnings remain enforced. Before the existing 13:45 IST T01 continuation, verify health, three fresh complete windows, logical age, raw/pending/projected rows and source/storage headroom in the actual acceptance environment. Inspect metadata allocation, WAL and host free space separately. Preserve accepted T02 and all quota/accounting history. See `RETENTION_AMENDMENT_REPORT.md` for measured preservation and operating projections.

The supplied detailed statement and `REQUIREMENTS_RECONCILIATION.md` identify material requirements gaps. The proposed 300-second investigation and sixty-second provider timeout require explicit further approval. Current policy ceilings stay 90/30. The ordinary disabled API retains its configured twenty-second timeout, while the scheduled owner CLI's existing architecture override uses thirty seconds. Preserve the original quota preflight and repeated-failure stop rules. After G04 release, existing Phase 05 Task 2 is next. Owner review of the matrix precedes any additional implementation that changes Phase 05 scope. Phase 06 remains unauthorized.

Phase 04 supports `production`, `owner_development` and `protected_demo` execution.
Production is the default across the API, coordinator and CLI. Owner development has
no application daily request-count limit. Every live execution shares project-scoped
provider accounting, request/token safeguards, concurrency controls and demo protection.

## Production and provider allowances

The production daily configuration remains `GEMINI_DAILY_CAP=12`, with the existing
three-request protected reserve and nine ordinary production request slots. Only new
production usage consumes those production slots. Earlier usage retains the additive
`legacy_shared` classification and continues charging the old production allowance.
Prior request values, results and timestamps remain immutable.

Provider allowance is a separate constraint across all execution classes. Unknown projects
share `legacy-unverified`, conservative 5 RPM / 50,000 TPM / 12 daily safeguards and a
three-request demonstration reserve. Owner development requires a current verified provider
capacity snapshot. After enrollment it can exceed the application production allowance
within the provider's verified capacity. All classes retain the eight-request, twelve-tool,
ninety-second per-investigation limits and existing token targets.

Request reservations persist before dispatch and survive failures and restarts. Reported
usage and reservation estimates remain separate. Metadata lookups have their own operation
classification. They count conservatively toward provider capacity unless the supplied
provider evidence establishes a different accounting rule. Both types always remain in
the shared request ledger. RPM throttling conservatively includes metadata HTTP requests.

## Owner authorization

The offline migration service enrolls one numeric OS owner UID from the private `.env`
setting `CUSTODIAN_OWNER_UID`. UID 65532 is reserved for the API and rejected by setup, offline enrollment and owner authorization. Bootstrap and additive migrations use the same enrollment checks. The simulator keeps UID 1000 and ownership of retained state volumes. The runtime metadata login has SELECT-only access to this
authority. Re-enrollment with a different UID fails closed. The owner CLI compares the
process's effective OS UID with that enrolled authority before creating owner jobs,
selecting alternative credentials, recording quota evidence or reserving owner requests.

The optional Compose `owner-cli` profile runs as that configured UID. It exposes no ports
and receives only reader, metadata and Gemini configuration. The ordinary API container
runs as reserved UID 65532 and receives no alternative credential or enrollment
setting. Public request contracts reject execution and credential overrides. The background
worker claims production jobs through its default execution context. Job execution class,
credential profile and provider scope become immutable at enqueue time.

This boundary trusts the local OS owner and administrators who can control Docker or read
its private environment. No public owner authentication route is introduced.

```sh
# In the ignored mode-0600 .env, set CUSTODIAN_OWNER_UID to the output of id -u.
docker compose build api migrate
docker compose run --rm migrate
# Pure accounting reads. These commands make zero provider API calls.
docker compose --profile owner run --rm owner-cli quota
docker compose --profile owner run --rm owner-cli quota --execution owner_development
```

The validation environment uses the same owner UID and original persistent metadata
ledger, with a reader connection to `phase04-source` on its existing local network.
Its wrapper/configuration and retained source captures are under `.local/phase04-review/`.
Fresh source observations are required before live execution.

## Required Google AI Studio evidence

Before live acceptance, supply these nonsecret details for the selected credential profile.

| Field | Required information |
|---|---|
| `project_number` | Canonical numeric Google project number used to identify the quota scope |
| `model_id` | The existing verified `gemini-helium` model |
| `rpm`, `tpm`, `rpd` | Actual project/model limits shown in AI Studio |
| `observed_daily_used` | Current project-wide daily usage, including other clients |
| `observed_at` | Time of the usage snapshot with timezone, within the current Pacific quota day |
| `free_tier_confirmed` | Must be true, supported by the displayed billing/free-tier state |
| `metadata_counts_toward_quota` | Keep true unless provider evidence establishes exemption for metadata lookups |
| `evidence_reference` | Reference to the owner's quota capture or supplied verification details |

The snapshot records an owner attestation and its evidence source.
Store these fields as JSON in ignored `.local/owner/provider-quota.json`. Its values must
come from the actual project. No API key belongs in that file. Snapshot registration is
an offline metadata operation and consumes zero live provider requests.

```sh
docker compose --profile owner run --rm owner-cli register-provider-quota \
  --quota-snapshot /owner/provider-quota.json
# Run only after provider capacity and fresh source evidence are ready.
docker compose --profile owner run --rm owner-cli run --live \
  --execution owner_development --incident INCIDENT_UUID
```

The capacity calculation takes the greater of conservatively counted ledger usage and
the owner's daily usage snapshot plus subsequent reservations. Unverified historical
scope is included conservatively when binding a verified project. A changed Pacific
quota day requires a current snapshot for owner development.

Verified zero limits can be recorded. They produce zero permitted provider capacity,
including for protected demo execution.

## Optional manual alternative credential

Keep `GEMINI_API_KEY` as the existing default credential. If legitimately needed, the
owner can manually set `GEMINI_ALTERNATIVE_API_KEY` in the ignored private `.env`.
Only the owner CLI profile receives that optional variable. No key value is accepted
as a CLI argument, logged or exported. The default selection remains `default`.

Select the alternative explicitly with `--credential-profile alternative`. Owner UID
authorization applies even if the requested execution class is production. With no
verified binding, the alternative shares the conservative existing quota scope and
owner live generation remains blocked pending capacity evidence.

Register an alternative profile using the same quota snapshot command plus
`--credential-profile alternative`. Profiles mapped to the same canonical project number
share RPM, TPM and daily accounting. Separate project accounting requires independently
established project evidence. Registering a new binding preserves earlier bindings and
all usage records. Credential changes trigger no automatic rotation, account selection,
billing activation or quota retry.

The normal deployment and acceptance workflow remain gated on successful G04 live cases.

## Extensible private credential registry

The owner CLI also reads `GEMINI_CREDENTIAL_PROFILES` as a JSON list in the ignored
mode-0600 `.env`. The ordinary API service does not receive this registry. The legacy
`GEMINI_API_KEY` and `GEMINI_ALTERNATIVE_API_KEY` retain the `default` and `alternative`
profile names. Keep those two reserved names out of the JSON list.

This placeholder-only example prepares the four additional requested logical profiles.
Populate only profiles you intend to use. Each contributed credential requires explicit
owner authorization. Set `authorized` to true only after that authorization and legitimate
project/free-tier evidence have been established.

```dotenv
GEMINI_CREDENTIAL_PROFILES='[{"name":"teammate_1","api_key":"PLACEHOLDER_KEY","authorized":false},{"name":"teammate_2","api_key":"PLACEHOLDER_KEY","authorized":false},{"name":"alternative_1","api_key":"PLACEHOLDER_KEY","authorized":false},{"name":"alternative_2","api_key":"PLACEHOLDER_KEY","authorized":false}]'
```

Each entry supports `name`, optional secret `api_key`, `authorized`, `enabled`, provider
`gemini` and model `gemini-helium`. `enabled` defaults to true and `authorized` defaults to
false. Missing keys remain unavailable. Profile names must start with a lowercase letter
and contain only lowercase letters, digits and underscores, at most 48 characters. Additional
valid names require configuration only. Invalid, duplicate and reserved identifiers fail
validation with input values hidden from error messages.

```sh
# Local inspection only. Zero external requests.
docker compose --profile owner run --rm owner-cli profiles
# Save real nonsecret AI Studio evidence in .local/owner/teammate_1-quota.json.
docker compose --profile owner run --rm owner-cli register-provider-quota \
  --credential-profile teammate_1 --quota-snapshot /owner/teammate_1-quota.json
# Inspect eligibility again before choosing a profile for live acceptance.
docker compose --profile owner run --rm owner-cli profiles
# Use only an explicitly authorized profile with verified legitimate capacity.
docker compose --profile owner run --rm owner-cli run --live \
  --execution owner_development --credential-profile teammate_1 --incident INCIDENT_UUID
```

For each populated profile, verify its canonical project number in AI Studio's key/project
association, confirm the selected model's free-tier status and limits, and capture current
project-wide daily usage with its timezone. The required snapshot fields listed above apply
to every profile. Credentials associated with the same canonical project share capacity.
Distinct keys or account names alone do not establish separate capacity.

`profiles` lists sanitized names, provider/model, binding, quota and snapshot freshness.
Statuses distinguish unavailable, disabled, unauthorized, unverified, stale, quota/rate/token
limited and eligible configurations. Model verification remains a dispatch requirement.
No secret values or private credential revision markers are displayed.

To disable a profile, cancel its active/queued investigation first using `cancel --job`,
then set `enabled` to false or remove its entry/key from private configuration. New CLI
processes reload configuration. Queued jobs detect key replacement before dispatch and
terminate with `credential_configuration_changed`. A running provider instance retains
its selected key through the job. Create a fresh attempt after an authorized key change
and verify its project binding. Earlier bindings and usage are retained even after removal.

The registry currently supports the single existing Gemini provider/model. Additional
adapters, model selection, health monitoring, circuit breakers, failover and latency routing
remain deferred to separately authorized Phase 07 work.

If inspection reports `model_verification_required`, verify that selected profile once after
its quota evidence is registered. Reuse existing current verification when available.

```sh
docker compose --profile owner run --rm owner-cli verify-model --live \
  --execution owner_development --credential-profile teammate_1
```

That command consumes one tracked metadata request. `profiles` and quota registration
consume zero external requests.

## Owner-approved Phase 04 context correction

The 20 December 2026 owner revision sets `MAX_CONTEXT_TOKENS=24000` and
`PROVIDER_REQUEST_TIMEOUT_SEC=30`. Each provider timeout is also bounded by the remaining
investigation deadline. At that amendment, the output plus thinking ceiling stayed at 2,000 tokens. Eight
external requests, including any count operations and retries, twelve tools, ninety
seconds, production twelve/day and three protected demonstration requests remain enforced.

Pre-dispatch serialization uses the pinned SDK generation converter and the same
configuration builder as generation. Wire-contract tests compare the serialized count
packet with the actual mocked SDK HTTP generation body. This covers system instructions,
full tool declarations and descriptions, function results and opaque signatures, generation
settings and the synthesis packet's schema. SDK converter compatibility is tested before
an SDK update can be accepted.

The empirical fallback estimates one UTF-8 byte per token plus 1,024 protocol tokens.
This is a conservative policy for bounded text/JSON payloads, with no mathematical token
bound claimed. Gathering that exceeds the construction ceiling first attempts a fresh
evidence packet after completed function exchanges, then independent synthesis if needed. Every canonical captured fact, evidence UUID, status and provenance
reference remains present. Empirical estimates above 24,000 require complete provider
counting before generation. A 48,000 serialized-estimate construction cap bounds the
counting payload, also limited by the configured provider TPM safeguard.
Canonical evidence remains in metadata storage. Trace events record the packing policy,
all evidence IDs, empty omission lists and the fresh-synthesis protocol boundary. Display
schema titles are omitted. All validation constraints remain in the packet.

Near the ceiling, above 85 percent, complete-request provider counting runs when request,
RPM, TPM and synthesis/repair capacity permit. The pinned SDK's ordinary Developer API
`CountTokensConfig` rejects system instructions, tools and generation configuration.
The adapter instead supplies the documented REST `generateContentRequest` through
`HttpOptions.extra_body`, containing the exact generation body plus model identity.
The small required outer contents placeholder is ignored by that REST field. A
contents-only count never substitutes for a complete count. The byte
estimate governs fallback dispatch. A successful complete count plus ten percent and
512 tokens governs counted dispatch, and can qualify a packet whose byte estimate is
above 24,000. Generation still requires a result within the 24,000-token ceiling.

Counting has a five-second maximum inside the overall deadline. It consumes one durable
external-request reservation, provider daily allowance and RPM. It reserves 24,000 TPM
before dispatch. Its result records measured payload tokens separately from generation
usage. Rolling TPM then charges that payload count plus ten percent and 512 tokens.
This conservatively charges count operations while billable usage fields stay unknown.
Failed or interrupted counting retains its full reservation. A fallback generation packet
must fit the 24,000 empirical ceiling. Oversized packets stop if complete counting fails.
The integration tests use explicitly deterministic count responses. A separate accounted
live replay returned 10,508 tokens for the accepted T02 synthesis request, exactly matching
that request's reported prompt usage. It consumed one provider request and zero generations.
The official request shape is documented in Google's [countTokens reference](https://aistudio.google.com/api-reference/tokens/count-tokens).

Fallback generation reserves the full 24,000 input tokens. Counted generation reserves
the measured complete count plus its ten-percent and 512-token margin. Once generation
reports actual input usage, rolling TPM uses that reported value. Unknown usage retains
the original reservation. The append-only original reservation and reported result both remain stored.
The provider/application TPM threshold itself is preserved. Synthesis scheduling leaves
two external-request slots for final output and repair, with a conservative forecast of
the current complete synthesis packet. Insufficient initial capacity produces an honest
inconclusive result before dispatch.

The owner explicitly selected `alternative_1` for acceptance capacity verification. The
verified independent project is `google-project/OWNER_PROJECT_ALTERNATIVE_1`, Free tier, 5 RPM, 250,000 TPM
and 20 RPD, with zero Helium usage displayed in the one-day view at inspection. The
application still caps TPM at 50,000. The snapshot is in ignored
`.local/owner/alternative_1-quota.json`. Its private evidence reference records the UI
inspection and the provider's fifteen-minute reporting-lag notice. No key belongs in the
snapshot. Model lookup remains separately required and accounted before generation.

Gathering can also restart with one fresh text packet after every pending function call
has received its result. This preserves each completed exchange unchanged and replaces
the completed protocol history with all captured evidence, exact UUIDs, provenance and
public hypotheses. The `gathering_context_restarted` event identifies the boundary and
records an empty evidence-omission list. The fresh packet excludes the synthesis schema.
If that complete packet still exceeds the construction ceiling, scheduling proceeds to
independent synthesis. Fact tables store repeated column values once in `constant_columns`.
Reconstruct each fact by combining those values with its `columns`/`rows` entry. Equality
uses canonical JSON, preserving scalar types and conflicting values. Canonical persisted
tool envelopes remain the source of evidence. `investigation-v6` also asks for focused
initial windows and independent discriminating evidence after a local failure.

## Bounded rolling TPM waiting

When a generation or count reservation exceeds currently available rolling TPM, the
ledger supplies the earliest existing request's sixty-second expiry. The loop waits
outside the reservation transaction and advisory lock, then rechecks job state and
every quota under the existing lock. Each expiry can require another bounded wait.
Waiting consumes no provider request, daily allowance or investigation request slot.
All original reservations, including failed requests with unknown usage, remain stored.

The wait uses the investigation's original monotonic deadline and preserves the existing
five-second cancellation/persistence allowance inside ninety seconds. The sleep includes
a ten-millisecond expiry margin and a fifty-millisecond minimum to avoid a boundary spin.
A wait that cannot fit produces an honest deadline outcome before another dispatch.
Cancellation interrupts the sleep. Reservations larger than the TPM cap and other quota
denials remain immediate. Provider dispatch still uses its existing timeout bounded by
remaining time. The application safeguard remains 50,000 TPM.

The owner's earlier instruction paused live acceptance until `alternative_1` resets at
Pacific midnight. The next reset is 21 December 2026 at 08:00 UTC, or 13:30 IST. After
reset, inspect the authorized project's actual current-Pacific-day quota and usage in
Google AI Studio, preserve the previous snapshot, and update the existing snapshot schema.
Register that verified evidence through the owner CLI and inspect all existing reservations.
Daily reset alone does not establish available capacity. Resume T01 only when the observed
five-request synthesis path plus repair allowance fits the verified capacity after protecting
three demonstration requests. Reuse current model verification when valid. Any required
model lookup also consumes accounted capacity. Preserve the accepted T02 investigation.

The owner subsequently authorized inspection of `alternative_2`, `alternative_3` and
`alternative_4`, with immediate T01 if sufficient legitimate capacity is verified. The
initial private inspection found one-character API-key values in the effective
`alternative_1` and `alternative_3` entries. Follow-up inspection found duplicate
`GEMINI_CREDENTIAL_PROFILES` assignments. The later array masked the original authorized
`alternative_1`. The arrays were consolidated with the original credential restored and
the `alternative_2`/`alternative_3`/`alternative_4` entries retained. A mode-0600 copy of
the original private file remains under `.local/owner/`. The saved `alternative_3` value
still contains one character. `alternative_2` and `alternative_4` matched no masked key
in fresh read-only inspection of either signed-in AI Studio account's visible project
inventory. Correct the remaining private entry as intended and establish each new
credential's actual account/project association before any
model lookup or generation. The existing quota bindings and historical records remain
retained. The nonsecret inspection record is
`.local/phase04-review/additional-credential-readiness.json`, followed by
`.local/phase04-review/registry-consolidation-readiness.json`. The reset continuation
remains a fallback with these readiness guards until a verified release makes it redundant.

The latest saved correction supplies complete authorized values for `alternative_2` and
`alternative_3`. Reappearing duplicate assignments were consolidated while preserving
the original `alternative_1` and both corrected entries. Neither corrected profile matches
a masked key in the two signed-in inventories. Account/project association is now required
for each before quota and model verification. See
`.local/phase04-review/corrected-credential-readiness.json` for the latest nonsecret record.


## Earlier owner-attested enrollment and live stop

The owner confirmed numeric project mappings `alternative_2` to `OWNER_PROJECT_ALTERNATIVE_2` and
`alternative_3` to `OWNER_PROJECT_ALTERNATIVE_3`, with the supplied Free tier limits of 5 RPM,
250,000 TPM, 20 RPD and zero observed daily usage applying to both. Both original
screenshots show the same project-ID URL. The subsequent owner confirmation of the
numeric mappings is the enrollment authority, documented with that discrepancy in
`.local/phase04-review/owner-confirmed-project-mapping.json`. Each existing-schema
snapshot is registered. Both profiles passed their separately accounted model lookup.
At that stage, further browser access required asking first. The specific post-reset
authorization is recorded in the output amendment below.

`alternative_2` was explicitly selected for two T01 attempts and remained selected.
At that stage it had ten accounted external requests and seven development requests available.
`alternative_3` then had one model lookup and sixteen development requests available.
Each scope protects three demo requests. Production spend remains zero. Earlier default
and alternative_1 ledgers and unknown usage remain retained.

Both new T01 attempts stopped honestly. The first synthesis was truncated at 2,000 output
tokens and its repair quota wait could not fit the deadline. A generic compact-output
prompt amendment passed 130 offline unit/security tests. The next run's complete synthesis
count was 23,104. Its required margin made 25,927, above the unchanged 24,000 input ceiling.
The amendment has no accepted live T01 synthesis. Live retries have stopped under the
repeated-blocker rule, and the scheduled reset continuation was PAUSED pending resolution
and owner direction. The full A–O report records both source-view integrity checks.


## Focused synthesis feasibility resumption

The owner explicitly selected `alternative_3` for this resumption. Current model packets
intern repeated strings in a `string_values` dictionary. Expand `@N` values in incident
context and evidence using the dictionary, and remove one prefix from literal `@@` values.
Keys and numerical types remain unchanged. Canonical stored evidence remains plain and
complete. Reversible retained-packet tests preserve all facts, contradictions and provenance.
That resumption used prompt version `investigation-v8`. Host schema and citation validation remain strict.

Complete counting measured the largest retained repaired request at 13,485 tokens, or
15,346 including the existing margin. A request containing a complete compact diagnosis
and synthesis instructions measured 1,929 tokens. A count-only TLS timeout preserved its
unknown usage and 24,000 reservation, and the single bounded retry succeeded. All five
qualification count attempts remain accounted.

The live investigation matched full counts of 9,917 and 9,954 against reported input.
Synthesis again exhausted the 2,000 output ceiling. Repair encountered five rolling requests
and immediate RPM denial. The initial timing replay missed RPM. The offline correction now
waits for natural RPM expiry through the same cancellable deadline-bound path used for TPM.
Quota and job state are rechecked after every wait. Historical records and limits remain
preserved. A deterministic seven-request synthesis/repair replay now checks both quotas.
The corrected RPM wait remains live-unqualified because repeated failure stopped execution.

`alternative_3` now has eleven total external requests, including one model lookup, three
generations and seven counts. One count failed with unknown usage. Six development requests
remain outside its three protected demo requests. The counted path through repair needs
seven. Production spend remains zero. The scheduled continuation was PAUSED after that failure.
See the complete A–O acceptance report and `.local/phase04-review/feasibility-*` evidence.


## Owner-approved synthesis and repair output amendment

On 21 December 2026 IST, the owner authorized a separate combined synthesis/repair output
and thinking ceiling of 4,096. `MAX_OUTPUT_TOKENS=2000` retains the gathering ceiling.
`SYNTHESIS_MAX_OUTPUT_TOKENS=4096` configures final synthesis and its single permitted repair.
The complete counter and generation use the same stage-specific setting. Conservative
serialization includes that exact setting. Reported output plus thinking is checked against
the corresponding stage ceiling. `output_reserved` is 2,000 for gathering and 4,096 for
synthesis/repair, with zero for counting. Prompt version is `investigation-v9`.

Migration `008_synthesis_output_budget.sql` extends only the output-reservation constraint.
It preserves all previous reservations and results. Configuration hashing includes the new
setting. API and owner Compose profiles both receive it. The private mode-0600 environment
has the setting and a private pre-change backup. Existing keys and selections are preserved.
The real offline migration succeeded, and canonical before/after hashes match for all
60 request records, 56 provider results and 21 investigations. Runtime inspection verifies
the new output constraint and both stage ceilings without exposing private configuration.

The current `alternative_3` ledger has six development requests available after three demo
requests are protected. Its retained path through complete counting and repair needs seven,
and acceptance preflight protects capacity for up to eight investigation requests. Fresh
live generation therefore waits for the next verified Pacific quota day. The verified reset
is 21 December 2026 at 08:00 UTC, or 13:30 IST. The owner explicitly authorized read-only
post-reset inspection in the correct Chrome profile for `[owner account redacted]`, using the
confirmed selected project number `OWNER_PROJECT_ALTERNATIVE_3`. Current-day model limits, Free tier and
actual usage must be checked again, then the snapshot preserved, refreshed and registered.
A calendar reset alone cannot attest available capacity. Existing model verification can
be reused within its current twenty-four-hour validity.

Offline tests cover the full normal path, complete packet counting and wire equality,
gathering linkage, lossless packing, strict validation, one repaired draft with combined
output/thinking exactly 4,096, reservation history, both rolling quotas and cancellation.
A deterministic timing model completes the representative smaller-context path with two
14.8-second output turns. The larger-context stress path exhausts its dispatch deadline
and fails closed. These durations are synthetic timing fixtures. The live provider timeout
stays at thirty seconds clipped to remaining time, inside ninety seconds including drain.
The output increase supplies a ceiling while every response still shares the overall
investigation deadline. Existing request and tool ceilings remain unchanged.

The complete offline suite passed 141 unit/security tests, 169 PostgreSQL tests, four
frontend tests and one actual local-backend Playwright test with deterministic provider
fixtures. Ruff, mypy, frontend compiler lint, production build, contracts and secret scan
passed. The existing one-time continuation is ACTIVE for 21 December 2026 at 13:45 IST,
08:15 UTC. It requires the Codex app to be available, performs the specifically authorized
quota inspection and stops on repeated failure or a concrete intervention blocker. It
disables redundant continuation after release. No additional provider request was used
for this amendment. Full evidence uses the `output4096-` prefix under `.local/phase04-review/`.
