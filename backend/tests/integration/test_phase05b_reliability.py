"""Phase 05A defect regressions in disposable PostgreSQL, scripted providers only."""

import json
from typing import Any
from uuid import uuid4

import pytest
from custodian.agent.provider import ProviderError, ProviderTurn
from custodian.db.approvals import ApprovalStore
from custodian.db.assessments import AssessmentStore
from custodian.db.metadata import Metadata
from custodian.main import create_app
from custodian.remediation.approval_contracts import CreatePackage
from custodian.remediation.context import load_imported_context
from custodian.remediation.service import generate
from fastapi.testclient import TestClient
from test_approval_workflow import request_for
from test_imported_investigation import ImportedScript
from test_phase04 import Scripted
from test_phase04 import prepared as prepared
from test_phase05 import verified as verified
from test_platform import migrated as migrated
from test_platform import sim as sim
from test_platform import ticks
from test_remediation import Advice, imported

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    "failure,expected_code",
    [
        (None, "verification_inconclusive"),
        ("permanent", "provider_error"),
        ("json", "invalid_draft"),
    ],
)
@pytest.mark.parametrize("verification_expired", [False, True])
async def test_native_terminal_status_distinguishes_abstention_from_technical_stops(
    verified, monkeypatch, failure, expected_code, verification_expired
):
    from custodian.evidence.report import VerificationExpired
    from custodian.monitor.coordinator import run_once

    if verification_expired:
        # Explicitly simulated verifier expiry, separate from the scripted provider.
        def expired(*_args, **_kwargs):
            raise VerificationExpired()

        monkeypatch.setattr("custodian.evidence.report.verify_draft", expired)
        if failure is None:
            expected_code = "verification_deadline_or_cancelled"
    settings, incident = verified
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    await run_once(settings, job, Scripted(failure=failure))
    status = meta.status(job)
    assert status["state"] == "inconclusive"
    assert status["termination_code"] == expected_code


class FailedImported(ImportedScript):
    async def generate(self, *args: Any, **kwargs: Any) -> ProviderTurn:
        self.turns += 1
        raise ProviderError("provider_bad_request", "SCRIPTED schema failure", status_code=400)


async def test_provider_error_reaches_inert_package_and_authenticated_escalation(prepared):
    settings, _ = prepared
    job, identifier = await imported(settings, FailedImported())
    context = load_imported_context(Metadata(settings), job, identifier)
    assert context.outcome == "inconclusive"
    assert "provider_bad_request" in context.limitations
    advice = Advice()
    rec = await generate(settings, context, str(identifier), uuid4(), provider=advice)
    assert rec.disposition == "needs_investigation" and advice.turns == 0
    assessment = AssessmentStore(settings).generate(rec.recommendation_id, job, str(identifier))
    package = ApprovalStore(settings).create(
        CreatePackage(
            recommendation_id=rec.recommendation_id,
            assessment_id=assessment.assessment_id,
            expected_previous_package_id=None,
        ),
        job,
        str(identifier),
    )
    assert package.status == "not_applied"
    with TestClient(create_app(settings)) as client:
        client.cookies.set("custodian_judge_session", f"test-remediation-{identifier}")
        base = f"/api/v1/judge/investigations/{job}/approval-packages/{package.package_id}"
        assert (
            client.post(
                base + "/decisions", json=request_for(package).model_dump(mode="json")
            ).status_code
            == 409
        )
        decision = request_for(
            package,
            decision="request_investigation",
            additional_questions=["Obtain the missing provider evidence."],
        )
        response = client.post(base + "/decisions", json=decision.model_dump(mode="json"))
        assert response.status_code == 200, response.text
        assert response.json()["actor"]["qualification"] == "authenticated_test"
        assert response.json()["status"] == "not_applied"
        assert client.get(base + "/export.json").status_code == 200
        assert client.get(base + "/export.md").status_code == 200


async def test_generated_tool_error_has_one_counted_recovery_and_full_roster(prepared):
    class Repairable(ImportedScript):
        def __init__(self):
            super().__init__()
            self.failed = False

        async def generate(self, *args: Any, **kwargs: Any) -> ProviderTurn:
            if not self.failed:
                self.failed = True
                raise ProviderError(
                    "provider_output_invalid", "SCRIPTED invalid /kind", status_code=400
                )
            return await super().generate(*args, **kwargs)

    settings, _ = prepared
    provider = Repairable()
    job, identifier = await imported(settings, provider)
    context = load_imported_context(Metadata(settings), job, identifier)
    assert context.outcome == "diagnosed"
    with Metadata(settings).connect() as conn:
        rows = conn.execute(
            "SELECT r.status,r.error_code FROM app.provider_results r "
            "JOIN app.provider_requests q USING(request_id) WHERE q.investigation_id=%s "
            "ORDER BY q.requested_at",
            (job,),
        ).fetchall()
    assert rows[0]["error_code"] == "provider_output_invalid"
    assert rows[-1]["status"] == "ok" and len(rows) == 2


async def test_intrinsically_oversized_gathering_uses_counted_roster_before_synthesis(prepared):
    class Oversized(ImportedScript):
        provider_id = "groq"

        def estimate_tokens(self, *_args, **kwargs):
            return 100 if kwargs["final"] else 7000

    settings, _ = prepared
    job, identifier = await imported(settings, Oversized())
    meta = Metadata(settings)
    assert load_imported_context(meta, job, identifier).outcome == "diagnosed"
    assert meta.status(job)["request_count"] == 1
    assert 0 < meta.status(job)["tool_count"] <= 12


