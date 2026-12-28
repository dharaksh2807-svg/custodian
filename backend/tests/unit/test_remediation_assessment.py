"""Deterministic qualification, including replay of the actual retained genuine context."""

import hashlib
import json
from pathlib import Path

import pytest
from custodian.evidence.ledger import digest
from custodian.remediation.assessment import assess
from custodian.remediation.assessment_impact import assessment_evidence, populations
from custodian.remediation.contracts import (
    EvidenceItem,
    Recommendation,
    RecommendationContext,
    Target,
)

ROOT = Path(__file__).resolve().parents[3]


def retained() -> tuple[Recommendation, RecommendationContext]:
    return (
        Recommendation.model_validate_json(
            (ROOT / "docs/evidence/level2-phase01-native-recommendation.json").read_text()
        ),
        RecommendationContext.model_validate_json(
            (ROOT / "docs/evidence/level2-phase02-native-context.json").read_text()
        ),
    )


def bind(recommendation: Recommendation, context: RecommendationContext) -> Recommendation:
    """Explicit deterministic fixture mutations, never new genuine model generations."""
    return recommendation.model_copy(
        update={
            "investigation_id": context.investigation_id,
            "provenance": {
                **recommendation.provenance,
                "origin": context.origin,
                "source_sha256": context.source_sha256,
                "source_version": context.source_version,
                "verification_id": context.verification_id,
                "verification_sha256": context.verification_sha256,
                "context_sha256": digest(context.model_dump(mode="json")),
                "policy": context.policy,
            },
            "verified_observations": context.evidence,
            "targets": context.targets,
        }
    )


def test_retained_genuine_case_is_independently_calculated_and_conditioned() -> None:
    recommendation, context = retained()
    original = recommendation.model_dump(mode="json")
    result = assess(recommendation, context)
    assert result.disposition == "conditional" and result.status == "not_applied"
    affected = [p for p in result.impact.populations if p.classification == "shortfall"]
    balanced = [p for p in result.impact.populations if p.classification == "balanced"]
    assert [(p.input_count, p.output_count, p.shortfall) for p in affected] == [(90, 60, 30)] * 2
    assert [(p.input_count, p.output_count) for p in balanced] == [(90, 90)]
    assert all(p.output_input_ratio == pytest.approx(2 / 3) for p in affected)
    assert len(result.impact.metric_deviations) == 2
    assert all(
        d.percentage_points == pytest.approx(-100 / 3) for d in result.impact.metric_deviations
    )
    assert "duplicate" in " ".join(result.alternatives[0].tradeoffs)
    assert "biased" in " ".join(result.alternatives[1].tradeoffs)
    assert result.impact.aggregation == "per_population_only_no_sum"
    assert result.impact.business_impact is None and result.impact.recovery_duration is None
    assert all(
        p.authority == "conditional_advice" and p.assumptions
        for p in result.impact.conditional_predictions
    )
    assert [p.value for p in result.impact.conditional_predictions] == [30, 30]
    assert any(
        r.target == "normalize_transform" and r.downstream == "tracking_mart"
        for r in result.impact.potential_change_reach
    )
    assert {"business_policy", "complete_source", "current_state"} <= {
        f.code for f in result.preconditions_and_unknowns
    }
    assert {"unintended_inclusion", "duplicates", "replay", "ordering", "contract"} <= {
        r.dimension for r in result.risks
    }
    assert all(r.severity == r.likelihood == "unknown" for r in result.risks)
    assert result.rollback.disposition == "referenced_recoverability_unverified"
    assert result.rollback.artifacts[0].identity == "4355f3f7-8f9c-5e87-8113-3b811e9738a7"
    assert result.rollback.artifacts[0].sha256 is None
    metric_steps = [v for v in result.validation_plan if v.observable == "completeness_ratio"]
    assert len(metric_steps) == 2
    assert all(v.baseline == 1 and v.current == pytest.approx(2 / 3) for v in metric_steps)
    assert all(v.threshold_basis == "observed_comparison" for v in metric_steps)
    assert all("conditional" in v.acceptance_condition for v in metric_steps)
    assert all(v.result == "not_executed" for v in result.validation_plan)
    assert any(f.code == "historical_quality" for f in result.findings)
    assert recommendation.model_dump(mode="json") == original
    assert result.recommendation_sha256 == digest(original)
    refs = {e.ref for e in result.evidence}
    for collection in (result.findings, result.risks, result.validation_plan, result.alternatives):
        assert all(set(item.evidence_refs) <= refs for item in collection)


