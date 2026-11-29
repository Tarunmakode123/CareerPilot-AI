"""
CareerPilot AI: Health and Telemetry Response Schemas.
"""

from datetime import datetime, timezone
from typing import Any, Dict
from pydantic import BaseModel, Field


class HealthCheckResponse(BaseModel):
    status: str = Field(default="healthy", description="Application service status")
    project_name: str
    version: str
    environment: str
    database: Dict[str, Any]
    gemini_ai: Dict[str, Any]
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
