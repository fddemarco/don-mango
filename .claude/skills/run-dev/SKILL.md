---
name: run-dev
description: Start the app locally against the local Postgres (Docker), verify it works end-to-end, and debug common local issues (env, ports, stale types). Use when asked to run, smoke-test or debug the dev environment.
---

# Run & verify locally

## Start

- First time: `make install` and `cp .env.example .env`. Then `make db` starts the local Postgres (dev and test databases). Never point `.env` at Neon or another cloud database for development or debugging.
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

| Symptom                                              | Fix                                                                                                                        |
| ---------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `DATABASE_URL is not set`                            | `cp .env.example .env`                                                                                                     |
| `/api/health` returns 503                            | Check the log line `database_unavailable`. Usually the local database isn't running (`make db`) or `.env` has a wrong URL. |
| `Address already in use`                             | `lsof -i :8000` / `:5173`, or `make dev API_PORT=8001 WEB_PORT=5174`                                                       |
| Frontend type errors after a backend change          | `make gen-api`                                                                                                             |
| Errors after changing a table model (missing column) | Tables aren't migrated: `make db-reset && make db` recreates the local databases                                           |
| Want to inspect data by hand                         | `docker compose exec db psql -U postgres app`                                                                              |

## When you're done

Stop every server you started (`make dev`, `make dev-api`, `make dev-web`), including background processes, and `make db-stop` if you started the database. The user starts them again when needed.
