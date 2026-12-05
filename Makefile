.DEFAULT_GOAL := help
.PHONY: help install dev dev-api dev-web test test-api test-web db db-stop db-reset lint fmt gen-api build deploy deploy-prod dbt-build seed

API_PORT ?= 8000
WEB_PORT ?= 5173
export API_PORT

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

install: ## Install backend (uv) and frontend (pnpm) dependencies
	cd backend && uv sync
	cd frontend && pnpm install

dev: ## Run API and UI together (Ctrl+C stops both)
	@$(MAKE) -j2 --no-print-directory dev-api dev-web

dev-api: ## Run the FastAPI server with reload (DATABASE_URL from .env)
	cd backend && uv run uvicorn app.main:app --reload --port $(API_PORT)

dev-web: ## Run the Vite dev server (proxies /api to the API)
	cd frontend && pnpm dev --port $(WEB_PORT)

test: test-api test-web ## Run all tests

test-api: ## Backend tests (against TEST_DATABASE_URL, the local test database)
	cd backend && uv run pytest

test-web:
	cd frontend && pnpm test

db: ## Start the local Postgres (Docker) for dev and tests
	docker compose up -d --wait db

db-stop: ## Stop the local Postgres (keeps the data)
	docker compose stop db

db-reset: ## Delete the local Postgres data (dev and test databases)
	docker compose down -v

lint: ## Lint + typecheck everything
	cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy .
	cd frontend && pnpm lint

fmt: ## Format everything
	cd backend && uv run ruff check --fix . && uv run ruff format .
	cd frontend && pnpm format

gen-api: ## Regenerate the typed frontend API client from FastAPI's OpenAPI schema
	cd backend && uv run python -m scripts.export_openapi
	cd frontend && pnpm gen-api

build: ## Production build of the frontend
	cd frontend && pnpm build

deploy: ## Preview deployment on Vercel
	vercel deploy

deploy-prod: ## Production deployment on Vercel
	vercel deploy --prod

dbt-build: ## Run `dbt build` against DATABASE_URL_UNPOOLED
	cd backend && uv run python -m app.transform build

seed: ## Load the offline sample promotions (with history) and build the marts
	cd backend && uv run python -m app.seed
