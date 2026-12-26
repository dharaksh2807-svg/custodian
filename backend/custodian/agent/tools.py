"""Reusable bounded tool gateway. Source credentials have SELECT-only authority."""

from __future__ import annotations

import contextlib
import hashlib
import json
import threading
import time
from datetime import UTC, datetime
from itertools import pairwise
from typing import Any
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import ValidationError

from custodian.agent import tool_queries as sql
from custodian.agent.selection import bound_metrics
from custodian.agent.tool_contracts import (
    ARGUMENTS,
    ChangesArgs,
    Contract,
    ContractsArgs,
    CountsArgs,
    DependenciesArgs,
    EvidenceArgs,
    LogsArgs,
    MetricsArgs,
    QualityArgs,
    RequestsArgs,
    RunsArgs,
    SamplesArgs,
    SourceRef,
    ToolError,
    ToolResponse,
    WindowArgs,
)
from custodian.db.source_reader import connect, windows
from custodian.logging_utils import redact_text
from custodian.monitor.catalog import CATALOG, metrics
from custodian.security import mask, security_flags

MAX_BYTES = 8192


class ScopeError(ValueError):
    pass


def canonical(value: Any) -> str:
    return json.dumps(value, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False)


def record_tables(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Lossless tables with constants shared only by records having identical keys."""
    groups: dict[tuple[str, ...], list[dict[str, Any]]] = {}
    for record in records:
        groups.setdefault(tuple(sorted(record)), []).append(record)
    tables = []
    for columns, rows in groups.items():
        constants = {
            key: rows[0][key]
            for key in columns
            if all(canonical(row[key]) == canonical(rows[0][key]) for row in rows)
        }
        variable = [key for key in columns if key not in constants]
        tables.append(
            {
                "constants": constants,
                "columns": variable,
                "rows": [[row[key] for key in variable] for row in rows],
            }
        )
    return tables


def sanitize(value: Any) -> Any:
    if isinstance(value, str):
        return redact_text(value)[:240]
    if isinstance(value, dict):
        return {k: sanitize(v) for k, v in mask(value).items()}
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    return value


def catalog_tables(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Separate catalog metadata and typed data, retaining the exact ref join."""
    return {
        "index": record_tables([{k: v for k, v in row.items() if k != "data"} for row in records]),
        "facts": record_tables([dict(ref=row["ref"], **row["data"]) for row in records]),
    }


def compact_schema(value: Any) -> Any:
    """Remove generated display annotations, preserving every validation constraint."""
    if isinstance(value, dict):
        return {
            key: compact_schema(item)
            for key, item in value.items()
            if key != "title" or not isinstance(item, str)
        }
    if isinstance(value, list):
        return [compact_schema(item) for item in value]
    return value


def declarations() -> list[dict[str, Any]]:
    """Phase 04 can expose these declarations without a scenario-specific selector."""
    return [
        {"name": name, "parameters": compact_schema(model.model_json_schema())}
        for name, model in ARGUMENTS.items()
    ]


class ToolGateway:
    def __init__(self, reader_dsn: str, metadata_dsn: str):
        self._reader_dsn = reader_dsn
        self._metadata_dsn = metadata_dsn
        self._stop = threading.Event()
        self._source: psycopg.Connection[dict[str, Any]] | None = None

    def cancel(self) -> None:
        """Stop the bounded worker and cancel an in-flight read. Never detach it."""
        self._stop.set()
        source = self._source
        if source is not None and not source.closed:
            with contextlib.suppress(psycopg.Error):
                source.cancel_safe(timeout=0.5)

    def _check_abort(self) -> None:
        if self._stop.is_set():
            raise ScopeError("cancelled")

    def call(self, investigation_id: UUID, name: str, arguments: dict[str, Any]) -> ToolResponse:
        started = datetime.now(UTC)
        clock = time.monotonic()
        call_id = uuid4()
        try:
            with psycopg.connect(
                self._metadata_dsn, row_factory=dict_row, connect_timeout=2
            ) as meta:
                # Lock the job for atomic call sequence/budget/evidence. No model call here.
                job = meta.execute(
                    """SELECT j.*,i.source_run_id FROM app.investigations j
                    JOIN app.incidents i USING(incident_id) WHERE investigation_id=%s
                    FOR UPDATE OF j""",
                    (investigation_id,),
                ).fetchone()
                if not job:
                    return ToolResponse(
                        call_id=call_id,
                        status="error",
                        evidence_ids=[],
                        facts=[],
                        source_refs=[],
                        row_count=0,
                        truncated=False,
                        as_of=started,
                        error=ToolError(
                            code="unknown_investigation",
                            message="Unknown investigation",
                            retryable=False,
                        ),
                    )
                seq = meta.execute(
                    "SELECT coalesce(max(seq),0)+1 AS seq FROM app.tool_calls "
                    "WHERE investigation_id=%s",
                    (investigation_id,),
                ).fetchone()
                assert seq
                response = ToolResponse(
                    call_id=call_id,
                    status="empty",
                    evidence_ids=[],
                    facts=[],
                    source_refs=[],
                    row_count=0,
                    truncated=False,
                    as_of=job["cutoff_at"],
                )
                template = f"{name}/v3" if name in ("get_quality", "get_metrics") else f"{name}/v2"
                if (
                    name == "get_quality"
                    and isinstance(arguments.get("rule_codes"), list)
                    and "mapping" in arguments["rule_codes"]
                ):
                    template = "get_quality/v4"
                source_group = {
                    "get_source_requests": "upstream",
                    "get_contracts": "upstream",
                    "get_pipeline_runs": "run_quality",
                    "get_logs": "run_quality",
                    "get_quality": "run_quality",
                    "get_changes": "changes",
                    "get_dependencies": "dependency",
                    "compare_counts": "count_reconciliation",
                }.get(name, "downstream")
                valid_args: dict[str, Any] = {}
                if job["state"] not in ("queued", "running") or seq["seq"] > min(
                    12, job.get("tool_limit", 12)
                ):
                    response.status = "error"
                    response.error = ToolError(
                        code="inactive_job_or_tool_budget",
                        message="Tool execution denied by the host budget",
                        retryable=False,
                    )
                    meta.execute(
                        """INSERT INTO app.audit_events
                        (occurred_at,action,actor_type,investigation_id,target,outcome,details)
                        VALUES(%s,'tool_rejected','system',%s,'gateway','denied','{}')""",
                        (started, investigation_id),
                    )
                    return response
                try:
                    self._check_abort()
                    if job["state"] not in ("queued", "running") or seq["seq"] > 12:
                        raise ScopeError("inactive_job_or_tool_budget")
                    if seq["seq"] > job.get("tool_limit", 12):
                        raise ScopeError("tool_budget")
                    if job.get("cancel_requested"):
                        raise ScopeError("cancelled")
                    if job.get("deadline_at") and datetime.now(UTC) >= job["deadline_at"]:
                        raise ScopeError("deadline")
                    if name not in ARGUMENTS:
                        raise ScopeError("unknown_tool")
                    args = ARGUMENTS[name].model_validate(arguments)
                    valid_args = sanitize(args.model_dump(mode="json"))
                    if isinstance(args, EvidenceArgs):
                        stored = meta.execute(
                            """SELECT facts,source_group FROM app.evidence
                            WHERE evidence_id=%s AND investigation_id=%s""",
                            (args.evidence_id, investigation_id),
                        ).fetchone()
                        if not stored:
                            raise ScopeError("unknown_evidence")
                        captured = ToolResponse.model_validate(stored["facts"])
                        source_group = stored["source_group"]
                        response.facts = captured.facts
                        response.source_refs = captured.source_refs
                        response.status = captured.status
                        response.truncated = captured.truncated
                        response.coverage = captured.coverage
                    else:
                        assert isinstance(args, WindowArgs)
                        if isinstance(args, (MetricsArgs, SamplesArgs)) and args.component_id in (
                            "source_api",
                            "raw_ingest",
                        ):
                            source_group = "upstream"
                        if args.end_at > job["cutoff_at"]:
                            raise ScopeError("future_cutoff")
                        context = job.get("context") or {}
                        if context and (
                            args.start_at < datetime.fromisoformat(context["allowed_start"])
                            or args.end_at > datetime.fromisoformat(context["allowed_end"])
                        ):
                            raise ScopeError("outside_investigation_window")
                        with connect(self._reader_dsn) as source:
                            self._source = source
                            self._check_abort()
                            bounds = source.execute(
                                """SELECT min(bucket_start) AS first,
                                max(bucket_end) AS last FROM observe.pipeline_runs WHERE run_id=%s
                                AND finished_at<=%s""",
                                (job["source_run_id"], job["cutoff_at"]),
                            ).fetchone()
                            if not bounds or not bounds["first"]:
                                raise ScopeError("unknown_run")
                            if args.start_at < bounds["first"] or args.end_at > bounds["last"]:
                                raise ScopeError("outside_run")
                            exists = source.execute(
                                "SELECT 1 FROM observe.components WHERE component_id=%s AND active",
                                (args.component_id,),
                            ).fetchone()
                            if not exists:
                                raise ScopeError("unknown_component")
                            facts, views, partial = self._execute(source, job, args, name)
                            response.facts = facts
                            response.status = "partial" if partial else "ok" if facts else "empty"
                            response.truncated = len(facts) > args.limit or any(
                                getattr(f, "truncated", False) for f in facts
                            )
                            # Metrics are admitted after provenance and sanitization so both
                            # row and byte limits use the same incident-aware priority.
                            response.facts = (
                                facts if isinstance(args, MetricsArgs) else facts[: args.limit]
                            )
                            refs = []
                            for fact in response.facts:
                                for key, value in fact.model_dump().items():
                                    if value is not None and key in (
                                        "pipeline_run_id",
                                        "log_id",
                                        "change_id",
                                        "edge_id",
                                        "record_id",
                                    ):
                                        refs.append(value)
                                    if key == "edges":
                                        refs.extend(edge["edge_id"] for edge in value)
                            response.source_refs = [
                                SourceRef(
                                    views=views,
                                    query_template_id=template,
                                    run_id=job["source_run_id"],
                                    component_id=args.component_id,
                                    start_at=args.start_at,
                                    end_at=args.end_at,
                                    cutoff_at=job["cutoff_at"],
                                    record_ids=list(dict.fromkeys(refs))[:20],
                                    predicates=valid_args,
                                )
                            ]
                    response.evidence_ids = [uuid4()]
                    response.security_flags = security_flags(
                        canonical(response.model_dump(mode="json"))
                    )
                    payload = response.model_dump(mode="json")
                    sanitized = sanitize(payload)
                    if sanitized != payload:
                        response = ToolResponse.model_validate(sanitized)
                        response.truncated = True
                    response.row_count = len(response.facts)
                    if response.truncated:
                        response.status = "partial"
                    if isinstance(args, MetricsArgs):
                        bound_metrics(
                            response, args, (job.get("context") or {}).get("signal", {}), MAX_BYTES
                        )
                        # The helper accounts for the evidence UUID, references and coverage
                        # metadata in the existing byte ceiling. No second lossy model pack.
                    # Cap structured output and total retrieved free text independently.
                    while response.facts and (
                        len(response.model_dump_json().encode()) > MAX_BYTES
                        or sum(
                            len(f.sanitized_message)
                            for f in response.facts
                            if hasattr(f, "sanitized_message")
                        )
                        > 2000
                    ):
                        response.facts.pop()
                        response.status = "partial"
                        response.truncated = True
                        response.row_count = len(response.facts)
                    if response.truncated:
                        response.status = "partial"
                except (ValidationError, ScopeError) as error:
                    response.status = "error"
                    response.error = ToolError(
                        code=str(error) if isinstance(error, ScopeError) else "invalid_arguments",
                        message="Tool policy rejected the request",
                        retryable=False,
                    )
                except psycopg.Error as error:
                    response.status = "error"
                    response.error = ToolError(
                        code="query_timeout"
                        if isinstance(error, psycopg.errors.QueryCanceled)
                        else "source_unavailable",
                        message="Observation query unavailable",
                        retryable=True,
                    )
                elapsed = int((time.monotonic() - clock) * 1000)
                digest = hashlib.sha256(
                    canonical(response.model_dump(mode="json")).encode()
                ).hexdigest()
                meta.execute(
                    """INSERT INTO app.tool_calls VALUES
                    (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (
                        call_id,
                        investigation_id,
                        seq["seq"],
                        name if name in ARGUMENTS else "unregistered",
                        Jsonb(valid_args),
                        started,
                        datetime.now(UTC),
                        "timeout"
                        if response.error and response.error.code == "query_timeout"
                        else "error"
                        if response.status == "error"
                        else "ok",
                        response.error.code if response.error else None,
                        response.row_count,
                        elapsed,
                        template if name in ARGUMENTS else "unregistered/v1",
                        digest,
                    ),
                )
                if response.evidence_ids:
                    meta.execute(
                        """INSERT INTO app.evidence VALUES
                        (%s,%s,%s,%s,'LogiFlow',%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,NULL,%s)""",
                        (
                            response.evidence_ids[0],
                            investigation_id,
                            call_id,
                            name,
                            job["source_run_id"],
                            valid_args.get("component_id"),
                            valid_args.get("start_at"),
                            valid_args.get("end_at"),
                            datetime.now(UTC),
                            job["cutoff_at"],
                            Jsonb(response.model_dump(mode="json")["source_refs"]),
                            Jsonb(response.model_dump(mode="json")),
                            digest,
                            source_group,
                            "partial" if response.status != "ok" else "valid",
                            "complete"
                            if response.status == "ok"
                            else "partial"
                            if response.status == "partial"
                            else "unavailable",
                            response.truncated,
                        ),
                    )
                meta.execute(
                    "UPDATE app.investigations SET tool_count=tool_count+1 "
                    "WHERE investigation_id=%s",
                    (investigation_id,),
                )
                meta.execute(
                    """INSERT INTO app.audit_events
                    (occurred_at,action,actor_type,investigation_id,target,outcome,details)
                    VALUES(%s,'tool_call','system',%s,%s,%s,%s)""",
                    (
                        datetime.now(UTC),
                        investigation_id,
                        str(call_id),
                        response.status,
                        Jsonb(
                            {
                                "template": template if name in ARGUMENTS else "unregistered",
                                "elapsed_ms": elapsed,
                                "row_count": response.row_count,
                            }
                        ),
                    ),
                )
            return response
        except psycopg.Error:
            return ToolResponse(
                call_id=call_id,
                status="error",
                evidence_ids=[],
                facts=[],
                source_refs=[],
                row_count=0,
                truncated=False,
                as_of=started,
                error=ToolError(
                    code="metadata_unavailable",
                    message="Evidence storage unavailable",
                    retryable=True,
                ),
            )

    def _execute(
        self,
        conn: psycopg.Connection[dict[str, Any]],
        job: dict[str, Any],
        args: Contract,
        name: str,
    ) -> tuple[list[Any], list[str], bool]:
        from custodian.agent.tool_contracts import (
            ChangeFact,
            ContractFact,
            CountFact,
            DependencyFact,
            LogFact,
            MappingFact,
            MetricFact,
            QualityFact,
            RequestFact,
            RunFact,
            SampleFact,
        )

        assert isinstance(args, WindowArgs)
        self._check_abort()
        run, cutoff = job["source_run_id"], job["cutoff_at"]
        if isinstance(args, RunsArgs):
            rows = conn.execute(
                sql.RUNS,
                (
                    run,
                    args.component_id,
                    args.start_at,
                    args.end_at,
                    cutoff,
                    args.status,
                    args.status,
                    args.limit + 1,
                ),
            ).fetchall()
            return [RunFact(**r) for r in rows], ["observe.pipeline_runs"], False
        if isinstance(args, ContractsArgs):
            rows = conn.execute(
                sql.CONTRACTS,
                (args.component_id, run, args.start_at, args.end_at, cutoff, args.limit),
            ).fetchall()
            for row in rows:
                row.pop("run_id")
                row.pop("producer_artifact_id")
            # The deterministic latest-window limit is deliberate, never value-selected.
            return (
                [ContractFact(**r) for r in rows],
                [
                    "observe.contract_observations",
                    "observe.pipeline_runs",
                    "observe.changes",
                    "observe.artifacts",
                ],
                False,
            )
        if isinstance(args, QualityArgs):
            allowed = {
                "contract_validate": {"contract"},
                "raw_ingest": {"duplicate"},
                "tracking_mart": {"sequence"},
                "normalize_transform": {"contract", "duplicate", "sequence", "mapping"},
            }
            requested = set(args.rule_codes)
            supported = allowed.get(args.component_id, set())
            if not supported or (
                requested != {"contract", "duplicate", "sequence"} and not requested <= supported
            ):
                raise ScopeError("quality_component_mismatch")
            quality: list[QualityFact | MappingFact] = []
            components = {
                "contract": "contract_validate",
                "duplicate": "raw_ingest",
                "sequence": "tracking_mart",
            }
            templates = {
                "contract": sql.QUALITY_CONTRACT,
                "duplicate": sql.QUALITY_DUPLICATE,
                "sequence": sql.QUALITY_SEQUENCE,
            }
            for rule in args.rule_codes:
                self._check_abort()
                if rule not in supported:
                    continue
                if rule == "mapping":
                    rows = conn.execute(
                        sql.MAPPINGS,
                        (
                            cutoff,
                            cutoff,
                            run,
                            args.component_id,
                            args.start_at,
                            args.end_at,
                            cutoff,
                            args.limit + 1,
                        ),
                    ).fetchall()
                    for row in rows:
                        row["mismatch_count"] = row["mismatch_count"] or 0
                        quality.append(MappingFact.model_validate(row))
                    continue
                parameters: tuple[Any, ...] = (
                    args.group_by,
                    run,
                    args.start_at,
                    args.end_at,
                    cutoff,
                    args.limit + 1,
                )
                if rule == "sequence":
                    parameters = (run, cutoff, *parameters)
                rows = conn.execute(templates[rule], parameters).fetchall()
                for row in rows:
                    quality.append(
                        QualityFact.model_validate(
                            row
                            | {
                                "rule_code": rule,
                                "component_id": components[rule],
                                "ratio": row["violations"] / row["total"] if row["total"] else None,
                                "sample_ids": row.get("sample_ids") or [],
                                "detail_codes": row.get("detail_codes") or [],
                            }
                        )
                    )
            return (
                quality,
                [
                    "observe.validation_results",
                    "observe.normalized_events",
                    "observe.source_events",
                    "observe.pipeline_runs",
                ]
                + (["observe.mapping_contracts"] if "mapping" in args.rule_codes else []),
                False,
            )
        if isinstance(args, (MetricsArgs, CountsArgs)):
            rows = windows(conn, run, args.start_at, args.end_at, cutoff)
            complete = (
                bool(rows)
                and rows[0]["bucket_start"] == args.start_at
                and rows[-1]["bucket_end"] == args.end_at
                and all(row["bucket_start"] < row["bucket_end"] for row in rows)
                and all(
                    left["bucket_end"] == right["bucket_start"] for left, right in pairwise(rows)
                )
            )
            if isinstance(args, MetricsArgs):
                if any(CATALOG[n][0] != args.component_id for n in args.metric_names):
                    raise ScopeError("metric_component_mismatch")
                facts = [
                    MetricFact(**p.fact())
                    for row in rows
                    for p in metrics(row)
                    if p.name in args.metric_names
                ]
                return (
                    facts,
                    [
                        "observe.pipeline_runs",
                        "observe.source_events",
                        "observe.validation_results",
                        "observe.normalized_events",
                        "observe.source_requests",
                        "observe.window_stats",
                    ],
                    not complete or any(not f.complete for f in facts),
                )
            if isinstance(args, CountsArgs):
                if (args.stage_a == "shipments") != (args.stage_b == "shipments"):
                    raise ScopeError("incompatible_count_grains")
                if args.component_id == "source_api":
                    raise ScopeError("stage_component_mismatch")
                return (
                    [CountFact(**sql.counts(r, args.stage_a, args.stage_b)) for r in rows],
                    [
                        "observe.source_events",
                        "observe.validation_results",
                        "observe.normalized_events",
                        "observe.window_stats",
                        "observe.pipeline_runs",
                    ],
                    not complete,
                )
        if isinstance(args, LogsArgs):
            rows = conn.execute(
                sql.LOGS,
                (
                    run,
                    args.component_id,
                    cutoff,
                    args.start_at,
                    args.end_at,
                    args.levels,
                    args.levels,
                    args.event_codes,
                    args.event_codes,
                    args.limit + 1,
                ),
            ).fetchall()
            return (
                [LogFact(**sanitize(r), truncated=len(r["sanitized_message"]) > 240) for r in rows],
                ["observe.logs"],
                False,
            )
        if isinstance(args, RequestsArgs):
            rows = conn.execute(
                sql.REQUESTS,
                (
                    run,
                    args.component_id,
                    args.start_at,
                    args.end_at,
                    cutoff,
                    *([args.status_class] * 5),
                    args.limit,
                ),
            ).fetchall()
            row = rows[0]
            row["statuses"] = row["statuses"] or {}
            return (
                ([RequestFact(**row)] if row["total"] else []),
                ["observe.source_requests"],
                False,
            )
        if isinstance(args, ChangesArgs):
            rows = conn.execute(
                sql.CHANGES,
                (
                    run,
                    args.component_id,
                    args.start_at,
                    args.end_at,
                    cutoff,
                    args.artifact_kind,
                    args.artifact_kind,
                    args.limit + 1,
                ),
            ).fetchall()
            return (
                [
                    ChangeFact(
                        **sanitize(r),
                        truncated=max(
                            len(r["sanitized_diff"] or ""), len(r["previous_manifest"] or "")
                        )
                        > 240,
                    )
                    for r in rows
                ],
                ["observe.changes", "observe.artifacts"],
                False,
            )
        if isinstance(args, DependenciesArgs):
            rows = conn.execute(sql.EDGES, (args.end_at, args.start_at)).fetchall()
            selected: dict[UUID, dict[str, Any]] = {}
            frontier: set[str] = {args.component_id}
            nodes = set(frontier)
            paths: list[list[str]] = [[args.component_id]]
            for _ in range(args.max_depth):
                next_frontier: set[str] = set()
                for row in rows:
                    upstream = (
                        args.direction in ("upstream", "both") and row["downstream_id"] in frontier
                    )
                    downstream = (
                        args.direction in ("downstream", "both") and row["upstream_id"] in frontier
                    )
                    if upstream or downstream:
                        selected[row["edge_id"]] = row
                        next_frontier.update((row["upstream_id"], row["downstream_id"]))
                frontier = next_frontier - nodes
                nodes.update(frontier)
            if len(nodes) > 30:
                raise ScopeError("dependency_node_bound")
            # Enumerate bounded simple paths using only the selected, valid edges.
            for _ in range(args.max_depth):
                extended: list[list[str]] = []
                for path in paths:
                    for edge in selected.values():
                        neighbors = []
                        if (
                            args.direction in ("upstream", "both")
                            and edge["downstream_id"] == path[-1]
                        ):
                            neighbors.append(edge["upstream_id"])
                        if (
                            args.direction in ("downstream", "both")
                            and edge["upstream_id"] == path[-1]
                        ):
                            neighbors.append(edge["downstream_id"])
                        extended.extend([*path, n] for n in neighbors if n not in path)
                paths.extend(p for p in extended if p not in paths)
            return (
                [
                    DependencyFact.model_validate(
                        {
                            "nodes": sorted(nodes),
                            "edges": list(selected.values()),
                            "path_candidates": paths[:30],
                        }
                    )
                ],
                ["observe.edges"],
                len(rows) > 200,
            )
        assert isinstance(args, SamplesArgs)
        if (
            args.shipment_ref
            and not conn.execute(
                "SELECT 1 FROM observe.shipments WHERE "
                "run_id=%s AND shipment_id=%s AND created_at<=%s",
                (run, args.shipment_ref, cutoff),
            ).fetchone()
        ):
            raise ScopeError("unknown_shipment")
        if (args.stage == "raw" and args.component_id != "raw_ingest") or (
            args.stage != "raw"
            and args.component_id not in ("normalize_transform", "tracking_mart")
        ):
            raise ScopeError("stage_component_mismatch")
        query = {
            "raw": sql.SAMPLES_RAW,
            "normalized": sql.SAMPLES_NORMALIZED,
            "mart_history": sql.SAMPLES_MART,
        }[args.stage]
        ref = str(args.shipment_ref) if args.shipment_ref else None
        rows = conn.execute(
            query, (run, args.start_at, args.end_at, cutoff, ref, ref, args.limit + 1)
        ).fetchall()
        return (
            [SampleFact(**r) for r in rows],
            ["observe.source_events", "observe.normalized_events"]
            if args.stage != "raw"
            else ["observe.source_events"],
            False,
        )
