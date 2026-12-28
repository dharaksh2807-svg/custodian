"""Normal investigation entry point with deterministic proposals and real isolated PG18."""

import json
from typing import Any
from uuid import uuid4

import psycopg
import pytest
from custodian.agent.framework import policy_snapshot
from custodian.agent.provider import ProviderTurn
from custodian.db.metadata import Metadata
from custodian.evidence.ledger import digest
from custodian.evidence.report import verification_policy
from custodian.monitor.coordinator import run_once
from custodian.monitor.service import poll
from test_phase04 import Scripted
from test_phase04 import prepared as prepared
from test_platform import control, ticks
from test_platform import migrated as migrated
from test_platform import sim as sim

pytestmark = pytest.mark.integration


def reference_proposal(packet: dict[str, Any]) -> dict[str, Any]:
    """Fixture model choices over observed fields. Never used by the live runtime."""
    facts = packet["fact_catalog"]
    metric = facts[packet["signal_fact"]]
    pipeline = metric["data"]["pipeline_run_id"]

    def find(kind: str, **fields: Any) -> dict[str, Any]:
        return next(
            row
            for row in facts
            if row["data"]["kind"] == kind
            and all(row["data"].get(key) == value for key, value in fields.items())
        )

    contract = find("contract", pipeline_run_id=pipeline)
    count = find("count", pipeline_run_id=pipeline)
    rival = find("quality", pipeline_run_id=pipeline, rule_code="duplicate")
    owner, effect = contract["data"]["component_id"], contract["data"]["validator_id"]
    path, current = [], owner
    while current != effect:
        edge = find("edge", upstream_id=current)
        path.append(edge["ref"])
        current = edge["data"]["downstream_id"]

    def choice(row, field, test):
        label = field + " " + test
        assert label in row["choices"]
        return label

    def claim(kind: str, row: dict, field: str, test: str = "observed", **extra: Any) -> dict:
        temporal = test == "precedes"
        entry = dict(kind=kind, relation="supports", reason="Deterministic model fixture rationale")
        if temporal:
            other = facts[extra.pop("other_fact")]
            other_field = extra.pop("other_field")
            assert field in row["times"] and other_field in other["times"]
            entry.update(
                cause=dict(fact=row["ref"], time=field),
                effect=dict(fact=other["ref"], time=other_field),
            )
        else:
            entry.update(fact=row["ref"], observation=choice(row, field, test))
        return entry | extra

    proposal = dict(
        outcome="candidate",
        summary="Deterministic contract-origin proposal",
        hypotheses=[
            dict(
                origin=contract["ref"],
                mechanism="contract_mismatch",
                status="candidate",
                reason="Observed producer revision violates the stable expected contract",
                missing=[],
                claims=[
                    claim("symptom", metric, "value", "above_baseline"),
                    claim("mechanism", contract, "mismatch_count"),
                    claim("change", contract, "producer_manifest"),
                    claim("impact", count, "rejected_count"),
                    claim(
                        "temporal",
                        contract,
                        "effective_at",
                        "precedes",
                        other_fact=metric["ref"],
                        other_field="start",
                    ),
                ],
            ),
            dict(
                origin=rival["ref"],
                mechanism="duplication",
                status="contradicted",
                reason="Matched complete duplicate control",
                missing=[],
                claims=[claim("alternative", rival, "violations", relation="contradicts")],
            ),
        ],
        paths=[dict(relation="observed_effect", facts=list(reversed(path)))],
        missing_evidence=[],
        limitations=["Deterministic fixture, no genuine provider operation"],
    )
    for hypothesis in proposal["hypotheses"]:
        grouped = {
            kind: []
            for kind in ("symptom", "mechanism", "change", "impact", "temporal", "alternative")
        }
        for selected in hypothesis["claims"]:
            grouped[selected.pop("kind")].append(selected)
        hypothesis["claims"] = grouped
    proposal["depends_on_edges"] = [ref for path in proposal.pop("paths") for ref in path["facts"]]
    proposal["hypotheses"] = dict(zip(("leading", "rival"), proposal["hypotheses"], strict=True))
    return proposal


class ReferenceModel(Scripted):
    diagnostic_contract = True

    def __init__(self, repair: bool | str):
        super().__init__()
        self.repair = repair

    async def generate(self, contents: list[Any], system: str, **kwargs: Any) -> ProviderTurn:
        assert kwargs["final"]
        self.turns += 1
        packet = json.loads(contents[0]["user"])
        proposal = reference_proposal(packet)
        if self.repair == "limitations" and self.turns == 1:
            proposal["limitations"] = []
        elif self.repair == "limitations":
            assert packet["repair_errors"][0]["path"] == ["limitations"]
            assert packet["repair_errors"][0]["code"] == "too_short"
            previous = packet["previous_model_hypotheses_untrusted"]
            assert previous["leading"]["origin"] == proposal["hypotheses"]["leading"]["origin"]
            assert packet["output_contract"]["schema"]["properties"]["limitations"]["minItems"] == 1
        elif self.repair is True and self.turns == 2:
            previous = packet["previous_model_hypotheses_untrusted"]
            assert previous["leading"]["claims"]["symptom"][0]["observation"] == (
                "unknown_observation"
            )
        elif self.repair and self.turns == 1:
            proposal["hypotheses"]["leading"]["claims"]["symptom"][0]["observation"] = (
                "unknown_observation"
            )
            proposal["summary"] = "token=sentinel-private"
        return ProviderTurn(content={"model": "DETERMINISTIC"}, text=json.dumps(proposal))


