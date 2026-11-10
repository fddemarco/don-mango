---
name: run-dev
description: Start the app locally against a Neon dev branch, verify it works end-to-end, and debug common local issues (env, ports, stale types). Use when asked to run, smoke-test or debug the dev environment.
---

# Run & verify locally

## Start

- First time: `make install`, `neon link`, then `neon checkout dev --create`. This writes `DATABASE_URL` and `DATABASE_URL_UNPOOLED` for the `dev` branch to `.env`.
- Both servers: `make dev`. API at http://localhost:8000 (docs at `/docs`), UI at http://localhost:5173.
- When you start them yourself, run `make dev-api` and `make dev-web` as separate background processes, so you can read each one's logs. Logs are `key=value` text locally (`LOG_FORMAT=json` to match Vercel).

## Smoke test (API)

```bash
curl -s localhost:8000/api/health            # {"status":"ok","database":"ok"}
curl -s localhost:5173/api/health            # through the Vite proxy
make seed                                    # sample pipeline + run + dbt build
curl -s localhost:8000/api/insights/issuers  # six issuers, ranked
curl -s -X POST localhost:8000/api/promotions/search -H 'content-type: application/json' \
  -d '{"amount":50000,"wallet":[{"issuer":"Banco Norte","network":"visa","kind":"credit"}]}'
```

## Troubleshooting

| Symptom                                              | Fix                                                                                                                                                                           |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `DATABASE_URL is not set`                            | `neon checkout dev --create` (or `neon env pull`) to write `.env`                                                                                                             |
| `/api/health` returns 503                            | Check the log line `database_unavailable`. Usually a stale or wrong `.env` URL; run `neon env pull`. The first request after Neon scales to zero takes a few hundred ms more. |
| `Address already in use`                             | `lsof -i :8000` / `:5173`, or `make dev API_PORT=8001 WEB_PORT=5174`                                                                                                          |
| Frontend type errors after a backend change          | `make gen-api`                                                                                                                                                                |
| Errors after changing a table model (missing column) | Tables aren't migrated: `neon branches reset dev --parent` resets the dev branch                                                                                              |
| Want to inspect data by hand                         | `psql "$(neon connection-string dev)"`                                                                                                                                        |