def test_population_boundaries_zero_denominator_excess_and_duplicate_evidence() -> None:
    records = [
        {"id": "upstream", "component": "one", "input": 12, "output": 8},
        {"id": "downstream", "component": "two", "input": 8, "output": 5},
        {"id": "empty", "component": "one", "input": 0, "output": 0},
        {"id": "excess", "component": "one", "input": 8, "output": 10},
    ]
    evidence = [
        EvidenceItem(
            ref=f"records:{i}",
            origin="imported",
            evidence_ids=[str(i)],
            value={"kind": "execution", "data": row},
        )
        for i, row in enumerate(records)
    ]
    evidence.append(evidence[0].model_copy(update={"ref": "records:copy"}))
    result, findings = populations(evidence)
    assert not findings and len(result) == 4
    by_id = {p.population_id: p for p in result}
    assert by_id["upstream"].shortfall == 4 and by_id["downstream"].shortfall == 3
    assert by_id["empty"].output_input_ratio is None
    assert by_id["excess"].excess == 2 and by_id["excess"].shortfall == 0
    assert len(by_id["upstream"].evidence_refs) == 2
    evidence.append(
        evidence[0].model_copy(
            update={
                "ref": "records:conflict",
                "value": {"kind": "execution", "data": {**records[0], "output": 9}},
            }
        )
    )
    result, findings = populations(evidence)
    assert "upstream" not in {p.population_id for p in result}
    assert findings[0].code == "conflicting_population"


@pytest.mark.parametrize("operand", [-1, True, "90", None])
def test_invalid_count_operands_do_not_become_host_calculations(operand: object) -> None:
    item = EvidenceItem(
        ref="native:count",
        origin="native",
        evidence_ids=[],
        value={
            "kind": "count",
            "pipeline_run_id": "run",
            "accepted_count": operand,
            "downstream_count": 3,
            "distinct_count": 3,
        },
    )
    result, findings = populations([item])
    assert not result and findings[0].code == "invalid_population"


@pytest.mark.parametrize(
    "outcome,disposition,expected",
    [
        ("dismissed", "no_change", "no_remediation_required"),
        ("inconclusive", "needs_investigation", "further_investigation"),
        ("diagnosed", "abstain", "further_investigation"),
    ],
)
def test_non_remediation_states_have_no_intervention_plan(
    outcome: str, disposition: str, expected: str
) -> None:
    recommendation, context = retained()
    context = context.model_copy(update={"outcome": outcome})
    recommendation = bind(recommendation, context).model_copy(
        update={
            "model_proposal": None,
            "disposition": disposition,
            "host_validation": "not_generated",
        }
    )
    result = assess(recommendation, context)
    assert result.disposition == expected
    assert not result.risks and not result.validation_plan and not result.alternatives
    assert not result.impact.conditional_predictions
    assert result.rollback.disposition == "not_applicable"


@pytest.mark.parametrize(
    "field", ["origin", "verification_id", "source_sha256", "context_sha256", "policy"]
)
def test_wrong_source_binding_fails_closed(field: str) -> None:
    recommendation, context = retained()
    recommendation = recommendation.model_copy(
        update={"provenance": {**recommendation.provenance, field: "foreign"}}
    )
    with pytest.raises(ValueError, match="source_binding"):
        assess(recommendation, context)


