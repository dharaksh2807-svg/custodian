"""Metadata-only context loaders preserving native and imported source namespaces."""

from typing import Any
from uuid import UUID

import psycopg

from custodian.agent.imported import SnapshotQuery, SnapshotSource
from custodian.api.schemas import DiagnosisReport
from custodian.db.imported import load_input
from custodian.db.metadata import InvestigationError, Metadata
from custodian.evidence.impact import operational_context
from custodian.evidence.ledger import digest, load_snapshot
from custodian.remediation.contracts import EvidenceItem, RecommendationContext, Target
from custodian.security import mask


def component_targets(
    component: str | None,
    evidence: list[EvidenceItem],
    version: str,
) -> list[Target]:
    if not component:
        return []
    refs = []
    for item in evidence:
        value = item.value.get("data", item.value)
        if component in [
            value.get(key)
            for key in (
                "component",
                "component_id",
                "producer",
                "validator_id",
                "upstream_id",
                "downstream_id",
            )
        ]:
            refs.append(item.ref)
    return (
        [
            Target(
                id=f"component:{component}",
                kind="component",
                identity=component,
                source_version=version,
                evidence_refs=refs,
            )
        ]
        if refs
        else []
    )


def native_claim_keys(claims: list[dict[str, Any]], observations: dict[str, Any]) -> set[str]:
    keys = {key for claim in claims for key in claim["observation_keys"]}
    captures = {
        str(ref) for observation in observations.values() for ref in observation.evidence_ids
    }
    refs = {ref for claim in claims for ref in claim["evidence_ids"]}
    if not keys <= observations.keys() or not refs <= captures:
        raise InvestigationError("verification_capture_binding")
    for claim in claims:
        if any(
            not set(map(str, observations[key].evidence_ids)) & set(claim["evidence_ids"])
            for key in claim["observation_keys"]
        ):
            raise InvestigationError("verification_evidence_binding")
    # Temporal claims may cite a change observation plus a separately captured run.
    return keys | {
        key
        for key, observation in observations.items()
        if set(map(str, observation.evidence_ids)) & refs
    }


def load_native_context(
    meta: Metadata,
    investigation_id: UUID,
    verification_id: UUID | None = None,
) -> RecommendationContext:
    with meta.connect() as conn:
        conn.read_only = True
        conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        snapshot = load_snapshot(investigation_id, conn)
        if snapshot.data["job"]["state"] in ("queued", "running"):
            raise InvestigationError("terminal_investigation_required")
        row = conn.execute(
            "SELECT * FROM app.verification_results WHERE investigation_id=%s "
            "AND (%s::uuid IS NULL OR verification_id=%s) "
            "ORDER BY created_at DESC,verification_id DESC LIMIT 1",
            (investigation_id, verification_id, verification_id),
        ).fetchone()
    if not row:
        raise InvestigationError("host_verification_required")
    result = row["result"]
    if digest(result) != row["result_sha256"] or result["investigation_id"] != str(
        investigation_id
    ):
        raise InvestigationError("verification_integrity")
    if snapshot.critical_failure:
        raise InvestigationError("capture_integrity")
    report = DiagnosisReport.model_validate(result["report"])
    if report.investigation_id != investigation_id:
        raise InvestigationError("verification_identity")
    verified = [claim for claim in result["claims"] if claim["state"] == "verified"]
    observations = {item.key: item for item in snapshot.observations if item.complete}
    keys = native_claim_keys(verified, observations)
    evidence = [
        EvidenceItem(
            ref=f"native:{key}",
            origin="native",
            evidence_ids=list(observations[key].evidence_ids),
            value=mask(observations[key].fact),
        )
        for key in sorted(keys)
    ]
    roots = [*([report.root_cause] if report.root_cause else []), *report.additional_root_causes]
    for root in roots:
        if not set(map(str, root.claim_ids)) <= {c["claim_id"] for c in verified}:
            raise InvestigationError("root_claim_binding")
    diagnosis = mask(report.model_dump(mode="json"))
    comparisons: list[dict[str, Any]] = []
    for root in roots:
        if root.mechanism_code != "mapping":
            continue
        from custodian.evidence.mapping import valid_mapping

        for item in list(evidence):
            fact = item.value
            if fact.get("kind") != "mapping" or fact.get("component_id") != root.component_id:
                continue
            if not valid_mapping(fact):
                raise InvestigationError("mapping_contract_integrity")
            expected, observed = fact["expected_mapping"], fact["observed_counts"]
            for source, outputs in observed.items():
                attribute = "tracking_status_mapping." + source
                if (
                    source not in expected
                    or len(outputs) != 1
                    or any(c["attribute"] == attribute for c in comparisons)
                ):
                    continue
                actual = next(iter(outputs))
                refs = {}
                for role, value in (("required", expected[source]), ("actual", actual)):
                    ref = item.ref + "/" + source + "/" + role
                    evidence.append(
                        EvidenceItem(
                            ref=ref,
                            origin="native",
                            evidence_ids=item.evidence_ids,
                            value=dict(
                                role=role,
                                value=value,
                                component=root.component_id,
                                attribute=attribute,
                                source_ref=item.ref,
                                authority_ref=fact["authority_ref"],
                                contract_version=fact["contract_version"],
                            ),
                        )
                    )
                    refs[role] = dict(ref=ref, value=value)
                comparisons.append(
                    dict(
                        state="verified",
                        predicate="equal",
                        component=root.component_id,
                        attribute=attribute,
                        satisfied=expected[source] == actual,
                        **refs,
                    )
                )
    if comparisons:
        diagnosis["mechanism_comparisons"] = comparisons
    # Historical verification hashes include a then-running job projection. Keep that
    # hash in policy and bind this terminal capture separately, without rewriting it.
    version = snapshot.sha256
    return RecommendationContext(
        investigation_id=investigation_id,
        origin="native",
        verification_id=str(row["verification_id"]),
        verification_sha256=row["result_sha256"],
        source_sha256=version,
        source_version=version,
        policy={
            "verification": result["policy"],
            "original_snapshot_sha256": row["snapshot_sha256"],
        },
        outcome=report.outcome.value,
        diagnosis=diagnosis,
        evidence=evidence,
        targets=[
            target
            for component in sorted({root.component_id for root in roots})
            for target in component_targets(component, evidence, version)
        ],
        impact=mask(operational_context(snapshot)),
        limitations=report.limitations,
    )


