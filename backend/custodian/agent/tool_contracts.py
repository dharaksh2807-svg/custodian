"""Closed Phase 03 tool schemas. Run and cutoff are always supplied by the host."""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    field_validator,
    model_validator,
)

from custodian.monitor.catalog import MetricName

Component = Literal[
    "source_api", "raw_ingest", "contract_validate", "normalize_transform", "tracking_mart"
]
Stage = Literal["raw", "accepted", "eligible", "normalized", "shipments"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class WindowArgs(Contract):
    component_id: Component
    start_at: AwareDatetime
    end_at: AwareDatetime
    limit: int = Field(default=20, ge=1, le=200, strict=True)

    @field_validator("start_at", "end_at", mode="before")
    @classmethod
    def rfc3339(cls, value: object) -> object:
        if isinstance(value, datetime):
            return value
        if not isinstance(value, str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)", value
        ):
            raise ValueError("RFC3339 UTC timestamp required")
        return value

    @model_validator(mode="after")
    def window(self) -> WindowArgs:
        if self.start_at.utcoffset() != timedelta(0) or self.end_at.utcoffset() != timedelta(0):
            raise ValueError("timestamps must be UTC")
        if not timedelta(0) < self.end_at - self.start_at <= timedelta(minutes=30):
            raise ValueError("range must be positive and at most 30 minutes")
        return self


class MetricsArgs(WindowArgs):
    metric_names: list[MetricName] = Field(min_length=1, max_length=6)
    bucket_size: Literal[30] = 30


class RunsArgs(WindowArgs):
    limit: int = Field(default=20, ge=1, le=20, strict=True)
    status: Literal["succeeded", "partial", "failed"] | None = None


class CountsArgs(WindowArgs):
    stage_a: Stage
    stage_b: Stage


class QualityArgs(WindowArgs):
    limit: int = Field(default=20, ge=1, le=20, strict=True)
    rule_codes: list[Literal["contract", "duplicate", "sequence", "mapping"]] = Field(
        default=["contract", "duplicate", "sequence"], max_length=4
    )
    group_by: Literal["status", "rule", "component"] = "rule"


class LogsArgs(WindowArgs):
    limit: int = Field(default=20, ge=1, le=20, strict=True)
    levels: list[Literal["info", "warn", "error"]] = Field(default_factory=list, max_length=3)
    event_codes: list[Literal["batch_completed", "storage_error", "request_completed"]] = Field(
        default_factory=list, max_length=3
    )


class RequestsArgs(WindowArgs):
    limit: int = Field(default=50, ge=1, le=50, strict=True)
    status_class: Literal["success", "4xx", "429", "5xx"] | None = None


class ChangesArgs(WindowArgs):
    limit: int = Field(default=10, ge=1, le=10, strict=True)
    artifact_kind: Literal["contract", "transform", "config"] | None = None


class ContractsArgs(WindowArgs):
    selection: Literal["latest_finalized_windows"] = "latest_finalized_windows"
    limit: int = Field(default=3, ge=1, le=3, strict=True)


class DependenciesArgs(WindowArgs):
    direction: Literal["upstream", "downstream", "both"] = "both"
    max_depth: int = Field(default=3, ge=1, le=3, strict=True)


class SamplesArgs(WindowArgs):
    limit: int = Field(default=20, ge=1, le=20, strict=True)
    stage: Literal["raw", "normalized", "mart_history"]
    shipment_ref: UUID | None = None


class EvidenceArgs(Contract):
    evidence_id: UUID


ARGUMENTS: dict[str, type[Contract]] = {
    "get_metrics": MetricsArgs,
    "get_pipeline_runs": RunsArgs,
    "compare_counts": CountsArgs,
    "get_quality": QualityArgs,
    "get_logs": LogsArgs,
    "get_source_requests": RequestsArgs,
    "get_changes": ChangesArgs,
    "get_contracts": ContractsArgs,
    "get_dependencies": DependenciesArgs,
    "get_event_samples": SamplesArgs,
    "get_evidence": EvidenceArgs,
}


class MetricFact(Contract):
    kind: Literal["metric"] = "metric"
    metric_id: UUID
    name: MetricName
    component: Component
    start: datetime
    end: datetime
    value: float | None
    numerator: float | None
    denominator: float | None
    unit: str
    complete: bool
    missing: str | None
    pipeline_run_id: UUID


class RunFact(Contract):
    kind: Literal["run"] = "run"
    pipeline_run_id: UUID
    component_id: Component
    artifact_id: UUID
    bucket_start: datetime
    bucket_end: datetime
    status: Literal["succeeded", "partial", "failed"]
    input_count: int
    output_count: int
    rejected_count: int
    duplicate_count: int
    backlog_count: int
    duration_ms: int | None


class CountFact(Contract):
    kind: Literal["count"] = "count"
    pipeline_run_id: UUID
    upstream_count: int
    downstream_count: int
    distinct_count: int
    rejected_count: int
    duplicate_count: int
    backlog_count: int
    accepted_count: int
    filtered_or_unemitted_count: int
    delta: int
    expected_reconciliation: bool
    reported_window_output: int | None


