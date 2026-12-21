"""Deterministic reservation waits. Container execution disables external networking."""

from __future__ import annotations

import asyncio
import time
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from custodian.agent.budget import BudgetStop
from custodian.agent.loop import InvestigationLoop


def loop_with_budget(*results: object) -> InvestigationLoop:
    loop = InvestigationLoop.__new__(InvestigationLoop)
    loop.budget = SimpleNamespace(reserve=Mock(side_effect=list(results)))
    loop.meta = SimpleNamespace(
        trace=Mock(), status=Mock(return_value={"cancel_requested": False, "state": "running"})
    )
    return loop


@pytest.mark.parametrize(
    "operation,counted", [("generate", False), ("generate", True), ("count_tokens", False)]
)
@pytest.mark.parametrize("reason", ["tpm_budget", "rpm_budget"])
async def test_wait_retries_only_reservation(operation: str, counted: bool, reason: str) -> None:
    request, job = uuid4(), uuid4()
    loop = loop_with_budget(BudgetStop(reason, retry_after_sec=0.01), request)
    result = await loop.reserve(
        job, 12000, time.monotonic() + 1, operation=operation, counted=counted
    )
    assert result == request
    assert loop.budget.reserve.call_count == 2
    assert loop.budget.reserve.call_args.kwargs == {
        "operation": operation,
        "counted": counted,
        "synthesis": False,
    }
    assert loop.meta.trace.call_args.args[1] == "provider_capacity_wait"


async def test_each_expiry_is_rechecked_without_extending_deadline() -> None:
    request = uuid4()
    loop = loop_with_budget(
        BudgetStop("tpm_budget", retry_after_sec=0.01),
        BudgetStop("tpm_budget", retry_after_sec=0.01),
        request,
    )
    assert await loop.reserve(uuid4(), 24000, time.monotonic() + 1) == request
    assert loop.meta.trace.call_count == 2


async def test_wait_that_cannot_fit_stops_before_sleep() -> None:
    loop = loop_with_budget(BudgetStop("tpm_budget", retry_after_sec=60))
    start = time.monotonic()
    with pytest.raises(BudgetStop, match="deadline"):
        await loop.reserve(uuid4(), 24000, start + 0.1)
    assert time.monotonic() - start < 0.1
    assert loop.budget.reserve.call_count == 1
    assert loop.meta.trace.call_args.args[1] == "provider_capacity_wait_refused"


@pytest.mark.parametrize(
    "reason",
    ["provider_daily_reserve", "request_budget", "rpm_budget", "context_budget", "cancelled"],
)
async def test_non_tpm_denials_do_not_wait(reason: str) -> None:
    loop = loop_with_budget(BudgetStop(reason))
    with pytest.raises(BudgetStop, match=reason):
        await loop.reserve(uuid4(), 12000, time.monotonic() + 1)
    assert loop.budget.reserve.call_count == 1
    loop.meta.trace.assert_not_called()


async def test_impossible_tpm_reservation_does_not_wait() -> None:
    loop = loop_with_budget(BudgetStop("tpm_budget"))
    with pytest.raises(BudgetStop, match="tpm_budget"):
        await loop.reserve(uuid4(), 24000, time.monotonic() + 1)
    assert loop.budget.reserve.call_count == 1


async def test_cancel_requested_during_wait() -> None:
    loop = loop_with_budget(BudgetStop("tpm_budget", retry_after_sec=1))
    loop.meta.status.return_value["cancel_requested"] = True
    with pytest.raises(BudgetStop, match="cancelled"):
        await loop.reserve(uuid4(), 24000, time.monotonic() + 2)
    assert loop.budget.reserve.call_count == 1


async def test_task_cancellation_drains_wait() -> None:
    loop = loop_with_budget(BudgetStop("tpm_budget", retry_after_sec=1))
    task = asyncio.create_task(loop.reserve(uuid4(), 24000, time.monotonic() + 2))
    await asyncio.sleep(0)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert loop.budget.reserve.call_count == 1


