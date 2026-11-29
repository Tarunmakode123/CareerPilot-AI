"""
CareerPilot AI: Unit Tests for Candidate Profile API & Database Operations.
"""

from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_get_current_profile():
    response = client.get("/api/v1/profile/current")
    assert response.status_code == 200
    data = response.json()
    assert "id" in data
    assert "full_name" in data
    assert "email" in data
    assert "skills" in data
    assert len(data["skills"]) >= 1


def test_get_dashboard_summary():
    response = client.get("/api/v1/profile/dashboard/summary")
    assert response.status_code == 200
    data = response.json()
    assert "full_name" in data
    assert "target_role" in data
    assert "readiness_score" in data
    assert "total_skills" in data
    assert "completion_percentage" in data


def test_update_candidate_profile():
    # First fetch current
    current = client.get("/api/v1/profile/current").json()
    candidate_id = current["id"]

    update_payload = {
        "bio": "Updated bio via API test suite.",
        "target_role": "Lead AI Architect",
    }
    patch_res = client.patch(f"/api/v1/profile/{candidate_id}", json=update_payload)
    assert patch_res.status_code == 200
    updated_data = patch_res.json()
    assert updated_data["bio"] == "Updated bio via API test suite."
    assert updated_data["target_role"] == "Lead AI Architect"


def test_add_candidate_skill():
    current = client.get("/api/v1/profile/current").json()
    candidate_id = current["id"]

    new_skill = {
        "name": "LangGraph",
        "category": "Framework",
        "proficiency": "Advanced",
        "is_verified_github": False,
    }
    skill_res = client.post(f"/api/v1/profile/{candidate_id}/skills", json=new_skill)
    assert skill_res.status_code == 201
    skill_data = skill_res.json()
    assert skill_data["name"] == "LangGraph"
    assert skill_data["proficiency"] == "Advanced"
