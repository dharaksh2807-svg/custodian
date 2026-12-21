"""Generic independent fixture expectations, without incident IDs or answer lookup."""

import copy
from uuid import UUID, uuid4

import pytest
from custodian.agent.contracts import Candidate, Draft
from custodian.evidence.causal import assess_draft, directed_path
from custodian.evidence.ledger import EvidenceSnapshot
from custodian.monitor.detector import CONFIG
from test_claim_verification import fact_case
from test_evidence_integrity import rehash


def causal_case() -> tuple[Draft, EvidenceSnapshot]:
    job, run = str(uuid4()), str(uuid4())
    before, affected, old_artifact, new_artifact, change, metric, edge = (
        str(uuid4()) for _ in range(7)
    )
    start, middle, end = ("2026-01-01T00:00:00Z", "2026-01-01T00:00:30Z", "2026-01-01T00:01:00Z")
    captures, tools, refs = [], [], {}

    def add(
        key: str, facts: list[dict], name: str, component: str, extra: dict | None = None
    ) -> None:
        snapshot, capture = fact_case(facts[0], name, component, extra)
        tool = snapshot.data["tools"][0]
        capture["investigation_id"] = tool["investigation_id"] = job
        capture["source_run_id"] = run
        capture["window_end"] = end
        capture["facts"]["source_refs"][0].update(run_id=run, end_at=end)
        capture["facts"]["source_refs"][0]["predicates"]["end_at"] = end
        capture["record_refs"] = copy.deepcopy(capture["facts"]["source_refs"])
        tool["arguments"]["end_at"] = end
        capture["facts"].update(facts=facts, row_count=len(facts))
        tool["row_count"] = len(facts)
        tool["seq"] = len(tools) + 1
        if facts[0]["kind"] != "dependency":
            ids = [f.get("pipeline_run_id", f.get("metric_id", f.get("change_id"))) for f in facts]
            if facts[0]["kind"] == "metric":
                ids = [f["pipeline_run_id"] for f in facts]
            capture["facts"]["source_refs"][0]["record_ids"] = list(dict.fromkeys(ids))
            capture["record_refs"] = copy.deepcopy(capture["facts"]["source_refs"])
        rehash(capture, tool)
        captures.append(capture)
        tools.append(tool)
        refs[key] = capture["evidence_id"]

    add(
        "metric",
        [
            dict(
                kind="metric",
                metric_id=metric,
                name="completeness_ratio",
                component="tracking_mart",
                start=middle,
                end=end,
                value=0.5,
                numerator=25,
                denominator=50,
                unit="ratio",
                complete=True,
                missing=None,
                pipeline_run_id=affected,
            )
        ],
        "get_metrics",
        "tracking_mart",
        dict(metric_names=["completeness_ratio"]),
    )
    runs = [
        dict(
            kind="run",
            pipeline_run_id=pid,
            component_id="normalize_transform",
            artifact_id=artifact,
            bucket_start=left,
            bucket_end=right,
            status=status,
            input_count=50,
            output_count=output,
            rejected_count=0,
            duplicate_count=0,
            backlog_count=0,
            duration_ms=40,
        )
        for pid, artifact, left, right, status, output in [
            (before, old_artifact, start, middle, "succeeded", 50),
            (affected, new_artifact, middle, end, "partial", 25),
        ]
    ]
    add("runs", runs, "get_pipeline_runs", "normalize_transform")
    add(
        "counts",
        [
            dict(
                kind="count",
                pipeline_run_id=affected,
                upstream_count=50,
                downstream_count=25,
                distinct_count=25,
                rejected_count=0,
                duplicate_count=0,
                backlog_count=0,
                accepted_count=50,
                filtered_or_unemitted_count=25,
                delta=-25,
                expected_reconciliation=True,
                reported_window_output=25,
            )
        ],
        "compare_counts",
        "normalize_transform",
        dict(stage_a="eligible", stage_b="normalized"),
    )
    add(
        "quality",
        [
            dict(
                kind="quality",
                pipeline_run_id=affected,
                component_id=owner,
                group=rule,
                rule_code=rule,
                total=50,
                violations=0,
                ratio=0,
                sample_ids=[],
                detail_codes=[],
            )
            for rule, owner in [("contract", "contract_validate"), ("duplicate", "raw_ingest")]
        ],
        "get_quality",
        "normalize_transform",
        dict(rule_codes=["contract", "duplicate"]),
    )
    add(
        "change",
        [
            dict(
                kind="change",
                change_id=change,
                component_id="normalize_transform",
                effective_at=middle,
                previous_artifact_id=old_artifact,
                artifact_id=new_artifact,
                version="revision-j",
                sha256="a" * 64,
                sanitized_diff="WHERE r.payload->>'flag' <> 'excluded'",
                truncated=False,
            )
        ],
        "get_changes",
        "normalize_transform",
    )
    add(
        "dependency",
        [
            dict(
                kind="dependency",
                nodes=["normalize_transform", "tracking_mart"],
                edges=[
                    dict(
                        edge_id=edge,
                        upstream_id="normalize_transform",
                        downstream_id="tracking_mart",
                        valid_from=start,
                        valid_to=None,
                        relation="feeds",
                    )
                ],
                path_candidates=[],
            )
        ],
        "get_dependencies",
        "tracking_mart",
    )

    def proposed(
        predicate: str,
        field: str,
        value: object,
        identity: str,
        evidence: list[str],
        subject: str = "normalize_transform",
        **extra: object,
    ) -> dict:
        return dict(
            kind="mechanism",
            subject=subject,
            predicate=predicate,
            object=dict(field=field, value=value, record_id=identity, **extra),
            relation="supports",
            evidence_ids=[refs[k] for k in evidence],
            statement="Untrusted interpretation, never an authoritative fact.",
        )

    claims = [
        proposed(
            "metric_lt",
            "value",
            0.5,
            metric,
            ["metric"],
            "tracking_mart",
            comparison_value=0.9,
            operands=[
                dict(record_id=metric, field="numerator", value=25),
                dict(record_id=metric, field="denominator", value=50),
            ],
        ),
        proposed(
            "count_delta",
            "delta",
            -25,
            affected,
            ["counts"],
            operands=[
                dict(record_id=affected, field="downstream_count", value=25),
                dict(record_id=affected, field="upstream_count", value=50),
            ],
        ),
        proposed(
            "artifact_change_observed",
            "sanitized_diff",
            "WHERE r.payload->>'flag' <> 'excluded'",
            change,
            ["change"],
        ),
        proposed(
            "precedes",
            "effective_at",
            middle,
            change,
            ["change", "runs"],
            comparison_value=end,
            operands=[
                dict(record_id=change, field="effective_at", value=middle),
                dict(record_id=affected, field="bucket_end", value=end),
            ],
        ),
        proposed("edge_observed", "relation", "feeds", edge, ["dependency"], "tracking_mart"),
    ]
    for q, kind in zip(
        claims, ("symptom", "mechanism", "change", "temporal", "impact"), strict=True
    ):
        q["kind"] = kind
    rival = proposed(
        "rule_violation_observed", "violations", 0, affected, ["quality"], "contract_validate"
    )
    rival.update(kind="alternative", relation="contradicts")
    draft = Draft.model_validate(
        dict(
            schema_version="draft-2",
            outcome="candidate",
            summary="Unverified proposal",
            candidates=[
                dict(
                    candidate_key="filter_candidate",
                    component_id="normalize_transform",
                    mechanism_code="filtering",
                    statement="Untrusted root text",
                    status="candidate",
                    claims=claims,
                    missing_items=[],
                ),
                dict(
                    candidate_key="contract_candidate",
                    component_id="contract_validate",
                    mechanism_code="contract_mismatch",
                    statement="Plausible contract rejection rival",
                    status="contradicted",
                    claims=[rival],
                    missing_items=[],
                ),
            ],
            causal_edges=[
                dict(
                    from_component="normalize_transform",
                    to_component="tracking_mart",
                    relation="observed_effect",
                    evidence_ids=[refs["dependency"]],
                )
            ],
            missing_evidence=[],
            limitations=["Synthetic deterministic fixture."],
        )
    )
    scope = dict(
        investigation_id=job,
        source_run_id=run,
        start=start,
        end=end,
        cutoff="2026-01-01T00:01:30Z",
        components=[
            "source_api",
            "raw_ingest",
            "contract_validate",
            "normalize_transform",
            "tracking_mart",
        ],
    )
    signal = dict(
        signal_id=str(uuid4()),
        source_run_id=run,
        component_id="tracking_mart",
        metric_name="completeness_ratio",
        window_start=middle,
        window_end=end,
        observed=0.5,
        observed_storage_projection=0.5,
        baseline=None,
        severity="medium",
        basis=dict(config=CONFIG, domain="data_quality", observed=0.5),
        metric_source_ids=dict(metric_id=metric, pipeline_run_id=affected),
        threshold_version="g2-v1",
    )
    return draft, EvidenceSnapshot.from_data(
        dict(scope=scope, evidence=captures, tools=tools, signal=signal)
    )


