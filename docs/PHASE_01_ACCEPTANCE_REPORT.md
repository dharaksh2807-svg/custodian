# CUSTODIAN — Phase 01 Acceptance Report

**Date:** 19 December 2026 (IST)  
**Owner:** Dharaksh Kataria  
**Local path:** `/Users/dharaksh/Projects/Custodian`  
**GitHub repository:** `https://github.com/dharaksh2807-svg/custodian` (private, `main`-only)  
**Phase status:** **PASS (Technical G01 Complete; Organizer & Registration Confirmations Pending)**

> This report records actual executed commands and outputs only. No results, quotas, or organizer confirmations have been fabricated.

## A. Executive Summary

- **Technical foundation:** All Phase 01 technical acceptance gates passed locally — clean greenfield repo (`main`), locked Python 3.12 & Node 22 dependencies, FastAPI backend, frozen v1 API contracts, minimal React/Vite/Tailwind foundation UI, PostgreSQL 18.7 container startup & health checks, live Dockerized SPA + API Playwright E2E smoke test, live Gemini API function-call round trip (`gemini-helium`), secret scan, and full static/unit/security checks.
- **Defects discovered and fixed during real verification:**
  1. `backend/custodian/api/errors.py`: Switched exception handler from `fastapi.HTTPException` to `starlette.exceptions.HTTPException` so unmatched 404 routes return the canonical `ErrorResponse` envelope.
  2. `backend/custodian/agent/provider.py`: Removed `tools=[tool_decl]` from the structured JSON follow-up turn and stripped `additionalProperties` from the Gemini `response_schema` payload (while preserving strict Pydantic `extra="forbid"` host validation).
  3. `compose.yaml`: Updated PostgreSQL 18 volume mount from `/var/lib/postgresql/data` to `/var/lib/postgresql` per the official PostgreSQL 18 Docker image requirement.
  4. `e2e/foundation.spec.ts`: Added `{ exact: true }` to `getByText("simulator")` to eliminate Playwright strict-mode collision with `synthetic_event_simulator_phase_02`.
- **Remaining non-code pending items:** Hackathon team registration confirmation and organizer confirmations (synthetic live data, hidden evaluation format, private repository judge access).

## B. Environment Verification

- Hardware: Apple M5 (`arm64`), 16 GB unified memory, macOS 26.5.2 (Build 25F84), 219 GiB free disk on `/`.
- Git: `2.55.0` (`Dharaksh Kataria <dharaksh2807@gmail.com>`).
- GitHub CLI: `2.106.1` (authenticated active account: `dharaksh2807-svg`, token redacted).
- Node.js / npm: `v22.23.2` / `10.9.8`.
- Python 3.12: `3.12.14` (`/opt/homebrew/bin/python3.12`).
- `uv`: `0.13.17` (`aarch64-apple-darwin`).
- Docker / Compose: `29.8.1` / `v5.5.1` (`aarch64`, 10 CPUs, ~7.75 GiB RAM allocated).
- Local `.env`: present, permissions `0600`, ignored by Git.

## C. Live Gemini API Evidence

- **Command:** `backend/.venv/bin/python scripts/live_gemini_smoke.py`
- **Exit status:** `0` (`PASS`)
- **Provider mode:** `live`
- **Verified model ID:** `gemini-helium` (present among 75 listed project models; `gemini-4-helium` and `gemini-4-hydrogen` also observed)
- **SDK version:** `google-genai==1.75.0`
- **Authentication:** `PASS`
- **Function-call round trip:** `PASS` (`get_smoke_test_metric` with `{"metric_name": "synthetic_health_ping"}` → local execution → structured JSON synthesis)
- **Validated structured output:** `{"metric_name": "synthetic_health_ping", "observed_value": 42.0, "unit": "ratio", "status": "ok"}`
- **Request count:** `2`
- **Observed latency:** `4781 ms`
- **Observed tokens:** `input_tokens=655`, `output_tokens=68`, `total_tokens=1028` (difference of `305` reflects internal/thinking tokens reported in total)
- **Account-specific RPM / TPM / RPD:** **UNKNOWN** (not exposed by API response metadata); conservative app default `GEMINI_DAILY_CAP=12` retained.
- **Billing / paid usage:** None activated.
- **Note:** Error-handling tests (invalid tool name, invalid args, timeout, 429, 401) were verified via deterministic mocks in Pytest, not by exhausting live quota.

## D. Test & Verification Results

