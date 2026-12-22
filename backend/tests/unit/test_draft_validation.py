"""Offline diagnosis contract preflight. Fixtures are never live diagnosis proof."""

from __future__ import annotations

import copy
import json
from datetime import UTC, datetime
from uuid import uuid4

import httpx
import pytest
from custodian.agent.contracts import DraftRejected, validate_draft
from custodian.agent.loop import synthesis_packet
from custodian.agent.tool_contracts import ToolResponse
from test_investigation import block_network_transports as block_network_transports


def test_external_http_is_blocked():
    with pytest.raises(AssertionError, match="network forbidden"):
        httpx.get("https://example.com", timeout=0.01)


def test_nonfinite_claims_are_rejected(case):
    draft, evidence = case
    draft["candidates"][0]["claims"][0]["object"]["value"] = float("nan")
    with pytest.raises(DraftRejected):
        validate_draft(json.dumps(draft), evidence)


@pytest.fixture
def case():
    ref = uuid4()
    capture = ToolResponse.model_validate(
        {
            "call_id": uuid4(),
            "status": "ok",
            "evidence_ids": [ref],
            "facts": [
                {
                    "kind": "quality",
                    "pipeline_run_id": uuid4(),
                    "group": "contract",
                    "rule_code": "contract",
                    "total": 90,
                    "violations": 90,
                    "ratio": 1.0,
                }
            ],
            "source_refs": [],
            "row_count": 1,
            "truncated": False,
            "as_of": datetime.now(UTC),
        }
    )

    def claim(kind):
        return {
            "kind": kind,
            "subject": "contract_validate",
            "predicate": "rule_violation_observed",
            "object": {"field": "violations", "value": 90},
            "relation": "supports",
            "evidence_ids": [str(ref)],
            "statement": "Fixture rows.",
        }

    draft = {
        "schema_version": "draft-1",
        "outcome": "candidate",
        "summary": "Offline fixture.",
        "candidates": [
            {
                "candidate_key": "leading",
                "component_id": "contract_validate",
                "mechanism_code": "contract_mismatch",
                "statement": "Fixture candidate.",
                "status": "candidate",
                "claims": [claim(k) for k in ("symptom", "mechanism", "impact")],
                "missing_items": [],
            },
            {
                "candidate_key": "rival",
                "component_id": "source_api",
                "mechanism_code": "other",
                "statement": "Fixture rival.",
                "status": "insufficient",
                "claims": [claim("alternative")],
                "missing_items": ["Source check unavailable."],
            },
        ],
        "causal_edges": [
            {
                "from_component": "contract_validate",
                "to_component": "tracking_mart",
                "relation": "observed_effect",
                "evidence_ids": [str(ref)],
                "status": "inferred",
            }
        ],
        "missing_evidence": ["History missing."],
        "limitations": ["Fixture, unverified."],
    }
    return draft, {ref: capture}


def test_complete_contract_and_machine_readable_packet(case):
    draft, evidence = case
    parsed, claims = validate_draft(json.dumps(draft), evidence)
    assert parsed.outcome == "candidate" and len(claims) == 4
    packet = json.loads(synthesis_packet({}, list(evidence.values()), "", repair_required=False))
    assert packet["eligible_evidence_ids"] == [str(next(iter(evidence)))]
    assert packet["output_contract"]["schema"]["properties"]["outcome"]["enum"] == [
        "candidate",
        "inconclusive",
    ]
    assert packet["output_contract"]["rules"]
    assert packet["repair_errors"] == []


