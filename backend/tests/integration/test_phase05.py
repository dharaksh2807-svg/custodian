"""Host-only verification persistence with deterministic providers and real PG18."""

from concurrent.futures import ThreadPoolExecutor
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from custodian.agent.framework import policy_snapshot
from custodian.db.metadata import Metadata
from custodian.evidence.report import verification_policy
from custodian.main import create_app
from custodian.monitor.coordinator import run_once
from fastapi.testclient import TestClient
from test_phase04 import Scripted
from test_phase04 import prepared as prepared
from test_platform import migrated as migrated
from test_platform import sim as sim

pytestmark = pytest.mark.integration


@pytest.fixture
def verified(prepared: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setattr("custodian.db.metadata.policy_snapshot", policy_snapshot)
    monkeypatch.setattr("custodian.db.metadata.verification_policy", verification_policy)
    return prepared


async def completed(verified: Any) -> tuple:
    settings, incident = verified
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    await run_once(settings, job, Scripted())
    return settings, meta, job


async def test_supported_draft2_normal_entry_point_reaches_host_diagnosis(verified: Any) -> None:
    """Deterministic proposal over real tool captures, without a provider connection."""
    from custodian.agent.provider import ProviderTurn
    from custodian.agent.tools import canonical
    from custodian.evidence.ledger import load_snapshot, utc

    settings, incident = verified
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())

    class CapturedProposal(Scripted):
        async def generate(self, *args: Any, **kwargs: Any) -> ProviderTurn:
            with meta.connect() as conn:
                snapshot = load_snapshot(job, conn)
            signal = snapshot.data["signal"]
            records = [
                (fact, capture["evidence_id"])
                for capture in snapshot.data["evidence"]
                for fact in capture["facts"]["facts"]
            ]
            metric, metric_id = next(
                (f, e)
                for f, e in records
                if f["kind"] == "metric"
                and f["name"] == signal["metric_name"]
                and utc(f["start"]) == utc(signal["window_start"])
            )
            run, run_id = next(
                (f, e)
                for f, e in records
                if f["kind"] == "run" and utc(f["bucket_start"]) == utc(signal["window_start"])
            )
            count, count_id = next(
                (f, e)
                for f, e in records
                if f["kind"] == "count" and f["pipeline_run_id"] == run["pipeline_run_id"]
            )
            change, change_id = next(
                (f, e)
                for f, e in records
                if f["kind"] == "change" and f["artifact_id"] == run["artifact_id"]
            )
            quality, quality_id = next(
                (f, e)
                for f, e in records
                if f["kind"] == "quality"
                and f["pipeline_run_id"] == run["pipeline_run_id"]
                and f["rule_code"] == "contract"
            )
            edge, edge_id = next(
                (edge, e)
                for f, e in records
                if f["kind"] == "dependency"
                for edge in f["edges"]
                if edge["upstream_id"] == run["component_id"]
                and edge["downstream_id"] == signal["component_id"]
            )

            def proposed(
                kind: str,
                predicate: str,
                subject: str,
                field: str,
                value: Any,
                identity: str,
                evidence: list[str],
                **extra: Any,
            ) -> dict:
                return dict(
                    kind=kind,
                    predicate=predicate,
                    subject=subject,
                    object=dict(field=field, value=value, record_id=identity, **extra),
                    relation="supports",
                    evidence_ids=evidence,
                    statement="MOCK proposed interpretation.",
                )

            claims = [
                proposed(
                    "symptom",
                    "metric_lt",
                    metric["component"],
                    "value",
                    metric["value"],
                    metric["metric_id"],
                    [metric_id],
                    comparison_value=signal["baseline"],
                    operands=[
                        dict(record_id=metric["metric_id"], field=k, value=metric[k])
                        for k in ("numerator", "denominator")
                    ],
                ),
                proposed(
                    "mechanism",
                    "count_delta",
                    run["component_id"],
                    "delta",
                    count["delta"],
                    run["pipeline_run_id"],
                    [count_id, run_id],
                    operands=[
                        dict(record_id=run["pipeline_run_id"], field=k, value=count[k])
                        for k in ("downstream_count", "upstream_count")
                    ],
                ),
                proposed(
                    "change",
                    "artifact_change_observed",
                    change["component_id"],
                    "sanitized_diff",
                    change["sanitized_diff"],
                    change["change_id"],
                    [change_id],
                ),
                proposed(
                    "temporal",
                    "precedes",
                    change["component_id"],
                    "effective_at",
                    change["effective_at"],
                    change["change_id"],
                    [change_id, run_id],
                    comparison_value=run["bucket_end"],
                    operands=[
                        dict(
                            record_id=change["change_id"],
                            field="effective_at",
                            value=change["effective_at"],
                        ),
                        dict(
                            record_id=run["pipeline_run_id"],
                            field="bucket_end",
                            value=run["bucket_end"],
                        ),
                    ],
                ),
                proposed(
                    "impact",
                    "edge_observed",
                    edge["downstream_id"],
                    "relation",
                    edge["relation"],
                    edge["edge_id"],
                    [edge_id],
                ),
            ]
            rival = proposed(
                "alternative",
                "rule_violation_observed",
                quality["component_id"],
                "violations",
                quality["violations"],
                quality["pipeline_run_id"],
                [quality_id],
            )
            rival["relation"] = "contradicts"
            draft = dict(
                schema_version="draft-2",
                outcome="candidate",
                summary="MOCK complete proposal",
                candidates=[
                    dict(
                        candidate_key="exclusion",
                        component_id=run["component_id"],
                        mechanism_code="filtering",
                        statement="MOCK proposed cause",
                        status="candidate",
                        claims=claims,
                        missing_items=[],
                    ),
                    dict(
                        candidate_key="rejections",
                        component_id=quality["component_id"],
                        mechanism_code="contract_mismatch",
                        statement="MOCK rival",
                        status="contradicted",
                        claims=[rival],
                        missing_items=[],
                    ),
                ],
                causal_edges=[
                    dict(
                        from_component=edge["upstream_id"],
                        to_component=edge["downstream_id"],
                        relation="observed_effect",
                        evidence_ids=[edge_id],
                    )
                ],
                missing_evidence=[],
                limitations=["Deterministic proposal fixture."],
            )
            return ProviderTurn(
                content={"model": "fixture"},
                text=canonical(draft),
                usage={"input_tokens": 200, "output_tokens": 100, "total_tokens": 300},
            )

    await run_once(settings, job, CapturedProposal())
    result = meta.export(job)
    verification = result["verification"][0]["result"]
    assert result["investigation"]["state"] == "diagnosed", {
        "gates": verification["report"]["missing_evidence"],
        "claims": [(c["candidate_key"], c["state"], c["reason"]) for c in verification["claims"]],
    }
    report = result["verification"][0]["result"]["report"]
    assert (
        report["confidence"]["score"] >= 70
        and report["root_cause"]["mechanism_code"] == "filtering"
    )
    assert result["draft"][0]["schema_version"] == "draft-2"
    assert result["draft"][0]["verification_state"] == "unverified"
    assert (
        result["investigation"]["request_count"] == 1 and result["investigation"]["tool_count"] == 6
    )


