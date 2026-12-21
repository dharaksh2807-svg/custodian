"""Durable Phase 04 queue, lifecycle, append-only operational trace and drafts."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from custodian.agent.credentials import credential_revision
from custodian.agent.execution import Execution
from custodian.agent.framework import policy_snapshot
from custodian.agent.prompts import VERSION
from custodian.agent.tools import sanitize
from custodian.config import Settings
from custodian.db.source_reader import connect
from custodian.monitor.catalog import CATALOG
from custodian.monitor.service import safe_json

RUNNER_LOCK = 281705
QUEUE_LOCK = 281706


class InvestigationError(ValueError):
    pass


class Metadata:
    def __init__(self, settings: Settings):
        if not settings.custodian_meta_dsn:
            raise InvestigationError("metadata_unconfigured")
        self.settings = settings
        self.dsn = settings.custodian_meta_dsn.get_secret_value()

    def connect(self, *, autocommit: bool = False) -> psycopg.Connection[dict[str, Any]]:
        return psycopg.connect(
            self.dsn,
            row_factory=dict_row,
            connect_timeout=2,
            autocommit=autocommit,
            options="-c statement_timeout=2000 -c lock_timeout=500",
        )

    @staticmethod
    def event(
        conn: psycopg.Connection[dict[str, Any]], job: UUID, kind: str, payload: dict[str, Any]
    ) -> None:
        conn.execute(
            "SELECT investigation_id FROM app.investigations WHERE investigation_id=%s FOR UPDATE",
            (job,),
        )
        conn.execute(
            """INSERT INTO app.investigation_events
            (investigation_id,occurred_at,event_type,safe_payload,seq)
            SELECT %s,clock_timestamp(),%s,%s,coalesce(max(seq),0)+1
            FROM app.investigation_events WHERE investigation_id=%s""",
            (job, kind, Jsonb(sanitize(safe_json(payload))), job),
        )

    def trace(self, job: UUID, kind: str, payload: dict[str, Any]) -> None:
        with self.connect() as conn:
            self.event(conn, job, kind, payload)

    def foreign_evidence(self, job: UUID, references: set[UUID]) -> set[UUID]:
        # Classification only. Never return another investigation's facts or owner ID.
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT evidence_id FROM app.evidence WHERE evidence_id=ANY(%s) "
                "AND investigation_id<>%s LIMIT 168",
                (list(references), job),
            ).fetchall()
        return {row["evidence_id"] for row in rows}

    @contextmanager
    def runner_lock(self) -> Iterator[bool]:
        # No long transaction around the provider. Lock is released on process/connection death.
        with self.connect(autocommit=True) as conn:
            result = conn.execute(
                "SELECT pg_try_advisory_lock(%s) AS acquired", (RUNNER_LOCK,)
            ).fetchone()
            acquired = bool(result and result["acquired"])
            try:
                yield acquired
            finally:
                if acquired:
                    conn.execute("SELECT pg_advisory_unlock(%s)", (RUNNER_LOCK,))

    def enqueue(self, incident: UUID, key: UUID, *, execution: Execution | None = None) -> UUID:
        execution = execution or Execution.resolve(self)
        execution.authorize(self)
        now = datetime.now(UTC)
        with self.connect() as conn:
            conn.execute("SELECT pg_advisory_xact_lock(%s)", (QUEUE_LOCK,))
            existing = conn.execute(
                ("SELECT * FROM app.investigations WHERE idempotency_key=%s"),
                (key,),
            ).fetchone()
            if existing:
                if existing["incident_id"] != incident:
                    raise InvestigationError("idempotency_conflict")
                if not execution.matches(existing):
                    raise InvestigationError("execution_scope_mismatch")
                return UUID(str(existing["investigation_id"]))
            signal = conn.execute(
                """SELECT s.* FROM app.signals s JOIN app.incidents i
                USING(signal_id) WHERE i.incident_id=%s AND s.classification='real_incident' """,
                (incident,),
            ).fetchone()
            if not signal:
                raise InvestigationError("incident_unavailable")
            prior = conn.execute(
                (
                    "SELECT * FROM app.investigations WHERE incident_id=%s ORDER "
                    "BY attempt DESC LIMIT 1"
                ),
                (incident,),
            ).fetchone()
            if prior and prior["state"] in ("queued", "running"):
                raise InvestigationError("duplicate_active")
            if prior and now - prior["queued_at"] < timedelta(minutes=1):
                raise InvestigationError("retry_throttled")
            count = conn.execute(
                "SELECT count(*) AS n FROM app.investigations WHERE state='queued'"
            ).fetchone()
            if count and count["n"] >= self.settings.job_max_queue:
                raise InvestigationError("queue_full")
            if not self.settings.logiflow_reader_dsn:
                raise InvestigationError("source_unconfigured")
            with connect(self.settings.logiflow_reader_dsn.get_secret_value()) as source:
                bounds = source.execute(
                    (
                        "SELECT min(bucket_start) AS first,max(bucket_end) AS last,\n"
                        "                    max(finished_at) AS latest FROM "
                        "observe.pipeline_runs WHERE run_id=%s AND finished_at<=%s"
                    ),
                    (signal["source_run_id"], now),
                ).fetchone()
                if not bounds or not bounds["latest"]:
                    raise InvestigationError("source_unavailable")
                if now - bounds["latest"] > timedelta(seconds=90) or bounds["last"] - signal[
                    "window_end"
                ] > timedelta(seconds=60):
                    raise InvestigationError("expired_source_observation")
                components = source.execute(
                    "SELECT component_id,domain,display_name FROM "
                    "observe.components WHERE active ORDER BY component_id LIMIT "
                    "30"
                ).fetchall()
                recorded = source.execute(
                    (
                        "SELECT DISTINCT component_id FROM observe.pipeline_runs "
                        "WHERE run_id=%s AND finished_at<=%s LIMIT 30"
                    ),
                    (signal["source_run_id"], now),
                ).fetchall()
            # Explicit field allowlist: no basis/debug/control/ground-truth text reaches the model.
            selected = {
                name: signal[name].isoformat()
                if isinstance(signal[name], datetime)
                else signal[name]
                for name in (
                    "signal_id",
                    "component_id",
                    "metric_name",
                    "window_start",
                    "window_end",
                    "observed",
                    "baseline",
                    "severity",
                    "metric_source_ids",
                )
            }
            context = safe_json(
                {
                    "signal": selected,
                    "components": components,
                    "metric_catalog": CATALOG,
                    "recorded_pipeline_components": recorded,
                    "allowed_start": max(
                        bounds["first"], signal["window_start"] - timedelta(minutes=6)
                    ).isoformat(),
                    "allowed_end": signal["window_end"].isoformat(),
                    "cutoff_at": now.isoformat(),
                    "synthetic": True,
                    "investigation_policy": policy_snapshot(),
                }
            )
            job = uuid4()
            conn.execute(
                """INSERT INTO app.investigations
                (investigation_id,incident_id,attempt,state,queued_at,cutoff_at,model_id,
                 prompt_version,config_hash,provider_mode,request_count,tool_count,context,
                 request_limit,tool_limit,timeout_seconds,idempotency_key,execution_class,
                 credential_profile,provider_scope,credential_revision,
                 provider_timeout_seconds,budget_policy_version)
                VALUES(%s,%s,%s,'queued',%s,%s,%s,%s,%s,%s,0,0,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    job,
                    incident,
                    prior["attempt"] + 1 if prior else 1,
                    now,
                    now,
                    self.settings.gemini_model
                    if self.settings.provider_mode == "live"
                    else "mock-scripted-v1",
                    VERSION,
                    self.settings.config_hash(),
                    self.settings.provider_mode,
                    Jsonb(context),
                    self.settings.job_max_requests,
                    self.settings.job_max_tools,
                    self.settings.job_timeout_sec,
                    key,
                    execution.classification,
                    execution.credential_profile,
                    execution.provider_scope,
                    credential_revision(self.settings, execution.credential_profile),
                    self.settings.provider_request_timeout_sec,
                    "investigation-budget-v2",
                ),
            )
            self.event(
                conn,
                job,
                "queued",
                {
                    "incident_id": incident,
                    "execution_class": execution.classification,
                    "credential_profile": execution.credential_profile,
                    "provider_scope": execution.provider_scope,
                },
            )
            return job

    def recover(self) -> None:
        # Caller holds RUNNER_LOCK. An extant worker cannot be interrupted by another process.
        with self.connect() as conn:
            jobs = conn.execute(
                "SELECT investigation_id FROM app.investigations WHERE state='running' FOR UPDATE"
            ).fetchall()
            for job in jobs:
                self._finish(
                    conn, job["investigation_id"], "interrupted", "service_restart", None, []
                )

    def claim(
        self, job: UUID | None = None, *, execution: Execution | None = None
    ) -> dict[str, Any] | None:
        execution = execution or Execution.resolve(self)
        execution.authorize(self)
        with self.connect() as conn:
            selected = conn.execute(
                """SELECT * FROM app.investigations
                WHERE state='queued' AND (%s::uuid IS NULL OR investigation_id=%s)
                AND execution_class=%s AND credential_profile=%s AND provider_scope=%s
                ORDER BY queued_at,investigation_id LIMIT 1 FOR UPDATE""",
                (
                    job,
                    job,
                    execution.classification,
                    execution.credential_profile,
                    execution.provider_scope,
                ),
            ).fetchone()
            if not selected:
                return None
            job = selected["investigation_id"]
            if selected["cancel_requested"] or datetime.now(UTC) - selected[
                "cutoff_at"
            ] > timedelta(seconds=60):
                self._finish(
                    conn,
                    job,
                    "inconclusive",
                    "cancelled" if selected["cancel_requested"] else "expired_cutoff",
                    None,
                    [],
                )
                return None
            row = conn.execute(
                """UPDATE app.investigations SET state='running',start_at=clock_timestamp(),
                deadline_at=clock_timestamp()+timeout_seconds*interval '1 second'
                WHERE investigation_id=%s RETURNING *""",
                (job,),
            ).fetchone()
            conn.execute(
                (
                    "UPDATE app.incidents SET "
                    "state='investigating',updated_at=clock_timestamp() WHERE "
                    "incident_id=%s"
                ),
                (selected["incident_id"],),
            )
            self.event(
                conn,
                job,
                "started",
                {"prompt_version": VERSION, "provider_mode": selected["provider_mode"]},
            )
            return row

    def status(self, job: UUID) -> dict[str, Any]:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM app.investigations WHERE investigation_id=%s", (job,)
            ).fetchone()
            if not row:
                raise InvestigationError("unknown_investigation")
            return row

    def cancel(self, job: UUID) -> None:
        with self.connect() as conn:
            changed = conn.execute(
                (
                    "UPDATE app.investigations SET cancel_requested=true WHERE "
                    "investigation_id=%s AND state IN ('queued','running') "
                    "RETURNING investigation_id"
                ),
                (job,),
            ).fetchone()
            if changed:
                self.event(conn, job, "cancel_requested", {})

    def _finish(
        self,
        conn: psycopg.Connection[dict[str, Any]],
        job: UUID,
        state: str,
        code: str,
        draft: dict[str, Any] | None,
        claims: list[dict[str, Any]],
    ) -> None:
        from custodian.agent.contracts import inconclusive

        row = conn.execute(
            "SELECT * FROM app.investigations WHERE investigation_id=%s FOR UPDATE", (job,)
        ).fetchone()
        if not row or row["state"] not in ("queued", "running"):
            return
        result = draft or inconclusive(code).model_dump(mode="json")
        conn.execute(
            """INSERT INTO app.investigation_drafts
            (investigation_id,schema_version,technical_status,draft,claim_refs)
            VALUES(%s,'draft-1',%s,%s,%s)""",
            (job, code, Jsonb(result), Jsonb(claims)),
        )
        conn.execute(
            """UPDATE app.investigations SET state=%s,termination_code=%s,end_at=clock_timestamp(),
            wall_ms=CASE WHEN start_at IS NULL THEN 0 ELSE
            greatest(0,extract(epoch FROM clock_timestamp()-start_at)*1000)::int END
            WHERE investigation_id=%s""",
            (state, code, job),
        )
        conn.execute(
            "UPDATE app.incidents SET state=%s,updated_at=clock_timestamp() WHERE incident_id=%s",
            ("interrupted" if state == "interrupted" else "inconclusive", row["incident_id"]),
        )
        self.event(
            conn,
            job,
            "terminal",
            {"state": state, "technical_status": code, "verification_state": "unverified"},
        )
        conn.execute(
            (
                "INSERT INTO "
                "app.audit_events(occurred_at,action,actor_type,investigation_id,target,outcome,details)"
                "\n"
                "            "
                "VALUES(clock_timestamp(),'investigation_terminal','system',%s,%s,%s,%s)"
            ),
            (job, str(job), state, Jsonb({"termination_code": code})),
        )

    def finish(
        self,
        job: UUID,
        state: str,
        code: str,
        draft: dict[str, Any] | None = None,
        claims: list[dict[str, Any]] | None = None,
    ) -> None:
        with self.connect() as conn:
            self._finish(conn, job, state, code, draft, claims or [])

    def export(self, job: UUID) -> dict[str, Any]:
        job_status = self.status(job)
        job_status.pop("credential_revision", None)
        result = {"investigation": safe_json(job_status)}
        with self.connect() as conn:
            # Fixed tables only; provider raw text/thoughts/signatures are deliberately not stored.
            for name, query in {
                "draft": "SELECT * FROM app.investigation_drafts WHERE investigation_id=%s",
                ("trace"): (
                    "SELECT * FROM app.investigation_events WHERE investigation_id=%s ORDER BY seq"
                ),
                "tools": "SELECT * FROM app.tool_calls WHERE investigation_id=%s ORDER BY seq",
                ("evidence"): (
                    "SELECT * FROM app.evidence WHERE investigation_id=%s ORDER "
                    "BY retrieved_at,evidence_id"
                ),
                "provider": """SELECT q.*,r.status,r.error_code,r.input_tokens,r.output_tokens,
                    r.thinking_tokens,r.total_tokens,r.safe_response FROM app.provider_requests q
                    LEFT JOIN app.provider_results r USING(request_id) WHERE investigation_id=%s
                    ORDER BY requested_at""",
            }.items():
                result[name] = safe_json(conn.execute(query, (job,)).fetchall())
        return result
