# CUSTODIAN

Evidence-verified, read-only agentic incident investigation platform being developed for the **IIT Madras × FedEx SMART Center Shaastra Hackathon 2027**.

> **Current status:** Phase 03 deterministic detection and secure investigation tools implemented. Acceptance evidence is in [`docs/PHASE_03_ACCEPTANCE_REPORT.md`](docs/PHASE_03_ACCEPTANCE_REPORT.md).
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

## Pending Phase 04+

- Autonomous Gemini investigation loop (Phase 04).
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
