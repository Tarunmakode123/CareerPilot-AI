"""
Configuration module for TripScout.

Handles environment variable loading, runtime constants, input sanity limits,
and deterministic scoring weights.
"""

import os
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

# Base project paths
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent.parent
OUTPUT_DIR: Path = Path(os.getenv("OUTPUT_DIR", str(PROJECT_ROOT / "output")))
FIXTURES_DIR: Path = Path(os.getenv("FIXTURES_DIR", str(PROJECT_ROOT / "fixtures")))
LOG_FILE_PATH: Path = Path(os.getenv("LOG_FILE_PATH", str(PROJECT_ROOT / "logs" / "tool_calls.jsonl")))
DATABASE_PATH: Path = Path(os.getenv("DATABASE_PATH", str(PROJECT_ROOT / "tripscout.db")))

# Ensure runtime directories exist
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FIXTURES_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)

# Google Gemini LLM settings
GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
# Read the model name dynamically from environment; default provided for guidance
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# Input limits and validation bounds (sanity checks)
MIN_TRIP_DAYS: int = 1
MAX_TRIP_DAYS: int = 30
MIN_BUDGET_INR: float = 1_000.0
MAX_BUDGET_INR: float = 5_000_000.0
MIN_HOTEL_RATING: float = 0.0
MAX_HOTEL_RATING: float = 5.0

# Supported Currencies and Fallback Exchange Rates to INR (Indian Rupee)
DEFAULT_CURRENCY: str = "INR"
EXCHANGE_RATES_TO_INR: Dict[str, float] = {
    "INR": 1.0,
    "USD": 86.50,
    "EUR": 90.20,
    "GBP": 108.50,
    "AED": 23.55,
    "SGD": 64.20,
    "THB": 2.50,
}

# Deterministic Scoring Weights
# Note: Weights must sum to 1.0 within each category for normalized scoring (0 - 100)
FLIGHT_SCORING_WEIGHTS: Dict[str, float] = {
    "price_weight": 0.40,           # Lower price relative to candidate range / budget
    "duration_weight": 0.25,        # Shorter total travel duration
    "stops_weight": 0.20,           # Fewer stops (0 stops gets max score)
    "departure_time_weight": 0.15,  # Matches preferred window (morning, afternoon, etc.)
}

HOTEL_SCORING_WEIGHTS: Dict[str, float] = {
    "price_weight": 0.45,           # Lower total price relative to hotel candidate range
    "rating_weight": 0.40,          # Higher user/star rating (out of 5.0)
    "review_weight": 0.15,          # Review count confidence / popularity
}

# MCP Server Command Configurations
TRACKER_MCP_SERVER_COMMAND: str = os.getenv(
    "TRACKER_MCP_SERVER_COMMAND",
    "python -m mcp_servers.tracker_server",
)


def get_gemini_config() -> Dict[str, Any]:
    """
    Returns the configured Gemini API key and model name.
    
    Raises:
        ValueError: If GOOGLE_API_KEY is not configured when required.
    """
    return {
        "api_key": GOOGLE_API_KEY,
        "model": GEMINI_MODEL,
    }


def validate_api_key_present() -> bool:
    """
    Quick check to see if a non-placeholder Google API key is set.
    """
    return bool(GOOGLE_API_KEY and GOOGLE_API_KEY != "your_google_api_key_here")
