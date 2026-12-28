"""Real PG18 acceptance in the dedicated tmpfs cluster, never the owner's volume."""

from __future__ import annotations

import json
import os
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Event, Timer
from typing import Any

import psycopg
import pytest
from custodian.api.routes import _probe_pipeline
from custodian.api.schemas import CheckState
from logiflow.migrate import MIGRATIONS, apply, main
from logiflow.simulator import Simulator, SimulatorSettings, business_tick, ident
from logiflow.verify import reconcile
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row

pytestmark = pytest.mark.integration


def dsn(user: str = "bootstrap_owner", database: str = "logiflow") -> str:
    return make_conninfo(
        host="db", dbname=database, user=user, password=os.environ["POSTGRES_BOOTSTRAP_PASSWORD"]
    )


@pytest.fixture(scope="module", autouse=True)
def migrated() -> None:
    main()
    main()


@pytest.fixture
def sim(tmp_path: Path) -> Any:
    with psycopg.connect(dsn(database="custodian"), autocommit=True) as meta:
        meta.execute("TRUNCATE app.signals, app.monitor_state, app.detector_windows CASCADE")
    with psycopg.connect(dsn(), autocommit=True) as conn:
        conn.execute("TRUNCATE data.simulation_runs CASCADE")
    settings = SimulatorSettings(
        logiflow_writer_dsn=dsn("logiflow_writer"),
        sim_seed=42,
        sim_anchor_utc=datetime(2026, 12, 19, tzinfo=UTC),
        sim_control_path=tmp_path / "control.json",
    )
    simulator = Simulator(settings)
    simulator.seed()
    yield simulator
    simulator.close()


def control(sim: Simulator, transform: str = "v1", contract: str = "1", volume: int = 1) -> None:
    sim.settings.sim_control_path.write_text(
        json.dumps(dict(transform=transform, contract=contract, volume=volume))
    )


def ticks(sim: Simulator, count: int) -> None:
    for _ in range(count):
        assert sim.tick()


