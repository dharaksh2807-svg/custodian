"""Host-only engineering assessment. Model text is retained as untrusted advice."""

import hashlib
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from custodian.evidence.ledger import digest
from custodian.remediation.assessment_contracts import (
    AlternativeAssessment,
    Assessment,
    AssessmentProvenance,
    Finding,
    ImpactAssessment,
    RiskFinding,
    RollbackArtifact,
    RollbackAssessment,
    ValidationStep,
)
from custodian.remediation.assessment_impact import (
    assess_impact,
    assessment_evidence,
    comparable_baseline,
    fact,
    kind,
)
from custodian.remediation.contracts import EvidenceItem, Recommendation, RecommendationContext
from custodian.remediation.semantics import corrections, rollback_plan

POLICY_VERSION = "engineering-assessment-2"


def verify_binding(recommendation: Recommendation, context: RecommendationContext) -> None:
    provenance = recommendation.provenance
    expected = {
        "origin": context.origin,
        "verification_id": context.verification_id,
        "verification_sha256": context.verification_sha256,
        "source_sha256": context.source_sha256,
        "source_version": context.source_version,
        "context_sha256": digest(context.model_dump(mode="json")),
        "policy": context.policy,
    }
    if (
        recommendation.investigation_id != context.investigation_id
        or any(provenance.get(key) != value for key, value in expected.items())
        or recommendation.verified_observations != context.evidence
        or any(e.origin != context.origin for e in context.evidence)
        or len({e.ref for e in context.evidence}) != len(context.evidence)
        or any(t not in context.targets for t in recommendation.targets)
    ):
        raise ValueError("assessment_source_binding")


def risk_findings(
    recommendation: Recommendation,
    evidence: list[EvidenceItem],
) -> list[RiskFinding]:
    proposal = recommendation.model_proposal
    if proposal is None:
        return []
    targets = [t.identity for t in recommendation.targets]
    component = targets[0] if len(targets) == 1 else None
    refs = sorted({ref for t in recommendation.targets for ref in t.evidence_refs})
    dimensions = {
        "compatibility": (
            "A target change can alter a downstream consumer's assumptions.",
            "Dependent outputs may become incompatible or inconsistent.",
            "Review the reachable consumer contracts against the exact proposed change.",
        ),
        "disruption": (
            "Changing the target may interrupt processing during transition.",
            "In-flight windows may fail or remain partially processed.",
            (
                "Identify the change boundary and verify handling of in-flight work before "
                "implementation."
            ),
        ),
        "irreversibility": (
            "Reverting code or configuration does not undo emitted data or side effects.",
            "Previously emitted records may require a separate restoration plan.",
            "Identify a recoverable preimage and data restoration prerequisites before any change.",
        ),
    }
    category = proposal.category
    data_change = category in ("code", "sql", "schema", "data")
    if data_change:
        dimensions.update(
            {
                "data_loss": (
                    "Changing row selection or transformation can omit eligible records.",
                    "Valid records may remain missing or be discarded.",
                    "Compare eligible event identities and preserve all unrelated guards.",
                ),
                "unintended_inclusion": (
                    "Relaxing selection may admit records outside business policy.",
                    "Invalid or unauthorized populations may enter downstream data.",
                    (
                        "Confirm business eligibility and the complete source before "
                        "relaxing selection."
                    ),
                ),
                "duplicates": (
                    "Changed selection or reprocessing may emit an existing event again.",
                    "Downstream aggregates may double count records.",
                    "Prove event-key uniqueness and idempotency with matched input/output samples.",
                ),
                "contract": (
                    "Newly emitted or modified records may violate a consumer contract.",
                    "Consumers may reject records or silently misinterpret fields.",
                    (
                        "Check required fields, types and consumer compatibility on the "
                        "proposed population."
                    ),
                ),
            }
        )
    groups = {fact(e).get("group") for e in evidence if kind(e) == "quality"}
    text = " ".join([proposal.intervention, *proposal.alternatives, *proposal.risks]).lower()
    replay = category == "data" or any(
        word in text for word in ("replay", "backfill", "inject", "reprocess")
    )
    if replay:
        dimensions["replay"] = (
            (
                "Replay or downstream re-injection can bypass upstream validation and "
                "duplicate prior outputs."
            ),
            "Consumers can observe inconsistent history or duplicate records.",
            (
                "Establish retained source, deduplication keys, ordering, eligibility and a"
                " reconciliation boundary."
            ),
        )
    if replay or "sequence" in groups:
        dimensions["ordering"] = (
            "Late or newly admitted events may violate event ordering.",
            "Sequence-dependent consumers may compute inconsistent state.",
            "Compare event and processing order for matched keys, including late-arrival cases.",
        )
    if category in ("permissions", "connectivity") or any(
        word in text for word in ("permission", "privilege", "access control")
    ):
        dimensions["security"] = (
            "Changing access boundaries can broaden the authorized data or actor scope.",
            "An unintended principal may gain access or an authorized reader may lose it.",
            (
                "Review least-privilege grants and positive/negative authorization checks "
                "for each principal."
            ),
        )
    if data_change or category in ("infrastructure", "configuration"):
        dimensions["resources"] = (
            "Additional output or changed capacity settings may increase resource use.",
            "Processing, memory or storage headroom may be exhausted.",
            (
                "Measure the matched-window volume and available headroom before choosing "
                "an operating limit."
            ),
        )
    return [
        RiskFinding(
            dimension=dimension,
            description=description,
            consequence=consequence,
            component=component,
            authority="conditional_advice",
            evidence_refs=refs,
            uncertainty=(
                "Change-specific likelihood and severity have not been measured. Incident "
                "confidence and severity do not determine remediation risk."
            ),
            prerequisite=prerequisite,
        )
        for dimension, (description, consequence, prerequisite) in dimensions.items()
    ]


