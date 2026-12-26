"""Predicate-bound intervention direction over immutable required/actual operands."""

import re
from typing import Any

from custodian.agent.imported_facts import evaluate
from custodian.agent.tools import canonical
from custodian.remediation.contracts import RecommendationContext, RecommendationDraft

VERSION = "preserve-required-operands-v3"
ALTERNATIVES = {
    "review_compliant_release": "Review an independently verified compliant producer release "
    "against every unchanged authoritative requirement. Availability and recoverability "
    "remain unverified. Human review is required before any change.",
    "review_minimal_edit": "Review the full producer source for a minimal edit that satisfies "
    "every unchanged authoritative requirement and preserves unrelated guards. "
    "No specific replacement code is established by this proposal.",
    "defer_for_evidence": "Defer the intervention and request the missing source or recovery "
    "evidence. Preserve all authoritative requirements and current human approval controls.",
}


def corrections(context: RecommendationContext, component: str) -> list[dict[str, Any]]:
    evidence = {item.ref: item.value.get("data", item.value) for item in context.evidence}
    result = []
    for comparison in context.diagnosis.get("mechanism_comparisons", []):
        if comparison.get("component") != component or comparison.get("satisfied") is not False:
            continue
        if comparison.get("state") != "verified":
            raise ValueError("semantic_unverified_requirement")
        required, actual = comparison["required"], comparison["actual"]
        for operand, role in ((required, "required"), (actual, "actual")):
            fact = evidence.get(operand["ref"], {})
            if (
                fact.get("role") != role
                or type(fact.get("value")) is not type(operand["value"])
                or fact.get("value") != operand["value"]
                or fact.get("attribute") != comparison["attribute"]
            ):
                raise ValueError("semantic_operand_binding")
        predicate = comparison["predicate"]
        if evaluate(required["value"], actual["value"], predicate):
            raise ValueError("semantic_nonviolating_operand")
        actions = {
            "equal": "Set the actual producer value to the required value",
            "at_most": "Reduce actual producer usage to at most the required ceiling",
            "at_least": "Increase the actual producer value to at least the required minimum",
            "subset": "Add only the missing required members to the actual producer set",
            "type_is": "Correct the actual producer value to the required type",
        }
        action = actions[predicate]
        desired = required["value"]
        if predicate == "subset":
            desired = list(dict.fromkeys([*actual["value"], *required["value"]]))
        if predicate != "type_is" and not evaluate(required["value"], desired, predicate):
            raise ValueError("semantic_invalid_correction")
        result.append(
            dict(
                predicate=predicate,
                attribute=comparison["attribute"],
                required=required,
                actual=actual,
                proposed_actual=desired,
                instruction=f"{action} for {comparison['attribute']} at {component}. "
                f"Predicate {predicate}, authoritative requirement {canonical(required['value'])}, "
                f"observed violating value {canonical(actual['value'])}. "
                f"The proposed actual {'type' if predicate == 'type_is' else 'value'} is "
                f"{canonical(desired)}. Preserve the authoritative requirement "
                "and unrelated guards. "
                "Review the current full source before implementation. "
                "This proposal is not_applied.",
            )
        )
    return result


def intervention(actions: list[dict[str, Any]]) -> str:
    return " ".join(action["instruction"] for action in actions)


def rollback_plan(actions: list[dict[str, Any]], strategy: str) -> list[str]:
    if strategy not in {"review_compliant_preimage", "stop_and_escalate"}:
        raise ValueError("semantic_rollback_unverified")
    if not actions:
        return [
            "No intervention was selected. Preserve authoritative requirements and "
            "request the missing evidence before reviewing any change or recovery plan."
        ]
    constraints = ". ".join(
        f"{action['attribute']} must satisfy {action['predicate']} against the unchanged "
        f"requirement {canonical(action['required']['value'])}"
        for action in actions
    )
    return [
        "A rollback must preserve the authoritative contract. " + constraints + ".",
        "Use only an independently verified compliant preimage after human review. "
        "Its availability and recoverability are unverified. If unavailable, stop and "
        "request a recovery plan. Never restore a captured violating state. No change is applied.",
    ]


def secondary_plans(actions: list[dict[str, Any]], draft: RecommendationDraft) -> None:
    if any(text not in ALTERNATIVES.values() for text in draft.alternatives):
        raise ValueError("semantic_alternative_unverified")
    mutation = re.compile(
        r"\b(?:relax|weaken|adjust|modify|change|replace|raise|increase|lower|reduce|remove|drop)\s+"
        r"(?:(?:the|an?|configured|authoritative|captured|existing|current|safety)\s+){0,4}"
        r"(?:required\b|requirements?\b|contract\b|ceiling\b|minimum\b|maximum\b)",
        re.I,
    )
    negation = re.compile(r"\b(?:do not|must not|should not|never|cannot)\s*$", re.I)
    for text in [*draft.alternatives, *draft.rollback]:
        if any(not negation.search(text[: match.start()]) for match in mutation.finditer(text)):
            raise ValueError("semantic_requirement_change_unauthorized")
    for text in draft.rollback:
        restorations = list(
            re.finditer(r"\b(?:restore|revert|reset|return|roll\s*back)\b", text, re.I)
        )
        active = any(not negation.search(text[: match.start()]) for match in restorations)
        original = re.search(r"\b(?:original|previous|prior|old)\b", text, re.I)
        violating = any(
            re.search(
                r"(?<!\w)" + re.escape(str(action["actual"]["value"])) + r"(?!\w)", text, re.I
            )
            for action in actions
        )
        if active and (original or violating):
            raise ValueError("semantic_rollback_violates_requirement")


def validate(context: RecommendationContext, draft: RecommendationDraft) -> None:
    if draft.disposition not in ("recommend", "advisory"):
        return
    targets = {target.id: target for target in context.targets}
    actions = [
        action
        for identity in draft.target_ids
        for action in corrections(context, targets[identity].identity)
    ]
    if not actions:
        return
    if draft.patch is not None:
        raise ValueError("semantic_patch_unverified")
    secondary_plans(actions, draft)
    if draft.intervention == intervention(actions):
        return
    # Legacy callers can still express a requirement-preserving generic restoration.
    # Fresh live packets select typed actions instead of generating intervention prose.
    generic = re.fullmatch(
        r"Restore the required value established by the captured contract\.?",
        draft.intervention,
        re.IGNORECASE,
    )
    if not generic:
        raise ValueError("semantic_intervention_unverified")