def rows(query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    with psycopg.connect(dsn("custodian_reader"), row_factory=dict_row) as conn:
        return conn.execute(query, params).fetchall()


def test_fresh_schema_and_repeat_migration() -> None:
    with psycopg.connect(dsn()) as conn:
        assert conn.execute("SELECT count(*) FROM migration.schema_migrations").fetchone() == (7,)
        assert conn.execute(
            "SELECT count(*) FROM pg_tables WHERE schemaname='data'"
        ).fetchone() == (19,)
        assert conn.execute(
            "SELECT count(*) FROM pg_views WHERE schemaname='observe'"
        ).fetchone() == (16,)
        indexes = conn.execute("SELECT count(*) FROM pg_indexes WHERE schemaname='data'").fetchone()
        assert indexes and indexes[0] >= 40
    with psycopg.connect(dsn(database="custodian")) as conn:
        assert conn.execute("SELECT count(*) FROM pg_tables WHERE schemaname='app'").fetchone() == (
            30,
        )
        assert conn.execute("SELECT count(*) FROM migration.schema_migrations").fetchone() == (18,)


def test_checksum_and_inconsistent_history(tmp_path: Path) -> None:
    shutil.copytree(MIGRATIONS / "logiflow", tmp_path / "migrations")
    path = tmp_path / "migrations" / "001_platform.sql"
    path.write_text(path.read_text() + "\n-- edited\n")
    with psycopg.connect(dsn(), autocommit=True) as conn:
        with pytest.raises(ValueError, match="checksum"):
            apply(conn, path.parent)
        path.unlink()
        with pytest.raises(ValueError, match="history"):
            apply(conn, path.parent)


def test_reproducible_business_data() -> None:
    run = ident("sample")
    at = datetime(2026, 12, 19, tzinfo=UTC)
    assert business_tick(42, run, 0, at) == business_tick(42, run, 0, at)
    assert business_tick(42, run, 0, at) != business_tick(43, run, 0, at)
    assert len(business_tick(42, run, 0, at)) == 15
    assert all(e["ingested_at"] >= e["event_at"] for e in business_tick(42, run, 0, at))


def test_seed_idempotent_and_single_writer(sim: Simulator) -> None:
    sim.seed()
    assert sim.next_tick() == 0
    with pytest.raises(RuntimeError, match="already running"):
        Simulator(sim.settings)
    assert len(rows("SELECT * FROM observe.components")) == 5
    assert all(len(r["sha256"]) == 64 for r in rows("SELECT * FROM observe.artifacts"))


def test_healthy_windows_metrics_and_surge(sim: Simulator) -> None:
    ticks(sim, 13)
    baseline = rows("SELECT * FROM observe.pipeline_runs ORDER BY bucket_start")
    assert len(baseline) == 2
    assert all(r["input_count"] == r["output_count"] == 90 for r in baseline)
    assert all(r["rejected_count"] == 0 and r["status"] == "succeeded" for r in baseline)
    # Set at tick 13, volume changes immediately. Next complete window is fully doubled.
    control(sim, volume=2)
    ticks(sim, 12)
    with psycopg.connect(dsn("custodian_reader"), row_factory=dict_row) as conn:
        result = reconcile(conn)
    assert result[-1]["actual_input"] == 180
    assert all(r["completeness"] == 1 and r["error_rate"] == 0 for r in result)
    assert _probe_pipeline(dsn("custodian_reader")) == (CheckState.OK, CheckState.OK)


def test_distinct_faults_and_recovery(sim: Simulator) -> None:
    ticks(sim, 6)
    control(sim, transform="v2")
    ticks(sim, 6)
    control(sim, contract="2")
    ticks(sim, 6)
    control(sim)
    ticks(sim, 7)
    with psycopg.connect(dsn("custodian_reader"), row_factory=dict_row) as conn:
        result = reconcile(conn)
    assert [(r["actual_input"], r["actual_output"], r["actual_rejected"]) for r in result] == [
        (90, 90, 0),
        (90, 60, 0),
        (90, 0, 90),
        (90, 90, 0),
    ]
    assert [r["transform_version"] for r in result] == ["v1", "v2", "v1", "v1"]
    assert result[1]["filtered"] == 30
    reasons = rows(
        "SELECT DISTINCT detail_code FROM observe.validation_results WHERE outcome='reject'"
    )
    assert reasons == [{"detail_code": "invalid_field_type_or_shape"}]
    assert len(rows("SELECT * FROM observe.changes")) == 6


def test_restart_and_duplicate_processing(sim: Simulator) -> None:
    ticks(sim, 7)
    before = rows("SELECT * FROM observe.normalized_events ORDER BY normalized_id")
    sim.process(sim.settings.sim_anchor_utc)
    assert rows("SELECT * FROM observe.normalized_events ORDER BY normalized_id") == before
    sim.stop()
    settings = sim.settings
    sim.close()
    resumed = Simulator(settings)
    try:
        resumed.seed()
        assert resumed.next_tick() == 7
        ticks(resumed, 6)
        assert len(rows("SELECT * FROM observe.pipeline_runs")) == 2
    finally:
        resumed.close()


def test_empty_batch(sim: Simulator) -> None:
    ticks(sim, 1)
    sim.process(sim.settings.sim_anchor_utc + timedelta(seconds=30))
    empty = rows("SELECT * FROM observe.pipeline_runs")[0]
    assert empty["input_count"] == empty["output_count"] == 0
    assert empty["status"] == "succeeded"
    assert not rows("SELECT * FROM observe.metric_windows WHERE metric_name='completeness'")


def test_transaction_failure_and_retry(sim: Simulator) -> None:
    ticks(sim, 6)
    with psycopg.connect(dsn(), autocommit=True) as conn:
        conn.execute("""CREATE FUNCTION data.test_fail() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'test storage interruption'; END $$""")
        conn.execute(
            "CREATE TRIGGER test_failure BEFORE INSERT ON data.normalized_events "
            "FOR EACH ROW EXECUTE FUNCTION data.test_fail()"
        )
        try:
            with pytest.raises(psycopg.Error):
                sim.process(sim.settings.sim_anchor_utc)
            assert not rows("SELECT * FROM observe.pipeline_runs")
            assert len(rows("SELECT * FROM observe.source_events")) == 90
        finally:
            conn.execute("DROP TRIGGER test_failure ON data.normalized_events")
            conn.execute("DROP FUNCTION data.test_fail()")
    sim.process(sim.settings.sim_anchor_utc)
    assert rows("SELECT * FROM observe.pipeline_runs")[0]["output_count"] == 90


def test_duplicate_intake_and_late_terminal_guard(sim: Simulator) -> None:
    ticks(sim, 7)
    with psycopg.connect(dsn(), autocommit=True) as conn:
        conn.execute(
            """INSERT INTO data.raw_tracking_events SELECT %s,run_id,event_id,
            claimed_shipment_ref,claimed_hub_ref,event_at,%s,source_version,payload,999999
            FROM data.raw_tracking_events WHERE source_sequence=0""",
            (ident("duplicate"), sim.settings.sim_anchor_utc + timedelta(seconds=36)),
        )
        # New late scan after delivered cannot move the mart back to picked_up.
        conn.execute(
            """INSERT INTO data.raw_tracking_events SELECT %s,run_id,%s,
            claimed_shipment_ref,claimed_hub_ref,event_at,%s,source_version,payload,999998
            FROM data.raw_tracking_events WHERE source_sequence=1""",
            (
                ident("late-intake"),
                ident("late-event"),
                sim.settings.sim_anchor_utc + timedelta(seconds=36),
            ),
        )
    ticks(sim, 6)
    assert (
        rows("SELECT * FROM observe.pipeline_runs ORDER BY bucket_start")[-1]["duplicate_count"]
        == 1
    )
    assert all(
        r["current_status"] == "delivered" for r in rows("SELECT * FROM observe.current_mart")
    )
    with psycopg.connect(dsn("custodian_reader"), row_factory=dict_row) as conn:
        reconcile(conn)


def test_row_limit_backpressure(sim: Simulator) -> None:
    sim.settings.source_max_rows = 30
    ticks(sim, 2)
    assert not sim.tick()
    assert sim.next_tick() == 2
    assert len(rows("SELECT * FROM observe.source_events")) == 30


def test_storage_limit_backpressure_preserves_progress(sim: Simulator) -> None:
    ticks(sim, 2)
    before = rows("SELECT * FROM observe.source_events ORDER BY intake_id")
    size = sim.conn.execute("SELECT pg_database_size(current_database()) AS bytes").fetchone()[
        "bytes"
    ]
    sim.settings.source_max_storage_bytes = size + 64 * 1024 * 1024
    assert not sim.tick()
    assert sim.next_tick() == 2
    assert rows("SELECT * FROM observe.source_events ORDER BY intake_id") == before


@pytest.mark.parametrize("generation_enabled", [False, True])
def test_service_preserves_source_when_generation_is_held(
    sim: Simulator, generation_enabled: bool
) -> None:
    ticks(sim, 2)
    sim.settings.sim_generation_enabled = generation_enabled
    if generation_enabled:
        size = sim.conn.execute("SELECT pg_database_size(current_database()) AS n").fetchone()
        sim.settings.source_max_storage_bytes = size["n"] + 64 * 1024 * 1024
    before = rows("SELECT * FROM observe.source_events ORDER BY intake_id")
    halted = Event()
    timer = Timer(0.1, halted.set)
    timer.start()
    try:
        sim.serve(halted)
    finally:
        timer.cancel()
    assert rows("SELECT * FROM observe.source_events ORDER BY intake_id") == before
    assert sim.next_tick() == 2


def test_automatic_generation_resumes_through_normal_service_entry(sim: Simulator) -> None:
    sim.seed_history()
    halted = Event()
    timer = Timer(0.5, halted.set)
    timer.start()
    try:
        sim.serve(halted)
    finally:
        timer.cancel()
    assert sim.next_tick() == 74
    assert len(rows("SELECT * FROM observe.source_events")) == 1110


def test_dashboard_reports_configured_source_operating_bounds(sim: Simulator) -> None:
    from custodian.config import Settings
    from custodian.main import create_app
    from fastapi.testclient import TestClient

    ticks(sim, 7)
    client = TestClient(create_app(Settings(
        app_env="test",
        logiflow_reader_dsn=dsn("custodian_reader"),
        custodian_meta_dsn=dsn("custodian_meta", "custodian"),
        source_max_storage_bytes=306000000,
        source_max_rows=150000,
    )))
    response = client.get("/api/v1/platform")
    assert response.status_code == 200
    assert response.json()["storage_ceiling_bytes"] == 306000000
    assert response.json()["row_ceiling"] == 150000


def test_held_simulator_health_still_requires_database(
    sim: Simulator, monkeypatch: pytest.MonkeyPatch
) -> None:
    from logiflow.health import main as health

    monkeypatch.setenv("LOGIFLOW_WRITER_DSN", dsn("logiflow_writer"))
    monkeypatch.setenv("SIM_GENERATION_ENABLED", "false")
    health()
    monkeypatch.setenv("SIM_GENERATION_ENABLED", "true")
    with pytest.raises(SystemExit):
        health()
    monkeypatch.setenv("SIM_GENERATION_ENABLED", "false")
    monkeypatch.setenv("LOGIFLOW_WRITER_DSN", "host=127.0.0.1 port=1 connect_timeout=1")
    with pytest.raises(psycopg.OperationalError):
        health()


@pytest.mark.parametrize(
    "age_seconds,blocked",
    [(25 * 3600, False), (168 * 3600 - 5, False), (168 * 3600 - 4, True), (169 * 3600, True)],
)
def test_retention_backpressure(sim: Simulator, age_seconds: int, blocked: bool) -> None:
    ticks(sim, 1)
    with psycopg.connect(dsn(), autocommit=True) as conn:
        conn.execute(
            "UPDATE data.raw_tracking_events SET ingested_at=ingested_at-%s*interval '1 second',"
            "event_at=event_at-%s*interval '1 second'",
            (age_seconds, age_seconds),
        )
    before = rows("SELECT * FROM observe.source_events ORDER BY intake_id")
    assert sim.tick() is not blocked
    assert sim.next_tick() == (1 if blocked else 2)
    if blocked:
        assert rows("SELECT * FROM observe.source_events ORDER BY intake_id") == before


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO observe.components VALUES('x','x','x','source',true)",
        "UPDATE observe.components SET active=false",
        "DELETE FROM observe.components",
        "TRUNCATE data.raw_tracking_events",
        "CREATE TABLE observe.forbidden(id int)",
        "CREATE TABLE public.forbidden(id int)",
        "CREATE TEMP TABLE forbidden(id int)",
        "CREATE SCHEMA forbidden",
        "ALTER VIEW observe.components RENAME TO forbidden",
        "DROP VIEW observe.components",
        "SELECT * FROM data.raw_tracking_events",
        "SELECT * FROM migration.schema_migrations",
        "SELECT * FROM data.simulation_runs",
        "SET ROLE logiflow_writer",
        "COPY observe.components TO '/tmp/forbidden.csv'",
        "SELECT pg_read_file('/etc/passwd')",
    ],
)
def test_reader_privilege_denials(statement: str) -> None:
    with (
        psycopg.connect(dsn("custodian_reader"), autocommit=True) as conn,
        pytest.raises(psycopg.errors.InsufficientPrivilege),
    ):
        conn.execute(statement)


