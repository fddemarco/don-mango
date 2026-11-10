from fastapi.testclient import TestClient


def test_load_then_build_marts(client: TestClient) -> None:
    pid = client.post(
        "/api/pipelines", json={"name": "orders", "source": "example", "params": {"rows": 48}}
    ).json()["id"]
    assert client.post(f"/api/pipelines/{pid}/run").json()["status"] == "success"

    r = client.post("/api/transform/run").json()
    assert r["success"], r
    tables = {(t["schema_name"], t["table_name"]) for t in client.get("/api/data/tables").json()}
    assert ("marts", "daily_revenue") in tables
