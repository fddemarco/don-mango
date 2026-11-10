from fastapi.testclient import TestClient


def create_pipeline(client: TestClient, name: str, **fields: object) -> int:
    r = client.post("/api/pipelines", json={"name": name, "source": "example", **fields})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_configure_run_and_browse_data(client: TestClient) -> None:
    assert client.get("/api/pipelines/sources").json() == ["example"]
    pid = create_pipeline(client, "orders", params={"rows": 25})

    run = client.post(f"/api/pipelines/{pid}/run").json()
    assert run["status"] == "success", run["error"]
    assert run["rows_loaded"] == 25
    assert client.get("/api/runs", params={"pipeline_id": pid}).json() == [run]

    tables = client.get("/api/data/tables").json()
    assert tables == [{"schema_name": "raw", "table_name": "orders", "row_count": 25}]
    preview = client.get("/api/data/tables/raw/orders", params={"limit": 3}).json()
    assert len(preview["rows"]) == 3
    assert [c["name"] for c in preview["columns"]][:4] == ["id", "customer", "amount", "ordered_at"]

    # Re-running merges on the primary key instead of duplicating rows.
    client.patch(f"/api/pipelines/{pid}", json={"params": {"rows": 30}})
    assert client.post(f"/api/pipelines/{pid}/run").json()["rows_loaded"] == 30
    assert client.get("/api/data/tables").json()[0]["row_count"] == 30

    assert client.delete(f"/api/pipelines/{pid}").status_code == 204
    assert client.get(f"/api/pipelines/{pid}").status_code == 404
    assert client.get("/api/runs").json() == []


def test_invalid_configuration_is_rejected(client: TestClient) -> None:
    create_pipeline(client, "orders")
    duplicate = client.post("/api/pipelines", json={"name": "orders", "source": "example"})
    assert duplicate.status_code == 409
    unknown_source = client.post("/api/pipelines", json={"name": "x", "source": "nope"})
    assert unknown_source.status_code == 422

    disabled = create_pipeline(client, "off", enabled=False)
    assert client.post(f"/api/pipelines/{disabled}/run").status_code == 409

    # The data browser only exposes loaded data, not app tables.
    assert client.get("/api/data/tables/public/pipeline").status_code == 404
    assert client.get("/api/data/tables/raw/missing").status_code == 404


def test_cron_runs_enabled_pipelines(client: TestClient) -> None:
    create_pipeline(client, "on", params={"rows": 3})
    create_pipeline(client, "off", enabled=False)

    assert client.get("/api/cron/run-pipelines").status_code == 401
    r = client.get("/api/cron/run-pipelines", headers={"authorization": "Bearer test-secret"})
    assert r.status_code == 200
    assert [(run["status"], run["rows_loaded"]) for run in r.json()["runs"]] == [("success", 3)]
