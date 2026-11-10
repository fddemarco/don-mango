import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import get_engine

router = APIRouter(tags=["health"])
log = logging.getLogger(__name__)


class Health(BaseModel):
    status: str
    database: str


@router.get("/health")
def health() -> Health:
    """Liveness plus a round trip to Postgres (wakes a scaled-to-zero Neon compute)."""
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
    except (SQLAlchemyError, RuntimeError) as exc:
        log.exception("database_unavailable")
        raise HTTPException(503, "Database unavailable") from exc
    return Health(status="ok", database="ok")