@pytest.mark.parametrize(
    ("role", "database"),
    [
        ("custodian_reader", "custodian"),
        ("logiflow_writer", "custodian"),
        ("custodian_meta", "logiflow"),
        *[
            (role, database)
            for role in ("custodian_reader", "logiflow_writer", "custodian_meta")
            for database in ("postgres", "template1")
        ],
    ],
)
def test_cross_database_denial(role: str, database: str) -> None:
    with pytest.raises(psycopg.OperationalError, match="permission denied"):
        psycopg.connect(dsn(role, database))


def test_constraints_and_cross_run_denial(sim: Simulator) -> None:
    ticks(sim, 7)
    with psycopg.connect(dsn(), autocommit=True) as conn:
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute("UPDATE data.pipeline_runs SET input_count=-1")
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute("UPDATE data.metric_windows SET value='NaN'::float8")
        with pytest.raises(psycopg.errors.CheckViolation):
            conn.execute("UPDATE data.metric_windows SET value='Infinity'::float8")
        conn.execute(
            "INSERT INTO data.simulation_runs SELECT %s,seed,anchor_at,started_at,"
            "ended_at,dataset_version,status FROM data.simulation_runs LIMIT 1",
            (ident("other"),),
        )
        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            conn.execute("UPDATE data.normalized_events SET run_id=%s", (ident("other"),))


