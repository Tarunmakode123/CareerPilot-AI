"""
CareerPilot AI: Unit Tests for Health & Telemetry Endpoints.
"""

from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["project"] == "CareerPilot AI"
    assert "version" in data
    assert "docs_url" in data


def test_health_check_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("healthy", "degraded")
    assert "database" in data
    assert data["database"]["connected"] is True
    assert "gemini_ai" in data
    assert data["gemini_ai"]["provider"] == "Google Gemini"
