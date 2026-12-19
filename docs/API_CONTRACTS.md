# API v1 Contracts (Frozen at Phase 01)

Authoritative specification: Phase 00 Master Technical Blueprint §G5 and §J.

The machine-readable snapshot is stored in [`docs/openapi_v1.json`](openapi_v1.json) and checked for drift via:

```bash
make contracts-check
```

## Implemented Endpoints (Phase 01)

| Method & Path | Purpose | Status Codes |
|---|---|---|
| `GET /api/v1/health` | Process liveness only (never calls LLM provider) | `200` |
| `GET /api/v1/ready` | Honest dependency readiness (`metadata_db`, `source_db`, `provider_config`, `source_freshness`, `simulator`) | `200` ready, `503` degraded |

## Frozen Future Contracts (Defined, NOT Yet Implemented)

All schemas below are defined in `backend/custodian/api/schemas.py` with `extra="forbid"`, UUID identifiers, timezone-aware UTC RFC3339 timestamps, and explicit enums:

- `Page<T>`
- `ErrorResponse`
- `PlatformStatusResponse`
- `SignalSummary`
- `IncidentSummary`
- `InvestigationSummary`
- `EvidenceSummary`
- `DiagnosisReport` (separates `observed_facts` from inferred `root_cause`, includes `confidence.kind = "heuristic"`)
- `TraceEvent`
- `RetryInvestigationRequest` / `RetryInvestigationResponse`

Unimplemented endpoints (`GET /api/v1/incidents`, etc.) return structured `404 not_found` responses and never emit fabricated data.

## Phase 02 compatible readiness behavior

The frozen OpenAPI schemas and endpoint summaries remain unchanged. Health retains its frozen `phase-01` contract literal. Readiness now queries actual metadata structures and source pipeline history. Simulator and freshness checks report unconfigured, unavailable or ok. Pipeline age is bounded by the greater of ninety seconds or twice its observed bucket duration. Missing views, failed database access and stale processing produce HTTP 503. Provider configuration also contributes to degraded HTTP status. The feature lists now include the implemented Phase 02 database and simulator capabilities. The frontend displays the current implementation phase separately.
