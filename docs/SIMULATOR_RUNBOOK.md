# Simulator runbook

All commands run from the repository root against local synthetic data. `.env` supplies separate role credentials. No Gemini calls are needed.

## Initialize and operate

```sh
make migrate
make seed
make up
curl -s http://127.0.0.1:8000/api/v1/ready
make verify-source
```

`make up` builds the existing SPA/backend image, runs the one-shot owner migrations, and starts the isolated simulator. New runs automatically seed twelve windows through the live processing path. `make seed` is optional and idempotently fills the same history. Seeds and UTC anchors select the run namespace. The anchor must align to the configured batch duration. Tick duration must divide batch duration. Restart resumes persisted progress. The simulator supports SIGTERM/SIGINT. Use `docker compose stop simulator` for graceful shutdown, or `make down` to stop the whole stack without deleting volumes.

## Public sample fault controls

```sh
# Activate the allowlisted transformation revision at the next bucket boundary.
docker compose exec -T simulator python -m logiflow.simulator control --transform v2
# Recover both revisions.
docker compose exec -T simulator python -m logiflow.simulator control
# Activate the source JSON contract change, with the normal transformation.
docker compose exec -T simulator python -m logiflow.simulator control --contract 2
# Recover and run the healthy increased-volume control.
docker compose exec -T simulator python -m logiflow.simulator control --volume 2
# Restore normal volume and revisions.
docker compose exec -T simulator python -m logiflow.simulator control
```

The control command changes an atomic file in the simulator-only state volume. Operational logs omit control selections and fault names. To observe each change, wait at least one complete bucket plus the five-second watermark. Revision changes use the next bucket boundary. Volume changes use the next tick. Neither API nor investigator has this operator surface.

## Accelerated controlled execution

Stop the running simulator before issuing seed/step commands. The advisory lock prevents concurrent writers.

```sh
docker compose stop simulator
docker compose run --rm simulator python -m logiflow.simulator step --ticks 6
docker compose up -d simulator
```

`step` executes exactly the same persisted ingestion and processing logic with no sleeping. A window finalizes only after its watermark, so six default ticks populate a bucket and a subsequent tick finalizes it. The final unfinalized bucket remains visible source data. Business records reproduce for equivalent seed, anchor, clock geometry and timed controls. Wall timestamps, measured latency and processing duration vary.

The initial acceptance sample used a previously empty run and these commands in order. All are public samples.

```sh
docker compose run --rm simulator python -m logiflow.simulator seed
docker compose run --rm simulator python -m logiflow.simulator step --ticks 5
docker compose run --rm simulator python -m logiflow.simulator control --transform v2
docker compose run --rm simulator python -m logiflow.simulator step --ticks 6
docker compose run --rm simulator python -m logiflow.simulator control --contract 2
docker compose run --rm simulator python -m logiflow.simulator step --ticks 6
docker compose run --rm simulator python -m logiflow.simulator control
docker compose run --rm simulator python -m logiflow.simulator step --ticks 7
```

## Independent reviewer export

```sh
mkdir -p .local/review
docker compose exec -T api python -m logiflow.verify > .local/review/logiflow-evidence.json
cp docs/PHASE_02_ACCEPTANCE_REPORT.md docs/LOGIFLOW_DATA_PLATFORM.md .local/review/
```

The export runs fixed queries as custodian_reader and contains source/output/reject counts, version identifiers, observed error codes, times, metrics and reconciliation checks. Share that directory and `backend/logiflow/verify.py` with Member 2 using the owner's chosen transfer method. It needs no repository write or admin access. Independent teammate review remains pending until actually performed.

For manual inspection, connect using the reader DSN inside the API container. For example, this independent aggregate query counts actual table/view records.

```sh
docker compose exec -T api python - <<'PY'
import os
import psycopg
with psycopg.connect(os.environ['LOGIFLOW_READER_DSN']) as c:
    for view in ('source_events','normalized_events','validation_results','pipeline_runs'):
        from psycopg import sql
        print(view, c.execute(sql.SQL('SELECT count(*) FROM observe.{}').format(
            sql.Identifier(view))).fetchone()[0])
PY
```

The complete per-window independent SQL is `RECONCILE` in `backend/logiflow/verify.py`. Inspection commands use read-only identities and parameterized identifiers.

