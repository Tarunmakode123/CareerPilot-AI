"""
Pydantic data models for TripScout.

Defines schemas for travel constraints, flight options, hotel options,
deterministic scoring breakdowns, price snapshots, and trip plans.
"""

from datetime import datetime, timezone
from typing import List, Optional, Dict, Any, Literal, Union
from pydantic import BaseModel, Field, field_validator, model_validator
from tripscout.config import (
    MIN_TRIP_DAYS,
    MAX_TRIP_DAYS,
    MIN_BUDGET_INR,
    MAX_BUDGET_INR,
    MIN_HOTEL_RATING,
    MAX_HOTEL_RATING,
    DEFAULT_CURRENCY,
)


class ClarificationQuestion(BaseModel):
    """Represents a request for user clarification when essential travel constraints are missing."""
    missing_fields: List[str] = Field(
        ...,
        description="List of fields required to proceed (e.g. ['destination', 'budget_inr'])"
    )
    question: str = Field(
        ...,
        description="Polite, specific clarifying question to present to the user"
    )


class Constraints(BaseModel):
    """
    Validated user travel constraints extracted from natural language.
    Enforces sanity limits on budget, trip duration, and hotel rating.
    """
    origin: str = Field(
        ...,
        description="Origin city or airport code (e.g., 'Indore' or 'IDR')",
        min_length=2
    )
    destination: str = Field(
        ...,
        description="Destination city or airport code (e.g., 'Goa' or 'GOI')",
        min_length=2
    )
    departure_date: Optional[str] = Field(
        default=None,
        description="Planned departure date (YYYY-MM-DD) or travel month description"
    )
    return_date: Optional[str] = Field(
        default=None,
        description="Planned return date (YYYY-MM-DD) if applicable"
    )
    nights: int = Field(
        default=3,
        ge=MIN_TRIP_DAYS,
        le=MAX_TRIP_DAYS,
        description=f"Duration of stay in nights (between {MIN_TRIP_DAYS} and {MAX_TRIP_DAYS})"
    )
    budget_inr: float = Field(
        ...,
        ge=MIN_BUDGET_INR,
        le=MAX_BUDGET_INR,
        description=f"Total travel budget in INR (between ₹{MIN_BUDGET_INR:,.0f} and ₹{MAX_BUDGET_INR:,.0f})"
    )
    min_hotel_rating: float = Field(
        default=4.0,
        ge=MIN_HOTEL_RATING,
        le=MAX_HOTEL_RATING,
        description=f"Minimum acceptable hotel rating (between {MIN_HOTEL_RATING} and {MAX_HOTEL_RATING})"
    )
    preferred_flight_time: Optional[Literal["morning", "afternoon", "evening", "night", "any"]] = Field(
        default="morning",
        description="Preferred departure window: morning (06:00-12:00), afternoon (12:00-18:00), evening (18:00-24:00), night (00:00-06:00), or any"
    )
    max_flight_stops: Optional[int] = Field(
        default=None,
        ge=0,
        le=3,
        description="Maximum flight layovers/stops allowed (0 for non-stop)"
    )
    preferences: List[str] = Field(
        default_factory=list,
        description="Additional user preferences (e.g., 'near beach', 'wifi', 'vegetarian food')"
    )
    flexible_dates: bool = Field(
        default=False,
        description="Whether user is flexible with exact travel dates"
    )

    @field_validator("origin", "destination", mode="before")
    @classmethod
    def clean_city_string(cls, v: Any) -> str:
        """Strip whitespace and title-case city names."""
        if isinstance(v, str):
            clean = v.strip().title()
            if not clean:
                raise ValueError("City name cannot be empty")
            return clean
        return v

    @field_validator("budget_inr", mode="before")
    @classmethod
    def parse_numeric_budget(cls, v: Any) -> float:
        """Sanitize string representations of budget (e.g., '₹15,000' -> 15000.0)."""
        if isinstance(v, str):
            clean = v.replace("₹", "").replace(",", "").replace("INR", "").strip()
            return float(clean)
        return float(v)


class FlightOption(BaseModel):
    """Standardized representation of a single flight option from travel search."""
    id: str = Field(..., description="Unique identifier for the flight option")
    airline: str = Field(..., description="Operating airline name")
    flight_number: Optional[str] = Field(default=None, description="Flight number code (e.g., '6E-452')")
    origin: str = Field(..., description="Departure airport or city")
    destination: str = Field(..., description="Arrival airport or city")
    departure_time: str = Field(..., description="Departure time in ISO format or HH:MM")
    arrival_time: str = Field(..., description="Arrival time in ISO format or HH:MM")
    duration_minutes: int = Field(..., ge=1, description="Total flight duration in minutes")
    stops: int = Field(default=0, ge=0, description="Number of layovers (0 = direct)")
    price: float = Field(..., ge=0.0, description="Flight price in indicated currency")
    currency: str = Field(default=DEFAULT_CURRENCY, description="Three-letter currency code (e.g. INR)")
    price_inr: float = Field(..., ge=0.0, description="Normalized price in INR")
    booking_url: Optional[str] = Field(default=None, description="Direct deep-link or provider link")
    raw_data: Dict[str, Any] = Field(default_factory=dict, description="Raw provider payload for audit")


