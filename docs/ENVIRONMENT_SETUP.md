# Environment Setup Guide

## Current one-command path

Run `python3 scripts/setup_local.py` from the root with Docker and Compose running.
Fresh setup generates role-separated random credentials in a new mode-0600 `.env`.
Existing files remain byte-for-byte unchanged. The offline `--preserve-credentials`
upgrade verifies migration checksums and adds only unapplied migrations to existing
installations. It never alters an existing role password. Partial or elevated runtime
role sets fail closed. Fresh bootstrap and schema changes remain bootstrap-owner-only.
Automatic investigations are disabled for this startup, preserving quota. Readiness
waits are bounded. No volume deletion or reset forms part of this path.

The clean-install qualification used a separate `custodian-level1-install-check`
project at port 18080. Both first startup and repeat startup passed. This is local
clean-volume testing on the development machine. Independent second-machine testing
remains pending. Earlier machine profiles and bootstrap instructions below are
historical setup records.

## Historical verified local machine profile

- Platform: macOS 26.5.2, Apple Silicon (`arm64`, Apple M5, 16 GB unified memory)
- Available disk: 219 GiB free on `/`
- Git: `2.55.0`
- GitHub CLI (`gh`): `2.106.1` (authenticated account: `dharaksh2807-svg`)
- Node.js / npm: `v22.23.2` / `10.9.8`
- Python 3.12: `3.12.14` (`/opt/homebrew/bin/python3.12`)
- `uv`: `0.13.17` (`aarch64-apple-darwin`)
- Docker / Compose: `29.8.1` / `v5.5.1` (Docker.app installed; daemon not running during Phase 01 preflight)

The current image isolates API UID/GID 65532 from the enrolled local owner. Setup and
offline migrations reject that reserved UID as owner. The simulator remains UID 1000
to preserve existing state-volume permissions. Use `scripts/setup_local.py` for fresh
or additive setup and preserve the existing enrollment on upgrades.

## Local Configuration

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   chmod 600 .env
   ```
2. Replace every `replace_with_*` placeholder with unique random local passwords and (when running `make live-smoke`) your authorized Google AI Studio `GEMINI_API_KEY`.
3. Never commit `.env` or paste secrets into logs, issues, or frontend bundles.

## Database Role Separation Plan

| Role | Database | Purpose | Runtime Phase |
|---|---|---|---|
| `bootstrap_owner` | both | Offline schema/role bootstrap only | Phase 02 |
| `logiflow_writer` | `logiflow` | Simulator writer only (never passed to API) | Phase 02 |
| `custodian_reader` | `logiflow` | Curated `observe` view `SELECT` only | Phase 02 |
| `custodian_meta` | `custodian` | App-owned metadata read/write | Phase 02 |
| `independent_eval` | external | Held-out evaluation boundary | Phase 08 |

Phase 02 upgrades fresh and existing PostgreSQL volumes using `make migrate`. Set all role passwords and corresponding DSNs before startup. Each service receives only its own credentials. `make seed` initializes repeatable prehistory, and `make up` starts the continuous simulator with automatic initial history. No live Gemini key is required for Phase 02 verification. Existing local placeholder runtime credentials were replaced with generated local passwords, stored only in the ignored mode-0600 `.env`.

Run `make check-phase02` for static, regression and isolated real PostgreSQL tests. See `SIMULATOR_RUNBOOK.md` for controls, reviewer export and explicit stopped-run reset. Retention uses backpressure to preserve evidence. No Docker volume deletion is part of setup.

## Provider Budget Configuration

Defaults enforced by `backend/custodian/config.py`:

- `JOB_MAX_REQUESTS=8`
- `JOB_MAX_TOOLS=12`
- `JOB_TIMEOUT_SEC=300`
- `JOB_MAX_CONCURRENT=1`
- `JOB_MAX_QUEUE=3`
- `MAX_CONTEXT_TOKENS=24000`
- `MAX_OUTPUT_TOKENS=2000`
- `GEMINI_DAILY_CAP=12` (conservative default until account-specific quota is confirmed)
- `PROVIDER_MODE=mock` for automated tests and CI; `mock` is rejected when `APP_ENV=demo`.

## Historical Gemini smoke command

```bash
export GEMINI_API_KEY="..."   # or set in local .env
make live-smoke
```

This historical opt-in command is gated by the existing accounted provider budget.
A future live qualification requires an explicit bounded owner decision and fresh quota.
Groq/xAI standalone smoke scripts are disabled. The original continuation remains PAUSED.
The command makes real API calls against Google AI Studio, discovers available models, executes one deterministic local function-call round trip (`get_smoke_test_metric`), and validates the structured JSON response. It is excluded from `make check` and CI.

## Owner-approved investigation timeout amendment

New Phase 04 investigations use a 300-second maximum/default deadline and `PROVIDER_REQUEST_TIMEOUT_SEC=60`, clipped to remaining job time. Migration 009 preserves historical job limits and records immutable new-job timeout policy. Five seconds remain reserved for cancellation and terminal persistence. All request, tool, context, output, quota and demo limits are preserved. The scheduled live continuation requires complete offline qualification and actual owner runtime checks. See `INVESTIGATION_BUDGET_QUALIFICATION.md`.
