"""Canonical loading over real metadata roles in the isolated no-network cluster."""

from typing import Any
from uuid import uuid4

import psycopg
import pytest
from custodian.agent.framework import initial_requests
from custodian.agent.tools import ToolGateway, canonical
from custodian.db.metadata import Metadata
from custodian.evidence.ledger import digest, load_snapshot
from test_phase04 import prepared as prepared
from test_platform import migrated as migrated
from test_platform import sim as sim

pytestmark = pytest.mark.integration


def collect(settings: Any, incident: Any) -> tuple[Metadata, Any]:
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    meta.claim(job)
    gateway = ToolGateway(settings.logiflow_reader_dsn.get_secret_value(), meta.dsn)
    context = meta.status(job)["context"]
    for call in initial_requests(context):
        assert gateway.call(job, call.name, call.arguments).status in ("ok", "partial")
    args = dict(
        component_id="normalize_transform",
        start_at=context["allowed_start"],
        end_at=context["allowed_end"],
        limit=10,
    )
    for name, extra in (
        ("get_pipeline_runs", {}),
        ("compare_counts", dict(stage_a="eligible", stage_b="normalized")),
        ("get_quality", dict(rule_codes=["contract", "duplicate"])),
        ("get_changes", dict(artifact_kind="transform")),
    ):
        assert gateway.call(job, name, args | extra).status in ("ok", "partial")
    return meta, job


def test_one_consistent_read_hashes_and_no_source_or_usage_changes(prepared: Any) -> None:
    settings, incident = prepared
    meta, job = collect(settings, incident)
    before = meta.export(job)

    class Counting:
        def __init__(self, connection: Any):
            self.connection = connection
            self.queries = 0

        def execute(self, query: str, arguments: tuple) -> Any:
            self.queries += 1
            return self.connection.execute(query, arguments)

    with meta.connect() as conn:
        conn.read_only = True
        counted = Counting(conn)
        snapshot = load_snapshot(job, counted)
        assert counted.queries == 1
    assert snapshot.scope.investigation_id == str(job)
    assert snapshot.data["baseline_windows"]
    assert snapshot.observations and not snapshot.critical_failure, snapshot.integrity
    assert all(result.eligible for result in snapshot.integrity.values())
    for capture in before["evidence"]:
        assert digest(capture["facts"]) == capture["result_hash"]
    after = meta.export(job)
    assert before == after
    assert len(snapshot.serialized.encode()) < 150_000
    assert snapshot.sha256 == digest(snapshot.data)
    with pytest.raises(ValueError, match="unknown_investigation"), meta.connect() as conn:
        load_snapshot(uuid4(), conn)
    meta.finish(job, "interrupted", "test_complete")


def test_retrieval_wrapper_retains_origin_and_does_not_add_independence(prepared: Any) -> None:
    settings, incident = prepared
    meta, job = collect(settings, incident)
    with meta.connect() as conn:
        original = load_snapshot(job, conn)
    capture = original.data["evidence"][0]
    gateway = ToolGateway(settings.logiflow_reader_dsn.get_secret_value(), meta.dsn)
    response = gateway.call(job, "get_evidence", dict(evidence_id=capture["evidence_id"]))
    assert response.status in ("ok", "partial")
    with meta.connect() as conn:
        repeated = load_snapshot(job, conn)
    assert not repeated.critical_failure, repeated.integrity
    assert len(original.observations) == len(repeated.observations)
    assert {o.key for o in original.observations} == {o.key for o in repeated.observations}
    assert repeated.sha256 != original.sha256
    assert canonical(capture) == canonical(repeated.data["evidence"][0])
    meta.finish(job, "interrupted", "test_complete")


def test_metadata_role_cannot_modify_or_delete_captures(prepared: Any) -> None:
    settings, incident = prepared
    meta, job = collect(settings, incident)
    for query in (
        "UPDATE app.evidence SET result_hash=repeat('0',64) WHERE investigation_id=%s",
        "DELETE FROM app.evidence WHERE investigation_id=%s",
        "UPDATE app.tool_calls SET response_sha256=repeat('0',64) WHERE investigation_id=%s",
    ):
        with pytest.raises(psycopg.errors.InsufficientPrivilege), meta.connect() as conn:
            conn.execute(query, (job,))
    meta.finish(job, "interrupted", "test_complete")
