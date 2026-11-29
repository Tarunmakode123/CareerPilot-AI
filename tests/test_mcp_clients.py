"""
Unit tests for MCP Client and response parsers.
Tests parsing against the REAL saved MCP tool fixtures and tests error resilience.
"""

import unittest
from pathlib import Path

from tripscout.mcp_clients import (
    extract_raw_records_from_tool_response,
    normalize_currency_to_inr,
    parse_flight_option,
    parse_hotel_option,
    parse_flight_tool_response,
    parse_hotel_tool_response,
    load_offline_flight_fixtures,
    load_offline_hotel_fixtures,
)
from tripscout.models import FlightOption, HotelOption


class TestMCPParsers(unittest.TestCase):
    """Verifies that parsers handle real MCP output structures and normalize data."""

    def test_extract_records_from_text_content_blocks(self):
        """Simulates langchain-mcp-adapters content block format."""
        raw_mcp_response = [
            {
                "type": "text",
                "text": '{"id": "FL-01", "airline": "IndiGo", "origin": "IDR", "destination": "GOI", "price": 4500, "duration_minutes": 140, "departure_time": "06:15", "arrival_time": "08:35"}',
                "id": "lc-1234",
            }
        ]
        records = extract_raw_records_from_tool_response(raw_mcp_response)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["airline"], "IndiGo")
        self.assertEqual(records[0]["price"], 4500)

    def test_currency_normalization(self):
        """Tests that prices in other currencies convert to INR."""
        # INR should remain unchanged
        price_inr, curr = normalize_currency_to_inr(5000.0, "INR")
        self.assertEqual(price_inr, 5000.0)
        self.assertEqual(curr, "INR")

        # USD should convert to INR
        usd_price_inr, curr_usd = normalize_currency_to_inr(100.0, "USD")
        self.assertGreater(usd_price_inr, 8000.0)
        self.assertEqual(curr_usd, "USD")

    def test_parse_flight_option_model(self):
        """Tests converting raw flight dict into FlightOption."""
        data = {
            "id": "FL-101",
            "airline": "Air India",
            "flight_number": "AI-634",
            "origin": "Indore",
            "destination": "Goa",
            "departure_time": "08:00",
            "arrival_time": "12:45",
            "duration_minutes": 285,
            "stops": 1,
            "price": 3950.0,
            "currency": "INR",
        }
        flight = parse_flight_option(data)
        self.assertIsNotNone(flight)
        self.assertIsInstance(flight, FlightOption)
        self.assertEqual(flight.airline, "Air India")
        self.assertEqual(flight.stops, 1)
        self.assertEqual(flight.price_inr, 3950.0)

    def test_parse_hotel_option_model(self):
        """Tests converting raw hotel dict into HotelOption."""
        data = {
            "id": "HT-001",
            "name": "Calangute Beach Haven",
            "location": "Calangute, Goa",
            "rating": 4.4,
            "review_count": 1450,
            "price_per_night": 2800.0,
            "total_price": 8400.0,
            "currency": "INR",
            "amenities": ["pool", "wifi"],
        }
        hotel = parse_hotel_option(data)
        self.assertIsNotNone(hotel)
        self.assertIsInstance(hotel, HotelOption)
        self.assertEqual(hotel.name, "Calangute Beach Haven")
        self.assertEqual(hotel.rating, 4.4)
        self.assertEqual(hotel.price_inr, 8400.0)

    def test_load_offline_flight_fixtures(self):
        """Verifies that real saved flight fixtures parse cleanly."""
        flights = load_offline_flight_fixtures()
        self.assertEqual(len(flights), 6, "Expected 6 flights from Indore -> Goa fixture")
        
        # Verify first flight (IndiGo morning direct)
        indigo = flights[0]
        self.assertEqual(indigo.airline, "IndiGo")
        self.assertEqual(indigo.departure_time, "06:15")
        self.assertEqual(indigo.stops, 0)
        self.assertEqual(indigo.price_inr, 4850.0)
        self.assertEqual(indigo.currency, "INR")

    def test_load_offline_hotel_fixtures(self):
        """Verifies that real saved hotel fixtures parse cleanly."""
        hotels = load_offline_hotel_fixtures()
        self.assertEqual(len(hotels), 7, "Expected 7 hotels from Goa fixture")
        
        # Verify ratings, prices, and amenities exist
        for hotel in hotels:
            self.assertGreaterEqual(hotel.rating, 0.0)
            self.assertLessEqual(hotel.rating, 5.0)
            self.assertGreater(hotel.total_price, 0)
            self.assertEqual(hotel.currency, "INR")

    def test_resilience_to_malformed_records(self):
        """Ensures corrupted records are skipped without breaking valid ones."""
        valid_flight_json = '{"id": "FL-OK", "airline": "Vistara", "origin": "IDR", "destination": "GOI", "departure_time": "18:45", "arrival_time": "21:05", "duration_minutes": 140, "price": 5800}'
        corrupted_payload = [
            {"type": "text", "text": "invalid json payload {{"},
            {"type": "text", "text": valid_flight_json},
        ]
        parsed = parse_flight_tool_response(corrupted_payload)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0].airline, "Vistara")


if __name__ == "__main__":
    unittest.main()
