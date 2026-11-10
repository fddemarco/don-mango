"""Backend tests run against a dedicated Neon branch, never the dev database.

    make test-db   # creates the `test` branch and prints TEST_DATABASE_URL for .env

Each test starts from an empty database: every non-system schema is dropped.
"""

import os
from collections.abc import Iterator

import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app import db
from app.config import PROJECT_DIR, get_settings

SYSTEM_SCHEMAS = ["information_schema", "pg_catalog", "pg_toast", "neon_auth"]


def _test_database_url() -> str | None:
    return os.environ.get("TEST_DATABASE_URL") or dotenv_values(PROJECT_DIR / ".env").get(
        "TEST_DATABASE_URL"
    )


def _reset(url: str) -> None:
    engine = create_engine(url)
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
    engine.dispose()


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    url = _test_database_url()
    if not url:
        pytest.fail("TEST_DATABASE_URL is not set (run `make test-db`)")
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
