# Don Mango

Discounts and promotions finder: filter by your payment methods, track which banks pay back best

**Stack:** FastAPI · SQLModel · Neon Postgres · dlt · dbt-postgres · Vue 3 + TypeScript + Tailwind · deployed on Vercel

## Requirements
- [uv](https://docs.astral.sh/uv/) (manages Python 3.12 automatically)
- Node 22+ and [pnpm](https://pnpm.io/) 10+
- [Neon CLI](https://neon.com/docs/cli) (`neon`) and [Vercel CLI](https://vercel.com/docs/cli) (`vercel`)
- make

## Quick start
```bash
make install
neon link                     # pick or create the Neon project
neon checkout dev --create    # dev branch; writes DATABASE_URL(_UNPOOLED) to .env
make dev                      # API http://localhost:8000/docs · UI http://localhost:5173
```
Open the UI, create a pipeline with the `example` source, click **Run**, and look at the result on the **Data** page.

## Tests
```bash
make test-db                  # once: Neon `test` branch; add the printed TEST_DATABASE_URL to .env
make test                     # pytest (against the test branch) + vitest
make lint                     # ruff + mypy + typecheck + prettier
```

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
