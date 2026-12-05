---
name: add-dbt-model
description: Add or change a dbt model (staging/marts) in backend/transform/ that builds on dlt-loaded Postgres tables. Use for SQL transformations of loaded data.
---

# Add a dbt model

Layout: `backend/transform/models/sources.yml` declares the dlt-loaded tables. `staging/` holds 1:1 cleaned views (schema `staging`), and `marts/` holds business tables (schema `marts`).

1. **Declare the source** if it's new. In `backend/transform/models/sources.yml`, add the table under the matching schema. The schema is the pipeline's `dataset`, `raw` by default.
2. **Staging model** `backend/transform/models/staging/stg_<table>.sql`: rename, cast and dedupe only.
   ```sql
   select id as <entity>_id, ... from {{ source('raw', '<table>') }}
   ```
3. **Mart model** `backend/transform/models/marts/<name>.sql`: joins and aggregates over `{{ ref('stg_...') }}`.
4. **Tests**: add columns to the `schema.yml` next to the model, with `data_tests: [unique, not_null]` on keys.
5. **Run**:
   - With the API running: `curl -X POST localhost:8000/api/transform/run`, or `?select=<model>+` to build that model and everything downstream of it.
   - From the shell: `make dbt-build` (uses `DATABASE_URL_UNPOOLED` from `.env`).
   - In tests, `backend/tests/test_promotions.py` shows the flow (load with dlt, then `POST /api/transform/run`). Extend it with an assertion on the mart's rows if the model matters. dbt builds are slow: keep them to one or two `slow`-marked tests, and select only the model while iterating (`?select=<model>+`).
   - In production, Vercel Cron runs `dbt build` after the pipelines (`/api/cron/run-pipelines`).
6. Check the results in the UI's Data page. Mart tables show up under `marts.`; staging models are views and aren't listed.

Notes: this is Postgres SQL (dbt-postgres). Connection fields come from `DATABASE_URL_UNPOOLED` via `app/transform.py`; artifacts go to the system temp dir.
