.PHONY: setup up down test-backend test-frontend test-e2e lint typecheck build contracts-check secret-scan check live-smoke

PYTHON ?= backend/.venv/bin/python
PYTEST ?= backend/.venv/bin/pytest
RUFF ?= backend/.venv/bin/ruff
MYPY ?= backend/.venv/bin/mypy

setup:
	cd backend && uv venv --python python3.12 .venv && uv pip install --python .venv/bin/python -e ".[dev]"
	npm --prefix frontend ci --no-audit --no-fund
	@echo "Setup complete. Copy .env.example to .env and fill local values."

up:
	python3 scripts/setup_local.py

down:
	docker compose down

lint:
	cd backend && .venv/bin/ruff check custodian logiflow tests

typecheck:
	cd backend && .venv/bin/mypy custodian logiflow
	npm --prefix frontend run typecheck

test-backend:
	cd backend && .venv/bin/pytest tests/unit tests/security -q

test-frontend:
	npm --prefix frontend run test

build:
	npm --prefix frontend run build

contracts-check:
	$(PYTHON) scripts/export_openapi.py --check

secret-scan:
	$(PYTHON) scripts/secret_scan.py

test-e2e:
	npm --prefix e2e run test:e2e

# Complete local static/unit/frontend verification gate (no live Gemini API calls)
check: lint typecheck test-backend test-frontend build contracts-check secret-scan
	@echo "Local automated checks passed."

# Explicit opt-in live Gemini API smoke test (consumes real provider quota)
live-smoke:
	$(PYTHON) scripts/live_gemini_smoke.py

migrate:
	docker compose run --rm migrate

seed:
	docker compose run --rm simulator python -m logiflow.simulator seed

test-postgres:
	scripts/test_postgres.sh

verify-source:
	docker compose exec -T api python -m logiflow.verify

check-phase02: check test-postgres

# Phase 03 has deterministic detection and read-only evidence, without provider calls.
check-phase03: check test-postgres

# Phase 04 deterministic provider mocks plus actual PostgreSQL. No live calls.
check-phase04: check test-postgres

verify-detector:
	docker compose exec -T api python -m custodian.monitor.service
