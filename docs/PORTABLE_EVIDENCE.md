# Portable snapshot evidence

`custodian-bundle-1` is an owner-defined local interchange format. Organizer
interoperability remains unconfirmed. The inspector performs read-only ingestion and
security projection. A connected deterministic investigation and immutable report path are described below.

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
No public import/write endpoint exists.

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