def validation_plan(
    evidence: list[EvidenceItem],
    impact: ImpactAssessment,
    actionable: bool,
) -> list[ValidationStep]:
    if not actionable:
        return []
    steps = [
        ValidationStep(
            step_id="preconditions",
            phase="pre_change",
            observable="Business eligibility and exact target preimage",
            component=None,
            population="Proposed intervention targets and newly admitted event identities",
            acceptance_condition=(
                "Responsible engineer confirms authoritative eligibility policy, complete "
                "source and recoverable pre-change artifact with a matched event sample."
            ),
            threshold_basis="engineering_suggestion",
            evidence_refs=[],
            failure_condition="Policy, source, event eligibility or recoverability is unresolved.",
            executability="requires_information",
            prerequisites=["Obtain the policy and complete source from the responsible owner."],
        )
    ]
    by_population = {p.population_id: p for p in impact.populations}
    for metric in impact.metrics:
        prior = [m for m in impact.metrics if comparable_baseline(m, metric, impact.populations)]
        baseline = max(prior, key=lambda m: m.window_end or "", default=None)
        current_population = by_population.get(metric.population_id or "")
        if (
            baseline is None
            or current_population is None
            or current_population.classification == "balanced"
        ):
            continue
        steps.append(
            ValidationStep(
                step_id=f"metric-{len(steps)}",
                phase="post_change",
                observable=metric.name,
                component=metric.component,
                population=(
                    f"Current run {metric.population_id}, {metric.window_start} to "
                    f"{metric.window_end}. Comparison run {baseline.population_id}, "
                    f"{baseline.window_start} to {baseline.window_end}."
                ),
                baseline=baseline.value,
                current=metric.value,
                acceptance_condition=(
                    "For a new matched-duration, policy-eligible population, compare "
                    f"{metric.name} against the captured balanced comparison {baseline.value}. "
                    "This target is conditional on equivalent inputs, denominators and "
                    "business eligibility."
                ),
                threshold_basis="observed_comparison",
                evidence_refs=metric.evidence_refs + baseline.evidence_refs,
                failure_condition=(
                    "The matched comparison is missed, the denominator changes, or "
                    "eligibility/quality checks fail."
                ),
                executability="requires_new_observation",
                prerequisites=[
                    "Confirm comparable population and unchanged metric definition.",
                    "Confirm authoritative policy before accepting the comparison as a target.",
                ],
            )
        )
    for population in impact.populations:
        if population.classification == "balanced":
            continue
        steps.append(
            ValidationStep(
                step_id=f"population-{len(steps)}",
                phase="post_change",
                observable="Matched input/output event reconciliation",
                component=population.component,
                population=population.population_id,
                current={
                    "input": population.input_count,
                    "output": population.output_count,
                    "basis": population.input_basis,
                },
                acceptance_condition=(
                    "Account for every eligible input as one unique output or an explicitly"
                    " policy-authorized rejection. Reconcile event identities within the "
                    "same stage and window."
                ),
                threshold_basis="engineering_suggestion",
                evidence_refs=population.evidence_refs,
                failure_condition="Unexplained missing, duplicate or out-of-policy outputs remain.",
                executability="requires_new_observation",
                prerequisites=[
                    "Obtain event-level eligibility and stable deduplication keys.",
                    "Bind missing stage/window information before comparison.",
                ],
            )
        )
    for item in evidence:
        value = fact(item)
        if kind(item) == "quality":
            steps.append(
                ValidationStep(
                    step_id=f"quality-{len(steps)}",
                    phase="regression",
                    observable=f"{value.get('group')} violations",
                    component=value.get("component_id"),
                    population=str(value.get("pipeline_run_id")),
                    current={"violations": value.get("violations"), "total": value.get("total")},
                    acceptance_condition=(
                        "Repeat this quality rule on a matched eligible population, "
                        "including newly admitted records. Confirm the owner-approved "
                        "tolerance. Zero new violations is a suggested safety condition."
                    ),
                    threshold_basis="engineering_suggestion",
                    evidence_refs=[item.ref],
                    failure_condition=(
                        "New violations occur, rule coverage changes or the quality sample "
                        "excludes newly admitted records."
                    ),
                    executability="requires_new_observation",
                    prerequisites=["Confirm rule definition and acceptable tolerance."],
                )
            )
        if kind(item) == "check":
            steps.append(
                ValidationStep(
                    step_id=f"check-{len(steps)}",
                    phase="post_change",
                    observable=f"Captured {value.get('kind')} precondition {value.get('id')}",
                    component=value.get("component"),
                    population=str(value.get("execution_id")),
                    baseline=value.get("expected"),
                    current=value.get("observed"),
                    acceptance_condition=(
                        "Repeat the captured check with identical typed semantics. Expected "
                        f"value is {value.get('expected')!r}. Confirm its requirement remains "
                        "authoritative and execution succeeds without bypassing the check."
                    ),
                    threshold_basis="captured_requirement",
                    evidence_refs=[item.ref],
                    failure_condition=(
                        "Typed observed value differs from the requirement or processing "
                        "still fails."
                    ),
                    executability="requires_new_observation",
                    prerequisites=["Confirm the captured requirement is still valid."],
                )
            )
    steps.append(
        ValidationStep(
            step_id="consumer-safety",
            phase="regression",
            observable="Consumer contract, duplicate keys and event ordering",
            component=None,
            population=(
                "Changed target and captured reachable consumers, with unaffected control windows"
            ),
            acceptance_condition=(
                "Compare schema/type checks, unique event keys, ordering and resource "
                "headroom before/after on matched windows. Include newly admitted records "
                "and an unaffected control. Set explicit tolerances with the owner before "
                "implementation."
            ),
            threshold_basis="engineering_suggestion",
            evidence_refs=sorted(
                {r for reach in impact.potential_change_reach for r in reach.evidence_refs}
            ),
            failure_condition=(
                "Any agreed tolerance is exceeded or a reachable consumer is unobserved."
            ),
            executability="requires_information",
            prerequisites=[
                "Obtain consumer contracts, resource limits and owner-approved tolerances."
            ],
        )
    )
    return steps


