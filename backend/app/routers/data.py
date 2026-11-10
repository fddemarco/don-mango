"""Read-only browsing of the tables dlt (and dbt) load into Postgres."""

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import text

from app.db import get_engine

router = APIRouter(prefix="/data", tags=["data"])

# Schemas that hold app config or Postgres/Neon internals, not loaded data.
SYSTEM_SCHEMAS = ["public", "information_schema", "pg_catalog", "pg_toast", "neon_auth"]


class Table(BaseModel):
    schema_name: str
    table_name: str
    row_count: int


class Column(BaseModel):
    name: str
    type: str


class TablePreview(BaseModel):
    columns: list[Column]
    rows: list[list[Any]]


def _quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _is_internal(schema: str, table: str) -> bool:
    return table.startswith("_dlt") or schema.endswith("_staging")


@router.get("/tables")
def list_tables(include_internal: bool = False) -> list[Table]:
    with get_engine().connect() as conn:
        names = conn.execute(
            text(
                """
                SELECT table_schema, table_name FROM information_schema.tables
                WHERE table_type = 'BASE TABLE'
                  AND table_schema <> ALL(:system) AND table_schema NOT LIKE 'pg\\_%'
                ORDER BY table_schema, table_name
                """
            ),
            {"system": SYSTEM_SCHEMAS},
        ).all()
        tables = []
        for schema, table in names:
            if _is_internal(schema, table) and not include_internal:
                continue
            # Exact counts: fine for a template. For big tables switch to pg_class.reltuples.
            count = conn.execute(
                text(f"SELECT count(*) FROM {_quote(schema)}.{_quote(table)}")
            ).scalar_one()
            tables.append(Table(schema_name=schema, table_name=table, row_count=count))
    return tables


@router.get("/tables/{schema_name}/{table_name}")
def preview_table(
    schema_name: str, table_name: str, limit: int = Query(100, ge=1, le=1000)
) -> TablePreview:
    if schema_name in SYSTEM_SCHEMAS or schema_name.startswith("pg_"):
        raise HTTPException(404, "Table not found")
    with get_engine().connect() as conn:
        columns = [
            Column(name=name, type=type_)
            for name, type_ in conn.execute(
                text(
                    """
                    SELECT column_name, data_type FROM information_schema.columns
                    WHERE table_schema = :schema AND table_name = :table
                    ORDER BY ordinal_position
                    """
                ),
                {"schema": schema_name, "table": table_name},
            )
        ]
        if not columns:
            raise HTTPException(404, "Table not found")
        result = conn.execute(
            text(f"SELECT * FROM {_quote(schema_name)}.{_quote(table_name)} LIMIT :limit"),
            {"limit": limit},
        )
        rows = [list(r) for r in result]
    return TablePreview(columns=columns, rows=rows)
