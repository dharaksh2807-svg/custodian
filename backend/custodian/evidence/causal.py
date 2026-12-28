"""Host causal qualification. Proposed labels and explanations have no authority."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from custodian.agent.contracts import Candidate, Draft
from custodian.evidence.confidence import (
    DEFAULT_POLICY,
    Assessment,
    ScoringPolicy,
    Selection,
    SourceGroup,
    select_candidate,
)
from custodian.evidence.contracts import source_contract_supported
from custodian.evidence.ledger import EvidenceSnapshot, Observation, digest, utc
from custodian.evidence.validator import ClaimVerification, component, identity, verify_claim

MECHANISMS = {
    "filtering": (
        "applied bounded exclusion predicate, preceding applied artifact, "
        "matched unique eligible/output loss with complete duplicate reconciliation"
    ),
    "contract_mismatch": (
        "positive matched violations at rule owner or typed source revision, stable expected "
        "contract, compatible prior population and observed incompatible rejected population"
    ),
    "duplication": "positive matched duplicate rule and duplicate input count at the rule owner",
    "throttling": "unfiltered source request 429 count with a separately captured rate breach",
    "dependency_failure": "failed upstream run with observed downstream impact",
    "mapping": "owner-issued versioned expected mapping, matched observed status counts, "
    "applied producer artifact and positive independently recomputed violations",
    "demand_change": "unsupported without an independently bound demand observation",
    "other": "unsupported mechanism",
}
EXCLUSION = re.compile(
    r"WHERE\s+[a-zA-Z_][a-zA-Z0-9_]*\.payload\s*->>\s*'[a-zA-Z_][a-zA-Z0-9_]*'\s*(?:<>|!=)\s*'[^'\n]{1,80}'",
    re.IGNORECASE,
)


def directed_path(
    observations: tuple[Observation, ...], start: str, end: str, effect: Any
) -> tuple[str, ...]:
    at = utc(effect)
    edges = [
        (o.key, o.fact)
        for o in observations
        if o.fact["kind"] == "edge"
        and utc(o.fact["valid_from"]) <= at
        and (o.fact["valid_to"] is None or utc(o.fact["valid_to"]) > at)
    ]
    if start == end:
        return (
            ("self",)
            if any(start in (fact["upstream_id"], fact["downstream_id"]) for _, fact in edges)
            else ()
        )
    frontier: list[tuple[str, tuple[str, ...]]] = [(start, ())]
    visited = {start}
    for _ in range(3):
        next_frontier = []
        for node, path in frontier:
            for key, fact in edges:
                if fact["upstream_id"] != node or fact["downstream_id"] in visited:
                    continue
                route = (*path, key)
                if fact["downstream_id"] == end:
                    return route
                visited.add(fact["downstream_id"])
                next_frontier.append((fact["downstream_id"], route))
        frontier = next_frontier
    return ()


def affected_observations(
    observations: tuple[Observation, ...], signal: dict[str, Any]
) -> tuple[Observation, ...]:
    start, end = utc(signal["window_start"]), utc(signal["window_end"])
    runs = {
        o.fact["pipeline_run_id"]
        for o in observations
        if o.fact["kind"] == "run"
        and utc(o.fact["bucket_start"]) == start
        and utc(o.fact["bucket_end"]) == end
    }
    result = []
    for observation in observations:
        fact = observation.fact
        kind = fact["kind"]
        direct = kind == "metric" and utc(fact["start"]) == start and utc(fact["end"]) == end
        joined = (
            kind in ("run", "count", "quality", "contract", "mapping")
            and fact["pipeline_run_id"] in runs
        )
        aggregate = (
            kind == "requests"
            and utc(observation.reference["start_at"]) == start
            and utc(observation.reference["end_at"]) == end
        )
        if direct or joined or aggregate:
            result.append(observation)
    return tuple(result)


def reconciliations(observations: tuple[Observation, ...]) -> tuple[Observation, ...]:
    return tuple(
        o
        for o in observations
        if o.fact["kind"] == "count"
        and o.reference["predicates"].get("stage_a") == "eligible"
        and o.reference["predicates"].get("stage_b") == "normalized"
        and o.complete
        and o.fact["expected_reconciliation"]
    )


def control(
    observations: tuple[Observation, ...], counts: tuple[Observation, ...], rule: str, *, zero: bool
) -> tuple[str, ...]:
    if not counts:
        return ()
    keys: list[str] = []
    for count in counts:
        matching = [
            o
            for o in observations
            if o.fact["kind"] == "quality"
            and o.fact["rule_code"] == rule
            and o.fact["pipeline_run_id"] == count.fact["pipeline_run_id"]
            and o.reference["predicates"].get("group_by") == "rule"
            and o.complete
        ]
        if len(matching) != 1:
            return ()
        observation = matching[0]
        fact, numbers = observation.fact, count.fact
        expected = numbers["rejected_count"] if rule == "contract" else numbers["duplicate_count"]
        if (
            fact["total"] <= 0
            or fact["total"] != numbers["accepted_count"] + numbers["rejected_count"]
            or fact["violations"] != expected
            or (zero and expected != 0)
            or (not zero and expected <= 0)
        ):
            return ()
        keys.extend((observation.key, count.key))
    return tuple(sorted(set(keys)))


def mechanism(
    candidate: Candidate,
    observations: tuple[Observation, ...],
    affected: tuple[Observation, ...],
    counts: tuple[Observation, ...],
    claims: tuple[ClaimVerification, ...],
) -> tuple[str, ...]:
    owner, code = candidate.component_id, candidate.mechanism_code
    if code == "mapping":
        from custodian.evidence.mapping import valid_mapping

        for observed in affected:
            fact = observed.fact
            if (
                fact["kind"] != "mapping"
                or component(observed) != owner
                or not observed.complete
                or not valid_mapping(fact)
                or fact["mismatch_count"] <= 0
            ):
                continue
            matching = [
                o
                for o in affected
                if o.fact["kind"] == "run"
                and component(o) == owner
                and o.fact["pipeline_run_id"] == fact["pipeline_run_id"]
                and o.fact["artifact_id"] == fact["artifact_id"]
                and o.fact["output_count"] == fact["total"]
            ]
            mapping_changes = [
                o
                for o in observations
                if o.fact["kind"] == "change"
                and component(o) == owner
                and o.complete
                and not o.fact["truncated"]
                and o.fact["artifact_id"] == fact["artifact_id"]
                and utc(o.fact["effective_at"]) <= utc(fact["bucket_start"])
            ]
            # The requirement governs this observed window, including an artifact
            # deployed earlier. valid_mapping independently enforces its activation.
            if len(matching) == 1 and len(mapping_changes) == 1:
                return (observed.key, matching[0].key, mapping_changes[0].key)
    if code == "filtering":
        for count in counts:
            numbers = count.fact
            runs = [
                o
                for o in affected
                if o.fact["kind"] == "run"
                and component(o) == owner
                and o.fact["pipeline_run_id"] == numbers["pipeline_run_id"]
            ]
            if len(runs) != 1 or not 0 < numbers["downstream_count"] < numbers["upstream_count"]:
                continue
            run = runs[0].fact
            if (
                run["output_count"] != numbers["downstream_count"]
                or run["input_count"] != numbers["accepted_count"] + numbers["rejected_count"]
                or numbers["upstream_count"]
                > numbers["accepted_count"] - numbers["duplicate_count"]
                or numbers["filtered_or_unemitted_count"]
                != numbers["upstream_count"] - numbers["downstream_count"]
            ):
                continue
            for change in observations:
                fact = change.fact
                if (
                    fact["kind"] != "change"
                    or component(change) != owner
                    or fact["truncated"]
                    or not change.complete
                    or fact["artifact_id"] != run["artifact_id"]
                    or not EXCLUSION.fullmatch(fact["sanitized_diff"] or "")
                ):
                    continue
                prior = [
                    o
                    for o in observations
                    if o.fact["kind"] == "run"
                    and component(o) == owner
                    and o.fact["artifact_id"] == fact["previous_artifact_id"]
                    and utc(o.fact["bucket_end"]) <= utc(fact["effective_at"])
                    and o.fact["output_count"] == numbers["upstream_count"]
                    and o.fact["rejected_count"] == o.fact["backlog_count"] == 0
                    and o.complete
                ]
                for baseline in prior:
                    keys = (count.key, runs[0].key, change.key, baseline.key)
                    if (
                        baseline.fact["input_count"] == baseline.fact["output_count"]
                        and baseline.fact["duplicate_count"] == 0
                    ):
                        return tuple(sorted(keys))
                    matched_prior = [
                        c
                        for c in reconciliations(observations)
                        if c.fact["pipeline_run_id"] == baseline.fact["pipeline_run_id"]
                        and c.fact["accepted_count"] == baseline.fact["input_count"]
                        and c.fact["duplicate_count"] == baseline.fact["duplicate_count"]
                        and c.fact["accepted_count"] - c.fact["duplicate_count"]
                        == c.fact["upstream_count"]
                        == c.fact["downstream_count"]
                        == c.fact["reported_window_output"]
                        == baseline.fact["output_count"]
                        and c.fact["filtered_or_unemitted_count"]
                        == c.fact["rejected_count"]
                        == c.fact["backlog_count"]
                        == 0
                    ]
                    if len(matched_prior) == 1:
                        return tuple(sorted((*keys, matched_prior[0].key)))
    if code in ("contract_mismatch", "duplication"):
        rule = "contract" if code == "contract_mismatch" else "duplicate"
        positive = control(affected, counts, rule, zero=False)
        owners = {
            component(o) for o in affected if o.key in positive and o.fact["kind"] == "quality"
        }
        if positive and owner in owners:
            return positive
        if positive and code == "contract_mismatch":
            for observed in affected:
                fact = observed.fact
                if (
                    fact["kind"] != "contract"
                    or component(observed) != owner
                    or not observed.complete
                ):
                    continue
                matching = [
                    c
                    for c in counts
                    if c.fact["pipeline_run_id"] == fact["pipeline_run_id"]
                    and c.fact["rejected_count"] == fact["rejected_count"]
                    and c.fact["accepted_count"] + c.fact["rejected_count"] == fact["total"]
                ]
                for baseline in observations:
                    if (
                        baseline.fact["kind"] == "contract"
                        and component(baseline) == owner
                        and baseline.complete
                        and matching
                        and fact["validator_id"] in owners
                        and source_contract_supported(fact, baseline.fact)
                    ):
                        changes = [
                            o.key
                            for o in observations
                            if o.fact["kind"] == "change"
                            and o.complete
                            and component(o) == owner
                            and o.fact["change_id"] == fact["change_id"]
                            and o.fact["artifact_id"] == fact["artifact_id"]
                            and o.fact["previous_artifact_id"] == fact["previous_artifact_id"]
                            and utc(o.fact["effective_at"]) == utc(fact["effective_at"])
                            and o.fact["sanitized_diff"] == fact["producer_manifest"]
                        ]
                        return tuple(sorted((*positive, observed.key, baseline.key, *changes)))
    if code == "throttling":
        requests = [
            o
            for o in affected
            if o.fact["kind"] == "requests"
            and component(o) == owner
            and o.complete
            and o.reference["predicates"].get("status_class") is None
            and o.fact["statuses"].get("429", 0) > 0
        ]
        verified = {
            key for claim in claims if claim.state == "verified" for key in claim.observation_keys
        }
        rates = [
            o
            for o in affected
            if o.key in verified
            and o.fact["kind"] == "metric"
            and component(o) == owner
            and o.fact["name"] == "source_429_rate"
            and o.fact["value"] > 0
        ]
        if requests and rates:
            return tuple(sorted({o.key for o in (*requests, *rates)}))
    if code == "dependency_failure":
        return tuple(
            o.key
            for o in affected
            if o.fact["kind"] == "run"
            and component(o) == owner
            and o.complete
            and o.fact["status"] == "failed"
            and o.fact["input_count"] > 0
        )
    return ()


@dataclass(frozen=True)
class CandidateAssessment:
    key: str
    assessment: Assessment
    status: str
    claims: tuple[ClaimVerification, ...]
    statement: str
    proof_keys: tuple[str, ...]
    contradiction_keys: tuple[str, ...]


@dataclass(frozen=True)
class CausalEvaluation:
    candidates: tuple[CandidateAssessment, ...]
    selection: Selection
    additional_selections: tuple[Selection, ...] = ()
    residuals: tuple[dict[str, Any], ...] = ()


def assess_candidate(
    candidate: Candidate,
    snapshot: EvidenceSnapshot,
    observations: tuple[Observation, ...],
    draft: Draft,
    check: Callable[[], None],
    signal_override: dict[str, Any] | None = None,
) -> CandidateAssessment:
    signal = signal_override or snapshot.data.get("signal", {})
    check()
    claims = []
    for claim in candidate.claims:
        check()
        claims.append(verify_claim(claim, snapshot))
    decisions = tuple(claims)
    verified = {
        key for claim in decisions if claim.state == "verified" for key in claim.observation_keys
    }
    affected = affected_observations(observations, signal)
    counts = reconciliations(affected)
    proof = mechanism(candidate, observations, affected, counts, decisions)
    contract_zero = control(affected, counts, "contract", zero=True)
    duplicate_zero = control(affected, counts, "duplicate", zero=True)
    negative = (
        bool(duplicate_zero)
        if candidate.mechanism_code == "contract_mismatch"
        else bool(contract_zero)
    )
    if candidate.mechanism_code == "filtering":
        # A complete duplicate control can establish an independent co-fault.
        # Unique eligible/output reconciliation, not an assumption of zero duplicates,
        # proves the residual filtering loss cannot be explained by duplicate intake.
        duplicate_accounted = control(affected, counts, "duplicate", zero=False)
        negative = negative and bool(duplicate_zero or (proof and duplicate_accounted))
    if candidate.mechanism_code == "mapping":
        # Mapping populations are emitted unique events. Independently matched raw
        # repeats cannot explain incorrect values in that separate population.
        duplicate_accounted = control(affected, counts, "duplicate", zero=False)
        negative = negative and bool(duplicate_zero or (proof and duplicate_accounted))
    if candidate.mechanism_code in ("throttling", "dependency_failure"):
        negative = negative and bool(duplicate_zero)
    negative = negative and bool(counts) and all(c.fact["backlog_count"] == 0 for c in counts)
    contradiction_keys = (
        contract_zero
        if candidate.mechanism_code == "contract_mismatch"
        else (duplicate_zero if candidate.mechanism_code == "duplication" else ())
    )
    decisive = bool(contradiction_keys)
    metric_keys = tuple(
        o.key
        for o in affected
        if o.key in verified
        and o.fact["kind"] == "metric"
        and o.fact["name"] == signal["metric_name"]
        and component(o) == signal["component_id"]
        # The detector JSON retains the original calculation. Its numeric display
        # column can be rounded by PostgreSQL's float-to-numeric conversion.
        and o.fact["value"] == signal.get("basis", {}).get("observed")
        and signal.get("observed") == signal.get("observed_storage_projection")
        and o.fact["metric_id"] == signal.get("metric_source_ids", {}).get("metric_id")
        and o.fact["pipeline_run_id"] == signal.get("metric_source_ids", {}).get("pipeline_run_id")
        and o.fact["complete"]
    )
    output = False
    projection_conflicts = set()
    for observation in affected:
        if observation.fact["kind"] != "metric" or observation.key not in verified:
            continue
        metric = observation.fact
        for count in counts:
            numbers = count.fact
            if metric["pipeline_run_id"] != numbers["pipeline_run_id"]:
                continue
            if candidate.mechanism_code == "duplication" and metric["name"] == "duplicate_rate":
                output = output or (
                    observation.key in metric_keys
                    and metric["numerator"] == numbers["duplicate_count"] > 0
                    and metric["denominator"]
                    == numbers["accepted_count"] + numbers["rejected_count"]
                )
            if candidate.mechanism_code == "mapping" and metric["name"] == "invalid_sequence_rate":
                sequence = [
                    o
                    for o in affected
                    if o.fact["kind"] == "quality"
                    and o.fact["rule_code"] == "sequence"
                    and o.complete
                    and o.fact["pipeline_run_id"] == metric["pipeline_run_id"]
                    and o.fact["violations"] == metric["numerator"] > 0
                    and o.fact["total"] == metric["denominator"]
                ]
                output = output or bool(observation.key in metric_keys and proof and sequence)
            if metric["name"] == "completeness_ratio":
                matched = (
                    metric["numerator"] == numbers["downstream_count"]
                    and metric["denominator"] == numbers["upstream_count"]
                )
            elif metric["name"] == "output_count":
                matched = metric["value"] == numbers["reported_window_output"]
            elif metric["name"] == "rejection_rate":
                matched = (
                    metric["numerator"] == numbers["rejected_count"]
                    and metric["denominator"]
                    == numbers["accepted_count"] + numbers["rejected_count"]
                )
            else:
                continue
            if not matched:
                projection_conflicts.add("projection/" + digest([observation.key, count.key]))
            output = output or (
                matched
                and (
                    (
                        candidate.mechanism_code != "duplication"
                        and (
                            numbers["downstream_count"] < numbers["upstream_count"]
                            or numbers["rejected_count"] > 0
                        )
                    )
                    or (
                        candidate.mechanism_code == "duplication"
                        and numbers["duplicate_count"] > 0
                        and numbers["reported_window_output"] > numbers["distinct_count"]
                    )
                )
            )
        if observation.key in metric_keys and candidate.mechanism_code == "throttling" and proof:
            for request in affected:
                if request.fact["kind"] != "requests" or request.key not in proof:
                    continue
                requests = request.fact
                matched = (
                    (
                        metric["name"] == "source_attempt_count"
                        and metric["value"] == requests["total"]
                    )
                    or (
                        metric["name"] == "source_429_rate"
                        and metric["numerator"] == requests["statuses"].get("429", 0)
                        and metric["denominator"] == requests["total"]
                    )
                    or (
                        metric["name"] == "source_success_count"
                        and metric["value"]
                        == sum(
                            n for code, n in requests["statuses"].items() if code.startswith("2")
                        )
                    )
                )
                output = output or (matched and requests["statuses"].get("429", 0) > 0)
    path = directed_path(
        observations, candidate.component_id, signal["component_id"], signal["window_start"]
    )
    invalid_edge = any(
        (
            edge.from_component == candidate.component_id
            or edge.to_component == signal["component_id"]
        )
        and not directed_path(
            observations, edge.from_component, edge.to_component, signal["window_start"]
        )
        for edge in draft.causal_edges
    )
    temporal = False
    for proposed, decision in zip(candidate.claims, decisions, strict=True):
        operands = proposed.object.operands
        if proposed.predicate != "precedes" or decision.state != "verified" or operands is None:
            continue
        left = [
            o for o in observations if o.key in proof and identity(o) == str(operands[0].record_id)
        ]
        right = [o for o in affected if identity(o) == str(operands[1].record_id)]
        temporal = temporal or bool(
            left
            and right
            and operands[0].field
            in ("effective_at", "end", "bucket_end", "first_429_at", "first_violation_at")
            and operands[1].field in ("start", "bucket_start", "end", "bucket_end")
        )
    contradictions = frozenset(projection_conflicts) | frozenset(
        "claim/" + key
        for claim in decisions
        if claim.state == "contradicted"
        for key in claim.observation_keys
    )
    relevant = (
        set(proof)
        | set(metric_keys)
        | set(path)
        | set(contract_zero)
        | set(duplicate_zero)
        | verified
    )
    groups = frozenset(
        SourceGroup("downstream" if o.group == "count_reconciliation" else o.group)
        for o in observations
        if o.key in relevant
    )
    assessment = Assessment(
        key=candidate.candidate_key,
        mechanism=bool(proof),
        temporal=temporal,
        dependency=bool(path) and not invalid_edge,
        affected_output=output,
        symptom=bool(metric_keys),
        essential_claims_verified=all(claim.state == "verified" for claim in decisions),
        negative_control_checked=negative,
        source_groups=groups,
        contradictions=contradictions,
        critical_integrity_failure=snapshot.critical_failure,
        decisive_contradiction=decisive,
        invalid_necessary_edge=invalid_edge,
    )
    status = "not_evaluated"
    if affected:
        status = "insufficient"
    if proof and temporal and path and output and negative and assessment.essential_claims_verified:
        status = "supported"
    if decisive:
        status = "contradicted"
    statement = (
        f"{candidate.component_id} has observed support for {candidate.mechanism_code}. "
        "Causal explanation is inferred."
        if proof
        else "Causal mechanism remains unverified."
    )
    return CandidateAssessment(
        candidate.candidate_key,
        assessment,
        status,
        decisions,
        (
            f"Complete matched controls contradict {candidate.mechanism_code} "
            f"at {candidate.component_id}."
        )
        if decisive
        else statement,
        proof,
        contradiction_keys,
    )


def assess_draft(
    draft: Draft,
    snapshot: EvidenceSnapshot,
    policy: ScoringPolicy = DEFAULT_POLICY,
    check: Callable[[], None] | None = None,
) -> CausalEvaluation:
    def check_work() -> None:
        if check is not None:
            check()

    observations = snapshot.observations
    evaluations = tuple(
        assess_candidate(c, snapshot, observations, draft, check_work)
        for c in draft.candidates
        if c.symptom_metric_id is None
    )
    checked = {e.key for e in evaluations if e.proof_keys or e.assessment.decisive_contradiction}
    final = tuple(
        replace(e, assessment=replace(e.assessment, alternative_checked=bool(checked - {e.key})))
        for e in evaluations
    )
    primary = select_candidate(tuple(e.assessment for e in final), policy)
    from custodian.evidence.concurrent import anomaly_signals, residual_populations

    signals = anomaly_signals(snapshot)
    additional, selections = [], []
    trigger = snapshot.data.get("signal", {}).get("metric_source_ids", {}).get("metric_id")
    seen = {
        (c.component_id, c.mechanism_code)
        for c in draft.candidates
        if c.candidate_key == primary.selected_key
    }
    for candidate in draft.candidates:
        if candidate.symptom_metric_id is None:
            continue
        signal = signals.get(str(candidate.symptom_metric_id))
        # Every extra cause needs a different measured effect, its own complete
        # causal gates, and a contest against the other proposals in that scope.
        valid = (
            signal is not None
            and str(candidate.symptom_metric_id) != trigger
            and (candidate.component_id, candidate.mechanism_code) not in seen
        )
        scoped = tuple(
            assess_candidate(c, snapshot, observations, draft, check_work, signal)
            for c in draft.candidates
        )
        checked = {e.key for e in scoped if e.proof_keys or e.assessment.decisive_contradiction}
        scoped = tuple(
            replace(
                e,
                assessment=replace(
                    e.assessment,
                    alternative_checked=bool(checked - {e.key}),
                    symptom=e.assessment.symptom and valid,
                ),
            )
            for e in scoped
        )
        selection = select_candidate(tuple(e.assessment for e in scoped), policy)
        # A competing candidate winning here does not grant it a second diagnosis.
        if selection.selected_key != candidate.candidate_key:
            selection = replace(selection, selected_key=None)
        selections.append(selection)
        additional.append(next(e for e in scoped if e.key == candidate.candidate_key))
        if selection.selected_key:
            seen.add((candidate.component_id, candidate.mechanism_code))
    covered = {trigger} if primary.selected_key else set()
    covered.update(
        str(c.symptom_metric_id)
        for c in draft.candidates
        if any(s.selected_key == c.candidate_key for s in selections)
    )
    residuals = residual_populations(snapshot, signals, covered)
    return CausalEvaluation((*final, *additional), primary, tuple(selections), tuple(residuals))