def rollback_assessment(
    recommendation: Recommendation,
    evidence: list[EvidenceItem],
    actionable: bool,
    required_actions: list[dict[str, Any]] | None = None,
) -> RollbackAssessment:
    proposal = recommendation.model_proposal
    artifacts = []
    for item in evidence:
        value = fact(item)
        if kind(item) != "change" or value.get("component_id") not in {
            t.identity for t in recommendation.targets
        }:
            continue
        previous = value.get("previous_artifact_id")
        if previous:
            # A manifest describes an artifact. It does not prove recoverable content.
            artifacts.append(
                RollbackArtifact(
                    component=value["component_id"],
                    identity=previous,
                    sha256=value.get("previous_sha256"),
                    evidence_refs=[item.ref],
                    status="referenced_recoverability_unverified",
                )
            )
    # Complete snapshot targets are captured pre-change artifacts, not evidence that a
    # deployable previous revision, backup or data restoration procedure exists.
    for target in recommendation.targets:
        if target.captured_content is not None:
            captured = (
                hashlib.sha256(target.captured_content.encode()).hexdigest()
                == target.source_version
            )
            artifacts.append(
                RollbackArtifact(
                    component=target.identity,
                    identity=target.id,
                    sha256=target.source_version,
                    evidence_refs=target.evidence_refs,
                    status="captured_identified"
                    if captured
                    else "referenced_recoverability_unverified",
                )
            )
    disposition = "not_applicable"
    procedure = []
    if actionable:
        disposition = (
            "captured_identified"
            if artifacts and all(a.status == "captured_identified" for a in artifacts)
            else "referenced_recoverability_unverified"
            if artifacts
            else "conceptual_requires_information"
            if proposal and proposal.rollback
            else "unavailable_or_potentially_irreversible"
        )
        procedure = (
            rollback_plan(required_actions, "review_compliant_preimage")
            if required_actions
            else [
                "If the responsible engineer authorizes restoration, restore only the "
                "reviewed pre-change artifact using their established procedure."
            ]
        )
        procedure.append(
            "Separately reconcile data emitted during the change. Reverting selection "
            "does not remove duplicates or restore lost records."
        )
    return RollbackAssessment(
        disposition=disposition,
        artifacts=artifacts,
        prerequisites=[
            (
                "Confirm the exact pre-change contents are available and compatible with "
                "current consumers."
            ),
            (
                "Identify backup/restoration and reconciliation requirements for any "
                "emitted or changed data."
            ),
            "Have the responsible engineer review a restoration procedure before implementation.",
        ]
        if actionable
        else [],
        procedure=procedure,
        trigger=(
            "Any failed agreed validation, new quality violation or consumer regression "
            "requires engineer review of restoration."
        )
        if actionable
        else "No intervention is supported by this recommendation state.",
        post_rollback_verification=[
            (
                "Confirm restored artifact identity against the captured or independently "
                "recovered preimage."
            ),
            (
                "Re-run matched-window input/output, contract, duplicate and ordering "
                "checks on all affected consumers."
            ),
        ]
        if actionable
        else [],
        residual_risks=[
            (
                "Artifact restoration is untested. Captured identity does not guarantee "
                "safe restoration."
            ),
            (
                "Previously emitted data, duplicates, lost records and downstream side "
                "effects may be irreversible without additional artifacts."
            ),
        ]
        if actionable
        else [],
        model_proposed_procedure=proposal.rollback if proposal else [],
    )


