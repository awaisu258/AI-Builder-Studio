SHELL := /bin/bash
.DEFAULT_GOAL := help

BACKEND_PYTHON := backend/.venv/bin/python
VITE_BIN := frontend/node_modules/.bin/vite

.PHONY: help install dev dev-backend dev-frontend test lint format format-check build check

help: ## Show available commands
	@awk 'BEGIN {FS = ":.*## "; printf "\nUsage: make <target>\n\n"} /^[a-zA-Z_-]+:.*## / {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)
	@echo

install: ## Install backend and frontend dependencies
	cd backend && uv sync
	cd frontend && npm install

$(BACKEND_PYTHON):
	cd backend && uv sync

$(VITE_BIN):
	cd frontend && npm install

dev: $(BACKEND_PYTHON) $(VITE_BIN) ## Run backend and frontend with hot reload (Ctrl+C stops both)
	@set -euo pipefail; \
	cleanup() { \
		trap - INT TERM EXIT; \
		kill "$$backend_pid" "$$frontend_pid" 2>/dev/null || true; \
		wait "$$backend_pid" "$$frontend_pid" 2>/dev/null || true; \
	}; \
	trap cleanup INT TERM EXIT; \
	(cd backend && exec .venv/bin/uvicorn app.main:app --reload --port 8000) & \
	backend_pid=$$!; \
	(cd frontend && exec node_modules/.bin/vite --host 127.0.0.1) & \
	frontend_pid=$$!; \
	echo "FastAPI:  http://127.0.0.1:8000  (docs: http://127.0.0.1:8000/docs)"; \
	echo "Frontend: http://127.0.0.1:5173"; \
	echo "Hot reload enabled. Press Ctrl+C to stop both."; \
	while kill -0 "$$backend_pid" 2>/dev/null && kill -0 "$$frontend_pid" 2>/dev/null; do \
		sleep 0.5; \
	done; \
	wait "$$backend_pid" 2>/dev/null || true; \
	wait "$$frontend_pid" 2>/dev/null || true

dev-backend: $(BACKEND_PYTHON) ## Run FastAPI only with hot reload
	cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000

dev-frontend: $(VITE_BIN) ## Run Vite frontend only with hot reload
	cd frontend && node_modules/.bin/vite --host 127.0.0.1

test: $(BACKEND_PYTHON) ## Run backend tests
	cd backend && uv run pytest

lint: $(BACKEND_PYTHON) $(VITE_BIN) ## Lint backend and frontend
	cd backend && uv run ruff check .
	cd frontend && npm run lint

format: $(BACKEND_PYTHON) ## Format backend code
	cd backend && uv run ruff format .

format-check: $(BACKEND_PYTHON) ## Check backend formatting
	cd backend && uv run ruff format --check .

build: $(VITE_BIN) ## Build the frontend
	cd frontend && npm run build

check: format-check lint test build ## Run formatting, lint, tests, and build
