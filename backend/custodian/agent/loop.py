"""Bounded investigation loop with host collection and canonical verification."""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import re
import threading
import time
from collections import Counter
from collections.abc import Awaitable
from datetime import UTC, datetime
from typing import Any, TypeVar
from uuid import UUID

from pydantic import ValidationError

from custodian.agent.budget import Budget, BudgetStop
from custodian.agent.contracts import (
    RULES,
    Draft,
    DraftRejected,
    inconclusive,
    issue,
    validate_draft,
)
from custodian.agent.execution import Execution
from custodian.agent.framework import (
    collection_context,
    initial_requests,
    next_requests,
    playbook,
    primary_ready,
    readiness,
    request_key,
    validate_policy,
)
from custodian.agent.prompts import diagnostic_prompt, synthesis_prompt, system_prompt
from custodian.agent.provider import (
    FunctionRequest,
    InvestigationProvider,
    ProviderError,
    ProviderTurn,
    build_investigation_provider,
    investigation_request,
)
from custodian.agent.providers import LiveProviderId
from custodian.agent.recovery import fallback_execution, retry_delay
from custodian.agent.tool_contracts import ToolResponse
from custodian.agent.tools import (
    ToolGateway,
    canonical,
    catalog_tables,
    compact_schema,
    record_tables,
)
from custodian.config import Settings
from custodian.db.metadata import Metadata
from custodian.logging_utils import redact_text

T = TypeVar("T")


def _schema_error_path(message: str) -> list[str | int]:
    """Extract a bounded JSON Pointer path from a provider schema validation error."""
    match = re.search(r"jsonschema:\s*'(/[^']+)'", message)
    if not match:
        return []
    parts = [part for part in match.group(1).split("/") if part]
    if not parts or len(parts) > 16 or any(len(part) > 64 for part in parts):
        return []
    return [int(part) if part.isascii() and part.isdigit() else part for part in parts]


def context_estimate(
    contents: list[Any],
    system: str,
    *,
    with_tools: bool = True,
    output_tokens: int = 2000,
    provider: Any = None,
) -> int:
    if provider is not None and callable(getattr(provider, "estimate_tokens", None)):
        return int(
            provider.estimate_tokens(
                contents, system, final=not with_tools, output_tokens=output_tokens
            )
        )
    if provider is not None and callable(getattr(provider, "serialize_request", None)):
        wire = provider.serialize_request(
            contents, system, final=not with_tools, output_tokens=output_tokens
        )
    else:
        wire = investigation_request(
            contents, system, final=not with_tools, output_tokens=output_tokens
        )
    # Empirical fallback, not a tokenizer or mathematical bound. One UTF-8 byte
    # per estimated token plus 1,024 protocol tokens is deliberately conservative
    # for these bounded text/JSON requests, including opaque signature bytes.
    return len(canonical(wire).encode()) + 1024


def model_evidence(response: ToolResponse) -> dict[str, Any]:
    """Pack repeated field names once while preserving every returned value and row."""
    payload = response.model_dump(mode="json")
    compact = {
        k: payload[k]
        for k in (
            "schema_version",
            "security_flags",
            "call_id",
            "status",
            "evidence_ids",
            "source_refs",
            "row_count",
            "truncated",
            "coverage",
            "as_of",
            "error",
        )
    }
    tables: dict[str, dict[str, Any]] = {}
    for fact in payload["facts"]:
        kind = fact["kind"]
        if kind not in tables:
            tables[kind] = {"kind": kind, "columns": list(fact), "rows": []}
        table = tables[kind]
        table["rows"].append([fact[column] for column in table["columns"]])
    for table in tables.values():
        columns, rows = table["columns"], table["rows"]
        constants = {
            column: rows[0][index]
            for index, column in enumerate(columns)
            if all(canonical(row[index]) == canonical(rows[0][index]) for row in rows)
        }
        variable = [index for index, column in enumerate(columns) if column not in constants]
        table["constant_columns"] = constants
        table["columns"] = [columns[index] for index in variable]
        table["rows"] = [[row[index] for index in variable] for row in rows]
    compact["fact_tables"] = list(tables.values())
    return compact


def compact_context(
    value: dict[str, Any], *, intern_strings: bool = True
) -> tuple[dict[str, Any], dict[str, str]]:
    """Intern repeated value strings losslessly, escaping literal @ prefixes."""
    counts: Counter[str] = Counter()

    def collect(node: Any) -> None:
        if isinstance(node, str):
            counts[node] += 1
        elif isinstance(node, dict):
            for item in node.values():
                collect(item)
        elif isinstance(node, list):
            for item in node:
                collect(item)

    collect(value)
    aliases = {
        text: f"@{index}"
        for index, text in enumerate(
            text
            for text, count in counts.items()
            if intern_strings and count > 1 and len(text) >= 12
        )
    }

    def encode(node: Any) -> Any:
        if isinstance(node, str):
            return aliases.get(node, "@" + node if node.startswith("@") else node)
        if isinstance(node, dict):
            return {key: encode(item) for key, item in node.items()}
        if isinstance(node, list):
            return [encode(item) for item in node]
        return node

    return encode(value), {alias: text for text, alias in aliases.items()}


