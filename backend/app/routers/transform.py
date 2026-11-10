"""Builds the dbt project (backend/transform) in the Neon database."""

import threading

from dbt.contracts.results import RunExecutionResult
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.transform import run_dbt

router = APIRouter(prefix="/transform", tags=["transform"])

_running = threading.Lock()


class TransformResult(BaseModel):
    success: bool
    results: list[dict[str, str]]
    error: str | None = None


def build(select: str | None = None) -> TransformResult:
    if not _running.acquire(blocking=False):
        raise HTTPException(409, "A dbt run is already in progress")
    try:
        res = run_dbt("build", *(["--select", select] if select else []))
        executed = res.result.results if isinstance(res.result, RunExecutionResult) else []
        results = [{"node": r.node.unique_id, "status": str(r.status)} for r in executed]
        error = str(res.exception) if res.exception else None
        return TransformResult(success=res.success, results=results, error=error)
    finally:
        _running.release()


@router.post("/run")
def run_transform(select: str | None = None) -> TransformResult:
    return build(select)
