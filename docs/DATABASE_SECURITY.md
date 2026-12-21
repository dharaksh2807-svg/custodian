# Database security

## Runtime identities

| Identity | Connection | Permissions |
|---|---|---|
| bootstrap_owner | Offline migration/reset containers | Database and object owner, administrative operations |
| logiflow_writer | Simulator, logiflow only | SELECT/INSERT on source platform tables, UPDATE only simulation runs, pipeline runs and current mart |
| custodian_reader | API, logiflow only | USAGE on observe and SELECT on fourteen explicit projection views |
| custodian_meta | API, custodian only | SELECT/INSERT/UPDATE on app tables, with audit and investigation events append-only, sequence USAGE/SELECT |

The bootstrap identity inherited from Phase 01 is a cluster superuser. Only offline administrative commands receive its password. Normal API and simulator operations use restricted login roles. All three runtime roles have NOINHERIT, NOSUPERUSER, NOCREATEDB, NOCREATEROLE, NOREPLICATION and NOBYPASSRLS, without role memberships. Migration ownership stays separate from runtime ownership.

PUBLIC loses CONNECT and TEMP on the dedicated cluster’s default postgres/template1 databases, and CONNECT, TEMP and CREATE privileges on both logical databases and access to their public schemas. Runtime CONNECT is granted explicitly per database. No runtime role owns a monitored object. The reader has no data or migration schema USAGE, no table-write grants, no unsafe file-function privileges and no access to the writer role. It cannot create temporary tables or schemas. New tables/views receive no automatic runtime grants until a migration explicitly allows them. There are no application-defined executable SQL functions.

Search paths contain only pg_catalog. Runtime SQL uses qualified object names and parameter binding. Sessions default to a two-second statement timeout, 500 ms lock timeout and five-second idle-in-transaction timeout. Observation views use explicit column lists and security barriers. Owner permissions allow the curated view projection while direct source access remains denied.

## Service environment separation

Compose sends only reader/meta DSNs and provider configuration to the API. The simulator receives only its writer DSN and simulation settings. The migration service receives administrative and role-password configuration. Simulator control files mount only into the simulator. No evaluation manifest is created or mounted. The shared image contains generic mechanism code, with no private case mapping or credentials.

The API receives no writer/bootstrap password, seed or fault configuration. The simulator receives no Gemini key. PostgreSQL publishes no host port and API binding stays on 127.0.0.1. Local `.env` is ignored and mode 0600. Build steps receive no secrets.

## Actual security verification

Run `make test-postgres` for real PostgreSQL login/permission tests in an isolated tmpfs cluster. The suite checks reader INSERT, UPDATE, DELETE, TRUNCATE, table/schema/TEMP creation, ALTER, DROP, direct source/ledger/seed access, SET ROLE, COPY-to-server-file and pg_read_file. Each fails with InsufficientPrivilege. Nine wrong-database connections fail, including the default administrative databases. Runtime privilege flags and memberships are checked from the owner connection. Metadata audit mutation and writer deletion/evidence mutation are denied. Cross-run and non-finite metric constraints are tested against PostgreSQL.

The reset CLI requires identical explicit run UUID arguments, an existing stopped run, exclusive simulator exclusion, and no application signal referencing the run. It locks metadata during the deletion and preserves shared topology/artifacts. Only an owner command can execute it. No reset or fault mutation endpoint exists in the API.

PostgreSQL catalog metadata remains visible according to PostgreSQL's normal catalog rules. Observation access protects operational data and private configuration. No credentials or evaluation truth are stored in table comments or catalog object names.

## Phase 03 gateway boundary

The ten-tool registry is in `custodian/agent/tool_contracts.py`. Fixed templates live in `tool_queries.py` and `db/source_reader.py`. Caller arguments accept closed component, metric, stage, status, rule and event catalogs. Run identity and immutable cutoff load from an existing investigation. Additional properties, arbitrary SQL, identifiers, commands, network/file targets, foreign evidence and unknown shipment references are rejected.

Ranges are positive RFC3339 UTC intervals of at most thirty minutes inside the finalized source run and investigation cutoff. Source connections use repeatable-read, read-only transactions, a two-second statement timeout, 500 ms lock timeout and 4 MB work memory. Detail limits are twenty rows, with fifty request samples and ten changes. Aggregate/metric facts have a two-hundred-row upper bound. Graphs are limited to three hops and thirty nodes. Stable ordering accompanies every limited source query.