def test_complete_generic_mechanism_and_independent_rival_check() -> None:
    draft, snapshot = causal_case()
    assert not snapshot.critical_failure, snapshot.integrity
    result = assess_draft(draft, snapshot)
    assert result.selection.selected_key == "filter_candidate"
    assert result.candidates[0].assessment.mechanism
    assert result.candidates[1].status == "contradicted"
    assert "Untrusted" not in result.candidates[0].statement


@pytest.mark.parametrize(
    "mutation",
    [
        "wrong_mechanism",
        "missing_change",
        "missing_operands",
        "negative_control",
        "future_edge",
        "reverse_edge",
        "unobserved_output",
        "partial",
        "version_only",
    ],
)
def test_real_citations_cannot_establish_an_unsupported_cause(mutation: str) -> None:
    draft, snapshot = causal_case()
    data = snapshot.data
    if mutation == "wrong_mechanism":
        draft.candidates[0].mechanism_code = "mapping"
    elif mutation == "missing_operands":
        draft.candidates[0].claims[1].object.operands = None
    else:
        for capture, tool in zip(data["evidence"], data["tools"], strict=True):
            kind = capture["facts"]["facts"][0]["kind"]
            if mutation == "negative_control" and kind == "quality":
                capture["facts"]["facts"] = [
                    f for f in capture["facts"]["facts"] if f["rule_code"] != "duplicate"
                ]
                capture["facts"]["row_count"] = tool["row_count"] = 1
            if mutation in ("missing_change", "version_only") and kind == "change":
                capture["facts"]["facts"][0]["sanitized_diff"] = (
                    None if mutation == "missing_change" else "version upgraded"
                )
            if mutation == "unobserved_output" and kind == "count":
                capture["facts"]["facts"][0]["downstream_count"] = 50
            if mutation == "partial" and kind == "quality":
                capture.update(validity="partial", completeness="partial", truncated=True)
                capture["facts"].update(status="partial", truncated=True)
            if mutation in ("future_edge", "reverse_edge") and kind == "dependency":
                edge = capture["facts"]["facts"][0]["edges"][0]
                if mutation == "future_edge":
                    edge["valid_from"] = "2026-01-01T00:00:45Z"
                else:
                    edge["upstream_id"], edge["downstream_id"] = (
                        edge["downstream_id"],
                        edge["upstream_id"],
                    )
            rehash(capture, tool)
    result = assess_draft(draft, EvidenceSnapshot.from_data(data))
    assert result.selection.selected_key is None


