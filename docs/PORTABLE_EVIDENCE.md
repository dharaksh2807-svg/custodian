# Portable snapshot evidence

`custodian-bundle-1` is an owner-defined local interchange format. Organizer
interoperability remains unconfirmed. The inspector performs read-only ingestion and
security projection. The deterministic CLI remains available alongside the Phase 09D
genuine provider-backed judge workflow described later in this guide. Their execution
modes, provenance and accounting remain distinct.

Run from an installed backend environment.

```sh
python -m custodian.portable --root /approved/snapshot --manifest bundle.json
```

The root is an explicitly approved local snapshot directory. No model can supply or
execute this command. Files are opened relative to a pinned directory descriptor.
Every path component refuses symlinks, traversal, hidden files and absolute paths.
Special files and hardlinks are rejected. No network fetch, shell evaluation or writes
are performed. The total content ceiling is 1 MiB, with at most 32 UTF-8 files and
64 KiB per file. Digests are checked before sensitive-data masking. Output contains
both original and sanitized digests. Preserve the original directory offline.

A minimal manifest has these fields.

```json
{
  "schema_version": "custodian-bundle-1",
  "provenance": "owner_supplied",
  "cutoff_at": "2026-12-22T08:00:00Z",
  "failure_class": "configuration",
  "signal": "Observed output differs from the declared configuration",
  "files": [
    {
      "path": "config.json",
      "sha256": "REPLACE_WITH_ACTUAL_SHA256",
      "observed_at": "2026-12-22T07:59:00Z",
      "kind": "configuration"
    }
  ]
}
```

The digest placeholder must be replaced before validation. `provenance` accepts
`owner_supplied`, `synthetic` or `cloud_export`. File kinds are repository,
configuration, telemetry, logs and history. Cloud exports remain supplied snapshots,
without a claim of authenticated direct cloud connectivity. Timestamps are supplied
metadata bound by the cutoff. Hashes establish byte integrity rather than independent
origin authentication.

The nine failure-class inventories use pipeline, contract, transformation, gcp_service,
access, configuration, dependency_api, data_quality and application. An unfamiliar
class receives the generic timeline/dependency/change/control inventory. Ingestion
alone establishes neither a cause nor class acceptance. Logs, source text and history
remain untrusted data. Injection flags are heuristic and do not grant instructions any
authority. JSON secret-key fields and recognizable credentials/emails are masked.
General free-text personal names and addresses require review before sharing.
External model dispatch requires the separately admitted, session-scoped Phase 09D workflow. Its genuine production qualification remains pending.

To add a class inventory, extend `custodian.portable.PLAYBOOKS` and supply tests for
missing, contradictory and unfamiliar evidence. A new causal mechanism additionally
requires typed observations, provenance validation, positive/negative controls and
independent verifier tests. A text match against a known error is insufficient.

## Connected deterministic investigation

The `--investigate` option reads the same verified snapshots, selects the class
inventory, gathers evidence and computes a host assessment. Add `--persist` to append
the masked report to the metadata database. Re-importing the same evidence and policy
preserves its original report. Policy changes generate a new case identity. Reports,
traces and evidence are available through GET `/api/v1/portable`, GET
`/api/v1/portable/{case_id}` and the corresponding `/report.txt` endpoint and dashboard.
Phase 09C adds a dedicated-capability import endpoint described below.

A `telemetry` file may use `portable-telemetry-1`. The exact strict schema is exported
by `Telemetry.model_json_schema()` in `custodian.portable_workflow`. The committed
`examples/portable/precondition` bundle is a runnable synthetic example. An
investigation permits ten files plus its list operation within the twelve-tool bound.
The inspector's independent validation ceiling remains 32 files and 1 MiB.

The verifier supports a narrow instrumented mechanism. A typed validator/executor
check differs from its stable expected value. All inspected inputs are rejected by
the bound failed execution. A prior successful execution has the same passing
precondition. The condition precedes the affected execution. A time-valid dependency
and explicit upstream-execution binding connect the downstream failure. A separate
healthy component provides a contemporaneous control. Independently passing checks in
the affected execution assess rival conditions. Another failed bound check blocks
selection. Missing operands, unknown mechanisms or ambiguous rosters abstain. The
existing confidence-H2 thresholds and selection margin apply unchanged.

These records are supplied instrumentation. Hashes authenticate byte consistency
only. A supplied check's failure establishes that instrumented precondition. Deeper
reasons such as why permissions changed require additional evidence. Nine inventory
labels exercising this one mechanism do not establish nine-class acceptance.
Business policies have explicit component/time scope, service, owner and optional
minimum window output. Missing or overlapping policies leave SLA and ownership unknown.

