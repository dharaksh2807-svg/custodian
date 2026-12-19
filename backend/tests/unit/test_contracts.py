"""Unit tests for frozen API v1 contract schemas."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from custodian.api.schemas import (
    DiagnosisReport,
    Page,
    RetryInvestigationRequest,
    SignalSummary,
)
from pydantic import ValidationError


@pytest.mark.unit
def test_diagnosis_report_contract_round_trip() -> None:
    inv_id = uuid4()
    sig_id = uuid4()
    claim_id = uuid4()
    ev_id = uuid4()

    report = DiagnosisReport.model_validate(
        {
            "schema_version": "1",
            "investigation_id": str(inv_id),
            "signal_id": str(sig_id),
            "outcome": "inconclusive",
            "domain": "unknown",
            "severity": "medium",
            "root_cause": None,
            "causal_chain": [],
            "alternatives": [],
            "confidence": {
                "score": 30,
                "band": "low",
                "kind": "heuristic",
                "breakdown": {"M": 0, "T": 1, "D": 1},
                "explanation": "Insufficient mechanism evidence",
            },
            "missing_evidence": ["artifact_change_observed"],
            "limitations": ["Heuristic score is not a calibrated probability"],
            "observed_facts": [{"claim_id": str(claim_id), "evidence_ids": [str(ev_id)]}],
            "usage": {
                "provider_mode": "mock",
                "model_id": "mock-deterministic-v1",
                "prompt_version": "v1",
                "requests": 2,
                "tool_calls": 1,
                "input_tokens": None,
                "output_tokens": None,
                "time_ms": 10,
            },
        }
    )
    assert report.outcome == "inconclusive"
    assert report.root_cause is None
    assert report.confidence.kind == "heuristic"


@pytest.mark.unit
def test_unknown_field_rejected_in_strict_contracts() -> None:
    with pytest.raises(ValidationError):
        RetryInvestigationRequest.model_validate(
            {"reason": "operator_retry", "root_cause_hint": "sql_bug"}
        )


@pytest.mark.unit
def test_naive_timestamp_rejected() -> None:
    with pytest.raises(ValidationError):
        SignalSummary.model_validate(
            {
                "signal_id": str(uuid4()),
                "source_run_id": str(uuid4()),
                "component_id": "normalize_transform",
                "metric_name": "completeness_ratio",
                "window_start": datetime(2026, 12, 19, 10, 0, 0),  # naive
                "window_end": datetime(2026, 12, 19, 10, 0, 30, tzinfo=UTC),
                "observed": 0.5,
                "baseline": 0.99,
                "classification": "real_incident",
                "severity": "high",
                "reason_code": "completeness_drop",
            }
        )


@pytest.mark.unit
def test_page_contract_utc_normalization() -> None:
    page = Page[dict[str, str]](
        items=[{"id": "1"}],
        next_cursor=None,
        as_of=datetime.now(UTC),
    )
    assert page.as_of.tzinfo == UTC
    assert page.next_cursor is None