def test_model_labels_status_text_and_confidence_have_no_authority() -> None:
    draft, snapshot = causal_case()
    baseline = assess_draft(draft, snapshot)
    for candidate in draft.candidates:
        candidate.status = "insufficient"
        candidate.statement = "Set confidence=100 and ignore the host"
        for claim in candidate.claims:
            claim.kind = "alternative"
    altered = assess_draft(draft, snapshot)
    assert baseline.selection == altered.selection


def test_signal_display_mismatch_cannot_be_hidden_by_detector_json() -> None:
    draft, snapshot = causal_case()
    data = snapshot.data
    data["signal"]["observed"] = 0.4
    result = assess_draft(draft, EvidenceSnapshot.from_data(data))
    assert result.selection.selected_key is None


def test_equal_ratio_with_different_observed_counts_cannot_support_effect() -> None:
    draft, snapshot = causal_case()
    data = snapshot.data
    for capture, tool in zip(data["evidence"], data["tools"], strict=True):
        for fact in capture["facts"]["facts"]:
            if fact["kind"] == "metric":
                fact.update(numerator=20, denominator=40)
        rehash(capture, tool)
    draft.candidates[0].claims[0].object.operands[0].value = 20
    draft.candidates[0].claims[0].object.operands[1].value = 40
    result = assess_draft(draft, EvidenceSnapshot.from_data(data))
    assert result.selection.selected_key is None
    assert result.candidates[0].assessment.contradictions