def synthesis_packet(
    context: dict[str, Any],
    responses: list[ToolResponse],
    hypotheses: str,
    *,
    repair_required: bool,
    repair_errors: list[dict[str, Any]] | None = None,
    include_tool_catalog: bool = True,
) -> str:
    # Responses are already sanitized at the gateway. Keep every fact, ID and provenance ref.
    # Omit host-only immutable policy blobs/hashes from outbound prompts; they remain intact
    # in app.investigations.context and all exports/verification checks.
    prompt_context = {
        k: v
        for k, v in context.items()
        if k
        not in (
            "verification_policy",
            "investigation_policy",
            "diagnostic_policy",
            "diagnostic_thresholds",
            "diagnostic_baseline",
        )
    }
    if not include_tool_catalog:
        # Final synthesis has no tools. Their catalogs stay in gathering and the
        # immutable job context. Every captured fact and source reference stays.
        prompt_context.pop("metric_catalog", None)
        prompt_context.pop("recorded_pipeline_components", None)
        prompt_context.pop("components", None)
    captures = {capture.call_id: capture for capture in responses}
    observations, strings = compact_context(
        {
            "incident_context": prompt_context,
            "evidence": [model_evidence(capture) for capture in captures.values()],
        }
    )
    schema = compact_schema(Draft.model_json_schema())
    return canonical(
        {
            **observations,
            "string_values": strings,
            "hypotheses": redact_text(hypotheses),
            "repair_required": repair_required,
            "repair_errors": repair_errors or [],
            "eligible_evidence_ids": sorted(
                {
                    str(ref)
                    for response in captures.values()
                    if response.status in ("ok", "partial") and response.facts
                    for ref in response.evidence_ids
                }
            ),
            "output_contract": {"schema": schema, "rules": RULES},
        }
    )


def compact_packet(value: dict[str, Any], *, intern_strings: bool = True) -> str:
    """Intern repeated observations while retaining literal schema choices."""
    packet = dict(value)
    if isinstance(packet.get("repair_context"), dict) and "retrieved_evidence" in packet:
        repair = dict(packet["repair_context"])
        # Every selected record remains in the complete supplied catalog.
        repair.pop("selected_records", None)
        if "captured_binding_options" in packet:
            repair.pop("captured_binding_options", None)
        if isinstance(repair.get("previous_proposal"), dict):
            repair["previous_proposal"] = {
                key: item
                for key, item in repair["previous_proposal"].items()
                if key not in {"summary", "limitations", "missing_evidence"}
            }
        packet.pop("public_hypotheses", None)
        packet["repair_context"] = repair
    if isinstance(packet.get("source"), dict) and isinstance(
        packet["source"].get("evidence"), list
    ):
        source = dict(packet["source"])
        source["evidence"] = record_tables(
            [dict(model_ref=item["ref"], **item["value"]) for item in source["evidence"]]
        )
        packet["source"] = source
    if isinstance(packet.get("fact_catalog"), list):
        packet["fact_catalog"] = catalog_tables(packet["fact_catalog"])
    if isinstance(packet.get("retrieved_evidence"), list):
        packet["retrieved_evidence"] = [
            dict(block, records=catalog_tables(block["records"]))
            if isinstance(block.get("records"), list)
            else block
            for block in packet["retrieved_evidence"]
        ]
    contract = packet.pop("output_contract", None)
    encoded, strings = compact_context(packet, intern_strings=intern_strings)
    encoded["string_values"] = strings
    encoded["encoding"] = (
        "Resolve @N via string_values; @@ escapes @. Tables merge constants with "
        "dict(zip(columns,row)). Catalog records are self-contained; split index/facts "
        "join ref. Cite recommendation model_ref."
        if strings
        else "Tables merge constants with dict(zip(columns,row)). Catalog records bind "
        "values and choices."
    )
    if contract is not None:
        encoded["output_contract"] = contract
    return canonical(encoded)


def synthesis_reason(
    *,
    ready: bool,
    remaining_requests: int,
    gathering_cost: int,
    final_reserve: int,
    remaining_tools: int,
    remaining_seconds: float,
    provider_timeout: float,
    query_seconds: float,
    context_fits: bool,
) -> str | None:
    if ready:
        return "model_ready"
    if remaining_requests < gathering_cost + final_reserve:
        return "reserve_final_and_repair"
    if remaining_tools <= 0:
        return "tool_limit"
    if remaining_seconds <= 2 * provider_timeout + query_seconds:
        return "time_reserve"
    if not context_fits:
        return "context_bound"
    return None


