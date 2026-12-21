"""Versioned host reports never promote proposed prose or caller assessments."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from custodian.evidence.ledger import EvidenceSnapshot
from custodian.evidence.report import VerificationExpired, verify_draft
from test_causal_verification import causal_case


def report_case() -> tuple:
    draft, snapshot = causal_case()
    data = snapshot.data
    data["job"] = dict(
        investigation_id=snapshot.scope.investigation_id,
        model_id="deterministic-fixture",
        provider_mode="mock",
        prompt_version="fixture",
        request_count=0,
        tool_count=6,
        input_tokens=0,
        output_tokens=0,
        wall_ms=20,
    )
    data["draft"] = dict(
        investigation_id=snapshot.scope.investigation_id,
        draft=draft.model_dump(mode="json"),
        claim_refs=[],
    )
    return draft, EvidenceSnapshot.from_data(data)


def test_host_projection_and_policy_snapshot_are_reproducible() -> None:
    draft, snapshot = report_case()
    now = datetime.now(UTC)
    first = verify_draft(draft, snapshot, verified_at=now)
    second = verify_draft(draft, snapshot, verified_at=now)
    assert first.data == second.data
    assert first.report.root_cause and first.report.outcome == "diagnosed"
    assert first.report.missing_evidence == []
    assert "Untrusted" not in first.report.model_dump_json()
    assert first.data["snapshot_sha256"] == snapshot.sha256
    assert first.data["policy_sha256"]
    mutated = first.data
    mutated["report"]["confidence"]["score"] = 0
    assert first.report.confidence.score >= 70
    assert first.data["proposed_draft"] == draft.model_dump(mode="json")


def test_rival_projection_uses_measured_counterevidence_for_its_verdict() -> None:
    draft, snapshot = report_case()
    result = verify_draft(draft, snapshot)
    rival = result.report.alternatives[0]
    assert rival.status == "contradicted" and rival.contradiction_ids
    reasons = {claim["claim_id"]: claim["reason"] for claim in result.data["claims"]}
    assert all(
        reasons[str(identity)] == "mechanism_counterevidence"
        for identity in rival.contradiction_ids
    )


def test_unsupported_claims_abstain_without_erasing_proposal() -> None:
    draft, snapshot = report_case()
    draft.candidates[0].claims[0].object.operands = None
    data = snapshot.data
    data["draft"]["draft"] = draft.model_dump(mode="json")
    snapshot = EvidenceSnapshot.from_data(data)
    result = verify_draft(draft, snapshot)
    assert result.report.outcome == "inconclusive" and result.report.root_cause is None
    assert result.report.missing_evidence
    assert result.data["proposed_draft"]["candidates"]


def test_expired_and_cancelled_verification_stops_between_bounded_steps() -> None:
    draft, snapshot = report_case()
    with pytest.raises(VerificationExpired):
        verify_draft(draft, snapshot, deadline_at=datetime.now(UTC) - timedelta(seconds=1))
    calls = 0

    def cancelled() -> bool:
        nonlocal calls
        calls += 1
        return calls > 1

    with pytest.raises(VerificationExpired):
        verify_draft(draft, snapshot, cancelled=cancelled)
    assert calls == 2


def test_foreign_snapshot_and_modified_draft_identity_fail_closed() -> None:
    draft, snapshot = report_case()
    data = snapshot.data
    data["job"]["investigation_id"] = str(uuid4())
    with pytest.raises(ValueError, match="snapshot_identity"):
        verify_draft(draft, EvidenceSnapshot.from_data(data))
    data = snapshot.data
    draft.candidates[0].statement = "A different proposal"
    with pytest.raises(ValueError, match="draft_identity"):
        verify_draft(draft, EvidenceSnapshot.from_data(data))


def test_new_registered_policy_reverification_preserves_original_policy() -> None:
    draft, snapshot = report_case()
    data = snapshot.data
    data["job"]["context"] = {
        "verification_policy": {"configuration": {"version": "older-policy"}, "sha256": "0" * 64}
    }
    prior = EvidenceSnapshot.from_data(data)
    with pytest.raises(ValueError, match="verification_policy_changed"):
        verify_draft(draft, prior)
    result = verify_draft(draft, prior, retrospective=True)
    assert (
        result.data["original_verification_policy"] == data["job"]["context"]["verification_policy"]
    )
    assert result.data["policy"]["version"] == "evidence-verifier-v1"


def test_missing_evidence_and_measured_healthy_contradiction_both_abstain() -> None:
    draft, snapshot = report_case()
    data = snapshot.data
    data["evidence"] = []
    data["tools"] = []
    result = verify_draft(draft, EvidenceSnapshot.from_data(data))
    assert result.report.outcome == "inconclusive" and result.report.root_cause is None
    from test_evidence_integrity import rehash

    data = snapshot.data
    for capture, tool in zip(data["evidence"], data["tools"], strict=True):
        for fact in capture["facts"]["facts"]:
            if fact["kind"] == "metric":
                fact.update(value=1, numerator=50)
        rehash(capture, tool)
    result = verify_draft(draft, EvidenceSnapshot.from_data(data))
    assert result.report.outcome == "inconclusive" and result.report.root_cause is None
    assert any(c["state"] == "contradicted" for c in result.data["claims"])


def test_snapshot_upper_bound_and_metadata_outage_are_bounded() -> None:
    from custodian.config import Settings
    from custodian.main import create_app
    from fastapi.testclient import TestClient

    _, snapshot = report_case()
    data = snapshot.data
    size = len(snapshot.serialized.encode())
    data["padding"] = "x" * (1_999_900 - size)
    large = EvidenceSnapshot.from_data(data)
    assert len(large.serialized.encode()) < 2_000_000
    assert large.sha256
    data["padding"] += "x" * 200
    with pytest.raises(ValueError, match="snapshot_size"):
        EvidenceSnapshot.from_data(data)
    client = TestClient(create_app(Settings(_env_file=None, app_env="test", provider_mode="mock")))
    for suffix in ("report", "verification", "export"):
        response = client.get(f"/api/v1/investigations/{uuid4()}/{suffix}")
        assert response.status_code == 503


def test_report_keeps_multi_hop_dependency_steps_in_path_order() -> None:
    from custodian.evidence.ledger import observation_key
    from test_evidence_integrity import rehash

    draft, snapshot = report_case()
    data = snapshot.data
    for capture, tool in zip(data["evidence"], data["tools"], strict=True):
        fact = capture["facts"]["facts"][0]
        if fact["kind"] != "dependency":
            continue
        first = fact["edges"][0] | dict(downstream_id="contract_validate")
        second = first | dict(
            edge_id=str(uuid4()), upstream_id="contract_validate", downstream_id="tracking_mart"
        )
        ref = capture["facts"]["source_refs"][0]
        first_key = observation_key(dict(kind="edge", **first), ref)
        second_key = observation_key(dict(kind="edge", **second), ref)
        if first_key < second_key:
            first["edge_id"], second["edge_id"] = second["edge_id"], first["edge_id"]
        fact.update(
            edges=[first, second],
            nodes=["normalize_transform", "contract_validate", "tracking_mart"],
            path_candidates=[["normalize_transform", "contract_validate", "tracking_mart"]],
        )
        ref["record_ids"] = [first["edge_id"], second["edge_id"]]
        capture["record_refs"] = capture["facts"]["source_refs"]
        draft.candidates[0].claims[-1].object.record_id = UUID(second["edge_id"])
        rehash(capture, tool)
    data["draft"]["draft"] = draft.model_dump(mode="json")
    result = verify_draft(draft, EvidenceSnapshot.from_data(data))
    assert result.report.outcome == "diagnosed"
    assert [(step.from_component, step.to_component) for step in result.report.causal_chain] == [
        ("normalize_transform", "contract_validate"),
        ("contract_validate", "tracking_mart"),
    ]