async def test_recommendation_error_retains_sanitized_actionable_diagnostics(prepared):
    class Failure(Advice):
        async def generate(self, *args: Any, **kwargs: Any) -> ProviderTurn:
            error = ProviderError(
                "provider_bad_request",
                "Invalid schema token=private-value",
                status_code=400,
                retryable=False,
            )
            error.rate_limit_headers = {"x-ratelimit-remaining-requests": "57"}
            raise error

    settings, _ = prepared
    job, identifier = await imported(settings)
    context = load_imported_context(Metadata(settings), job, identifier)
    rec = await generate(settings, context, str(identifier), uuid4(), provider=Failure())
    with Metadata(settings).connect() as conn:
        row = conn.execute(
            "SELECT r.safe_response FROM app.provider_results r "
            "JOIN app.provider_requests q USING(request_id) WHERE q.recommendation_attempt=%s",
            (rec.attempt_id,),
        ).fetchone()["safe_response"]
    assert row["status_code"] == 400
    assert row["rate_limit_headers"]["x-ratelimit-remaining-requests"] == "57"
    assert "private-value" not in row["message"]


async def test_native_throttling_has_captured_rate_time_and_output_support(
    prepared, sim, monkeypatch
):
    from custodian.agent.framework import policy_snapshot
    from custodian.evidence.report import verification_policy
    from custodian.monitor.coordinator import run_once
    from custodian.monitor.service import poll

    class Throttling(Scripted):
        diagnostic_contract = True

        async def generate(self, contents, system, **kwargs):
            assert kwargs["final"]
            packet = json.loads(contents[0]["user"])
            facts = packet["fact_catalog"]
            signal = facts[packet["signal_fact"]]
            rate = next(
                r
                for r in facts
                if r["data"].get("name") == "source_429_rate"
                and r["data"]["start"] == signal["data"]["start"]
            )
            request = next(r for r in facts if r["data"]["kind"] == "requests")
            rival = next(
                r
                for r in facts
                if r["data"].get("rule_code") == "contract"
                and r["data"]["pipeline_run_id"] == signal["data"]["pipeline_run_id"]
            )

            def claim(row, observation):
                assert observation in row["choices"]
                return dict(
                    fact=row["ref"],
                    observation=observation,
                    relation="supports",
                    reason="SCRIPTED observed comparison",
                )

            def hypothesis(origin, mechanism):
                return dict(
                    origin=origin,
                    mechanism=mechanism,
                    status="candidate",
                    reason="SCRIPTED hypothesis",
                    missing=[],
                    claims={
                        k: []
                        for k in (
                            "symptom",
                            "mechanism",
                            "change",
                            "impact",
                            "temporal",
                            "alternative",
                        )
                    },
                )

            leading = hypothesis(rate["ref"], "throttling")
            leading["claims"]["symptom"] = [claim(signal, "value observed")]
            leading["claims"]["mechanism"] = [claim(rate, "value above_threshold")]
            leading["claims"]["impact"] = [claim(rate, "value observed")]
            leading["claims"]["temporal"] = [
                dict(
                    cause=dict(fact=request["ref"], time="first_429_at"),
                    effect=dict(fact=signal["ref"], time="end"),
                    relation="supports",
                    reason="SCRIPTED captured 429 precedes the affected window completion",
                )
            ]
            other = hypothesis(rival["ref"], "contract_mismatch")
            other["status"] = "contradicted"
            other["claims"]["alternative"] = [claim(rival, "violations observed")]
            other["claims"]["alternative"][0]["relation"] = "contradicts"
            return ProviderTurn(
                content={},
                text=json.dumps(
                    dict(
                        outcome="candidate",
                        summary="SCRIPTED native throttling regression",
                        hypotheses=dict(leading=leading, rival=other),
                        depends_on_edges=packet["edge_refs"],
                        missing_evidence=[
                            "The trigger for the observed 429 responses is unestablished."
                        ],
                        limitations=[
                            "Deterministic provider, no independent or live qualification"
                        ],
                    )
                ),
            )

    settings, _ = prepared
    monkeypatch.setattr("custodian.db.metadata.policy_snapshot", policy_snapshot)
    monkeypatch.setattr("custodian.db.metadata.verification_policy", verification_policy)
    # This simulator manipulation is an explicit test fixture, outside the agent.
    sim.settings.sim_control_path.write_text(
        json.dumps(dict(transform="v1", contract="1", volume=1))
    )
    ticks(sim, 78)
    poll(settings)
    sim.settings.sim_control_path.write_text(
        json.dumps(dict(transform="v1", contract="1", volume=1, capacity=2))
    )
    ticks(sim, 19)
    poll(settings)
    meta = Metadata(settings)
    with meta.connect() as conn:
        incident = conn.execute(
            "SELECT i.incident_id FROM app.incidents i JOIN app.signals s USING(signal_id) "
            "WHERE s.component_id='source_api' ORDER BY i.opened_at DESC LIMIT 1"
        ).fetchone()["incident_id"]
    job = meta.enqueue(incident, uuid4())
    await run_once(settings, job, Throttling())
    exported = meta.export(job)
    assert exported["investigation"]["state"] == "diagnosed", json.dumps(
        {
            "trace": [
                t
                for t in exported["trace"]
                if t["event_type"]
                in ("draft_rejected", "diagnostic_rejected", "budget_or_provider_stop")
            ],
            "draft": exported["draft"],
            "verification": exported["verification"],
        },
        indent=2,
    )
    assert exported["investigation"]["tool_count"] <= 12
