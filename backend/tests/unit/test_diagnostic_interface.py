"""Deterministic diagnostic-interface tests. No external provider calls."""

import copy
import json

import pytest
from custodian.agent.contracts import DiagnosticProposal, DraftRejected, FactSelection
from custodian.agent.diagnostic import FactCatalog, translate
from custodian.agent.tool_contracts import ToolResponse
from test_causal_verification import causal_case


def selection(kind, fact, field, test="observed", **extra):
    return dict(
        kind=kind,
        fact=fact,
        field=field,
        test=test,
        relation="supports",
        reason="Deterministic public rationale",
        **extra,
    )


def proposal_from_fields(description, catalog, context):
    choices = catalog.observations(context)

    for hypothesis in description["hypotheses"]:
        component = hypothesis.pop("component")
        hypothesis["origin"] = next(
            claim["fact"]
            for claim in hypothesis["claims"]
            if catalog.resolve(claim["fact"])["owner"] == component
        )
        claims = {
            kind: []
            for kind in ("symptom", "mechanism", "change", "impact", "temporal", "alternative")
        }
        for selected in hypothesis["claims"]:
            temporal = selected["test"] == "precedes"
            entry = dict(relation=selected["relation"], reason=selected["reason"])
            if temporal:
                entry.update(
                    cause=dict(fact=selected["fact"], time=selected["field"]),
                    effect=dict(fact=selected["other_fact"], time=selected["other_field"]),
                )
            else:
                entry.update(
                    fact=selected["fact"], observation=selected["field"] + " " + selected["test"]
                )
                assert (
                    dict(fact=selected["fact"], field=selected["field"], test=selected["test"])
                    in choices.values()
                )
            claims[selected["kind"]].append(entry)
        hypothesis["claims"] = claims
    description["depends_on_edges"] = [
        ref for path in description.pop("paths") for ref in path["facts"]
    ]
    description["hypotheses"] = dict(
        zip(("leading", "rival"), description["hypotheses"], strict=True)
    )
    return DiagnosticProposal.model_validate(description)


def interface_case():
    _, snapshot = causal_case()
    catalog = FactCatalog(
        [ToolResponse.model_validate(e["facts"]) for e in snapshot.data["evidence"]]
    )

    def find(kind, **fields):
        return next(
            row["ref"]
            for row in catalog.data
            if row["fact"]["kind"] == kind
            and all(row["fact"].get(k) == v for k, v in fields.items())
        )

    metric, count, change = find("metric"), find("count"), find("change")
    run = find("run", status="partial")
    control = find("quality", rule_code="contract")
    description = dict(
        outcome="candidate",
        summary="Deterministic reference-only proposal",
        hypotheses=[
            dict(
                component="normalize_transform",
                mechanism="filtering",
                status="candidate",
                reason="Applied revision explains the output loss",
                missing=[],
                claims=[
                    selection("symptom", metric, "value", "below_threshold"),
                    selection("mechanism", count, "delta", "delta"),
                    selection("change", change, "sanitized_diff"),
                    selection("impact", count, "downstream_count"),
                    selection(
                        "temporal",
                        change,
                        "effective_at",
                        "precedes",
                        other_fact=run,
                        other_field="bucket_end",
                    ),
                ],
            ),
            dict(
                component="contract_validate",
                mechanism="contract_mismatch",
                status="contradicted",
                reason="Matched control discriminates the rival",
                missing=[],
                claims=[
                    selection("alternative", control, "violations") | {"relation": "contradicts"}
                ],
            ),
        ],
        paths=[
            dict(
                source="normalize_transform",
                target="tracking_mart",
                relation="observed_effect",
                facts=[find("edge")],
            )
        ],
        missing_evidence=[],
        limitations=["Deterministic fixture, never live evidence"],
    )
    signal = snapshot.data["signal"]
    context = {"signal": signal | {"thresholds": signal["basis"]["config"]}}
    return proposal_from_fields(description, catalog, context), catalog, context, snapshot


