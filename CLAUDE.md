# Don Mango

Discounts and promotions finder: filter by your payment methods, track which banks pay back best

Stack (cloud-first: Vercel + Neon):

- **backend/**: FastAPI (Python 3.12, uv), SQLModel on Neon Postgres, dlt pipelines, dbt-postgres project in `backend/transform/`
- **frontend/**: Vue 3 + Vite + TypeScript + Tailwind v4
- **vercel.json**: one Vercel project with two services: `web` (static frontend) and `api` (FastAPI function), with `/api/*` routed to `api`, plus a daily Vercel Cron

## Product

Find discounts and promotions (supermarkets, food, gym, events, transport, travel, fuel, shopping), filtered by the payment methods the user has, with the estimated saving for a purchase amount. Plus a historical ranking of which banks and wallets give back the most.

- **Promotions** (`/`): `POST /api/promotions/search` over `marts.promotions_current`: category, text, day (respects days of week), `amount` (estimated savings honoring cap and minimum purchase) and `wallet` (payment-method match).
- **My wallet** (`/wallet`): the user's payment methods, stored in the browser (`frontend/src/lib/wallet.ts`). There are no user accounts yet.
- **Best banks** (`/banks`): `GET /api/insights/issuers` (+ `/monthly`) over `marts.promotion_days`.

## Data model

- Every source yields `PromotionRecord` (`backend/app/etl/promotions.py`) through `promotions_resource`, into **`raw.promotions`**. Promotion pipelines must use dataset `raw`.
- `raw.promotions` is dlt **scd2** history with `merge_key="provider"`. Each run is a full snapshot of one provider. Changed terms create a new row version; withdrawn promotions are retired (`_dlt_valid_to`), never deleted. Other providers' rows are untouched.
- A payment method is `{issuer, network, kind}`; `null` means any. A promotion matches a wallet entry when each of its non-null fields equals the entry's.
- dbt: `staging.stg_promotions` (one row per version), `marts.promotions_current` (listed and not ended), `marts.promotion_days` (one row per day × version × payment method over the last `history_days`, the history behind the rankings).
- Ranking metric: for each day, the issuer's best saving on a typical purchase (`amount`), averaged over the window, with days without promotions counting as 0. SQL lives in `backend/app/marts.py` (`SAVINGS_SQL`).
- Sources: `sample_promotions` (offline, deterministic, fictional banks; `history_days` back-fills history) and `promotions_feed` (a JSON URL already in the normalized shape). Add a real provider with the `add-pipeline` skill.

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
- `GET /api/cron/run-pipelines` (Vercel Cron, daily, `Authorization: Bearer $CRON_SECRET`) runs every enabled pipeline, then `dbt build`. That is what keeps promotions current and grows the history.
- `/api/data/*` browses the loaded tables read-only.
- `POST /api/transform/run` runs `dbt build` in-process against the same database.

## Observability

- Logs are structured (`app/observability.py`): JSON on Vercel, `key=value` text locally. Every line carries a `request_id` (Vercel's `x-vercel-id` when present, also returned as `x-request-id`).
- Each request logs one `request` event with `method`, `path`, `status` and `duration_ms`.
- Log events by name with fields: `log.info("thing_happened", extra={"id": 1})`. Don't interpolate values into the message.
- `GET /api/health` round-trips to Postgres and returns 503 when the database is unreachable.

## Commands

| Task                                 | Command                                             |
| ------------------------------------ | --------------------------------------------------- |
| Install deps                         | `make install`                                      |
| Neon dev branch -> `.env`            | `neon link`, then `neon checkout dev --create`      |
| Run API (:8000) + UI (:5173)         | `make dev`                                          |
| Test database (Neon `test` branch)   | `make test-db`, then add the printed line to `.env` |
| All tests                            | `make test` (`make test-api` / `make test-web`)     |
| Lint + typecheck                     | `make lint` (ruff, mypy, vue-tsc, prettier)         |
| Format                               | `make fmt`                                          |
| Regenerate TS API types              | `make gen-api`                                      |
| Deploy (preview / production)        | `make deploy` / `make deploy-prod`                  |
| dbt build                            | `make dbt-build`                                    |
| Load sample promotions + build marts | `make seed`                                         |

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
