"""Executes a configured pipeline with dlt and records the outcome as a Run.

Runs execute inside the request (no background tasks): on Vercel, work after the
response is not guaranteed to finish. Keep loads under the function's maxDuration
(vercel.json); for longer loads move this into Vercel Workflow or Queues.
"""

import logging
import tempfile
import time
import traceback
from pathlib import Path

import dlt
from sqlmodel import Session

from app.db import direct_database_url
from app.etl.registry import get_source
from app.models import Pipeline, Run, RunRead, RunStatus, utcnow

log = logging.getLogger(__name__)

# dlt's local state is a cache: it is restored from the destination when missing,
# so the ephemeral temp dir is fine locally and on Vercel.
PIPELINES_DIR = Path(tempfile.gettempdir()) / "dlt-pipelines"


def run_pipeline(session: Session, pipeline: Pipeline) -> RunRead:
    assert pipeline.id is not None, "pipeline must be saved before it runs"
    # Read what the load needs before committing: commit expires `pipeline`, and touching
    # it again would hold a transaction open (idle) for the whole load.
    pipeline_id, name, source = pipeline.id, pipeline.name, pipeline.source
    dataset, params = pipeline.dataset, pipeline.params
    run = Run(pipeline_id=pipeline_id, status=RunStatus.running)
    session.add(run)
    session.commit()
    start = time.perf_counter()

    try:
        dlt_pipeline = dlt.pipeline(
            pipeline_name=f"pipeline_{pipeline_id}",
            destination=dlt.destinations.postgres(credentials=direct_database_url()),
            dataset_name=dataset,
            pipelines_dir=str(PIPELINES_DIR),
        )
        dlt_pipeline.extract(get_source(source, params))
        counts = dlt_pipeline.normalize().row_counts
        dlt_pipeline.load()
        run.rows_loaded = sum(n for table, n in counts.items() if not table.startswith("_dlt"))
        run.status = RunStatus.success
    except Exception as exc:
        log.exception("pipeline_run_failed", extra={"pipeline": name})
        run.status = RunStatus.failed
        run.error = f"{exc}\n\n{traceback.format_exc()}"
    finally:
        run.finished_at = utcnow()
        session.commit()
        session.refresh(run)

    log.info(
        "pipeline_run_finished",
        extra={
            "pipeline": name,
            "run_id": run.id,
            "status": run.status,
            "rows_loaded": run.rows_loaded,
            "duration_ms": round((time.perf_counter() - start) * 1000, 1),
        },
    )
    return RunRead.model_validate(run)
