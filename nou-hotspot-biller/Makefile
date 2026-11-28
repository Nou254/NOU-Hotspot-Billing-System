SHELL := /bin/bash
BACKEND := backend
ROOT := $(CURDIR)
PY := $(BACKEND)/.venv/Scripts/python.exe
ifeq ($(OS),)
PY := $(BACKEND)/.venv/bin/python
endif
UV := uv run --project $(BACKEND)

.DEFAULT_GOAL := help

.PHONY: help setup env preflight dev dev-full api mocks frontends worker beat \
        db-create migrate seed time-travel screenshots reset-db \
        test test-unit test-integration lint typecheck docker-up docker-down \
        clean

help: ## Show the available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-18s\033[0m %s\n", $$1, $$2}'

setup: ## Install backend (uv) and frontend (npm) dependencies
	cd $(BACKEND) && uv sync --extra dev
	corepack enable || true
	npm install

env: ## Create .env.local from the template
	test -f .env.local || cp .env.local.example .env.local
	@echo ".env.local ready"

preflight: ## Check ports, tools and configuration
	$(PY) $(BACKEND)/scripts/preflight.py || python $(BACKEND)/scripts/preflight.py

db-create: ## Create the local database and roles (idempotent)
	createdb nou_biller 2>/dev/null || echo "database already exists"
	psql -d nou_biller -f $(BACKEND)/scripts/init_db.sql

migrate: ## Apply shared migrations, then every tenant schema
	$(UV) alembic -c $(BACKEND)/alembic.ini upgrade head
	$(UV) $(BACKEND)/scripts/migrate_tenants.py

seed: ## Seed SafariNet and Mwangaza demo tenants
	$(UV) $(BACKEND)/scripts/seed_dev_data.py

dev: env ## Start API + mock providers + all five frontends (no Docker)
	$(UV) $(BACKEND)/scripts/preflight.py || true
	python $(ROOT)/scripts/dev_local.py

dev-full: env ## Start everything, including Celery workers and beat
	python $(ROOT)/scripts/dev_local.py --full

api: ## Run only the API with reload
	cd $(BACKEND) && uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

mocks: ## Run the three mock provider dashboards (9001–9003)
	python $(ROOT)/scripts/dev_local.py --only mocks

frontends: ## Run the five Next.js apps (3001–3005)
	python $(ROOT)/scripts/dev_local.py --only frontends

worker: ## Run a Celery worker on every queue
	cd $(BACKEND) && uv run celery -A nou.core.celery_app.celery_app worker -Q payments,provisioning,billing,notifications,reports,cleanup -l info

beat: ## Run the Celery beat scheduler
	cd $(BACKEND) && uv run celery -A nou.core.celery_app.celery_app beat -l info

time-travel: ## Move a tenant's billing clock: make time-travel days=7 tenant=safarinet
	$(UV) $(BACKEND)/scripts/time_travel.py --days $(or $(days),7) --tenant $(or $(tenant),safarinet) --scan

screenshots: ## Capture all D02 screens in both themes and breakpoints
	node screenshots/capture.mjs

reset-db: ## Drop and rebuild the demo data
	$(UV) $(BACKEND)/scripts/seed_dev_data.py --reset

test: ## Backend unit + integration tests and frontend tests
	cd $(BACKEND) && uv run pytest -m "unit or integration" && cd .. && npm test

test-unit: ## Fast backend tests
	cd $(BACKEND) && uv run pytest tests/unit -m unit

test-integration: ## Backend integration tests against local Postgres + Redis
	cd $(BACKEND) && uv run pytest tests/integration -m integration

lint: ## Python and TypeScript lint
	cd $(BACKEND) && uv run ruff check src scripts tests && cd .. && npm run lint

typecheck: ## mypy --strict and tsc --noEmit
	cd $(BACKEND) && uv run mypy src scripts && cd .. && npm run typecheck

docker-up: ## Optional: the Docker Compose stack
	docker compose up -d postgres redis

docker-down: ## Optional: stop the Docker Compose stack
	docker compose down --remove-orphans

clean: ## Remove build and test artefacts
	rm -rf node_modules apps/*/.next packages/*/node_modules screenshots/output
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf $(BACKEND)/.pytest_cache $(BACKEND)/.mypy_cache $(BACKEND)/.ruff_cache
