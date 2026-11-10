# Backend (FastAPI on Vercel, Neon Postgres)

```
app/
  main.py          app factory (`app` is the Vercel entrypoint); routers mounted under /api
  config.py        Settings from env / ../.env: DATABASE_URL(_UNPOOLED), CORS_ORIGINS, LOG_*, CRON_SECRET
  db.py            SQLAlchemy engine (created lazily; creates missing tables) + get_session dependency
  observability.py structured logging + request id/timing middleware
  models.py        SQLModel tables + Create/Update/Read schemas (`*Read` extend `ReadModel`)
  routers/         one module per resource; each exposes `router`
  marts.py         SQL shared by endpoints that read dbt marts (savings estimate, readiness)
  seed.py          `make seed`: sample pipeline + run + dbt build
  routers/promotions.py  search current promotions (wallet filter, savings) + catalog
  routers/insights.py    issuer ranking and monthly trend
  etl/
    promotions.py  PromotionRecord (the contract every source yields) + scd2 promotions resource
    registry.py    SOURCES: source key -> dlt source factory
    sources/       sample_promotions (offline), promotions_feed (JSON URL)
    runner.py      runs a pipeline with dlt (Postgres destination) and records the Run
  transform.py     runs dbt against the database (`python -m app.transform build`)
transform/         dbt project: stg_promotions -> promotions_current, promotion_days
scripts/export_openapi.py   writes ../frontend/openapi.json (used by `make gen-api`)
tests/           pytest; the `client` fixture gives a TestClient on an empty test database
```

## Conventions

- Type every route's return value (`-> ThingRead`) and convert explicitly (`ThingRead.model_validate(row)`). FastAPI derives the OpenAPI schema from it, which feeds the frontend types. mypy runs in `make lint`.
- Use sync `def` routes. They run in a threadpool.
- Errors: `raise HTTPException(status, "message")`. The frontend shows `detail`.
- New router: create `app/routers/<name>.py` with `router = APIRouter(prefix="/<name>", tags=["<name>"])`, then add it to the list in `app/main.py`.
- New table: add a `table=True` model in `models.py`; it is created on first use. Foreign keys that own children use `ondelete="CASCADE"`. There are no migrations; add Alembic before changing tables that hold production data.
- Raw SQL: `sqlalchemy.text` with bound parameters (`:name`); for lists use `= ANY(:values)`. Quote identifiers explicitly.
- Logging: `log = logging.getLogger(__name__)`, then `log.info("event_name", extra={...})`. Fields become JSON keys on Vercel.
- Serverless: no in-memory state between requests and no work after the response.
- Endpoints that read `marts.*` check `marts_ready()` and return empty results before the first dbt build.
- Don't hold a session/transaction open across a dlt load or dbt build (see `etl/runner.py`, `routers/cron.py`).

## Tests

Tests are use-case flows through the HTTP API (`tests/test_*.py`) against a real Postgres: `TEST_DATABASE_URL` (env or `.env`), normally the Neon `test` branch from `make test-db`. Every non-system schema is dropped before each test, so never point it at a database you care about. Add a regression test with each bug fix.

## Commands (from backend/)

- `uv run pytest -q`, or `uv run pytest tests/test_health.py -k name`
- `uv run ruff check --fix . && uv run ruff format . && uv run mypy .`
- `uv add <pkg>` / `uv add --dev <pkg>`
