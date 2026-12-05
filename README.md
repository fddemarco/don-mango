# Don Mango

Discounts and promotions finder: filter by your payment methods, track which banks pay back best

**Stack:** FastAPI · SQLModel · Neon Postgres · dlt · dbt-postgres · Vue 3 + TypeScript + Tailwind · deployed on Vercel

## Requirements

- [uv](https://docs.astral.sh/uv/) (manages Python 3.12 automatically)
- Node 22+ and [pnpm](https://pnpm.io/) 10+
- [Docker](https://docs.docker.com/get-docker/) with Compose (local Postgres for dev and tests)
- [Vercel CLI](https://vercel.com/docs/cli) (`vercel`) to deploy
- make

## Quick start

```bash
make install
cp .env.example .env          # points at the local Postgres
make db                       # local Postgres 17 in Docker (dev + test databases)
make dev                      # API http://localhost:8000/docs · UI http://localhost:5173
```

```bash
make seed                     # sample promotions with ~6 months of history, then dbt build
```

Open the UI: **Promotions** searches today's offers, **My wallet** stores your cards and wallets (in the browser), and **Best banks** ranks issuers by what they gave back historically. The admin links (Pipelines, Runs, Data, Status) manage the loads.

## How data stays current

- Every provider is a pipeline (`public.pipeline`) pointing at a dlt source. `promotions_feed` loads any JSON URL in the normalized shape (`backend/app/etl/promotions.py`); write a dedicated source for providers that need their own mapping.
- Vercel Cron runs all enabled pipelines daily, then `dbt build`.
- `raw.promotions` keeps SCD2 history per provider: changed and withdrawn promotions are versioned, never lost. `marts.promotion_days` turns that into a daily history for the rankings.

## Tests

```bash
make test                     # pytest (against the local test database) + vitest
make lint                     # ruff + mypy + typecheck + prettier
```

Development and tests run locally only, never against Neon or Vercel. `make db-stop` stops the database; `make db-reset` deletes its data.

## Deploy (Vercel + Neon)

1. `vercel link`, then add the **Neon** integration to the Vercel project (Storage → Neon). It sets `DATABASE_URL`/`DATABASE_URL_UNPOOLED` and creates a database branch for every preview deployment.
2. Set `CRON_SECRET` in the Vercel project (Vercel Cron sends it to `/api/cron/run-pipelines`).
3. `make deploy` (preview) or `make deploy-prod`. Or push to the connected Git repository.

`vercel.json` defines one project with two services: the static frontend and the FastAPI function, which serves `/api/*`.

## Project layout

```
backend/    FastAPI app, dlt sources (app/etl), dbt project (transform/), tests
frontend/   Vue 3 + Vite
vercel.json Vercel services, routing and cron
.claude/    Claude Code skills + auto-format hook (see CLAUDE.md)
```

## Template updates

This project was generated with Copier. To pull in template changes: `uvx copier update`.
