"""Bounded synthesis and host feedback through the shared provider quota ledger."""

import asyncio
import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from pydantic import ValidationError

from custodian.agent.budget import Budget, BudgetStop
from custodian.agent.execution import Execution
from custodian.agent.loop import compact_packet, context_estimate
from custodian.agent.provider import (
    InvestigationProvider,
    ProviderError,
    ProviderTurn,
    build_investigation_provider,
)
from custodian.agent.recovery import fallback_execution, retry_delay
from custodian.agent.tools import canonical
from custodian.config import Settings
from custodian.db.metadata import InvestigationError, Metadata
from custodian.db.remediation import RecommendationStore
from custodian.remediation.contracts import (
    Recommendation,
    RecommendationContext,
)
from custodian.remediation.engine import SYSTEM, build_packet, compile_selection, validate_draft
from custodian.security import mask

REJECTION_CODES = frozenset(
    {
        "unsupported_evidence",
        "unsupported_target",
        "unsupported_target_evidence",
        "unsupported_patch_context",
        "unsupported_target_literal",
        "unsupported_code_context",
        "incomplete_intervention",
        "missing_target_information",
        "blank_or_oversized_condition",
        "invalid_recommendation_output",
        "unsupported_intervention",
        "unsupported_validation_reference",
        "semantic_unverified_requirement",
        "semantic_operand_binding",
        "semantic_nonviolating_operand",
        "semantic_invalid_correction",
        "semantic_patch_unverified",
        "semantic_intervention_unverified",
        "semantic_correction_missing",
        "semantic_rollback_unverified",
        "semantic_requirement_change_unauthorized",
        "semantic_rollback_violates_requirement",
        "semantic_alternative_unverified",
    }
)


def error_code(error: Exception) -> str:
    if isinstance(error, (ProviderError, BudgetStop)):
        return error.code
    if isinstance(error, TimeoutError):
        return "provider_timeout"
    return str(error) if str(error) in REJECTION_CODES else "invalid_or_unsupported_proposal"


def remaining(meta: Metadata, attempt: UUID) -> float:
    with meta.connect() as conn:
        row = conn.execute(
            "SELECT deadline_at FROM app.recommendation_attempts WHERE attempt_id=%s", (attempt,)
        ).fetchone()
    if not row:
        raise BudgetStop("inactive_recommendation")
    return float((row["deadline_at"] - datetime.now(UTC)).total_seconds()) - 5


