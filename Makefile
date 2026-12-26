.DEFAULT_GOAL := help

.PHONY: help setup setup-backend setup-frontend backend frontend dev test test-backend test-frontend lint build

help: ## List available commands
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-16s %s\n", $$1, $$2}'

setup: setup-backend setup-frontend ## Install backend and frontend dependencies

setup-backend: ## Install backend dependencies with uv
	cd backend && uv sync

setup-frontend: ## Install frontend dependencies with npm
	cd frontend && npm install

backend: ## Run the FastAPI dev server on http://localhost:8000
	cd backend && uv run uvicorn backend.main:api --reload --port 8000

frontend: ## Run the Vite dev server on http://localhost:5173
	cd frontend && npm run dev

dev: ## Run backend and frontend together (Ctrl+C stops both)
	@trap 'trap - INT TERM EXIT; kill 0' INT TERM EXIT; \
	$(MAKE) backend & \
	$(MAKE) frontend & \
	wait

test: test-backend test-frontend ## Run all backend and frontend tests

test-backend: ## Run backend tests
	cd backend && uv run pytest

test-frontend: ## Run frontend tests
	cd frontend && npm test

lint: ## Lint the frontend
	cd frontend && npm run lint

build: ## Build the frontend for production
	cd frontend && npm run build
