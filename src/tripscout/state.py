"""
State schema definition for the TripScout LangGraph workflow.

Defines the TypedDict state passed between graph nodes:
request parsing, search, deterministic ranking, LLM explanation,
price tracking, human-in-the-loop approval, and itinerary finalization.
"""

from typing import List, Optional, Dict, Any
from typing_extensions import TypedDict
from tripscout.models import (
    Constraints,
    FlightOption,
    HotelOption,
    ScoredOption,
    PriceChange,
    Plan,
)


class TripScoutState(TypedDict, total=False):
    """
    State object tracked throughout the LangGraph workflow execution.
    """
    user_request: str
    session_id: str
    constraints: Optional[Constraints]
    partial_constraints: Optional[Dict[str, Any]]
    clarification_needed: Optional[str]
    missing_fields: List[str]
    flight_candidates: List[FlightOption]
    hotel_candidates: List[HotelOption]
    ranked_flights: List[ScoredOption]
    ranked_hotels: List[ScoredOption]
    ranked: List[ScoredOption]
    explanation: str
    price_changes: List[PriceChange]
    plan: Optional[Plan]
    approval_status: str  # "pending", "approved", "rejected"
    itinerary_path: Optional[str]
    calendar_ics_path: Optional[str]
    web_intel: Optional[Dict[str, Any]]
    browser_flight_result: Optional[Dict[str, Any]]
    browser_hotel_result: Optional[Dict[str, Any]]
    transit_info: Optional[Dict[str, Any]]
    telegram_alert_status: Optional[str]
    errors: List[str]
    is_offline_data: bool
    current_node: str