async def synthesis(
    settings: Settings,
    meta: Metadata,
    budget: Budget,
    provider: InvestigationProvider,
    attempt: UUID,
    packet: str,
    counted_inputs: dict[tuple[str, str], int] | None = None,
) -> tuple[UUID, ProviderTurn]:
    provider_id = getattr(provider, "provider_id", settings.default_provider)
    contents = [provider.user(packet)]
    estimate = context_estimate(
        contents,
        SYSTEM,
        with_tools=False,
        output_tokens=settings.synthesis_max_output_tokens,
        provider=provider,
    )
    counter = getattr(provider, "count_tokens", None) if provider.mode == "live" else None
    cache_key = (provider_id, packet)
    counted = counted_inputs is not None and cache_key in counted_inputs
    if counted and counted_inputs is not None:
        estimate = counted_inputs[cache_key]
    if estimate > settings.max_context_tokens and (
        not callable(counter)
        or estimate
        > min(2 * settings.max_context_tokens, settings.provider_caps(provider_id)["tpm_cap"])
    ):
        raise BudgetStop("context_budget")
    while True:
        try:
            if estimate > settings.max_context_tokens and not counted:
                assert callable(counter)
                count_request = budget.reserve(
                    None,
                    settings.max_context_tokens,
                    operation="count_tokens",
                    purpose="recommendation",
                    recommendation_attempt=attempt,
                    provider_id=provider_id,
                )
                try:
                    timeout = min(5.0, remaining(meta, attempt))
                    if timeout <= 0:
                        raise BudgetStop("deadline")
                    count = await asyncio.wait_for(
                        counter(
                            contents,
                            SYSTEM,
                            final=True,
                            timeout=timeout,
                            output_tokens=settings.synthesis_max_output_tokens,
                        ),
                        timeout=timeout,
                    )
                    if type(count) is not int or count <= 0:
                        raise BudgetStop("invalid_complete_count")
                except BaseException as error:
                    budget.result(
                        count_request,
                        "error",
                        error=error_code(error)
                        if isinstance(error, Exception)
                        else "interrupted_dispatch",
                    )
                    raise
                budget.result(
                    count_request,
                    "ok",
                    payload={"counted_input_tokens": count, "complete_request": True},
                )
                estimate = (count * 11 + 9) // 10 + 512
                counted = True
                if estimate > settings.max_context_tokens:
                    raise BudgetStop("context_budget")
                if counted_inputs is not None:
                    counted_inputs[cache_key] = estimate
            request = budget.reserve(
                None,
                estimate,
                purpose="recommendation",
                synthesis=True,
                counted=counted,
                recommendation_attempt=attempt,
                provider_id=provider_id,
            )
            break
        except BudgetStop as error:
            delay = error.retry_after_sec
            if delay is None or delay + 1 >= remaining(meta, attempt):
                raise
            await asyncio.sleep(max(0.05, delay))
    try:
        with meta.connect() as conn:
            row = conn.execute(
                "SELECT output_reserved FROM app.provider_requests WHERE request_id=%s", (request,)
            ).fetchone()
        assert row
        timeout = min(settings.provider_request_timeout_sec, remaining(meta, attempt))
        if timeout <= 0:
            raise BudgetStop("deadline")
        turn = await asyncio.wait_for(
            provider.generate(
                contents,
                SYSTEM,
                final=True,
                timeout=timeout,
                output_tokens=row["output_reserved"],
            ),
            timeout=timeout,
        )
        budget.result(
            request,
            "ok",
            usage=turn.usage,
            cost_usd=turn.cost_usd,
            cost_source=turn.cost_source,
            payload={"finish_reason": turn.finish_reason, "rate_headers": turn.rate_limit_headers},
        )
        if (turn.usage.get("input_tokens") or 0) > settings.max_context_tokens:
            raise BudgetStop("reported_context_budget")
        output = (turn.usage.get("output_tokens") or 0) + (
            0 if turn.output_tokens_include_reasoning else turn.usage.get("thinking_tokens") or 0
        )
        if output > row["output_reserved"]:
            raise BudgetStop("reported_output_budget")
        return request, turn
    except asyncio.CancelledError:
        budget.result(request, "error", error="interrupted_dispatch")
        raise
    except (ProviderError, BudgetStop, ValueError, TimeoutError) as error:
        budget.result(
            request,
            "error",
            error=error_code(error),
            payload={
                "message": error.message,
                "status_code": error.status_code,
                "category": error.category,
                "rate_limit_headers": error.rate_limit_headers,
            }
            if isinstance(error, ProviderError)
            else {},
        )
        raise


