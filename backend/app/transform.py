"""Runs the dbt project in backend/transform against the Neon database.

CLI (what `make dbt-build` runs):  uv run python -m app.transform build [--select model+]
"""

import os
import sys
import tempfile
from pathlib import Path

from dbt.cli.main import dbtRunner, dbtRunnerResult
from sqlalchemy.engine import make_url

from app.config import BACKEND_DIR
from app.db import direct_database_url

TRANSFORM_DIR = BACKEND_DIR / "transform"
# Artifacts go to the temp dir: the source tree is read-only on Vercel.
SCRATCH_DIR = Path(tempfile.gettempdir()) / "dbt"


def _dbt_env() -> dict[str, str]:
    """Connection fields for profiles.yml (dbt-postgres takes fields, not a URL)."""
    url = make_url(direct_database_url())
    return {
        "DBT_PG_HOST": url.host or "localhost",
        "DBT_PG_PORT": str(url.port or 5432),
        "DBT_PG_USER": url.username or "",
        "DBT_PG_PASSWORD": url.password or "",
        "DBT_PG_DBNAME": url.database or "",
        "DBT_PG_SSLMODE": str(url.query.get("sslmode", "prefer")),
        "DBT_TARGET_PATH": str(SCRATCH_DIR / "target"),
        "DBT_LOG_PATH": str(SCRATCH_DIR / "logs"),
    }


def run_dbt(*args: str) -> dbtRunnerResult:
    os.environ.update(_dbt_env())
    return dbtRunner().invoke(
        [*args, "--project-dir", str(TRANSFORM_DIR), "--profiles-dir", str(TRANSFORM_DIR)]
    )


if __name__ == "__main__":
    sys.exit(0 if run_dbt(*(sys.argv[1:] or ["build"])).success else 1)
