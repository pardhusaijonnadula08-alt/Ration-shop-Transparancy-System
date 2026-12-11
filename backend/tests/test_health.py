"""Initial health endpoint tests for the FastAPI application."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint() -> None:
    """Ensure the root endpoint responds with API entry metadata."""
    response = client.get("/")
    assert response.status_code == 200
    payload = response.json()
    assert "message" in payload
    assert payload["docs_url"] == "/docs"
    assert payload["health_url"] == "/api/v1/health"


def test_health_endpoint() -> None:
    """Ensure the v1 health endpoint returns HTTP 200 and ok status."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert "service" in payload
    assert "version" in payload
