"""Real PG18 recommendation integration with explicitly scripted providers."""

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from custodian.agent.provider import ProviderTurn
from custodian.db.imported import ImportedStore
from custodian.db.metadata import Metadata
from custodian.db.remediation import RecommendationStore
from custodian.main import create_app
from custodian.monitor.coordinator import run_once
from custodian.portable import inspect_bundle
from custodian.remediation.context import load_imported_context, load_native_context
from custodian.remediation.service import generate
from fastapi.testclient import TestClient
from test_imported_investigation import ImportedScript
from test_phase04 import Scripted
from test_phase04 import prepared as prepared
from test_phase05 import verified as verified
from test_platform import migrated as migrated
from test_platform import sim as sim
from test_quota_separation import quota_case as quota_case

pytestmark = pytest.mark.integration


class Advice(Scripted):
    async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
        self.turns += 1
        packet = json.loads(contents[0]["user"])
        target = packet["source"]["targets"][0]
        return ProviderTurn(
            content={},
            text=json.dumps(
                dict(
                    disposition="recommend",
                    category="configuration",
                    target_ids=[target["id"]],
                    evidence_refs=target["evidence_refs"],
                    causal_explanation="SCRIPTED intervention targets the verified mismatch.",
                    intervention="Restore the required value established by the captured contract.",
                    rationale="Correct the producer mismatch before replaying any affected data.",
                    expected_effects=["The downstream check satisfies its recorded requirement."],
                    assumptions=["Captured requirement is still authoritative."],
                    alternatives=[],
                    missing_information=["Current live revision requires human confirmation."],
                    risks=["A dependent consumer may require a coordinated revision."],
                    validation=["Repeat the matched check with the captured expected value."],
                    rollback=["Keep the previous reviewed configuration revision."],
                    patch=None,
                )
            ),
            usage={"input_tokens": 100, "output_tokens": 200, "total_tokens": 300},
        )


async def imported(settings: Any, provider: Any = None) -> tuple[Any, Any]:
    meta, session = Metadata(settings), uuid4()
    with meta.connect() as conn:
        conn.execute(
            "INSERT INTO app.investigation_sessions "
            "(session_id,token_sha256,client_sha256,expires_at) VALUES(%s,%s,%s,%s)",
            (
                session,
                hashlib.sha256(f"test-remediation-{session}".encode()).hexdigest(),
                "b" * 64,
                datetime.now(UTC) + timedelta(hours=1),
            ),
        )
    root = Path(__file__).resolve().parents[2]
    root = root.parent if root.name == "backend" else root
    bundle = inspect_bundle(root / "examples/portable/sample-01", "bundle.json")
    job = ImportedStore(settings).enqueue(session, bundle, uuid4(), kind="custom")
    await run_once(settings, job, provider or ImportedScript())
    return job, session


async def test_imported_generation_persistence_scope_accounting_and_no_source_change(
    prepared: Any,
) -> None:
    settings, _ = prepared
    meta = Metadata(settings)
    job, session = await imported(settings)
    context = load_imported_context(meta, job, session)
    assert context.outcome == "diagnosed" and context.targets
    with meta.connect() as conn:
        before = conn.execute(
            "SELECT to_jsonb(j) AS value FROM app.investigations j WHERE investigation_id=%s",
            (job,),
        ).fetchone()
    key, provider = uuid4(), Advice()
    result = await generate(settings, context, str(session), key, provider=provider)
    assert result.disposition == "recommend" and result.status == "not_applied"
    assert result.host_validation == "grounding_checked" and provider.turns == 1
    assert result.usage[0]["total_tokens"] == 300
    assert result.usage[0]["provider_mode"] == "mock"
    store = RecommendationStore(settings)
    assert store.get(result.recommendation_id, job, str(session)) == result
    duplicate = await generate(settings, context, str(session), key, provider=provider)
    assert duplicate == result and provider.turns == 1
    with pytest.raises(ValueError, match="unavailable"):
        store.get(result.recommendation_id, job, str(uuid4()))
    with pytest.raises(ValueError, match="unavailable"):
        load_imported_context(meta, job, uuid4())
    with meta.connect() as conn:
        after = conn.execute(
            "SELECT to_jsonb(j) AS value FROM app.investigations j WHERE investigation_id=%s",
            (job,),
        ).fetchone()
        assert before == after
        request = conn.execute(
            "SELECT * FROM app.provider_requests WHERE recommendation_attempt=%s",
            (result.attempt_id,),
        ).fetchone()
        assert request["investigation_id"] is None and request["purpose"] == "recommendation"
    for sql in (
        "UPDATE app.recommendations SET result_sha256=repeat('0',64)",
        "DELETE FROM app.recommendations",
    ):
        with pytest.raises(psycopg.errors.InsufficientPrivilege), meta.connect() as conn:
            conn.execute(sql)
    with TestClient(create_app(settings)) as client:
        response = client.get(
            f"/api/v1/investigations/{job}/recommendations/{result.recommendation_id}"
        )
        assert response.status_code == 404
        response = client.post(
            f"/api/v1/judge/investigations/{job}/recommendations",
            json={"idempotency_key": str(uuid4())},
        )
        assert response.status_code == 403


