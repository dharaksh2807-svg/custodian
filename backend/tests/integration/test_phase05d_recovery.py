"""Compact decisions through normal worker and HTTP workflow. Scripted AI only."""

import json
from typing import Any
from uuid import uuid4

import pytest
from custodian.agent.provider import ProviderTurn
from custodian.config import Settings
from custodian.db.metadata import Metadata
from custodian.main import create_app
from custodian.remediation.context import load_imported_context
from custodian.remediation.service import generate
from fastapi.testclient import TestClient
from test_approval_workflow import request_for
from test_imported_investigation import ImportedScript
from test_phase04 import prepared as prepared
from test_platform import migrated as migrated
from test_platform import sim as sim
from test_quota_separation import quota_case as quota_case
from test_remediation import Advice, imported

pytestmark = pytest.mark.integration


class CompactDecision(ImportedScript):
    diagnostic_contract = True

    async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
        self.turns += 1
        assert kwargs["final"]
        packet = json.loads(contents[0]["user"])
        choices = packet["comparison_choices"]
        cause = next(choice for choice in choices if not choice["satisfied"])
        return ProviderTurn(
            content={"model": "SCRIPTED"},
            text=json.dumps(
                dict(
                    outcome="candidate",
                    summary="SCRIPTED captured comparison selection",
                    cause=cause["id"],
                    alternatives=[
                        dict(
                            option=cause["rivals"][0],
                            assessment="SCRIPTED passing competing mechanism",
                        )
                    ],
                    missing_evidence=[],
                    limitations="Scripted transport, no live qualification",
                )
            ),
            usage={"input_tokens": 100, "output_tokens": 100, "total_tokens": 200},
        )


class CompactAdvice(Advice):
    async def generate(self, *args: Any, **kwargs: Any) -> ProviderTurn:
        turn = await super().generate(*args, **kwargs)
        payload = json.loads(turn.text)
        payload.pop("target_ids")
        payload.update(intervention_id="I1", validation_refs=[payload["evidence_refs"][0]])
        turn.text = json.dumps(payload)
        return turn


class AbstainingDecision(CompactDecision):
    async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
        turn = await super().generate(contents, system, **kwargs)
        payload = json.loads(turn.text)
        payload.update(
            outcome="inconclusive",
            cause=None,
            alternatives=[],
            missing_evidence=["SCRIPTED request for additional causal observations"],
        )
        turn.text = json.dumps(payload)
        return turn


async def test_compact_abstention_preserves_exact_public_output_and_original_hash(prepared):
    import hashlib

    settings, _ = prepared
    settings = Settings(**(settings.model_dump() | {"job_max_requests": 3}))
    meta, provider = Metadata(settings), AbstainingDecision()
    job, _ = await imported(settings, provider)
    assert meta.status(job)["state"] == "inconclusive"
    with meta.connect() as conn:
        audit = conn.execute(
            "SELECT details FROM app.audit_events WHERE investigation_id=%s "
            "AND action='imported_model_output' ORDER BY audit_id DESC LIMIT 1",
            (job,),
        ).fetchone()["details"]
    assert audit["public_output"] is not None
    assert audit["public_output"]["cause"] is None
    assert audit["public_output"]["limitations"] == "Scripted transport, no live qualification"
    assert hashlib.sha256(audit["model_text"].encode()).hexdigest() == audit["original_sha256"]


async def test_compact_imported_rca_to_actionable_package_and_authenticated_review(prepared):
    settings, _ = prepared
    meta, provider = Metadata(settings), CompactDecision()
    job, session = await imported(settings, provider)
    context = load_imported_context(meta, job, session)
    assert context.outcome == "diagnosed" and provider.turns == 1
    assert meta.status(job)["request_count"] == 1
    assert 0 < meta.status(job)["tool_count"] <= 12
    recommendation = await generate(
        settings, context, str(session), uuid4(), provider=CompactAdvice()
    )
    assert recommendation.disposition == "recommend"
    assert recommendation.host_validation == "grounding_checked"
    with TestClient(create_app(settings)) as client:
        client.cookies.set("custodian_judge_session", f"test-remediation-{session}")
        base = f"/api/v1/judge/investigations/{job}"
        assessed = client.post(
            f"{base}/recommendations/{recommendation.recommendation_id}/assessments"
        )
        assert assessed.status_code == 200, assessed.text
        response = client.post(
            base + "/approval-packages",
            json=dict(
                recommendation_id=str(recommendation.recommendation_id),
                assessment_id=assessed.json()["assessment_id"],
                expected_previous_package_id=None,
            ),
        )
        assert response.status_code == 200, response.text
        from custodian.remediation.approval_contracts import ApprovalPackage

        package = ApprovalPackage.model_validate(response.json())
        reviewed = client.post(
            f"{base}/approval-packages/{package.package_id}/decisions",
            json=request_for(package).model_dump(mode="json"),
        )
        assert reviewed.status_code == 200, reviewed.text
        assert reviewed.json()["actor"]["qualification"] == "authenticated_test"
        assert reviewed.json()["status"] == "not_applied"
        assert (
            client.get(f"{base}/approval-packages/{package.package_id}/export.json").status_code
            == 200
        )
    with meta.connect() as conn:
        audit = conn.execute(
            "SELECT details FROM app.audit_events WHERE investigation_id=%s "
            "AND action='imported_model_output' ORDER BY audit_id DESC LIMIT 1",
            (job,),
        ).fetchone()
        translation = conn.execute(
            "SELECT details FROM app.audit_events WHERE investigation_id=%s "
            "AND action='imported_translation' ORDER BY audit_id DESC LIMIT 1",
            (job,),
        ).fetchone()
    assert audit["details"]["public_output"]["cause"].startswith("B")
    assert translation["details"]["model_contract"] == "snapshot-decisions-3"


async def test_recovery_allowance_is_owner_only_bounded_and_separate_from_independent(quota_case):
    from custodian.agent.execution import Execution
    from custodian.db.imported import ImportedStore
    from custodian.db.metadata import InvestigationError
    from custodian.portable import inspect_bundle

    live_settings, _, _ = quota_case
    settings = live_settings.model_copy(update={"provider_mode": "mock"})
    meta = Metadata(settings)
    _, session = await imported(settings)
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    root = root.parent if root.name == "backend" else root
    bundle = inspect_bundle(root / "examples/portable/sample-01", "bundle.json")
    store = ImportedStore(settings)
    with pytest.raises(InvestigationError, match="owner_qualification_requires_owner_development"):
        store.enqueue(session, bundle, uuid4(), kind="custom", recovery_qualification=True)
    execution = Execution.resolve(meta, "owner_development")
    for _ in range(2):
        job = store.enqueue(
            session,
            bundle,
            uuid4(),
            kind="custom",
            execution=execution,
            recovery_qualification=True,
        )
        assert meta.status(job)["context"]["qualification_checkpoint"] == (
            "level2-phase05d-development-1"
        )
        meta.finish(job, "inconclusive", "SCRIPTED_allowance_test")
    with pytest.raises(InvestigationError, match="owner_qualification_budget"):
        store.enqueue(
            session,
            bundle,
            uuid4(),
            kind="custom",
            execution=execution,
            recovery_qualification=True,
        )