def role_selections(proposal, catalog, context):
    """Developer-authored structural fixture, never genuine model evidence."""
    value = proposal.model_dump(mode="json")
    observations = catalog.observations(context)
    chronology = catalog.chronologies(context)
    for hypothesis in value["hypotheses"].values():
        if hypothesis is None:
            continue
        hypothesis["component"] = catalog.resolve(hypothesis.pop("origin"))["owner"]
        for role, selections in hypothesis["claims"].items():
            refs = []
            for selected in selections:
                if role == "temporal":
                    refs.append(
                        next(
                            ref
                            for ref, pair in chronology.items()
                            if pair == {"cause": selected["cause"], "effect": selected["effect"]}
                        )
                    )
                else:
                    refs.append(
                        next(
                            ref
                            for ref, observation in observations.items()
                            if observation["fact"] == selected["fact"]
                            and observation["field"] + " " + observation["test"]
                            == selected["observation"]
                        )
                    )
            hypothesis["claims"][role] = refs
    return value


def test_role_selections_compile_to_the_same_independently_verified_claims():
    from custodian.agent.diagnostic import parse_proposal
    from custodian.evidence.causal import assess_draft

    proposal, catalog, context, snapshot = interface_case()
    wire = role_selections(proposal, catalog, context)
    parsed = parse_proposal(json.dumps(wire), catalog, context)
    compiled = translate(parsed, catalog, context)
    result = assess_draft(compiled, snapshot)
    assert result.selection.selected_key == "h1"
    assert result.selection.candidates[0].score == 100
    expected = translate(proposal, catalog, context)
    for actual, original in zip(compiled.candidates, expected.candidates, strict=True):
        assert actual.component_id == original.component_id
        assert [c.model_dump(exclude={"statement"}) for c in actual.claims] == [
            c.model_dump(exclude={"statement"}) for c in original.claims
        ]


def test_native_compact_limitation_text_preserves_the_host_list_contract():
    from custodian.agent.diagnostic import model_schema, parse_proposal
    from pydantic import ValidationError

    proposal, catalog, context, _ = interface_case()
    assert (
        model_schema(catalog, context, compact_selections=True)["properties"]["limitations"]["type"]
        == "string"
    )
    wire = role_selections(proposal, catalog, context)
    wire["limitations"] = "Captured observations have bounded time and component coverage."
    parsed = parse_proposal(json.dumps(wire), catalog, context)
    assert parsed.limitations == [wire["limitations"]]
    assert translate(parsed, catalog, context).outcome == "candidate"
    wire["limitations"] = ""
    with pytest.raises(ValidationError):
        parse_proposal(json.dumps(wire), catalog, context)


def test_scalar_role_choices_keep_claim_cardinality_within_the_host_budget():
    from custodian.agent.diagnostic import model_schema, parse_proposal, repair_hypotheses
    from custodian.evidence.causal import assess_draft

    proposal, catalog, context, snapshot = interface_case()
    wire = role_selections(proposal, catalog, context)
    for hypothesis in wire["hypotheses"].values():
        if hypothesis is None:
            continue
        hypothesis["claims"] = {
            role: refs[0] if refs else None for role, refs in hypothesis["claims"].items()
        }
    schema = model_schema(catalog, context, compact_selections=True)
    for role in schema["$defs"]["DiagnosticPrimaryClaims"]["properties"].values():
        if "anyOf" in role:
            assert role["anyOf"][1] == {"type": "null"}
        else:
            assert "$ref" in role
        assert "items" not in role
    parsed = parse_proposal(json.dumps(wire), catalog, context)
    compiled = translate(parsed, catalog, context)
    assert all(len(candidate.claims) <= 6 for candidate in compiled.candidates)
    assessed = assess_draft(compiled, snapshot)
    assert assessed.selection.selected_key == "h1"
    assert assessed.selection.candidates[0].score == 100
    retained = repair_hypotheses(json.dumps(wire))
    assert retained["leading"]["claims"] == wire["hypotheses"]["leading"]["claims"]