class QualityFact(Contract):
    kind: Literal["quality"] = "quality"
    pipeline_run_id: UUID
    group: str
    rule_code: Literal["contract", "duplicate", "sequence"]
    component_id: Component | None = None
    total: int
    violations: int
    ratio: float | None
    sample_ids: list[UUID] = Field(default_factory=list)
    detail_codes: list[str] = Field(default_factory=list)
    first_violation_at: datetime | None = None


class MappingFact(Contract):
    kind: Literal["mapping"] = "mapping"
    record_id: UUID
    pipeline_run_id: UUID
    component_id: Component
    bucket_start: datetime
    bucket_end: datetime
    artifact_id: UUID
    contract_id: UUID
    contract_version: str
    authority_ref: str
    authority_role: Literal["bootstrap_owner"]
    issued_at: datetime
    valid_from: datetime
    expected_mapping: dict[str, str]
    expected_sha256: str
    observed_counts: dict[str, dict[str, int]]
    total: int = Field(ge=0)
    mismatch_count: int = Field(ge=0)
    first_violation_at: datetime | None


class LogFact(Contract):
    kind: Literal["log"] = "log"
    log_id: UUID
    occurred_at: datetime
    component_id: Component
    level: Literal["info", "warn", "error"]
    event_code: str
    sanitized_message: str
    untrusted_data: Literal[True] = True
    truncated: bool = False


class RequestFact(Contract):
    kind: Literal["requests"] = "requests"
    record_id: UUID | None = None
    first_429_at: datetime | None = None
    total: int
    statuses: dict[str, int]
    rate_429: float | None
    retries: int
    latency_ms: float | None
    sample_request_ids: list[UUID]


class ChangeFact(Contract):
    kind: Literal["change"] = "change"
    change_id: UUID
    effective_at: datetime
    component_id: Component
    previous_artifact_id: UUID | None
    artifact_id: UUID
    version: str
    sha256: str
    sanitized_diff: str | None
    truncated: bool = False
    previous_manifest: str | None = None
    previous_sha256: str | None = None


class ContractFact(Contract):
    kind: Literal["contract"] = "contract"
    record_id: UUID
    pipeline_run_id: UUID
    component_id: Component
    validator_id: Component
    bucket_start: datetime
    bucket_end: datetime
    change_id: UUID
    effective_at: datetime
    artifact_id: UUID
    previous_artifact_id: UUID | None
    producer_match_count: int = Field(ge=0)
    producer_manifest: str
    previous_manifest: str | None
    expected_schema: dict[str, dict[str, JsonValue]]
    expected_sha256: str
    total: int = Field(ge=0)
    rejected_count: int = Field(ge=0)
    mismatch_count: int = Field(ge=0)
    differences: dict[str, int]
    observed_types: dict[str, dict[str, int]]


class DependencyEdge(Contract):
    edge_id: UUID
    upstream_id: Component
    downstream_id: Component
    valid_from: datetime
    valid_to: datetime | None
    relation: str


class DependencyFact(Contract):
    kind: Literal["dependency"] = "dependency"
    nodes: list[Component]
    edges: list[DependencyEdge]
    path_candidates: list[list[Component]]


class SampleFact(Contract):
    kind: Literal["sample"] = "sample"
    record_id: UUID
    intake_id: UUID
    event_id: UUID
    shipment_ref: str
    event_at: datetime
    ingested_at: datetime
    status: str | None
    source_version: str
    status_data_type: str | None
    contract_data_type: str | None


Fact = Annotated[
    MetricFact
    | RunFact
    | CountFact
    | QualityFact
    | LogFact
    | RequestFact
    | ChangeFact
    | ContractFact
    | MappingFact
    | DependencyFact
    | SampleFact,
    Field(discriminator="kind"),
]


class SourceRef(Contract):
    views: list[str]
    query_template_id: str
    run_id: UUID
    component_id: Component | None
    start_at: datetime | None
    end_at: datetime | None
    cutoff_at: datetime
    record_ids: list[UUID]
    predicates: dict[str, JsonValue]


class ToolError(Contract):
    code: str
    message: str
    retryable: bool


class MetricCoverage(Contract):
    strategy: Literal["affected_preceding_spread_v1"] = "affected_preceding_spread_v1"
    matched_facts: int = Field(ge=0)
    omitted_facts: int = Field(ge=0)
    affected_complete: bool
    preceding_complete: bool
    # Coverage describes returned requested series only. Omitted/partial data proves no absence.
    recovery: Literal["narrow_time_and_metric_names"] = "narrow_time_and_metric_names"


class ToolResponse(Contract):
    schema_version: Literal["1"] = "1"
    security_flags: list[Literal["possible_prompt_injection"]] = Field(default_factory=list)
    call_id: UUID
    status: Literal["ok", "partial", "empty", "error"]
    evidence_ids: list[UUID]
    facts: list[Fact]
    source_refs: list[SourceRef]
    row_count: int = Field(ge=0, le=200)
    truncated: bool
    as_of: datetime
    error: ToolError | None = None
    coverage: MetricCoverage | None = None