async def test_normal_entry_point_persists_host_abstention_and_preserves_draft(
    verified: Any,
) -> None:
    settings, meta, job = await completed(verified)
    result = meta.export(job)
    assert result["investigation"]["state"] == "inconclusive"
    assert result["draft"][0]["verification_state"] == "unverified"
    assert len(result["verification"]) == 1
    record = result["verification"][0]
    assert record["result"]["report"]["root_cause"] is None
    assert record["result"]["report"]["outcome"] == "inconclusive"
    assert result["investigation"]["request_count"] == 1
    assert result["investigation"]["tool_count"] == 6
    assert (
        record["policy_sha256"]
        == result["investigation"]["context"]["verification_policy"]["sha256"]
    )
    client = TestClient(create_app(settings))
    response = client.get(f"/api/v1/investigations/{job}/report")
    assert response.status_code == 200 and response.json()["root_cause"] is None
    assert (
        client.get(f"/api/v1/investigations/{job}/verification").json()["verification_state"]
        == "evaluated"
    )
    assert (
        client.get(f"/api/v1/investigations/{job}/export").json()["draft"][0]["verification_state"]
        == "unverified"
    )
    for suffix in ("report", "verification", "export"):
        assert (
            client.post(
                f"/api/v1/investigations/{job}/{suffix}", json={"confidence": 100}
            ).status_code
            == 405
        )


async def test_append_only_results_replay_and_concurrent_idempotence(verified: Any) -> None:
    _, meta, job = await completed(verified)
    before = meta.export(job)
    with ThreadPoolExecutor(max_workers=2) as pool:
        identities = list(pool.map(lambda _: meta.reverify(job), range(2)))
    assert identities[0] == identities[1]
    after = meta.export(job)
    assert len(after["verification"]) == 1
    for key in ("investigation", "draft", "evidence", "tools", "provider"):
        assert before[key] == after[key]
    for query in (
        "UPDATE app.verification_results SET policy_sha256=repeat('0',64)",
        "DELETE FROM app.verification_results",
    ):
        with pytest.raises(psycopg.errors.InsufficientPrivilege), meta.connect() as conn:
            conn.execute(query)


