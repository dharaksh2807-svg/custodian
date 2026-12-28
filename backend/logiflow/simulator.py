"""Synthetic source and transactional pipeline. Operator CLI only, no model calls."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import signal
import time
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from pathlib import Path
from threading import Event
from typing import Any
from uuid import NAMESPACE_URL, UUID, uuid5

import psycopg
from custodian.evidence.contracts import contract_violations, json_type, manifest_schema
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

STATUSES = ("created", "picked_up", "in_transit", "at_hub", "out_for_delivery", "delivered")
TRANSFORMS = {"v1": "TRUE", "v2": "r.payload->>'status' <> 'delivered'", "v3": "TRUE", "v4": "TRUE"}
AGGREGATE_JOIN = """SELECT count(*) AS n FROM data.normalized_events n
 JOIN data.raw_tracking_events r USING(run_id,event_id)
 WHERE n.pipeline_run_id=%s AND r.ingested_at>=%s AND r.ingested_at<%s"""
STATUS_MAPPING = {"created": "delivered", "delivered": "created"}
COMPONENTS = (
    "source_api",
    "raw_ingest",
    "contract_validate",
    "normalize_transform",
    "tracking_mart",
)
STORAGE_RESERVE_BYTES = 64 * 1024 * 1024


class StorageBackpressure(RuntimeError):
    """Preserve queued work when storage admission closes."""


class SimulatorSettings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")
    logiflow_writer_dsn: str = Field(repr=False)
    sim_seed: int = 20261219
    sim_anchor_utc: datetime = Field(default_factory=lambda: datetime.now(UTC))
    sim_tick_sec: int = Field(default=5, ge=1, le=30)
    sim_batch_sec: int = Field(default=30, ge=5, le=300)
    sim_generation_enabled: bool = True
    source_retention_hours: int = Field(default=168, ge=1, le=168)
    source_max_rows: int = Field(default=2_000_000, ge=1, le=2_000_000)
    source_max_storage_bytes: int = Field(
        default=4_000_000_000, gt=STORAGE_RESERVE_BYTES, le=4_000_000_000
    )
    sim_control_path: Path = Path("/state/control.json")

    def validate_clock(self) -> None:
        if self.sim_anchor_utc.utcoffset() != timedelta(0):
            raise ValueError("anchor must be UTC")
        if int(self.sim_anchor_utc.timestamp()) % self.sim_batch_sec:
            raise ValueError("anchor must align to a batch boundary")
        if self.sim_batch_sec % self.sim_tick_sec:
            raise ValueError("batch duration must be divisible by tick duration")


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    status: str
    contract_version: str

    def valid(self) -> bool:
        return not contract_violations(self.model_dump(), expected_contract())


def expected_contract() -> dict[str, Any]:
    return {
        "status": {"type": "string", "enum": list(STATUSES)},
        "contract_version": {"type": "string", "enum": ["1"]},
    }


def ident(*parts: object) -> UUID:
    return uuid5(NAMESPACE_URL, "/".join(str(p) for p in ("custodian/logiflow/1", *parts)))


def business_tick(
    seed: int, run: UUID, tick: int, at: datetime, volume: int = 1
) -> list[dict[str, Any]]:
    """Pure deterministic business data. Wall timings are measured separately."""
    rng = random.Random(f"{seed}:{tick}")  # noqa: S311 -- reproducible synthetic domain
    events = []
    for shipment in range(5 * volume):
        shipment_id = ident(run, tick, shipment)
        origin, destination = rng.sample(("H01", "H02", "H03"), 2)
        service = rng.choice(("standard", "express"))
        for stage, (status, offset) in enumerate(
            (("created", -7200), ("picked_up", -3600), ("delivered", 0))
        ):
            sequence = tick * 1000 + shipment * 3 + stage
            events.append(
                dict(
                    intake_id=ident(run, "intake", sequence),
                    run_id=run,
                    event_id=ident(run, "event", sequence),
                    shipment_id=shipment_id,
                    origin=origin,
                    destination=destination,
                    service_level=service,
                    event_at=at + timedelta(seconds=offset),
                    ingested_at=at + timedelta(seconds=1),
                    sequence=sequence,
                    payload={"status": status, "contract_version": "1"},
                )
            )
    return events


class Simulator:
    def __init__(self, settings: SimulatorSettings):
        settings.validate_clock()
        self.settings = settings
        self.dataset_version = (
            "1"
            if (settings.sim_tick_sec, settings.sim_batch_sec) == (5, 30)
            else f"1/tick={settings.sim_tick_sec}/batch={settings.sim_batch_sec}"
        )
        self.run = ident(settings.sim_seed, settings.sim_anchor_utc.isoformat())
        self.conn = psycopg.connect(
            settings.logiflow_writer_dsn, row_factory=dict_row, autocommit=True, connect_timeout=3
        )
        # A single writer process owns all runs, including global row-limit accounting.
        locked = self.conn.execute("SELECT pg_try_advisory_lock(281703) AS locked").fetchone()
        if not locked or not locked["locked"]:
            self.conn.close()
            raise RuntimeError("simulator already running")

    def close(self) -> None:
        self.conn.close()

    def seed(self) -> None:
        if not self.storage_available():
            raise StorageBackpressure("source_storage_backpressure")
        with self.conn.transaction():
            self.conn.execute(
                """INSERT INTO data.simulation_runs VALUES (%s,%s,%s,%s,NULL,%s,'running')
                ON CONFLICT DO NOTHING""",
                (
                    self.run,
                    self.settings.sim_seed,
                    self.settings.sim_anchor_utc,
                    datetime.now(UTC),
                    self.dataset_version,
                ),
            )
            existing = self.conn.execute(
                "SELECT dataset_version FROM data.simulation_runs WHERE run_id=%s", (self.run,)
            ).fetchone()
            if not existing or existing["dataset_version"] != self.dataset_version:
                raise ValueError("run clock configuration differs, choose a new anchor")
            for hub in ("H01", "H02", "H03"):
                self.conn.execute(
                    "INSERT INTO data.hubs VALUES(%s,%s,%s) ON CONFLICT DO NOTHING",
                    (hub, f"Synthetic {hub}", f"Region {hub[-1]}"),
                )
            for index, component in enumerate(COMPONENTS):
                kind = "source" if index == 0 else "store" if index == 4 else "pipeline"
                self.conn.execute(
                    "INSERT INTO data.components VALUES(%s,%s,%s,%s,true) ON CONFLICT DO NOTHING",
                    (
                        component,
                        ("source", "ingestion", "contract", "transformation", "data_quality")[
                            index
                        ],
                        component,
                        kind,
                    ),
                )
            for upstream, downstream in pairwise(COMPONENTS):
                self.conn.execute(
                    """INSERT INTO data.dependency_edges VALUES(%s,%s,%s,%s,NULL,
                    'feeds') ON CONFLICT DO NOTHING""",
                    (
                        ident(upstream, downstream),
                        upstream,
                        downstream,
                        datetime(2020, 1, 1, tzinfo=UTC),
                    ),
                )
            for version, expression in TRANSFORMS.items():
                implementation = (
                    AGGREGATE_JOIN
                    if version == "v3"
                    else json.dumps(STATUS_MAPPING, sort_keys=True)
                    if version == "v4"
                    else f"WHERE {expression}"
                )
                self.conn.execute(
                    """INSERT INTO data.artifacts VALUES(%s,'normalize_transform',
                    'transform',%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                    (
                        ident("transform", version),
                        version,
                        hashlib.sha256(
                            (expression if version in ("v1", "v2") else implementation).encode()
                        ).hexdigest(),
                        implementation,
                        version,
                        datetime(2020, 1, 1, tzinfo=UTC),
                    ),
                )
            for version, contract in (
                ("1", "{status:string,contract_version:1}"),
                ("2", "{status:object,contract_version:2}"),
            ):
                self.conn.execute(
                    """INSERT INTO data.artifacts VALUES(%s,'source_api','contract',
                    %s,%s,%s,NULL,%s) ON CONFLICT DO NOTHING""",
                    (
                        ident("contract", version),
                        version,
                        hashlib.sha256(contract.encode()).hexdigest(),
                        contract,
                        datetime(2020, 1, 1, tzinfo=UTC),
                    ),
                )
            self.conn.execute(
                "UPDATE data.simulation_runs SET status='running',ended_at=NULL WHERE run_id=%s",
                (self.run,),
            )

    def seed_history(self) -> None:
        target = 12 * self.settings.sim_batch_sec // self.settings.sim_tick_sec + 1
        while self.next_tick() < target:
            if not self.tick():
                break

    def next_tick(self) -> int:
        row = self.conn.execute(
            """SELECT coalesce(max(extract(epoch FROM (occurred_at-%s))/%s)::bigint+1,0) AS n
            FROM data.source_requests WHERE run_id=%s""",
            (self.settings.sim_anchor_utc, self.settings.sim_tick_sec, self.run),
        ).fetchone()
        assert row is not None
        return int(row["n"])

    def control(self) -> dict[str, Any]:
        path = self.settings.sim_control_path
        if not path.exists():
            return {
                "transform": "v1",
                "contract": "1",
                "volume": 1,
                "capacity": 0,
                "duplicates": False,
            }
        value = json.loads(path.read_text())
        if value.get("transform") not in TRANSFORMS or value.get("contract") not in ("1", "2"):
            raise ValueError("invalid operator configuration")
        if value.get("volume") not in (1, 2):
            raise ValueError("volume must be 1 or 2")
        if value.get("capacity", 0) not in (0, 2):
            raise ValueError("capacity must be 0 or 2")
        if not isinstance(value.get("duplicates", False), bool):
            raise ValueError("duplicates must be boolean")
        return dict(value)

    def change(self, component: str, artifact: UUID, at: datetime) -> None:
        previous = self.conn.execute(
            """SELECT artifact_id FROM data.changes
            WHERE run_id=%s AND component_id=%s ORDER BY effective_at DESC LIMIT 1""",
            (self.run, component),
        ).fetchone()
        if previous and previous["artifact_id"] == artifact:
            return
        self.conn.execute(
            "INSERT INTO data.changes VALUES(%s,%s,%s,%s,%s,%s,%s)",
            (
                ident(self.run, component, at),
                self.run,
                component,
                previous["artifact_id"] if previous else None,
                artifact,
                at,
                "Published component revision",
            ),
        )

    def storage_available(self) -> bool:
        """Fail closed on probe errors and reserve allocation space before every writer stage."""
        row = self.conn.execute(
            "SELECT pg_database_size(current_database()) AS storage_bytes"
        ).fetchone()
        if row is None:
            raise StorageBackpressure("storage_probe_unavailable")
        used = int(row["storage_bytes"])
        limit = self.settings.source_max_storage_bytes
        allowed = used + STORAGE_RESERVE_BYTES < limit
        if used * 100 >= limit * 80 or not allowed:
            print(
                json.dumps(
                    {
                        "event": "source_capacity_warning" if allowed else "source_backpressure",
                        "reason": "storage_bytes",
                        "level": "critical"
                        if used * 100 >= limit * 90 or not allowed
                        else "warning",
                        "used_bytes": used,
                        "limit_bytes": limit,
                        "reserve_bytes": STORAGE_RESERVE_BYTES,
                    }
                ),
                flush=True,
            )
        return allowed

    def tick(self) -> bool:
        if not self.storage_available():
            return False
        tick = self.next_tick()
        at = self.settings.sim_anchor_utc + timedelta(seconds=tick * self.settings.sim_tick_sec)
        control = self.control()
        start = time.perf_counter()
        events = business_tick(self.settings.sim_seed, self.run, tick, at, control["volume"])
        with self.conn.transaction():
            usage = self.conn.execute("""SELECT count(*) AS n,min(ingested_at) AS oldest
                FROM data.raw_tracking_events""").fetchone()
            assert usage is not None
            pending_usage = self.conn.execute("""SELECT coalesce(sum(event_count),0) AS n
                FROM data.source_pending_batches WHERE delivered_at IS NULL""").fetchone()
            assert pending_usage
            projected = len(events) * (2 if control.get("duplicates", False) else 1)
            projected_rows = usage["n"] + pending_usage["n"] + projected
            if projected_rows * 100 >= self.settings.source_max_rows * 80:
                print(
                    json.dumps(
                        {
                            "event": "source_capacity_warning",
                            "reason": "source_rows",
                            "level": "critical"
                            if projected_rows * 100 >= self.settings.source_max_rows * 90
                            else "warning",
                            "projected_rows": projected_rows,
                            "limit_rows": self.settings.source_max_rows,
                        }
                    ),
                    flush=True,
                )
            if projected_rows > self.settings.source_max_rows:
                return False
            if usage["oldest"] and at - usage["oldest"] >= timedelta(
                hours=self.settings.source_retention_hours
            ):
                return False
            # Revisions take effect at the start of a processing bucket. The file may be
            # changed at any tick, but pipeline history remains unambiguous per window.
            bucket = at - timedelta(seconds=int(at.timestamp()) % self.settings.sim_batch_sec)
            if int(at.timestamp()) % self.settings.sim_batch_sec == 0:
                self.change("normalize_transform", ident("transform", control["transform"]), bucket)
                self.change("source_api", ident("contract", control["contract"]), bucket)
            source_revision = self.conn.execute(
                """SELECT a.version FROM data.changes c
                JOIN data.artifacts a USING(artifact_id) WHERE c.run_id=%s
                AND c.component_id='source_api' ORDER BY effective_at DESC LIMIT 1""",
                (self.run,),
            ).fetchone()
            assert source_revision is not None
            for event in events:
                event["source_version"] = source_revision["version"]
                if source_revision["version"] == "2":
                    event["payload"] = {
                        "status": {"code": event["payload"]["status"]},
                        "contract_version": "2",
                    }
            if control.get("duplicates", False):
                repeated = []
                for event in events:
                    duplicate = event.copy()
                    duplicate["intake_id"] = ident(self.run, "repeat", event["sequence"])
                    duplicate["sequence"] += 500
                    repeated.append(duplicate)
                events.extend(repeated)
            self.conn.execute(
                """INSERT INTO data.source_pending_batches VALUES
                (%s,%s,%s,%s,%s,%s,NULL)""",
                (
                    ident(self.run, "pending", tick),
                    self.run,
                    tick,
                    at,
                    Jsonb(json.loads(json.dumps(events, default=str))),
                    len(events),
                ),
            )
            queued = self.conn.execute(
                """SELECT sum(event_count) AS n
                FROM data.source_pending_batches WHERE run_id=%s AND delivered_at IS NULL""",
                (self.run,),
            ).fetchone()
            assert queued
            attempts = 4 if control.get("capacity", 0) or queued["n"] > len(events) else 1
            for retry in range(attempts):
                used = self.conn.execute(
                    """SELECT count(*) AS n FROM data.source_requests
                    WHERE run_id=%s AND occurred_at>=%s AND occurred_at<%s AND status_code=200""",
                    (self.run, bucket, bucket + timedelta(seconds=self.settings.sim_batch_sec)),
                ).fetchone()
                assert used
                allowed = not control.get("capacity", 0) or used["n"] < control["capacity"]
                pending = self.conn.execute(
                    """SELECT * FROM data.source_pending_batches
                    WHERE run_id=%s AND delivered_at IS NULL ORDER BY tick LIMIT 1""",
                    (self.run,),
                ).fetchone()
                returned = 0
                if allowed and pending:
                    self._deliver(pending["events"], at)
                    returned = pending["event_count"]
                    self.conn.execute(
                        """UPDATE data.source_pending_batches
                        SET delivered_at=%s,events='[]' WHERE batch_id=%s""",
                        (at, pending["batch_id"]),
                    )
                backlog = self.conn.execute(
                    """SELECT coalesce(sum(event_count),0) AS n
                    FROM data.source_pending_batches WHERE run_id=%s AND delivered_at IS NULL""",
                    (self.run,),
                ).fetchone()
                assert backlog
                latency = max(0, int((time.perf_counter() - start) * 1000))
                request = (
                    ident(self.run, "request", tick)
                    if retry == 0
                    else ident(self.run, "request", tick, retry)
                )
                self.conn.execute(
                    """INSERT INTO data.source_requests
                    (request_id,run_id,component_id,occurred_at,status_code,latency_ms,
                    attempted_count,returned_count,retry_no,error_code,backlog_count)
                    VALUES(%s,%s,'source_api',%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (
                        request,
                        self.run,
                        at,
                        200 if allowed else 429,
                        latency,
                        pending["event_count"] if pending else 0,
                        returned,
                        retry,
                        None if allowed else "rate_limited",
                        backlog["n"],
                    ),
                )
        self.finalize(at + timedelta(seconds=self.settings.sim_tick_sec))
        return True

    def _deliver(self, events: list[dict[str, Any]], at: datetime) -> None:
        for event in events:
            event_at = datetime.fromisoformat(event["event_at"])
            ingested_at = at + timedelta(seconds=1)
            created = datetime.fromisoformat(event["ingested_at"]) - timedelta(hours=2, seconds=1)
            self.conn.execute(
                """INSERT INTO data.shipments VALUES(%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT DO NOTHING""",
                (
                    UUID(event["shipment_id"]),
                    self.run,
                    event["origin"],
                    event["destination"],
                    created,
                    created + timedelta(hours=3 if event["service_level"] == "express" else 6),
                    event["service_level"],
                    f"{event['origin']}/{event['destination']}",
                ),
            )
            self.conn.execute(
                """INSERT INTO data.raw_tracking_events VALUES
                (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    UUID(event["intake_id"]),
                    self.run,
                    UUID(event["event_id"]),
                    event["shipment_id"],
                    event["destination"],
                    event_at,
                    ingested_at,
                    event["source_version"],
                    Jsonb(event["payload"]),
                    event["sequence"],
                ),
            )

    def finalize(self, cutoff: datetime) -> None:
        """Finalize all persisted ingestion buckets past the five-second watermark."""
        with self.conn.transaction():
            buckets = self.conn.execute(
                """SELECT DISTINCT to_timestamp(floor(extract(epoch FROM r.occurred_at)/%s)*%s)
                AS bucket FROM data.source_requests r WHERE r.run_id=%s AND NOT EXISTS
                (SELECT 1 FROM data.pipeline_runs p WHERE p.run_id=r.run_id AND
                 p.bucket_start=to_timestamp(floor(extract(epoch FROM r.occurred_at)/%s)*%s))
                ORDER BY bucket""",
                (
                    self.settings.sim_batch_sec,
                    self.settings.sim_batch_sec,
                    self.run,
                    self.settings.sim_batch_sec,
                    self.settings.sim_batch_sec,
                ),
            ).fetchall()
        for row in buckets:
            end = row["bucket"] + timedelta(seconds=self.settings.sim_batch_sec)
            if end + timedelta(seconds=5) <= cutoff:
                self.process(row["bucket"])

    def process(self, bucket: datetime) -> None:
        try:
            self._process(bucket)
        except psycopg.Error as error:
            # Persist a sanitized failure after the whole batch transaction rolled back.
            self.conn.execute(
                """INSERT INTO data.logs VALUES
                (%s,%s,'normalize_transform',NULL,%s,'error','storage_error',
                 'Processing transaction rolled back',%s) ON CONFLICT DO NOTHING""",
                (
                    ident(self.run, bucket, "failure", datetime.now(UTC)),
                    self.run,
                    datetime.now(UTC),
                    Jsonb({"sqlstate": error.sqlstate or "unknown"}),
                ),
            )
            raise

    def _process(self, bucket: datetime) -> None:
        """A whole window commits together. A process crash rolls back all its effects."""
        if not self.storage_available():
            raise StorageBackpressure("source_storage_backpressure")
        start = time.perf_counter()
        end = bucket + timedelta(seconds=self.settings.sim_batch_sec)
        pipeline = ident(self.run, "pipeline", bucket)
        now = datetime.now(UTC)
        with self.conn.transaction():
            if self.conn.execute(
                "SELECT 1 FROM data.pipeline_runs WHERE pipeline_run_id=%s", (pipeline,)
            ).fetchone():
                return
            artifact = self.conn.execute(
                """SELECT a.artifact_id,a.version FROM data.changes c
                JOIN data.artifacts a USING(artifact_id) WHERE c.run_id=%s
                AND c.component_id='normalize_transform' AND c.effective_at<=%s
                ORDER BY c.effective_at DESC LIMIT 1""",
                (self.run, bucket),
            ).fetchone()
            assert artifact is not None
            self.conn.execute(
                """INSERT INTO data.pipeline_runs VALUES
                (%s,%s,'normalize_transform',%s,%s,%s,%s,NULL,'running',0,0,0,0,0,NULL)""",
                (pipeline, self.run, artifact["artifact_id"], bucket, end, now),
            )
            rows = self.conn.execute(
                """SELECT * FROM data.raw_tracking_events
                WHERE run_id=%s AND ingested_at >= %s AND ingested_at < %s
                ORDER BY source_sequence""",
                (self.run, bucket, end),
            ).fetchall()
            producer = self.conn.execute(
                """SELECT a.artifact_id,a.sanitized_diff FROM data.changes c
                JOIN data.artifacts a USING(artifact_id) WHERE c.run_id=%s
                AND c.component_id='source_api' AND c.effective_at<=%s
                ORDER BY c.effective_at DESC LIMIT 1""",
                (self.run, bucket),
            ).fetchone()
            assert producer is not None
            declared = manifest_schema(producer["sanitized_diff"])
            producer_matches = 0
            expected = expected_contract()
            expected_json = json.dumps(expected, sort_keys=True, separators=(",", ":"))
            differences: dict[str, int] = {}
            observed_types: dict[str, dict[str, int]] = {field: {} for field in expected}
            mismatched = 0
            rejected = 0
            for row in rows:
                producer_matches += bool(
                    declared is not None and not contract_violations(row["payload"], declared)
                )
                violations = contract_violations(row["payload"], expected)
                mismatched += bool(violations)
                for violation in violations:
                    differences[violation] = differences.get(violation, 0) + 1
                for field in expected:
                    observed = (
                        json_type(row["payload"][field])
                        if isinstance(row["payload"], dict) and field in row["payload"]
                        else "missing"
                    )
                    observed_types[field][observed] = observed_types[field].get(observed, 0) + 1
                detail = None
                try:
                    payload = Payload.model_validate(row["payload"])
                    if not payload.valid():
                        detail = "unsupported_contract_or_status"
                    shipment = self.conn.execute(
                        """SELECT 1 FROM data.shipments
                        WHERE run_id=%s AND shipment_id::text=%s""",
                        (self.run, row["claimed_shipment_ref"]),
                    ).fetchone()
                    hub = self.conn.execute(
                        "SELECT 1 FROM data.hubs WHERE hub_id=%s", (row["claimed_hub_ref"],)
                    ).fetchone()
                    if not shipment or not hub:
                        detail = "unknown_reference"
                except ValidationError:
                    detail = "invalid_field_type_or_shape"
                rejected += int(detail is not None)
                self.conn.execute(
                    """INSERT INTO data.validation_results VALUES
                    (%s,%s,%s,%s,'contract',%s,%s,%s)""",
                    (
                        ident(pipeline, row["intake_id"]),
                        self.run,
                        pipeline,
                        row["intake_id"],
                        "reject" if detail else "accept",
                        detail,
                        now,
                    ),
                )
            self.conn.execute(
                """INSERT INTO data.contract_observations VALUES
                (%s,%s,%s,'contract_validate',%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (
                    ident(pipeline, "contract-observation"),
                    self.run,
                    pipeline,
                    Jsonb(expected),
                    hashlib.sha256(expected_json.encode()).hexdigest(),
                    producer["artifact_id"],
                    producer_matches,
                    len(rows),
                    rejected,
                    mismatched,
                    Jsonb(differences),
                    Jsonb(observed_types),
                ),
            )
            # Expression comes exclusively from the two hardcoded implementations above.
            from psycopg import sql

            eligible = self.conn.execute(
                sql.SQL("""SELECT r.* FROM data.raw_tracking_events r
                JOIN data.validation_results v USING(intake_id,run_id)
                WHERE v.pipeline_run_id=%s AND v.outcome='accept' AND ({})
                ORDER BY r.source_sequence""").format(sql.SQL(TRANSFORMS[artifact["version"]])),
                (pipeline,),
            ).fetchall()
            duplicates = 0
            for row in eligible:
                normalized = ident(self.run, "normalized", row["event_id"])
                result = self.conn.execute(
                    """INSERT INTO data.normalized_events VALUES
                    (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(run_id,event_id) DO NOTHING
                    RETURNING normalized_id""",
                    (
                        normalized,
                        self.run,
                        row["event_id"],
                        row["intake_id"],
                        UUID(row["claimed_shipment_ref"]),
                        row["claimed_hub_ref"],
                        pipeline,
                        row["event_at"],
                        STATUS_MAPPING.get(row["payload"]["status"], row["payload"]["status"])
                        if artifact["version"] == "v4"
                        else row["payload"]["status"],
                        now,
                    ),
                ).fetchone()
                if not result:
                    duplicates += 1
                    continue
                status = (
                    STATUS_MAPPING.get(row["payload"]["status"], row["payload"]["status"])
                    if artifact["version"] == "v4"
                    else row["payload"]["status"]
                )
                self.conn.execute(
                    """INSERT INTO data.mart_shipment_status VALUES
                    (%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(shipment_id) DO UPDATE SET
                    last_normalized_id=excluded.last_normalized_id,
                    current_status=excluded.current_status,event_at=excluded.event_at,
                    updated_at=excluded.updated_at,pipeline_run_id=excluded.pipeline_run_id,
                    delivered_at=excluded.delivered_at,is_late=excluded.is_late
                    WHERE data.mart_shipment_status.current_status <> 'delivered'
                    AND (excluded.event_at > data.mart_shipment_status.event_at OR
                        (excluded.event_at = data.mart_shipment_status.event_at AND %s >
                         (SELECT source_sequence FROM data.raw_tracking_events r JOIN
                          data.normalized_events n USING(intake_id)
                          WHERE n.normalized_id=data.mart_shipment_status.last_normalized_id)))""",
                    (
                        UUID(row["claimed_shipment_ref"]),
                        self.run,
                        normalized,
                        status,
                        row["event_at"],
                        now,
                        pipeline,
                        row["event_at"] if status == "delivered" else None,
                        row["event_at"] > self.promised(row["claimed_shipment_ref"]),
                        row["source_sequence"],
                    ),
                )
            output = len(eligible) - duplicates
            filtered = len(rows) - rejected - len(eligible)
            duration = max(0, int((time.perf_counter() - start) * 1000))
            finished = datetime.now(UTC)
            summary = self.conn.execute(
                """SELECT count(DISTINCT shipment_id) AS n,
                max(event_at) AS latest FROM data.normalized_events WHERE pipeline_run_id=%s""",
                (pipeline,),
            ).fetchone()
            assert summary is not None
            self.conn.execute(
                """UPDATE data.pipeline_runs SET finished_at=%s,status=%s,
                input_count=%s,output_count=%s,rejected_count=%s,duplicate_count=%s,
                duration_ms=%s WHERE pipeline_run_id=%s""",
                (
                    finished,
                    "partial" if rejected or filtered else "succeeded",
                    len(rows),
                    output,
                    rejected,
                    duplicates,
                    duration,
                    pipeline,
                ),
            )
            persisted = self.conn.execute(
                """SELECT event_id,shipment_id,event_at,normalized_status
                FROM data.normalized_events WHERE pipeline_run_id=%s ORDER BY normalized_id""",
                (pipeline,),
            ).fetchall()
            sequence_check = self.conn.execute(
                """WITH ordered AS (
                  SELECT pipeline_run_id,
                    array_position(ARRAY['created','picked_up','in_transit','at_hub',
                      'out_for_delivery','delivered'],normalized_status) AS rank,
                    lag(array_position(ARRAY['created','picked_up','in_transit','at_hub',
                      'out_for_delivery','delivered'],normalized_status)) OVER
                        (PARTITION BY n.shipment_id ORDER BY n.event_at,r.source_sequence) AS prior
                  FROM data.normalized_events n JOIN data.raw_tracking_events r USING(intake_id)
                  WHERE n.run_id=%s)
                SELECT count(*) AS n FROM ordered WHERE pipeline_run_id=%s AND rank < prior""",
                (self.run, pipeline),
            ).fetchone()
            assert sequence_check is not None
            aggregate_output = output
            if artifact["version"] == "v3":
                joined = self.conn.execute(AGGREGATE_JOIN, (pipeline, bucket, end)).fetchone()
                assert joined
                aggregate_output = joined["n"]
            self.conn.execute(
                """INSERT INTO data.mart_window_stats VALUES
                (%s,%s,%s,'tracking_mart',%s,%s,%s,%s,%s,%s)""",
                (
                    ident(pipeline, "stat"),
                    self.run,
                    pipeline,
                    bucket,
                    aggregate_output,
                    summary["n"],
                    sequence_check["n"],
                    len(rows) - rejected - duplicates,
                    hashlib.sha256(
                        json.dumps(persisted, default=str, sort_keys=True).encode()
                    ).hexdigest(),
                ),
            )
            metrics: dict[str, tuple[float, float | None, float | None, str]] = {
                "input_count": (len(rows), None, None, "rows"),
                "output_count": (output, None, None, "rows"),
                "rejected_count": (rejected, None, None, "rows"),
                "duplicate_count": (duplicates, None, None, "rows"),
                "filtered_count": (filtered, None, None, "rows"),
                "duration_ms": (duration, None, None, "ms"),
            }
            if rows:
                metrics["completeness"] = (output / len(rows), output, len(rows), "ratio")
                metrics["error_rate"] = (rejected / len(rows), rejected, len(rows), "ratio")
            if summary["latest"]:
                metrics["freshness_sec"] = (
                    max(0, (end - summary["latest"]).total_seconds()),
                    None,
                    None,
                    "seconds",
                )
            for metric, (value, numerator, denominator, unit) in metrics.items():
                self.conn.execute(
                    """INSERT INTO data.metric_windows VALUES
                    (%s,%s,'normalize_transform',%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (
                        ident(pipeline, metric),
                        self.run,
                        bucket,
                        end,
                        metric,
                        value,
                        numerator,
                        denominator,
                        unit,
                        finished,
                        "partial" if rejected or filtered else "complete",
                    ),
                )
            self.conn.execute(
                """INSERT INTO data.logs VALUES
                (%s,%s,'normalize_transform',%s,%s,%s,%s,%s,%s)""",
                (
                    ident(pipeline, "log"),
                    self.run,
                    pipeline,
                    finished,
                    "warn" if rejected or filtered else "info",
                    "batch_completed",
                    "Processing window committed",
                    Jsonb(
                        {
                            "input": len(rows),
                            "output": output,
                            "rejected": rejected,
                            "filtered": filtered,
                        }
                    ),
                ),
            )

    def promised(self, shipment: str) -> datetime:
        row = self.conn.execute(
            "SELECT promised_at FROM data.shipments WHERE shipment_id=%s", (UUID(shipment),)
        ).fetchone()
        assert row is not None
        return row["promised_at"]  # type: ignore[no-any-return]

    def stop(self) -> None:
        self.conn.execute(
            "UPDATE data.simulation_runs SET status='stopped',ended_at=%s WHERE run_id=%s",
            (datetime.now(UTC), self.run),
        )

    def serve(self, halted: Event) -> None:
        """Hold automatic generation without seeding or changing retained source rows."""
        initialized = False
        previous = None
        try:
            while not halted.is_set():
                started = time.monotonic()
                event = "generation_held"
                if self.settings.sim_generation_enabled:
                    try:
                        if not initialized:
                            self.seed()
                            initialized = True
                            self.seed_history()
                        event = "tick_completed" if self.tick() else "source_backpressure"
                    except StorageBackpressure:
                        event = "source_backpressure"
                if event == "tick_completed" or event != previous:
                    print(json.dumps({"event": event}), flush=True)
                previous = event
                halted.wait(max(0, self.settings.sim_tick_sec - (time.monotonic() - started)))
        finally:
            if initialized:
                self.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "seed", "step", "control"))
    parser.add_argument("--ticks", type=int, default=1)
    parser.add_argument("--transform", choices=tuple(TRANSFORMS), default="v1")
    parser.add_argument("--contract", choices=("1", "2"), default="1")
    parser.add_argument("--capacity", type=int, choices=(0, 2), default=0)
    parser.add_argument("--duplicates", action="store_true")
    parser.add_argument("--volume", type=int, choices=(1, 2), default=1)
    args = parser.parse_args()
    settings = SimulatorSettings()
    if args.command == "control":
        path = settings.sim_control_path
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(
            json.dumps(
                {
                    "transform": args.transform,
                    "contract": args.contract,
                    "volume": args.volume,
                    "capacity": args.capacity,
                    "duplicates": args.duplicates,
                }
            )
        )
        os.replace(temporary, path)
        print("Operator configuration saved")
        return
    simulator = Simulator(settings)
    halted = Event()
    signal.signal(signal.SIGTERM, lambda *_: halted.set())
    signal.signal(signal.SIGINT, lambda *_: halted.set())
    try:
        if args.command == "run":
            simulator.serve(halted)
        else:
            try:
                simulator.seed()
                if args.command == "seed":
                    simulator.seed_history()
                else:
                    for _ in range(args.ticks):
                        if not simulator.tick():
                            break
            finally:
                simulator.stop()
    finally:
        simulator.close()


if __name__ == "__main__":
    main()
