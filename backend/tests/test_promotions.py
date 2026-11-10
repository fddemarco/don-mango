"""Use cases: find promotions for my cards, see history, rank banks by what they pay back."""

from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.etl.sources import promotions_feed

TODAY = date.today()


def promo(external_id: str, issuer: str | None, **fields: Any) -> dict[str, Any]:
    return {
        "external_id": external_id,
        "title": f"Promo {external_id}",
        "merchant": "SuperAhorro",
        "category": "supermarket",
        "benefit_type": "percent_off",
        "discount_pct": 20,
        "cap_amount": 5000,
        "payment_methods": [{"issuer": issuer, "network": "visa", "kind": "credit"}],
        "valid_from": (TODAY - timedelta(days=9)).isoformat(),
        "valid_to": (TODAY + timedelta(days=20)).isoformat(),
        **fields,
    }


@pytest.fixture
def feed(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """What the fake provider currently publishes; tests edit it between runs."""
    published: list[dict[str, Any]] = []

    class Response:
        def raise_for_status(self) -> None:
            pass

        def json(self) -> Any:
            return {"data": list(published)}

    monkeypatch.setattr(promotions_feed.requests, "get", lambda url: Response())
    return published


def load(client: TestClient, pid: int) -> None:
    run = client.post(f"/api/pipelines/{pid}/run").json()
    assert run["status"] == "success", run["error"]
    build = client.post("/api/transform/run").json()
    assert build["success"], build


def feed_pipeline(client: TestClient) -> int:
    params = {"url": "https://bank.test/promos", "provider": "bank", "records_path": "data"}
    r = client.post(
        "/api/pipelines", json={"name": "bank", "source": "promotions_feed", "params": params}
    )
    return r.json()["id"]


def search(client: TestClient, **body: Any) -> list[dict[str, Any]]:
    r = client.post("/api/promotions/search", json=body)
    assert r.status_code == 200, r.text
    return r.json()


def test_empty_database_returns_no_results(client: TestClient) -> None:
    assert search(client) == []
    assert client.get("/api/insights/issuers").json() == []
    catalog = client.get("/api/promotions/catalog").json()
    assert catalog["issuers"] == [] and "supermarket" in catalog["categories"]


def test_filter_by_my_wallet_and_estimate_savings(
    client: TestClient, feed: list[dict[str, Any]]
) -> None:
    feed += [
        promo("norte-20", "Banco Norte"),
        promo("sur-30", "Banco Sur", discount_pct=30, cap_amount=2000),
        promo("any-visa", None, discount_pct=10, cap_amount=None, category="food"),
        promo("mango", "Mango", payment_methods=[{"issuer": "Mango", "kind": "wallet"}]),
        promo("cuotas", "Banco Norte", benefit_type="installments", discount_pct=None,
              installments=6),
        promo("expired", "Banco Norte", valid_to=(TODAY - timedelta(days=1)).isoformat()),
    ]  # fmt: skip
    load(client, feed_pipeline(client))

    all_titles = {p["title"] for p in search(client)}
    assert all_titles == {"Promo norte-20", "Promo sur-30", "Promo any-visa", "Promo mango",
                          "Promo cuotas"}  # fmt: skip

    my_visa = {"issuer": "Banco Norte", "network": "visa", "kind": "credit"}
    mine = search(client, wallet=[my_visa], amount=20000)
    # 20% of 20000 = 4000 (under the cap); any Visa: 10% uncapped = 2000; installments: 0.
    assert [(p["title"], p["estimated_savings"]) for p in mine] == [
        ("Promo norte-20", 4000),
        ("Promo any-visa", 2000),
        ("Promo cuotas", 0),
    ]
    assert search(client, wallet=[my_visa], category="food")[0]["title"] == "Promo any-visa"
    assert search(client, wallet=[{"issuer": "Mango", "kind": "wallet"}], q="mango")[0][
        "payment_methods"
    ] == [{"issuer": "Mango", "network": None, "kind": "wallet"}]
    assert search(client, wallet=[]) == []

    catalog = client.get("/api/promotions/catalog").json()
    assert catalog["issuers"] == ["Banco Norte", "Banco Sur", "Mango"]
    assert catalog["networks"] == ["visa"]


def test_withdrawn_promotions_stay_in_history_and_rank_banks(
    client: TestClient, feed: list[dict[str, Any]]
) -> None:
    pid = feed_pipeline(client)
    feed += [promo("norte", "Banco Norte"), promo("sur", "Banco Sur", discount_pct=5)]
    load(client, pid)

    # The provider withdraws Banco Norte's promotion and changes Banco Sur's terms.
    feed[:] = [promo("sur", "Banco Sur", discount_pct=10)]
    load(client, pid)

    assert [(p["title"], p["discount_pct"]) for p in search(client)] == [("Promo sur", 10)]
    raw = client.get("/api/data/tables/raw/promotions").json()
    assert len(raw["rows"]) == 3  # norte (retired), sur v1 (retired), sur v2 (current)

    ranking = client.get("/api/insights/issuers", params={"days": 30, "amount": 10000}).json()
    norte, sur = ranking
    # Norte paid 2000/day (20% of 10000) from valid_from until withdrawn today (9 days).
    assert norte["issuer"] == "Banco Norte" and norte["days_with_promotions"] == 9
    assert norte["avg_daily_savings"] == pytest.approx(2000 * 9 / 30)
    # Sur paid 500/day for 9 days, then 1000 today under the new terms.
    assert sur["issuer"] == "Banco Sur" and sur["days_with_promotions"] == 10
    assert sur["avg_daily_savings"] == pytest.approx((500 * 9 + 1000) / 30)

    monthly = client.get("/api/insights/issuers/monthly", params={"amount": 10000}).json()
    assert {m["issuer"] for m in monthly} == {"Banco Norte", "Banco Sur"}
    assert client.get("/api/insights/issuers", params={"category": "gym"}).json() == []


def test_sample_source_builds_a_ranking(client: TestClient) -> None:
    body = {"name": "sample", "source": "sample_promotions", "params": {"history_days": 60}}
    load(client, client.post("/api/pipelines", json=body).json()["id"])
    ranking = client.get("/api/insights/issuers").json()
    assert len(ranking) == 6
    assert ranking == sorted(ranking, key=lambda s: -s["avg_daily_savings"])
    assert search(client, amount=50000)
