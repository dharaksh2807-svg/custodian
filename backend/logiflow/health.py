"""Bounded simulator health probe using its own identity."""

import os

import psycopg


def main() -> None:
    with psycopg.connect(os.environ["LOGIFLOW_WRITER_DSN"], connect_timeout=2) as conn:
        row = conn.execute("""
            SELECT max(finished_at) > clock_timestamp()-greatest(interval '90 seconds',
            2*max(bucket_end-bucket_start)) FROM data.pipeline_runs""").fetchone()
        if not row or not row[0]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
