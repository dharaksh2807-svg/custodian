"""Deterministic recommendation contracts and host grounding. No live provider calls."""

import json
from uuid import uuid4

import pytest
from custodian.remediation.contracts import (
    EvidenceItem,
    ProposedPatch,
    RecommendationContext,
    RecommendationDraft,
    Target,
)
from custodian.remediation.engine import build_packet, validate_draft


def context() -> RecommendationContext:
    return RecommendationContext(
        investigation_id=uuid4(),
        origin="native",
        verification_id="verified-1",
        verification_sha256="a" * 64,
        source_sha256="b" * 64,
        source_version="capture-1",
        policy={"version": "verifier-1"},
        outcome="diagnosed",
        diagnosis={"component_id": "transform", "mechanism": "eligible rows filtered"},
        evidence=[
            EvidenceItem(
                ref="native:one",
                origin="native",
                evidence_ids=["evidence-1"],
                value={"component_id": "transform", "filtered": 30},
            )
        ],
        targets=[
            Target(
                id="component:transform",
                kind="component",
                identity="transform",
                evidence_refs=["native:one"],
                source_version="capture-1",
            )
        ],
        impact={"business_impact": None},
        limitations=[],
    )


def draft() -> RecommendationDraft:
    return RecommendationDraft(
        disposition="recommend",
        category="sql",
        target_ids=["component:transform"],
        evidence_refs=["native:one"],
        causal_explanation="The predicate drops eligible rows.",
        intervention="Remove the unintended exclusion after confirming the required row predicate.",
        rationale="Restoring eligible rows addresses the verified filtering mechanism.",
        expected_effects=["Eligible inputs reach the normalized output."],
        assumptions=["The required row population is still authoritative."],
        alternatives=[],
        missing_information=["Exact repository path and complete SQL are unavailable."],
        risks=["A broad predicate could admit invalid rows."],
        validation=["Compare eligible and normalized counts in the same window."],
        rollback=["Retain the reviewed prior SQL revision before a human applies any change."],
    )


def test_specific_proposal_grounded_in_captured_target() -> None:
    result = validate_draft(context(), draft())
    assert result.disposition == "recommend"
    assert "predicate" in result.intervention
    assert '"model_proposal"' in build_packet(context())


def test_concurrent_recommendation_cannot_silently_omit_a_verified_cause():
    source = context().model_copy(
        update={
            "diagnosis": {
                "root_cause": {"component_id": "transform"},
                "additional_root_causes": [{"component_id": "ingest"}],
                "residual_anomalies": [{"metric_name": "unresolved"}],
                "diagnosis_scope": "partial",
            }
        }
    )
    with pytest.raises(ValueError, match="incomplete_cause_coverage"):
        validate_draft(source, draft())
    packet = json.loads(build_packet(source, select_interventions=True))
    assert packet["source"]["diagnosis"]["additional_root_causes"]
    assert "intervention_ids" in packet["output_contract"]["schema"]["properties"]


def test_model_evidence_labels_are_short_literal_and_resolve_to_original_capture() -> None:
    source = context()
    packet = json.loads(build_packet(source))
    assert packet["source"]["evidence"][0]["ref"] == "R1"
    assert packet["source"]["targets"][0]["evidence_refs"] == ["R1"]
    assert packet["output_contract"]["schema"]["properties"]["evidence_refs"]["items"] == {
        "type": "string",
        "enum": ["R1"],
    }
    selected = draft().model_copy(update={"evidence_refs": ["R1"]})
    resolved = validate_draft(source, selected)
    assert resolved.evidence_refs == ["native:one"]
    assert selected.evidence_refs == ["R1"]
    with pytest.raises(ValueError, match="unsupported_evidence"):
        validate_draft(source, draft().model_copy(update={"evidence_refs": ["R2"]}))


@pytest.mark.parametrize(
    "field,value",
    [
        ("evidence_refs", ["native:invented"]),
        ("target_ids", ["component:foreign"]),
    ],
)
def test_foreign_evidence_and_targets_are_rejected(field: str, value: list[str]) -> None:
    with pytest.raises(ValueError, match="unsupported"):
        validate_draft(context(), draft().model_copy(update={field: value}))


