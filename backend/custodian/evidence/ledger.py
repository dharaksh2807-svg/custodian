"""Bounded immutable metadata snapshots and canonical capture integrity.

Hashes use original stored JSON. Typed defaults are used only for interpretation.
This module has no source connection, provider or investigation tool authority.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, cast
from uuid import UUID

import psycopg

from custodian.agent.tool_contracts import ARGUMENTS, ToolResponse, WindowArgs
from custodian.agent.tools import MAX_BYTES, canonical
from custodian.monitor.catalog import CATALOG

MAX_SNAPSHOT_BYTES = 2_000_000
MAX_CALLS = 12
VIEWS = {
    "get_metrics": frozenset(
        (
            "pipeline_runs",
            "source_events",
            "validation_results",
            "normalized_events",
            "source_requests",
            "window_stats",
        )
    ),
    "get_pipeline_runs": frozenset(("pipeline_runs",)),
    "compare_counts": frozenset(
        (
            "source_events",
            "validation_results",
            "normalized_events",
            "window_stats",
            "pipeline_runs",
        )
    ),
    "get_quality": frozenset(
        ("validation_results", "normalized_events", "source_events", "pipeline_runs")
    ),
    "get_logs": frozenset(("logs",)),
    "get_source_requests": frozenset(("source_requests",)),
    "get_changes": frozenset(("changes", "artifacts")),
    "get_contracts": frozenset(("contract_observations", "pipeline_runs", "changes", "artifacts")),
    "get_dependencies": frozenset(("edges",)),
}
KINDS = dict(
    zip(
        VIEWS,
        (
            "metric",
            "run",
            "count",
            "quality",
            "log",
            "requests",
            "change",
            "contract",
            "dependency",
        ),
        strict=True,
    )
)
GROUPS = {
    "get_pipeline_runs": "run_quality",
    "get_quality": "run_quality",
    "get_logs": "run_quality",
    "get_changes": "changes",
    "get_contracts": "upstream",
    "get_dependencies": "dependency",
    "get_source_requests": "upstream",
    "compare_counts": "count_reconciliation",
}


def utc(value: Any) -> datetime:
    result = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    if result.utcoffset() != timedelta(0):
        raise ValueError("utc_required")
    return result


def finite(value: Any) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("nonfinite")
    if isinstance(value, dict):
        for item in value.values():
            finite(item)
    elif isinstance(value, list):
        for item in value:
            finite(item)


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


@dataclass(frozen=True)
class Scope:
    investigation_id: str
    source_run_id: str
    cutoff: datetime
    start: datetime
    end: datetime
    components: tuple[str, ...]
    metric_window_seconds: int = 30

    def __post_init__(self) -> None:
        if (
            type(self.metric_window_seconds) is not int
            or not 1 <= self.metric_window_seconds <= 1800
        ):
            raise ValueError("metric_window_seconds")

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = dict(
            investigation_id=self.investigation_id,
            source_run_id=self.source_run_id,
            cutoff=self.cutoff.isoformat(),
            start=self.start.isoformat(),
            end=self.end.isoformat(),
            components=list(self.components),
        )
        if self.metric_window_seconds != 30:
            result["metric_window_seconds"] = self.metric_window_seconds
        return result

    @classmethod
    def from_dict(cls, value: dict[str, Any]) -> Scope:
        return cls(
            str(value["investigation_id"]),
            str(value["source_run_id"]),
            utc(value["cutoff"]),
            utc(value["start"]),
            utc(value["end"]),
            tuple(value["components"]),
            value.get("metric_window_seconds", 30),
        )


@dataclass(frozen=True)
class IntegrityResult:
    eligible: bool
    complete: bool
    issues: tuple[str, ...]
    critical: bool = False


def fact_issues(
    fact: dict[str, Any], ref: dict[str, Any], args: dict[str, Any], scope: Scope
) -> set[str]:
    issues: set[str] = set()
    kind = fact["kind"]
    start, end = utc(ref["start_at"]), utc(ref["end_at"])
    component = fact.get("component", fact.get("component_id"))
    expected_component = args["component_id"]
    if kind == "quality":
        expected_component = {
            "contract": "contract_validate",
            "duplicate": "raw_ingest",
            "sequence": "tracking_mart",
        }[fact["rule_code"]]
        if fact["rule_code"] not in args["rule_codes"]:
            issues.add("fact_scope")
        if component is None:
            issues.add("historical_ambiguity")
    if component is not None and component != expected_component:
        issues.add("fact_scope")
    if component is not None and component not in scope.components:
        issues.add("fact_scope")
    if kind in ("metric", "run", "contract", "mapping"):
        left, right = ("start", "end") if kind == "metric" else ("bucket_start", "bucket_end")
        if not start <= utc(fact[left]) < utc(fact[right]) <= end <= scope.cutoff:
            issues.add("fact_scope")
        if kind == "metric" and utc(fact[right]) - utc(fact[left]) != timedelta(
            seconds=scope.metric_window_seconds
        ):
            issues.add("fact_scope")
    if kind == "metric":
        if fact["name"] not in args["metric_names"] or CATALOG[fact["name"]] != (
            component,
            fact["unit"],
        ):
            issues.add("fact_scope")
        numerator, denominator = fact["numerator"], fact["denominator"]
        if denominator is not None:
            expected = (
                numerator / denominator if numerator is not None and denominator > 0 else None
            )
            if fact["value"] != expected or denominator < 0:
                issues.add("fact_arithmetic")
        if fact["complete"] and fact["missing"] is not None:
            issues.add("fact_arithmetic")
    if kind == "count" and (
        fact["delta"] != fact["downstream_count"] - fact["upstream_count"]
        or (args["stage_a"] == "shipments") != (args["stage_b"] == "shipments")
    ):
        issues.add("fact_arithmetic")
    if kind == "quality":
        total, violations = fact["total"], fact["violations"]
        ratio = violations / total if total > 0 else None
        if not 0 <= violations <= total or fact["ratio"] != ratio:
            issues.add("fact_arithmetic")
        if fact.get("first_violation_at") is not None and (
            violations <= 0 or not start <= utc(fact["first_violation_at"]) < end
        ):
            issues.add("fact_scope")
    if kind == "mapping":
        from custodian.evidence.mapping import valid_mapping

        if not valid_mapping(fact) or utc(fact["issued_at"]) > scope.cutoff:
            issues.add("mapping_contract_integrity")
    if kind == "requests":
        rate = fact["statuses"].get("429", 0) / fact["total"] if fact["total"] else None
        if (
            sum(fact["statuses"].values()) != fact["total"]
            or any(n < 0 for n in fact["statuses"].values())
            or fact["total"] < 0
            or fact["rate_429"] != rate
        ):
            issues.add("fact_arithmetic")
        first = fact.get("first_429_at")
        record = fact.get("record_id")
        if (first is None) != (record is None):
            issues.add("fact_scope")
        if first is not None and (
            fact["statuses"].get("429", 0) <= 0
            or not start <= utc(first) < end
            or utc(first) > scope.cutoff
            or record not in ref["record_ids"]
        ):
            issues.add("fact_scope")
    counts = [v for k, v in fact.items() if k.endswith("_count") or k in ("total", "violations")]
    if any(type(v) is not int or v < 0 for v in counts):
        issues.add("fact_arithmetic")
    time_fields = {
        "change": ("effective_at",),
        "log": ("occurred_at",),
        "sample": ("event_at", "ingested_at"),
    }.get(kind, ())
    if any(utc(fact[k]) > scope.cutoff for k in time_fields):
        issues.add("fact_scope")
    if kind == "contract" and (
        fact["expected_sha256"] != digest(fact["expected_schema"])
        or not 0 <= fact["producer_match_count"] <= fact["total"]
        or not 0 <= fact["mismatch_count"] <= fact["rejected_count"] <= fact["total"]
        or any(n < 0 or n > fact["total"] for n in fact["differences"].values())
        or any(
            sum(types.values()) != fact["total"] or any(n < 0 for n in types.values())
            for types in fact["observed_types"].values()
        )
    ):
        issues.add("fact_arithmetic")
    if kind == "contract" and utc(fact["effective_at"]) > utc(fact["bucket_start"]):
        issues.add("fact_scope")
    if kind == "change" and not start <= utc(fact["effective_at"]) < end:
        issues.add("fact_scope")
    if kind == "sample" and args["stage"] == "raw" and not start <= utc(fact["ingested_at"]) < end:
        issues.add("fact_scope")
    if kind == "run" and args.get("status") and fact["status"] != args["status"]:
        issues.add("fact_scope")
    if kind == "log" and (
        (args["levels"] and fact["level"] not in args["levels"])
        or (args["event_codes"] and fact["event_code"] not in args["event_codes"])
    ):
        issues.add("fact_scope")
    identities = [
        fact[k] for k in ("pipeline_run_id", "log_id", "change_id", "record_id") if k in fact
    ]
    if kind == "dependency":
        identities = [edge["edge_id"] for edge in fact["edges"]]
        if any(
            utc(edge["valid_from"]) > scope.cutoff
            or (edge["valid_to"] is not None and utc(edge["valid_to"]) <= utc(edge["valid_from"]))
            for edge in fact["edges"]
        ):
            issues.add("fact_scope")
    if not set(map(str, identities)) <= set(map(str, ref["record_ids"])):
        issues.add("record_identity")
    return issues


def validate_capture(
    capture: dict[str, Any], tool_call: dict[str, Any], scope: Scope
) -> IntegrityResult:
    issues: set[str] = set()
    try:
        raw = capture["facts"]
        finite(raw)
        envelope = ToolResponse.model_validate(raw)
        if len(envelope.model_dump_json(exclude_unset=True).encode()) > MAX_BYTES:
            issues.add("capture_size")
        tool = tool_call
        job = scope.investigation_id
        if (
            str(capture["investigation_id"]) != job
            or str(tool["investigation_id"]) != job
            or str(capture["source_run_id"]) != scope.source_run_id
            or str(capture["call_id"]) != str(tool["call_id"])
            or str(envelope.call_id) != str(tool["call_id"])
            or list(map(str, envelope.evidence_ids)) != [str(capture["evidence_id"])]
        ):
            issues.add("ownership")
        if digest(raw) != capture["result_hash"] or digest(raw) != tool["response_sha256"]:
            issues.add("digest")
        if utc(capture["as_of"]) != scope.cutoff or utc(envelope.as_of) != scope.cutoff:
            issues.add("cutoff")
        if raw["row_count"] != len(raw["facts"]) or tool["row_count"] != raw["row_count"]:
            issues.add("row_count")
        if (
            capture["record_refs"] != raw["source_refs"]
            or capture["source_system"] != "LogiFlow"
            or capture["fact_kind"] != tool["tool_name"]
        ):
            issues.add("provenance")
        name = tool["tool_name"]
        if name not in ARGUMENTS:
            issues.add("provenance")
        else:
            arguments = ARGUMENTS[name].model_validate(tool["arguments"])
            if isinstance(arguments, WindowArgs):
                if (
                    arguments.component_id not in scope.components
                    or not scope.start <= arguments.start_at < arguments.end_at <= scope.end
                ):
                    issues.add("scope")
                if (
                    capture["component_id"] != arguments.component_id
                    or utc(capture["window_start"]) != arguments.start_at
                    or utc(capture["window_end"]) != arguments.end_at
                ):
                    issues.add("scope")
            for ref in raw["source_refs"]:
                template_name, version = ref["query_template_id"].split("/")
                registered = (
                    {"v2", "v3"} if template_name in ("get_metrics", "get_quality") else {"v2"}
                )
                if template_name == "get_quality":
                    registered |= {"v4"}
                expected_views = VIEWS.get(template_name)
                if template_name == "get_quality" and version == "v4":
                    expected_views = VIEWS["get_quality"] | {"mapping_contracts"}
                if template_name == "get_event_samples":
                    expected_views = frozenset(("source_events",))
                    if ref["predicates"].get("stage") != "raw":
                        expected_views |= {"normalized_events"}
                if (
                    version not in registered
                    or expected_views is None
                    or set(ref["views"]) != {"observe." + view for view in expected_views}
                    or str(ref["run_id"]) != scope.source_run_id
                    or utc(ref["cutoff_at"]) != scope.cutoff
                ):
                    issues.add("provenance")
                    continue
                parsed = ARGUMENTS[template_name].model_validate(ref["predicates"])
                assert isinstance(parsed, WindowArgs)
                if (
                    not scope.start <= utc(ref["start_at"]) < utc(ref["end_at"]) <= scope.end
                    or ref["component_id"] != parsed.component_id
                    or utc(ref["start_at"]) != parsed.start_at
                    or utc(ref["end_at"]) != parsed.end_at
                ):
                    issues.add("provenance")
                if name != "get_evidence" and (
                    ref["query_template_id"] != tool["query_template_id"]
                    or template_name != name
                    or parsed != arguments
                ):
                    issues.add("provenance")
                expected_kind = KINDS.get(template_name, "sample")
                for fact in raw["facts"]:
                    mapping = (
                        template_name == "get_quality"
                        and version == "v4"
                        and fact["kind"] == "mapping"
                        and "mapping" in getattr(parsed, "rule_codes", [])
                    )
                    if fact["kind"] != expected_kind and not mapping:
                        issues.add("provenance")
                    else:
                        issues.update(fact_issues(fact, ref, ref["predicates"], scope))
            expected_group = GROUPS.get(name, "downstream")
            if name in ("get_metrics", "get_event_samples") and tool["arguments"].get(
                "component_id"
            ) in ("source_api", "raw_ingest"):
                expected_group = "upstream"
            if name != "get_evidence" and capture["source_group"] != expected_group:
                issues.add("provenance")
            templates = {f"{name}/v2"}
            if name in ("get_metrics", "get_quality"):
                templates.add(f"{name}/v3")
            if name == "get_quality":
                templates.add("get_quality/v4")
            if name != "get_evidence" and tool["query_template_id"] not in templates:
                issues.add("provenance")
        if len(raw["source_refs"]) != 1 and raw["facts"]:
            issues.add("provenance")
        unavailable = (
            envelope.status not in ("ok", "partial")
            or not envelope.facts
            or envelope.error is not None
            or tool["status"] != "ok"
            or capture["validity"] not in ("valid", "partial")
            or capture["completeness"] == "unavailable"
        )
        complete = (
            not unavailable
            and envelope.status == "ok"
            and not envelope.truncated
            and not capture["truncated"]
            and capture["completeness"] == "complete"
            and capture["validity"] == "valid"
        )
        if unavailable:
            issues.add("unavailable")
    except (ValueError, TypeError, KeyError, AssertionError):
        issues.add("malformed")
        complete = False
    critical = bool(issues - {"unavailable", "historical_ambiguity"})
    return IntegrityResult(not issues, not issues and complete, tuple(sorted(issues)), critical)


@dataclass(frozen=True)
class Observation:
    key: str
    fact_json: str
    reference_json: str
    evidence_ids: tuple[str, ...]
    group: str
    complete: bool

    @property
    def fact(self) -> dict[str, Any]:
        return cast(dict[str, Any], json.loads(self.fact_json))

    @property
    def reference(self) -> dict[str, Any]:
        return cast(dict[str, Any], json.loads(self.reference_json))


def observation_key(fact: dict[str, Any], reference: dict[str, Any]) -> str:
    kind = fact["kind"]
    identity = next(
        (
            fact[k]
            for k in ("metric_id", "change_id", "log_id", "edge_id", "record_id", "pipeline_run_id")
            if k in fact
        ),
        None,
    )
    if kind == "contract":
        identity = fact["record_id"]
    grain = {
        k: reference["predicates"][k]
        for k in ("stage", "stage_a", "stage_b", "group_by")
        if k in reference["predicates"]
    }
    if kind == "quality":
        grain.update(rule=fact["rule_code"], group=fact["group"])
    if kind == "metric":
        identity = {k: fact[k] for k in ("pipeline_run_id", "name", "component", "start", "end")}
    if kind == "requests":
        identity = {k: v for k, v in reference.items() if k != "record_ids"}
        identity["predicates"] = {k: v for k, v in reference["predicates"].items() if k != "limit"}
    return str(kind) + ":" + digest([reference["run_id"], identity, grain])


@dataclass(frozen=True)
class EvidenceSnapshot:
    serialized: str

    @classmethod
    def from_data(cls, data: dict[str, Any]) -> EvidenceSnapshot:
        serialized = canonical(data)
        if len(serialized.encode()) > MAX_SNAPSHOT_BYTES:
            raise ValueError("snapshot_size")
        if len(data["evidence"]) > MAX_CALLS or len(data["tools"]) > MAX_CALLS:
            raise ValueError("snapshot_calls")
        for table, key in (("evidence", "evidence_id"), ("tools", "call_id")):
            if len({str(row[key]) for row in data[table]}) != len(data[table]):
                raise ValueError("snapshot_identity")
        return cls(serialized)

    @property
    def data(self) -> dict[str, Any]:
        return cast(dict[str, Any], json.loads(self.serialized))

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.serialized.encode()).hexdigest()

    @property
    def scope(self) -> Scope:
        return Scope.from_dict(self.data["scope"])

    @property
    def integrity(self) -> dict[str, IntegrityResult]:
        data = self.data
        tools = {str(t["call_id"]): t for t in data["tools"]}
        results = {}
        captures = {str(e["evidence_id"]): e for e in data["evidence"]}
        for capture in data["evidence"]:
            tool = tools.get(str(capture["call_id"]))
            result = validate_capture(capture, tool or {}, self.scope)
            if tool and tool["tool_name"] == "get_evidence" and result.eligible:
                original = captures.get(str(tool["arguments"]["evidence_id"]))
                captured = ToolResponse.model_validate(capture["facts"])
                origin = ToolResponse.model_validate(original["facts"]) if original else None
                if (
                    not original
                    or origin is None
                    or original["call_id"] == capture["call_id"]
                    or origin.facts != captured.facts
                    or origin.source_refs != captured.source_refs
                    or origin.as_of != captured.as_of
                    or original["source_group"] != capture["source_group"]
                ):
                    result = IntegrityResult(False, False, ("retrieval_origin",), True)
            results[str(capture["evidence_id"])] = result
        return results

    def _observations(self) -> tuple[tuple[Observation, ...], tuple[str, ...]]:
        found: dict[str, Observation] = {}
        conflicts = set()
        integrity = self.integrity
        for capture in self.data["evidence"]:
            evidence_id = str(capture["evidence_id"])
            result = integrity[evidence_id]
            if not result.eligible:
                continue
            ref = capture["facts"]["source_refs"][0]
            for typed_fact in ToolResponse.model_validate(capture["facts"]).facts:
                fact = typed_fact.model_dump(mode="json")
                facts = (
                    [dict(kind="edge", **edge) for edge in fact["edges"]]
                    if fact["kind"] == "dependency"
                    else [fact]
                )
                for observation in facts:
                    key = observation_key(observation, ref)
                    previous = found.get(key)
                    if previous and previous.fact_json != canonical(observation):
                        conflicts.add(key)
                    ids = tuple(sorted({evidence_id, *(previous.evidence_ids if previous else ())}))
                    found[key] = Observation(
                        key,
                        canonical(observation),
                        canonical(ref),
                        ids,
                        capture["source_group"],
                        result.complete or bool(previous and previous.complete),
                    )
        return tuple(found[k] for k in sorted(found)), tuple(sorted(conflicts))

    @property
    def observations(self) -> tuple[Observation, ...]:
        return self._observations()[0]

    @property
    def conflicts(self) -> tuple[str, ...]:
        return self._observations()[1]

    @property
    def critical_failure(self) -> bool:
        return bool(self.conflicts) or any(r.critical for r in self.integrity.values())


# Each subquery is bounded before aggregation. One SELECT uses one MVCC snapshot.
SNAPSHOT_SQL = """SELECT to_jsonb(j) AS job,to_jsonb(i) AS incident,
 to_jsonb(s)||jsonb_build_object(
  'observed_storage_projection',(s.basis->>'observed')::float8::numeric,
  'baseline_storage_projection',(s.basis->>'baseline')::float8::numeric) AS signal,
 coalesce((SELECT jsonb_agg(to_jsonb(e)) FROM
   (SELECT * FROM app.evidence WHERE investigation_id=j.investigation_id
    ORDER BY retrieved_at,evidence_id LIMIT 13) e),'[]') AS evidence,
 coalesce((SELECT jsonb_agg(to_jsonb(t)) FROM
   (SELECT * FROM app.tool_calls WHERE investigation_id=j.investigation_id
    ORDER BY seq LIMIT 13) t),'[]') AS tools,
 (SELECT to_jsonb(d) FROM app.investigation_drafts d
  WHERE investigation_id=j.investigation_id) AS draft,
 coalesce((SELECT jsonb_agg(to_jsonb(w)) FROM
   (SELECT w.source_run_id,w.bucket_start,w.bucket_end,w.threshold_version,
     w.configuration,w.observed_at,
     (SELECT jsonb_agg(m) FROM jsonb_array_elements(w.metrics) m
      WHERE s.basis->'history_ids' ? (m->>'metric_id')) AS metrics
    FROM app.detector_windows w WHERE source_run_id=i.source_run_id
    AND bucket_end<=s.window_start AND observed_at<=j.cutoff_at
    AND EXISTS (SELECT 1 FROM jsonb_array_elements(w.metrics) m
       WHERE s.basis->'history_ids' ? (m->>'metric_id'))
    ORDER BY bucket_start LIMIT 61) w),'[]') AS baseline_windows
 FROM app.investigations j JOIN app.incidents i USING(incident_id)
 JOIN app.signals s USING(signal_id) WHERE j.investigation_id=%s"""


def load_snapshot(
    investigation_id: UUID, connection: psycopg.Connection[dict[str, Any]]
) -> EvidenceSnapshot:
    row = connection.execute(SNAPSHOT_SQL, (investigation_id,)).fetchone()
    if not row:
        raise ValueError("unknown_investigation")
    job, incident, context = row["job"], row["incident"], row["job"]["context"]
    if incident["source_run_id"] != row["signal"]["source_run_id"]:
        raise ValueError("snapshot_run")
    scope = Scope(
        str(investigation_id),
        incident["source_run_id"],
        utc(job["cutoff_at"]),
        utc(context["allowed_start"]),
        utc(context["allowed_end"]),
        tuple(c["component_id"] for c in context["components"]),
        int(
            (utc(row["signal"]["window_end"]) - utc(row["signal"]["window_start"])).total_seconds()
        ),
    )
    return EvidenceSnapshot.from_data(dict(row, scope=scope.to_dict()))