Repository and configuration files are read as masked, bounded snapshots. Arbitrary
program semantics and live repository/GCP access remain unsupported. Add adapters by
normalizing approved exports into the documented schema and preserving original
hashes, cutoff, observer, execution identities and population scope. Add mechanisms
only with new independent positive, negative and ambiguity regressions. Historical
context is available separately through GET `/api/v1/past-incidents?domain=...` with a
five-case bound. Similarity is exact domain overlap only and carries no claim authority
in a new case. Prior answers cannot establish current evidence.

Persisted CLI investigations acquire the existing single-runner advisory lock for
collection and assessment. A busy native/portable runner fails fast. Standalone
inspection and deterministic offline analysis have no provider or queue authority.
JSON projection has a bounded nesting depth and validation errors suppress raw input.


## Versioned schemas and release examples

The generated structural model schemas are published as
[`custodian-bundle-1`](schemas/custodian-bundle-1.schema.json) and
[`portable-telemetry-1`](schemas/portable-telemetry-1.schema.json).
The release examples have regression checks against these current model schemas.
Runtime validation also enforces cross-record identities, digest and cutoff rules that
a structural JSON schema cannot express alone.
Manifest files and each supplied file must fit the 64 KiB UTF-8 file limit. Snapshot
content totals fit 1 MiB. Inspection accepts at most 32 files. Investigation accepts
at most ten supplied files, plus one list operation. JSON projection rejects nesting
beyond 32 levels. Unknown object fields are rejected by the typed manifest and telemetry
models. Some scalar fields rely on the file ceiling for their maximum encoded length.

`examples/portable/warehouse-quorum` uses integer configuration checks, boolean rival
checks, 43-record execution populations, slash-qualified components, scoped business
policy and separate configuration, logs, repository and history snapshots. Synthetic
secrets and an injected instruction test masking and flagging. The host qualifies only
the bound failed precondition at `warehouse/loader`. It does not establish why that
configuration changed. Five reads and one list operation use zero provider requests.

`examples/portable/unfamiliar-cache` uses an unknown inventory name and alert-shaped
JSON with logs and configuration. Its untyped metric is preserved as supplied context.
It has no executor-bound operands or controls. The generic inventory abstains and names
missing telemetry. Three reads and one list operation use zero provider requests.
These are public development samples. Independently held-out evaluation remains pending.

Input mapping is explicit. Alerts and metrics can be supplied in telemetry snapshots,
logs as logs, execution/check/dependency/policy observations as `portable-telemetry-1`,
configuration and change snapshots as configuration/repository files, and past incident
context as history. Only supported typed executor/validator observations contribute to
the current causal mechanism. Other JSON shapes and source text are contextual evidence.
External account connectivity and interpretation of arbitrary program semantics require
additional adapters and qualification.

Run either example by changing the `--root` directory in the README command. Snapshot
analysis emits one JSON report containing its trace. `--persist` appends a masked
assessment to metadata and makes existing dashboard/API JSON and readable exports
available. Ingestion is local CLI-only. Anyone holding the configured metadata DSN can
insert a portable assessment under that database role, so keep those credentials local.
The original HTTP API exposes GET projections. Phase 09C adds scoped import execution.
[Phase 09B feasibility decision and release handover](PHASE_09B_RELEASE_HANDOVER.md)

## Phase 09C dashboard import

Open Import Incident directly below Incidents. This workspace runs **Deterministic
Evidence Verification** through the existing portable engine. The external AI feasibility
decision does not restrict this dashboard path.

The owner provisions a dedicated import-only capability locally.

```sh
python3 scripts/authorize_import.py
INVESTIGATION_ENABLED=false docker compose up -d --no-deps api
```

Read `.local/import-capability.txt` locally and enter that value in Import capability.
This token authorizes portable ingestion only. Provider keys, database credentials and
OS-owner authority are separate. The token remains in screen memory and is cleared when
the workspace unmounts. Keep the mode-0600 local file private. To revoke access, remove
`PORTABLE_IMPORT_TOKEN` from the local environment and recreate the API. Existing setup
credentials and historical records remain preserved. Fresh installations run the same
explicit provisioning command after setup.

Upload or paste one `custodian-import-1` JSON envelope. It contains `manifest` with the
existing `custodian-bundle-1` object and `files`, a map from each relative manifest path
to its exact UTF-8 content string. The manifest's SHA-256 values refer to those decoded
UTF-8 bytes. A manifest alone is insufficient. Download sample bundle supplies a complete
envelope. Alternatively browse/drop `bundle.json` together with its referenced files.
The browser's flat file selection uses file base names. Use an envelope for nested paths.
Supported evidence filename suffixes are `.json`, `.txt`, `.log` and `.md`. These are inert
snapshots. CSV, PDF, Excel, archive and executable-file ingestion are unsupported.