@pytest.mark.parametrize("outcome", ["dismissed", "inconclusive"])
def test_uncertain_and_healthy_cases_reject_repairs(outcome: str) -> None:
    with pytest.raises(ValueError, match="ineligible"):
        validate_draft(context().model_copy(update={"outcome": outcome}), draft())


def test_patch_requires_exact_captured_source() -> None:
    with pytest.raises(ValueError, match="patch"):
        validate_draft(
            context(),
            draft().model_copy(
                update={
                    "patch": ProposedPatch(
                        target_id="component:transform", before="select 1", after="select 2"
                    )
                }
            ),
        )


def test_missing_targets_limits_recommendation_to_advisory() -> None:
    candidate = draft().model_copy(update={"target_ids": [], "disposition": "advisory"})
    assert (
        validate_draft(context().model_copy(update={"targets": []}), candidate).disposition
        == "advisory"
    )


def test_untrusted_context_is_redacted_in_packet() -> None:
    source = context().model_copy(update={"diagnosis": {"api_key": "private-test-value"}})
    packet = build_packet(source)
    assert "private-test-value" not in packet
    assert "[REDACTED]" in packet


def test_blank_validation_condition_is_rejected() -> None:
    with pytest.raises(ValueError, match="blank"):
        validate_draft(context(), draft().model_copy(update={"validation": [" "]}))


def test_exact_captured_replacement_is_inert_and_version_bound() -> None:
    target = Target(
        id="snapshot:query.sql",
        kind="snapshot",
        identity="query.sql",
        source_version="revision-sha",
        evidence_refs=["native:one"],
        captured_content="select count(*) from eligible;\n",
    )
    source = context().model_copy(update={"targets": [target]})
    candidate = draft().model_copy(
        update={
            "target_ids": [target.id],
            "patch": ProposedPatch(
                target_id=target.id,
                before=target.captured_content,
                after="select count(*) from reviewed_eligible;\n",
            ),
        }
    )
    assert validate_draft(source, candidate).patch == candidate.patch
    assert target.captured_content == "select count(*) from eligible;\n"


def test_invented_target_path_in_proposal_is_rejected() -> None:
    with pytest.raises(ValueError, match="unsupported_target_literal"):
        validate_draft(
            context(),
            draft().model_copy(
                update={
                    "intervention": "Edit `src/invented_transform.py` at line 91.",
                }
            ),
        )


def test_native_temporal_claim_keeps_secondary_capture_references() -> None:
    from types import SimpleNamespace

    from custodian.remediation.context import native_claim_keys

    observations = {
        "change:one": SimpleNamespace(evidence_ids=["change-capture"]),
        "run:one": SimpleNamespace(evidence_ids=["run-capture"]),
    }
    claims = [
        {
            "state": "verified",
            "observation_keys": ["change:one"],
            "evidence_ids": ["change-capture", "run-capture"],
        }
    ]
    assert native_claim_keys(claims, observations) == {"change:one", "run:one"}
    claims[0]["evidence_ids"].append("foreign-capture")
    with pytest.raises(ValueError, match="binding"):
        native_claim_keys(claims, observations)


def test_capture_storage_counts_native_and_imported_recommendation_tables() -> None:
    from custodian.db.imported import capture_storage_bytes

    class Connection:
        def execute(self, query: str) -> "Connection":
            for table in ("imported_results", "recommendations", "recommendation_attempts"):
                assert "app." + table in query
            return self

        def fetchone(self) -> dict[str, int]:
            return {"bytes": 42}

    assert capture_storage_bytes(Connection()) == 42


def test_patch_field_names_and_predicted_ratios_are_not_target_identifiers() -> None:
    candidate = draft().model_copy(
        update={
            "missing_information": ["Complete `before` and `after` source is unavailable."],
            "expected_effects": ["Expected completeness is `90/90` after review."],
        }
    )
    assert validate_draft(context(), candidate).disposition == "recommend"


def test_unknown_full_source_does_not_allow_invented_replacement_code() -> None:
    with pytest.raises(ValueError, match="unsupported_code_context"):
        validate_draft(
            context(), draft().model_copy(update={"intervention": "Replace with `WHERE TRUE`."})
        )
