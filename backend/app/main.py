"""
CareerPilot AI: FastAPI Main Application Entry Point.
"""

from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.config import settings
from backend.app.database.session import init_db, SessionLocal
from backend.app.services.candidate_service import CandidateService
from backend.app.api.v1.router import api_v1_router

logging.basicConfig(
    level=logging.INFO if settings.DEBUG else logging.WARNING,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("CareerPilot")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initializes database schema and baseline seeding on startup."""
    logger.info("Initializing CareerPilot database schema...")
    init_db()

    # Pre-seed initial candidate profile if empty
    db = SessionLocal()
    try:
        CandidateService.get_or_create_default_profile(db)
        logger.info("Candidate profile foundation ready.")
    except Exception as e:
        logger.warning(f"Initial profile seed warning: {e}")
    finally:
        db.close()

    yield
    logger.info("Shutting down CareerPilot application.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Autonomous Career Preparation & Job Application Agent Backend.",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure Cross-Origin Resource Sharing (CORS) for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API v1 Routes
app.include_router(api_v1_router, prefix=settings.API_V1_STR)


@app.get("/", tags=["Root"])
def root():
    return {
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
        "docs_url": "/docs",
        "api_v1_health": f"{settings.API_V1_STR}/health",
        "api_v1_profile": f"{settings.API_V1_STR}/profile/current",
    }