def alternative_assessment(text: str, refs: list[str]) -> AlternativeAssessment:
    normalized = text.lower()
    benefit = "The proposed benefit remains unverified and requires a matched comparison."
    tradeoffs = ["May leave the original cause unresolved or shift inconsistency downstream."]
    prerequisites = [
        "Confirm business policy, consumer contracts and a recoverable pre-change state."
    ]
    if any(word in normalized for word in ("inject", "enrich", "replay", "backfill")):
        benefit = (
            "May supply omitted eligible records without changing upstream selection, "
            "conditional on retained source and correct event reconciliation."
        )
        tradeoffs = [
            "Downstream re-injection can duplicate events, bypass validation and break ordering.",
            "A second data path can create inconsistent history while the upstream cause persists.",
        ]
        prerequisites += [
            "Establish event eligibility, retained source, deduplication keys and idempotency.",
            "Define ordering and reconciliation boundaries for every affected consumer.",
            "Establish restoration prerequisites for the alternative data path.",
        ]
    elif any(word in normalized for word in ("handle missing", "tolerat", "graceful")):
        benefit = "May preserve consumer operation while the observed data gap remains."
        tradeoffs = [
            "Missing records and biased aggregates can persist while symptoms become less visible.",
            "Changed consumer semantics may conflict with authoritative business requirements.",
        ]
        prerequisites += ["Obtain explicit owner agreement on acceptable missing-data behavior."]
    return AlternativeAssessment(
        proposal=text,
        authority="model_proposed",
        disposition="requires_verification",
        potential_benefit=benefit,
        tradeoffs=tradeoffs,
        prerequisites=prerequisites,
        evidence_refs=refs,
    )