async def test_native_terminal_abstention_is_honest_and_persisted(verified: Any) -> None:
    settings, incident = verified
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    await run_once(settings, job, Scripted())
    context = load_native_context(meta, job)
    provider = Advice()
    result = await generate(settings, context, "operator", uuid4(), provider=provider)
    if context.outcome == "diagnosed":
        assert provider.turns == 1
    else:
        assert result.disposition in ("needs_investigation", "no_change")
        assert provider.turns == 0 and result.usage == []
    assert result.provenance["origin"] == "native"
    with TestClient(create_app(settings)) as client:
        path = f"/api/v1/investigations/{job}/recommendations/{result.recommendation_id}"
        assert client.get(path).json()["status"] == "not_applied"


async def test_native_verified_source_produces_recommendation(verified: Any, sim: Any) -> None:
    from custodian.monitor.service import poll
    from test_diagnostic_persistence import ReferenceModel
    from test_platform import control, rows, ticks

    settings, _ = verified
    control(sim)
    ticks(sim, 78)
    poll(settings)
    control(sim, contract="2")
    ticks(sim, 19)
    poll(settings)
    meta = Metadata(settings)
    with meta.connect() as conn:
        incident = conn.execute(
            "SELECT incident_id FROM app.incidents ORDER BY opened_at DESC LIMIT 1"
        ).fetchone()["incident_id"]
    job = meta.enqueue(incident, uuid4())
    await run_once(settings, job, ReferenceModel(False))
    context = load_native_context(meta, job)
    assert context.outcome == "diagnosed" and context.targets[0].identity == "source_api"
    before = rows("SELECT * FROM observe.pipeline_runs ORDER BY pipeline_run_id")
    original = meta.export(job)
    result = await generate(settings, context, "operator", uuid4(), provider=Advice())
    assert result.disposition == "recommend", result.reason
    assert result.targets[0].identity == "source_api"
    assert result.verified_observations and result.model_proposal.validation
    assert rows("SELECT * FROM observe.pipeline_runs ORDER BY pipeline_run_id") == before
    assert meta.export(job) == original


