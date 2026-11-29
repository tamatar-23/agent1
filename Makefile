.PHONY: setup db-up db-down migrate dev-api dev-web test eval lint build

CONTAINER_CLI := $(shell command -v podman 2>/dev/null || command -v docker 2>/dev/null)

setup:
	python3 -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -e "backend[dev]"
	cd frontend && npm install

db-up:
	$(CONTAINER_CLI) compose -f compose.yml up -d postgres

db-down:
	$(CONTAINER_CLI) compose -f compose.yml down

migrate:
	cd backend && ../.venv/bin/alembic upgrade head

dev-api:
	cd backend && ../.venv/bin/uvicorn app.main:app --reload --port 8000

dev-web:
	cd frontend && npm run dev

test:
	cd backend && ../.venv/bin/pytest -v

eval:
	cd backend && ../.venv/bin/python -m app.eval.suite --assert-thresholds

lint:
	cd backend && ../.venv/bin/ruff check app tests
	cd frontend && npm run typecheck

build:
	cd frontend && npm run build
