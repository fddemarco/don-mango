"""SQLModel tables (`table=True`) and their Create/Update/Read schemas.

Tables are created on first database use (`app.db.get_engine`).
"""

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import ConfigDict
from sqlmodel import JSON, Column, DateTime, Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(UTC)


def timestamptz(**kwargs: Any) -> Any:
    """A `timestamptz` column, so values round-trip with their UTC offset."""
    return Field(sa_type=DateTime(timezone=True), **kwargs)


class ReadModel(SQLModel):
    """Base for `*Read` response models.

    Fields with defaults are always present in responses, so the OpenAPI schema marks
    them required, which gives non-optional TypeScript types.
    """

    # SQLModel annotates model_config with its own TypedDict; pydantic's ConfigDict is
    # what it accepts at runtime.
    model_config = ConfigDict(json_schema_serialization_defaults_required=True)  # type: ignore[assignment]


class PipelineBase(SQLModel):
    name: str = Field(index=True, unique=True)
    source: str = Field(description="Key in app.etl.registry.SOURCES")
    dataset: str = Field(default="raw", description="Postgres schema to load into")
    enabled: bool = True
    params: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))


class Pipeline(PipelineBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = timestamptz(default_factory=utcnow)


class PipelineCreate(PipelineBase):
    pass


class PipelineUpdate(SQLModel):
    name: str | None = None
    source: str | None = None
    dataset: str | None = None
    enabled: bool | None = None
    params: dict[str, Any] | None = None


class PipelineRead(PipelineBase, ReadModel):
    id: int
    created_at: datetime


class RunStatus(StrEnum):
    pending = "pending"
    running = "running"
    success = "success"
    failed = "failed"


class RunBase(SQLModel):
    pipeline_id: int = Field(foreign_key="pipeline.id", ondelete="CASCADE", index=True)
    status: RunStatus = RunStatus.pending
    started_at: datetime = timestamptz(default_factory=utcnow)
    finished_at: datetime | None = timestamptz(default=None)
    rows_loaded: int | None = None
    error: str | None = None


class Run(RunBase, table=True):
    id: int | None = Field(default=None, primary_key=True)


class RunRead(RunBase, ReadModel):
    id: int
