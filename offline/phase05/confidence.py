"""Blueprint H2 arithmetic over trusted, independently qualified host assessments.

This isolated component has no claim-verification or report authority. Callers must
establish every indicator from canonical evidence before constructing Assessment.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, fields
from enum import StrEnum


class SourceGroup(StrEnum):
    UPSTREAM = "upstream"
    RUN_QUALITY = "run_quality"
    CHANGES = "changes"
    DOWNSTREAM = "downstream"
    DEPENDENCY = "dependency"


class RequiredCategory(StrEnum):
    MECHANISM = "mechanism"
    TIME = "time"
    DEPENDENCY = "dependency"
    AFFECTED_OUTPUT = "affected_output"


@dataclass(frozen=True)
class ScoringPolicy:
    version: str = "confidence-h2-v1"
    mechanism_weight: int = 30
    temporal_weight: int = 20
    dependency_weight: int = 15
    corroboration_weight: int = 20
    alternative_weight: int = 15
    contradiction_penalty: int = 25
    missing_penalty: int = 15
    mechanism_cap: int = 49
    incomplete_cap: int = 69
    threshold: int = 70
    margin: int = 15
    high_band: int = 80
    medium_band: int = 60

    def __post_init__(self) -> None:
        if not isinstance(self.version, str) or not re.fullmatch(r"[a-z0-9-]{1,64}", self.version):
            raise ValueError("invalid_policy_version")
        parameters = [field for field in fields(self) if field.name != "version"]
        values = [getattr(self, field.name) for field in parameters]
        if any(type(value) is not int or not 0 <= value <= 100 for value in values):
            raise ValueError("invalid_policy_parameter")
        weights = (
            self.mechanism_weight,
            self.temporal_weight,
            self.dependency_weight,
            self.corroboration_weight,
            self.alternative_weight,
        )
        if sum(weights) != 100:
            raise ValueError("policy_weights_must_sum_to_100")
        if (
            self.mechanism_cap > 49
            or self.incomplete_cap > 69
            or self.threshold < 70
            or self.margin < 15
            or self.contradiction_penalty < 25
            or self.missing_penalty < 15
            or self.high_band < 80
            or not 60 <= self.medium_band < self.high_band
        ):
            raise ValueError("policy_weakens_blueprint_gates")
        changed = any(getattr(self, field.name) != field.default for field in parameters)
        if self.version == "confidence-h2-v1" and changed:
            raise ValueError("changed_policy_requires_new_version")

    @property
    def sha256(self) -> str:
        serialized = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(serialized.encode()).hexdigest()


DEFAULT_POLICY = ScoringPolicy()


@dataclass(frozen=True)
class Assessment:
    key: str
    mechanism: bool = False
    temporal: bool = False
    dependency: bool = False
    affected_output: bool = False
    symptom: bool = False
    essential_claims_verified: bool = False
    negative_control_checked: bool = False
    alternative_checked: bool = False
    source_groups: frozenset[SourceGroup] = frozenset()
    missing_coverage: frozenset[RequiredCategory] = frozenset()
    contradictions: frozenset[str] = frozenset()
    critical_integrity_failure: bool = False
    decisive_contradiction: bool = False
    invalid_necessary_edge: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.key, str) or not re.fullmatch(r"[a-z0-9_]{1,24}", self.key):
            raise ValueError("invalid_candidate_key")
        flag_names = (
            "mechanism",
            "temporal",
            "dependency",
            "affected_output",
            "symptom",
            "essential_claims_verified",
            "negative_control_checked",
            "alternative_checked",
            "critical_integrity_failure",
            "decisive_contradiction",
            "invalid_necessary_edge",
        )
        if any(type(getattr(self, name)) is not bool for name in flag_names):
            raise ValueError("assessment_flags_must_be_boolean")
        if not isinstance(self.source_groups, frozenset) or any(
            type(group) is not SourceGroup for group in self.source_groups
        ):
            raise ValueError("invalid_source_groups")
        if not isinstance(self.missing_coverage, frozenset) or any(
            type(category) is not RequiredCategory for category in self.missing_coverage
        ):
            raise ValueError("invalid_missing_categories")
        if (
            not isinstance(self.contradictions, frozenset)
            or len(self.contradictions) > 24
            or any(
                not isinstance(key, str) or not re.fullmatch(r"[a-z0-9_./:-]{1,120}", key)
                for key in self.contradictions
            )
        ):
            raise ValueError("invalid_contradiction_keys")


@dataclass(frozen=True)
class AppliedCap:
    reason: str
    maximum: int


@dataclass(frozen=True)
class CandidateScore:
    key: str
    raw: int
    score: int
    band: str
    eligible: bool
    disqualified: bool
    contributions: tuple[tuple[str, int], ...]
    missing: tuple[RequiredCategory, ...]
    caps: tuple[AppliedCap, ...]
    blocking_gates: tuple[str, ...]
    policy_version: str
    policy_sha256: str


@dataclass(frozen=True)
class Selection:
    selected_key: str | None
    reason: str
    candidates: tuple[CandidateScore, ...]


def score_candidate(
    assessment: Assessment, policy: ScoringPolicy = DEFAULT_POLICY
) -> CandidateScore:
    required = {
        RequiredCategory.MECHANISM: assessment.mechanism,
        RequiredCategory.TIME: assessment.temporal,
        RequiredCategory.DEPENDENCY: assessment.dependency,
        RequiredCategory.AFFECTED_OUTPUT: assessment.affected_output,
    }
    missing = tuple(
        sorted(assessment.missing_coverage | {k for k, present in required.items() if not present})
    )
    groups = len(assessment.source_groups)
    # Half-units keep configurable odd corroboration weights deterministic.
    corroboration = policy.corroboration_weight * min(2, max(0, groups - 1)) // 2
    contributions = (
        ("M", policy.mechanism_weight * assessment.mechanism),
        ("T", policy.temporal_weight * assessment.temporal),
        ("D", policy.dependency_weight * assessment.dependency),
        ("S", corroboration),
        ("A", policy.alternative_weight * assessment.alternative_checked),
        ("C", -policy.contradiction_penalty * min(2, len(assessment.contradictions))),
        ("U", -policy.missing_penalty * min(2, len(missing))),
    )
    raw = sum(value for _, value in contributions)
    gates = {f"{category.value}_missing" for category in missing}
    caps: list[AppliedCap] = []
    lower_cap_conditions = (
        (not assessment.mechanism, "mechanism_missing"),
        (groups < 2, "insufficient_independent_sources"),
        (assessment.invalid_necessary_edge, "invalid_necessary_edge"),
        (not assessment.essential_claims_verified, "essential_claim_unverified"),
        (not assessment.symptom, "symptom_missing"),
    )
    incomplete_conditions = (
        (bool(missing), "incomplete_coverage"),
        (not assessment.alternative_checked, "alternative_unchecked"),
        (not assessment.negative_control_checked, "negative_control_missing"),
        (bool(assessment.contradictions), "material_contradiction"),
    )
    disqualifying_conditions = (
        (assessment.critical_integrity_failure, "critical_integrity_failure"),
        (assessment.decisive_contradiction, "decisive_contradiction"),
    )
    for conditions, maximum in (
        (lower_cap_conditions, policy.mechanism_cap),
        (incomplete_conditions, policy.incomplete_cap),
        (disqualifying_conditions, 0),
    ):
        for applies, reason in conditions:
            if applies:
                gates.add(reason)
                caps.append(AppliedCap(reason, maximum))
    score = max(0, min(raw, 100, *(cap.maximum for cap in caps)))
    if score < policy.threshold:
        gates.add("below_threshold")
    band = "low"
    if score >= policy.high_band:
        band = "high"
    elif score >= policy.medium_band:
        band = "medium"
    return CandidateScore(
        key=assessment.key,
        raw=raw,
        score=score,
        band=band,
        eligible=not gates,
        disqualified=any(applies for applies, _ in disqualifying_conditions),
        contributions=contributions,
        missing=missing,
        caps=tuple(caps),
        blocking_gates=tuple(sorted(gates)),
        policy_version=policy.version,
        policy_sha256=policy.sha256,
    )


def select_candidate(
    assessments: tuple[Assessment, ...], policy: ScoringPolicy = DEFAULT_POLICY
) -> Selection:
    if len(assessments) > 3 or len({item.key for item in assessments}) != len(assessments):
        raise ValueError("invalid_candidate_roster")
    candidates = tuple(
        sorted(
            (score_candidate(item, policy) for item in assessments),
            key=lambda item: (-item.score, item.key),
        )
    )
    if any(item.critical_integrity_failure for item in assessments):
        return Selection(None, "critical_integrity_failure", candidates)
    eligible = [item for item in candidates if item.eligible]
    if not eligible:
        return Selection(None, "no_eligible_candidate", candidates)
    top = eligible[0]
    rivals = [item.score for item in candidates if item.key != top.key and not item.disqualified]
    if rivals and top.score - max(rivals) < policy.margin:
        return Selection(None, "ambiguous_candidates", candidates)
    return Selection(top.key, "supported_candidate", candidates)