@pytest.mark.parametrize(
    "weights,expiries,started_at,expected_waits",
    [([3829, 14453, 12673], [60, 61, 62], 14.811, 2), ([24000, 3824], [60, 65], 10.441, 1)],
)
async def test_retained_tpm_stops_fit_original_deadline_in_virtual_replay(
    monkeypatch: pytest.MonkeyPatch,
    weights: list[int],
    expiries: list[int],
    started_at: float,
    expected_waits: int,
) -> None:
    # Deterministic replay of retained ledger amounts, never live model evidence.
    clock = SimpleNamespace(now=started_at)
    request = uuid4()
    loop = loop_with_budget()

    def reserve(*args: object, **kwargs: object) -> object:
        active = [
            (tokens, expiry)
            for tokens, expiry in zip(weights, expiries, strict=True)
            if expiry > clock.now
        ]
        if sum(tokens for tokens, _ in active) + 24000 > 50000:
            raise BudgetStop(
                "tpm_budget", retry_after_sec=min(expiry for _, expiry in active) - clock.now
            )
        return request

    async def elapse(awaitable: object, *args: object) -> None:
        awaitable.close()
        clock.now += loop.meta.trace.call_args.args[2]["wait_sec"]

    monkeypatch.setattr("custodian.agent.loop.time", SimpleNamespace(monotonic=lambda: clock.now))
    loop.budget.reserve = Mock(side_effect=reserve)
    loop.guarded = elapse
    assert await loop.reserve(uuid4(), 24000, 85, operation="count_tokens") == request
    assert clock.now < 85
    assert loop.meta.trace.call_count == expected_waits


async def test_daily_allowance_is_rechecked_after_wait() -> None:
    loop = loop_with_budget(
        BudgetStop("tpm_budget", retry_after_sec=0.01), BudgetStop("provider_daily_reserve")
    )
    with pytest.raises(BudgetStop, match="provider_daily_reserve"):
        await loop.reserve(uuid4(), 24000, time.monotonic() + 1)
    assert loop.budget.reserve.call_count == 2


@pytest.mark.parametrize("job_seconds", [90, 300])
@pytest.mark.parametrize(
    "gather_input,synthesis_input,repair_input,output_seconds,expected",
    [
        (10080, 12799, 13485, 5.8, "complete"),
        (9917, 9954, 13485, 5.8, "complete"),
        (9917, 9954, 10080, 14.8, "complete"),
        (10080, 12799, 13485, 14.8, "deadline"),
    ],
)
async def test_retained_t01_synthesis_and_repair_schedule_fits_budget(
    monkeypatch, gather_input, synthesis_input, repair_input, output_seconds, expected, job_seconds
):
    # Deterministic timing replay, not a live provider latency guarantee.
    deadline = job_seconds - 5
    expected = "complete" if job_seconds == 300 else expected
    clock = SimpleNamespace(now=0.0, ledger=[])
    loop = loop_with_budget()

    def reserve(job, estimate, *, operation="generate", counted=False, synthesis=False):
        reserved = estimate if counted else 24000
        active = [row for row in clock.ledger if row[0] + 60 > clock.now]
        if len(active) >= 5:
            raise BudgetStop(
                "rpm_budget", retry_after_sec=min(row[0] + 60 for row in active) - clock.now
            )
        if sum(row[1] for row in active) + reserved > 50000:
            raise BudgetStop(
                "tpm_budget", retry_after_sec=min(row[0] + 60 for row in active) - clock.now
            )
        clock.ledger.append([clock.now, reserved])
        return len(clock.ledger) - 1

    async def elapse(awaitable, *args):
        awaitable.close()
        clock.now += loop.meta.trace.call_args.args[2]["wait_sec"]

    monkeypatch.setattr("custodian.agent.loop.time", SimpleNamespace(monotonic=lambda: clock.now))
    loop.budget.reserve = reserve
    loop.guarded = elapse
    # The counts are measured full requests, with the unchanged rounding/margin.
    # Times round up the retained T01 turns and accepted complete-contract synthesis.
    gather_reserved = (gather_input * 11 + 9) // 10 + 512
    synthesis_reserved = (synthesis_input * 11 + 9) // 10 + 512
    repair_reserved = (repair_input * 11 + 9) // 10 + 512
    stages = [
        ("generate", 3833, 3833, 7.4, False),
        ("count_tokens", 24000, gather_reserved, 0.7, False),
        ("generate", gather_reserved, gather_input, 8.8, True),
        ("count_tokens", 24000, synthesis_reserved, 0.7, False),
        ("generate", synthesis_reserved, synthesis_input, output_seconds, True),
        ("count_tokens", 24000, repair_reserved, 0.7, False),
        ("generate", repair_reserved, repair_input, output_seconds, True),
    ]

    async def replay():
        for operation, estimate, charged, duration, counted in stages:
            index = await loop.reserve(
                uuid4(), estimate, deadline, operation=operation, counted=counted
            )
            # Model the existing provider timeout clipped to the remaining job time.
            if clock.now + duration >= deadline:
                clock.now = deadline
                raise BudgetStop("deadline")
            clock.now += duration
            clock.ledger[index][1] = charged

    if expected == "deadline":
        with pytest.raises(BudgetStop, match="deadline"):
            await replay()
    else:
        await replay()
        assert clock.now < deadline
    assert len(clock.ledger) <= 7 <= 8
    assert 11 - len(clock.ledger) >= 4  # Development allowance excludes demo reserve.