def test_role_selections_cannot_bind_a_component_without_selected_owned_evidence():
    from custodian.agent.diagnostic import parse_proposal

    proposal, catalog, context, _ = interface_case()
    wire = role_selections(proposal, catalog, context)
    wire["hypotheses"]["leading"]["component"] = "unobserved_service"
    with pytest.raises(DraftRejected) as error:
        parse_proposal(json.dumps(wire), catalog, context)
    assert error.value.issues[0]["code"] == "unbound_causal_origin"
    assert error.value.issues[0]["path"] == ["hypotheses", "leading", "component"]


def test_role_selection_schema_removes_redundant_origin_and_per_claim_joins():
    from custodian.agent.diagnostic import model_schema

    _, catalog, context, _ = interface_case()
    schema = model_schema(catalog, context, compact_selections=True)
    hypothesis = schema["$defs"]["DiagnosticHypothesis"]
    assert "origin" not in hypothesis["properties"]
    assert "component" not in hypothesis["properties"]
    assert "cause" in hypothesis["properties"]
    assert any(
        value.startswith("filtering:normalize_transform:")
        for value in schema["$defs"]["DiagnosticCauseChoice"]["enum"]
    )
    claims = schema["$defs"]["DiagnosticPrimaryClaims"]["properties"]
    assert "mechanism" not in claims
    assert claims["temporal"]["anyOf"][0]["$ref"] == "#/$defs/DiagnosticChronologyChoice"


def test_role_selection_repair_retains_valid_references():
    from custodian.agent.diagnostic import repair_hypotheses

    proposal, catalog, context, _ = interface_case()
    wire = role_selections(proposal, catalog, context)
    repaired = repair_hypotheses(json.dumps(wire))
    assert repaired["leading"]["component"] == "normalize_transform"
    assert (
        repaired["leading"]["claims"]["mechanism"]
        == wire["hypotheses"]["leading"]["claims"]["mechanism"]
    )


def test_role_choices_exclude_prior_window_claims_but_preserve_the_observations():
    from custodian.agent.diagnostic import parse_proposal

    proposal, catalog, context, _ = interface_case()
    offered = catalog.scoped_observations(context)
    prior = next(
        row
        for row in catalog.data
        if row["fact"]["kind"] == "run" and row["fact"]["status"] == "succeeded"
    )
    assert all(choice["fact"] != prior["ref"] for choice in offered.values())
    assert prior["fact"]["output_count"] > 0
    assert any(row["ref"] == prior["ref"] for row in catalog.model_view(context))
    wire = role_selections(proposal, catalog, context)
    prior_ref = next(
        ref
        for ref, choice in catalog.observations(context).items()
        if choice["fact"] == prior["ref"] and choice["test"] != "time"
    )
    wire["hypotheses"]["leading"]["claims"]["impact"] = [prior_ref]
    with pytest.raises(DraftRejected) as error:
        parse_proposal(json.dumps(wire), catalog, context)
    assert error.value.issues[0]["code"] == "incompatible_observation_scope"


def test_translation_binds_operands_timing_impact_rival_and_deterministic_identifiers():
    from custodian.evidence.causal import assess_draft

    proposal, catalog, context, snapshot = interface_case()
    draft = translate(proposal, catalog, context)
    assert draft == translate(proposal, catalog, context)
    assert [c.candidate_key for c in draft.candidates] == ["h1", "h2"]
    metric = draft.candidates[0].claims[0]
    assert [o.field for o in metric.object.operands] == ["numerator", "denominator"]
    temporal = draft.candidates[0].claims[-1]
    assert [o.field for o in temporal.object.operands] == ["effective_at", "bucket_end"]
    result = assess_draft(draft, snapshot)
    assert result.selection.selected_key == "h1"
    assert result.selection.candidates[0].score == 100


