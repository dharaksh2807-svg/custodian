# CUSTODIAN

Evidence-verified, read-only agentic incident investigation platform being developed for the **IIT Madras × FedEx SMART Center Shaastra Hackathon 2027**.

> Phase 04 G04 remains PARTIAL with T02 accepted. The owner-approved 4,096-token synthesis/repair ceiling passed 141 unit/security tests, 169 PostgreSQL tests, four frontend tests and Playwright. T01 awaits sufficient fresh verified quota on the selected `alternative_3`. The post-reset continuation is scheduled for 21 December 2026 at 13:45 IST. See the [complete acceptance report](docs/PHASE_04_ACCEPTANCE_REPORT.md).
> **Synthetic data disclosure:** The monitored LogiFlow platform (Phase 02+) uses entirely synthetic logistics telemetry. No real customer data or proprietary FedEx records are used.

## Scope & Architecture

Authoritative specification: [`docs/PHASE_00_MASTER_TECHNICAL_BLUEPRINT.md`](docs/PHASE_00_MASTER_TECHNICAL_BLUEPRINT.md).

- **Frontend:** React 19 + TypeScript + Vite (Node.js 22 LTS), Tailwind CSS v4, minimal UI primitives, Vitest, Playwright.
- **Backend:** Python 3.12, FastAPI, Pydantic v2, Uvicorn, psycopg 3, official Google Gen AI SDK (`google-genai`), Pytest, Ruff, mypy.
- **Database:** PostgreSQL 18 (local-first via Docker Compose, internal network only).
- **Agent architecture:** Custom bounded tool-calling interface (no agent framework, no vector DB, no remediation execution).
- **Git workflow:** Single developer (`Dharaksh Kataria`), private repository, `main`-only workflow.

## Implemented in Phase 01

- Repository layout aligned with Blueprint §M1.
- FastAPI app factory with lifespan, correlation IDs (`X-Request-ID`), structured JSON logging with credential redaction, safe error envelopes, CORS allowlist, and OpenAPI generation.
- `GET /api/v1/health` (liveness) and `GET /api/v1/ready` (honest dependency readiness reporting `503 degraded` when databases/provider are unconfigured or unavailable).
- Frozen API v1 Pydantic contracts (`docs/openapi_v1.json`) with strict unknown-field rejection, UTC RFC3339 timestamps, UUIDs, explicit enums, and contract drift checking.
- Minimal provider interface (`LLMProvider`), deterministic test provider (`MockProvider`), and live Gemini adapter (`GeminiLiveProvider`) with explicit opt-in smoke script.
- Minimal React + TypeScript + Vite foundation screen displaying real backend connectivity and Phase 01 vs Phase 02+ status.
- Docker Compose configuration with internal PostgreSQL network, role separation boundary plan, and isolated service environment boundaries.
- GitHub Actions CI workflow (`.github/workflows/ci.yml`) with zero live API calls.

## Implemented in Phase 02

- Checksummed migrations for both databases and restricted PostgreSQL roles.
- Continuous persisted logistics intake, transactional processing, fourteen curated observation views and independently reconciled metrics.
- Operator-only transformation/schema sample faults, recovery, volume control, retention backpressure and safe per-run reset.
- Real PostgreSQL integration/security CI and a sanitized read-only evidence export.

See [`docs/SIMULATOR_RUNBOOK.md`](docs/SIMULATOR_RUNBOOK.md), [`docs/LOGIFLOW_DATA_PLATFORM.md`](docs/LOGIFLOW_DATA_PLATFORM.md) and [`docs/DATABASE_SECURITY.md`](docs/DATABASE_SECURITY.md).

## Implemented in Phase 03

- Fourteen derived G2 metrics, twelve-window median/MAD baseline, persistence, severity, recovery, correlation and durable signal deduplication.
- Ten strictly typed read-only tools with scoped, sanitized, reproducible evidence and immutable investigation cutoff.
- Actual source throttling/queue recovery, duplicate intake with clean and broken aggregation paths, and status-mapping corruption.
- Five-second background detector and paginated `GET /api/v1/signals`. The operator can also run `make verify-detector`.

## Phase 04 investigation controls

The owner-approved input ceiling is 24,000 tokens per request, with a 60-second provider
timeout inside the 300-second investigation deadline. Gathering has a 2,000-token combined
output/thinking ceiling, with 4,096 for synthesis and its single repair. Complete-request packing, counting
policy and quota accounting are documented in `docs/OWNER_DEVELOPMENT.md`.

The local CLI accepts incident and investigation UUIDs. Each live request is reserved in
PostgreSQL before dispatch. Production retains its twelve-request daily configuration and
three-request reserve. Owner development uses a separate local OS-owner execution path
and shares provider capacity accounting and safeguards. Quota usage survives restarts.
See [`docs/OWNER_DEVELOPMENT.md`](docs/OWNER_DEVELOPMENT.md) for enrollment, verified
provider capacity, protected demo execution and manual credential selection.

```sh
docker compose exec -T api python -m custodian.cli quota
docker compose exec -T api python -m custodian.cli incidents
# Explicit detector poll when required. A competing poll returns status=busy.
docker compose exec -T api python -m custodian.monitor.service
# Verify the existing configured model through the provider. Consumes one request.
docker compose exec -T api python -m custodian.cli verify-model --live
# Replace the placeholder with a real detector-created incident UUID.
docker compose exec -T api python -m custodian.cli run --live --incident INCIDENT_UUID
docker compose exec -T api python -m custodian.cli show --job INVESTIGATION_UUID
docker compose exec -T api python -m custodian.cli cancel --job INVESTIGATION_UUID
make check-phase04
```

`incidents` reads persisted metadata and can run during detector polling. `enqueue --live`
accepts the same incident and an optional `--idempotency-key` UUID. `run --live --job`
executes an existing queued job. `--max-requests` can lower the per-job maximum of eight.
Source observations must be fresh and within the immutable job window. Expired observations
produce a bounded error. A retry creates a new attempt and retains prior attempts.

Set `PROVIDER_MODE=live` and `INVESTIGATION_ENABLED=true` to opt into the background
coordinator, after verifying the model and reviewing available quota. The coordinator runs
one investigation globally with at most three queued jobs. The default requires an explicit
CLI live trigger. Drafts retain unverified claim status pending Phase 05.

## Pending Phase 05+

- T01 live diagnosis and final Phase 04 closure remain pending. T02 has passed independent source review.
- Evidence verifier and heuristic confidence engine (Phase 05).
- Full investigation dashboard (Phase 06).
- DuckDB Time Machine replay (optional P1, disabled by default).
- Level 2 remediation recommendations / approval package (prohibited until qualification).

## Quick Commands

```bash
make setup            # Create backend venv + install locked frontend deps
make check-phase03    # Foundation, detector and tool checks plus isolated PostgreSQL acceptance
make check            # Run lint, mypy, backend/frontend tests, build, contract & secret scans
make live-smoke       # Explicit opt-in live Gemini API smoke test (requires GEMINI_API_KEY)
make up               # Start Docker Compose stack (requires running Docker daemon + .env)
make down             # Stop Docker Compose stack
make test-e2e         # Run Playwright foundation smoke test against running server
```

See [`docs/ENVIRONMENT_SETUP.md`](docs/ENVIRONMENT_SETUP.md) and [`docs/API_CONTRACTS.md`](docs/API_CONTRACTS.md) for details.