@pytest.mark.parametrize("repair", [False, True, "validation", "limitations"])
async def test_reference_contract_persistence_and_independent_verification(
    prepared: Any, sim: Any, monkeypatch: pytest.MonkeyPatch, repair: bool | str
) -> None:
    settings, _ = prepared
    monkeypatch.setattr("custodian.db.metadata.policy_snapshot", policy_snapshot)
    monkeypatch.setattr("custodian.db.metadata.verification_policy", verification_policy)
    if repair == "validation":
        from custodian.agent import loop
        from custodian.agent.contracts import DraftRejected, issue

        original_validate = loop.validate_draft
        validations = 0

        def reject_once(*args: Any, **kwargs: Any) -> Any:
            nonlocal validations
            validations += 1
            if validations == 1:
                raise DraftRejected([issue("fixture", "fixture_rejection", [], "Fixture only")])
            return original_validate(*args, **kwargs)

        monkeypatch.setattr(loop, "validate_draft", reject_once)
    control(sim)
    ticks(sim, 78)
    poll(settings)
    control(sim, contract="2")
    ticks(sim, 19)
    poll(settings)
    meta = Metadata(settings)
    with meta.connect() as conn:
        incident = conn.execute(
            "SELECT incident_id FROM app.incidents ORDER BY opened_at DESC LIMIT 1"
        ).fetchone()["incident_id"]
    job = meta.enqueue(incident, uuid4())
    await run_once(
        settings, job, ReferenceModel("limitations" if repair == "limitations" else repair is True)
    )
    result = meta.export(job)
    assert result["investigation"]["state"] == "diagnosed", {
        "termination": result["investigation"]["termination_code"],
        "trace": [row["safe_payload"] for row in result["trace"][-3:]],
    }
    verification = result["verification"][-1]["result"]
    assert verification["report"]["confidence"]["score"] == 100
    assert verification["report"]["root_cause"]["component_id"] == "source_api"
    assert result["investigation"]["request_count"] == (2 if repair else 1)
    records = result["model_diagnostics"]
    assert len(records) == (2 if repair else 1)
    details = records[-1]["details"]
    assert "candidate_key" not in json.dumps(details["model_output"])
    assert details["translated_draft"] == result["draft"][0]["draft"]
    assert details["translated_draft_sha256"] == digest(details["translated_draft"])
    assert json.loads(details["model_text"]) == details["model_output"]
    assert details["model_text_is_verbatim"]
    assert all(claim["state"] == "verified" for claim in verification["claims"])
    if repair:
        assert records[0]["outcome"] == "rejected" and records[0]["details"]["errors"]
        assert "sentinel-private" not in json.dumps(records)
        if repair == "validation":
            assert records[0]["details"]["translated_draft"] == details["translated_draft"]
        elif repair is True:
            assert not records[0]["details"]["model_text_is_verbatim"]
    with meta.connect() as conn, pytest.raises(psycopg.errors.InsufficientPrivilege):
        conn.execute(
            "UPDATE app.audit_events SET outcome='changed' WHERE audit_id=%s",
            (records[-1]["audit_id"],),
        )
    assert meta.export(job) == result


async def test_sanitized_translated_diagnostic_exports_with_matching_digests(prepared: Any) -> None:
    from custodian.agent.budget import Budget
    from custodian.agent.diagnostic import policy

    settings, incident = prepared
    meta = Metadata(settings)
    job = meta.enqueue(incident, uuid4())
    with meta.connect() as conn:
        conn.execute(
            "UPDATE app.investigations SET context=context || %s::jsonb WHERE investigation_id=%s",
            (json.dumps({"diagnostic_policy": policy()}), job),
        )
    meta.claim(job)
    request = Budget(settings).reserve(job, 1)
    draft = {"summary": "Observed token=synthetic-private-draft", "input_tokens": 42}
    meta.record_model_diagnostic(
        job, request, '{"password":"synthetic-private-raw"}', [], draft, []
    )
    result = meta.export(job)
    details = result["model_diagnostics"][0]["details"]
    assert "synthetic-private" not in json.dumps(details)
    assert details["translated_draft_sha256"] == digest(details["translated_draft"])
    assert details["provenance_sha256"] == digest(
        {k: v for k, v in details.items() if k != "provenance_sha256"}
    )
    assert json.loads(details["model_text"]) == details["model_output"]
    assert meta.export(job) == result
