"""Deterministic recommendation counting boundaries. No external provider calls."""

from contextlib import contextmanager
from types import SimpleNamespace
from uuid import uuid4

import pytest
from custodian.agent.budget import BudgetStop
from custodian.agent.provider import ProviderTurn
from custodian.config import Settings
from custodian.remediation.service import synthesis


@pytest.mark.parametrize(
    "estimate,count,accepted,requires_count",
    [
        (15000, 1000, True, True),
        (15000, 10000, False, True),
        (15000, 0, False, True),
        (21000, 1000, False, False),
        (5000, 1000, True, False),
    ],
)
async def test_oversized_byte_estimate_requires_accounted_complete_count(
    monkeypatch, estimate, count, accepted, requires_count
):
    reservations, results, counted_requests, generated_requests = [], [], [], []
    settings = Settings(_env_file=None, max_context_tokens=10000)
    monkeypatch.setattr("custodian.remediation.service.context_estimate", lambda *a, **k: estimate)
    monkeypatch.setattr("custodian.remediation.service.remaining", lambda *a: 60.0)

    def reserve(job, estimate, **kwargs):
        reservations.append((estimate, kwargs))
        return uuid4()

    @contextmanager
    def connect():
        yield SimpleNamespace(
            execute=lambda *a: SimpleNamespace(fetchone=lambda: {"output_reserved": 4096})
        )

    class Provider:
        mode = "live"

        def user(self, text):
            return {"user": text}

        async def count_tokens(self, contents, system, **kwargs):
            counted_requests.append((contents, system, kwargs))
            return count

        async def generate(self, contents, system, **kwargs):
            generated_requests.append((contents, system, kwargs))
            return ProviderTurn(content={}, text="{}")

    budget = SimpleNamespace(reserve=reserve, result=lambda *a, **k: results.append((a, k)))
    invocation = synthesis(
        settings, SimpleNamespace(connect=connect), budget, Provider(), uuid4(), "complete packet"
    )
    if accepted:
        await invocation
        assert len(generated_requests) == 1
        if requires_count:
            assert generated_requests[0][:2] == counted_requests[0][:2]
            assert reservations[1][0] == 1612
        assert reservations[-1][1]["counted"] is requires_count
    else:
        with pytest.raises(BudgetStop):
            await invocation
        assert not generated_requests
    assert len(counted_requests) == int(requires_count)
    if requires_count:
        assert reservations[0][1]["operation"] == "count_tokens"
        assert reservations[0][1]["purpose"] == "recommendation"
        assert reservations[0][1]["recommendation_attempt"] is not None
        assert counted_requests[0][2]["final"] is True
        assert counted_requests[0][2]["timeout"] <= 5
    assert bool(results) is (accepted or requires_count)
