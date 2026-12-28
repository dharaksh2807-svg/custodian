"""Deterministic engineering packages and human-readable, escaped review exports."""

import html
import re
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from custodian.evidence.ledger import digest
from custodian.remediation.approval_contracts import (
    ApprovalPackage,
    FollowUpQuestion,
    IncidentContext,
    InterventionForReview,
    PackageSource,
    RCASummary,
    ReviewCondition,
)
from custodian.remediation.assessment import verify_binding
from custodian.remediation.assessment_contracts import Assessment, Finding
from custodian.remediation.contracts import Recommendation, RecommendationContext

PACKAGE_POLICY = "engineering-approval-package-1"


def build_package(
    recommendation: Recommendation,
    assessment: Assessment,
    context: RecommendationContext,
    incident: IncidentContext,
    hypotheses: list[dict[str, Any]],
    usage: list[dict[str, Any]],
    capture_sha256: str,
    revision: int,
    previous_package_id: UUID | None,
) -> ApprovalPackage:
    verify_binding(recommendation, context)
    if (
        assessment.recommendation_id != recommendation.recommendation_id
        or assessment.recommendation_sha256 != digest(recommendation.model_dump(mode="json"))
        or assessment.provenance.context_sha256 != recommendation.provenance["context_sha256"]
        or assessment.provenance.investigation_id != context.investigation_id
        or assessment.provenance.verification_sha256 != context.verification_sha256
        or assessment.provenance.origin != context.origin
    ):
        raise ValueError("package_source_binding")
    eligible = (
        context.outcome == "diagnosed"
        and assessment.disposition in ("conditional", "supported_for_human_review")
        and recommendation.disposition in ("recommend", "advisory")
        and recommendation.host_validation == "grounding_checked"
        and recommendation.model_proposal is not None
    )
    summary = [
        Finding(
            code="selected_rca",
            authority="evidence_supported",
            description=f"Selected host verification outcome is {context.outcome}.",
            evidence_refs=[e.ref for e in context.evidence],
        )
    ]
    for population in assessment.impact.populations:
        summary.append(
            Finding(
                code=f"population:{population.population_id}",
                authority="host_calculation",
                description=(
                    f"Population {population.population_id} has {population.input_count} "
                    f"{population.input_basis} inputs and {population.output_count} "
                    f"{population.output_basis} outputs, with shortfall {population.shortfall}. "
                    "This population remains separate from all other windows and stages."
                ),
                evidence_refs=population.evidence_refs,
            )
        )
    summary.extend(assessment.impact.findings)
    summary.extend(
        f
        for f in assessment.findings
        if f.code in ("captured_change", "conditional_recovery", "historical_quality")
    )
    conditions = [
        ReviewCondition(
            condition_id="boundary:not_applied",
            description="Endorsement records a review decision. Every package and decision stays "
            "not_applied.",
            evidence_refs=[],
        )
    ]
    if eligible:
        conditions += [
            ReviewCondition(
                condition_id=f"prerequisite:{finding.code}",
                description=finding.description,
                evidence_refs=finding.evidence_refs,
            )
            for finding in assessment.preconditions_and_unknowns
        ]
        conditions += [
            ReviewCondition(
                condition_id=f"risk:{risk.dimension}",
                description=f"{risk.description} Required review. {risk.prerequisite}",
                evidence_refs=risk.evidence_refs,
            )
            for risk in assessment.risks
        ]
        conditions += [
            ReviewCondition(
                condition_id=f"validation:{step.step_id}",
                description=f"Future validation is unexecuted. {step.acceptance_condition}",
                evidence_refs=step.evidence_refs,
            )
            for step in assessment.validation_plan
        ]
        conditions.append(
            ReviewCondition(
                condition_id="rollback:recoverability",
                description=(
                    f"Rollback classification is {assessment.rollback.disposition}. "
                    "Confirm available contents, restoration prerequisites and residual data risks."
                ),
                evidence_refs=sorted(
                    {r for a in assessment.rollback.artifacts for r in a.evidence_refs}
                ),
            )
        )
        if assessment.disposition == "conditional":
            conditions.append(
                ReviewCondition(
                    condition_id="readiness:conditional",
                    description="Conditional engineering readiness persists after endorsement. "
                    "Acknowledgment leaves evidence and safety prerequisites unresolved.",
                    evidence_refs=[],
                )
            )
    questions = [
        FollowUpQuestion(
            question_id=f"unknown:{finding.code}",
            question=finding.description,
            required_evidence=(
                "Obtain the missing artifact or authoritative requirement from its responsible "
                "owner and bind it to a new assessed revision."
            ),
            evidence_refs=finding.evidence_refs,
        )
        for finding in assessment.preconditions_and_unknowns
    ]
    if assessment.rollback.disposition not in ("captured_identified", "not_applicable"):
        questions.append(
            FollowUpQuestion(
                question_id="rollback:recoverability",
                question="Which exact rollback contents are recoverable, and which emitted data "
                "requires reconciliation?",
                required_evidence=(
                    "Identified pre-change contents, verified availability, restoration "
                    "prerequisites and a reviewed recovery procedure."
                ),
                evidence_refs=sorted(
                    {r for a in assessment.rollback.artifacts for r in a.evidence_refs}
                ),
            )
        )
    questions += [
        FollowUpQuestion(
            question_id=f"rca:missing:{index}",
            question=missing,
            required_evidence=(
                "Collect the requested source-bound diagnostic evidence for a new verification."
            ),
            evidence_refs=[],
        )
        for index, missing in enumerate(context.diagnosis.get("missing_evidence", []))
    ]
    diagnosis = context.diagnosis
    return ApprovalPackage(
        package_id=uuid4(),
        revision=revision,
        supersedes_package_id=previous_package_id,
        created_at=datetime.now(UTC),
        source=PackageSource(
            **assessment.provenance.model_dump(exclude={"policy_version"}),
            policy_version=PACKAGE_POLICY,
            recommendation_id=recommendation.recommendation_id,
            recommendation_sha256=assessment.recommendation_sha256,
            assessment_id=assessment.assessment_id,
            assessment_sha256=digest(assessment.model_dump(mode="json")),
            assessment_policy_version=assessment.provenance.policy_version,
            capture_sha256=capture_sha256,
            attribution_sha256=digest(usage),
        ),
        incident=incident,
        rca=RCASummary(
            root_cause=diagnosis.get("root_cause"),
            additional_root_causes=diagnosis.get("additional_root_causes", []),
            residual_anomalies=diagnosis.get("residual_anomalies", []),
            diagnosis_scope=diagnosis.get("diagnosis_scope", "trigger_only"),
            confidence=diagnosis.get("confidence", {}),
            causal_chain=diagnosis.get("causal_chain", []),
            competing_hypotheses=hypotheses,
            evidence_refs=[e.ref for e in context.evidence],
            limitations=context.limitations,
        ),
        engineering_readiness=assessment.disposition,
        decision_summary=assessment.disposition_reason,
        reasoning_summary=summary,
        intervention=InterventionForReview(
            proposal=recommendation.model_proposal, targets=recommendation.targets
        )
        if eligible
        else None,
        impact=assessment.impact,
        risks=assessment.risks,
        prerequisites=assessment.preconditions_and_unknowns,
        validation_plan=assessment.validation_plan,
        rollback=assessment.rollback,
        alternatives=assessment.alternatives,
        conditions=conditions,
        follow_up_questions=questions,
        evidence=assessment.evidence,
        provider_attribution=usage,
        limitations=[
            *assessment.limitations,
            "Package generation uses retained evidence and zero external AI operations.",
            "Actor identity reflects the authenticated shared capability or session. "
            "Individual engineer identity requires an individually authenticated identity "
            "provider.",
            "Reasoning summaries are concise evidence/proposal attributions. Model "
            "rationale and predictions retain their original uncertainty.",
            "Currentness and decision history are separate read-time projections over "
            "immutable package contents.",
        ],
    )