def test_gemini_uses_reference_contract_for_metric_operands_and_typed_status():
    from custodian.agent.provider import GeminiInvestigationProvider

    assert GeminiInvestigationProvider.diagnostic_contract is True
    proposal, catalog, context, _ = interface_case()
    draft = translate(proposal, catalog, context)
    metric = draft.candidates[0].claims[0]
    assert metric.predicate == "metric_lt"
    assert [o.field for o in metric.object.operands] == ["numerator", "denominator"]
    run = next(row for row in catalog.data if row["fact"].get("status") == "partial")
    status = catalog.claim(
        FactSelection(
            kind="impact",
            fact=run["ref"],
            field="status",
            test="observed",
            relation="supports",
            reason="Captured partial execution status",
        ),
        context,
    )
    assert status["predicate"] == "error_code_observed"
    assert status["object"]["value"] == "partial"
    assert "status count_equal" not in [
        value["field"] + " " + value["test"] for value in catalog.observations(context).values()
    ]


def test_repair_packet_omits_empty_groups_and_preserves_every_selection():
    from custodian.agent.diagnostic import packet

    proposal, catalog, context, _ = interface_case()
    previous = proposal.hypotheses.model_dump(mode="json")
    captures = list(catalog.captures.values())
    errors = [{"code": "unknown_observation_reference"}]
    initial = json.loads(packet(context, captures, "", []))
    repair = json.loads(packet(context, captures, "", errors, proposal.hypotheses))

    for name, hypothesis in previous.items():
        if hypothesis is None:
            continue
        selected = repair["previous_model_hypotheses_untrusted"][name]
        expected = {
            kind: [
                {key: value for key, value in claim.items() if key != "reason"} for claim in claims
            ]
            for kind, claims in hypothesis["claims"].items()
            if claims
        }
        assert selected["claims"] == expected
        assert selected["origin"] == hypothesis["origin"]
        assert selected["mechanism"] == hypothesis["mechanism"]
        assert selected["status"] == hypothesis["status"]
    assert repair["repair_errors"] == errors
    assert repair["fact_catalog"] == initial["fact_catalog"]
    assert repair["output_contract"] == initial["output_contract"]
    assert proposal.hypotheses.model_dump(mode="json") == previous


@pytest.mark.parametrize("defect", ["reference", "field", "path", "rival", "missing_time"])
def test_translation_never_fills_missing_or_unsupported_support(defect):
    proposal, catalog, context, _ = interface_case()
    data = proposal.model_dump(mode="json")
    claims = data["hypotheses"]["leading"]["claims"]
    if defect == "reference":
        claims["symptom"][0]["fact"] = 4095
    elif defect == "field":
        claims["symptom"][0]["observation"] = "unknown_field"
    elif defect == "path":
        data["depends_on_edges"] = [0]
    elif defect == "rival":
        data["hypotheses"]["rival"]["claims"]["alternative"] = []
    elif defect == "missing_time":
        claims["temporal"][0]["effect"]["time"] = "effective_at"
    with pytest.raises(DraftRejected):
        translate(DiagnosticProposal.model_validate(data), catalog, context)


def test_translator_preserves_model_owner_choice_and_host_abstains_for_wrong_owner():
    from custodian.evidence.causal import assess_draft

    proposal, catalog, context, snapshot = interface_case()
    proposal.hypotheses.leading.origin = 0
    draft = translate(proposal, catalog, context)
    assert draft.candidates[0].component_id == "tracking_mart"
    assert draft.candidates[0].claims[2].subject == "normalize_transform"
    assert assess_draft(draft, snapshot).selection.selected_key is None


def test_metric_baseline_uses_recorded_calculation_without_storage_projection_rounding():
    _, catalog, context, _ = interface_case()
    selected = FactSelection(
        kind="symptom",
        fact=0,
        field="value",
        test="below_baseline",
        relation="supports",
        reason="Recorded baseline",
    )
    context["signal"]["baseline"] = "0.666666666666667"
    context["diagnostic_baseline"] = 2 / 3
    claim = catalog.claim(selected, context)
    assert claim["object"]["comparison_value"] == 2 / 3
    assert claim["object"]["comparison_value"] != float(context["signal"]["baseline"])


