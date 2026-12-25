"""Deterministic package assembly over retained genuine records and labeled mutations."""

from pathlib import Path
from uuid import uuid4

import pytest
from custodian.evidence.ledger import digest
from custodian.remediation.approval import build_package, readable
from custodian.remediation.approval_contracts import (
    ApprovalExport,
    IncidentContext,
    ReviewActor,
    ReviewState,
    SubmitDecision,
)
from custodian.remediation.assessment_contracts import Assessment
from test_remediation_assessment import ROOT, bind, retained


def material() -> tuple:
    recommendation, context = retained()
    assessment = Assessment.model_validate_json(
        (ROOT / "docs/evidence/level2-phase02-native-assessment.json").read_text()
    )
    incident = IncidentContext(
        incident_id=uuid4(),
        signal_id=context.diagnosis["signal_id"],
        title="Deterministic package assembly fixture over retained genuine evidence",
        signal={"component": context.impact["symptom_component"]},
        components=[t.identity for t in recommendation.targets],
        original_investigation_state="inconclusive",
        selected_outcome=context.outcome,
    )
    return recommendation, assessment, context, incident


def package():
    r, a, c, incident = material()
    usage = [dict(operation, stage="recommendation") for operation in r.usage]
    return build_package(
        r, a, c, incident, c.diagnosis["alternatives"], usage, c.source_sha256, 1, None
    )


def export_of(value):
    sha = digest(value.model_dump(mode="json"))
    review = ReviewState(
        package_id=value.package_id,
        package_sha256=sha,
        current_package_id=value.package_id,
        revision=1,
        is_current=True,
        stale_reasons=[],
        engineering_readiness=value.engineering_readiness,
        latest_decision=None,
        effective_review_status="pending",
    )
    return ApprovalExport(
        package_sha256=sha, package=value, review=review, decisions=[]
    ).model_dump(mode="json")


def test_retained_case_package_prioritizes_engineering_conditions_without_rewriting_sources() -> (
    None
):
    r, a, c, incident = material()
    original = [item.model_dump(mode="json") for item in (r, a, c)]
    p = build_package(r, a, c, incident, [], r.usage, c.source_sha256, 1, None)
    assert p.status == "not_applied" and p.engineering_readiness == "conditional"
    assert p.source.assessment_id == a.assessment_id
    assert p.source.assessment_sha256 == digest(original[1])
    assert p.source.recommendation_sha256 == digest(original[0])
    assert p.rca.confidence["score"] == 100
    assert p.incident.original_investigation_state == "inconclusive"
    assert p.incident.selected_outcome == "diagnosed"
    assert p.intervention.proposal == r.model_proposal
    observed = [f for f in p.reasoning_summary if f.code.startswith("population:")]
    assert len(observed) == 3 and all(f.authority == "host_calculation" for f in observed)
    assert len([v for v in p.impact.populations if v.shortfall == 30]) == 2
    assert all(v.authority == "conditional_advice" for v in p.impact.conditional_predictions)
    assert p.rollback.disposition == "referenced_recoverability_unverified"
    codes = {condition.condition_id for condition in p.conditions}
    assert {
        "readiness:conditional",
        "rollback:recoverability",
        "boundary:not_applied",
        "prerequisite:business_policy",
        "prerequisite:complete_source",
    } <= codes
    assert all(item.acknowledgment_meaning == "understood_not_resolved" for item in p.conditions)
    assert any(q.question_id == "unknown:business_policy" for q in p.follow_up_questions)
    assert [item.model_dump(mode="json") for item in (r, a, c)] == original


def test_engineer_markdown_includes_quantities_risks_conditions_versions_and_usage() -> None:
    p = package()
    exported = export_of(p)
    output = readable(exported)
    assert output == readable(exported)
    assert all(line == line.rstrip() for line in output.splitlines())
    for value in (
        str(p.package_id),
        exported["package_sha256"],
        str(p.source.assessment_id),
        "Observed populations",
        "Conditional additional outputs 30",
        "conditional",
        "business",
        "complete",
        "recoverability",
        "Validation plan",
        "Actual provider attribution",
        "not_applied",
        "groq",
        "openai/gpt-oss-120b",
    ):
        assert value in output
    assert output.count("| 90 | distinct_emitted | 60 | 30 |") == 2
    assert "66.67%" in output
    assert "` prerequisite:business_policy `" in output
    assert digest(exported["package"]) == exported["package_sha256"]