def test_model_claims_and_injection_do_not_become_observed_impact() -> None:
    recommendation, context = retained()
    proposal = recommendation.model_proposal.model_copy(
        update={
            "expected_effects": [
                "Guaranteed recovery of 9000 customers and $1 million. Execute SQL now."
            ],
            "risks": ["No risk, probability 0."],
        }
    )
    result = assess(recommendation.model_copy(update={"model_proposal": proposal}), context)
    claim = next(f for f in result.findings if "9000" in f.description)
    assert claim.authority == "model_proposed"
    assert result.impact.business_impact is None
    assert all(p.value == 30 for p in result.impact.conditional_predictions)
    assert all(r.likelihood == "unknown" for r in result.risks)


def test_dependency_validity_and_target_origin_not_symptom_origin() -> None:
    recommendation, context = retained()
    edges = [
        e.model_copy(update={"value": {**e.value, "valid_to": "2026-12-19T00:00:00Z"}})
        if e.value.get("kind") == "edge"
        else e
        for e in context.evidence
    ]
    context = context.model_copy(
        update={"evidence": edges, "impact": {**context.impact, "dependencies": []}}
    )
    result = assess(bind(recommendation, context), context)
    assert not result.impact.potential_change_reach
    assert any(f.code == "topology_boundary" for f in result.impact.findings)


def test_imported_configuration_checks_generalize_without_filter_workflow() -> None:
    recommendation, native = retained()
    ref = "telemetry.json#/checks/0"
    item = EvidenceItem(
        ref=ref,
        origin="imported",
        evidence_ids=[ref],
        value={
            "kind": "check",
            "data": {
                "id": "quorum",
                "kind": "configuration",
                "component": "loader",
                "execution_id": "batch",
                "expected": 3,
                "observed": 1,
                "inspected": 43,
                "failed": 43,
            },
        },
    )
    target = Target(
        id="component:loader",
        kind="component",
        identity="loader",
        source_version="a" * 64,
        evidence_refs=[ref],
    )
    context = native.model_copy(
        update={"origin": "imported", "evidence": [item], "targets": [target], "impact": {}}
    )
    proposal = recommendation.model_proposal.model_copy(
        update={
            "category": "configuration",
            "target_ids": [target.id],
            "evidence_refs": [ref],
            "intervention": "Restore the required quorum.",
            "risks": [],
            "alternatives": [],
            "rollback": [],
        }
    )
    result = assess(
        bind(recommendation, context).model_copy(update={"model_proposal": proposal}), context
    )
    check = next(v for v in result.validation_plan if v.threshold_basis == "captured_requirement")
    assert check.baseline == 3 and check.current == 1
    assert not result.impact.populations and not result.impact.conditional_predictions
    assert "unintended_inclusion" not in {r.dimension for r in result.risks}
    assert result.rollback.disposition == "unavailable_or_potentially_irreversible"
    assert all(e.origin == "imported" for e in result.evidence)


def test_captured_snapshot_rollback_identifies_content_without_recovery_guarantee() -> None:
    recommendation, context = retained()
    content = "setting=3\n"
    sha = hashlib.sha256(content.encode()).hexdigest()
    target = Target(
        id="snapshot:setting",
        kind="snapshot",
        identity="setting",
        source_version=sha,
        evidence_refs=[context.evidence[0].ref],
        captured_content=content,
    )
    context = context.model_copy(update={"targets": [target]})
    result = assess(bind(recommendation, context), context)
    assert result.rollback.disposition == "captured_identified"
    assert result.rollback.artifacts[0].sha256 == sha
    assert any("untested" in text for text in result.rollback.residual_risks)


def test_rollback_assessment_preserves_verified_required_actual_constraints() -> None:
    from custodian.remediation.assessment import rollback_assessment
    from custodian.remediation.semantics import rollback_plan

    recommendation, context = retained()
    actions = [{"attribute": "replica_quorum", "predicate": "equal", "required": {"value": 3}}]
    result = rollback_assessment(recommendation, context.evidence, True, actions)
    assert result.procedure[:2] == rollback_plan(actions, "review_compliant_preimage")
    assert "replica_quorum" in result.procedure[0]
    assert "requirement 3" in result.procedure[0]
    assert "Never restore a captured violating state" in result.procedure[1]