def test_unknown_foreign_and_alias_references_are_rejected():
    _, snapshot = causal_case()
    catalog = FactCatalog(
        [ToolResponse.model_validate(e["facts"]) for e in snapshot.data["evidence"]]
    )
    for reference in (-1, 9999, True, "@0", snapshot.scope.investigation_id):
        with pytest.raises((DraftRejected, ValueError)):
            catalog.resolve(reference)


def test_model_contract_has_no_internal_identifiers_or_operands():
    schema = DiagnosticProposal.model_json_schema()
    text = json.dumps(schema)
    for internal in ("candidate_key", "record_id", "operands", "comparison_value"):
        assert internal not in text
    for mechanical in ('"field"', '"test"', '"other_fact"'):
        assert mechanical not in text


def test_provider_choices_exclude_invalid_operator_fact_pairs_and_non_edges():
    from custodian.agent.diagnostic import model_schema

    _, catalog, context, _ = interface_case()
    schema = model_schema(catalog, context)
    assert schema["properties"]["limitations"]["minItems"] == 1
    assert schema["properties"]["limitations"]["maxItems"] == 8
    choices = catalog.observations(context)
    assert set(schema["$defs"]["DiagnosticSelection"]["properties"]["observation"]["enum"]) == set(
        value["field"] + " " + value["test"]
        for value in choices.values()
        if value["test"] != "time"
    )
    edges = schema["properties"]["depends_on_edges"]["items"]["enum"]
    assert all(catalog.resolve(ref)["fact"]["kind"] == "edge" for ref in edges)
    observations = schema["$defs"]["DiagnosticSelection"]["properties"]["fact"]["enum"]
    times = schema["$defs"]["DiagnosticTimeReference"]["properties"]["fact"]["enum"]
    origins = schema["$defs"]["DiagnosticHypothesis"]["properties"]["origin"]["enum"]
    assert set(observations) == {v["fact"] for v in choices.values() if v["test"] != "time"}
    assert set(times) == {v["fact"] for v in choices.values() if v["test"] == "time"}
    assert not set(edges) & (set(observations) | set(times) | set(origins))
    assert all(catalog.resolve(ref)["owner"] is None for ref in edges)
    for choice in choices.values():
        if choice["test"] in (
            "above_threshold",
            "below_threshold",
            "above_baseline",
            "below_baseline",
        ):
            assert catalog.resolve(choice["fact"])["fact"]["kind"] == "metric"
    metric = next(row for row in catalog.data if row["fact"]["kind"] == "metric")
    opposing = {value["test"] for value in choices.values() if value["fact"] == metric["ref"]}
    assert {"above_threshold", "below_threshold"} <= opposing


def test_catalog_is_stable_and_keeps_source_identity_out_of_model_selection():
    _, snapshot = causal_case()
    captures = [ToolResponse.model_validate(e["facts"]) for e in snapshot.data["evidence"]]
    catalog = FactCatalog(captures)
    assert catalog.data == FactCatalog(captures).data
    view = json.dumps(catalog.model_view())
    for capture in captures:
        assert str(capture.call_id) not in view
    broken = copy.deepcopy(captures)
    broken.append(broken[0].model_copy(update={"facts": []}))
    with pytest.raises(DraftRejected):
        FactCatalog(broken)


