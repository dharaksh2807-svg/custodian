"""Actual PG18 approval paths. All decisions and providers here are labeled fixtures."""

import secrets
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from uuid import UUID, uuid4

import psycopg
import pytest
from custodian.db.approvals import ApprovalStore
from custodian.db.assessments import AssessmentStore
from custodian.db.metadata import Metadata
from custodian.db.remediation import RecommendationStore
from custodian.evidence.ledger import digest
from custodian.main import create_app
from custodian.remediation.approval_contracts import CreatePackage, ReviewActor, SubmitDecision
from fastapi.testclient import TestClient
from pydantic import SecretStr
from test_assessment_persistence import recommendation
from test_phase04 import Scripted
from test_phase04 import prepared as prepared
from test_phase05 import verified as verified
from test_platform import dsn
from test_platform import migrated as migrated
from test_platform import sim as sim

pytestmark = pytest.mark.integration


async def prepared_package(settings: Any) -> tuple[Any, Any, Any, Any, Any]:
    rec, job, session = await recommendation(settings)
    assessment = AssessmentStore(settings).generate(rec.recommendation_id, job, str(session))
    request = CreatePackage(
        recommendation_id=rec.recommendation_id,
        assessment_id=assessment.assessment_id,
        expected_previous_package_id=None,
    )
    package = ApprovalStore(settings).create(request, job, str(session))
    return rec, assessment, package, job, session


def request_for(package: Any, **updates: Any) -> SubmitDecision:
    return SubmitDecision.model_validate(
        {
            "idempotency_key": str(uuid4()),
            "package_sha256": digest(package.model_dump(mode="json")),
            "decision": "approve",
            "rationale": "SIMULATED authenticated test decision over a deterministic fixture.",
            "acknowledged_condition_ids": [c.condition_id for c in package.conditions],
            "previous_decision_id": None,
            **updates,
        }
    )


def actor(session: UUID) -> ReviewActor:
    return ReviewActor(
        kind="judge_session",
        subject=str(session),
        authentication="judge_session_cookie",
        qualification="authenticated_test",
    )