async def test_historical_records_remain_unverified_until_explicit_append(prepared: Any) -> None:
    settings, incident = prepared
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    await run_once(settings, job, Scripted())
    before = meta.export(job)
    assert before["investigation"]["state"] == "draft_complete"
    assert before["verification"] == []
    client = TestClient(create_app(settings))
    assert client.get(f"/api/v1/investigations/{job}/report").status_code == 409
    assert (
        client.get(f"/api/v1/investigations/{job}/verification").json()["verification_state"]
        == "unverified"
    )
    meta.reverify(job)
    after = meta.export(job)
    assert after["investigation"] == before["investigation"]
    assert after["draft"] == before["draft"] and len(after["verification"]) == 1


async def test_verifier_failure_keeps_original_draft_and_truthful_terminal(
    verified: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import custodian.evidence.report as reports

    settings, incident = verified
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())

    def broken(*args: Any, **kwargs: Any) -> Any:
        raise ValueError("fixture_failure")

    monkeypatch.setattr(reports, "verify_draft", broken)
    await run_once(settings, job, Scripted())
    result = meta.export(job)
    assert result["draft"][0]["draft"]["candidates"]
    assert result["investigation"]["state"] == "failed"
    assert result["investigation"]["termination_code"] == "verification_failed"
    assert result["verification"] == []


async def test_failure_after_result_insert_rolls_back_result_and_terminal_together(
    verified: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, incident = verified
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    original = Metadata.event

    def fail_terminal(conn: Any, identity: Any, kind: str, payload: dict) -> None:
        if kind == "terminal" and payload.get("verification_state") == "evaluated":
            raise RuntimeError("fixture_after_insert")
        original(conn, identity, kind, payload)

    monkeypatch.setattr(Metadata, "event", staticmethod(fail_terminal))
    with pytest.raises(RuntimeError, match="fixture_after_insert"):
        await run_once(settings, job, Scripted())
    result = meta.export(job)
    assert result["draft"][0]["draft"]["candidates"]
    assert result["verification"] == []
    assert result["investigation"]["state"] == "interrupted"


async def test_cancel_during_verification_drains_worker_without_accepted_result(
    verified: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio
    import threading
    import time

    import custodian.evidence.report as reports
    from custodian.evidence.report import VerificationExpired

    settings, incident = verified
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    entered, exited = threading.Event(), threading.Event()

    def wait_for_cancel(*args: Any, **kwargs: Any) -> Any:
        entered.set()
        try:
            while not kwargs["cancelled"]():
                time.sleep(0.01)
            raise VerificationExpired("fixture_cancel")
        finally:
            exited.set()

    monkeypatch.setattr(reports, "verify_draft", wait_for_cancel)
    task = asyncio.create_task(run_once(settings, job, Scripted()))
    assert await asyncio.to_thread(entered.wait, 3)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(task, 3)
    assert exited.is_set()
    result = meta.export(job)
    assert result["verification"] == []
    assert result["investigation"]["state"] in ("interrupted", "inconclusive")
    assert result["draft"][0]["draft"]["candidates"]


async def test_result_integrity_is_enforced_on_all_read_paths(verified: Any) -> None:
    from test_platform import dsn

    settings, _meta, job = await completed(verified)
    with psycopg.connect(dsn(database="custodian")) as conn:
        conn.execute("UPDATE app.verification_results SET result_sha256=repeat('0',64)")
    client = TestClient(create_app(settings))
    for suffix in ("report", "verification", "export"):
        assert client.get(f"/api/v1/investigations/{job}/{suffix}").status_code == 503


def test_restart_with_durable_draft_never_replaces_it(verified: Any) -> None:
    from custodian.agent.contracts import inconclusive

    settings, incident = verified
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    meta.claim(job)
    proposed = inconclusive("fixture_saved_before_restart").model_dump(mode="json")
    meta.store_draft(job, "draft_validated", proposed, [])
    meta.recover()
    result = meta.export(job)
    assert result["draft"][0]["draft"] == proposed
    assert result["investigation"]["state"] == "interrupted"
    assert result["investigation"]["termination_code"] == "service_restart"