def load_imported_context(
    meta: Metadata,
    investigation_id: UUID,
    session_id: UUID,
) -> RecommendationContext:
    with meta.connect() as conn:
        conn.read_only = True
        conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        owner = conn.execute(
            "SELECT p.session_id,j.state FROM app.imported_investigations p "
            "JOIN app.investigations j USING(investigation_id) "
            "JOIN app.investigation_sessions s USING(session_id) "
            "WHERE p.investigation_id=%s AND p.session_id=%s AND s.expires_at>clock_timestamp()",
            (investigation_id, session_id),
        ).fetchone()
        if not owner:
            raise InvestigationError("source_unavailable")
        if owner["state"] in ("queued", "running"):
            raise InvestigationError("terminal_investigation_required")
        bundle = load_input(conn, investigation_id)
        row = conn.execute(
            "SELECT * FROM app.imported_results WHERE investigation_id=%s", (investigation_id,)
        ).fetchone()
        calls = conn.execute(
            "SELECT * FROM app.imported_tool_calls WHERE investigation_id=%s ORDER BY seq",
            (investigation_id,),
        ).fetchall()
    if not row:
        raise InvestigationError("host_verification_required")
    result, source = row["result"], SnapshotSource(bundle)
    if (
        digest(result) != row["result_sha256"]
        or result["investigation_id"] != str(investigation_id)
        or result["input_sha256"] != digest(bundle)
    ):
        raise InvestigationError("verification_integrity")
    collected: set[str] = set()
    complete_files: set[str] = set()
    for call in calls:
        response = call["response"]
        if (
            digest(response) != call["response_sha256"]
            or source.query(SnapshotQuery.model_validate(call["arguments"])) != response
        ):
            raise InvestigationError("capture_integrity")
        for record in response["records"]:
            if "ref" in record:
                if source.records.get(record["ref"]) != record:
                    raise InvestigationError("capture_record_binding")
                collected.add(record["ref"])
            elif record.get("complete_file"):
                complete_files.add(record["path"])
    if not set(result.get("retrieved_records", [])) <= collected:
        raise InvestigationError("verification_capture_binding")
    refs = {claim["record"] for claim in result["claims"]}
    for comparison in result.get("model_proposal", {}).get("comparisons", []):
        refs.update(comparison[key] for key in ("check", "required", "actual"))
    root = result.get("root_cause") or {}
    if root.get("evidence_ref"):
        refs.add(root["evidence_ref"])
    if not refs <= collected:
        raise InvestigationError("verification_evidence_binding")
    evidence = [
        EvidenceItem(
            ref=ref, origin="imported", evidence_ids=[ref], value=mask(source.records[ref])
        )
        for ref in sorted(refs)
    ]
    version = digest(bundle)
    targets = component_targets(root.get("component"), evidence, version)
    for path in sorted(complete_files):
        item = source.files[path]
        if item["kind"] not in ("repository", "configuration"):
            continue
        ref = f"snapshot:{path}"
        evidence.append(
            EvidenceItem(
                ref=ref,
                origin="imported",
                evidence_ids=[path],
                value={k: v for k, v in item.items() if k != "content"},
            )
        )
        targets.append(
            Target(
                id=ref,
                kind="snapshot",
                identity=path,
                source_version=item["sanitized_sha256"],
                evidence_refs=[ref],
                captured_content=item["content"],
            )
        )
    return RecommendationContext(
        investigation_id=investigation_id,
        origin="imported",
        verification_id=str(investigation_id),
        verification_sha256=row["result_sha256"],
        source_sha256=version,
        source_version=version,
        policy=result["policy"],
        outcome=result["outcome"],
        diagnosis=mask(
            {
                key: result.get(key)
                for key in (
                    "root_cause",
                    "confidence",
                    "causal_assessment",
                    "mechanism_comparisons",
                    "missing_evidence",
                )
            }
        ),
        evidence=evidence,
        targets=targets,
        impact=mask(result.get("impact", {})),
        limitations=result.get("limitations", [])
        + result.get("missing_evidence", [])
        + ([result["termination_code"]] if result.get("termination_code") else [])
        + ["Snapshot paths identify captured inputs, not live repository paths."],
    )