## Safe reset

Export evidence first. Stop the simulator. Find the explicit target run UUID from the reader export. The following owner-only command deletes that stopped synthetic run and its dependent source records. Replace both placeholders with the same actual UUID.

```sh
docker compose stop simulator
docker compose run --rm migrate python -m logiflow.reset \
  --run-id RUN_UUID --confirm-run-id RUN_UUID
```

The command refuses a mismatched confirmation, running simulator, absent/running run or application signal reference. It keeps databases, volumes, shared hubs, artifacts and topology. It is never part of startup. Runtime credentials lack DELETE and cannot execute it. After reset, clear controls with an operator `control` command and start the simulator to seed a new clean run. PostgreSQL may retain allocated pages after row deletion.

## Checks and resources

```sh
make check-phase02
make test-e2e
docker stats --no-stream
docker compose exec -T db psql -U bootstrap_owner -d logiflow \
  -c "SELECT pg_size_pretty(pg_database_size('logiflow'));" \
  -c 'SELECT count(*),min(duration_ms),avg(duration_ms),max(duration_ms) FROM data.pipeline_runs;'
```

The PostgreSQL test target creates and removes only the fixed `custodian-phase02-tests` project. It uses random disposable credentials, a tmpfs database and no published ports. Do not concurrently run two copies of that test target. Owner database volumes remain intact.

At capacity/age limits, inspect `source_backpressure` and `source_capacity_warning` logs. The owner-approved row maximum is 2,000,000 and the source-database operating ceiling is 4,000,000,000 decimal bytes. Configure `SOURCE_MAX_ROWS` and `SOURCE_MAX_STORAGE_BYTES` within these validation maxima. Admission reserves 64 MiB of database space before seeding, each tick and each processing window. Warning thresholds are 80% and 90%. Failed size probes fail closed. Source tables, indexes and TOAST contribute to the meter. Inspect WAL, temporary files and metadata database space separately. The owner-approved 168-logical-hour age guard remains independently enforced within its existing 1–168-hour bounds. It closes admission at the horizon while retaining historical records. Logical admission age and wall-clock processing freshness are separate measurements. Preserve all historical rows and evidence during the current recovery. A stale pipeline becomes unavailable in readiness and container health. See `SIMULATOR_HEALTH_RECOVERY.md` for actual recovery, capacity and physical-allocation limitations.

## Phase 03 controls and inspection

These are public operational samples. Each control changes execution through the isolated simulator. Restore controls after a sample and allow two complete healthy windows to rearm the detector.

```sh
# Enforce two successful source requests per thirty-second window.
docker compose exec -T simulator python -m logiflow.simulator control --capacity 2
# Repeated identities with effective sink deduplication.
docker compose exec -T simulator python -m logiflow.simulator control --duplicates
# Repeated identities with an actual aggregate join defect.
docker compose exec -T simulator python -m logiflow.simulator control --duplicates --transform v3
# Actual normalized-status mapping regression.
docker compose exec -T simulator python -m logiflow.simulator control --transform v4
# Recover and drain queued source batches.
docker compose exec -T simulator python -m logiflow.simulator control
make verify-detector
curl -s 'http://127.0.0.1:8000/api/v1/signals?limit=25'
make check-phase03
```

The normal API process polls finalized observations every five seconds when both runtime database DSNs are configured. Test/CI applications use explicit polling. Signals expose pre-investigation classifications. Tool declarations are available to a subsequently authorized Phase 04 caller through `custodian.agent.tools.declarations()`. `ToolGateway.call` accepts a host investigation UUID, registered tool name and validated arguments. It loads the source run and cutoff from metadata and persists sanitized evidence. The Phase 03 tests demonstrate metadata-only probe investigations with zero provider requests.

`make test-postgres` retains the fixed `custodian-phase02-tests` disposable project name for compatibility. Its current suite includes Phase 03 coverage. It removes only that tmpfs test project. The owner's persistent database and source history remain intact.

For version v3, the Phase 02 strict reconciliation command intentionally detects disagreement between historical aggregate output and unique sink output. The Phase 03 `compare_counts` response preserves both counts and `expected_reconciliation=false`, allowing the defect to be investigated without discarding the evidence.
