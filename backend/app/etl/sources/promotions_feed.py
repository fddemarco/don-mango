"""Generic JSON feed of promotions already in the normalized `PromotionRecord` shape.

The quickest way to plug in a real provider: publish (or scrape into) a JSON document
with a list of records and point a pipeline at it. Sources that need their own mapping
(a bank's API, an HTML page) should get their own module that yields `PromotionRecord`s
through `promotions_resource`, like `sample_promotions.py`.

Pipeline params: {"url": "...", "provider": "my-bank", "records_path": "data.promos"}
"""

from collections.abc import Iterator
from typing import Any

import dlt
from dlt.sources.helpers import requests

from app.etl.promotions import promotions_resource


def _dig(document: Any, path: str | None) -> list[dict[str, Any]]:
    for key in (path or "").split("."):
        if key:
            document = document[key]
    if not isinstance(document, list):
        raise ValueError(f"Expected a list of promotions at {path or 'the document root'}")
    return document


@dlt.source(name="promotions_feed")
def promotions_feed_source(url: str, provider: str, records_path: str | None = None) -> Any:
    def records() -> Iterator[dict[str, Any]]:
        response = requests.get(url)
        response.raise_for_status()
        for record in _dig(response.json(), records_path):
            # The pipeline owns the partition: a feed can't write another provider's rows.
            yield {**record, "provider": provider}

    return promotions_resource(records())
