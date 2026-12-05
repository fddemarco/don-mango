"""Scheduled work, triggered by Vercel Cron (see `crons` in vercel.json)."""

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, col, select

from app.config import get_settings
from app.db import get_engine
from app.etl.runner import run_pipeline
from app.models import Pipeline, RunRead
from app.routers.transform import TransformResult, build

router = APIRouter(prefix="/cron", tags=["cron"])


class CronResult(BaseModel):
    runs: list[RunRead]
    transform: TransformResult | None = None


def verify_cron_secret(authorization: str | None = Header(default=None)) -> None:
    secret = get_settings().cron_secret
    if not secret or authorization != f"Bearer {secret}":
        raise HTTPException(401, "Unauthorized")


@router.get("/run-pipelines", dependencies=[Depends(verify_cron_secret)])
def run_enabled_pipelines() -> CronResult:
    """Run every enabled pipeline, then `dbt build`."""
    # The session ends before the dbt build, so no connection stays open during it.
    with Session(get_engine()) as session:
        enabled = select(Pipeline).where(col(Pipeline.enabled)).order_by(col(Pipeline.id))
        runs = [run_pipeline(session, p) for p in session.exec(enabled).all()]
    return CronResult(runs=runs, transform=build())