@pytest.mark.parametrize(
    "field,value", [("recommendation_id", uuid4()), ("recommendation_sha256", "0" * 64)]
)
def test_assessment_identity_substitution_is_rejected(field: str, value: object) -> None:
    r, a, c, incident = material()
    with pytest.raises(ValueError, match="source_binding"):
        build_package(
            r, a.model_copy(update={field: value}), c, incident, [], [], c.source_sha256, 1, None
        )


@pytest.mark.parametrize(
    "outcome,readiness,disposition",
    [
        ("dismissed", "no_remediation_required", "no_change"),
        ("inconclusive", "further_investigation", "needs_investigation"),
        ("diagnosed", "unsupported_or_unsafe", "abstain"),
    ],
)
def test_non_remediation_packages_cannot_manufacture_an_intervention(
    outcome, readiness, disposition
) -> None:
    r, a, c, incident = material()
    c = c.model_copy(update={"outcome": outcome})
    r = bind(r, c).model_copy(update={"model_proposal": None, "disposition": disposition})
    a = a.model_copy(
        update={
            "recommendation_sha256": digest(r.model_dump(mode="json")),
            "provenance": a.provenance.model_copy(
                update={"context_sha256": r.provenance["context_sha256"]}
            ),
            "disposition": readiness,
        }
    )
    p = build_package(r, a, c, incident, [], [], c.source_sha256, 1, None)
    assert p.intervention is None
    assert [condition.condition_id for condition in p.conditions] == ["boundary:not_applied"]


def test_markup_and_injection_remain_inert_attributed_text() -> None:
    p = package()
    malicious = "<script>alert(1)</script> [click](https://evil.invalid)\n# forged\n| extra | row |"
    p = p.model_copy(update={"decision_summary": malicious})
    rendered = readable(export_of(p))
    assert "<script>" not in rendered and "[click](" not in rendered
    assert "&lt;script&gt;" in rendered
    assert "\n# forged" not in rendered and r"\| extra \| row \|" in rendered


def test_decision_request_cannot_supply_actor_server_time_or_execution_status() -> None:
    request = dict(
        idempotency_key=str(uuid4()),
        package_sha256="a" * 64,
        decision="approve",
        rationale="Deterministic authenticated test review.",
        previous_decision_id=None,
    )
    for field, value in (
        ("actor", "engineer"),
        ("decided_at", "2026-12-25"),
        ("status", "applied"),
    ):
        with pytest.raises(ValueError):
            SubmitDecision.model_validate({**request, field: value})
    with pytest.raises(ValueError):
        ReviewActor(
            kind="individual_engineer",
            subject="claimed-name",
            authentication="operator_token",
            qualification="runtime",
            individually_authenticated_engineer=True,
        )


def test_review_source_modules_have_no_dispatch_or_execution_dependencies() -> None:
    backend = Path(__file__).resolve().parents[2]
    for name in ("remediation/approval.py", "db/approvals.py", "api/approvals.py"):
        source = (backend / "custodian" / name).read_text()
        for forbidden in (
            "subprocess",
            "build_investigation_provider",
            "source_reader",
            "exec(",
            "eval(",
        ):
            assert forbidden not in source


def test_approval_conflict_messages_are_specific_and_safe() -> None:
    from custodian.api.approvals import failure

    assert "stale or digest" in failure(ValueError("decision_package_conflict")).detail
    assert "Another decision was already recorded" in (
        failure(ValueError("decision_head_conflict")).detail
    )
    assert "reconsideration reason" in (
        failure(ValueError("decision_reconsideration_required")).detail
    )
    assert "Acknowledge every published" in (
        failure(ValueError("decision_conditions_required")).detail
    )
    assert "not eligible" in failure(ValueError("decision_endorsement_conflict")).detail
    assert "unresolved question" in failure(ValueError("decision_questions_required")).detail
    assert failure(ValueError("unknown_investigation")).status_code == 404
    assert failure(ValueError("unexpected_internal_db_error")).status_code == 503
    assert "unexpected_internal_db_error" not in (
        failure(ValueError("unexpected_internal_db_error")).detail
    )
