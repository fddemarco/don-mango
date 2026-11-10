"""Fill a fresh database: create the `sample` pipeline, run it, build the marts.

CLI (what `make seed` runs):  uv run python -m app.seed
"""

import sys

from sqlmodel import Session, select

from app.db import get_engine
from app.etl.runner import run_pipeline
from app.models import Pipeline, RunStatus
from app.observability import configure_logging
from app.routers.transform import build

SAMPLE = Pipeline(name="sample", source="sample_promotions", dataset="raw")


def seed() -> bool:
    with Session(get_engine()) as session:
        pipeline = session.exec(select(Pipeline).where(Pipeline.name == SAMPLE.name)).first()
        if pipeline is None:
            pipeline = Pipeline.model_validate(SAMPLE)
            session.add(pipeline)
            session.commit()
            session.refresh(pipeline)
        if run_pipeline(session, pipeline).status != RunStatus.success:
            return False
    return build().success


if __name__ == "__main__":
    configure_logging()
    sys.exit(0 if seed() else 1)
