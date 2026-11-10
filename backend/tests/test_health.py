from fastapi.testclient import TestClient


def test_health_checks_database_and_tags_request(client: TestClient) -> None:
    r = client.get("/api/health")
    assert r.json() == {"status": "ok", "database": "ok"}
    assert r.headers["x-request-id"]