def text(value: Any) -> str:
    """Escape untrusted text for Markdown structure and active HTML."""
    normalized = " ".join(str(value).split())
    return re.sub(r"([\\`*_{}\[\]()#+!|])", r"\\\1", html.escape(normalized, quote=False))


def code(value: str) -> str:
    """Preserve exact reference spelling inside an inert CommonMark code span."""
    fence = "`" * (max((len(run) for run in re.findall(r"`+", value)), default=0) + 1)
    return f"{fence} {value} {fence}"


def readable(export: dict[str, Any]) -> str:
    package = ApprovalPackage.model_validate(export["package"])
    review, history = export["review"], export["decisions"]
    signal_summary = {k: v for k, v in package.incident.signal.items() if k != "basis"}
    lines = [
        "# CUSTODIAN engineering approval package",
        "",
        f"Package `{package.package_id}` · revision {package.revision}",
        f"Package SHA-256 `{export['package_sha256']}`",
        "",
        f"Engineering readiness **{text(package.engineering_readiness)}**",
        f"Effective review **{text(review['effective_review_status'])}**",
        f"Current package **{review['is_current']}** · status **not_applied**",
        "",
        text(package.decision_summary),
        "",
        "## Incident and selected RCA",
        "",
        text(package.incident.title),
        f"Selected outcome {text(package.incident.selected_outcome)}. Original "
        f"investigation state {text(package.incident.original_investigation_state)}.",
        f"Components {text(', '.join(package.incident.components))}",
        f"Abnormal signal {text(signal_summary)}",
        f"Selected RCA {text(package.rca.root_cause)}",
        f"Additional supported causes {text(package.rca.additional_root_causes)}",
        f"Diagnosis scope {text(package.rca.diagnosis_scope)}",
        f"Unresolved anomalies {text(package.rca.residual_anomalies)}",
        f"Confidence score {text(package.rca.confidence.get('score'))}, "
        f"kind {text(package.rca.confidence.get('kind'))}, "
        f"band {text(package.rca.confidence.get('band'))}.",
        text(package.rca.confidence.get("explanation", "Calibration remains unestablished.")),
        "",
        "## Evidence-grounded summary",
        "",
    ]
    lines.extend(
        f"- **{text(f.authority)}** {text(f.description)} Evidence "
        f"{text(', '.join(f.evidence_refs))}"
        for f in package.reasoning_summary
    )
    lines += [
        "",
        "## Observed populations",
        "",
        "| Population | Component | Input basis | Inputs | Output basis | Outputs | "
        "Shortfall | Output/input |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for p in package.impact.populations:
        ratio = f"{p.output_input_ratio:.2%}" if p.output_input_ratio is not None else "unknown"
        lines.append(
            f"| {text(p.population_id)} | {text(p.component)} | {p.input_basis} | "
            f"{p.input_count} | {p.output_basis} | {p.output_count} | {p.shortfall} | "
            f"{ratio} |"
        )
    for comparison in package.impact.metric_deviations:
        if comparison.percentage_points is not None:
            comparison_values = (
                f"current {comparison.current:.2%}, baseline {comparison.baseline:.2%}, "
                f"deviation {comparison.percentage_points:.2f} percentage points"
            )
        else:
            comparison_values = (
                f"current {comparison.current}, baseline {comparison.baseline}, "
                f"deviation {comparison.delta}"
            )
        lines.append(
            f"Observed {text(comparison.name)} at {text(comparison.component)}. "
            f"{comparison_values}. "
            f"Current population {text(comparison.current_population)}, comparison "
            f"{text(comparison.baseline_population)}."
        )
    lines += [
        "",
        "Populations remain separate. Count gaps leave event eligibility and "
        "recoverability unresolved.",
        "",
        "## Conditional improvement and change reach",
        "",
    ]
    for prediction in package.impact.conditional_predictions:
        lines.append(
            f"- Population {text(prediction.population_id)}. Conditional additional outputs "
            f"{prediction.value}. Assumptions {text(' '.join(prediction.assumptions))}"
        )
    for reach in package.impact.potential_change_reach:
        lines.append(
            f"- Potential reach at {text(reach.at)}. {text(' → '.join(reach.path))}. "
            f"Evidence {text(', '.join(reach.evidence_refs))}"
        )
    lines += ["", "## Proposed intervention", ""]
    if package.intervention:
        proposal = package.intervention.proposal
        lines += [
            f"**Model-proposed advice** {text(proposal.intervention)}",
            "",
            f"Model rationale {text(proposal.rationale)}",
            "",
        ]
        lines.extend(
            f"- Target {text(t.identity)} · captured version {text(t.source_version)}"
            for t in package.intervention.targets
        )
    else:
        lines.append("The assessed outcome requires review without a remediation proposal.")
    lines += ["", "## Risks and prerequisites", ""]
    for risk in package.risks:
        lines.append(
            f"- **{text(risk.dimension)}** {text(risk.description)} Consequence "
            f"{text(risk.consequence)} Prerequisite {text(risk.prerequisite)} Severity "
            f"{risk.severity}. Likelihood {risk.likelihood}."
        )
    lines.extend(f"- **{text(f.authority)}** {text(f.description)}" for f in package.prerequisites)
    lines += ["", "## Validation plan", ""]
    for step in package.validation_plan:
        lines += [
            f"### {text(step.step_id)} · {step.phase}",
            "",
            f"Observable {text(step.observable)}. Population {text(step.population)}.",
            f"Baseline {text(step.baseline)}. Current {text(step.current)}.",
            f"Acceptance {text(step.acceptance_condition)}",
            f"Threshold basis {step.threshold_basis}. Executability {step.executability}. "
            f"Result {step.result}.",
            f"Failure {text(step.failure_condition)}",
            f"Prerequisites {text(' '.join(step.prerequisites))}",
            f"Evidence {text(', '.join(step.evidence_refs))}",
            "",
        ]
    lines += [
        "## Rollback assessment",
        "",
        f"Classification **{package.rollback.disposition}**",
        "",
    ]
    for artifact in package.rollback.artifacts:
        lines.append(
            f"- Artifact {text(artifact.identity)}. Digest {text(artifact.sha256)}. "
            f"Availability {artifact.status}."
        )
    for label, values in (
        ("Prerequisite", package.rollback.prerequisites),
        ("Conditional procedure", package.rollback.procedure),
        ("Verification", package.rollback.post_rollback_verification),
        ("Residual risk", package.rollback.residual_risks),
    ):
        lines.extend(f"- {label} {text(value)}" for value in values)
    lines += ["", f"Rollback trigger {text(package.rollback.trigger)}", "", "## Alternatives", ""]
    for alternative in package.alternatives:
        lines += [
            f"- **{text(alternative.authority)}** {text(alternative.proposal)}",
            f"  - Conditional benefit {text(alternative.potential_benefit)}",
            f"  - Trade-offs {text(' '.join(alternative.tradeoffs))}",
            f"  - Prerequisites {text(' '.join(alternative.prerequisites))}",
        ]
    lines += ["", "## Review conditions and unresolved questions", ""]
    lines.extend(
        f"- {code(c.condition_id)} {text(c.description)} Acknowledgment means understood, "
        f"with resolution still pending."
        for c in package.conditions
    )
    lines.extend(
        f"- {code(q.question_id)} {text(q.question)} Required evidence {text(q.required_evidence)}"
        for q in package.follow_up_questions
    )
    lines += ["", "## Competing hypotheses and limitations", ""]
    lines.extend(f"- Selected causal step {text(step)}" for step in package.rca.causal_chain)
    lines.extend(
        f"- Historical/model-proposed hypothesis {text(hypothesis)}"
        for hypothesis in package.rca.competing_hypotheses
    )
    lines.extend(f"- {text(limitation)}" for limitation in package.limitations)
    lines += ["", "## Source identities and evidence", ""]
    for key, value in package.source.model_dump(mode="json").items():
        lines.append(f"- {text(key)} {text(value)}")
    lines.extend(
        f"- Evidence {code(e.ref)} · {e.origin} · captures "
        f"{text(', '.join(e.evidence_ids))} · SHA-256 `{digest(e.model_dump(mode='json'))}`"
        for e in package.evidence
    )
    lines += [
        "",
        "## Actual provider attribution",
        "",
        "| Stage | Provider/model | Mode | Operation | Status | Total tokens | "
        "Cost USD/source | Request |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for operation in package.provider_attribution:
        cells = [
            operation.get("stage"),
            f"{operation.get('provider_id')}/{operation.get('model_id')}",
            operation.get("provider_mode"),
            operation.get("operation"),
            operation.get("status"),
            operation.get("total_tokens"),
            f"{operation.get('estimated_cost_usd')}/{operation.get('cost_source')}",
            operation.get("request_id"),
        ]
        lines.append("| " + " | ".join(text(cell) for cell in cells) + " |")
    lines += ["", "## Append-only decision history", ""]
    for decision in history:
        actor = decision["actor"]
        lines += [
            f"### Decision {decision['sequence']} · {text(decision['decision'])}",
            "",
            f"Record `{decision['decision_id']}` · package digest `{decision['package_sha256']}`",
            f"Actor {text(actor['kind'])} {text(actor['subject'])} · "
            f"{text(actor['qualification'])}. Individual engineer identity "
            f"{actor['individually_authenticated_engineer']}.",
            f"Server time {text(decision['decided_at'])}. Endorsement "
            f"{text(decision['endorsement'])}. Status not_applied.",
            f"Rationale {text(decision['rationale'])}",
            f"Prior decision {text(decision['previous_decision_id'])}. Reconsideration "
            f"{text(decision['reconsideration_reason'])}.",
            f"Acknowledged conditions {text(', '.join(decision['acknowledged_condition_ids']))}",
            "",
        ]
        if decision["follow_up"]:
            lines.append("Follow-up handoff requires manual investigation. Provider operations 0.")
            lines.extend(
                f"- {text(q['question'])} Required evidence {text(q['required_evidence'])}"
                for q in decision["follow_up"]["questions"]
            )
    lines += ["", f"Currentness limitations {text(', '.join(review['stale_reasons']))}", ""]
    return "\n".join(line.rstrip() for line in lines)
