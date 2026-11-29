"""
CareerPilot AI: API v1 Router Aggregator.
"""

from fastapi import APIRouter
from backend.app.api.v1.endpoints import health, profile

api_v1_router = APIRouter()

api_v1_router.include_router(health.router, tags=["Health & Telemetry"])
api_v1_router.include_router(profile.router, prefix="/profile", tags=["Candidate Profile"])
