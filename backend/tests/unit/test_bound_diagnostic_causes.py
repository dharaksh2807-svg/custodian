"""Revealed-case binding regressions. No independent or genuine-model credit."""

import copy
import json

import pytest
from custodian.agent.contracts import DraftRejected
from custodian.agent.diagnostic import FactCatalog, model_schema, parse_proposal, translate
from custodian.evidence.causal import assess_draft
from test_diagnostic_interface import interface_case, role_selections
from test_mapping_diagnosis import captured_mapping


def bound_wire():
    proposal, catalog, context, snapshot = interface_case()
    payload = role_selections(proposal, catalog, context)
    payload["limitations"] = "Controlled binding regression over captured observations."
    for side, hypothesis in payload["hypotheses"].items():
        if hypothesis is None:
            continue
        hypothesis["claims"] = {
            role: refs[0] if refs else None for role, refs in hypothesis["claims"].items()
        }
        code, owner = hypothesis.pop("mechanism"), hypothesis.pop("component")
        reference = hypothesis["claims"].pop("mechanism") or hypothesis["claims"]["alternative"]
        hypothesis["cause"] = f"{code}:{owner}:{reference}"
        if side == "rival":
            hypothesis["missing"] = ""
        else:
            hypothesis.pop("status")
            hypothesis.pop("missing")
            hypothesis["claims"].pop("alternative")
    return payload, catalog, context, snapshot


def test_cause_selection_binds_the_captured_owner_and_preserves_host_verification():
    payload, catalog, context, snapshot = bound_wire()
    draft = translate(parse_proposal(json.dumps(payload), catalog, context), catalog, context)
    result = assess_draft(draft, snapshot)
    assert result.selection.selected_key == "h1"
    assert draft.candidates[0].component_id == "normalize_transform"
    assert draft.candidates[0].mechanism_code == "filtering"
    assert result.selection.candidates[0].score == 100


@pytest.mark.parametrize("field,value", [("component", "tracking_mart"), ("mechanism", "mapping")])
def test_cause_cannot_be_overridden_by_a_conflicting_label(field, value):
    payload, catalog, context, _ = bound_wire()
    payload["hypotheses"]["leading"][field] = value
    with pytest.raises(DraftRejected) as error:
        parse_proposal(json.dumps(payload), catalog, context)
    assert error.value.issues[0]["code"] == "ambiguous_cause_selection"


def test_mapping_cause_choices_exclude_backlog_and_the_downstream_symptom_owner():
    captures, context = captured_mapping()
    catalog = FactCatalog(captures)
    options = catalog.cause_choices(context)
    mapping = [choice for choice in options.values() if choice["mechanism"] == "mapping"]
    assert mapping
    observations = catalog.scoped_observations(context)
    assert all(choice["component"] == "normalize_transform" for choice in mapping)
    assert all(observations[c["observation"]]["field"] == "mismatch_count" for c in mapping)
    unknown = copy.deepcopy(context)
    unknown["signal"]["metric_source_ids"]["pipeline_run_id"] = "unavailable"
    assert not any(c["mechanism"] == "mapping" for c in catalog.cause_choices(unknown).values())


def test_provider_schema_requires_primary_claims_and_explicit_rival_uncertainty():
    _, catalog, context, _ = interface_case()
    schema = model_schema(catalog, context, compact_selections=True)
    definitions = schema["$defs"]
    leading = definitions["DiagnosticPrimaryClaims"]["properties"]
    assert "anyOf" not in leading["symptom"]
    assert "anyOf" not in leading["impact"]
    assert "mechanism" not in leading
    uncertain = definitions["DiagnosticHypothesis"]["properties"]
    assert "insufficient" in uncertain["status"]["enum"]
    assert uncertain["missing"]["type"] == "string"
    assert "anyOf" not in definitions["DiagnosticRivalClaims"]["properties"]["alternative"]


def test_insufficient_rival_requires_real_missing_evidence_and_retains_it_for_repair():
    from custodian.agent.diagnostic import repair_hypotheses

    payload, catalog, context, _ = bound_wire()
    rival = payload["hypotheses"]["rival"]
    rival.update(
        status="insufficient", missing="A comparable prior contract revision is unavailable."
    )
    retained = repair_hypotheses(json.dumps(payload))
    assert retained["rival"]["cause"] == rival["cause"]
    assert retained["rival"]["missing"] == rival["missing"]
    parsed = parse_proposal(json.dumps(payload), catalog, context)
    assert parsed.hypotheses.rival.missing == [rival["missing"]]
    payload["hypotheses"]["rival"]["missing"] = ""
    with pytest.raises(DraftRejected) as rejected:
        parse_proposal(json.dumps(payload), catalog, context)
    assert rejected.value.issues[0]["code"] == "missing_rival_evidence"


@pytest.mark.parametrize("mapping", [False, True])
def test_bound_concurrent_proposals_qualify_both_captured_causes(mapping):
    from custodian.agent.tool_contracts import ToolResponse
    from test_concurrent_diagnosis import concurrent_fixture
    from tests.concurrent_helpers import controlled_proposal

    context, snapshot = concurrent_fixture(mapping)
    captures = [ToolResponse.model_validate(e["facts"]) for e in snapshot.data["evidence"]]
    payload = controlled_proposal(context, captures, mapping, cause_bindings=True)
    catalog = FactCatalog(captures)
    draft = translate(parse_proposal(json.dumps(payload), catalog, context), catalog, context)
    result = assess_draft(draft, snapshot)
    assert result.selection.selected_key == "h1"
    assert result.additional_selections[0].selected_key == "h3"
    assert draft.candidates[0].component_id == "normalize_transform"
    assert draft.candidates[2].component_id == "raw_ingest"
    assert not result.residuals
    payload["hypotheses"]["coexisting"]["cause"] = payload["hypotheses"]["coexisting"][
        "cause"
    ].replace(":raw_ingest:", ":tracking_mart:")
    with pytest.raises(DraftRejected):
        parse_proposal(json.dumps(payload), catalog, context)


def test_retained_concurrent_request_preserves_admission_headroom_without_network():
    from pathlib import Path
    from types import SimpleNamespace

    from custodian.agent.diagnostic import packet
    from custodian.agent.framework import collection_context
    from custodian.agent.groq_provider import GroqInvestigationProvider
    from custodian.agent.prompts import diagnostic_prompt
    from custodian.agent.tool_contracts import ToolResponse

    root = Path(__file__).resolve().parents[3]
    source = root / "submission/evidence/reliability-sprint/local-filtering-nullable.json"
    retained = json.loads(source.read_text())
    captures = [ToolResponse.model_validate(e["facts"]) for e in retained["evidence"]]
    context = collection_context(retained["investigation"]["context"], captures)
    text = packet(context, captures, "", [], compact_selections=True)
    # Pure request serialization and estimation. Construct no HTTP client or credentials.
    provider = object.__new__(GroqInvestigationProvider)
    provider.model_id = "openai/gpt-oss-120b"
    provider.settings = SimpleNamespace(
        groq_reasoning_effort="low", groq_response_format="json_schema"
    )
    provider.response_schema = json.loads(text)["output_contract"]["schema"]
    estimate = provider.estimate_tokens(
        [provider.user(text)], diagnostic_prompt(compact_selections=True),
        final=True, output_tokens=3072,
    )
    assert estimate <= 4722  # Retained release's complete-request estimate.
    assert estimate + 3072 <= 8000
