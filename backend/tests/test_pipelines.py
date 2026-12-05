import pytest
from fastapi.testclient import TestClient


def create_pipeline(client: TestClient, name: str, **fields: object) -> int:
    body = {"name": name, "source": "sample_promotions", **fields}
    r = client.post("/api/pipelines", json=body)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_configure_run_and_browse_data(client: TestClient) -> None:
    assert client.get("/api/pipelines/sources").json() == ["promotions_feed", "sample_promotions"]
    pid = create_pipeline(client, "sample", params={"as_of": "2026-06-01", "history_days": 30})

    run = client.post(f"/api/pipelines/{pid}/run").json()
    assert run["status"] == "success", run["error"]
    assert run["rows_loaded"] > 0
    assert client.get("/api/runs", params={"pipeline_id": pid}).json() == [run]

    tables = client.get("/api/data/tables").json()
    assert tables == [
        {"schema_name": "raw", "table_name": "promotions", "row_count": run["rows_loaded"]}
    ]
    preview = client.get("/api/data/tables/raw/promotions", params={"limit": 3}).json()
    assert len(preview["rows"]) == 3
    columns = {c["name"]: c["type"] for c in preview["columns"]}
    # Nested fields stay json columns (no child tables); scd2 adds validity columns.
    assert columns["payment_methods"] == "jsonb"
    assert {"_dlt_valid_from", "_dlt_valid_to"} <= columns.keys()

    assert client.delete(f"/api/pipelines/{pid}").status_code == 204
    assert client.get(f"/api/pipelines/{pid}").status_code == 404
    assert client.get("/api/runs").json() == []


def test_invalid_configuration_is_rejected(client: TestClient) -> None:
    create_pipeline(client, "sample")
    body = {"name": "sample", "source": "sample_promotions"}
    duplicate = client.post("/api/pipelines", json=body)
    assert duplicate.status_code == 409
    unknown_source = client.post("/api/pipelines", json={"name": "x", "source": "nope"})
    assert unknown_source.status_code == 422

    disabled = create_pipeline(client, "off", enabled=False)
    assert client.post(f"/api/pipelines/{disabled}/run").status_code == 409

    # The data browser only exposes loaded data, not app tables.
    assert client.get("/api/data/tables/public/pipeline").status_code == 404
    assert client.get("/api/data/tables/raw/missing").status_code == 404


@pytest.mark.slow
def test_cron_runs_enabled_pipelines_then_builds_marts(client: TestClient) -> None:
    create_pipeline(client, "on", params={"history_days": 14})
    create_pipeline(client, "off", enabled=False)

    assert client.get("/api/cron/run-pipelines").status_code == 401
    r = client.get("/api/cron/run-pipelines", headers={"authorization": "Bearer test-secret"})
    assert r.status_code == 200
    assert [run["status"] for run in r.json()["runs"]] == ["success"]
    assert r.json()["transform"]["success"], r.json()["transform"]