def test_observation_allowlist_and_meta_grants() -> None:
    columns = rows(
        "SELECT table_name,column_name FROM information_schema.columns WHERE table_schema='observe'"
    )
    assert not (
        {r["column_name"] for r in columns}
        & {"payload", "seed", "anchor_at", "password", "fault", "case_id"}
    )
    with psycopg.connect(dsn("custodian_meta", "custodian"), autocommit=True) as conn:
        conn.execute(
            "INSERT INTO app.audit_events(occurred_at,action,actor_type,target,outcome,details) "
            "VALUES(now(),'test','operator','local','ok','{}')"
        )
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("UPDATE app.audit_events SET action='modified'")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("SELECT * FROM migration.schema_migrations")
    with psycopg.connect(dsn()) as conn:
        assert not conn.execute("""SELECT 1 FROM pg_auth_members m JOIN pg_roles r
            ON r.oid=m.member WHERE r.rolname IN
            ('custodian_reader','logiflow_writer','custodian_meta')""").fetchall()
        assert all(
            not any(row)
            for row in conn.execute("""SELECT rolsuper,rolcreatedb,
            rolcreaterole,rolreplication,rolbypassrls FROM pg_roles WHERE rolname IN
            ('custodian_reader','logiflow_writer','custodian_meta')""").fetchall()
        )