class InvestigationLoop:
    def __init__(
        self,
        settings: Settings,
        provider: InvestigationProvider,
        *,
        execution: Execution | None = None,
        fallback_provider: InvestigationProvider | None = None,
    ):
        self.settings = settings
        self.provider = provider
        self.fallback_provider = fallback_provider
        self.meta = Metadata(settings)
        self.budget = Budget(settings, execution)

    async def guarded(self, awaitable: Awaitable[T], job: UUID, deadline: float) -> T:
        task = asyncio.ensure_future(awaitable)
        try:
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise BudgetStop("deadline")
                done, _ = await asyncio.wait({task}, timeout=min(0.2, remaining))
                if done:
                    return task.result()
                status = self.meta.status(job)
                if status["cancel_requested"] or status["state"] != "running":
                    raise BudgetStop("cancelled")
        finally:
            if not task.done():
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task

    async def tool(self, job: UUID, name: str, arguments: dict[str, Any]) -> ToolResponse:
        assert self.settings.logiflow_reader_dsn and self.settings.custodian_meta_dsn
        gateway = ToolGateway(
            self.settings.logiflow_reader_dsn.get_secret_value(),
            self.settings.custodian_meta_dsn.get_secret_value(),
        )
        task = asyncio.create_task(asyncio.to_thread(gateway.call, job, name, arguments))
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            gateway.cancel()
            # Source statements/connects are bounded; drain cancellation, no orphan workers.
            await task
            raise

    async def complete(
        self, job: UUID, state: str, code: str, draft: dict[str, Any], claims: list[dict[str, Any]]
    ) -> None:
        stopped = threading.Event()
        task = asyncio.create_task(
            asyncio.to_thread(
                self.meta.finish, job, state, code, draft, claims, cancelled=stopped.is_set
            )
        )
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            stopped.set()
            await task
            raise

    async def retrieve(
        self,
        identity: UUID,
        call: FunctionRequest,
        deadline: float,
        captures: list[ToolResponse],
        evidence: dict[UUID, ToolResponse],
        *,
        origin: str,
    ) -> ToolResponse:
        current = self.meta.status(identity)
        if current["tool_count"] >= current["tool_limit"]:
            raise BudgetStop("tool_budget")
        self.meta.trace(
            identity,
            "tool_requested",
            {
                "name": call.name,
                "provider_call_id": call.provider_call_id,
                "arguments": call.arguments,
                "origin": origin,
            },
        )
        response = await self.guarded(
            self.tool(identity, call.name, call.arguments), identity, deadline
        )
        self.meta.trace(
            identity,
            "tool_result",
            {
                "provider_call_id": call.provider_call_id,
                "call_id": response.call_id,
                "status": response.status,
                "evidence_ids": response.evidence_ids,
                "error_code": response.error.code if response.error else None,
            },
        )
        if response.error and response.error.code == "metadata_unavailable":
            raise BudgetStop("metadata_unavailable")
        captures.append(response)
        for evidence_id in response.evidence_ids:
            evidence[evidence_id] = response
        return response

    async def reserve(
        self,
        job: UUID,
        estimate: int,
        deadline: float,
        *,
        operation: str = "generate",
        counted: bool = False,
        synthesis: bool = False,
        provider_id: Any = None,
        model_id: str | None = None,
    ) -> UUID:
        """Wait for rolling RPM/TPM expiry within the original monotonic deadline."""
        while True:
            if time.monotonic() >= deadline:
                raise BudgetStop("deadline")
            try:
                extra: dict[str, Any] = {}
                if provider_id is not None:
                    extra["provider_id"] = provider_id
                if model_id is not None:
                    extra["model_id"] = model_id
                return self.budget.reserve(
                    job,
                    estimate,
                    operation=operation,
                    counted=counted,
                    synthesis=synthesis,
                    **extra,
                )
            except BudgetStop as error:
                if error.code not in ("tpm_budget", "rpm_budget") or error.retry_after_sec is None:
                    raise
                # The failed transaction has closed. Each wake rechecks every
                # quota and the job state under the existing reservation lock.
                delay = max(0.05, error.retry_after_sec + 0.01)
                remaining = deadline - time.monotonic()
                payload = {
                    "reason": error.code,
                    "operation": operation,
                    "wait_sec": delay,
                    "remaining_sec": max(0, remaining),
                }
                if delay >= remaining:
                    self.meta.trace(job, "provider_capacity_wait_refused", payload)
                    raise BudgetStop("deadline") from error
                self.meta.trace(job, "provider_capacity_wait", payload)
                await self.guarded(asyncio.sleep(delay), job, deadline)

    async def run(self, job: dict[str, Any]) -> None:
        if job["context"].get("origin") == "imported_snapshot":
            from custodian.agent.imported_runtime import run_imported

            await run_imported(self, job)
            return
        identity = UUID(str(job["investigation_id"]))
        provider_timeout = min(
            self.settings.provider_request_timeout_sec,
            job.get("provider_timeout_seconds") or 30.0,
        )
        # Reserve five seconds for query cancellation and durable terminal persistence.
        deadline = time.monotonic() + max(
            0, (job["deadline_at"] - datetime.now(UTC)).total_seconds() - 5
        )
        evidence: dict[UUID, ToolResponse] = {}
        captures: list[ToolResponse] = []
        active_provider: InvestigationProvider = self.provider
        active_provider_id: Any = (
            getattr(active_provider, "provider_id", None)
            or job.get("requested_provider")
            or self.budget.execution.provider_id
        )
        active_model_id: str = (
            getattr(active_provider, "model_id", None)
            or job.get("model_id")
            or self.settings.model_for_provider(
                active_provider_id if active_provider_id in ("gemini", "grok", "groq") else "gemini"
            )
        )
        transition_used = False
        contents = [
            active_provider.user(
                canonical(
                    job["context"]
                    | {
                        "budget": {
                            "provider_requests": job["request_limit"],
                            "tool_calls": job["tool_limit"],
                        },
                    }
                )
            )
        ]
        system = system_prompt()
        final_system = synthesis_prompt(self.settings.synthesis_max_output_tokens)
        synthesizing = False
        hypotheses = ""
        retry_used = repair_used = False
        repair_errors: list[dict[str, Any]] = []
        previous_hypotheses: dict[str, Any] | None = None
        requested_ids: set[str] = set()
        gathering_restarted = False
        policy = job["context"].get("investigation_policy")
        host_queries: set[str] = set()
        complete_counts: dict[str, int] = {}
        retained_partial: tuple[dict[str, Any], list[dict[str, Any]]] | None = None
        retained_causes: set[tuple[str, str, str]] = set()
        counter = (
            getattr(active_provider, "count_tokens", None)
            if active_provider.mode == "live"
            else None
        )
        active_live_id: LiveProviderId = (
            "groq"
            if active_provider_id == "groq"
            else "grok"
            if active_provider_id == "grok"
            else "gemini"
        )
        construction_limit = (
            min(
                2 * self.settings.max_context_tokens,
                self.settings.provider_caps(active_live_id)["tpm_cap"],
            )
            if counter
            else self.settings.max_context_tokens
        )
        try:
            if self.provider.mode != job["provider_mode"]:
                raise BudgetStop("provider_mode_mismatch")
            if policy is not None:
                try:
                    validate_policy(policy)
                except ValueError as error:
                    raise BudgetStop("framework_policy_mismatch") from error
                self.meta.trace(
                    identity,
                    "framework_selected",
                    {
                        "version": policy["version"],
                        "digest": policy["digest"],
                        "playbook": playbook(job["context"]),
                    },
                )
                pending = initial_requests(job["context"])
                host_limit = min(
                    job["tool_limit"], policy["initial_call_limit"] + policy["targeted_call_limit"]
                )
                while (
                    len(host_queries) < host_limit and not readiness(job["context"], captures).ready
                ):
                    if deadline - time.monotonic() <= 2 * provider_timeout:
                        break
                    if not pending:
                        pending = next_requests(job["context"], captures, host_queries)
                    if not pending:
                        break
                    call = pending.pop(0)
                    host_queries.add(request_key(call))
                    await self.retrieve(identity, call, deadline, captures, evidence, origin="host")
                    if call.name != "get_metrics":
                        pending = []
                decision = readiness(job["context"], captures)
                self.meta.trace(
                    identity,
                    "framework_readiness",
                    {
                        "ready": decision.ready,
                        "missing": decision.missing,
                        "limitations": decision.limitations,
                        "playbook": playbook(job["context"], captures),
                        "host_queries": len(host_queries),
                    },
                )
                packet = json.loads(
                    synthesis_packet(
                        collection_context(job["context"], captures),
                        captures,
                        "",
                        repair_required=False,
                    )
                )
                packet.pop("output_contract")
                context = packet.pop("incident_context")
                contents = [active_provider.user(canonical(context | packet))]
            while True:
                if time.monotonic() >= deadline:
                    raise BudgetStop("deadline")
                current = self.meta.status(identity)
                capacity = (
                    self.budget.summary(provider_id=active_live_id, model_id=active_model_id)
                    if active_provider.mode == "live"
                    else None
                )
                if (
                    capacity is not None
                    and current["request_count"] == 0
                    and (capacity["available"] < 3 or current["request_limit"] < 3)
                ):
                    raise BudgetStop("insufficient_provider_capacity")
                synthesis_input = active_provider.user(
                    synthesis_packet(
                        collection_context(job["context"], captures),
                        captures,
                        hypotheses,
                        repair_required=repair_used,
                        repair_errors=repair_errors,
                        include_tool_catalog=False,
                    )
                )
                reference_contract = bool(
                    job["context"].get("diagnostic_policy")
                    and getattr(active_provider, "diagnostic_contract", False)
                )
                if reference_contract:
                    from custodian.agent.diagnostic import packet as diagnostic_packet
                    from custodian.agent.diagnostic import policy as diagnostic_policy

                    if job["context"]["diagnostic_policy"] != diagnostic_policy():
                        raise BudgetStop("diagnostic_policy_changed")
                    synthesis_input = active_provider.user(
                        diagnostic_packet(
                            collection_context(job["context"], captures),
                            captures,
                            hypotheses,
                            repair_errors,
                            previous_hypotheses,
                            compact_selections=active_provider.mode == "live",
                        )
                    )
                if (
                    not synthesizing
                    and captures
                    and context_estimate(
                        contents,
                        system,
                        output_tokens=self.settings.max_output_tokens,
                        provider=active_provider,
                    )
                    > self.settings.max_context_tokens
                ):
                    # This boundary follows complete call/result exchanges. Start a
                    # new stateless request with every captured fact and provenance
                    # reference. Opaque signatures stay untouched within exchanges.
                    packet = json.loads(
                        synthesis_packet(
                            collection_context(job["context"], captures),
                            captures,
                            hypotheses,
                            repair_required=False,
                        )
                    )
                    packet.pop("output_contract")
                    context = packet.pop("incident_context")
                    restarted = [active_provider.user(canonical(context | packet))]
                    if (
                        context_estimate(
                            restarted,
                            system,
                            output_tokens=self.settings.max_output_tokens,
                            provider=active_provider,
                        )
                        <= construction_limit
                    ):
                        self.meta.trace(
                            identity,
                            "gathering_context_restarted",
                            {
                                "reason": "serialized_context_expansion",
                                "completed_protocol_messages": len(contents),
                                "evidence_ids": sorted(str(ref) for ref in evidence),
                                "omitted_evidence_ids": [],
                            },
                        )
                        contents = restarted
                        gathering_restarted = True
                gathering_estimate = context_estimate(
                    contents,
                    system,
                    output_tokens=self.settings.max_output_tokens,
                    provider=active_provider,
                )
                remaining_requests = current["request_limit"] - current["request_count"]
                if capacity is not None:
                    remaining_requests = min(remaining_requests, capacity["available"])
                # Required counts consume external requests. Preserve counted final
                # synthesis and its counted repair when a counter is available.
                final_reserve = 4 if counter else 2
                reason = synthesis_reason(
                    ready=primary_ready(job["context"], readiness(job["context"], captures))
                    if policy is not None
                    else synthesizing,
                    remaining_requests=remaining_requests,
                    gathering_cost=2
                    if counter and gathering_estimate > self.settings.max_context_tokens
                    else 1,
                    final_reserve=final_reserve,
                    remaining_tools=current["tool_limit"] - current["tool_count"],
                    remaining_seconds=deadline - time.monotonic(),
                    provider_timeout=provider_timeout,
                    query_seconds=self.settings.tool_sql_timeout_ms / 1000,
                    context_fits=gathering_estimate <= construction_limit,
                )
                if policy is not None:
                    decision = readiness(job["context"], captures)
                    self.meta.trace(
                        identity,
                        "framework_readiness",
                        {
                            "ready": decision.ready,
                            "missing": decision.missing,
                            "limitations": decision.limitations,
                            "playbook": playbook(job["context"], captures),
                        },
                    )
                    if reason and not primary_ready(job["context"], decision):
                        raise BudgetStop("framework_evidence_incomplete")
                    if primary_ready(job["context"], decision):
                        reason = (
                            "host_coverage_ready"
                            if decision.ready
                            else "host_primary_coverage_ready"
                        )
                final = reason is not None
                self.meta.trace(
                    identity,
                    "stage_selected",
                    {
                        "stage": "synthesis" if final else "gathering",
                        "reason": reason or "gathering_resources_available",
                        "remaining_requests": remaining_requests,
                        "final_repair_reserve": final_reserve,
                    },
                )
                synthesizing = final
                request_contents = contents
                request_system = system
                if final:
                    request_contents = [synthesis_input]
                    request_system = (
                        diagnostic_prompt(
                            self.settings.synthesis_max_output_tokens,
                            compact_selections=active_provider.mode == "live",
                        )
                        if reference_contract
                        else final_system
                    )
                    if (
                        active_provider_id == "gemini"
                        and active_provider.mode == "live"
                        and reference_contract
                    ):
                        # Rebuild from the packet, never mutate opaque SDK signatures.
                        text = diagnostic_packet(
                            collection_context(job["context"], captures),
                            captures,
                            hypotheses,
                            repair_errors,
                            previous_hypotheses,
                            compact_selections=True,
                        )
                        request_contents = [active_provider.user(compact_packet(json.loads(text)))]
                output_tokens = (
                    self.settings.synthesis_max_output_tokens
                    if final
                    else self.settings.max_output_tokens
                )
                local_estimate = context_estimate(
                    request_contents,
                    request_system,
                    with_tools=not final,
                    output_tokens=output_tokens,
                    provider=active_provider,
                )
                estimate = local_estimate
                # Reject oversized construction before any external request. Do not
                # select rows or drop contradictory evidence to make a packet fit.
                if estimate > construction_limit:
                    raise BudgetStop("context_budget")
                stage = "synthesis" if final else "gathering"
                self.meta.trace(
                    identity,
                    "context_prepared",
                    {
                        "stage": stage,
                        "provider_id": active_provider_id,
                        "model_id": active_model_id,
                        "method": (
                            "groq_unescaped_bytes_margin_v1"
                            if active_provider_id == "groq"
                            else "serialized_utf8_bytes_plus_1024"
                        ),
                        "estimated_tokens": estimate,
                        "evidence_ids": sorted(str(ref) for ref in evidence),
                        "omitted_evidence_ids": [],
                        "evidence_selection": "all_captures_lossless_tables",
                        "history_selection": "fresh_synthesis"
                        if final
                        else (
                            "fresh_gathering_protocol"
                            if gathering_restarted
                            else "complete_protocol"
                        ),
                    },
                )
                required_count = estimate > self.settings.max_context_tokens
                fingerprint = hashlib.sha256(
                    canonical(
                        investigation_request(
                            request_contents,
                            request_system,
                            final=final,
                            output_tokens=output_tokens,
                        )
                    ).encode()
                ).hexdigest()
                counted_input = fingerprint in complete_counts
                if counted_input:
                    estimate = complete_counts[fingerprint]
                    self.meta.trace(
                        identity,
                        "complete_count_reused",
                        {
                            "request_sha256": fingerprint,
                            "reserved_input": estimate,
                            "scope": "same_investigation_exact_request",
                        },
                    )
                # Near the ceiling, verify the entire body using provider tokenization.
                # Smaller packets use the conservative empirical fallback without a
                # second HTTP operation. Counting has its own quota/deadline reservation.
                if (
                    active_provider.mode == "live"
                    and counter
                    and not counted_input
                    and (
                        required_count
                        or (
                            estimate > 0.85 * (self.settings.max_context_tokens)
                            and current["request_count"]
                            < current["request_limit"] - (2 if final else final_reserve + 1)
                            and (
                                capacity is not None
                                and capacity["available"] >= (3 if final else 5)
                                and capacity["rpm_cap"] - capacity["rpm"] >= (3 if final else 5)
                                and capacity["tpm"] + 2 * self.settings.max_context_tokens
                                <= capacity["tpm_cap"]
                            )
                        )
                    )
                ):
                    if current["request_count"] + 2 > current["request_limit"]:
                        raise BudgetStop("request_budget")
                    count_request = await self.reserve(
                        identity,
                        min(estimate, self.settings.max_context_tokens),
                        deadline,
                        operation="count_tokens",
                        provider_id=active_live_id,
                        model_id=active_model_id,
                    )
                    try:
                        counted = await self.guarded(
                            counter(
                                request_contents,
                                request_system,
                                final=final,
                                timeout=min(5, max(0, deadline - time.monotonic())),
                                output_tokens=output_tokens,
                            ),
                            identity,
                            deadline,
                        )
                    except ProviderError as error:
                        self.budget.result(
                            count_request,
                            "error",
                            error=error.code,
                            payload={
                                "status_code": error.status_code,
                                "message": error.message,
                            },
                        )
                        if required_count:
                            raise BudgetStop(error.code) from error
                        # A bounded fallback packet can still use the byte estimate.
                    except BaseException:
                        self.budget.result(
                            count_request, "interrupted", error="cancelled_or_deadline"
                        )
                        raise
                    else:
                        self.budget.result(
                            count_request,
                            "ok",
                            payload={
                                "counted_input_tokens": counted,
                                "complete_request": True,
                            },
                        )
                        estimate = (counted * 11 + 9) // 10 + 512
                        counted_input = True
                        if estimate > self.settings.max_context_tokens:
                            raise BudgetStop("context_budget")
                        complete_counts[fingerprint] = estimate
                request = await self.reserve(
                    identity,
                    estimate,
                    deadline,
                    counted=counted_input,
                    synthesis=final,
                    provider_id=active_live_id,
                    model_id=active_model_id,
                )
                if active_live_id == "groq":
                    with self.meta.connect() as conn:
                        reservation = conn.execute(
                            "SELECT output_reserved FROM app.provider_requests WHERE request_id=%s",
                            (request,),
                        ).fetchone()
                    assert reservation is not None
                    output_tokens = reservation["output_reserved"]
                try:
                    turn: ProviderTurn = await self.guarded(
                        active_provider.generate(
                            request_contents,
                            request_system,
                            final=final,
                            timeout=min(
                                provider_timeout,
                                deadline - time.monotonic(),
                            ),
                            output_tokens=output_tokens,
                        ),
                        identity,
                        deadline,
                    )
                except ProviderError as error:
                    self.budget.result(
                        request,
                        "error",
                        error=error.code,
                        payload={
                            "stage": "synthesis" if final else "gathering",
                            "status_code": error.status_code,
                            "category": error.category,
                            "fallback_eligible": error.fallback_eligible,
                            "message": error.message,
                            "rate_limit_headers": error.rate_limit_headers,
                        },
                        usage_kind="unknown",
                    )
                    if final and reference_contract and error.diagnostic_output is not None:
                        from custodian.agent.diagnostic import FactCatalog, repair_hypotheses

                        failed_catalog = FactCatalog(captures)
                        previous_hypotheses = repair_hypotheses(error.diagnostic_output)
                        self.meta.record_model_diagnostic(
                            identity,
                            request,
                            error.diagnostic_output,
                            failed_catalog.data,
                            None,
                            [
                                issue(
                                    "provider_schema",
                                    error.code,
                                    _schema_error_path(error.message),
                                    "Provider rejected the proposal.",
                                )
                            ],
                            bindings=failed_catalog.observations(job["context"]),
                        )
                    fb = self.fallback_provider
                    if fb is None and job.get("fallback_enabled"):
                        target = fallback_execution(
                            self.settings,
                            self.meta,
                            self.budget.execution,
                            error,
                            used=transition_used,
                        )
                        if target is not None:
                            fb = build_investigation_provider(
                                self.settings, target.provider_id, target
                            )
                    fb_id = getattr(fb, "provider_id", None) if fb is not None else None
                    fb_model = getattr(fb, "model_id", None) if fb is not None else None
                    status_after_error = self.meta.status(identity)
                    can_fallback = (
                        fb is not None
                        and bool(job.get("fallback_enabled"))
                        and fb_id in ("gemini", "grok", "groq")
                        and job.get("fallback_provider") == fb_id
                        and not transition_used
                        and error.fallback_eligible
                        and (deadline - time.monotonic()) > 5.0
                        and status_after_error["request_count"]
                        < status_after_error["request_limit"]
                    )
                    if can_fallback and fb is not None and fb_id is not None:
                        target_model = fb_model or self.settings.model_for_provider(fb_id)
                        transition = {
                            "from_provider": active_provider_id,
                            "from_model": active_model_id,
                            "to_provider": fb_id,
                            "to_model": target_model,
                            "reason": error.category,
                            "error_code": error.code,
                            "status_code": error.status_code,
                            "request_id": str(request),
                            "stage": "synthesis" if final else "gathering",
                            "occurred_at": datetime.now(UTC).isoformat(),
                        }
                        self.meta.record_provider_transition(identity, transition)
                        transition_used = True
                        active_provider = fb
                        active_provider_id = fb_id
                        active_live_id = fb_id
                        active_model_id = target_model
                        counter = (
                            getattr(active_provider, "count_tokens", None)
                            if active_provider.mode == "live"
                            else None
                        )
                        construction_limit = (
                            min(
                                2 * self.settings.max_context_tokens,
                                self.settings.provider_caps(active_live_id)["tpm_cap"],
                            )
                            if counter
                            else self.settings.max_context_tokens
                        )
                        if not final:
                            # Never pass opaque provider turns across different providers.
                            packet = json.loads(
                                synthesis_packet(
                                    collection_context(job["context"], captures),
                                    captures,
                                    hypotheses,
                                    repair_required=False,
                                )
                            )
                            packet.pop("output_contract")
                            ctx = packet.pop("incident_context")
                            contents = [active_provider.user(canonical(ctx | packet))]
                            gathering_restarted = True
                        continue
                    if (
                        error.code in {"provider_output_invalid", "provider_output_truncated"}
                        and not repair_used
                    ):
                        repair_used = True
                        repair_path = _schema_error_path(error.message)
                        repair_errors = [
                            {
                                "code": error.code,
                                **({"path": repair_path} if repair_path else {}),
                                "message": error.message,
                            }
                        ]
                        if not final:
                            # Failed tool generations have no accepted protocol message.
                            contents.append(
                                active_provider.user(
                                    canonical(
                                        {
                                            "host_validation": repair_errors,
                                            "instruction": (
                                                "Use exact declared tool names and argument enums."
                                            ),
                                        }
                                    )
                                )
                            )
                        continue
                    if error.retryable and not retry_used and self.settings.provider_max_retries:
                        retry_used = True
                        delay = retry_delay(error, deadline - time.monotonic())
                        if delay is None:
                            raise BudgetStop("provider_retry_after_exceeds_budget") from error
                        self.meta.trace(
                            identity,
                            "provider_retry",
                            {"error_code": error.code, "provider_id": active_provider_id},
                        )
                        await self.guarded(asyncio.sleep(delay), identity, deadline)
                        continue
                    raise BudgetStop(error.code) from error
                except BaseException:
                    self.budget.result(request, "interrupted", error="cancelled_or_deadline")
                    raise
                self.budget.result(
                    request,
                    "ok",
                    usage=turn.usage,
                    cost_usd=turn.cost_usd,
                    cost_source=turn.cost_source,
                    payload={
                        "stage": "synthesis" if final else "gathering",
                        "finish_reason": turn.finish_reason,
                        "function_calls": [
                            {
                                "name": c.name,
                                "provider_call_id": c.provider_call_id,
                                "arguments": c.arguments,
                            }
                            for c in turn.calls
                        ],
                        "text_received": bool(turn.text),
                        **(
                            {"rate_limit_headers": turn.rate_limit_headers}
                            if turn.rate_limit_headers
                            else {}
                        ),
                    },
                )
                if (turn.usage.get("input_tokens") or 0) > self.settings.max_context_tokens:
                    raise BudgetStop("reported_context_budget")
                reported_output = (
                    (turn.usage.get("output_tokens") or 0)
                    if turn.output_tokens_include_reasoning
                    else (turn.usage.get("output_tokens") or 0)
                    + (turn.usage.get("thinking_tokens") or 0)
                )
                if reported_output > output_tokens:
                    raise BudgetStop("reported_output_budget")
                if not final:
                    contents.append(turn.content)
                    if turn.text:
                        hypotheses += "\n" + turn.text
                if turn.calls:
                    if final:
                        raise BudgetStop("unexpected_final_function_call")
                    current = self.meta.status(identity)
                    if len(turn.calls) > current["tool_limit"] - current["tool_count"]:
                        raise BudgetStop("tool_budget")
                    responses = []
                    for call in turn.calls:
                        if call.provider_call_id:
                            if call.provider_call_id in requested_ids:
                                raise BudgetStop("duplicate_function_id")
                            requested_ids.add(call.provider_call_id)
                        if len(call.name) > 128 or len(canonical(call.arguments).encode()) > 16384:
                            raise BudgetStop("malformed_function_call")
                        if policy is not None and request_key(call) in host_queries:
                            raise BudgetStop("repeated_tool_request")
                        host_queries.add(request_key(call))
                        response = await self.retrieve(
                            identity, call, deadline, captures, evidence, origin="model"
                        )
                        responses.append(model_evidence(response))
                    contents.append(active_provider.results(turn.calls, responses))
                    continue
                if not final:
                    if turn.finish_reason.endswith("MAX_TOKENS"):
                        raise BudgetStop("gathering_truncated")
                    if policy is not None:
                        raise BudgetStop("framework_evidence_incomplete")
                    # Readiness/hypotheses are untrusted text, never a final diagnosis.
                    synthesizing = True
                    continue
                if reference_contract:
                    from custodian.agent.diagnostic import FactCatalog, parse_proposal, translate

                    catalog = FactCatalog(captures)
                translated = None
                try:
                    if turn.finish_reason.endswith("MAX_TOKENS"):
                        raise DraftRejected(
                            [
                                issue(
                                    "invalid_json",
                                    "truncated_draft",
                                    [],
                                    "Return shorter complete JSON within the total output ceiling.",
                                )
                            ]
                        )
                    raw_draft = turn.text
                    if reference_contract:
                        if len(turn.text.encode()) > 24000:
                            raise DraftRejected(
                                [
                                    issue(
                                        "diagnostic_contract",
                                        "proposal_size",
                                        [],
                                        "Maximum proposal size is 24000 UTF-8 bytes.",
                                    )
                                ]
                            )
                        try:
                            proposal = parse_proposal(turn.text, catalog, job["context"])
                            translated = translate(proposal, catalog, job["context"])
                        except ValidationError as error:
                            raise DraftRejected(
                                [
                                    issue(
                                        "diagnostic_contract",
                                        item["type"],
                                        list(item["loc"]),
                                        "Correct this field using its declared type and bounds. "
                                        + item["msg"][:200]
                                        + " "
                                        + "State limitations honestly and use retrieved catalog "
                                        "references for supported claims.",
                                    )
                                    for item in error.errors(include_input=False, include_url=False)
                                ]
                            ) from None
                        raw_draft = translated.model_dump_json()
                    draft, claims = validate_draft(
                        raw_draft,
                        evidence,
                        foreign_evidence=lambda refs: self.meta.foreign_evidence(identity, refs),
                    )
                except DraftRejected as error:
                    if reference_contract:
                        self.meta.record_model_diagnostic(
                            identity,
                            request,
                            turn.text,
                            catalog.data,
                            translated.model_dump(mode="json") if translated is not None else None,
                            error.issues,
                            bindings=catalog.observations(job["context"]),
                        )
                    if reference_contract:
                        from custodian.agent.diagnostic import repair_hypotheses

                        previous_hypotheses = repair_hypotheses(turn.text)
                    repair_errors = error.issues
                    self.meta.trace(
                        identity,
                        "draft_rejected",
                        {
                            "request_id": request,
                            "errors": repair_errors,
                            "repair_attempt": repair_used,
                        },
                    )
                    if repair_used:
                        raise BudgetStop("invalid_draft") from None
                    repair_used = True
                    # Do not repeat arbitrary provider output or validation input in prompts/audit.
                    continue
                if reference_contract:
                    self.meta.record_model_diagnostic(
                        identity,
                        request,
                        turn.text,
                        catalog.data,
                        draft.model_dump(mode="json"),
                        [],
                        bindings=catalog.observations(job["context"]),
                    )
                if retained_partial is not None and draft.outcome == "inconclusive":
                    await self.complete(
                        identity, "draft_complete", "retained_partial_diagnosis", *retained_partial
                    )
                    return
                if policy is not None and draft.outcome == "candidate":
                    from custodian.evidence.causal import assess_draft
                    from custodian.evidence.ledger import load_snapshot

                    with self.meta.connect() as conn:
                        captured = load_snapshot(identity, conn)
                    check_deadline = min(deadline, time.monotonic() + 3)

                    def check_residual_deadline(check_deadline: float = check_deadline) -> None:
                        if time.monotonic() >= check_deadline:
                            raise BudgetStop("residual_verification_deadline")

                    checked = assess_draft(draft, captured, check=check_residual_deadline)
                    supported = checked.selection.selected_key is not None or any(
                        s.selected_key is not None for s in checked.additional_selections
                    )
                    selected_keys = {
                        s.selected_key
                        for s in (checked.selection, *checked.additional_selections)
                        if s.selected_key is not None
                    }
                    qualified_causes: set[tuple[str, str, str]] = {
                        (
                            c.component_id,
                            c.mechanism_code,
                            str(
                                c.symptom_metric_id
                                or job["context"]["signal"]["metric_source_ids"].get("metric_id")
                            ),
                        )
                        for c in draft.candidates
                        if c.candidate_key in selected_keys
                    }
                    self.meta.trace(
                        identity,
                        "residual_assessment",
                        {
                            "supported": supported,
                            "residuals": list(checked.residuals),
                            "repair_used": repair_used,
                        },
                    )
                    if retained_partial is not None and not retained_causes <= qualified_causes:
                        await self.complete(
                            identity,
                            "draft_complete",
                            "retained_partial_diagnosis",
                            *retained_partial,
                        )
                        return
                    if (
                        supported
                        and any(
                            r["reason"] == "unexplained_measured_anomaly" for r in checked.residuals
                        )
                        and not repair_used
                        and deadline - time.monotonic() > provider_timeout + 5
                    ):
                        retained_partial = (draft.model_dump(mode="json"), claims)
                        retained_causes = qualified_causes
                        repair_used = True
                        repair_errors = [
                            issue(
                                "causal_residual",
                                "unexplained_captured_anomaly",
                                ["hypotheses"],
                                "Preserve supported selections. Independently assess residual "
                                + ", ".join(sorted({r["metric_name"] for r in checked.residuals}))
                                + ". Use coexisting only with its own complete causal support. "
                                "Otherwise retain the partial conclusion "
                                "and explicit missing evidence.",
                            )
                        ]
                        if reference_contract:
                            from custodian.agent.diagnostic import repair_hypotheses

                            previous_hypotheses = repair_hypotheses(turn.text)
                        continue
                state = "draft_complete" if draft.outcome == "candidate" else "inconclusive"
                await self.guarded(
                    self.complete(
                        identity, state, "draft_validated", draft.model_dump(mode="json"), claims
                    ),
                    identity,
                    deadline,
                )
                return
        except asyncio.CancelledError:
            self.meta.finish(identity, "interrupted", "cancelled")
            raise
        except BudgetStop as error:
            self.meta.trace(identity, "budget_or_provider_stop", {"code": error.code})
            if retained_partial is not None and error.code != "cancelled":
                await self.complete(
                    identity, "draft_complete", "retained_partial_diagnosis", *retained_partial
                )
                return
            terminal_draft = None
            if policy is not None:
                terminal_draft = inconclusive(error.code).model_dump(mode="json")
                terminal_draft["missing_evidence"].extend(
                    "Host collection missing " + item
                    for item in readiness(job["context"], captures).missing
                )
            self.meta.finish(identity, "inconclusive", error.code, terminal_draft)
        except Exception:
            self.meta.finish(identity, "interrupted", "implementation_or_storage_error")
            raise
