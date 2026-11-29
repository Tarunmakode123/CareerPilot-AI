"""
CareerPilot AI: Database Session and Connection Manager.
Supports PostgreSQL as the primary database with an automatic, resilient
local SQLite fallback for seamless developer workflows and automated testing.
"""

import logging
from typing import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session

from backend.app.core.config import settings
from backend.app.models.base import Base

# Import all models so Base.metadata knows about them
from backend.app.models.candidate import CandidateProfile, Skill, CareerGoal  # noqa: F401

logger = logging.getLogger("CareerPilot.Database")

# Determine engine type
database_url = settings.sync_database_url
is_sqlite = database_url.startswith("sqlite")

connect_args = {"check_same_thread": False} if is_sqlite else {}

try:
    engine = create_engine(
        database_url,
        echo=False,
        future=True,
        connect_args=connect_args,
        pool_pre_ping=True,
    )
    # Test connection
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    logger.info(f"Connected successfully to primary database: {database_url.split('@')[-1] if '@' in database_url else database_url}")
except Exception as e:
    logger.warning(f"Could not connect to configured database ({e}). Falling back to local SQLite database.")
    fallback_url = f"sqlite:///{settings.BACKEND_DIR / 'careerpilot.db'}"
    engine = create_engine(
        fallback_url,
        echo=False,
        future=True,
        connect_args={"check_same_thread": False},
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db() -> None:
    """Creates database schema tables if they do not exist."""
    Base.metadata.create_all(bind=engine)
    logger.info("Database schema initialized successfully.")


def get_db() -> Generator[Session, None, None]:
    """FastAPI Dependency for database session management."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