class HotelOption(BaseModel):
    """Standardized representation of a hotel accommodation option."""
    id: str = Field(..., description="Unique identifier for the hotel option")
    name: str = Field(..., description="Name of the hotel or property")
    location: str = Field(..., description="City, area, or address of the property")
    rating: float = Field(..., ge=0.0, le=5.0, description="Guest rating on a 5.0 scale")
    review_count: int = Field(default=0, ge=0, description="Total number of guest reviews")
    price_per_night: float = Field(..., ge=0.0, description="Nightly rate in indicated currency")
    total_price: float = Field(..., ge=0.0, description="Total stay price in indicated currency")
    currency: str = Field(default=DEFAULT_CURRENCY, description="Three-letter currency code (e.g. INR)")
    price_inr: float = Field(..., ge=0.0, description="Normalized total price in INR")
    amenities: List[str] = Field(default_factory=list, description="Featured property amenities")
    booking_url: Optional[str] = Field(default=None, description="Direct booking or provider link")
    raw_data: Dict[str, Any] = Field(default_factory=dict, description="Raw provider payload for audit")


class ScoreBreakdown(BaseModel):
    """Detailed deterministic score breakdown explaining why an option ranked where it did."""
    price_score: float = Field(..., description="Score contribution from price relative to budget/range (0-100)")
    quality_or_duration_score: float = Field(
        ...,
        description="Score contribution from hotel rating or flight duration (0-100)"
    )
    stops_or_reviews_score: float = Field(
        ...,
        description="Score contribution from flight stops (0 stops best) or hotel review count (0-100)"
    )
    preference_score: float = Field(
        ...,
        description="Score contribution from time-of-day match or amenity preferences (0-100)"
    )
    total_score: float = Field(..., ge=0.0, le=100.0, description="Final composite weighted score (0-100)")
    explanation: str = Field(..., description="Human-readable explanation of the score breakdown")
    details: Dict[str, Any] = Field(default_factory=dict, description="Detailed component metric dictionary")


class ScoredOption(BaseModel):
    """Wrapper encapsulating an option, its deterministic score, and filter pass/fail status."""
    item_type: Literal["flight", "hotel"]
    flight: Optional[FlightOption] = None
    hotel: Optional[HotelOption] = None
    score: float = Field(..., ge=0.0, le=100.0, description="Weighted composite score from 0 to 100")
    breakdown: ScoreBreakdown = Field(..., description="Detailed score component breakdown")
    passed_filters: bool = Field(default=True, description="Whether the option satisfied all hard constraints")
    rejection_reasons: List[str] = Field(default_factory=list, description="Reasons if filtered out by hard limits")

    @model_validator(mode="after")
    def validate_item_payload(self) -> "ScoredOption":
        """Ensure the appropriate payload is present based on item_type."""
        if self.item_type == "flight" and self.flight is None:
            raise ValueError("Flight payload must be provided when item_type is 'flight'")
        if self.item_type == "hotel" and self.hotel is None:
            raise ValueError("Hotel payload must be provided when item_type is 'hotel'")
        return self


class PriceSnapshot(BaseModel):
    """Record of an observed price for a specific travel item at a point in time."""
    item_id: str
    item_type: Literal["flight", "hotel"]
    name: str
    price: float
    currency: str = DEFAULT_CURRENCY
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PriceChange(BaseModel):
    """Calculated price delta between current price and previous historical snapshot."""
    item_id: str
    item_name: str
    item_type: Literal["flight", "hotel"]
    old_price: float
    new_price: float
    difference: float
    percentage_change: float
    direction: Literal["dropped", "increased", "unchanged", "new"]


class Plan(BaseModel):
    """
    Complete proposed travel package presented to the user for approval.
    Combines selected top flight, hotel, full cost breakdown, and price tracking status.
    """
    flight: Optional[FlightOption] = Field(default=None, description="Recommended primary flight option")
    hotel: Optional[HotelOption] = Field(default=None, description="Recommended primary hotel option")
    total_cost: float = Field(..., ge=0.0, description="Combined flight + hotel total cost in INR")
    currency: str = Field(default=DEFAULT_CURRENCY, description="Currency denomination")
    within_budget: bool = Field(..., description="True if total_cost <= constraints.budget_inr")
    budget_difference: float = Field(..., description="Amount under or over budget (positive = savings)")
    explanation: str = Field(default="", description="LLM-generated explanation quoting actual numbers")
    shortlist_flights: List[FlightOption] = Field(default_factory=list, description="Top 3-5 flight candidates")
    shortlist_hotels: List[HotelOption] = Field(default_factory=list, description="Top 3-5 hotel candidates")
    price_changes: List[PriceChange] = Field(default_factory=list, description="Price change tracking details")
    approval_status: Literal["pending", "approved", "rejected"] = Field(
        default="pending",
        description="User approval status"
    )
