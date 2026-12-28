"""Real isolated source/metadata workflow with explicitly scripted providers."""

import json
import time
from uuid import uuid4

import psycopg
import pytest
from custodian.agent.provider import ProviderError, ProviderTurn
from custodian.agent.tool_contracts import ToolResponse
from custodian.config import Settings
from custodian.db.approvals import ApprovalStore
from custodian.db.assessments import AssessmentStore
from custodian.db.metadata import Metadata
from custodian.evidence.ledger import digest, load_snapshot
from custodian.monitor.coordinator import run_once
from custodian.monitor.service import poll
from custodian.remediation.approval_contracts import CreatePackage
from custodian.remediation.context import load_native_context
from custodian.remediation.service import generate
from test_phase04 import Scripted
from test_platform import dsn, ticks
from test_platform import migrated as migrated
from test_platform import sim as sim
from tests.concurrent_helpers import controlled_proposal

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    "mapping,fail_second,initial_complete",
    [
        (False, False, False),
        (True, False, False),
        (False, "provider", False),
        (False, "abstain", False),
        (False, "replace", False),
        (False, False, True),
    ],
)
async def test_concurrent_residual_review_and_immutable_package(
    sim, mapping, fail_second, initial_complete
):
    sim.seed_history()
    ticks(sim, 5)
    settings = Settings(
        _env_file=None,
        app_env="test",
        provider_mode="mock",
        provider_max_retries=0,
        custodian_meta_dsn=dsn("custodian_meta", "custodian"),
        logiflow_reader_dsn=dsn("custodian_reader"),
    )
    poll(settings)
    sim.settings.sim_control_path.write_text(
        json.dumps(
            dict(transform="v4" if mapping else "v2", duplicates=True, contract="1", volume=1)
        )
    )
    ticks(sim, 19)
    poll(settings)
    meta = Metadata(settings)
    with meta.connect() as conn:
        incident = conn.execute(
            "SELECT incident_id FROM app.incidents i JOIN app.signals s USING(signal_id) "
            "WHERE s.metric_name=%s ORDER BY s.window_start LIMIT 1",
            ("invalid_sequence_rate" if mapping else "completeness_ratio",),
        ).fetchone()["incident_id"]
    job = meta.enqueue(incident, uuid4())

    class Proposal(Scripted):
        diagnostic_contract = not fail_second

        async def generate(self, *args, **kwargs):
            self.turns += 1
            if fail_second == "provider" and self.turns == 2:
                raise ProviderError("service_unavailable", "CONTROLLED 503", status_code=503)
            if fail_second == "abstain" and self.turns == 2:
                from custodian.agent.contracts import inconclusive

                return ProviderTurn(
                    content={}, text=inconclusive("unknown_residual").model_dump_json()
                )
            with meta.connect() as conn:
                snapshot = load_snapshot(job, conn)
            captures = [ToolResponse.model_validate(e["facts"]) for e in snapshot.data["evidence"]]
            draft = controlled_proposal(
                snapshot.data["job"]["context"],
                captures,
                mapping,
                second=initial_complete or self.turns > 1,
                cause_bindings=not fail_second,
            )
            if fail_second == "replace" and self.turns == 2:
                # A qualified second cause cannot erase the already-supported first.
                draft.candidates[0].mechanism_code = "dependency_failure"
            return ProviderTurn(
                content={},
                text=json.dumps(draft) if isinstance(draft, dict) else draft.model_dump_json(),
                usage=dict(input_tokens=100, output_tokens=200, total_tokens=300),
            )

    provider = Proposal()
    started = time.monotonic()
    await run_once(settings, job, provider)
    investigation_seconds = time.monotonic() - started
    export = meta.export(job)
    report = export["verification"][-1]["result"]["report"]
    assert provider.turns == (1 if initial_complete else 2), export["investigation"][
        "termination_code"
    ]
    assert report["outcome"] == "diagnosed", report
    assert report["root_cause"]["mechanism_code"] == ("mapping" if mapping else "filtering")
    assert len(report["additional_root_causes"]) == (0 if fail_second else 1)
    assert report["diagnosis_scope"] == (
        "partial" if fail_second else "captured_anomalies_accounted"
    )
    calls = [(t["tool_name"], json.dumps(t["arguments"], sort_keys=True)) for t in export["tools"]]
    assert len(calls) == len(set(calls)) and len(calls) <= 8
    measurement = dict(
        kind="controlled_provider_isolated_postgres",
        mapping=mapping,
        fail_second=fail_second,
        initial_complete=initial_complete,
        investigation_seconds=investigation_seconds,
        tool_calls=len(calls),
        scripted_investigation_turns=provider.turns,
        external_operations=0,
        actual_tokens=None,
        roots=[report["root_cause"], *report["additional_root_causes"]],
        scope=report["diagnosis_scope"],
    )
    if fail_second:
        assert report["residual_anomalies"]
        print("R3_CONTROLLED_RESULT " + json.dumps(measurement, default=str))
        return
    assert report["additional_root_causes"][0]["component_id"] == "raw_ingest"
    source = load_native_context(meta, job)
    assert {t.identity for t in source.targets} == {"normalize_transform", "raw_ingest"}

    class Advice(Scripted):
        async def generate(self, contents, system, **kwargs):
            packet = json.loads(contents[0]["user"])
            from custodian.remediation.engine import intervention_catalog

            choices = intervention_catalog(source)
            # Mock selects all independently verified causes. Semantic corrections
            # for mapping are rendered from requirements by production code.
            value = dict(
                disposition="recommend",
                category="configuration",
                intervention_ids=[choice["id"] for choice in choices],
                component_interventions=[
                    dict(
                        target_id=choice["target_id"],
                        intervention=(
                            "Review duplicate input production and correct repeated emission "
                            "before intake; "
                            "preserve the existing deduplication guard. "
                            "Confirm event identities before replay."
                            if choice["target_id"].endswith("raw_ingest")
                            else "Remove only the captured unintended exclusion "
                            "after reviewing the complete source; "
                            "preserve validation and deduplication."
                        ),
                    )
                    for choice in choices
                ],
                validation_refs=[item["ref"] for item in packet["source"]["evidence"][:2]],
                evidence_refs=[],
                causal_explanation="SCRIPTED separate populations support two causes.",
                rationale="Review upstream input correction and downstream behavior separately.",
                expected_effects=[
                    "Conditionally reduce repeats and restore required unique outputs."
                ],
                assumptions=["Captured requirements remain authoritative."],
                alternatives=[],
                missing_information=[
                    "Full live producer source and safe replay identities are unavailable."
                ],
                risks=["Replaying emitted events can create new duplicates."],
                validation=[
                    "Check raw repeats and unique eligible/output totals independently, "
                    "then downstream sequence."
                ],
                rollback=["Stop and escalate; never restore a captured violating state."],
                patch=None,
            )
            return ProviderTurn(
                content={},
                text=json.dumps(value),
                usage=dict(input_tokens=100, output_tokens=200, total_tokens=300),
            )

    started = time.monotonic()
    recommendation = await generate(settings, source, "operator", uuid4(), provider=Advice())
    assert recommendation.host_validation == "grounding_checked", recommendation
    assert len(recommendation.model_proposal.component_interventions) == 2
    if mapping:
        mapping_plan = next(
            p.intervention
            for p in recommendation.model_proposal.component_interventions
            if p.target_id == "component:normalize_transform"
        )
        for source_value in ("created", "delivered"):
            assert "tracking_status_mapping." + source_value in mapping_plan
            assert f'The proposed actual value is "{source_value}"' in mapping_plan
    assessment = AssessmentStore(settings).generate(
        recommendation.recommendation_id, job, "operator"
    )
    if mapping:
        assert "tracking_status_mapping." in assessment.rollback.procedure[0]
        assert "Never restore a captured violating state" in assessment.rollback.procedure[1]
    store = ApprovalStore(settings)
    package = store.create(
        CreatePackage(
            recommendation_id=recommendation.recommendation_id,
            assessment_id=assessment.assessment_id,
            expected_previous_package_id=None,
        ),
        job,
        "operator",
    )
    frozen = store.export(package.package_id, job, "operator")
    assert digest(frozen["package"]) == frozen["package_sha256"]
    assert package.status == "not_applied" and package.rca.additional_root_causes
    assert not frozen["decisions"] and frozen["review"]["effective_review_status"] == "pending"
    with pytest.raises(psycopg.errors.InsufficientPrivilege), meta.connect() as conn:
        conn.execute("UPDATE app.approval_packages SET result_sha256=repeat('0',64)")
    measurement.update(
        recommendation_and_package_seconds=time.monotonic() - started,
        recommendation=recommendation.disposition,
        component_interventions=[
            p.model_dump() for p in recommendation.model_proposal.component_interventions
        ],
        engineering_readiness=package.engineering_readiness,
        scripted_recommendation_turns=1,
        package_sha256=frozen["package_sha256"],
        status=package.status,
    )
    print("R3_CONTROLLED_RESULT " + json.dumps(measurement, default=str))