async def generate(
    settings: Settings,
    context: RecommendationContext,
    principal: str,
    idempotency_key: UUID,
    *,
    execution: Execution | None = None,
    provider: InvestigationProvider | None = None,
) -> Recommendation:
    meta, store = Metadata(settings), RecommendationStore(settings)
    execution = execution or Execution.resolve(
        meta,
        provider_id=settings.default_provider,
        fallback_enabled=settings.provider_fallback_enabled,
        fallback_provider=settings.provider_fallback_provider,
    )
    with meta.runner_lock() as acquired:
        if not acquired:
            raise InvestigationError("recommendation_runner_busy")
        attempt, created = store.admit(context, principal, idempotency_key, execution)
        prior = store.existing(attempt, context.investigation_id, principal)
        if prior:
            return prior
        if not created:
            return store.complete(attempt, None, "abstain", "interrupted_attempt")
        if context.outcome == "dismissed":
            return store.complete(attempt, None, "no_change", "host_verified_healthy_dismissal")
        if context.outcome != "diagnosed":
            return store.complete(
                attempt, None, "needs_investigation", "host_diagnosis_inconclusive"
            )
        budget = Budget(settings, execution)
        feedback: str | None = None
        missing_fields: list[str] = []
        retry_used = repair_used = transition_used = False
        active_execution = execution
        counted_inputs: dict[tuple[str, str], int] = {}
        for _ in range(settings.provider_max_retries + 3):
            candidate: dict[str, Any] | None = None
            request: UUID | None = None
            try:
                provider = provider or build_investigation_provider(
                    settings, active_execution.provider_id, active_execution
                )
                if provider.mode != settings.provider_mode:
                    raise BudgetStop("provider_mode_mismatch")
                packet = json.loads(
                    build_packet(context, select_interventions=provider.mode == "live")
                )
                if hasattr(provider, "response_schema"):
                    provider.response_schema = packet["output_contract"]["schema"]
                if feedback:
                    packet["host_repair"] = {
                        "error_code": feedback,
                        "missing_required_fields": missing_fields,
                        "instruction": (
                            "Regenerate the complete object. Cite only exact supplied references. "
                            "Remove placeholder references and unsupported identifiers. "
                            "If complete source "
                            "is unavailable, describe only the minimal intervention "
                            "in plain language. "
                            "Omit replacement code, new predicates and invented whitelists. "
                            "List missing information and preserve unrelated guards."
                        ),
                    }
                wire_packet = (
                    compact_packet(packet)
                    if provider.mode == "live" and active_execution.provider_id == "gemini"
                    else canonical(packet)
                )
                request, turn = await synthesis(
                    settings, meta, budget, provider, attempt, wire_packet, counted_inputs
                )
                if (
                    turn.calls
                    or len(turn.text.encode()) > 65536
                    or turn.finish_reason.endswith("MAX_TOKENS")
                ):
                    raise ValueError("invalid_recommendation_output")
                decoded = mask(json.loads(turn.text))
                if not isinstance(decoded, dict):
                    raise ValueError("invalid_recommendation_output")
                candidate = decoded
                proposal = compile_selection(context, candidate)
                proposal = validate_draft(context, proposal)
                store.record_candidate(attempt, request, candidate, "grounding_checked")
                return store.complete(
                    attempt, proposal, proposal.disposition, "model_proposal_grounding_checked"
                )
            except asyncio.CancelledError:
                store.complete(attempt, None, "abstain", "interrupted_dispatch")
                raise
            except (ProviderError, BudgetStop, ValueError, TimeoutError) as error:
                code = error_code(error)
                if isinstance(error, ProviderError) and error.diagnostic_output:
                    # Provider-rejected public JSON is retained as an unverified candidate.
                    # Missing substantive fields are requested from the model, never filled.
                    try:
                        rejected = mask(json.loads(error.diagnostic_output))
                        if isinstance(rejected, dict):
                            with meta.connect() as conn:
                                row = conn.execute(
                                    "SELECT request_id FROM app.provider_requests "
                                    "WHERE recommendation_attempt=%s "
                                    "ORDER BY requested_at DESC LIMIT 1",
                                    (attempt,),
                                ).fetchone()
                            if row:
                                request, candidate = row["request_id"], rejected
                            try:
                                compile_selection(context, rejected)
                            except ValidationError as invalid:
                                missing_fields = [
                                    str(issue["loc"][0])
                                    for issue in invalid.errors()
                                    if issue["type"] == "missing" and issue["loc"]
                                ]
                            except ValueError:
                                pass
                    except (ValueError, TypeError):
                        pass
                if request and candidate is not None:
                    store.record_candidate(attempt, request, candidate, code)
                retryable = isinstance(error, ValueError) and not isinstance(error, BudgetStop)
                if isinstance(error, ProviderError):
                    retryable = error.retryable or error.code in {
                        "provider_output_invalid",
                        "provider_output_truncated",
                    }
                if isinstance(error, TimeoutError) or (
                    isinstance(error, ProviderError) and error.retryable
                ):
                    failure = (
                        error
                        if isinstance(error, ProviderError)
                        else ProviderError(
                            "provider_timeout", "Provider exceeded the bounded response deadline."
                        )
                    )
                    try:
                        target = fallback_execution(
                            settings, meta, execution, failure, used=transition_used
                        )
                    except ValueError:
                        target = None
                    if target is not None and remaining(meta, attempt) > 5:
                        store.recovery_event(
                            attempt,
                            "recommendation_provider_transition",
                            {
                                "from_provider": active_execution.provider_id,
                                "to_provider": target.provider_id,
                                "reason": failure.category,
                            },
                        )
                        transition_used = True
                        active_execution = target
                        # Keep the original execution for aggregate per-attempt accounting.
                        # Budget.reserve validates the persisted fallback policy and target scope.
                        provider = build_investigation_provider(
                            settings, target.provider_id, target
                        )
                        continue
                    delay = retry_delay(failure, remaining(meta, attempt))
                    if retry_used or not settings.provider_max_retries or delay is None:
                        return store.complete(attempt, None, "abstain", code)
                    retry_used = True
                    store.recovery_event(
                        attempt,
                        "recommendation_provider_retry",
                        {
                            "provider_id": active_execution.provider_id,
                            "error_code": failure.code,
                            "delay_sec": delay,
                        },
                    )
                    await asyncio.sleep(delay)
                    # A transport failure supplies no draft to repair.
                    continue
                if repair_used or not retryable:
                    return store.complete(attempt, None, "abstain", code)
                repair_used = True
                feedback = code
        raise AssertionError("bounded recommendation loop exhausted without a result")
