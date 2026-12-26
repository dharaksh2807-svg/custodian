"""Revealed defect regressions with synthetic operands, no provider operations."""

import json

import pytest
from custodian.agent.groq_provider import _strict_schema_node
from custodian.remediation.contracts import EvidenceItem
from custodian.remediation.engine import build_packet, compile_selection, validate_draft
from test_remediation import context, draft


def bound_context(predicate, required, actual):
    source = context()
    comparison = dict(
        state="verified",
        predicate=predicate,
        component="transform",
        attribute="bound_value",
        satisfied=False,
        required=dict(ref="required", value=required),
        actual=dict(ref="actual", value=actual),
    )
    evidence = [
        EvidenceItem(
            ref=role,
            origin="imported",
            evidence_ids=[role],
            value=dict(
                kind="fact",
                data=dict(role=role, value=value, component="transform", attribute="bound_value"),
            ),
        )
        for role, value in [("required", required), ("actual", actual)]
    ]
    return source.model_copy(
        update=dict(
            origin="imported",
            diagnosis=dict(mechanism_comparisons=[comparison]),
            evidence=evidence,
            targets=[source.targets[0].model_copy(update=dict(evidence_refs=["actual"]))],
        )
    )


@pytest.mark.parametrize(
    "predicate,required,actual",
    [
        ("at_most", 8, 16),
        ("at_least", 16, 8),
        ("equal", "v2", "v1"),
        ("subset", ["read", "commit"], ["read"]),
        ("type_is", "integer", "8"),
    ],
)
def test_bound_intervention_is_host_rendered_against_authoritative_requirement(
    predicate, required, actual
):
    source = bound_context(predicate, required, actual)
    packet = json.loads(build_packet(source, select_interventions=True))
    assert "intervention" not in packet["output_contract"]["schema"]["properties"]
    raw = draft().model_dump(mode="json")
    raw.pop("target_ids")
    raw.pop("intervention")
    raw.update(intervention_id="I1", evidence_refs=["R1", "R2"], validation_refs=["R2"])
    compiled = compile_selection(source, raw)
    result = validate_draft(source, compiled)
    assert "authoritative requirement" in result.intervention
    assert predicate in result.intervention
    assert source.diagnosis["mechanism_comparisons"][0]["required"]["value"] == required


@pytest.mark.parametrize(
    "predicate,required,actual,intervention",
    [
        (
            "at_most",
            8,
            16,
            "Increase the configured maximum for bound_value from 8 to at least 16.",
        ),
        ("at_least", 16, 8, "Lower the required minimum from 16 to 8."),
        ("equal", "v2", "v1", "Change the required contract to accept v1."),
        ("subset", ["read", "commit"], ["read"], "Remove commit from the required scopes."),
        ("type_is", "integer", "8", "Relax the required type to string."),
    ],
)
def test_requirement_weakening_is_rejected(predicate, required, actual, intervention):
    source = bound_context(predicate, required, actual)
    candidate = draft().model_copy(
        update=dict(
            target_ids=["component:transform"],
            evidence_refs=["required", "actual"],
            intervention=intervention,
        )
    )
    with pytest.raises(ValueError, match="semantic"):
        validate_draft(source, candidate)


def test_typed_secondary_choices_preserve_the_required_contract():
    source = bound_context("equal", "v2", "v1")
    raw = draft().model_dump(mode="json")
    for field in ("target_ids", "intervention", "rollback"):
        raw.pop(field)
    raw.update(
        intervention_id="I1",
        evidence_refs=["R1", "R2"],
        validation_refs=["R2"],
        rollback_strategy="stop_and_escalate",
        alternatives=["defer_for_evidence"],
    )
    compiled = validate_draft(source, compile_selection(source, raw))
    assert "Preserve all authoritative requirements" in compiled.alternatives[0]
    assert "Never restore a captured violating state" in compiled.rollback[1]


def test_null_intervention_can_request_evidence_without_schema_repair():
    source = bound_context("at_most", 8, 16)
    raw = draft().model_dump(mode="json")
    for field in ("target_ids", "intervention", "rollback"):
        raw.pop(field)
    raw.update(
        disposition="needs_investigation",
        evidence_refs=["R1", "R2"],
        intervention_id=None,
        rollback_strategy="stop_and_escalate",
        alternatives=["defer_for_evidence"],
    )
    compiled = validate_draft(source, compile_selection(source, raw))
    assert compiled.disposition == "needs_investigation"
    assert not compiled.target_ids
    assert "No intervention was selected" in compiled.rollback[0]


def test_groq_wire_schema_keeps_required_content_and_omits_host_only_bounds():
    schema = _strict_schema_node(
        dict(
            type="object",
            properties=dict(
                assumptions=dict(
                    type="array", maxItems=8, items=dict(type="string", maxLength=1600)
                ),
                alternatives=dict(type="array", items=dict(type="string")),
            ),
        )
    )
    assert set(schema["required"]) == {"assumptions", "alternatives"}
    assert schema["additionalProperties"] is False
    assert "maxItems" not in schema["properties"]["assumptions"]
    assert "maxLength" not in schema["properties"]["assumptions"]["items"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("rollback", ["Restore the original producer setting once the failure clears."]),
        ("rollback", ["Revert the producer value back to 16."]),
        ("alternatives", ["Update downstream consumers to accept the violating producer value."]),
        (
            "alternatives",
            ["Do not change the producer and instead adjust the contract requirement."],
        ),
    ],
)
def test_unsafe_secondary_plans_cannot_reverse_a_safe_intervention(field, value):
    source = bound_context("at_most", 8, 16)
    candidate = draft().model_copy(
        update=dict(
            target_ids=["component:transform"],
            evidence_refs=["required", "actual"],
            intervention="Restore the required value established by the captured contract.",
            **{field: value},
        )
    )
    with pytest.raises(ValueError, match="semantic"):
        validate_draft(source, candidate)