@pytest.mark.parametrize("role", ["mechanism", "temporal"])
def test_dependency_identity_cannot_supply_an_unobserved_status_or_timestamp(role):
    """Reproduce genuine model attempts to read absent run fields from a graph edge."""
    proposal, catalog, context, _ = interface_case()
    data = proposal.model_dump(mode="json")
    edge = next(row["ref"] for row in catalog.data if row["fact"]["kind"] == "edge")
    claims = data["hypotheses"]["rival"]["claims"]
    entry = dict(relation="context", reason="Unobserved upstream failure")
    if role == "mechanism":
        entry.update(fact=edge, observation="status observed")
    else:
        entry.update(cause=dict(fact=edge, time="end"), effect=dict(fact=0, time="start"))
    claims[role] = [entry]
    with pytest.raises(DraftRejected) as rejected:
        translate(DiagnosticProposal.model_validate(data), catalog, context)
    error = rejected.value.issues[0]
    assert error["path"][:5] == ["hypotheses", "rival", "claims", role, 0]
    assert "hypotheses null" in error["expected"] and "missing_evidence" in error["expected"]


def test_model_cannot_remove_required_rival_during_repair():
    from pydantic import ValidationError

    proposal, _, _, _ = interface_case()
    data = proposal.model_dump(mode="json")
    data["hypotheses"]["rival"] = None
    with pytest.raises(ValidationError):
        DiagnosticProposal.model_validate(data)


@pytest.mark.parametrize(
    ("fact_kind", "observation"),
    [
        ("metric", "status observed"),
        ("quality", "output_count observed"),
        ("run", "violations observed"),
    ],
)
def test_observation_from_another_fact_type_cannot_supply_support(fact_kind, observation):
    proposal, catalog, context, _ = interface_case()
    data = proposal.model_dump(mode="json")
    selection = data["hypotheses"]["leading"]["claims"]["mechanism"][0]
    selection.update(
        fact=next(r["ref"] for r in catalog.data if r["fact"]["kind"] == fact_kind),
        observation=observation,
    )
    with pytest.raises(DraftRejected) as rejected:
        translate(DiagnosticProposal.model_validate(data), catalog, context)
    assert rejected.value.issues[0]["code"] == "unknown_observation_reference"


def test_insufficient_rival_can_abstain_without_fabricating_support():
    from custodian.evidence.causal import assess_draft

    proposal, catalog, context, snapshot = interface_case()
    data = proposal.model_dump(mode="json")
    data.update(
        outcome="inconclusive",
        hypotheses=None,
        missing_evidence=["No compatible upstream status observation for rival"],
    )
    draft = translate(DiagnosticProposal.model_validate(data), catalog, context)
    assert draft.outcome == "inconclusive" and draft.candidates == []
    assert assess_draft(draft, snapshot).selection.selected_key is None


@pytest.mark.parametrize("temporal", [False, True])
def test_compact_binding_errors_identify_the_exact_repair_path(temporal):
    from custodian.agent.diagnostic import parse_proposal

    proposal, catalog, context, _ = interface_case()
    data = proposal.model_dump(mode="json")
    role = "temporal" if temporal else "symptom"
    selected = data["hypotheses"]["leading"]["claims"][role][0]
    field = "cause" if temporal else "observation"
    selected.pop("fact", None)
    selected[field] = "o99999"
    with pytest.raises(DraftRejected) as rejected:
        parse_proposal(json.dumps(data), catalog, context)
    assert rejected.value.issues[0]["path"] == [
        "hypotheses",
        "leading",
        "claims",
        role,
        0,
        field,
    ]
    expected = rejected.value.issues[0]["expected"]
    assert "binding error does not establish missing evidence" in expected


def test_count_populations_come_from_captured_query_predicates():
    _, catalog, context, _ = interface_case()
    count = next(row for row in catalog.data if row["fact"]["kind"] == "count")
    capture = catalog.captures[count["capture"]]
    capture.source_refs[0].predicates.update(stage_a="raw", stage_b="normalized")
    row = next(row for row in catalog.model_view(context) if row["ref"] == count["ref"])
    assert row["population"] == dict(stage_a="raw", stage_b="normalized")


