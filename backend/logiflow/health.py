"""Bounded simulator health probe using its own identity."""

import psycopg

from logiflow.simulator import SimulatorSettings


def main() -> None:
    settings = SimulatorSettings()
    with psycopg.connect(settings.logiflow_writer_dsn, connect_timeout=2) as conn:
        conn.read_only = True
        if not settings.sim_generation_enabled:
            conn.execute("SELECT 1")
            return
        row = conn.execute("""
            SELECT max(finished_at) > clock_timestamp()-greatest(interval '90 seconds',
            2*max(bucket_end-bucket_start)) FROM data.pipeline_runs""").fetchone()
        if not row or not row[0]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