def test_stale_readiness_and_restricted_writer(sim: Simulator) -> None:
    ticks(sim, 7)
    with psycopg.connect(dsn(), autocommit=True) as conn:
        conn.execute(
            "UPDATE data.pipeline_runs SET started_at=started_at-interval '3 minutes',"
            "finished_at=finished_at-interval '3 minutes'"
        )
    assert _probe_pipeline(dsn("custodian_reader")) == (
        CheckState.UNAVAILABLE,
        CheckState.UNAVAILABLE,
    )
    with psycopg.connect(dsn("logiflow_writer"), autocommit=True) as conn:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("DELETE FROM data.raw_tracking_events")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("UPDATE data.logs SET message='changed'")


def test_reset_scope_and_pin_guard(sim: Simulator) -> None:
    from logiflow.reset import reset

    ticks(sim, 7)
    with pytest.raises(ValueError, match="confirmation"):
        reset(sim.run, ident("wrong"))
    with pytest.raises(ValueError, match="stop the simulator"):
        reset(sim.run, sim.run)
    sim.stop()
    sim.close()
    with psycopg.connect(dsn(database="custodian"), autocommit=True) as conn:
        conn.execute(
            """INSERT INTO app.signals
            (signal_id,source_run_id,component_id,metric_name,window_start,window_end,
            observed,baseline,threshold,classification,severity,reason_code,metric_source_ids,
            dedup_key,created_at) VALUES(%s,%s,'tracking_mart','output_count',
            now(),now()+interval '30 seconds',1,NULL,NULL,
            'candidate','info','test','[]','test',now())""",
            (ident("test-signal"), sim.run),
        )
        try:
            with pytest.raises(ValueError, match="retained application evidence"):
                reset(sim.run, sim.run)
        finally:
            conn.execute("DELETE FROM app.signals WHERE dedup_key='test'")
    reset(sim.run, sim.run)
    assert not rows("SELECT * FROM observe.source_events")
    assert len(rows("SELECT * FROM observe.components")) == 5


def test_persisted_seed_reproducibility(sim: Simulator) -> None:
    ticks(sim, 7)
    first = rows("SELECT * FROM observe.source_events ORDER BY source_sequence")
    outputs = rows(
        "SELECT normalized_id,event_id,shipment_id,normalized_status,event_at "
        "FROM observe.normalized_events ORDER BY normalized_id"
    )
    sim.stop()
    sim.close()
    with psycopg.connect(dsn(), autocommit=True) as conn:
        conn.execute("TRUNCATE data.simulation_runs CASCADE")
    replayed = Simulator(sim.settings)
    try:
        replayed.seed()
        ticks(replayed, 7)
        assert rows("SELECT * FROM observe.source_events ORDER BY source_sequence") == first
        assert (
            rows(
                "SELECT normalized_id,event_id,shipment_id,normalized_status,event_at "
                "FROM observe.normalized_events ORDER BY normalized_id"
            )
            == outputs
        )
    finally:
        replayed.close()