async def test_imported_normal_api_decisions_exports_isolation_and_non_execution(
    prepared: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings, _ = prepared
    rec, assessment, package, job, identifier = await prepared_package(settings)
    meta = Metadata(settings)
    with meta.connect() as conn:
        before = conn.execute("SELECT count(*) AS n FROM app.provider_requests").fetchone()["n"]

    def forbidden(*args: Any, **kwargs: Any) -> None:
        pytest.fail("Review workflow invoked a source reader or external provider")

    monkeypatch.setattr("custodian.db.source_reader.connect", forbidden)
    monkeypatch.setattr("custodian.remediation.service.build_investigation_provider", forbidden)
    with TestClient(create_app(settings)) as client:
        client.cookies.set("custodian_judge_session", f"test-remediation-{identifier}")
        root = f"/api/v1/judge/investigations/{job}/approval-packages"
        payload = {
            "recommendation_id": str(rec.recommendation_id),
            "assessment_id": str(assessment.assessment_id),
            "expected_previous_package_id": None,
        }
        response = client.post(root, json=payload)
        assert response.status_code == 200, response.text
        assert response.json() == package.model_dump(mode="json")
        recs = client.get(f"/api/v1/judge/investigations/{job}/recommendations")
        assert recs.status_code == 200
        assert [r["recommendation_id"] for r in recs.json()] == [str(rec.recommendation_id)]
        assessments = client.get(
            f"/api/v1/judge/investigations/{job}/recommendations/{rec.recommendation_id}/assessments"
        )
        assert assessments.status_code == 200
        assert [a["assessment_id"] for a in assessments.json()] == [str(assessment.assessment_id)]
        assert (
            client.get(f"/api/v1/judge/investigations/{uuid4()}/recommendations").status_code == 404
        )
        assert client.get(f"/api/v1/investigations/{job}/recommendations").status_code == 404
        sha = response.headers["X-Package-SHA256"]
        base = root + "/" + str(package.package_id)
        assert client.get(base).headers["X-Package-SHA256"] == sha
        assert client.get(base + "/review").json()["effective_review_status"] == "pending"
        incomplete = request_for(package, acknowledged_condition_ids=[]).model_dump(mode="json")
        incomplete_resp = client.post(base + "/decisions", json=incomplete)
        assert incomplete_resp.status_code == 409
        assert "Acknowledge every published review condition" in incomplete_resp.text
        approved = request_for(package).model_dump(mode="json")
        response = client.post(base + "/decisions", json=approved)
        assert response.status_code == 200, response.text
        first = response.json()
        assert first["actor"] == actor(identifier).model_dump(mode="json")
        assert first["endorsement"] == "conditional" and first["status"] == "not_applied"
        assert client.post(base + "/decisions", json=approved).json() == first
        changed = {**approved, "rationale": "Different content cannot reuse the key."}
        assert client.post(base + "/decisions", json=changed).status_code == 409
        rejected = request_for(
            package,
            decision="reject",
            previous_decision_id=first["decision_id"],
            reconsideration_reason="SIMULATED reconsideration of missing policy.",
        ).model_dump(mode="json")
        response = client.post(base + "/decisions", json=rejected)
        assert response.status_code == 200, response.text
        second = response.json()
        follow = request_for(
            package,
            decision="request_investigation",
            previous_decision_id=second["decision_id"],
            reconsideration_reason="SIMULATED request for exact prerequisites.",
            question_ids=[package.follow_up_questions[0].question_id],
            additional_questions=[
                "Which event keys prove the proposed replay excludes already emitted records?"
            ],
        ).model_dump(mode="json")
        response = client.post(base + "/decisions", json=follow)
        assert response.status_code == 200, response.text
        third = response.json()
        assert third["follow_up"]["provider_operations"] == 0
        assert third["follow_up"]["dispatch"] == "manual_handoff_only"
        assert len(third["follow_up"]["questions"]) == 2
        export = client.get(base + "/export.json")
        markdown = client.get(base + "/export.md")
        assert export.status_code == markdown.status_code == 200
        value = export.json()
        assert digest(value["package"]) == sha
        assert value["review"]["effective_review_status"] == "test_decision_only"
        assert value["review"]["engineering_readiness"] == "conditional"
        assert value["decisions"] == [first, second, third]
        assert client.get(base + "/decisions").json() == value["decisions"]
        assert markdown.headers["X-Package-SHA256"] == sha
        assert markdown.headers["X-Content-Type-Options"] == "nosniff"
        assert sha in markdown.text and "authenticated\\_test" in markdown.text
        assert "already emitted records" in markdown.text
        assert (
            client.post(
                base + "/decisions", json=follow, headers={"Origin": "https://foreign.invalid"}
            ).status_code
            == 403
        )
        assert client.get(base.replace(str(job), str(uuid4()))).status_code == 404
        assert (
            client.post(base + "/decisions", json={**follow, "actor": "engineer"}).status_code
            == 422
        )
    with TestClient(create_app(settings)) as stranger:
        assert stranger.get(base).status_code == 403
        assert stranger.get(base.replace("/judge", "")).status_code == 404
    assert RecommendationStore(settings).get(rec.recommendation_id, job, str(identifier)) == rec
    assert (
        AssessmentStore(settings).get(
            assessment.assessment_id, rec.recommendation_id, job, str(identifier)
        )
        == assessment
    )
    with meta.connect() as conn:
        assert (
            conn.execute("SELECT count(*) AS n FROM app.provider_requests").fetchone()["n"]
            == before
        )
        assert not conn.execute(
            "SELECT has_database_privilege(current_user,'logiflow','CONNECT') AS ok"
        ).fetchone()["ok"]
    with psycopg.connect(dsn(database="custodian")) as conn:
        conn.execute(
            "UPDATE app.investigation_sessions SET created_at=clock_timestamp()-interval '1 hour', "
            "expires_at=clock_timestamp()-interval '1 second' "
            "WHERE session_id=%s",
            (identifier,),
        )
    with pytest.raises(ValueError, match="unavailable"):
        ApprovalStore(settings).get(package.package_id, job, str(identifier))


async def test_concurrent_decisions_explicit_reconsideration_and_package_supersession(
    prepared: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings, _ = prepared
    rec, _assessment, package, job, identifier = await prepared_package(settings)
    store = ApprovalStore(settings)

    def submit(_: int) -> Any:
        try:
            return store.decide(
                package.package_id, job, str(identifier), actor(identifier), request_for(package)
            )
        except ValueError as error:
            return str(error)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(submit, range(2)))
    assert sum(isinstance(value, str) for value in results) == 1
    assert "decision_head_conflict" in results
    history = store.export(package.package_id, job, str(identifier))["decisions"]
    with pytest.raises(ValueError, match="reconsideration_required"):
        store.decide(
            package.package_id,
            job,
            str(identifier),
            actor(identifier),
            request_for(package, previous_decision_id=history[0]["decision_id"]),
        )
    with monkeypatch.context() as version:
        version.setattr("custodian.db.assessments.POLICY_VERSION", "approval-fixture-assessment-2")
        version.setattr(
            "custodian.remediation.assessment.POLICY_VERSION", "approval-fixture-assessment-2"
        )
        skipped = AssessmentStore(settings).generate(rec.recommendation_id, job, str(identifier))
        version.setattr("custodian.db.assessments.POLICY_VERSION", "approval-fixture-assessment-3")
        version.setattr(
            "custodian.remediation.assessment.POLICY_VERSION", "approval-fixture-assessment-3"
        )
        newer = AssessmentStore(settings).generate(rec.recommendation_id, job, str(identifier))
    old = store.export(package.package_id, job, str(identifier))
    assert old["review"]["effective_review_status"] == "stale"
    assert old["review"]["stale_reasons"] == ["newer_assessment"]
    with pytest.raises(ValueError, match="package_conflict"):
        store.decide(
            package.package_id,
            job,
            str(identifier),
            actor(identifier),
            request_for(
                package,
                previous_decision_id=history[0]["decision_id"],
                reconsideration_reason="SIMULATED stale request.",
            ),
        )
    request = CreatePackage(
        recommendation_id=rec.recommendation_id,
        assessment_id=newer.assessment_id,
        expected_previous_package_id=None,
    )
    with pytest.raises(ValueError, match="version_conflict"):
        store.create(request, job, str(identifier))
    request = request.model_copy(update={"expected_previous_package_id": package.package_id})
    with ThreadPoolExecutor(max_workers=2) as pool:
        packages = list(pool.map(lambda _: store.create(request, job, str(identifier)), range(2)))
    assert packages[0] == packages[1] and packages[0].revision == 2
    assert packages[0].supersedes_package_id == package.package_id
    with pytest.raises(ValueError, match="source_version_conflict"):
        store.create(
            CreatePackage(
                recommendation_id=rec.recommendation_id,
                assessment_id=skipped.assessment_id,
                expected_previous_package_id=packages[0].package_id,
            ),
            job,
            str(identifier),
        )

    assert (
        store.export(package.package_id, job, str(identifier))["review"]["effective_review_status"]
        == "superseded"
    )
    latest = store.export(packages[0].package_id, job, str(identifier))
    assert latest["review"]["effective_review_status"] == "pending" and latest["decisions"] == []
    assert len(store.versions(job, str(identifier))) == 2
    assert store.get(package.package_id, job, str(identifier)) == package
    # Exercise runtime status projection only in the isolated, deterministic database.
    # The rationale and provider fixtures continue to identify every decision as simulated.
    runtime_fixture = actor(identifier).model_copy(update={"qualification": "runtime"})
    current = packages[0]
    endorsed = store.decide(
        current.package_id, job, str(identifier), runtime_fixture, request_for(current)
    )
    state = store.export(current.package_id, job, str(identifier))["review"]
    assert state["effective_review_status"] == "endorsed_conditional"
    assert state["engineering_readiness"] == "conditional" and state["status"] == "not_applied"
    rejection = store.decide(
        current.package_id,
        job,
        str(identifier),
        runtime_fixture,
        request_for(
            current,
            decision="reject",
            previous_decision_id=endorsed.decision_id,
            reconsideration_reason="SIMULATED runtime-branch reconsideration.",
        ),
    )
    assert (
        store.export(current.package_id, job, str(identifier))["review"]["effective_review_status"]
        == "rejected"
    )
    store.decide(
        current.package_id,
        job,
        str(identifier),
        runtime_fixture,
        request_for(
            current,
            decision="request_investigation",
            previous_decision_id=rejection.decision_id,
            reconsideration_reason="SIMULATED runtime-branch evidence request.",
            question_ids=[current.follow_up_questions[0].question_id],
        ),
    )
    assert (
        store.export(current.package_id, job, str(identifier))["review"]["effective_review_status"]
        == "further_investigation_requested"
    )


async def test_native_decisions_require_real_existing_operator_capability(verified: Any) -> None:
    from custodian.monitor.coordinator import run_once
    from custodian.remediation.context import load_native_context
    from custodian.remediation.service import generate
    from test_remediation import Advice

    settings, incident = verified
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    await run_once(settings, job, Scripted())
    context = load_native_context(meta, job)
    rec = await generate(settings, context, "operator", uuid4(), provider=Advice())
    assessment = AssessmentStore(settings).generate(rec.recommendation_id, job, "operator")
    store = ApprovalStore(settings)
    package = store.create(
        CreatePackage(
            recommendation_id=rec.recommendation_id,
            assessment_id=assessment.assessment_id,
            expected_previous_package_id=None,
        ),
        job,
        "operator",
    )
    base = f"/api/v1/investigations/{job}/approval-packages/{package.package_id}"
    payload = request_for(package, decision="reject").model_dump(mode="json")
    for token in (None, "", " "):
        blank = settings.model_copy(
            update={"operator_token": SecretStr(token) if token is not None else None}
        )
        with TestClient(create_app(blank)) as client:
            assert (
                client.post(
                    base + "/decisions", json=payload, headers={"X-Operator-Token": token or ""}
                ).status_code
                == 403
            )
    credential = secrets.token_urlsafe(32)
    secured = settings.model_copy(update={"operator_token": SecretStr(credential)})
    with TestClient(create_app(secured)) as client:
        assert client.get(base).status_code == 403
        headers = {"X-Operator-Token": credential, "X-Engineer-Name": "Unverified claimed identity"}
        native_recs = client.get(
            f"/api/v1/investigations/{job}/recommendations", headers=headers
        )
        assert native_recs.status_code == 200
        assert [r["recommendation_id"] for r in native_recs.json()] == [
            str(rec.recommendation_id)
        ]
        native_assessments = client.get(
            f"/api/v1/investigations/{job}/recommendations/{rec.recommendation_id}/assessments",
            headers=headers,
        )
        assert native_assessments.status_code == 200
        assert [a["assessment_id"] for a in native_assessments.json()] == [
            str(assessment.assessment_id)
        ]
        response = client.post(base + "/decisions", json=payload, headers=headers)
        assert response.status_code == 200, response.text
        value = response.json()
        assert value["actor"]["kind"] == "shared_operator"
        assert value["actor"]["subject"] == "operator"
        assert not value["actor"]["individually_authenticated_engineer"]
        assert value["actor"]["qualification"] == "authenticated_test"
        if package.intervention is None:
            denied = request_for(
                package,
                previous_decision_id=value["decision_id"],
                reconsideration_reason="SIMULATED unsupported approval.",
            )
            assert (
                client.post(
                    base + "/decisions", json=denied.model_dump(mode="json"), headers=headers
                ).status_code
                == 409
            )
        assert (
            client.get(base + "/export.json", headers=headers).json()["review"][
                "effective_review_status"
            ]
            == "test_decision_only"
        )


async def test_review_records_are_immutable_integrity_checked_and_storage_bounded(
    prepared: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings, _ = prepared
    _, _, package, job, identifier = await prepared_package(settings)
    store = ApprovalStore(settings)
    meta = Metadata(settings)
    for sql in (
        "UPDATE app.approval_packages SET result_sha256=repeat('0',64)",
        "DELETE FROM app.approval_packages",
        "UPDATE app.approval_decisions SET result_sha256=repeat('0',64)",
        "DELETE FROM app.approval_decisions",
    ):
        with pytest.raises(psycopg.errors.InsufficientPrivilege), meta.connect() as conn:
            conn.execute(sql)
    with monkeypatch.context() as full:
        full.setattr("custodian.db.approvals.capture_storage_bytes", lambda conn: 32 * 1024**2)
        with pytest.raises(ValueError, match="storage_backpressure"):
            store.decide(
                package.package_id, job, str(identifier), actor(identifier), request_for(package)
            )
    decision = store.decide(
        package.package_id, job, str(identifier), actor(identifier), request_for(package)
    )
    with psycopg.connect(dsn(database="custodian")) as conn:
        conn.execute(
            "UPDATE app.approval_decisions SET result_sha256=repeat('0',64) WHERE decision_id=%s",
            (decision.decision_id,),
        )
    with pytest.raises(ValueError, match="decision_integrity"):
        store.export(package.package_id, job, str(identifier))
    with psycopg.connect(dsn(database="custodian")) as conn:
        conn.execute(
            "UPDATE app.approval_packages SET result_sha256=repeat('0',64) WHERE package_id=%s",
            (package.package_id,),
        )
    with pytest.raises(ValueError, match="package_integrity"):
        store.get(package.package_id, job, str(identifier))