`POST /api/v1/import/investigate` requires `X-Import-Token`. Optional `save=false` validates
and previews through the same verifier without persisting a report. Default `save=true`
appends the masked immutable assessment to existing portable history. Both acquire the
existing global runner lock and a process-local nonblocking slot. Busy runners return 409.
Same-origin browser requests are required. No source database writes or provider calls occur.

Transport is capped at 7 MiB, upload streaming at ten seconds, ten evidence files, 64 KiB
per evidence file and 1 MiB decoded content overall. The existing 32-level projection
bound and strict typed schemas apply. Execution has a ten-second cooperative deadline
inside the bounded existing verifier. Original bytes occupy a private temporary directory
only during hash validation and masking. Cleanup runs on success and failure. No client
path points outside that directory, no symlink is accepted, and no snapshot is executed.

The screen presents progress, provenance, root cause or abstention, confidence gates,
claim operands, contradictions, missing evidence, impact, hypotheses, captures and trace.
JSON, readable and trace downloads share the result data. Imported history also offers
immutable JSON/readable exports and GET `/api/v1/portable/{case_id}/trace`.
The import, manifest and telemetry schemas are generated by GET `/api/v1/import/schema/`
with `import`, `manifest` or `telemetry`. Public sample names are an explicit two-item allowlist.


## Phase 09D autonomous snapshot investigation

The current dashboard defaults to server-supplied samples. `Use custom incident data`
reveals upload/paste and the dedicated import access token. Both investigation modes
use `/api/v1/judge` admission and the shared investigation worker, provider budget
ledger, queue, deadlines and cancellation. `Validate evidence` performs schema/hash
validation with zero provider operations. The original deterministic endpoint remains
available separately. Consult the Phase 09D acceptance report for actual qualification.

A same-origin `GET /api/v1/judge/workspace` establishes an HttpOnly, SameSite Strict
session cookie, Secure over HTTPS. Samples require no import token or provider key.
`POST /api/v1/judge/samples/sample-01` accepts an `idempotency_key` UUID.
`POST /api/v1/judge/import` additionally requires `X-Import-Token` and accepts
`{"idempotency_key":"UUID","incident": ENVELOPE}` with the existing import envelope.
Server-side live admission requires fresh verified capacity outside protected reserves.
Clients cannot select credentials, providers, fallback policies or larger budgets.

Reports, readable reports, traces and cancellation are session-scoped under
`/api/v1/judge/investigations/{investigation_id}`. Append `/report.txt`, `/trace` or
`/cancel` respectively. Export before the 24-hour session expires. Historical records
remain retained after expiry. Historical deterministic portable HTTP reports require
`X-Operator-Token` remotely. Import capability grants no operator authority. Trusted
local/test access retains its existing behavior when no operator token is configured.

The model discovers components and snapshots, selects read-only queries, records
public hypothesis updates and requests further evidence. It selects actual record refs
for a cause check, source operands and rivals. The host replays every capture and binds
material claims to retrieved values. Reports preserve the original output hash, masked
public output, resolved mechanism claims, policy hashes and actual accounting. Confidence
comes exclusively from the existing host policy. Private model reasoning is excluded.

Instrumented executions continue to use `portable-telemetry-1`. Source operands use
[`portable-facts-1`](schemas/portable-facts-1.schema.json), also available at
`GET /api/v1/import/schema/facts`. Each file contains a `facts` array. A fact records
`id`, `component`, `execution_id`, `check_id`, `attribute`, `role`, `value` and
`effective_at`. Its role is `required` or `actual`. An optional `applies_to` names a
separate affected validator, while `component` preserves the actual producer owner.
The neutral `sample-01` directory demonstrates the complete format.

Required operands must come from configuration or repository snapshots. Actual operands
come from separate captured snapshots. Both must bind the same check, execution,
attribute and affected component, with valid timing. The host supports typed equality,
required-set inclusion, minimum, maximum and type checks. It rejects absent, foreign,
ambiguous, contradictory, secret-masked and incompatible operands. A different producer
requires an active dependency path through the affected execution. Rivals require their
own passing source comparisons. Negative controls must lie outside the causal scope.
Unsupported mechanisms and missing instrumentation remain inconclusive. A complete
healthy captured scope can be dismissed without claiming a causal diagnosis.

### Comparison and time contracts

