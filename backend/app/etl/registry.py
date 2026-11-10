"""Registry of available dlt sources.

A ``Pipeline`` row in Postgres references a source by its key here; its
``params`` dict is passed to the factory as keyword arguments. Promotion sources load
``promotions`` into the pipeline's dataset, which must be ``raw`` (dbt reads
``raw.promotions``).
"""

from collections.abc import Callable
from typing import Any

from app.etl.sources.promotions_feed import promotions_feed_source
from app.etl.sources.sample_promotions import sample_promotions_source

SOURCES: dict[str, Callable[..., Any]] = {
    "sample_promotions": sample_promotions_source,
    "promotions_feed": promotions_feed_source,
}


def get_source(key: str, params: dict[str, Any]) -> Any:
    try:
        factory = SOURCES[key]
    except KeyError:
        raise ValueError(f"Unknown source {key!r}. Available: {sorted(SOURCES)}") from None
    return factory(**params)
