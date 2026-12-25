"""Actual PostgreSQL assessment paths over explicitly scripted recommendation fixtures."""

from concurrent.futures import ThreadPoolExecutor
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from custodian.db.assessments import AssessmentStore
from custodian.db.metadata import Metadata
from custodian.db.remediation import RecommendationStore
from custodian.main import create_app
from custodian.remediation.context import load_imported_context
from custodian.remediation.service import generate
from fastapi.testclient import TestClient
from test_phase04 import prepared as prepared
from test_phase05 import verified as verified
from test_platform import migrated as migrated
from test_platform import sim as sim
from test_remediation import Advice, imported

pytestmark = pytest.mark.integration


async def recommendation(settings: Any) -> tuple[Any, Any, Any]:
    job, session = await imported(settings)
    context = load_imported_context(Metadata(settings), job, session)
    result = await generate(settings, context, str(session), uuid4(), provider=Advice())
    return result, job, session


async def test_assessment_normal_api_scope_immutability_and_no_dispatch(
    prepared: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings, _ = prepared
    rec, job, identifier = await recommendation(settings)
    meta = Metadata(settings)
    with meta.connect() as conn:
        original = conn.execute(
            "SELECT to_jsonb(j) AS value FROM app.investigations j WHERE investigation_id=%s",
            (job,),
        ).fetchone()
    with meta.connect() as conn:
        requests_before = conn.execute(
            "SELECT count(*) AS n FROM app.provider_requests"
        ).fetchone()["n"]

    def forbidden(*args: Any, **kwargs: Any) -> None:
        pytest.fail("Assessment attempted external provider construction")

    monkeypatch.setattr("custodian.remediation.service.build_investigation_provider", forbidden)
    monkeypatch.setattr("custodian.db.source_reader.connect", forbidden)
    with TestClient(create_app(settings)) as client:
        client.cookies.set("custodian_judge_session", f"test-remediation-{identifier}")
        base = (
            f"/api/v1/judge/investigations/{job}/recommendations/"
            f"{rec.recommendation_id}/assessments"
        )
        response = client.post(base)
        assert response.status_code == 200, response.text
        value = response.json()
        assert value["status"] == "not_applied" and value["disposition"] == "conditional"
        assert value["provenance"]["origin"] == "imported"
        assert client.post(base).json() == value
        retrieved = client.get(base + "/" + value["assessment_id"])
        assert retrieved.status_code == 200 and retrieved.json() == value
        assert retrieved.headers["Cache-Control"] == "no-store"
        assert client.post(base, headers={"Origin": "https://foreign.invalid"}).status_code == 403
        wrong = base.replace(str(rec.recommendation_id), str(uuid4()))
        assert client.get(wrong + "/" + value["assessment_id"]).status_code == 404
    with TestClient(create_app(settings)) as stranger:
        assert stranger.get(base + "/" + value["assessment_id"]).status_code == 403
        native = base.replace("/judge", "")
        assert stranger.post(native).status_code == 404
    store = AssessmentStore(settings)
    with pytest.raises(ValueError, match="unavailable"):
        store.generate(rec.recommendation_id, job, str(uuid4()))
    with pytest.raises(ValueError, match="unavailable"):
        store.generate(rec.recommendation_id, uuid4(), str(identifier))
    assert RecommendationStore(settings).get(rec.recommendation_id, job, str(identifier)) == rec
    with meta.connect() as conn:
        assert (
            conn.execute(
                "SELECT to_jsonb(j) AS value FROM app.investigations j WHERE investigation_id=%s",
                (job,),
            ).fetchone()
            == original
        )
    with meta.connect() as conn:
        assert (
            conn.execute("SELECT count(*) AS n FROM app.provider_requests").fetchone()["n"]
            == requests_before
        )
        assert not conn.execute(
            "SELECT has_database_privilege(current_user,'logiflow','CONNECT') AS allowed"
        ).fetchone()["allowed"]
    for sql in (
        "UPDATE app.remediation_assessments SET result_sha256=repeat('0',64)",
        "DELETE FROM app.remediation_assessments",
    ):
        with pytest.raises(psycopg.errors.InsufficientPrivilege), meta.connect() as conn:
            conn.execute(sql)
    # Expiration revokes existing assessment access, not just generation.
    from test_platform import dsn

    with psycopg.connect(dsn(database="custodian")) as conn:
        conn.execute(
            "UPDATE app.investigation_sessions SET created_at=clock_timestamp()-interval '1 hour', "
            "expires_at=clock_timestamp()-interval '1 second' "
            "WHERE session_id=%s",
            (identifier,),
        )
    with pytest.raises(ValueError, match="unavailable"):
        store.get(value["assessment_id"], rec.recommendation_id, job, str(identifier))


async def test_assessment_concurrent_idempotency_storage_and_integrity(
    prepared: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings, _ = prepared
    rec, job, identifier = await recommendation(settings)
    store = AssessmentStore(settings)
    with ThreadPoolExecutor(max_workers=2) as pool:
        values = list(
            pool.map(
                lambda _: store.generate(rec.recommendation_id, job, str(identifier)), range(2)
            )
        )
    assert values[0] == values[1]
    meta = Metadata(settings)
    with meta.connect() as conn:
        assert (
            conn.execute(
                "SELECT count(*) AS n FROM app.remediation_assessments WHERE recommendation_id=%s",
                (rec.recommendation_id,),
            ).fetchone()["n"]
            == 1
        )
    with monkeypatch.context() as version:
        version.setattr("custodian.db.assessments.POLICY_VERSION", "assessment-fixture-policy-2")
        version.setattr(
            "custodian.remediation.assessment.POLICY_VERSION", "assessment-fixture-policy-2"
        )
        newer = store.generate(rec.recommendation_id, job, str(identifier))
        assert newer.assessment_id != values[0].assessment_id
        assert newer.provenance.policy_version == "assessment-fixture-policy-2"
        assert (
            store.get(values[0].assessment_id, rec.recommendation_id, job, str(identifier))
            == values[0]
        )
    rec2, job2, identifier2 = await recommendation(settings)
    monkeypatch.setattr("custodian.db.assessments.capture_storage_bytes", lambda conn: 32 * 1024**2)
    with pytest.raises(ValueError, match="storage_backpressure"):
        store.generate(rec2.recommendation_id, job2, str(identifier2))
    # Existing versions remain retrievable even when new admission is blocked.
    assert store.generate(rec.recommendation_id, job, str(identifier)) == values[0]
    from test_platform import dsn

    with psycopg.connect(dsn(database="custodian")) as conn:
        conn.execute(
            "UPDATE app.remediation_assessments SET result_sha256=repeat('0',64) "
            "WHERE assessment_id=%s",
            (values[0].assessment_id,),
        )
    with pytest.raises(ValueError, match="integrity"):
        store.get(values[0].assessment_id, rec.recommendation_id, job, str(identifier))


async def test_native_assessment_api_and_source_read_only(verified: Any, sim: Any) -> None:
    from custodian.monitor.coordinator import run_once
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
    from custodian.remediation.context import load_native_context

    context = load_native_context(meta, job)
    rec = await generate(settings, context, "operator", uuid4(), provider=Advice())
    before = rows("SELECT * FROM observe.pipeline_runs ORDER BY pipeline_run_id")
    with TestClient(create_app(settings)) as client:
        path = f"/api/v1/investigations/{job}/recommendations/{rec.recommendation_id}/assessments"
        response = client.post(path)
        assert response.status_code == 200, response.text
        value = response.json()
        assert value["provenance"]["origin"] == "native"
        assert client.get(path + "/" + value["assessment_id"]).json() == value
    assert rows("SELECT * FROM observe.pipeline_runs ORDER BY pipeline_run_id") == before
    protected = settings.model_copy(update={"app_env": "demo"})
    with TestClient(create_app(protected)) as client:
        assert client.post(path).status_code == 403
        assert client.get(path + "/" + value["assessment_id"]).status_code == 403