async def test_imported_api_normal_entry_points_preserve_session_scope(
    prepared: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings, _ = prepared
    job, identifier = await imported(settings)
    advice = Advice()
    monkeypatch.setattr(
        "custodian.remediation.service.build_investigation_provider", lambda *args: advice
    )
    app = create_app(settings)
    with TestClient(app) as client:
        client.cookies.set("custodian_judge_session", f"test-remediation-{identifier}")
        base = f"/api/v1/judge/investigations/{job}/recommendations"
        response = client.post(base, json={"idempotency_key": str(uuid4())})
        assert response.status_code == 200, response.text
        value = response.json()
        assert value["disposition"] == "recommend" and advice.turns == 1
        assert client.get(base + "/" + value["recommendation_id"]).json() == value
        assert (
            client.post(
                base,
                json={"idempotency_key": str(uuid4())},
                headers={"Origin": "https://untrusted.invalid"},
            ).status_code
            == 403
        )
    with TestClient(app) as stranger:
        assert stranger.get(base + "/" + value["recommendation_id"]).status_code == 403


async def test_provider_failure_and_crash_keep_accounting_and_honest_results(prepared: Any) -> None:
    from custodian.agent.budget import Budget
    from custodian.agent.execution import Execution
    from custodian.agent.provider import ProviderError

    class Failing(Advice):
        async def generate(self, *args: Any, **kwargs: Any) -> ProviderTurn:
            raise ProviderError("provider_unavailable", "SCRIPTED failure")

    settings, _ = prepared
    meta = Metadata(settings)
    job, identifier = await imported(settings)
    context = load_imported_context(meta, job, identifier)
    result = await generate(settings, context, str(identifier), uuid4(), provider=Failing())
    assert result.disposition == "abstain" and result.model_proposal is None
    assert result.usage[0]["error_code"] == "provider_unavailable"
    execution = Execution.resolve(meta)
    store, key = RecommendationStore(settings), uuid4()
    attempt, _ = store.admit(context, str(identifier), key, execution)
    Budget(settings).reserve(None, 100, purpose="recommendation", recommendation_attempt=attempt)
    provider = Advice()
    recovered = await generate(settings, context, str(identifier), key, provider=provider)
    assert recovered.reason == "interrupted_attempt" and provider.turns == 0
    assert len(recovered.usage) == 1 and recovered.usage[0]["total_tokens"] is None


async def test_attempt_idempotency_limits_and_scope_are_transactional(prepared: Any) -> None:
    from concurrent.futures import ThreadPoolExecutor

    from custodian.agent.budget import Budget, BudgetStop
    from custodian.agent.execution import Execution

    settings, _ = prepared
    meta = Metadata(settings)
    job, identifier = await imported(settings)
    context = load_imported_context(meta, job, identifier)
    store, execution, key = RecommendationStore(settings), Execution.resolve(meta), uuid4()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(
            pool.map(lambda _: store.admit(context, str(identifier), key, execution), range(2))
        )
    assert results[0][0] == results[1][0] and sum(created for _, created in results) == 1
    attempt = results[0][0]
    with pytest.raises(ValueError, match="conflict"):
        store.admit(
            context.model_copy(update={"verification_sha256": "0" * 64}),
            str(identifier),
            key,
            execution,
        )
    foreign = Execution(provider_scope="foreign-scope")
    with pytest.raises(BudgetStop, match="execution_scope"):
        Budget(settings, foreign).reserve(
            None, 100, purpose="recommendation", recommendation_attempt=attempt
        )
    for _ in range(8):
        Budget(settings).reserve(
            None, 100, purpose="recommendation", recommendation_attempt=attempt
        )
    with pytest.raises(BudgetStop, match="request_budget"):
        Budget(settings).reserve(
            None, 100, purpose="recommendation", recommendation_attempt=attempt
        )
    with pytest.raises(psycopg.errors.InsufficientPrivilege), meta.connect() as conn:
        conn.execute(
            "UPDATE app.recommendation_attempts SET principal='operator' WHERE attempt_id=%s",
            (attempt,),
        )


async def test_healthy_disposition_and_native_operator_boundary(prepared: Any) -> None:
    settings, _ = prepared
    job, identifier = await imported(settings)
    context = load_imported_context(Metadata(settings), job, identifier)
    # Explicitly mocked host outcome for the no-generation branch, in the isolated database.
    context = context.model_copy(update={"outcome": "dismissed"})
    advice = Advice()
    result = await generate(settings, context, str(identifier), uuid4(), provider=advice)
    assert result.disposition == "no_change" and result.model_proposal is None
    assert result.usage == [] and advice.turns == 0
    protected = settings.model_copy(update={"app_env": "demo"})
    with TestClient(create_app(protected)) as client:
        path = f"/api/v1/investigations/{uuid4()}/recommendations"
        assert client.post(path, json={"idempotency_key": str(uuid4())}).status_code == 403
        assert client.get(path + f"/{uuid4()}").status_code == 403


async def test_recommendations_share_existing_capture_storage_guard(
    prepared: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from custodian.agent.execution import Execution

    settings, _ = prepared
    meta = Metadata(settings)
    job, identifier = await imported(settings)
    context = load_imported_context(meta, job, identifier)
    monkeypatch.setattr("custodian.db.remediation.capture_storage_bytes", lambda conn: 32 * 1024**2)
    with pytest.raises(ValueError, match="storage_backpressure"):
        RecommendationStore(settings).admit(
            context, str(identifier), uuid4(), Execution.resolve(meta)
        )


async def test_rejected_model_candidate_is_audited_and_distinguished(prepared: Any) -> None:
    class Unsupported(Advice):
        async def generate(self, *args: Any, **kwargs: Any) -> ProviderTurn:
            turn = await super().generate(*args, **kwargs)
            value = json.loads(turn.text)
            value["evidence_refs"] = ["foreign-evidence"]
            turn.text = json.dumps(value)
            return turn

    settings, _ = prepared
    job, identifier = await imported(settings)
    context = load_imported_context(Metadata(settings), job, identifier)
    result = await generate(settings, context, str(identifier), uuid4(), provider=Unsupported())
    assert result.disposition == "abstain" and result.host_validation == "rejected"
    assert result.reason == "unsupported_evidence"
    with Metadata(settings).connect() as conn:
        audit = conn.execute(
            "SELECT details FROM app.audit_events "
            "WHERE action='recommendation_candidate' AND target=%s",
            (str(result.attempt_id),),
        ).fetchone()
    assert audit["details"]["authority"] == "unverified_model_output"
    assert audit["details"]["candidate"]["evidence_refs"] == ["foreign-evidence"]


async def test_bounded_host_feedback_repairs_unsupported_proposal(prepared: Any) -> None:
    class Repairable(Advice):
        async def generate(self, *args: Any, **kwargs: Any) -> ProviderTurn:
            turn = await super().generate(*args, **kwargs)
            if self.turns == 1:
                value = json.loads(turn.text)
                value["evidence_refs"] = ["foreign-evidence"]
                turn.text = json.dumps(value)
            return turn

    settings, _ = prepared
    job, identifier = await imported(settings)
    context = load_imported_context(Metadata(settings), job, identifier)
    provider = Repairable()
    result = await generate(settings, context, str(identifier), uuid4(), provider=provider)
    assert provider.turns == 2 and result.disposition == "recommend"
    assert len(result.usage) == 2 and result.host_validation == "grounding_checked"


@pytest.mark.parametrize("recover", [True, False])
async def test_provider_rejected_required_fields_are_regenerated_never_filled(
    prepared: Any, recover: bool
) -> None:
    from custodian.agent.provider import ProviderError

    class MissingFields(Advice):
        async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
            turn = await super().generate(contents, system, **kwargs)
            if self.turns == 2:
                feedback = json.loads(contents[0]["user"])["host_repair"]
                assert set(feedback["missing_required_fields"]) == {"assumptions", "alternatives"}
            if self.turns == 1 or not recover:
                value = json.loads(turn.text)
                value.pop("assumptions")
                value.pop("alternatives")
                raise ProviderError(
                    "provider_output_invalid",
                    "SCRIPTED provider schema rejection",
                    diagnostic_output=json.dumps(value),
                )
            return turn

    settings, _ = prepared
    job, identifier = await imported(settings)
    context = load_imported_context(Metadata(settings), job, identifier)
    provider = MissingFields()
    result = await generate(settings, context, str(identifier), uuid4(), provider=provider)
    assert provider.turns == 2 and len(result.usage) == 2
    assert result.disposition == ("recommend" if recover else "abstain")
    if recover:
        assert result.model_proposal.assumptions == ["Captured requirement is still authoritative."]
        assert result.model_proposal.alternatives == []
    else:
        assert result.model_proposal is None


async def test_independent_recommendation_failover_preserves_verified_source(
    quota_case, monkeypatch
):
    """Controlled 503, real metadata accounting and immutable history, no external AI."""
    from custodian.agent.execution import Execution
    from custodian.agent.provider import ProviderError
    from custodian.config import Settings

    settings, _, _ = quota_case
    settings = Settings(**(settings.model_dump() | {"provider_mode": "mock"}))
    meta = Metadata(settings)
    job, session = await imported(settings)
    context = load_imported_context(meta, job, session)
    execution = Execution.resolve(meta, fallback_enabled=True, fallback_provider="groq")
    target = Execution.resolve(meta, provider_id="groq")

    class Unavailable(Advice):
        provider_id = "gemini"

        async def generate(self, *args, **kwargs):
            self.turns += 1
            raise ProviderError("service_unavailable", "CONTROLLED HTTP 503", status_code=503)

    class Recovered(Advice):
        provider_id = "groq"

    primary, secondary = Unavailable(), Recovered()
    monkeypatch.setattr("custodian.remediation.service.fallback_execution", lambda *a, **k: target)
    monkeypatch.setattr(
        "custodian.remediation.service.build_investigation_provider", lambda *a: secondary
    )
    before = meta.status(job)
    key = uuid4()
    result = await generate(
        settings, context, str(session), key, execution=execution, provider=primary
    )
    assert result.disposition == "recommend" and result.status == "not_applied"
    assert primary.turns == secondary.turns == 1
    assert meta.status(job) == before
    with meta.connect() as conn:
        requests = conn.execute(
            "SELECT q.*,r.status FROM app.provider_requests q "
            "JOIN app.provider_results r USING(request_id) "
            "WHERE recommendation_attempt=%s ORDER BY requested_at",
            (result.attempt_id,),
        ).fetchall()
        assert len(requests) == 2
        assert [r["status"] for r in requests] == ["error", "ok"]
        assert all(r["investigation_id"] is None for r in requests)
        policy = conn.execute(
            "SELECT * FROM app.recommendation_attempts WHERE attempt_id=%s", (result.attempt_id,)
        ).fetchone()
        assert policy["fallback_enabled"] and policy["fallback_provider"] == "groq"
        assert policy["request_count"] == 2
        assert (
            conn.execute(
                "SELECT count(*) AS n FROM app.audit_events WHERE target=%s "
                "AND action='recommendation_provider_transition'",
                (str(result.attempt_id),),
            ).fetchone()["n"]
            == 1
        )
    with pytest.raises(ValueError, match="idempotency_conflict"):
        await generate(settings, context, str(session), key, provider=secondary)
    from custodian.db.approvals import ApprovalStore
    from custodian.db.assessments import AssessmentStore
    from custodian.remediation.approval_contracts import CreatePackage

    assessment = AssessmentStore(settings).generate(result.recommendation_id, job, str(session))
    package = ApprovalStore(settings).create(
        CreatePackage(
            recommendation_id=result.recommendation_id,
            assessment_id=assessment.assessment_id,
            expected_previous_package_id=None,
        ),
        job,
        str(session),
    )
    assert package.status == "not_applied"
    assert meta.status(job) == before
