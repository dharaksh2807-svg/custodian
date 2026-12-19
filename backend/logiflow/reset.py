"""Explicit offline deletion of one unreferenced synthetic run, using owner credentials."""

from __future__ import annotations

import argparse
import os
from uuid import UUID

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

# Child-before-parent order. Shared hubs, topology and artifacts are preserved.
TABLES = (
    "logs",
    "metric_windows",
    "mart_shipment_status",
    "mart_window_stats",
    "validation_results",
    "normalized_events",
    "pipeline_runs",
    "source_requests",
    "source_pending_batches",
    "changes",
    "raw_tracking_events",
    "shipments",
    "simulation_runs",
)


def reset(run: UUID, confirmation: UUID) -> None:
    if run != confirmation:
        raise ValueError("confirmation must equal the explicit run UUID")
    admin = make_conninfo(
        host="db",
        user="bootstrap_owner",
        dbname="logiflow",
        password=os.environ["POSTGRES_BOOTSTRAP_PASSWORD"],
    )
    with psycopg.connect(admin) as conn:
        locked = conn.execute("SELECT pg_try_advisory_xact_lock(281703)").fetchone()
        if not locked or not locked[0]:
            raise ValueError("stop the simulator before reset")
        # Lock metadata against concurrent incident creation during the reset.
        with psycopg.connect(make_conninfo(admin, dbname="custodian")) as meta:
            meta.execute("SELECT pg_advisory_xact_lock(281704)")
            meta.execute(
                "LOCK TABLE app.signals,app.monitor_state,app.detector_windows IN SHARE MODE"
            )
            if meta.execute(
                """SELECT 1 FROM app.signals WHERE source_run_id=%s
                UNION ALL SELECT 1 FROM app.monitor_state WHERE run_id=%s
                UNION ALL SELECT 1 FROM app.detector_windows WHERE source_run_id=%s LIMIT 1""",
                (run, run, run),
            ).fetchone():
                raise ValueError("run is referenced by retained application evidence")
            state = conn.execute(
                "SELECT status FROM data.simulation_runs WHERE run_id=%s", (run,)
            ).fetchone()
            if not state or state[0] != "stopped":
                raise ValueError("an existing stopped synthetic run is required")
            for table in TABLES:
                conn.execute(
                    sql.SQL("DELETE FROM data.{} WHERE run_id=%s").format(sql.Identifier(table)),
                    (run,),
                )
            conn.commit()
    print("Confirmed synthetic run removed")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", type=UUID, required=True)
    parser.add_argument("--confirm-run-id", type=UUID, required=True)
    args = parser.parse_args()
    reset(args.run_id, args.confirm_run_id)


if __name__ == "__main__":
    main()
