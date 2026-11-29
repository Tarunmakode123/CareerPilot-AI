"""
CareerPilot AI: Health and Telemetry API Endpoints.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from sqlalchemy import text

from backend.app.core.config import settings
from backend.app.core.gemini import gemini_service
from backend.app.database.session import get_db, engine
from backend.app.schemas.health import HealthCheckResponse

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthCheckResponse,
    status_code=status.HTTP_200_OK,
    summary="Application Health & Telemetry Status",
)
def check_health(db: Session = Depends(get_db)) -> HealthCheckResponse:
    """
    Evaluates backend operational health, database connectivity,
    and Google Gemini AI provider status.
    """
    # 1. Check Database connectivity
    db_status = {"connected": False, "engine": engine.name}
    try:
        db.execute(text("SELECT 1"))
        db_status["connected"] = True
    except Exception as e:
        db_status["error"] = str(e)

    # 2. Check Gemini AI provider status
    gemini_status = gemini_service.get_service_status()

    return HealthCheckResponse(
        status="healthy" if db_status["connected"] else "degraded",
        project_name=settings.PROJECT_NAME,
        version=settings.VERSION,
        environment=settings.ENVIRONMENT,
        database=db_status,
        gemini_ai=gemini_status,
    )