Responses use the canonical version-1 typed envelope. Every successful capture gets a gateway-generated evidence UUID, typed facts, actual source keys or reproducible predicates, immutable cutoff, returned fact count and a SHA-256 digest. Structured responses cap at 8192 bytes, with a separate 2000-character log-text budget. Individual excerpts cap at 240 characters. Truncation is explicit and produces partial completeness. Empty results preserve unavailable evidence status for absence claims. Logs carry `untrusted_data=true`. Redaction covers credential patterns, bearer credentials and email addresses.

Metadata migration `002_detector_evidence.sql` adds an append-only decision ledger, signal basis/version/correlation fields, an immutable investigation-scope trigger and append-only grants for captured tool calls and evidence. `get_evidence` keeps the original source group and scope. Evidence remains reproducible after source retention. The metadata boundary contains application records only.

The new pending-batch source table has explicit writer grants. Reader access remains restricted to the existing fourteen curated views. Source-event type-name fields and source-request backlog snapshots are the only additional observation projections. The isolated PostgreSQL suite exercises every tool, attempts scope overrides against every registry entry, checks actual privilege denials, immutable evidence/cutoff, source failure, timeout, malicious logs, output bounds, cross-job references and unchanged source records.

Quality template v3 scopes contract checks to contract_validate, duplicate checks to raw_ingest and progression checks to tracking_mart. The normalize_transform context can retrieve the three checks performed by its end-to-end run. Status grouping partitions actual observed event statuses. Component grouping uses the rule's actual registered component. Cross-component rule requests and source_api quality requests are rejected. Earlier captured quality facts retain a nullable component identity for schema compatibility. Their original source predicates remain preserved.

The owner reset also serializes with the detector advisory lock and checks retained monitor state and decision windows alongside signals. This prevents a normal run from being deleted while its baseline cursor remains attached to the same run namespace. Removing retained application references requires a separate explicit owner cleanup after export.

Detector polling advances across missing chunks up to its thirty-minute query bound when later finalized evidence exists. Every missing bucket remains unknown in the immutable ledger, including outages longer than one query range. Metadata connection or transaction failures produce a bounded metadata_unavailable tool envelope with no facts or evidence authority.

## Phase 04 investigation boundary

Metadata migration `003_investigation_loop.sql` adds append-only provider reservations,
provider results, model verifications and unverified drafts. It protects job context,
budgets, model configuration, terminal state and idempotency identifiers. A unique index
allows one running investigation globally, with a session advisory lock protecting worker
ownership across processes. Provider calls run outside metadata transactions.

The investigator uses the existing ten functions. Function IDs are copied into corresponding
provider responses. Model context receives a lossless column-and-row representation of
returned facts while the original canonical envelopes remain in immutable evidence storage.
Strict host validation rejects draft schema errors and unavailable or cross-job citations.
Final semantic verification and confidence remain Phase 05 work.

The shared observation query uses scoped source-record lookups and disables query JIT to
avoid compilation and repeated whole-run joins at the source row cap. Its two-second
statement limit and read-only grants remain enforced. Detector polls use a nonblocking
transaction advisory lock, returning `busy` if another poll owns the cursor. The incident
CLI reads persisted metadata independently of polling.

Metadata migration `004_execution_quotas.sql` separates production, owner development and
protected demo execution. Earlier records receive the compatibility classification
`legacy_shared` and continue charging the previous production allowance. Original values,
timestamps and results remain immutable. The offline migration login enrolls the owner OS
UID. The runtime metadata role can only read that authority. The local owner CLI verifies
its effective UID before selecting privileged execution or alternative credentials.

Execution class, credential profile and provider scope are immutable on jobs and requests.
All classes share provider request/token accounting and reserve protection. Project bindings
and quota snapshots are append-only owner attestations. Unverified keys share conservative
accounting. The owner CLI Compose profile publishes no ports and receives no writer or
bootstrap credential. The ordinary API receives no alternative key or owner enrollment
setting. Full operator instructions are in `OWNER_DEVELOPMENT.md`.
