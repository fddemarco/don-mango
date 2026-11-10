# Don Mango

Discounts and promotions finder: filter by your payment methods, track which banks pay back best

Stack (cloud-first: Vercel + Neon):
- **backend/**: FastAPI (Python 3.12, uv), SQLModel on Neon Postgres, dlt pipelines, dbt-postgres project in `backend/transform/`
- **frontend/**: Vue 3 + Vite + TypeScript + Tailwind v4
- **vercel.json**: one Vercel project with two services: `web` (static frontend) and `api` (FastAPI function), with `/api/*` routed to `api`, plus a daily Vercel Cron

## Architecture

```
browser ──/api──▶ FastAPI (Vercel function) ──▶ Neon Postgres
                                                 public: app tables (SQLModel)
                                                 raw, …: tables loaded by dlt (one schema per pipeline dataset)
                                                 staging, marts: dbt models
```

- Connection strings come from the environment: `DATABASE_URL` (pooled, for requests) and `DATABASE_URL_UNPOOLED` (direct, for dlt/dbt loads and DDL). Locally, `neon checkout <branch>` writes them to `.env`. On Vercel, the Neon integration sets them and creates a database branch per preview deployment.
- Tables are created on first database use (`app/db.py`). There are no migrations yet; add Alembic once schemas need to evolve in production.
- A **pipeline** is a row in `public.pipeline`: `name`, `source` (a key in `backend/app/etl/registry.py`), `dataset` (target Postgres schema) and `params` (kwargs for the source factory).
- `POST /api/pipelines/{id}/run` runs dlt **inside the request** and returns the finished `Run`. Vercel doesn't guarantee work after the response, and functions are capped by `maxDuration` in `vercel.json` (300s). Move longer loads to Vercel Workflow or Queues.
- `GET /api/cron/run-pipelines` (Vercel Cron, `Authorization: Bearer $CRON_SECRET`) runs every enabled pipeline, then `dbt build`.
- `/api/data/*` browses the loaded tables read-only.
- `POST /api/transform/run` runs `dbt build` in-process against the same database.

## Observability

- Logs are structured (`app/observability.py`): JSON on Vercel, `key=value` text locally. Every line carries a `request_id` (Vercel's `x-vercel-id` when present, also returned as `x-request-id`).
- Each request logs one `request` event with `method`, `path`, `status` and `duration_ms`.
- Log events by name with fields: `log.info("thing_happened", extra={"id": 1})`. Don't interpolate values into the message.
- `GET /api/health` round-trips to Postgres and returns 503 when the database is unreachable.

## Commands

| Task | Command |
|---|---|
| Install deps | `make install` |
| Neon dev branch -> `.env` | `neon link`, then `neon checkout dev --create` |
| Run API (:8000) + UI (:5173) | `make dev` |
| Test database (Neon `test` branch) | `make test-db`, then add the printed line to `.env` |
| All tests | `make test` (`make test-api` / `make test-web`) |
| Lint + typecheck | `make lint` (ruff, mypy, vue-tsc, prettier) |
| Format | `make fmt` |
| Regenerate TS API types | `make gen-api` |
| Deploy (preview / production) | `make deploy` / `make deploy-prod` |
| dbt build | `make dbt-build` |

Run Python through uv (`cd backend && uv run ...`) and JS through pnpm (`cd frontend && pnpm ...`). Never use pip or npm.

## Rules

1. **After changing any API route or model, run `make gen-api`.** The frontend uses the generated types in `frontend/src/lib/api/schema.d.ts`. Never edit that file by hand.
2. Type everything: annotated Python signatures (mypy runs in `make lint`), `*Read` response models from `app/models.py`, and strict TypeScript.
3. Tests cover use cases, not implementation details. Backend tests drive the API end to end against a real Postgres (the Neon `test` branch; each test starts from an empty database). Frontend tests render pages with the API client mocked. Add a regression test with every bug fix. Run `make lint test` before calling a task done.
4. Keep it simple: no background threads or in-process state that must survive between requests (serverless). Configuration comes from env vars via `app/config.py`.
5. A hook auto-formats edited files (ruff for backend, prettier for frontend), so don't hand-format.

## Skills

Use these project skills (in `.claude/skills/`) for common tasks:
- `add-endpoint`: add an API endpoint
- `add-page`: add a UI page
- `run-dev`: start, verify and debug the app locally
- `add-pipeline`: add a new dlt source
- `add-dbt-model`: add a dbt model

See also `backend/CLAUDE.md` and `frontend/CLAUDE.md`.
