"""
CareerPilot AI: Core Configuration Settings.
Uses pydantic-settings to manage environment variables with validation.
"""

import os
from pathlib import Path
from typing import List, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Base directories
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # General Project Metadata
    PROJECT_NAME: str = "CareerPilot AI"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = Field(default="development", description="development | production | test")
    DEBUG: bool = True

    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]

    # Database Configuration (PostgreSQL primary with seamless SQLite fallback)
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "careerpilot_db"
    DATABASE_URL: Optional[str] = None
    USE_SQLITE_FALLBACK: bool = True

    @property
    def sync_database_url(self) -> str:
        """Returns the active SQLAlchemy database URL."""
        if self.DATABASE_URL:
            return self.DATABASE_URL
        
        # In development without live postgres, support local SQLite fallback cleanly
        if self.USE_SQLITE_FALLBACK:
            db_path = BACKEND_DIR / "careerpilot.db"
            return f"sqlite:///{db_path}"

        return f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    # Google Gemini AI Configuration (Exclusive primary LLM provider)
    GEMINI_API_KEY: str = Field(default="", description="Google Gemini API Key")
    GEMINI_MODEL: str = Field(default="gemini-2.5-flash", description="Primary model for agent workflows")
    GEMINI_EMBEDDING_MODEL: str = Field(default="text-embedding-004", description="Embedding model for RAG")
    GEMINI_TIMEOUT_SECONDS: float = 30.0
    GEMINI_MAX_RETRIES: int = 3
    GEMINI_TEMPERATURE: float = 0.2

    # Agent Engine Controls
    ENABLE_TOOL_CALLING: bool = True
    MAX_ITERATIONS: int = 15


settings = Settings()