| Command | Exit | Result | Mode |
|---|---:|---|---|
| `backend/.venv/bin/ruff check backend/custodian backend/logiflow backend/tests scripts` | 0 | All checks passed | static |
| `backend/.venv/bin/mypy --config-file backend/pyproject.toml backend/custodian backend/logiflow` | 0 | Success: no issues found in 11 source files | static |
| `backend/.venv/bin/pytest -c backend/pyproject.toml backend/tests/unit backend/tests/security -v` | 0 | 23 passed, 0 failed | mock/local |
| `backend/.venv/bin/python scripts/export_openapi.py --check` | 0 | Contract snapshot matches current schemas | static |
| `backend/.venv/bin/python scripts/secret_scan.py` | 0 | Secret scan passed: no credentials detected | static |
| `npm --prefix frontend run typecheck` | 0 | Clean (`tsc --noEmit`) | static |
| `npm --prefix frontend run test` | 0 | 4 passed, 0 failed (Vitest) | mock fetch |
| `npm --prefix frontend run build` | 0 | Built `dist/` (251.50 kB JS, 13.56 kB CSS, 316 ms) | build |
| `docker compose config -q` | 0 | Valid | static |
| `docker compose up --build -d` | 0 | `custodian-db-1` (PG 18.7 aarch64) healthy; `custodian-api-1` healthy on `127.0.0.1:8000` | live container |
| `docker compose exec -T db psql -U bootstrap_owner -d postgres -c "SELECT version();" -c "\l"` | 0 | PostgreSQL 18.7; `custodian` & `logiflow` DBs created | live container |
| `GET http://127.0.0.1:8000/api/v1/health` | 0 | HTTP `200` `{"status":"ok","version":"0.1.0","phase":"phase-01"}` | live container |
| `GET http://127.0.0.1:8000/api/v1/ready` | 0 | HTTP `503` honest `degraded` (`metadata_db`/`source_db` unconfigured, `simulator`/`source_freshness` not_implemented) | live container |
| `npm --prefix e2e run test:e2e` | 0 | 1 passed (655 ms) in Chromium headless against live Dockerized app | live browser |
| `docker compose down` | 0 | Clean shutdown of containers and internal network | live container |
| `backend/.venv/bin/python scripts/live_gemini_smoke.py` | 0 | `PASS` (2 requests, `gemini-helium`, 4781 ms) | live Gemini API |

## E. Security Verification

- Secret scan passed (`0` findings); `.env` excluded by `.gitignore` and `.dockerignore`, local mode `0600`.
- Zero API keys in frontend bundles, Docker build args, or CI workflows.
- PostgreSQL 18 has no published host port (`5432/tcp` internal bridge network only).
- API container bound to loopback only (`127.0.0.1:8000->8000/tcp`).
- Role-specific env boundaries enforced in `compose.yaml` (`LOGIFLOW_WRITER_DSN` scoped only to simulator placeholder).
- Log credential redaction verified by automated security tests.
- **Pending Phase 02:** actual PostgreSQL role grants (`custodian_reader`, `custodian_meta`, `logiflow_writer`), `observe` views, and live write-denial tests (`T09`). Read-only DB enforcement is **not claimed as proven** in Phase 01.

## F. Acceptance Gate G01 Matrix

| Requirement | Status | Evidence |
|---|---|---|
| Clean greenfield repository initialized | PASS | `/Users/dharaksh/Projects/Custodian`, `main` branch |
| Private repository visibility verified | PASS (at push) | Created as private `dharaksh2807-svg/custodian` |
| Main-only workflow established | PASS | `main` only; documented in `AGENTS.md` |
| Approved blueprint preserved | PASS | Exact SHA-256 copy at `docs/PHASE_00_MASTER_TECHNICAL_BLUEPRINT.md` |
| Exact dependency versions locked | PASS | `backend/requirements.lock`, `frontend/package-lock.json`, `e2e/package-lock.json` |
| Backend & frontend install cleanly | PASS | Python 3.12.14 arm64 + Node v22.23.2 |
| Backend starts & health/readiness verified | PASS | Docker `200 ok` + honest `503 degraded` |
| Frontend starts/builds & health UI tested | PASS | Vitest 4/4 + Vite build + Playwright Chromium 1/1 |
| PostgreSQL 18 starts & DB connectivity verified | PASS | PG 18.7 aarch64 healthy; `logiflow` & `custodian` present |
| Docker Compose config, build & shutdown | PASS | Built, started healthy, cleanly stopped |
| API contracts defined & drift-checked | PASS | `schemas.py` + `docs/openapi_v1.json` |
| Backend & frontend unit/security tests | PASS | 23/23 backend + 4/4 frontend |
| Minimal browser smoke test | PASS | Playwright Chromium 1/1 passed (655 ms) |
| Secret scan & no committed credentials | PASS | `scripts/secret_scan.py` exited 0 |
| Live Gemini authentication | PASS | Authenticated with `GEMINI_API_KEY` from local `.env` |
| Actual function-call round trip | PASS | `get_smoke_test_metric` called & executed |
| Structured provider response validated | PASS | Strict Pydantic `SmokeStructuredResponse` validated |
| Provider limits recorded | PASS | Conservative 12 req/day default; exact account RPM/TPM/RPD recorded unknown |
| CI workflow created | PASS | `.github/workflows/ci.yml` pushed to `main` (see final response for run ID/conclusion) |
| Documentation complete | PASS | `README.md`, `AGENTS.md`, `docs/*` |
| No unauthorized features or external resources | PASS | Zero paid services, zero deploys, no Phase 02+ logic |

## G. Cost and Resource Usage

- External expenditure: **₹0 / $0**.
- Live Gemini smoke requests used in Phase 01: `2` successful round-trip requests (plus 2 earlier diagnostic calls during schema fix = 4 total).
- Docker image builds & tests ran locally on Apple M5 16 GB.

## H. Pending Confirmations & Limitations

1. **Team registration:** Please confirm team registration is valid with the hackathon portal.
2. **Organizer rules:** Confirm synthetic continuously generated live data, hidden evaluation format, and private repository judge access.
3. **Provider quotas:** Exact account RPM/TPM/RPD remain unknown; conservative `12 req/day` cap stays in place until verified in Google AI Studio.
4. **DB privilege isolation:** Pending Phase 02 (`000_bootstrap_roles.sql` creates DBs only).

## I. Phase 02 Readiness

**Technical verdict:** **READY FOR PHASE 02** once team registration is confirmed and CI on `main` is verified green. Do **not** begin Phase 02 automatically.