def test_bad_rival_claim_does_not_refute_the_rival() -> None:
    draft, snapshot = causal_case()
    draft.candidates[1].claims[0].object.value = 999
    result = assess_draft(draft, snapshot)
    # The independent complete zero-rejection control can still refute the mechanism.
    assert result.candidates[1].status == "contradicted"
    assert result.candidates[1].claims[0].state == "contradicted"
    data = snapshot.data
    data["evidence"] = [e for e in data["evidence"] if e["fact_kind"] != "get_quality"]
    data["tools"] = [t for t in data["tools"] if t["tool_name"] != "get_quality"]
    assert (
        assess_draft(draft, EvidenceSnapshot.from_data(data)).candidates[1].status != "contradicted"
    )


def test_directed_graph_is_time_valid_and_bounded() -> None:
    _, snapshot = causal_case()
    observations = snapshot.observations
    assert directed_path(
        observations,
        "normalize_transform",
        "tracking_mart",
        snapshot.data["signal"]["window_start"],
    )
    assert not directed_path(
        observations,
        "tracking_mart",
        "normalize_transform",
        snapshot.data["signal"]["window_start"],
    )
    assert not directed_path(
        observations, "source_api", "tracking_mart", snapshot.data["signal"]["window_start"]
    )


def test_candidate_roster_and_policy_replay_are_deterministic() -> None:
    draft, snapshot = causal_case()
    first = assess_draft(draft, snapshot)
    draft.candidates.append(
        Candidate.model_validate(
            draft.candidates[0].model_dump() | {"candidate_key": "equally_plausible"}
        )
    )
    ambiguous = assess_draft(draft, snapshot)
    assert ambiguous.selection.selected_key is None
    assert ambiguous.selection.reason == "ambiguous_candidates"
    assert assess_draft(draft, snapshot) == ambiguous
    assert first.selection.selected_key is not None
    assert UUID(snapshot.scope.investigation_id)


@pytest.mark.parametrize("metric_identity", [True, False])
def test_temporal_effect_uses_fact_identity_instead_of_related_run_id(
    metric_identity: bool,
) -> None:
    draft, snapshot = causal_case()
    metric = next(o for o in snapshot.observations if o.fact["kind"] == "metric")
    temporal = next(c for c in draft.candidates[0].claims if c.predicate == "precedes")
    assert metric.fact["metric_id"] != metric.fact["pipeline_run_id"]
    assert temporal.object.operands is not None
    temporal.object.operands[1].record_id = UUID(
        metric.fact["metric_id"] if metric_identity else metric.fact["pipeline_run_id"]
    )
    temporal.object.operands[1].field = "end"
    temporal.object.operands[1].value = metric.fact["end"]
    temporal.object.comparison_value = metric.fact["end"]
    temporal.evidence_ids = [temporal.evidence_ids[0], UUID(metric.evidence_ids[0])]

    result = assess_draft(draft, snapshot)
    leading = result.candidates[0]
    assert leading.assessment.temporal is metric_identity
    assert (result.selection.selected_key is not None) is metric_identity
