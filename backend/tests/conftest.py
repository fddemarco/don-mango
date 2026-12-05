"""Backend tests run against the local test database (`app_test` in compose.yaml), never
the dev database and never a cloud one.

    make db   # starts the local Postgres; TEST_DATABASE_URL comes from .env

Each test starts from an empty database: every non-system schema is dropped.
"""

import os
from collections.abc import Iterator

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from app import db
from app.config import PROJECT_DIR, get_settings

SYSTEM_SCHEMAS = ["information_schema", "pg_catalog", "pg_toast", "neon_auth"]


def _test_database_url() -> str | None:
    return os.environ.get("TEST_DATABASE_URL") or dotenv_values(PROJECT_DIR / ".env").get(
        "TEST_DATABASE_URL"
    )


def _reset(url: str) -> None:
    engine = create_engine(url)
    try:
        with engine.begin() as conn:
            schemas = conn.execute(
                text(
                    "SELECT nspname FROM pg_namespace "
                    "WHERE nspname <> ALL(:system) AND nspname NOT LIKE 'pg\\_%'"
                ),
                {"system": SYSTEM_SCHEMAS},
            ).scalars()
            for schema in list(schemas):
                conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
            conn.execute(text("CREATE SCHEMA public"))
    except OperationalError as exc:
        hint = "Can't reach TEST_DATABASE_URL. Is the local Postgres running (`make db`)?"
        pytest.fail(f"{hint}\n{exc}")
    finally:
        engine.dispose()


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    url = _test_database_url()
    if not url:
        pytest.fail("TEST_DATABASE_URL is not set (copy .env.example to .env)")
    _reset(url)
    for var in ("DATABASE_URL", "DATABASE_URL_UNPOOLED"):
        monkeypatch.setenv(var, url)
    monkeypatch.setenv("CRON_SECRET", "test-secret")
    get_settings.cache_clear()
    db.get_engine.cache_clear()

    from app.main import create_app

    with TestClient(create_app()) as c:
        yield c

    db.get_engine().dispose()
    get_settings.cache_clear()
    db.get_engine.cache_clear()
