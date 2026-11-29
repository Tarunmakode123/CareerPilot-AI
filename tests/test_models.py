"""
Unit tests for TripScout models and configuration.
Uses Python's standard unittest framework (fully compatible with pytest).
"""

import unittest
from pydantic import ValidationError

from tripscout.config import (
    MIN_TRIP_DAYS,
    MAX_TRIP_DAYS,
    MIN_BUDGET_INR,
    MAX_BUDGET_INR,
    FLIGHT_SCORING_WEIGHTS,
    HOTEL_SCORING_WEIGHTS,
)
from tripscout.models import (
    Constraints,
    ClarificationQuestion,
    FlightOption,
    HotelOption,
    ScoreBreakdown,
    ScoredOption,
    PriceChange,
    Plan,
)


class TestTripScoutConfig(unittest.TestCase):
    """Verifies configuration constants and weights."""

    def test_flight_scoring_weights_sum_to_one(self):
        total_weight = sum(FLIGHT_SCORING_WEIGHTS.values())
        self.assertAlmostEqual(total_weight, 1.0, places=4, msg="Flight weights must sum to 1.0")

    def test_hotel_scoring_weights_sum_to_one(self):
        total_weight = sum(HOTEL_SCORING_WEIGHTS.values())
        self.assertAlmostEqual(total_weight, 1.0, places=4, msg="Hotel weights must sum to 1.0")


class TestConstraintsModel(unittest.TestCase):
    """Verifies parsing, validation, and sanity limits of user travel constraints."""

    def test_valid_constraints_creation(self):
        constraints = Constraints(
            origin="Indore",
            destination="Goa",
            departure_date="2025-01-15",
            nights=3,
            budget_inr=15000.0,
            min_hotel_rating=4.0,
            preferred_flight_time="morning",
            preferences=["beach", "pool"],
        )
        self.assertEqual(constraints.origin, "Indore")
        self.assertEqual(constraints.destination, "Goa")
        self.assertEqual(constraints.nights, 3)
        self.assertEqual(constraints.budget_inr, 15000.0)
        self.assertEqual(constraints.min_hotel_rating, 4.0)
        self.assertEqual(constraints.preferred_flight_time, "morning")

    def test_budget_string_sanitization(self):
        constraints = Constraints(
            origin="delhi",
            destination="mumbai",
            nights=2,
            budget_inr="₹25,000",
        )
        self.assertEqual(constraints.budget_inr, 25000.0)
        self.assertEqual(constraints.origin, "Delhi")
        self.assertEqual(constraints.destination, "Mumbai")

    def test_budget_below_minimum_fails(self):
        with self.assertRaises(ValidationError):
            Constraints(
                origin="Indore",
                destination="Goa",
                nights=3,
                budget_inr=MIN_BUDGET_INR - 100,  # Below sanity limit
            )

    def test_budget_above_maximum_fails(self):
        with self.assertRaises(ValidationError):
            Constraints(
                origin="Indore",
                destination="Goa",
                nights=3,
                budget_inr=MAX_BUDGET_INR + 1000,
            )

    def test_nights_bounds(self):
        with self.assertRaises(ValidationError):
            Constraints(origin="Indore", destination="Goa", nights=0, budget_inr=15000)

        with self.assertRaises(ValidationError):
            Constraints(origin="Indore", destination="Goa", nights=MAX_TRIP_DAYS + 1, budget_inr=15000)

    def test_hotel_rating_bounds(self):
        with self.assertRaises(ValidationError):
            Constraints(origin="Indore", destination="Goa", nights=3, budget_inr=15000, min_hotel_rating=5.5)

        with self.assertRaises(ValidationError):
            Constraints(origin="Indore", destination="Goa", nights=3, budget_inr=15000, min_hotel_rating=-1.0)


class TestTravelOptionModels(unittest.TestCase):
    """Verifies flight, hotel, and scored option schemas."""

    def setUp(self):
        self.sample_flight = FlightOption(
            id="fl-101",
            airline="IndiGo",
            flight_number="6E-452",
            origin="IDR",
            destination="GOI",
            departure_time="08:30",
            arrival_time="11:00",
            duration_minutes=150,
            stops=0,
            price=4500.0,
            currency="INR",
            price_inr=4500.0,
            booking_url="https://example.com/flight/101",
        )

        self.sample_hotel = HotelOption(
            id="ht-202",
            name="Seaside Resort Goa",
            location="Calangute, Goa",
            rating=4.5,
            review_count=1250,
            price_per_night=2800.0,
            total_price=8400.0,
            currency="INR",
            price_inr=8400.0,
            amenities=["pool", "beachfront", "wifi", "breakfast"],
        )

    def test_flight_option_creation(self):
        self.assertEqual(self.sample_flight.airline, "IndiGo")
        self.assertEqual(self.sample_flight.stops, 0)
        self.assertEqual(self.sample_flight.price_inr, 4500.0)

    def test_hotel_option_creation(self):
        self.assertEqual(self.sample_hotel.name, "Seaside Resort Goa")
        self.assertEqual(self.sample_hotel.rating, 4.5)
        self.assertEqual(self.sample_hotel.total_price, 8400.0)

    def test_scored_option_validation(self):
        breakdown = ScoreBreakdown(
            price_score=85.0,
            quality_or_duration_score=90.0,
            stops_or_reviews_score=100.0,
            preference_score=100.0,
            total_score=91.5,
            explanation="Excellent direct flight within budget departing in the morning.",
        )

        scored = ScoredOption(
            item_type="flight",
            flight=self.sample_flight,
            score=91.5,
            breakdown=breakdown,
            passed_filters=True,
        )
        self.assertEqual(scored.score, 91.5)
        self.assertTrue(scored.passed_filters)

        # Mismatched payload should raise error
        with self.assertRaises(ValidationError):
            ScoredOption(
                item_type="flight",
                hotel=self.sample_hotel,  # Wrong payload type
                score=80.0,
                breakdown=breakdown,
            )


class TestPlanModel(unittest.TestCase):
    """Verifies Plan and PriceChange schemas."""

    def test_plan_composition(self):
        flight = FlightOption(
            id="fl-1",
            airline="Air India",
            origin="IDR",
            destination="GOI",
            departure_time="09:00",
            arrival_time="11:30",
            duration_minutes=150,
            stops=0,
            price=5000.0,
            currency="INR",
            price_inr=5000.0,
        )
        hotel = HotelOption(
            id="ht-1",
            name="Goa Palm Grove",
            location="Candolim",
            rating=4.2,
            review_count=340,
            price_per_night=3000.0,
            total_price=9000.0,
            currency="INR",
            price_inr=9000.0,
        )
        price_change = PriceChange(
            item_id="fl-1",
            item_name="Air India 6E-452",
            item_type="flight",
            old_price=5500.0,
            new_price=5000.0,
            difference=-500.0,
            percentage_change=-9.09,
            direction="dropped",
        )

        plan = Plan(
            flight=flight,
            hotel=hotel,
            total_cost=14000.0,
            currency="INR",
            within_budget=True,
            budget_difference=1000.0,
            explanation="Selected combination fits the ₹15,000 budget with ₹1,000 to spare.",
            shortlist_flights=[flight],
            shortlist_hotels=[hotel],
            price_changes=[price_change],
            approval_status="pending",
        )

        self.assertEqual(plan.total_cost, 14000.0)
        self.assertTrue(plan.within_budget)
        self.assertEqual(len(plan.price_changes), 1)
        self.assertEqual(plan.price_changes[0].direction, "dropped")
        self.assertEqual(plan.approval_status, "pending")


if __name__ == "__main__":
    unittest.main()
