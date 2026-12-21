"""Temporary quota pressure is handled by reservation waits, not readiness."""

import pytest
from custodian.agent.loop import synthesis_reason


def decide(**changes: object) -> str | None:
    args = dict(
        ready=False,
        remaining_requests=7,
        gathering_cost=2,
        final_reserve=4,
        remaining_tools=6,
        remaining_seconds=280.0,
        provider_timeout=60.0,
        query_seconds=2.0,
        context_fits=True,
    )
    return synthesis_reason(**(args | changes))


def test_retained_rpm_trigger_does_not_close_gathering() -> None:
    # Three rolling requests out of five with material gathering still requested.
    for rpm in (0, 3, 5):
        assert decide() is None, rpm


@pytest.mark.parametrize(
    "changes,reason",
    [
        ({"ready": True}, "model_ready"),
        ({"remaining_requests": 5}, "reserve_final_and_repair"),
        ({"remaining_tools": 0}, "tool_limit"),
        ({"remaining_seconds": 122.0}, "time_reserve"),
        ({"context_fits": False}, "context_bound"),
    ],
)
def test_material_resource_stops_remain(changes: dict, reason: str) -> None:
    assert decide(**changes) == reason


def test_exact_resources_allow_meaningful_gathering_with_repair_reserve() -> None:
    assert decide(remaining_requests=6) is None
    assert decide(remaining_requests=3, gathering_cost=1, final_reserve=2) is None