def test_unknown_reference_rejects_and_clock_change_refused(sim: Simulator) -> None:
    ticks(sim, 6)
    with psycopg.connect(dsn(), autocommit=True) as conn:
        conn.execute(
            "UPDATE data.raw_tracking_events SET claimed_shipment_ref='invalid-ref' "
            "WHERE source_sequence=0"
        )
    sim.process(sim.settings.sim_anchor_utc)
    assert rows("SELECT * FROM observe.pipeline_runs")[0]["rejected_count"] == 1
    assert (
        rows("SELECT * FROM observe.validation_results WHERE outcome='reject'")[0]["detail_code"]
        == "unknown_reference"
    )
    sim.stop()
    sim.close()
    altered = sim.settings.model_copy(update={"sim_tick_sec": 10})
    changed = Simulator(altered)
    try:
        with pytest.raises(ValueError, match="clock configuration differs"):
            changed.seed()
    finally:
        changed.close()


def test_seed_history_uses_live_path_and_is_idempotent(sim: Simulator) -> None:
    sim.seed_history()
    assert sim.next_tick() == 73
    assert len(rows("SELECT * FROM observe.pipeline_runs")) == 12
    sim.seed_history()
    assert sim.next_tick() == 73
    with psycopg.connect(dsn("custodian_reader"), row_factory=dict_row) as conn:
        reconcile(conn)


def test_filtered_duplicate_reconciliation(sim: Simulator) -> None:
    ticks(sim, 6)
    control(sim, transform="v2")
    ticks(sim, 1)
    with psycopg.connect(dsn(), autocommit=True) as conn:
        conn.execute(
            """INSERT INTO data.raw_tracking_events SELECT %s,run_id,event_id,
            claimed_shipment_ref,claimed_hub_ref,event_at,%s,source_version,payload,999999
            FROM data.raw_tracking_events WHERE source_sequence=2""",
            (ident("filtered-duplicate"), sim.settings.sim_anchor_utc + timedelta(seconds=36)),
        )
    ticks(sim, 6)
    with psycopg.connect(dsn("custodian_reader"), row_factory=dict_row) as conn:
        result = reconcile(conn)
    assert result[-1]["actual_input"] == 91
    assert result[-1]["actual_output"] == 60
    assert result[-1]["actual_duplicates"] == 0
    assert result[-1]["filtered"] == 31


def test_additive_upgrade_preserves_existing_credentials_and_history() -> None:
    from logiflow.migrate import upgrade

    with psycopg.connect(dsn(database="postgres")) as conn:
        before = conn.execute(
            "SELECT rolname,rolpassword FROM pg_authid ORDER BY rolname"
        ).fetchall()
    histories = {}
    for database in ("logiflow", "custodian"):
        with psycopg.connect(dsn(database=database)) as conn:
            histories[database] = conn.execute(
                "SELECT * FROM migration.schema_migrations ORDER BY version"
            ).fetchall()
    upgrade()
    with psycopg.connect(dsn(database="postgres")) as conn:
        assert (
            conn.execute("SELECT rolname,rolpassword FROM pg_authid ORDER BY rolname").fetchall()
            == before
        )
    for database in histories:
        with psycopg.connect(dsn(database=database)) as conn:
            assert (
                conn.execute(
                    "SELECT * FROM migration.schema_migrations ORDER BY version"
                ).fetchall()
                == histories[database]
            )


def test_additive_upgrade_refuses_unexpected_runtime_memberships() -> None:
    from logiflow.migrate import upgrade

    with psycopg.connect(dsn(database="postgres"), autocommit=True) as conn:
        conn.execute("GRANT custodian_meta TO custodian_reader")
        try:
            with pytest.raises(ValueError, match="owner review"):
                upgrade()
        finally:
            conn.execute("REVOKE custodian_meta FROM custodian_reader")