@pytest.mark.parametrize(
    "change,category",
    [
        (lambda d: d.pop("summary"), "missing_required_field"),
        (lambda d: d.update(candidates="wrong"), "incorrect_field_type"),
        (lambda d: d.update(outcome="diagnosed"), "invalid_enum"),
        (lambda d: d.update(unexpected="private"), "unexpected_field"),
        (
            lambda d: d["candidates"][0]["claims"][0].update(evidence_ids=["invalid"]),
            "invalid_evidence_reference",
        ),
        (
            lambda d: d["candidates"][0]["claims"][0].update(evidence_ids=[str(uuid4())]),
            "invalid_evidence_reference",
        ),
        (
            lambda d: d["candidates"][0].update(claims=d["candidates"][0]["claims"][:1]),
            "incomplete_claims",
        ),
        (lambda d: d["candidates"][1].update(missing_items=[]), "incomplete_alternative"),
        (lambda d: d["candidates"][1]["claims"][0].update(kind="impact"), "incomplete_alternative"),
        (lambda d: d.update(causal_edges=[]), "contract_violation"),
        (lambda d: d.update(summary="x" * 601), "contract_violation"),
    ],
)
def test_schema_and_structural_categories(case, change, category):
    draft, evidence = case
    change(draft)
    with pytest.raises(DraftRejected) as rejected:
        validate_draft(json.dumps(draft), evidence)
    assert category in {issue["category"] for issue in rejected.value.issues}
    assert all(set(i) == {"category", "code", "path", "expected"} for i in rejected.value.issues)


@pytest.mark.parametrize("raw", ["", "{broken", "```json\n{}\n```", "[]"])
def test_json_rejection(raw):
    with pytest.raises(DraftRejected) as rejected:
        validate_draft(raw, {})
    assert rejected.value.issues[0]["category"] in ("invalid_json", "incorrect_field_type")


def test_ownership_unavailability_and_partial_evidence(case):
    draft, evidence = case
    ref = next(iter(evidence))
    foreign = uuid4()
    draft["causal_edges"][0]["evidence_ids"] = [str(foreign)]
    with pytest.raises(DraftRejected) as rejected:
        validate_draft(json.dumps(draft), evidence, foreign_evidence=lambda refs: {foreign})
    assert rejected.value.issues[0]["category"] == "cross_investigation_citation"
    draft["causal_edges"][0]["evidence_ids"] = [str(ref)]
    for status in ("empty", "error"):
        unavailable = evidence[ref].model_copy(update={"status": status, "facts": []})
        with pytest.raises(DraftRejected) as rejected:
            validate_draft(json.dumps(draft), {ref: unavailable})
        assert rejected.value.issues[0]["category"] == "unavailable_evidence_reference"
    partial = evidence[ref].model_copy(update={"status": "partial", "truncated": True})
    assert validate_draft(json.dumps(draft), {ref: partial})[0].outcome == "candidate"


def test_diagnostics_never_echo_untrusted_keys_or_values(case):
    draft, evidence = case
    secret = "password=private-value"
    draft[secret] = secret
    draft["summary"] = {secret: secret}
    for index in range(40):
        draft[f"unknown-{index}-{secret}"] = secret
    with pytest.raises(DraftRejected) as rejected:
        validate_draft(json.dumps(draft), evidence)
    assert len(rejected.value.issues) <= 16
    assert "private-value" not in json.dumps(rejected.value.issues)
    assert "private-value" not in str(rejected.value)


def test_repair_has_actionable_feedback_without_rejected_output(case):
    draft, evidence = case
    broken = copy.deepcopy(draft)
    broken["candidates"][0]["claims"][0]["object"].pop("field")
    with pytest.raises(DraftRejected) as rejected:
        validate_draft(json.dumps(broken), evidence)
    packet = json.loads(
        synthesis_packet(
            {},
            list(evidence.values()),
            "",
            repair_required=True,
            repair_errors=rejected.value.issues,
        )
    )
    issue = packet["repair_errors"][0]
    assert issue["path"] == ["candidates", 0, "claims", 0, "object", "field"]
    assert issue["category"] == "missing_required_field" and issue["expected"]
    assert validate_draft(json.dumps(draft), evidence)[0].outcome == "candidate"


def test_nullable_record_uuid_repair_identifies_fact_operand_constraint(case):
    draft, evidence = case
    draft["candidates"][0]["claims"][0]["object"]["record_id"] = "@0"
    with pytest.raises(DraftRejected) as rejected:
        validate_draft(json.dumps(draft), evidence)
    diagnostic = rejected.value.issues[0]
    assert diagnostic["path"][-1] == "record_id"
    assert "uuid" in diagnostic["expected"]
    assert "null" in diagnostic["expected"]
    assert "@0" not in json.dumps(diagnostic)


