"""Versioned host reports bound to canonical evidence and a complete policy snapshot."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast
from uuid import NAMESPACE_URL, UUID, uuid5

from custodian.agent.contracts import Draft
from custodian.agent.tools import MAX_BYTES, canonical
from custodian.api.schemas import DiagnosisReport
from custodian.evidence.causal import EXCLUSION, MECHANISMS, assess_draft, directed_path
from custodian.evidence.confidence import DEFAULT_POLICY, ScoringPolicy
from custodian.evidence.ledger import MAX_CALLS, MAX_SNAPSHOT_BYTES, EvidenceSnapshot, digest


class VerificationExpired(ValueError):
    pass


def json_value(value: Any) -> Any:
    if isinstance(value, (frozenset, set)):
        return sorted(json_value(item) for item in value)
    if isinstance(value, (tuple, list)):
        return [json_value(item) for item in value]
    if isinstance(value, dict):
        return {key: json_value(item) for key, item in value.items()}
    return value


def verification_policy() -> dict[str, Any]:
    configuration = dict(
        version="evidence-verifier-v1",
        integrity="canonical-v1",
        security_sha256=hashlib.sha256(
            (Path(__file__).parents[1] / "security.py").read_bytes()
        ).hexdigest(),
        redaction_sha256=hashlib.sha256(
            (Path(__file__).parents[1] / "logging_utils.py").read_bytes()
        ).hexdigest(),
        predicates="typed-v2",
        mechanisms=MECHANISMS,
        exclusion_pattern=EXCLUSION.pattern,
        maximum_hops=3,
        maximum_calls=MAX_CALLS,
        maximum_snapshot_bytes=MAX_SNAPSHOT_BYTES,
        maximum_capture_bytes=MAX_BYTES,
        scoring=asdict(DEFAULT_POLICY),
        scoring_sha256=DEFAULT_POLICY.sha256,
        required="mechanism,time,directed_path,effect,symptom,essential_claims,negative_controls,rival",
        historical_ambiguity="unverified",
        partial_absence="unverified",
        confidence_kind="uncalibrated_heuristic",
        concurrent_policy="separate-measured-effects-v1",
        concurrent_limit=1,
        signal_arithmetic="detector_json_with_postgres_numeric_projection",
        implementation_sha256={
            name: hashlib.sha256((Path(__file__).parent / f"{name}.py").read_bytes()).hexdigest()
            for name in (
                "ledger",
                "validator",
                "causal",
                "confidence",
                "report",
                "contracts",
                "mapping",
                "concurrent",
            )
        },
        input_contracts_sha256={
            name: hashlib.sha256(
                (Path(__file__).parents[1] / "agent" / f"{name}.py").read_bytes()
            ).hexdigest()
            for name in ("contracts", "tool_contracts", "tools", "tool_queries")
        },
    )
    return cast(
        dict[str, Any],
        json.loads(canonical(dict(configuration=configuration, sha256=digest(configuration)))),
    )


@dataclass(frozen=True)
class VerificationResult:
    serialized: str

    @property
    def data(self) -> dict[str, Any]:
        return cast(dict[str, Any], json.loads(self.serialized))

    @property
    def report(self) -> DiagnosisReport:
        return DiagnosisReport.model_validate(self.data["report"])


def claim_id(snapshot: EvidenceSnapshot, candidate: str, index: int) -> UUID:
    refs = (snapshot.data.get("draft") or {}).get("claim_refs", [])
    matching = [row for row in refs if row.get("candidate_key") == candidate]
    if len(matching) > index:
        return UUID(matching[index]["claim_id"])
    return uuid5(NAMESPACE_URL, f"{snapshot.scope.investigation_id}/{candidate}/{index}")


def verify_draft(
    draft: Draft,
    snapshot: EvidenceSnapshot,
    policy: ScoringPolicy = DEFAULT_POLICY,
    *,
    deadline_at: datetime | None = None,
    cancelled: Callable[[], bool] | None = None,
    verified_at: datetime | None = None,
    retrospective: bool = False,
) -> VerificationResult:
    # Monotonic deadline prevents wall-clock adjustments extending this work.
    remaining = (deadline_at - datetime.now(UTC)).total_seconds() if deadline_at else 3.0
    deadline = time.monotonic() + min(3.0, remaining)

    def check() -> None:
        if time.monotonic() >= deadline or (cancelled is not None and cancelled()):
            raise VerificationExpired("verification_deadline_or_cancelled")

    check()
    data = snapshot.data
    if data["job"]["investigation_id"] != snapshot.scope.investigation_id:
        raise ValueError("snapshot_identity")
    original = (data.get("draft") or {}).get("draft")
    if original is None or Draft.model_validate(original).model_dump(
        mode="json"
    ) != draft.model_dump(mode="json"):
        raise ValueError("draft_identity")
    configuration = verification_policy()
    stored = data["job"].get("context", {}).get("verification_policy")
    if stored is not None and stored != configuration and not retrospective:
        raise ValueError("verification_policy_changed")
    if policy != DEFAULT_POLICY:
        raise ValueError("unregistered_verification_policy")
    evaluation = assess_draft(draft, snapshot, policy, check)
    check()
    selection = evaluation.selection
    selections = (selection, *evaluation.additional_selections)
    selected_keys = [s.selected_key for s in selections if s.selected_key is not None]
    selected = next(
        (c for key in selected_keys for c in evaluation.candidates if c.key == key), None
    )
    scores = {
        score.key: score
        for s in selections
        for score in s.candidates
        if score.key == s.selected_key
    }
    if not selected:
        scores = {s.key: s for s in selection.candidates}
    top = scores[selected.key] if selected else next(iter(selection.candidates), None)
    observations = []
    claims = []
    alternatives = []
    by_key = {observation.key: observation for observation in snapshot.observations}
    for candidate in evaluation.candidates:
        check()
        support = []
        contradiction = []
        for index, claim in enumerate(candidate.claims):
            identifier = claim_id(snapshot, candidate.key, index)
            claims.append(
                dict(claim_id=str(identifier), candidate_key=candidate.key, **asdict(claim))
            )
            if claim.state == "verified":
                observations.append(dict(claim_id=identifier, evidence_ids=claim.evidence_ids))
                if set(claim.observation_keys) & set(candidate.proof_keys):
                    support.append(identifier)
        for key in candidate.contradiction_keys:
            observation = by_key[key]
            identifier = uuid5(
                NAMESPACE_URL, f"{snapshot.scope.investigation_id}/{candidate.key}/counter/{key}"
            )
            claims.append(
                dict(
                    claim_id=str(identifier),
                    candidate_key=candidate.key,
                    state="verified",
                    reason="mechanism_counterevidence",
                    statement="Complete matched mechanism control.",
                    observation_keys=[key],
                    evidence_ids=list(observation.evidence_ids),
                )
            )
            observations.append(dict(claim_id=identifier, evidence_ids=observation.evidence_ids))
            contradiction.append(identifier)
        if candidate.key not in selected_keys:
            alternatives.append(
                dict(
                    hypothesis_id=uuid5(
                        NAMESPACE_URL, f"{snapshot.scope.investigation_id}/{candidate.key}"
                    ),
                    statement=candidate.statement
                    if candidate.status != "not_evaluated"
                    else "Not evaluated. Evidence unavailable.",
                    status="insufficient"
                    if candidate.status in ("insufficient", "not_evaluated")
                    else candidate.status,
                    support_ids=support,
                    contradiction_ids=contradiction,
                )
            )
    score = top.score if top else 0
    band = top.band if top else "low"
    missing = (
        list(top.blocking_gates)
        if selected and top
        else sorted(
            {
                f"{score.key}.{gate}"
                for score in selection.candidates
                for gate in score.blocking_gates
            }
        )
    )
    if not selected:
        missing.append(selection.reason)
    missing.extend("residual/" + r["metric_name"] + "/" + r["reason"] for r in evaluation.residuals)
    job, signal = data["job"], data["signal"]
    domain = signal.get("basis", {}).get("domain", "unknown")
    if domain not in (
        "source",
        "ingestion",
        "contract",
        "transformation",
        "data_quality",
        "dependency",
        "infrastructure",
        "unknown",
    ):
        domain = "unknown"
    roots = []
    chain = []
    for key in selected_keys:
        qualified = next(c for c in evaluation.candidates if c.key == key)
        proposed = next(c for c in draft.candidates if c.candidate_key == key)
        symptom_id = proposed.symptom_metric_id or signal.get("metric_source_ids", {}).get(
            "metric_id"
        )
        root = dict(
            component_id=proposed.component_id,
            mechanism_code=proposed.mechanism_code,
            statement=qualified.statement,
            symptom_metric_id=symptom_id,
            confidence_score=scores[key].score,
            claim_ids=[
                claim_id(snapshot, key, i)
                for i, c in enumerate(qualified.claims)
                if c.state == "verified"
            ],
        )
        roots.append(root)
        effect_component = next(
            (
                o.fact["component"]
                for o in snapshot.observations
                if o.fact["kind"] == "metric" and o.fact["metric_id"] == str(symptom_id)
            ),
            signal["component_id"],
        )
        path = directed_path(
            snapshot.observations,
            proposed.component_id,
            effect_component,
            signal["window_start"],
        )
        for edge_key in path:
            if edge_key == "self":
                continue
            observation = by_key[edge_key]
            fact = observation.fact
            identifier = uuid5(
                NAMESPACE_URL, f"{snapshot.scope.investigation_id}/host/{key}/{observation.key}"
            )
            observations.append(dict(claim_id=identifier, evidence_ids=observation.evidence_ids))
            claims.append(
                dict(
                    claim_id=str(identifier),
                    candidate_key=key,
                    state="verified",
                    reason="time_valid_directed_edge",
                    statement="Observed directed dependency.",
                    observation_keys=[observation.key],
                    evidence_ids=list(observation.evidence_ids),
                )
            )
            chain.append(
                dict(
                    from_component=fact["upstream_id"],
                    to_component=fact["downstream_id"],
                    relation="observed_effect",
                    claim_ids=[identifier],
                    status="inferred",
                )
            )
    wall_ms = job.get("wall_ms")
    if wall_ms is None:
        started = job.get("start_at")
        wall_ms = (
            max(
                0, int((datetime.now(UTC) - datetime.fromisoformat(started)).total_seconds() * 1000)
            )
            if started
            else 0
        )
    projection = DiagnosisReport.model_validate(
        dict(
            investigation_id=snapshot.scope.investigation_id,
            signal_id=signal["signal_id"],
            outcome="diagnosed" if selected else "inconclusive",
            domain=domain,
            severity=signal["severity"],
            root_cause=roots[0] if roots else None,
            additional_root_causes=roots[1:],
            residual_anomalies=list(evaluation.residuals),
            diagnosis_scope="partial"
            if evaluation.residuals or not selected
            else "captured_anomalies_accounted",
            causal_chain=chain,
            alternatives=alternatives,
            confidence=dict(
                score=score,
                band=band,
                kind="heuristic",
                breakdown=dict(
                    selection=selection.reason,
                    candidates=[asdict(s) for s in selection.candidates],
                    additional_selections=[asdict(s) for s in evaluation.additional_selections],
                ),
                explanation=(
                    "Host-qualified evidence-strength heuristic. "
                    "Statistical calibration is unestablished."
                ),
            ),
            missing_evidence=missing,
            limitations=[
                "Proposed model prose remains unverified. Causal explanation is inferred.",
                "Captured hashes establish integrity of sanitized observations.",
                "Unsupported mechanisms and ambiguous operands require abstention.",
                "Incomplete negative controls require abstention.",
                "Event-level exclusion membership is unverified without matched event samples.",
            ],
            observed_facts=observations,
            usage=dict(
                provider_mode=job["provider_mode"],
                model_id=job["model_id"],
                prompt_version=job["prompt_version"],
                requests=job["request_count"],
                tool_calls=job["tool_count"],
                input_tokens=job.get("input_tokens"),
                output_tokens=job.get("output_tokens"),
                time_ms=wall_ms,
            ),
        )
    )
    result = dict(
        schema_version="verification-1",
        investigation_id=snapshot.scope.investigation_id,
        cutoff_at=snapshot.scope.cutoff,
        verified_at=verified_at or datetime.now(UTC),
        snapshot_sha256=snapshot.sha256,
        policy=configuration["configuration"],
        policy_sha256=configuration["sha256"],
        original_verification_policy=stored,
        retrospective=retrospective,
        proposed_draft=draft.model_dump(mode="json"),
        selection=selection.reason,
        claims=claims,
        candidates=[
            dict(
                key=c.key,
                status=c.status,
                assessment=asdict(c.assessment),
                proof_keys=c.proof_keys,
                contradiction_keys=c.contradiction_keys,
            )
            for c in evaluation.candidates
        ],
        integrity={k: asdict(v) for k, v in snapshot.integrity.items()},
        conflicts=snapshot.conflicts,
        provider=dict(
            requested_provider=job.get("requested_provider"),
            actual_provider=job.get("actual_provider"),
            actual_model_id=job.get("actual_model_id"),
            fallback_enabled=job.get("fallback_enabled"),
            fallback_provider=job.get("fallback_provider"),
            provider_transitions=job.get("provider_transitions"),
            provider_policy_version=job.get("provider_policy_version"),
        ),
        report=projection.model_dump(mode="json"),
    )
    check()
    return VerificationResult(canonical(json_value(result)))
