"""Deterministic, read-only portable investigation over explicitly supplied telemetry.

A bound failed precondition can be verified from executor/validator observations.
Broader root causes, arbitrary code semantics and unauthenticated provenance abstain.
No provider, network or command adapter is available in this execution mode.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, cast
from uuid import NAMESPACE_URL, uuid5

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from custodian.evidence.confidence import DEFAULT_POLICY, Assessment, SourceGroup, select_candidate
from custodian.evidence.ledger import digest
from custodian.evidence.report import json_value
from custodian.portable import PLAYBOOKS, inspect_bundle
from custodian.security import mask


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)
    id: str = Field(pattern=r"^[a-zA-Z0-9_.-]{1,64}$")
    component: str = Field(pattern=r"^[a-zA-Z0-9_./-]{1,100}$")


class Check(Record):
    execution_id: str = Field(min_length=1, max_length=64)
    kind: Literal[
        "permission",
        "availability",
        "contract",
        "query",
        "configuration",
        "rate_limit",
        "quality",
        "application",
    ]
    expected: bool | int | str
    observed: bool | int | str
    effective_at: AwareDatetime
    inspected: int = Field(ge=1, le=2000000)
    failed: int = Field(ge=0, le=2000000)
    observer: Literal["validator", "executor"]

    @model_validator(mode="after")
    def counts(self) -> Check:
        if self.failed > self.inspected:
            raise ValueError("check_population")
        return self


class Execution(Record):
    start: AwareDatetime
    end: AwareDatetime
    input: int = Field(ge=0, le=2000000)
    output: int = Field(ge=0, le=2000000)
    rejected: int = Field(ge=0, le=2000000)
    check_ids: list[str] = Field(max_length=16)
    state: Literal["succeeded", "failed"]
    observer: Literal["executor"]
    blocked_by: str | None = Field(default=None, max_length=64)

    @model_validator(mode="after")
    def times(self) -> Execution:
        if self.start >= self.end or self.output + self.rejected != self.input:
            raise ValueError("execution_scope_or_reconciliation")
        return self


class Edge(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)
    upstream: str = Field(min_length=1, max_length=100)
    downstream: str = Field(min_length=1, max_length=100)
    valid_from: AwareDatetime
    valid_to: AwareDatetime | None = None


class BusinessPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)
    component: str = Field(min_length=1, max_length=100)
    owner: str | None = Field(default=None, max_length=100)
    business_service: str | None = Field(default=None, max_length=200)
    minimum_window_output: int | None = Field(default=None, ge=0, le=2000000)
    valid_from: AwareDatetime
    valid_to: AwareDatetime | None = None


class Telemetry(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)
    schema_version: Literal["portable-telemetry-1"]
    checks: list[Check] = Field(max_length=32)
    executions: list[Execution] = Field(min_length=1, max_length=32)
    dependencies: list[Edge] = Field(max_length=32)
    policies: list[BusinessPolicy] = Field(default_factory=list, max_length=16)

    @model_validator(mode="after")
    def identities(self) -> Telemetry:
        for records in (self.checks, self.executions):
            if len({r.id for r in records}) != len(records):
                raise ValueError("duplicate_telemetry_identity")
        checks = {c.id: c for c in self.checks}
        executions = {r.id: r for r in self.executions}
        if any(c.execution_id not in executions for c in self.checks):
            raise ValueError("unknown_execution_reference")
        if any(
            c not in checks or checks[c].execution_id != r.id
            for r in self.executions
            for c in r.check_ids
        ):
            raise ValueError("unbound_check_reference")
        if any(
            r.blocked_by is not None and r.blocked_by not in executions for r in self.executions
        ):
            raise ValueError("unknown_upstream_execution")
        return self


def failure(check: Check) -> bool:
    # Equality uses typed values. A string "false" cannot equal boolean false.
    return type(check.expected) is not type(check.observed) or check.expected != check.observed


def investigate_bundle(
    root: Path,
    manifest: str,
    *,
    timeout_seconds: float | None = None,
    collected_refs: frozenset[str] | None = None,
) -> dict[str, Any]:
    started = time.monotonic()
    bundle = inspect_bundle(root, manifest)
    return assess_bundle(
        bundle, timeout_seconds=timeout_seconds, collected_refs=collected_refs, started_at=started
    )


def assess_bundle(
    bundle: dict[str, Any],
    *,
    timeout_seconds: float | None = None,
    collected_refs: frozenset[str] | None = None,
    started_at: float | None = None,
) -> dict[str, Any]:
    """Independent assessment of a pinned, sanitized snapshot and retrieved record roster."""
    started = time.monotonic() if started_at is None else started_at
    deadline = started + timeout_seconds if timeout_seconds is not None else float("inf")
    policy_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    identifier = str(uuid5(NAMESPACE_URL, digest([bundle, policy_sha, DEFAULT_POLICY.sha256])))
    cutoff = datetime.fromisoformat(bundle["cutoff_at"])
    trace: list[dict[str, Any]] = []
    telemetry: Telemetry | None = None
    evidence_path = None
    evidence_at = cutoff
    missing_collected_telemetry = False
    # All listed snapshots are hash-verified and masked before collection. One fixed
    # list operation and at most ten bounded file reads fit the twelve-tool ceiling.
    if len(bundle["observations"]) > 10:
        raise ValueError("portable_tool_budget")
    for item in bundle["observations"]:
        if time.monotonic() > deadline:
            raise ValueError("portable_execution_timeout")
        trace.append(
            {
                "tool": "read_snapshot",
                "path": item["path"],
                "sha256": item["sanitized_sha256"],
                "authority": "read_only",
            }
        )
        if item["kind"] == "telemetry":
            try:
                value = json.loads(item["content"])
            except ValueError:
                continue
            if isinstance(value, dict) and value.get("schema_version") == "portable-telemetry-1":
                if collected_refs is not None:
                    required = {
                        f"{item['path']}#/{group}/{index}"
                        for group in ("checks", "executions", "dependencies", "policies")
                        for index, _ in enumerate(value.get(group, []))
                    }
                    if not required or not required <= collected_refs:
                        missing_collected_telemetry = True
                        continue
                if telemetry is not None:
                    raise ValueError("ambiguous_telemetry_document")
                telemetry = Telemetry.model_validate_json(item["content"])
                evidence_path = item["path"]
                evidence_at = datetime.fromisoformat(item["observed_at"])
    if missing_collected_telemetry:
        telemetry = None
    trace.insert(0, {"tool": "list_snapshots", "count": len(bundle["observations"])})
    assessments = []
    claims = []
    hypotheses = []
    impacts = {}
    context: dict[str, Any] = {"business_service": None, "owner": None, "sla_breach": None}
    if telemetry is not None:
        times = [c.effective_at for c in telemetry.checks]
        times += [t for r in telemetry.executions for t in (r.start, r.end)]
        times += [e.valid_from for e in telemetry.dependencies]
        if any(t > min(cutoff, evidence_at) for t in times):
            raise ValueError("telemetry_after_cutoff")
        executions = {r.id: r for r in telemetry.executions}
        checks = {c.id: c for c in telemetry.checks}
        # Enumerate observed failed checks, never incident IDs or expected answers.
        candidates = [c for c in telemetry.checks if failure(c) and c.failed > 0]
        if len(candidates) > 3:
            # The shared selection policy admits three hypotheses. Preserve all
            # observations and abstain instead of silently dropping a live rival.
            candidates = []
        for index, check in enumerate(candidates):
            if time.monotonic() > deadline:
                raise ValueError("portable_execution_timeout")
            key = f"candidate_{index}"
            run = executions.get(check.execution_id)
            before = [
                r
                for r in telemetry.executions
                if run
                and r.component == run.component
                and r.end <= check.effective_at
                and r.state == "succeeded"
                and r.input == r.output > 0
                and r.rejected == 0
            ]
            baseline = any(
                c.execution_id == r.id
                and c.id in r.check_ids
                and c.kind == check.kind
                and type(c.expected) is type(check.expected)
                and c.expected == check.expected
                and c.component == check.component
                and not failure(c)
                and c.failed == 0
                and c.inspected == r.input
                and c.effective_at <= r.start
                for r in before
                for c in telemetry.checks
            )
            mechanism = bool(
                run
                and check.id in run.check_ids
                and check.component == run.component
                and run.state == "failed"
                and run.output == 0
                and run.input == run.rejected == check.inspected == check.failed > 0
                and baseline
            )
            temporal = bool(run and check.effective_at < run.start)
            edges = [
                e
                for e in telemetry.dependencies
                if run
                and e.upstream == run.component
                and e.valid_from <= run.start
                and (e.valid_to is None or run.end <= e.valid_to)
            ]
            propagated = {run.id: run} if run else {}
            potential = {run.component} if run else set()
            # At most 32 edges. Follow the supplied topology, including unfamiliar names.
            for _ in telemetry.dependencies:
                for edge in telemetry.dependencies:
                    if (
                        run
                        and edge.upstream in potential
                        and edge.valid_from <= run.start
                        and (edge.valid_to is None or run.end <= edge.valid_to)
                    ):
                        potential.add(edge.downstream)
            effects = []
            for downstream in sorted(telemetry.executions, key=lambda r: r.start):
                parent = propagated.get(downstream.blocked_by or "")
                if (
                    parent
                    and downstream.start >= parent.end
                    and downstream.state == "failed"
                    and downstream.output == 0
                    and downstream.input == downstream.rejected > 0
                    and any(
                        e.upstream == parent.component
                        and e.downstream == downstream.component
                        and e.valid_from <= parent.start
                        and (e.valid_to is None or downstream.end <= e.valid_to)
                        for e in telemetry.dependencies
                    )
                ):
                    effects.append(downstream)
                    propagated[downstream.id] = downstream
            controls = [
                r
                for r in telemetry.executions
                if run
                and r.component != run.component
                and r.component not in potential
                # Full coverage avoids extrapolating partial overlap. Bound aggregation
                # dilution to one additional affected-window duration. Positive completed
                # work supports availability, not an assertion of equal throughput.
                and r.start <= run.start
                and r.end >= run.end
                and r.end - r.start <= 2 * (run.end - run.start)
                and r.blocked_by is None
                and r.state == "succeeded"
                and r.input == r.output > 0
                and r.rejected == 0
                and all(
                    identity in checks
                    and checks[identity].component == r.component
                    and checks[identity].execution_id == r.id
                    and checks[identity].effective_at <= r.start
                    and checks[identity].inspected == r.input
                    and checks[identity].failed == 0
                    and not failure(checks[identity])
                    for identity in r.check_ids
                )
            ]
            # Rivals are separately observed passing checks in the same affected
            # execution and population. A prose assertion never rejects a rival.
            rivals = [
                c
                for c in telemetry.checks
                if run
                and c.execution_id == run.id
                and c.id in run.check_ids
                and c.kind != check.kind
                and not failure(c)
                and c.failed == 0
                and c.inspected == run.input
                and c.component == run.component
                and c.effective_at <= run.start
            ]
            conflicting = bool(
                run
                and any(
                    c.id in run.check_ids and c.id != check.id and failure(c) and c.failed > 0
                    for c in checks.values()
                )
            )
            assessment = Assessment(
                key=key,
                mechanism=mechanism,
                temporal=temporal,
                dependency=bool(edges and effects),
                affected_output=bool(effects),
                symptom=bool(run and run.rejected > 0),
                essential_claims_verified=mechanism,
                negative_control_checked=bool(controls),
                alternative_checked=bool(rivals),
                source_groups=frozenset(
                    {SourceGroup.RUN_QUALITY}
                    | ({SourceGroup.DOWNSTREAM} if effects else set())
                    | ({SourceGroup.DEPENDENCY} if edges else set())
                ),
                contradictions=frozenset({"other_failed_check"}) if conflicting else frozenset(),
            )
            assessments.append(assessment)
            hypotheses.append(
                {
                    "key": key,
                    "component": check.component,
                    "mechanism": "bound_precondition_failure",
                    "check_kind": check.kind,
                }
            )
            claims.append(
                {
                    "candidate_key": key,
                    "state": "verified" if mechanism else "unverified",
                    "predicate": "bound_failed_precondition",
                    "source": evidence_path,
                    "operands": {
                        "check": check.id,
                        "execution": check.execution_id,
                        "baseline": [r.id for r in before],
                        "effect": [r.id for r in effects],
                        "control": [r.id for r in controls],
                        "rivals": [c.id for c in rivals],
                    },
                }
            )
            if run:
                policies = [
                    p
                    for p in telemetry.policies
                    if p.component == run.component
                    and p.valid_from <= run.start
                    and (p.valid_to is None or run.end <= p.valid_to)
                ]
                context = {
                    "input": run.input,
                    "output": run.output,
                    "rejected": run.rejected,
                    "window_start": run.start.isoformat(),
                    "window_end": run.end.isoformat(),
                    "potential_downstream": sorted(potential - {run.component}),
                    "observed_affected_components": [r.component for r in effects],
                    "business_service": None,
                    "owner": None,
                    "sla_breach": None,
                }
                if len(policies) == 1:
                    policy = policies[0]
                    context.update(
                        owner=policy.owner,
                        business_service=policy.business_service,
                        sla_breach=(
                            run.output < policy.minimum_window_output
                            if policy.minimum_window_output is not None
                            else None
                        ),
                        policy_source=evidence_path,
                    )
                impacts[key] = context
        failed = sorted(
            (r for r in telemetry.executions if r.state == "failed"), key=lambda r: r.start
        )
        earliest = [r for r in failed if r.start == failed[0].start] if failed else []
        context["first_observed_failed_component"] = (
            earliest[0].component if len(earliest) == 1 else None
        )
        context["first_affected_limitation"] = (
            "Earliest captured failed execution. Prior causal failures may be unobserved."
        )
    if time.monotonic() > deadline:
        raise ValueError("portable_execution_timeout")
    selection = select_candidate(tuple(assessments))
    selected = next((h for h in hypotheses if h["key"] == selection.selected_key), None)
    first_observed = {key: value for key, value in context.items() if key.startswith("first_")}
    context = (
        impacts.get(selection.selected_key or "", {"candidate_impacts": impacts}) | first_observed
    )
    trace.append(
        {
            "step": "host_verification",
            "selection": selection.reason,
            "candidates": [asdict(a) for a in assessments],
        }
    )
    result = {
        "schema_version": "portable-report-1",
        "case_id": identifier,
        "execution_mode": "deterministic_snapshot",
        "provenance": bundle["provenance"],
        "outcome": "diagnosed" if selected else "inconclusive",
        "root_cause": selected,
        "confidence": {
            "kind": "heuristic",
            "selection": selection.reason,
            "scoring_policy": asdict(DEFAULT_POLICY),
            "scoring_policy_sha256": DEFAULT_POLICY.sha256,
            "candidates": [asdict(s) for s in selection.candidates],
        },
        "claims": claims,
        "hypotheses": hypotheses,
        "impact": context,
        "missing_evidence": sorted(
            {gate for s in selection.candidates for gate in s.blocking_gates}
        )
        if selection.candidates
        else ["bound_execution_telemetry_missing"],
        "playbook": bundle["failure_class"] if bundle["failure_class"] in PLAYBOOKS else "generic",
        "evidence": bundle,
        "trace": trace,
        "usage": {
            "provider_requests": 0,
            "tool_calls": len(bundle["observations"]) + 1,
            "latency_ms": round((time.monotonic() - started) * 1000),
        },
        "limitations": [
            "Owner-supplied provenance is unverified independently.",
            "Only instrumented bound precondition failures are qualified.",
            "Arbitrary code behavior and deeper root causes require more evidence.",
            "Cloud-export telemetry does not establish direct cloud integration.",
            "Confidence is an uncalibrated host evidence-strength heuristic.",
            "Read-only advisory analysis ends at human review. No changes applied.",
        ],
    }
    projected = cast(dict[str, Any], json_value(mask(result)))
    projected["policy_sha256"] = policy_sha
    return projected


def persist(result: dict[str, Any], settings: Any = None) -> dict[str, Any]:
    """Append an owner-ingested result. Re-imports preserve the original assessment."""
    from psycopg.types.json import Jsonb

    from custodian.config import Settings
    from custodian.db.metadata import Metadata

    with Metadata(settings or Settings()).connect() as conn:
        conn.execute(
            """INSERT INTO app.portable_cases(case_id,result,result_sha256)
                     VALUES(%s,%s,%s) ON CONFLICT DO NOTHING""",
            (result["case_id"], Jsonb(result), digest(result)),
        )
        row = conn.execute(
            "SELECT result,result_sha256 FROM app.portable_cases WHERE case_id=%s",
            (result["case_id"],),
        ).fetchone()
        if not row or digest(row["result"]) != row["result_sha256"]:
            raise ValueError("portable_persistence_integrity")
    return dict(row["result"])