@pytest.mark.parametrize("key", ["Producer-Revision", "a" * 25, ""])
def test_candidate_key_bounds_remain_enforced(case, key):
    draft, evidence = case
    draft["candidates"][0]["candidate_key"] = key
    with pytest.raises(DraftRejected) as rejected:
        validate_draft(json.dumps(draft), evidence)
    assert rejected.value.issues[0]["path"] == ["candidates", 0, "candidate_key"]


def test_final_packet_omits_tool_catalogs_without_losing_observations(case):
    from custodian.agent.loop import model_evidence

    _, evidence = case
    context = {
        "signal": {"component_id": "contract_validate", "observed": 1},
        "metric_catalog": {"rejection_rate": ["contract_validate", "ratio"]},
        "recorded_pipeline_components": [{"component_id": "normalize_transform"}],
        "components": [{"component_id": "contract_validate", "domain": "contract"}],
    }
    captures = list(evidence.values())
    gathering = json.loads(synthesis_packet(context, captures, "", repair_required=False))
    final = json.loads(
        synthesis_packet(
            context, captures, "", repair_required=True, include_tool_catalog=False
        )
    )

    def restore(value, strings):
        if isinstance(value, str):
            return value[1:] if value.startswith("@@") else strings.get(value, value)
        if isinstance(value, list):
            return [restore(item, strings) for item in value]
        if isinstance(value, dict):
            return {key: restore(item, strings) for key, item in value.items()}
        return value

    restored = restore(final, final["string_values"])
    assert restored["incident_context"] == {"signal": context["signal"]}
    assert restored["evidence"] == [model_evidence(capture) for capture in captures]
    assert "metric_catalog" in gathering["incident_context"]
    assert "recorded_pipeline_components" in gathering["incident_context"]
    assert "components" in gathering["incident_context"]
    assert "metric_catalog" in context and "recorded_pipeline_components" in context


def test_string_packing_preserves_conflicts_provenance_and_literal_references(case):
    from custodian.agent.loop import compact_context

    draft, evidence = case
    ref = str(next(iter(evidence)))
    original = {
        "facts": [{"id": ref, "value": value} for value in (90, 60, None, True, 90.0)],
        "source_refs": [{"id": ref, "literal": "@0", "other": "@@0"}],
        "@0": {"literal": "@non-reference"},
    }
    packed, strings = compact_context(original)

    def restore(value):
        if isinstance(value, str):
            return value[1:] if value.startswith("@@") else strings.get(value, value)
        if isinstance(value, list):
            return [restore(item) for item in value]
        if isinstance(value, dict):
            return {key: restore(item) for key, item in value.items()}
        return value

    assert json.dumps(restore(packed), sort_keys=True) == json.dumps(original, sort_keys=True)
    assert list(strings.values()) == [ref]
    parsed, claims = validate_draft(json.dumps(draft), evidence)
    assert parsed.outcome == "candidate" and len(claims) == 4


def test_compact_diagnosis_preserves_all_mandatory_history_and_alternative_fields(case):
    draft, evidence = case
    leading = draft["candidates"][0]
    for kind in ("change", "temporal"):
        claim = copy.deepcopy(leading["claims"][0])
        claim["kind"] = kind
        claim["statement"] = "Offline history fixture."
        leading["claims"].append(claim)
    draft["missing_evidence"] = []
    parsed, claims = validate_draft(json.dumps(draft), evidence)
    compact = parsed.model_dump_json(exclude_defaults=True)
    restored, restored_claims = validate_draft(compact, evidence)
    assert restored == parsed and len(restored_claims) == len(claims) == 6
    assert {claim.kind for claim in restored.candidates[0].claims} >= {
        "symptom",
        "mechanism",
        "impact",
        "change",
        "temporal",
    }
    assert restored.candidates[1].claims[0].kind == "alternative"
    assert restored.candidates[1].missing_items and restored.causal_edges and restored.limitations
