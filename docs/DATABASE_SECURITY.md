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
