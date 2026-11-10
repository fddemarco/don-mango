"""Neon Postgres: app config, run history and loaded data in one database.

- `public` schema: SQLModel tables from `app/models.py`.
- one schema per pipeline `dataset` (default `raw`): tables loaded by dlt.
- `staging` and `marts`: dbt models.
"""

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine
from sqlmodel import Session, SQLModel, create_engine

from app.config import get_settings


def database_url() -> str:
    """Pooled connection string, for request traffic."""
    url = get_settings().database_url
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Run `neon checkout dev --create` to create a Neon dev "
            "branch and write its connection strings to .env."
        )
    return url


def direct_database_url() -> str:
    """Direct (unpooled) connection string, for bulk loads and DDL (dlt, dbt)."""
    return get_settings().database_url_unpooled or database_url()


@lru_cache
def get_engine() -> Engine:
    # pool_pre_ping: Neon scales idle computes to zero, which drops pooled connections.
    engine = create_engine(database_url(), pool_pre_ping=True)
    # Create missing tables on first use; this also covers serverless cold starts.
    from app import models  # noqa: F401  (register tables)

    SQLModel.metadata.create_all(engine)
    return engine


def get_session() -> Iterator[Session]:
    with Session(get_engine()) as session:
        yield session
