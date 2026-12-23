"""Model-selected snapshot claims qualified by the existing independent causal policy."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from custodian.agent.imported import SnapshotQuery, SnapshotSource
from custodian.agent.imported_facts import Comparison, qualify
from custodian.agent.tools import canonical
from custodian.evidence.confidence import DEFAULT_POLICY
from custodian.portable_workflow import Check, Telemetry, assess_bundle, failure

VERSION = "imported-investigation-v2"


class SnapshotClaim(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)
    record: str = Field(min_length=1, max_length=320)
    field: str = Field(min_length=1, max_length=64)
    relation: Literal["supports", "contradicts", "context"]


class SnapshotDiagnosis(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)
    outcome: Literal["candidate", "inconclusive", "dismissed"]
    summary: str = Field(min_length=1, max_length=600)
    cause: str | None = Field(default=None, max_length=320)
    root_component: str | None = Field(default=None, min_length=1, max_length=100)
    mechanism: (
        Literal[
            "permission",
            "availability",
            "contract",
            "query",
            "configuration",
            "rate_limit",
            "quality",
            "application",
        ]
        | None
    ) = None
    alternatives: list[str] = Field(max_length=8)
    comparisons: list[Comparison] = Field(default_factory=list, max_length=9)
    claims: list[SnapshotClaim] = Field(max_length=16)
    missing_evidence: list[str] = Field(max_length=8)
    limitations: list[str] = Field(min_length=1, max_length=8)


def policy() -> dict[str, str]:
    from custodian import logging_utils, portable, portable_workflow, security
    from custodian.agent import imported, imported_facts

    return {
        "version": VERSION,
        "scoring_sha256": DEFAULT_POLICY.sha256,
        "source_sha256": hashlib.sha256(Path(imported.__file__).read_bytes()).hexdigest(),
        "mechanism_sha256": hashlib.sha256(Path(imported_facts.__file__).read_bytes()).hexdigest(),
        "verifier_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "diagnostic_sha256": hashlib.sha256(
            Path(__file__).with_name("imported_diagnostic.py").read_bytes()
        ).hexdigest(),
        "runtime_sha256": hashlib.sha256(
            Path(__file__).with_name("imported_runtime.py").read_bytes()
        ).hexdigest(),
        "admission_sha256": hashlib.sha256(
            (Path(__file__).parents[1] / "db/imported.py").read_bytes()
        ).hexdigest(),
        "api_admission_sha256": hashlib.sha256(
            (Path(__file__).parents[1] / "api/judge.py").read_bytes()
        ).hexdigest(),
        "causal_sha256": hashlib.sha256(Path(portable_workflow.__file__).read_bytes()).hexdigest(),
        "inspection_sha256": hashlib.sha256(Path(portable.__file__).read_bytes()).hexdigest(),
        "masking_sha256": hashlib.sha256(Path(security.__file__).read_bytes()).hexdigest(),
        "redaction_sha256": hashlib.sha256(Path(logging_utils.__file__).read_bytes()).hexdigest(),
    }


def verify(
    bundle: dict[str, Any],
    calls: list[dict[str, Any]],
    proposal: SnapshotDiagnosis,
    *,
    timeout_seconds: float | None = None,
) -> dict[str, Any]:
    source = SnapshotSource(bundle)
    collected: set[str] = set()
    for call in calls:
        response = call["response"]
        if hashlib.sha256(canonical(response).encode()).hexdigest() != call["response_sha256"]:
            raise ValueError("imported_capture_integrity")
        if source.query(SnapshotQuery.model_validate(call["arguments"])) != response:
            raise ValueError("imported_capture_scope")
        for record in response.get("records", []):
            ref = record.get("ref")
            if ref is None:
                continue
            if ref not in source.records or source.records[ref] != record:
                raise ValueError("imported_record_integrity")
            collected.add(ref)
    verified_claims = []
    for claim in proposal.claims:
        record = source.records.get(claim.record)
        if record is None or claim.record not in collected:
            raise ValueError("claim_not_retrieved")
        value = record["data"].get(claim.field)
        if claim.field not in record["data"] or isinstance(value, (dict, list)):
            raise ValueError("unsupported_claim_field")
        if claim.relation == "supports" and not (
            (claim.record == proposal.cause and claim.field in {"expected", "observed", "failed"})
            or any(
                claim.record in (c.required, c.actual)
                and claim.field == "value"
                and c.check == proposal.cause
                for c in proposal.comparisons
            )
            or (proposal.outcome == "dismissed" and record["kind"] in {"execution", "check"})
        ):
            raise ValueError("unsupported_claim_relation")
        if claim.relation == "contradicts" and not (
            (
                claim.record in proposal.alternatives
                and claim.field in {"expected", "observed", "failed"}
            )
            or any(
                claim.record in (c.required, c.actual)
                and claim.field == "value"
                and c.check in proposal.alternatives
                for c in proposal.comparisons
            )
        ):
            raise ValueError("unsupported_claim_relation")
        verified_claims.append(
            {
                "record": claim.record,
                "field": claim.field,
                "value": value,
                "relation": claim.relation,
                "state": "verified",
                "source": record["path"],
                "original_sha256": record["original_sha256"],
                "sanitized_sha256": record["sanitized_sha256"],
            }
        )
    assessment = assess_bundle(
        bundle, collected_refs=frozenset(collected), timeout_seconds=timeout_seconds
    )
    selected = assessment["root_cause"]
    accepted = False
    mechanisms = []
    if proposal.outcome == "candidate":
        if not set(source.records) <= collected:
            raise ValueError("mechanism_operand_not_retrieved")
        cause = source.records.get(proposal.cause or "")
        if cause is None or cause["ref"] not in collected or cause["kind"] != "check":
            raise ValueError("cause_not_retrieved")
        check = Check.model_validate_json(canonical(cause["data"]))
        if any("[REDACTED]" in str(value) for value in (check.expected, check.observed)):
            raise ValueError("redacted_mechanism_operand")
        if proposal.mechanism != check.kind:
            raise ValueError("mechanism_does_not_match_observation")
        if not any(
            c.record == proposal.cause and c.relation == "supports" for c in proposal.claims
        ):
            raise ValueError("cause_claim_required")
        if not proposal.alternatives:
            raise ValueError("alternative_assessment_required")
        comparisons = {c.check: c for c in proposal.comparisons}
        if len(comparisons) != len(proposal.comparisons):
            raise ValueError("ambiguous_mechanism_binding")
        required_comparisons = {proposal.cause, *proposal.alternatives}
        if set(comparisons) != required_comparisons:
            raise ValueError("mechanism_comparison_required")
        mechanisms.append(
            qualify(
                comparisons[proposal.cause or ""], source.records, collected, expect_failure=True
            )
        )
        origin = mechanisms[0]["component"]
        if proposal.root_component != origin:
            raise ValueError("root_component_not_bound_to_source")
        for ref in proposal.alternatives:
            rival = source.records.get(ref)
            if rival is None or ref not in collected or rival["kind"] != "check":
                raise ValueError("alternative_not_retrieved")
            alternative = Check.model_validate_json(canonical(rival["data"]))
            if (
                alternative.execution_id != check.execution_id
                or alternative.kind == check.kind
                or alternative.inspected != check.inspected
                or alternative.inspected <= 0
                or failure(alternative)
                or alternative.failed != 0
            ):
                raise ValueError("alternative_control_unresolved")
            if not any(c.record == ref and c.relation == "contradicts" for c in proposal.claims):
                raise ValueError("alternative_claim_required")
            mechanisms.append(
                qualify(comparisons[ref], source.records, collected, expect_failure=False)
            )
        proof = next(
            (c for c in assessment["claims"] if selected and c["candidate_key"] == selected["key"]),
            None,
        )
        accepted = bool(
            proof and proof["source"] == cause["path"] and proof["operands"]["check"] == check.id
        )
        if accepted:
            assert proof is not None
            controls = proof["operands"]["control"]
            if not any(
                r["kind"] == "execution"
                and r["data"]["id"] in controls
                and r["data"]["component"] not in mechanisms[0]["causal_scope"]
                for r in source.records.values()
            ):
                raise ValueError("negative_control_in_causal_scope")
            selected = selected | {
                "component": origin,
                "observed_failure_component": check.component,
                "expected": mechanisms[0]["required"]["value"],
                "observed": mechanisms[0]["actual"]["value"],
                "attribute": mechanisms[0]["attribute"],
                "predicate": mechanisms[0]["predicate"],
                "check_expected": check.expected,
                "check_observed": check.observed,
                "effective_at": check.effective_at.isoformat(),
                "source_effective_at": mechanisms[0]["source_effective_at"],
                "evidence_ref": cause["ref"],
                "source_authority": "read_only_snapshot",
            }
    elif proposal.outcome == "dismissed":
        if proposal.cause or proposal.root_component or proposal.mechanism or proposal.alternatives:
            raise ValueError("benign_proposal_has_causal_claims")
        documents = [
            item
            for item in source.files.values()
            if item["kind"] == "telemetry" and '"portable-telemetry-1"' in item["content"]
        ]
        if len(documents) != 1:
            raise ValueError("benign_scope_missing")
        telemetry = Telemetry.model_validate_json(documents[0]["content"])
        roster = {ref for ref, r in source.records.items() if r["path"] == documents[0]["path"]}
        if (
            not roster <= collected
            or not set(source.records) <= collected
            or not telemetry.checks
            or not proposal.claims
            or any(failure(c) or c.failed for c in telemetry.checks)
            or any(
                r.state != "succeeded" or r.input != r.output or r.input <= 0 or r.rejected
                for r in telemetry.executions
            )
        ):
            raise ValueError("benign_scope_not_verified")
        if any(r["kind"] == "fact" for r in source.records.values()):
            comparisons = {c.check: c for c in proposal.comparisons}
            checks = {ref for ref, r in source.records.items() if r["kind"] == "check"}
            if set(comparisons) != checks or len(comparisons) != len(proposal.comparisons):
                raise ValueError("benign_source_operands_missing")
            mechanisms.extend(
                qualify(c, source.records, collected, expect_failure=False)
                for c in proposal.comparisons
            )
    elif not proposal.missing_evidence:
        raise ValueError("missing_evidence_required")
    score = (
        next(
            (
                c["score"]
                for c in assessment["confidence"]["candidates"]
                if selected and c["key"] == selected["key"]
            ),
            0,
        )
        if accepted
        else 0
    )
    return {
        "outcome": "diagnosed"
        if accepted
        else "dismissed"
        if proposal.outcome == "dismissed"
        else "inconclusive",
        "root_cause": selected if accepted else None,
        "confidence": {
            "score": score,
            "kind": "uncalibrated_heuristic",
            "breakdown": assessment["confidence"],
        },
        "claims": verified_claims,
        "causal_assessment": assessment["claims"],
        "mechanism_comparisons": mechanisms,
        "alternatives": proposal.alternatives,
        "impact": assessment["impact"],
        "missing_evidence": proposal.missing_evidence
        + (
            []
            if accepted or proposal.outcome == "dismissed"
            else assessment["missing_evidence"] or ["model_cause_not_qualified"]
        ),
        "limitations": assessment["limitations"] + proposal.limitations,
        "model_proposal": proposal.model_dump(mode="json"),
        "proposal_prose_verification": "unverified_public_rationale",
        "retrieved_records": sorted(collected),
        "policy": policy(),
    }
