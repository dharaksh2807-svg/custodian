"""Versioned host collection playbooks. Readiness permits an unverified draft only."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from custodian.agent.provider import FunctionRequest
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
    ToolResponse,
)
from custodian.agent.tools import canonical

# Tool priorities describe evidence categories. They never select incident answers.
PLAYBOOKS = {
    "pipeline": ("get_pipeline_runs", "compare_counts", "get_quality", "get_logs"),
    "contract": ("get_pipeline_runs", "compare_counts", "get_quality", "get_changes"),
    "transformation": ("get_pipeline_runs", "compare_counts", "get_quality", "get_changes"),
    "gcp_service": ("get_pipeline_runs", "compare_counts", "get_logs", "get_changes"),
    "access": ("get_pipeline_runs", "compare_counts", "get_logs", "get_source_requests"),
    "configuration": ("get_pipeline_runs", "compare_counts", "get_changes", "get_logs"),
    "dependency_api": ("get_pipeline_runs", "compare_counts", "get_source_requests", "get_quality"),
    "data_quality": ("get_pipeline_runs", "compare_counts", "get_quality", "get_changes"),
    "application": ("get_pipeline_runs", "compare_counts", "get_logs", "get_changes"),
    "generic": ("get_pipeline_runs", "compare_counts", "get_quality", "get_logs"),
}
DOMAINS = {"source": "dependency_api", "ingestion": "pipeline"}
CONTRACT_REVISION_DOMAINS = ("contract", "source")


def policy_snapshot() -> dict[str, Any]:
    policy = {
        "version": "hybrid-v8",
        "count_reuse": "same_investigation_exact_complete_request_sha256",
        "initial_call_limit": 6,
        "targeted_call_limit": 2,
        "readiness_policy": "observed-categories-v4",
        "playbooks": {key: list(value) for key, value in PLAYBOOKS.items()},
        "domain_aliases": DOMAINS.copy(),
        "contract_revision_domains": list(CONTRACT_REVISION_DOMAINS),
    }
    return policy | {"digest": hashlib.sha256(canonical(policy).encode()).hexdigest()}


def validate_policy(value: dict[str, Any]) -> None:
    if value != policy_snapshot():
        raise ValueError("framework_policy_mismatch")


def playbook(context: dict[str, Any], captures: list[ToolResponse] | None = None) -> str:
    if any(
        isinstance(f, QualityFact) and f.rule_code == "contract" and f.violations > 0
        for r in captures or []
        if r.status in ("ok", "partial")
        for f in r.facts
    ):
        return "contract"
    component = context["signal"]["component_id"]
    domain = next(
        (c["domain"] for c in context["components"] if c["component_id"] == component), "generic"
    )
    name = DOMAINS.get(domain, domain)
    return name if name in PLAYBOOKS else "generic"


def request_key(query: FunctionRequest) -> str:
    return canonical({"name": query.name, "arguments": query.arguments})


def query(
    context: dict[str, Any],
    name: str,
    component: str,
    *,
    wide: bool = False,
    affected_only: bool = False,
    **extra: Any,
) -> FunctionRequest:
    signal = context["signal"]
    affected = datetime.fromisoformat(signal["window_start"])
    window = datetime.fromisoformat(signal["window_end"]) - affected
    start = max(datetime.fromisoformat(context["allowed_start"]), affected - 2 * window)
    if wide:
        start = datetime.fromisoformat(context["allowed_start"])
    if affected_only:
        start = affected
    return FunctionRequest(
        name,
        {
            "component_id": component,
            "start_at": start.isoformat(),
            "end_at": signal["window_end"],
            "limit": 4,
            **extra,
        },
    )


def initial_requests(context: dict[str, Any]) -> list[FunctionRequest]:
    signal = context["signal"]
    names = [signal["metric_name"]]
    catalog = context.get("metric_catalog", {})
    for name in ("source_429_rate", "duplicate_rate"):
        if catalog.get(name, [None])[0] == signal["component_id"] and name not in names:
            names.append(name)
    return [
        query(context, "get_metrics", signal["component_id"], metric_names=names, limit=8),
        query(context, "get_dependencies", signal["component_id"], direction="both", max_depth=3),
    ]


@dataclass(frozen=True)
class Readiness:
    ready: bool
    missing: tuple[str, ...]
    limitations: tuple[str, ...] = ()


def primary_ready(context: dict[str, Any], decision: Readiness) -> bool:
    """After bounded collection, missing secondary evidence permits a partial draft.

    Every original primary coverage requirement still applies. The independent
    verifier must qualify any proposed cause; missing residuals stay explicit.
    """
    secondary = {"residual_metrics"}
    if context["signal"]["metric_name"] != "invalid_sequence_rate":
        secondary.add("expected_mapping")
    return not (set(decision.missing) - secondary)


def related_components(context: dict[str, Any], captures: list[ToolResponse]) -> set[str]:
    start = datetime.fromisoformat(context["signal"]["window_start"])
    edges = [
        edge
        for r in captures
        if r.status == "ok" and not r.truncated
        for f in r.facts
        if isinstance(f, DependencyFact)
        for edge in f.edges
        if edge.valid_from <= start and (edge.valid_to is None or start < edge.valid_to)
    ]
    connected = {context["signal"]["component_id"]}
    for _ in range(3):
        connected |= {
            n
            for edge in edges
            if edge.upstream_id in connected or edge.downstream_id in connected
            for n in (edge.upstream_id, edge.downstream_id)
        }
    return connected


def residual_metrics(context: dict[str, Any], captures: list[ToolResponse]) -> set[str]:
    """Observed population differences needing measurement, never inferred root causes."""
    pipeline = context["signal"].get("metric_source_ids", {}).get("pipeline_run_id")
    names = set()
    for response in captures:
        if response.status != "ok" or response.truncated:
            continue
        for fact in response.facts:
            if pipeline is None or str(getattr(fact, "pipeline_run_id", None)) != str(pipeline):
                continue
            if isinstance(fact, CountFact) and fact.expected_reconciliation:
                for field, metric in (
                    ("duplicate_count", "duplicate_rate"),
                    ("rejected_count", "rejection_rate"),
                    ("filtered_or_unemitted_count", "completeness_ratio"),
                ):
                    if getattr(fact, field) > 0:
                        names.add(metric)
            if isinstance(fact, QualityFact) and fact.rule_code == "sequence" and fact.violations:
                names.add("invalid_sequence_rate")
    return names


def readiness(context: dict[str, Any], captures: list[ToolResponse]) -> Readiness:
    signal = context["signal"]
    start = datetime.fromisoformat(signal["window_start"])
    end = datetime.fromisoformat(signal["window_end"])
    usable = [r for r in captures if r.status in ("ok", "partial")]
    facts = [f for r in usable for f in r.facts]
    complete = [f for r in usable if r.status == "ok" and not r.truncated for f in r.facts]
    connected = related_components(context, captures)
    metrics = [
        f
        for f in facts
        if isinstance(f, MetricFact)
        and f.complete
        and f.value is not None
        and f.name == signal["metric_name"]
        and f.component == signal["component_id"]
    ]
    runs = [
        f
        for f in complete
        if isinstance(f, RunFact)
        and f.bucket_start == start
        and f.bucket_end == end
        and f.component_id in connected
    ]
    run_ids = {f.pipeline_run_id for f in runs}
    counts = [
        f
        for r in usable
        if r.status == "ok"
        and not r.truncated
        and any(
            ref.predicates.get("stage_a") == "eligible"
            and ref.predicates.get("stage_b") == "normalized"
            for ref in r.source_refs
        )
        for f in r.facts
        if isinstance(f, CountFact) and f.pipeline_run_id in run_ids
    ]
    quality = [f for f in complete if isinstance(f, QualityFact) and f.pipeline_run_id in run_ids]
    topology = [
        f for f in complete if isinstance(f, DependencyFact) and f.edges and len(connected) > 1
    ]
    revision_targets = {r.component_id for r in runs}
    if playbook(context, captures) == "contract":
        revision_targets = {
            c["component_id"]
            for c in context["components"]
            if c["domain"] in CONTRACT_REVISION_DOMAINS and c["component_id"] in connected
        }
    revision_queries = {
        ref.component_id
        for r in captures
        if r.status in ("ok", "empty") and not r.truncated
        for ref in r.source_refs
        if ref.query_template_id.startswith("get_changes/")
    }
    changed = any(
        isinstance(f, ChangeFact)
        and not f.truncated
        and f.sanitized_diff
        and f.effective_at <= start
        and any(r.artifact_id == f.artifact_id and r.component_id == f.component_id for r in runs)
        for f in complete
    )
    mechanism = (
        changed
        or any(f.violations > 0 for f in quality)
        or any(
            (isinstance(f, LogFact) and f.level in ("warn", "error") and not f.truncated)
            or (
                isinstance(f, RequestFact)
                and f.total > 0
                and any(not code.startswith("2") and n > 0 for code, n in f.statuses.items())
            )
            for f in complete
        )
    )
    required_controls = {"contract", "duplicate"}
    if signal["metric_name"] == "invalid_sequence_rate":
        required_controls.add("sequence")
    observed_rules = {f.rule_code for f in quality}
    observed = {
        "symptom": any(f.start == start and f.end == end for f in metrics),
        "baseline": any(f.end == start for f in metrics),
        "topology": bool(topology),
        "runs": bool(runs),
        "counts": bool(counts),
        "controls": observed_rules >= required_controls,
        "revisions": bool(revision_targets) and revision_targets <= revision_queries,
        "mechanism": bool(mechanism),
    }
    residual = residual_metrics(context, captures)
    present = {
        f.name
        for f in complete
        if isinstance(f, MetricFact)
        and f.complete
        and f.value is not None
        and f.start == start
        and f.end == end
        and str(f.pipeline_run_id)
        == str(signal.get("metric_source_ids", {}).get("pipeline_run_id"))
    }
    observed["residual_metrics"] = residual <= present
    affected_metrics = {"output_count", "completeness_ratio", "rejection_rate"}
    if signal["metric_name"] == "invalid_sequence_rate":
        affected_metrics.add("invalid_sequence_rate")
    observed["affected_output"] = any(
        isinstance(f, MetricFact)
        and f.complete
        and f.value is not None
        and f.start == start
        and f.end == end
        and f.name in affected_metrics
        for f in facts
    )
    if playbook(context, captures) == "dependency_api":
        observed["requests"] = any(
            isinstance(f, RequestFact)
            and f.total > 0
            and (
                not f.statuses.get("429")
                or (f.record_id is not None and f.first_429_at is not None)
            )
            for r in usable
            if r.status == "ok"
            and not r.truncated
            and any(
                ref.start_at == start
                and ref.end_at == end
                and ref.predicates.get("status_class") is None
                for ref in r.source_refs
            )
            for f in r.facts
        )
        observed["request_rate"] = any(
            isinstance(f, MetricFact)
            and f.name == "source_429_rate"
            and f.complete
            and f.value is not None
            and f.start == start
            and f.end == end
            for f in facts
        )
    if playbook(context, captures) == "contract":
        observed["typed_contract"] = any(
            isinstance(f, ContractFact)
            and f.bucket_start == start
            and f.bucket_end == end
            and f.total > 0
            and f.expected_schema
            and f.previous_manifest
            for f in complete
        )
    if "invalid_sequence_rate" in residual or signal["metric_name"] == "invalid_sequence_rate":
        observed["expected_mapping"] = any(
            isinstance(f, MappingFact)
            and f.bucket_start == start
            and f.bucket_end == end
            and f.total > 0
            and bool(f.expected_mapping)
            for f in complete
        )
    missing = tuple(name for name, present in observed.items() if not present)
    limitations = tuple(
        "No complete matching " + rule + " observation"
        for rule in sorted({"contract", "duplicate", "sequence"} - observed_rules)
    )
    return Readiness(not missing, missing, limitations)


def next_requests(
    context: dict[str, Any],
    captures: list[ToolResponse],
    attempted: set[str],
) -> list[FunctionRequest]:
    missing = readiness(context, captures).missing
    if not missing:
        return []
    connected = related_components(context, captures)
    owners = [
        c["component_id"]
        for c in context["recorded_pipeline_components"]
        if c["component_id"] in connected
    ]
    sources = [
        c["component_id"]
        for c in context["components"]
        if c["domain"] == "source" and c["component_id"] in connected
    ]
    name = playbook(context, captures)
    candidates = []
    if "residual_metrics" in missing:
        present = {
            f.name
            for r in captures
            if r.status == "ok" and not r.truncated
            for f in r.facts
            if isinstance(f, MetricFact)
            and f.complete
            and f.value is not None
            and str(f.pipeline_run_id)
            == str(context["signal"].get("metric_source_ids", {}).get("pipeline_run_id"))
            and f.start.isoformat() == context["signal"]["window_start"]
            and f.end.isoformat() == context["signal"]["window_end"]
        }
        for metric in sorted(residual_metrics(context, captures) - present):
            owner = context.get("metric_catalog", {}).get(metric, [None])[0]
            if owner in connected:
                candidates.append(
                    query(context, "get_metrics", owner, metric_names=[metric], affected_only=True)
                )
    if "symptom" in missing or "baseline" in missing:
        candidates.extend(initial_requests(context)[:1])
    if "topology" in missing:
        candidates.extend(initial_requests(context)[1:])
    catalog = context.get("metric_catalog", {})
    for category, metric in (
        ("affected_output", "output_count"),
        ("request_rate", "source_429_rate"),
    ):
        owner = catalog.get(metric, [None])[0]
        if category in missing and owner in {c["component_id"] for c in context["components"]}:
            candidates.append(query(context, "get_metrics", owner, metric_names=[metric]))
    core: dict[str, list[FunctionRequest]] = {}
    for owner in owners:
        for tool, needed, extra in (
            ("get_pipeline_runs", "runs", {}),
            ("compare_counts", "counts", {"stage_a": "eligible", "stage_b": "normalized"}),
            (
                "get_quality",
                "controls",
                {
                    "rule_codes": ["contract", "duplicate", "sequence"]
                    + (
                        ["mapping"]
                        if context["signal"]["metric_name"] == "invalid_sequence_rate"
                        else []
                    ),
                    "limit": 6,
                },
            ),
            ("get_logs", "mechanism", {}),
        ):
            if needed in missing:
                core.setdefault(tool, []).append(
                    query(context, tool, owner, affected_only=tool == "get_quality", **extra)
                )
    if "revisions" in missing or "mechanism" in missing:
        revision_targets = owners
        if name == "contract":
            revision_targets = [
                c["component_id"]
                for c in context["components"]
                if c["domain"] in CONTRACT_REVISION_DOMAINS and c["component_id"] in connected
            ]
        core["get_changes"] = [
            query(context, "get_changes", c, wide=True) for c in revision_targets
        ]
    if "mechanism" in missing or "requests" in missing:
        core["get_source_requests"] = [
            query(context, "get_source_requests", c, affected_only=True) for c in sources
        ]
    if "typed_contract" in missing:
        core["get_contracts"] = [
            query(context, "get_contracts", c, wide=True, limit=3) for c in sources
        ]
    if "expected_mapping" in missing and "controls" not in missing:
        candidates.extend(
            query(
                context, "get_quality", owner, affected_only=True, rule_codes=["mapping"], limit=3
            )
            for owner in owners
        )
    for tool in PLAYBOOKS[name]:
        candidates.extend(core.pop(tool, []))
    candidates.extend(q for values in core.values() for q in values)
    # Narrow recovery and neighboring revisions remain bounded to observed components.
    if "mechanism" in missing:
        for component in sorted(connected - set(owners)):
            candidates.append(query(context, "get_changes", component, wide=True))
    for q in list(candidates):
        if (
            q.name in ("get_metrics", "get_pipeline_runs", "compare_counts", "get_quality")
            and q.arguments.get("start_at") != context["signal"]["window_start"]
        ):
            candidates.append(
                FunctionRequest(
                    q.name,
                    q.arguments
                    | {
                        "start_at": context["signal"]["window_start"],
                    },
                )
            )
    return [q for q in candidates if request_key(q) not in attempted]


def collection_context(context: dict[str, Any], captures: list[ToolResponse]) -> dict[str, Any]:
    if context.get("investigation_policy") is None:
        return context
    decision = readiness(context, captures)
    return context | {
        "host_collection": {
            "ready_for_draft": decision.ready,
            "ready_for_partial_draft": primary_ready(context, decision),
            "missing": decision.missing,
            "limitations": decision.limitations,
            "playbook": playbook(context, captures),
            "authority": "Collection coverage. Claims and causal explanations remain unverified.",
        }
    }