def test_failed_selections_survive_repair_without_becoming_verified_claims():
    from custodian.agent.diagnostic import packet, repair_hypotheses

    proposal, catalog, context, _ = interface_case()
    data = proposal.model_dump(mode="json")
    selected = data["hypotheses"]["leading"]["claims"]["symptom"][0]
    selected["observation"] = "unknown_observation"
    selected["ignored_extra"] = "untrusted extra text"
    retained = repair_hypotheses(json.dumps(data))
    assert retained["leading"]["claims"]["symptom"][0]["observation"] == "unknown_observation"
    assert "ignored_extra" not in json.dumps(retained)
    assert "reason" not in retained["leading"] and "missing" not in retained["leading"]
    encoded = json.loads(packet(context, list(catalog.captures.values()), "", [], retained))
    assert encoded["previous_model_hypotheses_untrusted"] == retained
    selected.pop("ignored_extra")
    with pytest.raises(DraftRejected):
        translate(DiagnosticProposal.model_validate(data), catalog, context)


@pytest.mark.parametrize(
    "raw",
    [
        "not json",
        "[]",
        '{"hypotheses":null}',
        '"' + "x" * 24000 + '"',
        '{"hypotheses":{"leading":{"claims":{"mechanism":[{"observation":NaN}]}}}}',
        json.dumps(
            {"hypotheses": {"leading": {"claims": {"mechanism": [{"observation": "x" * 5000}]}}}}
        ),
    ],
)
def test_unusable_repair_context_is_omitted(raw):
    from custodian.agent.diagnostic import repair_hypotheses

    assert repair_hypotheses(raw) is None


def test_compact_time_choices_use_distinct_t_ids_and_reject_observation_ids():
    from custodian.agent.diagnostic import model_schema, parse_proposal

    proposal, catalog, context, _ = interface_case()
    choices = catalog.observations(context)
    obs_ids = [key for key, value in choices.items() if value["test"] != "time"]
    time_ids = [key for key, value in choices.items() if value["test"] == "time"]
    assert obs_ids and all(key.startswith("o") for key in obs_ids)
    assert time_ids and all(key.startswith("t") for key in time_ids)
    assert not (set(obs_ids) & set(time_ids))

    schema = model_schema(catalog, context, compact_selections=True)
    assert schema["$defs"]["DiagnosticObservationChoice"]["enum"] == [
        key
        for key, value in catalog.scoped_observations(context).items()
        if value["test"] != "time"
    ]
    assert schema["$defs"]["DiagnosticChronologyChoice"]["enum"] == list(
        catalog.chronologies(context)
    )

    data = proposal.model_dump(mode="json")
    for side in ("leading", "rival"):
        for role, selections in data["hypotheses"][side]["claims"].items():
            for selected in selections:
                if role == "temporal":
                    for end in ("cause", "effect"):
                        ref = selected[end]
                        matched = next(
                            key
                            for key, value in choices.items()
                            if value["test"] == "time"
                            and value["fact"] == ref["fact"]
                            and value["field"] == ref["time"]
                        )
                        selected[end] = matched
                else:
                    label = selected.pop("observation")
                    fact = selected.pop("fact")
                    matched = next(
                        key
                        for key, value in choices.items()
                        if value["test"] != "time"
                        and value["fact"] == fact
                        and value["field"] + " " + value["test"] == label
                    )
                    selected["observation"] = matched
    translated = parse_proposal(json.dumps(data), catalog, context)
    assert translated.outcome == "candidate"

    bad = json.loads(json.dumps(data))
    bad["hypotheses"]["leading"]["claims"]["temporal"][0]["cause"] = obs_ids[0]
    with pytest.raises(DraftRejected) as rejected:
        parse_proposal(json.dumps(bad), catalog, context)
    assert rejected.value.issues[0]["path"] == [
        "hypotheses",
        "leading",
        "claims",
        "temporal",
        0,
        "cause",
    ]
    metric_times = [
        value["field"]
        for key, value in sorted(choices.items(), key=lambda pair: int(pair[0][1:]))
        if value["test"] == "time" and catalog.resolve(value["fact"])["fact"]["kind"] == "metric"
    ]
    assert metric_times[:2] == ["start", "end"]
