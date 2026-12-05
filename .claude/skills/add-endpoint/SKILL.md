---
name: add-endpoint
description: Add or change a FastAPI endpoint (route, models, tests) and regenerate the frontend's typed API client. Use for any backend API change.
---

# Add an API endpoint

1. **Models** (`backend/app/models.py`):
   - Persisted resources: `<Name>Base(SQLModel)`, `<Name>(<Name>Base, table=True)` with an `id` primary key, `<Name>Create`, `<Name>Update` (all fields optional), and `<Name>Read(<Name>Base, ReadModel)` with `id: int`.
   - Timestamps: `timestamptz(default_factory=utcnow)`. Child rows: `Field(foreign_key="parent.id", ondelete="CASCADE")`.
   - Non-persisted responses: a plain pydantic `BaseModel` next to the router (see `routers/data.py`).
2. **Router** (`backend/app/routers/<name>.py`):
   ```python
   router = APIRouter(prefix="/<name>", tags=["<name>"])
   log = logging.getLogger(__name__)

   @router.get("")
   def list_<name>(session: Session = Depends(get_session)) -> list[<Name>Read]:
       rows = session.exec(select(<Name>).order_by(col(<Name>.id))).all()
       return [<Name>Read.model_validate(r) for r in rows]
   ```
   - Annotate every return type, because the OpenAPI schema and TS types come from it. Convert table rows to `*Read` explicitly.
   - Use sync `def`. Use `HTTPException(404, "...")` for missing rows.
   - Log notable events with fields: `log.info("<name>_created", extra={"id": row.id})`.
3. **Mount**: add the module to the router list in `backend/app/main.py`, if it's new.
4. **Test**: add a use-case test to `backend/tests/test_<name>.py` with the `client` fixture: create, read back, update, delete through the API, plus the error cases a user can hit (404, 409, 422). Test behavior through HTTP, not internals. Keep it to what adds value: one flow and the errors that matter. Mark it `@pytest.mark.slow` if it takes more than ~2s.
5. **Regenerate types**: `make gen-api`. This updates `frontend/src/lib/api/schema.d.ts`. For a short alias, add it in `frontend/src/lib/api/client.ts`, e.g. `export type Foo = Schemas["FooRead"]`.
6. While iterating, run only `uv run pytest tests/test_<name>.py`. Finish with `make lint test` (under 30s). Frontend typecheck errors usually mean callers need updating to the new schema.

New columns on existing tables aren't migrated. Locally, recreate the databases with `make db-reset && make db`; add Alembic once production data exists.
