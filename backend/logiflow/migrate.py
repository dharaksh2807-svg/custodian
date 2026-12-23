"""Offline owner migrations. Runtime services never import credentials from here."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any

import psycopg
from custodian.agent.execution import RUNTIME_UID
from psycopg import sql
from psycopg.conninfo import make_conninfo

MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"
ROLES = {
    "logiflow_writer": "LOGIFLOW_WRITER_PASSWORD",
    "custodian_reader": "CUSTODIAN_READER_PASSWORD",
    "custodian_meta": "CUSTODIAN_META_PASSWORD",
}


def apply(conn: psycopg.Connection[tuple[Any, ...]], directory: Path) -> None:
    """Serialize and atomically apply a contiguous, immutable migration history."""
    with conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(281702)")
        conn.execute("CREATE SCHEMA IF NOT EXISTS migration")
        conn.execute("REVOKE ALL ON SCHEMA migration FROM PUBLIC")
        conn.execute("""CREATE TABLE IF NOT EXISTS migration.schema_migrations (
            version text PRIMARY KEY, checksum char(64) NOT NULL,
            applied_at timestamptz NOT NULL DEFAULT clock_timestamp())""")
        files = sorted(directory.glob("*.sql"))
        applied = conn.execute(
            "SELECT version,checksum FROM migration.schema_migrations ORDER BY version"
        ).fetchall()
        if [r[0] for r in applied] != [p.name for p in files[: len(applied)]]:
            raise ValueError("inconsistent migration history")
        for index, path in enumerate(files):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if index < len(applied):
                if digest != applied[index][1]:
                    raise ValueError("applied migration checksum changed")
                continue
            conn.execute(path.read_text())
            conn.execute(
                "INSERT INTO migration.schema_migrations(version,checksum) VALUES(%s,%s)",
                (path.name, digest),
            )


def enroll_owner(target: psycopg.Connection[tuple[Any, ...]]) -> None:
    """Enroll only a non-runtime identity, preserving any existing owner authority."""
    owner_uid = os.environ.get("CUSTODIAN_OWNER_UID", "")
    if owner_uid:
        uid = int(owner_uid)
        if uid < 0 or uid == RUNTIME_UID:
            raise ValueError("owner UID must be nonnegative and distinct from runtime UID")
        target.execute(
            "INSERT INTO app.local_owner(singleton,owner_uid) VALUES(true,%s) "
            "ON CONFLICT DO NOTHING",
            (uid,),
        )
        enrolled = target.execute("SELECT owner_uid FROM app.local_owner").fetchone()
        if not enrolled or enrolled[0] != uid:
            raise ValueError("owner enrollment differs from the existing authority")


def main(*, preserve_existing: bool = False) -> None:
    admin = make_conninfo(
        host="db",
        user="bootstrap_owner",
        dbname="postgres",
        password=os.environ["POSTGRES_BOOTSTRAP_PASSWORD"],
    )
    with psycopg.connect(admin, autocommit=True) as conn:
        # Session lock also serializes role/database creation across invocations.
        conn.execute("SELECT pg_advisory_lock(281701)")
        for role, variable in ROLES.items():
            password = os.environ[variable]
            if not password or password.startswith("replace_with_"):
                raise ValueError("runtime role password must be configured")
            exists = conn.execute("SELECT 1 FROM pg_roles WHERE rolname=%s", (role,)).fetchone()
            if exists and preserve_existing:
                raise ValueError("concurrent bootstrap detected. Retry the additive upgrade")
            if not exists:
                conn.execute(sql.SQL("CREATE ROLE {} LOGIN").format(sql.Identifier(role)))
            conn.execute(
                sql.SQL(
                    "ALTER ROLE {} WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                    "NOINHERIT NOREPLICATION NOBYPASSRLS PASSWORD {}"
                ).format(sql.Identifier(role), sql.Literal(password))
            )
            if conn.execute(
                "SELECT 1 FROM pg_auth_members m JOIN pg_roles r ON r.oid=m.member "
                "WHERE r.rolname=%s",
                (role,),
            ).fetchone():
                raise ValueError("runtime role has unexpected memberships")
            conn.execute(
                sql.SQL("ALTER ROLE {} SET search_path = pg_catalog").format(sql.Identifier(role))
            )
            conn.execute(
                sql.SQL("ALTER ROLE {} SET statement_timeout = '2s'").format(sql.Identifier(role))
            )
            conn.execute(
                sql.SQL("ALTER ROLE {} SET lock_timeout = '500ms'").format(sql.Identifier(role))
            )
            conn.execute(sql.SQL("ALTER ROLE {} SET work_mem = '4MB'").format(sql.Identifier(role)))
            conn.execute(
                sql.SQL("ALTER ROLE {} SET idle_in_transaction_session_timeout = '5s'").format(
                    sql.Identifier(role)
                )
            )
        # This dedicated local cluster also has the default administrative databases.
        # PUBLIC CONNECT there would otherwise bypass per-runtime database isolation.
        for administrative_db in ("postgres", "template1"):
            conn.execute(
                sql.SQL("REVOKE CONNECT, TEMPORARY ON DATABASE {} FROM PUBLIC").format(
                    sql.Identifier(administrative_db)
                )
            )
        for database in ("logiflow", "custodian"):
            if not conn.execute(
                "SELECT 1 FROM pg_database WHERE datname=%s", (database,)
            ).fetchone():
                conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))
            conn.execute(
                sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(sql.Identifier(database))
            )
            for role in ROLES:
                conn.execute(
                    sql.SQL("REVOKE ALL ON DATABASE {} FROM {}").format(
                        sql.Identifier(database), sql.Identifier(role)
                    )
                )
            permitted = (
                ("logiflow_writer", "custodian_reader")
                if database == "logiflow"
                else ("custodian_meta",)
            )
            for role in permitted:
                conn.execute(
                    sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(
                        sql.Identifier(database), sql.Identifier(role)
                    )
                )
            with psycopg.connect(make_conninfo(admin, dbname=database)) as target:
                apply(target, MIGRATIONS / database)
                if database == "custodian":
                    enroll_owner(target)
        conn.execute("SELECT pg_advisory_unlock(281701)")
    print("Migrations verified for logiflow and custodian")


def upgrade() -> None:
    """Fresh bootstrap or additive upgrade, preserving every existing role credential."""
    admin = make_conninfo(
        host="db",
        user="bootstrap_owner",
        dbname="postgres",
        password=os.environ["POSTGRES_BOOTSTRAP_PASSWORD"],
    )
    with psycopg.connect(admin, autocommit=True) as conn:
        conn.execute("SELECT pg_advisory_lock(281701)")
        roles = conn.execute(
            "SELECT rolname,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls "
            "FROM pg_roles WHERE rolname=ANY(%s)",
            (list(ROLES),),
        ).fetchall()
        if not roles:
            # The bootstrap uses a separate connection and the same session lock.
            # Release it first. The bootstrap refuses pre-existing roles if another
            # initializer won the race, so no existing password can be overwritten.
            conn.execute("SELECT pg_advisory_unlock(281701)")
            main(preserve_existing=True)
            return
        memberships = conn.execute(
            "SELECT 1 FROM pg_auth_members WHERE member IN "
            "(SELECT oid FROM pg_roles WHERE rolname=ANY(%s)) LIMIT 1",
            (list(ROLES),),
        ).fetchone()
        if len(roles) != len(ROLES) or any(any(r[1:]) for r in roles) or memberships:
            raise ValueError("existing runtime roles require owner review")
        for database in ("logiflow", "custodian"):
            with psycopg.connect(make_conninfo(admin, dbname=database)) as target:
                apply(target, MIGRATIONS / database)
                if database == "custodian":
                    enroll_owner(target)
        conn.execute("SELECT pg_advisory_unlock(281701)")
    print("Additive migrations verified. Existing credentials preserved.")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Offline database migration owner")
    parser.add_argument("--preserve-credentials", action="store_true")
    args = parser.parse_args()
    if args.preserve_credentials:
        upgrade()
    else:
        main()
