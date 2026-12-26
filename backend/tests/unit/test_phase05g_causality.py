"""Evidence-backed separation and independent mapping regressions."""

from dataclasses import replace
from typing import get_args

import pytest
from custodian.evidence.causal import assess_draft, mechanism
from custodian.evidence.ledger import EvidenceSnapshot, Observation, canonical, digest
from custodian.monitor.service import correlates
from test_causal_verification import causal_case
from test_evidence_integrity import rehash


def test_every_offered_time_field_is_accepted_by_the_diagnostic_contract():
    from custodian.agent.contracts import DiagnosticTimeReference
    from custodian.evidence.validator import TIME_FIELDS

    assert set(get_args(DiagnosticTimeReference.model_fields["time"].annotation)) >= TIME_FIELDS
    assert DiagnosticTimeReference(fact=0, time="first_violation_at").fact == 0


@pytest.mark.parametrize("matched", [False, True])
def test_filtering_baseline_with_duplicates_requires_its_own_reconciliation(matched):
    from custodian.evidence.causal import affected_observations, reconciliations

    draft, snapshot = causal_case()
    old = next(
        o
        for o in snapshot.observations
        if o.fact["kind"] == "run" and o.fact["input_count"] == o.fact["output_count"]
    )
    count = next(o for o in snapshot.observations if o.fact["kind"] == "count")
    baseline = replace(
        old, fact_json=canonical(old.fact | dict(input_count=100, duplicate_count=50))
    )
    observations = tuple(baseline if o.key == old.key else o for o in snapshot.observations)
    if matched:
        prior = replace(
            count,
            key="matched_prior_count",
            fact_json=canonical(
                count.fact
                | dict(
                    pipeline_run_id=old.fact["pipeline_run_id"],
                    accepted_count=100,
                    duplicate_count=50,
                    upstream_count=50,
                    downstream_count=50,
                    distinct_count=50,
                    reported_window_output=50,
                    delta=0,
                    filtered_or_unemitted_count=0,
                )
            ),
        )
        observations = (*observations, prior)
    affected = affected_observations(observations, snapshot.data["signal"])
    assert (
        bool(mechanism(draft.candidates[0], observations, affected, reconciliations(affected), ()))
        is matched
    )


def test_unique_eligible_shortfall_separates_duplication_from_filtering():
    row = dict(
        raw_count=180,
        validation_count=180,
        eligible=90,
        output_distinct=60,
        reported_window_output=60,
        emitted=60,
        backlog_count=0,
        stat_id="captured",
    )
    edges = [dict(upstream_id="raw_ingest", downstream_id="tracking_mart")]
    seed = dict(component="raw_ingest", metric="duplicate_rate")
    assert not correlates(seed, "tracking_mart", "completeness_ratio", edges, row=row)
    # Rejected records leave no residual eligible-population loss to attribute separately.
    rejected = row | dict(eligible=0, output_distinct=0, emitted=0, reported_window_output=0)
    contract = dict(component="contract_validate", metric="rejection_rate")
    contract_edges = [dict(upstream_id="contract_validate", downstream_id="tracking_mart")]
    assert correlates(contract, "tracking_mart", "freshness_lag_s", contract_edges, row=rejected)


def test_filtering_proof_accounts_for_positive_duplicate_control():
    draft, snapshot = causal_case()
    data = snapshot.data
    for capture in data["evidence"]:
        for fact in capture["facts"]["facts"]:
            if fact["kind"] == "run" and fact["output_count"] == 25:
                fact["input_count"] = 100
                fact["duplicate_count"] = 25
            if fact["kind"] == "count":
                fact.update(accepted_count=100, duplicate_count=50)
            if fact["kind"] == "quality":
                fact["total"] = 100
                if fact["rule_code"] == "duplicate":
                    fact.update(violations=50, ratio=0.5)
        tool = next(t for t in data["tools"] if t["call_id"] == capture["call_id"])
        rehash(capture, tool)
    result = assess_draft(draft, EvidenceSnapshot.from_data(data))
    filtering = next(c for c in result.candidates if c.key == "filter_candidate")
    assert filtering.assessment.mechanism
    assert filtering.assessment.negative_control_checked
    assert filtering.status == "supported"


@pytest.mark.parametrize("requirement_after_deploy", [False, True])
def test_mapping_requires_independent_requirement_and_matched_applied_artifact(
    requirement_after_deploy,
):
    draft, snapshot = causal_case()
    observations = snapshot.observations
    run = next(o for o in observations if o.fact["kind"] == "run" and o.fact["output_count"] == 25)
    if requirement_after_deploy:
        observations = tuple(
            replace(o, fact_json=canonical(o.fact | dict(effective_at="2026-01-01T00:00:00Z")))
            if o.fact["kind"] == "change"
            else o
            for o in observations
        )
    expected = {"created": "created", "delivered": "delivered"}
    fact = dict(
        kind="mapping",
        record_id=run.fact["pipeline_run_id"],
        pipeline_run_id=run.fact["pipeline_run_id"],
        component_id="normalize_transform",
        artifact_id=run.fact["artifact_id"],
        contract_id="independent-source-contract",
        contract_version="approved-v1",
        authority_ref="source-owner/status-contract",
        authority_role="bootstrap_owner",
        valid_from=run.fact["bucket_start"],
        issued_at="2026-01-01T00:00:00Z",
        expected_mapping=expected,
        expected_sha256=digest(expected),
        observed_counts={"created": {"delivered": 25}},
        total=25,
        mismatch_count=25,
        first_violation_at=run.fact["bucket_start"],
        bucket_start=run.fact["bucket_start"],
        bucket_end=run.fact["bucket_end"],
    )
    candidate = draft.candidates[0].model_copy(update=dict(mechanism_code="mapping"))

    def prove(value):
        observation = Observation(
            "mapping-witness",
            canonical(value),
            run.reference_json,
            run.evidence_ids,
            "run_quality",
            True,
        )
        return mechanism(
            candidate, (*observations, observation), (*observations, observation), (), ()
        )

    assert prove(fact)
    assert not prove(fact | dict(authority_role="logiflow_writer"))
    assert not prove(fact | dict(expected_sha256="0" * 64))
    assert not prove(fact | dict(artifact_id="different-applied-artifact"))
    assert not prove(fact | dict(observed_counts={"created": {"created": 25}}))
    assert not prove(fact | dict(valid_from=run.fact["bucket_end"]))
    assert not mechanism(candidate, observations, observations, (), ())
