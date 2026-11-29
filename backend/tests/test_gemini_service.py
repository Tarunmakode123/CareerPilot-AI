"""
CareerPilot AI: Unit Tests for Centralized Gemini AI Service Layer.
"""

from pydantic import BaseModel
from backend.app.core.gemini import gemini_service, GeminiUsageMetrics


class DummyTargetSkill(BaseModel):
    skill_name: str = "Distributed Systems"
    relevance_score: float = 95.0


def test_gemini_service_initialization():
    status = gemini_service.get_service_status()
    assert status["provider"] == "Google Gemini"
    assert "primary_model" in status
    assert "embedding_model" in status


def test_gemini_service_text_generation():
    prompt = "Explain why LangGraph is used for stateful multi-agent workflows."
    res = gemini_service.generate_text(prompt)
    assert "text" in res
    assert "metrics" in res
    assert res["metrics"]["model_name"] == gemini_service.default_model
    assert res["metrics"]["latency_ms"] >= 0.0


def test_gemini_service_structured_output_graceful_fallback():
    prompt = "Extract skill relevance"
    result = gemini_service.generate_structured(prompt, DummyTargetSkill)
    if result is not None:
        assert hasattr(result, "skill_name")
