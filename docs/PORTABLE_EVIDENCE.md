# Portable snapshot evidence

`custodian-bundle-1` is an owner-defined local interchange format. Organizer
interoperability remains unconfirmed. The inspector performs read-only ingestion and
security projection. Phase 09B retains this deterministic path after a NO-GO for external
AI integration within the bounded release budget. A connected deterministic investigation and immutable report path are described below.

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
External model dispatch of imported snapshots is disabled.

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
