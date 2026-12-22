"""Unit and API tests for the minimal FastAPI application."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_root_endpoint() -> None:
    client = TestClient(create_app())
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Rayleigh Wave AI"
    assert data["status"] == "initialized"


def test_health_endpoint_honest_readiness() -> None:
    client = TestClient(create_app())
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["knowledge_base_ready"] is False
    assert data["ai_model_ready"] is False
    assert data["components"]["api"] == "ready"
    assert data["components"]["knowledge_base"] == "not_loaded"
    assert data["components"]["ai_model"] == "not_configured"
