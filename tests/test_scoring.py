"""
Unit tests for the pure deterministic scoring engine.
Runs purely with Python (NO LLM calls). Tests constraints, scoring weights,
time-of-day preferences, ranking order, and budget enforcement.
"""

import unittest
from tripscout.models import Constraints, FlightOption, HotelOption
from tripscout.mcp_clients import load_offline_flight_fixtures, load_offline_hotel_fixtures
from tripscout.scoring import (
    parse_departure_hour,
    calculate_departure_time_score,
    filter_flights,
    filter_hotels,
    score_single_flight,
    score_single_hotel,
    rank_flights,
    rank_hotels,
    build_and_rank_plans,
)


class TestScoringEngine(unittest.TestCase):
    """Tests deterministic filtering, scoring, and ranking."""

    def setUp(self):
        # Default test constraints matching user scenario:
        # "Indore to Goa, 3 days in January, budget ₹15,000, hotels rated 4+, prefer morning flights."
        self.constraints = Constraints(
            origin="Indore",
            destination="Goa",
            departure_date="2025-01-15",
            nights=3,
            budget_inr=15000.0,
            min_hotel_rating=4.0,
            preferred_flight_time="morning",
        )
        self.flights = load_offline_flight_fixtures()
        self.hotels = load_offline_hotel_fixtures()

    def test_departure_hour_parsing(self):
        """Verifies parsing of various time formats."""
        self.assertEqual(parse_departure_hour("06:15"), 6)
        self.assertEqual(parse_departure_hour("18:45:00"), 18)
        self.assertEqual(parse_departure_hour("2025-01-15T08:30:00"), 8)

    def test_departure_time_preference_scoring(self):
        """Morning preference should score 06:15 higher than 18:45."""
        morning_score = calculate_departure_time_score("06:15", "morning")
        afternoon_score = calculate_departure_time_score("13:20", "morning")
        evening_score = calculate_departure_time_score("18:45", "morning")

        self.assertEqual(morning_score, 100.0)
        self.assertEqual(afternoon_score, 50.0)
        self.assertEqual(evening_score, 15.0)

    def test_filter_flights_budget(self):
        """Flights exceeding budget must be rejected."""
        tight_constraints = Constraints(
            origin="Indore",
            destination="Goa",
            budget_inr=4000.0,  # Below ₹4,850 IndiGo and ₹5,200 SpiceJet
        )
        passed, rejected = filter_flights(self.flights, tight_constraints)
        # Air India at ₹3,950 should pass, IndiGo at ₹4,850 should be rejected
        passed_ids = [f.id for f in passed]
        self.assertIn("FL-IND-GOA-002", passed_ids)  # Air India ₹3950
        self.assertNotIn("FL-IND-GOA-001", passed_ids)  # IndiGo ₹4850

        rejected_reasons = {f.id: reasons for f, reasons in rejected}
        self.assertTrue(any("exceeds budget" in r for r in rejected_reasons["FL-IND-GOA-001"]))

    def test_filter_flights_max_stops(self):
        """Non-stop constraint (stops=0) must eliminate layovers."""
        direct_only = Constraints(
            origin="Indore",
            destination="Goa",
            budget_inr=15000.0,
            max_flight_stops=0,
        )
        passed, rejected = filter_flights(self.flights, direct_only)
        for fl in passed:
            self.assertEqual(fl.stops, 0, f"Flight {fl.airline} has {fl.stops} stops but passed non-stop filter")

        # 1-stop and 2-stop flights must be in rejected
        rejected_ids = [f.id for f, _ in rejected]
        self.assertIn("FL-IND-GOA-002", rejected_ids)  # 1 stop
        self.assertIn("FL-IND-GOA-006", rejected_ids)  # 2 stops

    def test_filter_hotels_min_rating(self):
        """Hotels with rating < 4.0 must be strictly filtered out."""
        passed, rejected = filter_hotels(self.hotels, self.constraints)
        for ht in passed:
            self.assertGreaterEqual(ht.rating, 4.0, f"Hotel {ht.name} with rating {ht.rating} passed min rating 4.0")

        # Sunset Paradise (3.7) and Budget Palm (3.2) must be rejected
        rejected_ids = [h.id for h, _ in rejected]
        self.assertIn("HT-GOA-006", rejected_ids)  # rating 3.7
        self.assertIn("HT-GOA-007", rejected_ids)  # rating 3.2

    def test_filter_hotels_budget(self):
        """Hotels with total price exceeding budget must be rejected."""
        # Budget ₹15,000: Taj Aguada is ₹43,500 total, Marriott is ₹29,400 total
        passed, rejected = filter_hotels(self.hotels, self.constraints)
        passed_ids = [h.id for h in passed]
        self.assertNotIn("HT-GOA-004", passed_ids)  # Taj ₹43,500
        self.assertNotIn("HT-GOA-005", passed_ids)  # Marriott ₹29,400

    def test_rank_flights_descending_order(self):
        """rank_flights must return passed candidates in strictly descending score order."""
        scored = rank_flights(self.flights, self.constraints)
        passed_scored = [s for s in scored if s.passed_filters]
        self.assertGreater(len(passed_scored), 0)

        for i in range(len(passed_scored) - 1):
            self.assertGreaterEqual(
                passed_scored[i].score,
                passed_scored[i + 1].score,
                f"Rank {i} score {passed_scored[i].score} is less than rank {i+1} score {passed_scored[i+1].score}"
            )

        # Top flight should be IndiGo (direct, morning, within budget)
        top_flight = passed_scored[0].flight
        self.assertEqual(top_flight.airline, "IndiGo")
        self.assertEqual(top_flight.departure_time, "06:15")

    def test_rank_hotels_descending_order(self):
        """rank_hotels must return passed candidates in strictly descending score order."""
        scored = rank_hotels(self.hotels, self.constraints)
        passed_scored = [s for s in scored if s.passed_filters]
        self.assertGreater(len(passed_scored), 0)

        for i in range(len(passed_scored) - 1):
            self.assertGreaterEqual(
                passed_scored[i].score,
                passed_scored[i + 1].score,
                f"Rank {i} score {passed_scored[i].score} is less than rank {i+1} score {passed_scored[i+1].score}"
            )

    def test_deterministic_reproducibility(self):
        """Running ranking multiple times on identical input must yield identical scores."""
        scores_run_1 = [s.score for s in rank_flights(self.flights, self.constraints)]
        scores_run_2 = [s.score for s in rank_flights(self.flights, self.constraints)]
        self.assertEqual(scores_run_1, scores_run_2)

        hotel_scores_1 = [s.score for s in rank_hotels(self.hotels, self.constraints)]
        hotel_scores_2 = [s.score for s in rank_hotels(self.hotels, self.constraints)]
        self.assertEqual(hotel_scores_1, hotel_scores_2)

    def test_build_and_rank_plans_budget_compliance(self):
        """All generated packages must strictly comply with the user's total budget."""
        scored_flights = rank_flights(self.flights, self.constraints)
        scored_hotels = rank_hotels(self.hotels, self.constraints)

        plans = build_and_rank_plans(scored_flights, scored_hotels, self.constraints)
        self.assertGreater(len(plans), 0, "Expected at least one valid travel plan within ₹15,000 budget")

        for plan in plans:
            self.assertTrue(plan.within_budget)
            self.assertLessEqual(plan.total_cost, self.constraints.budget_inr)
            self.assertGreaterEqual(plan.budget_difference, 0.0)
            self.assertEqual(plan.flight.origin, "Indore")
            self.assertEqual(plan.flight.destination, "Goa")
            self.assertGreaterEqual(plan.hotel.rating, self.constraints.min_hotel_rating)

    def test_score_breakdown_completeness(self):
        """Every scored option must include a comprehensive ScoreBreakdown."""
        scored_flights = rank_flights(self.flights, self.constraints)
        for s in scored_flights:
            if s.passed_filters:
                b = s.breakdown
                self.assertGreater(b.total_score, 0)
                self.assertGreater(len(b.explanation), 20)
                self.assertIn("price_inr", b.details)


if __name__ == "__main__":
    unittest.main()