Source facts may declare an optional `predicate` on the captured required contract.
The actual operand may repeat it. A declared predicate must match the selected
comparison, including any equally recent competing contract. Historical facts that
omit it retain typed operand and executor-check validation. The model's comparison
selects an operator, never an expression to execute.

| Predicate | Required contract | Passing relation |
| --- | --- | --- |
| `equal` | Same scalar or array type as actual | Exact typed equality, including array order |
| `subset` | Array of strings | Every required element occurs in the actual array |
| `at_least` | Integer | Actual is greater than or equal to required |
| `at_most` | Integer | Actual is less than or equal to required |
| `type_is` | `boolean`, `integer`, `string` or `array` | Actual has that exact supported type |

Booleans and integers are distinct types. For `equal`, the executor check may record
the exact required and actual scalars. A summarized comparison instead records
`expected=true` and `observed` equal to the evaluated relation. Healthy set, bound
and type checks use `expected=true`, `observed=true` and `failed=0`, with separate
required and actual source operands. An alert label does not override healthy evidence.

Both operands bind the validator's `check_id`, `execution_id` and `attribute`.
`component` identifies each fact's owner. `applies_to`, when present, identifies the
validator component. Required facts may be owned by that validator. Actual facts
retain the producer owner even when it differs. `execution_id` still names the
validator's execution. Separately instrumented upstream executions have their own
identities and dependencies. A producer attribution requires a time-valid directed
dependency path through the affected execution.

Operand `effective_at` may equal the check's `effective_at`. The failed check must
strictly precede the affected execution's start. A baseline must finish by that
start. Dependencies start inclusively and must remain valid through the complete
execution interval. Snapshots and observations must occur by the cutoff.

A negative control must cover the entire failed execution interval. Partial overlap
is insufficient. Its duration may be at most twice the failed interval, bounding
aggregation dilution. It must report positive input preserved as output, zero
rejections, succeeded state, no blocked execution and passing bound checks when
checks are listed. It lies outside the affected dependency scope. Such a control
supports observed contemporaneous availability, with no equal-throughput attribution.
Missing, contradictory, downstream and excessively broad controls remain insufficient.

The structural manifest schema accepts 32 files for inspection. Both deterministic
and provider-backed investigation admission use the ten-file runtime bound, 64 KiB
per file, 1 MiB total and twelve counted tools. HTTP evidence suffixes are `.json`,
`.txt`, `.log` and `.md`. A valid manifest can exceed investigation admission bounds.

Sensitive JSON keys are case-insensitive, with camelCase normalized. Complete names
or names ending after a separator in password, passwd, secret, token, api_key,
authorization, dsn, cookie/cookies, ssn, phone, email, full_name, street_address or
private_key are masked. A fact whose `attribute` names a sensitive key also has its
`value` masked. Recognizable provider keys, bearer credentials, DSN passwords and
email addresses are masked in text. Masked operands cannot establish mechanisms.
Free-text personal data beyond these recognized patterns requires review.

Add a failure-class inventory through `custodian.portable.PLAYBOOKS` with relevant
collection requirements and focused positive, missing, contradictory and unfamiliar
cases. The generic fallback serves unknown classes. The core worker requires no rewrite.
A mechanism outside the typed predicate contract needs separate verifier implementation
and qualification. Source text, old incidents and class labels alone cannot prove it.


### Owner-only Phase 09D qualification allowance

The owner-approved resumption permits ten imported qualification investigations in total
under the immutable `phase-09d-live-qualification-1` checkpoint. The host admission call
uses `owner_qualification=True` and the existing enrolled `owner_development` execution.
It runs through the same investigation worker and provider accounting. Public request
schemas expose no qualification option. Failed and cancelled investigations consume a
slot, while idempotent replay preserves the original admission. The public two-per-session
and three-per-day counters exclude this owner checkpoint. Provider limits, protected
reserves, the queue, deadlines and storage admission still apply. Fresh provider quota is
mandatory. This allowance grants no independent blind-evaluation authority.

## Final admission allowances

24 December 2026 IST. Public admission permits six imports per rolling 24 hours,
two jobs per session and four sessions per client. Actual provider admission, one-worker
concurrency, deadlines and the 32 MiB retained-import allocation guard may close starts
earlier. Each pending job reserves 8 MiB. Historical rows are retained on backpressure.
The enrolled owner's twenty additional development jobs and separate fourteen-case
independent allowance are available through `python -m custodian.qualification` only.
They grant no credential, provider quota, storage or demonstration-reserve exemption.
See `docs/LEVEL1_EVALUATION.md` for private checked exports and evaluation instructions.
No independent blind evaluation has run.