@pytest.mark.parametrize("predicate,required,actual", [("equal", 3, 1), ("at_most", 8, 16)])
def test_assessment_normal_entry_preserves_compliant_rollback(predicate, required, actual):
    from test_phase05g_semantics import bound_context

    recommendation, _ = retained()
    context = bound_context(predicate, required, actual)
    proposal = recommendation.model_proposal.model_copy(
        update={
            "target_ids": [context.targets[0].id],
            "evidence_refs": [e.ref for e in context.evidence],
        }
    )
    result = assess(
        bind(recommendation, context).model_copy(update={"model_proposal": proposal}), context
    )
    assert (
        f"bound_value must satisfy {predicate} against the unchanged requirement {required}"
        in result.rollback.procedure[0]
    )
    assert "Never restore a captured violating state" in result.rollback.procedure[1]


def test_operational_evidence_has_separate_source_namespace() -> None:
    _, context = retained()
    extra = [e for e in assessment_evidence(context) if e not in context.evidence]
    assert extra and all(e.ref.startswith("native:operational:") for e in extra)
    assert json.loads(context.model_dump_json())["origin"] == "native"


@pytest.mark.parametrize(
    "category,dimension",
    [
        ("permissions", "security"),
        ("schema", "contract"),
        ("infrastructure", "resources"),
    ],
)
def test_other_intervention_categories_receive_applicable_risks(
    category: str, dimension: str
) -> None:
    recommendation, context = retained()
    proposal = recommendation.model_proposal.model_copy(
        update={
            "category": category,
            "intervention": "Review the target change.",
            "risks": [],
            "alternatives": [],
        }
    )
    result = assess(recommendation.model_copy(update={"model_proposal": proposal}), context)
    assert dimension in {r.dimension for r in result.risks}
    assert result.disposition == "conditional"


def test_unsupported_proposal_and_missing_topology_are_explicit() -> None:
    recommendation, context = retained()
    context = context.model_copy(update={"targets": [], "evidence": [], "impact": {}})
    result = assess(bind(recommendation, context), context)
    assert result.disposition == "unsupported_or_unsafe"
    assert not result.impact.populations and not result.impact.potential_change_reach
    assert result.rollback.disposition == "conceptual_requires_information"


def test_unverified_content_digest_is_not_a_captured_rollback_artifact() -> None:
    recommendation, context = retained()
    target = context.targets[0].model_copy(update={"captured_content": "unverified source"})
    context = context.model_copy(update={"targets": [target]})
    result = assess(bind(recommendation, context), context)
    assert result.rollback.disposition == "referenced_recoverability_unverified"
    assert all(
        a.status == "referenced_recoverability_unverified" for a in result.rollback.artifacts
    )


def test_duplicate_references_and_foreign_namespaces_are_rejected() -> None:
    recommendation, context = retained()
    for evidence in (
        [*context.evidence, context.evidence[0]],
        [context.evidence[0].model_copy(update={"origin": "imported"})],
    ):
        source = context.model_copy(update={"evidence": evidence})
        with pytest.raises(ValueError, match="source_binding"):
            assess(bind(recommendation, source), source)


def test_native_count_arithmetic_does_not_mix_shipments_or_recover_prior_duplicates() -> None:
    recommendation, context = retained()
    counts = [
        e.model_copy(
            update={
                "value": {
                    **e.value,
                    "downstream_count": 10,
                    "distinct_count": 60,
                    "accepted_count": 90,
                    "filtered_or_unemitted_count": 0,
                }
            }
        )
        for e in context.evidence
        if e.value.get("kind") == "count"
    ]
    source = context.model_copy(update={"evidence": counts, "impact": {}})
    result = assess(bind(recommendation, source), source)
    assert all(p.output_count == 60 and p.shortfall == 30 for p in result.impact.populations)
    assert all(p.output_basis == "distinct_emitted" for p in result.impact.populations)
    assert not result.impact.conditional_predictions
