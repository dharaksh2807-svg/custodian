"""Frozen API v1 request/response contracts (Phase 00 Blueprint §G5 & §J).

All schema models enforce:
- strict unknown-field rejection (`extra="forbid"`)
- UUID identifiers
- timezone-aware UTC timestamps (serialized as RFC3339)
- explicit discriminated enums
- separation between observed facts and inferred conclusions
- evidence-reference compatibility for Phase 03-05
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


def ensure_utc(value: datetime) -> datetime:
    """Require timezone-aware datetime and normalize to UTC."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamp must be timezone-aware UTC RFC3339")
    return value.astimezone(UTC)


class StrictModel(BaseModel):
    """Base contract model forbidding unknown fields."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class ReadyStatus(StrEnum):
    READY = "ready"
    DEGRADED = "degraded"


class CheckState(StrEnum):
    OK = "ok"
    UNAVAILABLE = "unavailable"
    UNCONFIGURED = "unconfigured"
    NOT_IMPLEMENTED = "not_implemented"
    UNKNOWN = "unknown"


class PlatformHealthStatus(StrEnum):
    WARMING = "warming"
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    STALE = "stale"
    OFFLINE = "offline"


class SignalClassification(StrEnum):
    CANDIDATE = "candidate"
    REAL_INCIDENT = "real_incident"
    FALSE_ALARM = "false_alarm"
    UNKNOWN = "unknown"


class Severity(StrEnum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentState(StrEnum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    RESOLVED_DIAGNOSIS = "resolved_diagnosis"
    INCONCLUSIVE = "inconclusive"
    DISMISSED = "dismissed"
    INTERRUPTED = "interrupted"


class InvestigationState(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    DIAGNOSED = "diagnosed"
    INCONCLUSIVE = "inconclusive"
    DISMISSED = "dismissed"
    FAILED = "failed"
    INTERRUPTED = "interrupted"


class DiagnosisOutcome(StrEnum):
    DIAGNOSED = "diagnosed"
    INCONCLUSIVE = "inconclusive"
    FALSE_ALARM = "false_alarm"
    TECHNICAL_FAILURE = "technical_failure"


class FailureDomain(StrEnum):
    SOURCE = "source"
    INGESTION = "ingestion"
    CONTRACT = "contract"
    TRANSFORMATION = "transformation"
    DATA_QUALITY = "data_quality"
    DEPENDENCY = "dependency"
    INFRASTRUCTURE = "infrastructure"
    UNKNOWN = "unknown"


class ConfidenceBand(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ProviderMode(StrEnum):
    LIVE = "live"
    MOCK = "mock"


class EvidenceValidity(StrEnum):
    VALID = "valid"
    STALE = "stale"
    INVALID = "invalid"
    PARTIAL = "partial"


class CausalRelation(StrEnum):
    PRECEDES = "precedes"
    DEPENDS_ON = "depends_on"
    OBSERVED_EFFECT = "observed_effect"


class CausalStepStatus(StrEnum):
    VERIFIED_OBSERVATION = "verified_observation"
    INFERRED = "inferred"


class HypothesisStatus(StrEnum):
    CANDIDATE = "candidate"
    SUPPORTED = "supported"
    CONTRADICTED = "contradicted"
    INSUFFICIENT = "insufficient"


class TraceEventType(StrEnum):
    STARTED = "started"
    TOOL_REQUESTED = "tool_requested"
    TOOL_OK = "tool_ok"
    TOOL_ERROR = "tool_error"
    HYPOTHESIS_UPDATE = "hypothesis_update"
    VERIFICATION = "verification"
    BUDGET_STOP = "budget_stop"
    TERMINAL = "terminal"


# ---------------------------------------------------------------------------
# Generic Pagination
# ---------------------------------------------------------------------------


class Page[T](StrictModel):
    items: list[T]
    next_cursor: str | None = None
    as_of: datetime

    @field_validator("as_of")
    @classmethod
    def _utc_as_of(cls, value: datetime) -> datetime:
        return ensure_utc(value)


# ---------------------------------------------------------------------------
# Phase 01 Implemented Endpoints: Health & Readiness
# ---------------------------------------------------------------------------


class HealthResponse(StrictModel):
    status: Literal["ok"] = "ok"
    version: str
    commit: str | None = None
    phase: Literal["phase-01"] = "phase-01"


class ReadinessChecks(StrictModel):
    metadata_db: CheckState
    source_db: CheckState
    source_freshness: CheckState
    provider_config: CheckState
    simulator: CheckState


class ReadyResponse(StrictModel):
    status: ReadyStatus
    scope: Literal["full", "judge"] = "full"
    source_generation_enabled: bool = True
    checks: ReadinessChecks
    provider_mode: ProviderMode
    provider_model: str
    daily_request_cap: int = Field(ge=1)
    implemented_features: list[str]
    pending_features: list[str]
    as_of: datetime

    @field_validator("as_of")
    @classmethod
    def _utc_as_of(cls, value: datetime) -> datetime:
        return ensure_utc(value)


# ---------------------------------------------------------------------------
# Frozen Future Contracts (Blueprint §G5 & §J — NOT yet implemented in Phase 01)
# ---------------------------------------------------------------------------


class ComponentStatus(StrictModel):
    id: str
    domain: FailureDomain
    status: PlatformHealthStatus


class QuotaSummary(StrictModel):
    configured: bool
    requests_remaining: int | None = Field(default=None, ge=0)
    active_jobs: int = Field(default=0, ge=0)
    queued_jobs: int = Field(default=0, ge=0)


class PlatformStatusResponse(StrictModel):
    source: Literal["LogiFlow"] = "LogiFlow"
    synthetic: Literal[True] = True
    run_id: UUID | None = None
    last_window_at: datetime | None = None
    lag_seconds: float | None = Field(default=None, ge=0)
    status: PlatformHealthStatus
    components: list[ComponentStatus] = Field(default_factory=list)
    quota: QuotaSummary

    @field_validator("last_window_at")
    @classmethod
    def _utc_last_window(cls, value: datetime | None) -> datetime | None:
        return ensure_utc(value) if value is not None else None


class SignalSummary(StrictModel):
    signal_id: UUID
    source_run_id: UUID
    component_id: str
    metric_name: str
    window_start: datetime
    window_end: datetime
    observed: float
    baseline: float | None = None
    classification: SignalClassification
    severity: Severity
    reason_code: str

    @field_validator("window_start", "window_end")
    @classmethod
    def _utc_times(cls, value: datetime) -> datetime:
        return ensure_utc(value)


class IncidentSummary(StrictModel):
    incident_id: UUID
    signal: SignalSummary
    title: str
    state: IncidentState
    opened_at: datetime
    updated_at: datetime
    latest_investigation_id: UUID | None = None

    @field_validator("opened_at", "updated_at")
    @classmethod
    def _utc_times(cls, value: datetime) -> datetime:
        return ensure_utc(value)


class UsageSummary(StrictModel):
    provider_mode: ProviderMode
    model_id: str
    prompt_version: str
    requests: int = Field(ge=0)
    tool_calls: int = Field(ge=0)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    time_ms: int = Field(ge=0)


class InvestigationSummary(StrictModel):
    investigation_id: UUID
    incident_id: UUID
    attempt: int = Field(ge=1)
    state: InvestigationState
    queued_at: datetime
    started_at: datetime | None = None
    ended_at: datetime | None = None
    termination_code: str | None = None
    provider_mode: ProviderMode
    usage: UsageSummary
    report_available: bool

    @field_validator("queued_at", "started_at", "ended_at")
    @classmethod
    def _utc_times(cls, value: datetime | None) -> datetime | None:
        return ensure_utc(value) if value is not None else None


class EvidenceSummary(StrictModel):
    evidence_id: UUID
    call_id: UUID
    fact_kind: str
    source_system: str
    source_run_id: UUID
    component_id: str | None = None
    window_start: datetime | None = None
    window_end: datetime | None = None
    retrieved_at: datetime
    as_of: datetime
    complete: bool
    validity: EvidenceValidity
    source_group: str
    summary: str
    sha256: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    truncated: bool

    @field_validator("window_start", "window_end", "retrieved_at", "as_of")
    @classmethod
    def _utc_times(cls, value: datetime | None) -> datetime | None:
        return ensure_utc(value) if value is not None else None


class RootCauseClaim(StrictModel):
    component_id: str
    mechanism_code: str
    statement: str
    claim_ids: list[UUID] = Field(min_length=1)
    symptom_metric_id: UUID | None = None
    confidence_score: int | None = Field(default=None, ge=0, le=100)


class CausalChainStep(StrictModel):
    from_component: str
    to_component: str
    relation: CausalRelation
    claim_ids: list[UUID]
    status: CausalStepStatus


class AlternativeHypothesis(StrictModel):
    hypothesis_id: UUID
    statement: str
    status: HypothesisStatus
    support_ids: list[UUID]
    contradiction_ids: list[UUID]


class ConfidenceSummary(StrictModel):
    score: int = Field(ge=0, le=100)
    band: ConfidenceBand
    kind: Literal["heuristic"] = "heuristic"
    breakdown: dict[str, Any] = Field(default_factory=dict)
    explanation: str


class ObservedFactRef(StrictModel):
    claim_id: UUID
    evidence_ids: list[UUID] = Field(min_length=1)


class DiagnosisReport(StrictModel):
    """Host-produced validated final investigation report (Blueprint §G5)."""

    schema_version: Literal["1"] = "1"
    investigation_id: UUID
    signal_id: UUID
    outcome: DiagnosisOutcome
    domain: FailureDomain
    severity: Severity
    root_cause: RootCauseClaim | None = None
    additional_root_causes: list[RootCauseClaim] = Field(default_factory=list, max_length=1)
    residual_anomalies: list[dict[str, Any]] = Field(default_factory=list)
    diagnosis_scope: Literal["trigger_only", "partial", "captured_anomalies_accounted"] = (
        "trigger_only"
    )
    causal_chain: list[CausalChainStep] = Field(default_factory=list)
    alternatives: list[AlternativeHypothesis] = Field(default_factory=list)
    confidence: ConfidenceSummary
    missing_evidence: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    observed_facts: list[ObservedFactRef] = Field(default_factory=list)
    usage: UsageSummary


class VerificationDetail(StrictModel):
    investigation_id: UUID
    verification_state: Literal["unverified", "evaluated"]
    verification_id: UUID | None = None
    result: dict[str, Any] | None = None


class TraceEvent(StrictModel):
    seq: int = Field(ge=0)
    occurred_at: datetime
    event_type: TraceEventType
    payload: dict[str, Any] = Field(default_factory=dict)

    @field_validator("occurred_at")
    @classmethod
    def _utc_occurred(cls, value: datetime) -> datetime:
        return ensure_utc(value)


class RetryInvestigationRequest(StrictModel):
    reason: Literal["operator_retry"]


class RetryInvestigationResponse(StrictModel):
    investigation_id: UUID
    state: Literal["queued"] = "queued"