def assess(recommendation: Recommendation, context: RecommendationContext) -> Assessment:
    verify_binding(recommendation, context)
    evidence = assessment_evidence(context)
    proposal = recommendation.model_proposal
    actionable = (
        context.outcome == "diagnosed"
        and proposal is not None
        and recommendation.disposition in ("recommend", "advisory")
        and recommendation.host_validation == "grounding_checked"
        and proposal.category not in ("wait", "escalate", "none")
    )
    targets = {t.identity for t in recommendation.targets if t.kind == "component"}
    impact = assess_impact(context, evidence, targets if actionable else set())
    unknowns = []
    findings = []
    for index, residual in enumerate(context.diagnosis.get("residual_anomalies", [])):
        unknowns.append(
            Finding(
                code=f"residual_anomaly_{index}",
                authority="missing_evidence",
                description=f"Unresolved captured anomaly {residual.get('metric_name')}. "
                "Investigate independently and validate its population "
                "before claiming full recovery.",
            )
        )
    for item in evidence:
        value = fact(item)
        if kind(item) == "change" and value.get("sanitized_diff"):
            findings.append(
                Finding(
                    code="captured_change",
                    authority="observed",
                    description=(
                        f"Captured change fragment for {value.get('component_id')}. "
                        f"{value['sanitized_diff']}"
                    ),
                    evidence_refs=[item.ref],
                )
            )
    if proposal:
        for name in ("expected_effects", "risks", "alternatives", "validation", "rollback"):
            for index, statement in enumerate(getattr(proposal, name)):
                findings.append(
                    Finding(
                        code=f"model_{name}_{index}",
                        authority="model_proposed",
                        description=statement,
                        evidence_refs=proposal.evidence_refs,
                    )
                )
        findings.append(
            Finding(
                code="model_rationale",
                authority="model_proposed",
                description=proposal.rationale,
                evidence_refs=proposal.evidence_refs,
            )
        )
        for index, statement in enumerate(proposal.assumptions):
            unknowns.append(
                Finding(
                    code=f"model_assumption_{index}",
                    authority="unverified_assumption",
                    description=statement,
                )
            )
        for index, statement in enumerate(proposal.missing_information):
            unknowns.append(
                Finding(
                    code=f"model_missing_{index}",
                    authority="missing_evidence",
                    description=statement,
                )
            )
    if actionable:
        # No currently supported native evidence contract establishes business
        # eligibility, an available restore procedure or current source deployment.
        unknowns.extend(
            [
                Finding(
                    code="business_policy",
                    authority="missing_evidence",
                    description=(
                        "Authoritative business eligibility for the proposed population is "
                        "unestablished. A count ratio or output minimum does not establish "
                        "which records should be included."
                    ),
                ),
                Finding(
                    code="current_state",
                    authority="missing_evidence",
                    description=(
                        "Captured observations do not establish the current deployed state "
                        "or artifact recoverability."
                    ),
                ),
            ]
        )
        if not recommendation.targets or any(
            t.captured_content is None for t in recommendation.targets
        ):
            unknowns.append(
                Finding(
                    code="complete_source",
                    authority="missing_evidence",
                    description=(
                        "The complete source/query and exact editable source file are "
                        "unavailable for at least one target. A captured diff is not a "
                        "complete query."
                    ),
                )
            )
        findings.extend(
            [
                Finding(
                    code="conditional_recovery",
                    authority="conditional_advice",
                    description=(
                        "Closing the observed count shortfall is a conditional scenario. No"
                        " recovered record count or future completeness is verified."
                    ),
                    evidence_refs=[r for p in impact.populations for r in p.evidence_refs],
                ),
                Finding(
                    code="historical_quality",
                    authority="evidence_supported",
                    description=(
                        "Zero observed quality violations describe only the captured rules "
                        "and populations. They establish neither future quality nor "
                        "coverage of newly admitted records."
                    ),
                    evidence_refs=[e.ref for e in evidence if kind(e) == "quality"],
                ),
            ]
        )
    risks = risk_findings(recommendation, evidence) if actionable else []
    required_actions = (
        [
            action
            for target in recommendation.targets
            for action in corrections(context, target.identity)
        ]
        if actionable
        else []
    )
    rollback = rollback_assessment(recommendation, evidence, actionable, required_actions)
    alternatives = []
    if actionable and proposal:
        alternatives = [
            alternative_assessment(text, proposal.evidence_refs) for text in proposal.alternatives
        ]
        alternatives.append(
            AlternativeAssessment(
                proposal=(
                    "Defer the intervention while obtaining missing policy, source and "
                    "recovery evidence."
                ),
                authority="conditional_advice",
                disposition="conditional_option",
                potential_benefit=(
                    "Avoids changing populations under unresolved eligibility and "
                    "restoration assumptions."
                ),
                tradeoffs=["The observed incident may persist while evidence is obtained."],
                prerequisites=[
                    "Responsible owner decides whether the observed incident permits deferral."
                ],
                evidence_refs=[],
            )
        )
    if context.outcome == "dismissed" and recommendation.disposition == "no_change":
        disposition, reason = (
            "no_remediation_required",
            "The captured host outcome is healthy. No remediation is assessed.",
        )
    elif not actionable:
        disposition, reason = (
            "further_investigation",
            (
                "The source or recommendation is inconclusive, abstained, rejected, "
                "provider-failed or otherwise lacks an eligible intervention."
            ),
        )
    elif any(f.code in ("conflicting_population", "invalid_population") for f in impact.findings):
        disposition, reason = (
            "further_investigation",
            "Conflicting or incomplete population operands prevent reliable assessment.",
        )
    elif (
        not recommendation.targets
        or proposal is None
        or not proposal.evidence_refs
        or not set(proposal.evidence_refs) <= {e.ref for e in context.evidence}
    ):
        disposition, reason = (
            "unsupported_or_unsafe",
            "The intervention lacks a captured target or supported evidence references.",
        )
    elif unknowns or rollback.disposition != "captured_identified":
        disposition, reason = (
            "conditional",
            (
                "Human review requires resolution of the listed policy, source, "
                "current-state and recovery prerequisites."
            ),
        )
    else:
        disposition, reason = (
            "supported_for_human_review",
            (
                "The captured assessment supports engineering review subject to the listed "
                "conditional checks."
            ),
        )
    return Assessment(
        assessment_id=uuid4(),
        recommendation_id=recommendation.recommendation_id,
        recommendation_sha256=digest(recommendation.model_dump(mode="json")),
        created_at=datetime.now(UTC),
        provenance=AssessmentProvenance(
            origin=context.origin,
            investigation_id=context.investigation_id,
            verification_id=context.verification_id,
            verification_sha256=context.verification_sha256,
            source_sha256=context.source_sha256,
            source_version=context.source_version,
            context_sha256=recommendation.provenance["context_sha256"],
            source_policy=context.policy,
            policy_version=POLICY_VERSION,
        ),
        evidence=evidence,
        impact=impact,
        findings=findings,
        risks=risks,
        preconditions_and_unknowns=unknowns,
        validation_plan=validation_plan(evidence, impact, actionable),
        rollback=rollback,
        alternatives=alternatives,
        disposition=disposition,
        disposition_reason=reason,
        limitations=[
            *context.limitations,
            (
                "Assessment uses immutable retained evidence. Current state, business "
                "consequences, monetary impact, SLA, cost and recovery time are "
                "unestablished."
            ),
            (
                "Risk likelihood and severity are unknown. Incident severity and RCA "
                "confidence are separate."
            ),
            (
                "Validation and rollback steps are advisory and unexecuted. Human-review "
                "readiness grants no execution authority."
            ),
            (
                "Model prose is untrusted advice. Conditional scenarios are not verified "
                "future outcomes."
            ),
            (
                "This policy conservatively requires human confirmation of business "
                "eligibility and current state for every proposed intervention."
            ),
        ],
    )
