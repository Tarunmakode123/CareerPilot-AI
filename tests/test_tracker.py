"""
Unit tests for the SQLite Price Tracker and FastMCP Tracker Server.
Tests database persistence, price delta calculation, drop/increase detection,
and approved plan storage using an isolated temporary database.
"""

import os
import unittest
import tempfile
from pathlib import Path

from tripscout.tracker import (
    init_db,
    save_snapshot,
    get_price_history,
    compare_with_last,
    save_shortlist,
    get_saved_shortlists,
)
from mcp_servers.tracker_server import (
    save_snapshot as tool_save_snapshot,
    get_price_history as tool_get_price_history,
    compare_with_last as tool_compare_with_last,
    save_approved_plan as tool_save_approved_plan,
)


class TestPriceTracker(unittest.TestCase):
    """Tests SQLite tracker operations and price delta logic."""

    def setUp(self):
        # Create an isolated temporary SQLite database file for testing
        self.temp_db_fd, self.temp_db_path = tempfile.mkstemp(suffix=".db")
        init_db(self.temp_db_path)

    def tearDown(self):
        os.close(self.temp_db_fd)
        try:
            os.remove(self.temp_db_path)
        except OSError:
            pass

    def test_save_and_retrieve_snapshot(self):
        """Verifies snapshot persistence."""
        snap = save_snapshot(
            item_id="FL-TEST-001",
            item_type="flight",
            name="IndiGo 6E-452",
            price=4850.0,
            currency="INR",
            db_path=self.temp_db_path,
        )
        self.assertEqual(snap.item_id, "FL-TEST-001")
        self.assertEqual(snap.price, 4850.0)

        history = get_price_history("FL-TEST-001", db_path=self.temp_db_path)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["name"], "IndiGo 6E-452")
        self.assertEqual(history[0]["price"], 4850.0)

    def test_compare_with_last_new_item(self):
        """An item with no previous record should report direction='new'."""
        delta = compare_with_last(
            item_id="FL-NEW-999",
            current_price=4500.0,
            name="Akasa Air",
            item_type="flight",
            db_path=self.temp_db_path,
        )
        self.assertEqual(delta.direction, "new")
        self.assertEqual(delta.difference, 0.0)
        self.assertEqual(delta.percentage_change, 0.0)

    def test_compare_with_last_price_drop(self):
        """Price decrease should report direction='dropped' with negative difference."""
        # Save baseline at ₹5,000
        save_snapshot(
            item_id="FL-DROP-001",
            item_type="flight",
            name="Air India",
            price=5000.0,
            db_path=self.temp_db_path,
            timestamp="2025-01-01T10:00:00",
        )

        # Current price dropped to ₹4,500 (-10%)
        delta = compare_with_last(
            item_id="FL-DROP-001",
            current_price=4500.0,
            db_path=self.temp_db_path,
        )
        self.assertEqual(delta.direction, "dropped")
        self.assertEqual(delta.old_price, 5000.0)
        self.assertEqual(delta.new_price, 4500.0)
        self.assertEqual(delta.difference, -500.0)
        self.assertEqual(delta.percentage_change, -10.0)

    def test_compare_with_last_price_increase(self):
        """Price increase should report direction='increased' with positive difference."""
        # Baseline at ₹2,000
        save_snapshot(
            item_id="HT-INC-001",
            item_type="hotel",
            name="Baga Boutique",
            price=2000.0,
            db_path=self.temp_db_path,
            timestamp="2025-01-01T10:00:00",
        )

        # Price increased to ₹2,500 (+25%)
        delta = compare_with_last(
            item_id="HT-INC-001",
            current_price=2500.0,
            db_path=self.temp_db_path,
        )
        self.assertEqual(delta.direction, "increased")
        self.assertEqual(delta.difference, 500.0)
        self.assertEqual(delta.percentage_change, 25.0)

    def test_compare_with_last_unchanged(self):
        """Identical price should report direction='unchanged'."""
        save_snapshot(
            item_id="FL-SAME-001",
            item_type="flight",
            name="SpiceJet",
            price=5200.0,
            db_path=self.temp_db_path,
        )
        delta = compare_with_last(
            item_id="FL-SAME-001",
            current_price=5200.0,
            db_path=self.temp_db_path,
        )
        self.assertEqual(delta.direction, "unchanged")
        self.assertEqual(delta.difference, 0.0)

    def test_price_history_chronological_order(self):
        """History should return records in ascending chronological order."""
        item_id = "FL-TREND-001"
        save_snapshot(item_id, "flight", "Test", 4000.0, db_path=self.temp_db_path, timestamp="2025-01-01T00:00:00")
        save_snapshot(item_id, "flight", "Test", 4200.0, db_path=self.temp_db_path, timestamp="2025-01-02T00:00:00")
        save_snapshot(item_id, "flight", "Test", 3900.0, db_path=self.temp_db_path, timestamp="2025-01-03T00:00:00")

        history = get_price_history(item_id, db_path=self.temp_db_path)
        self.assertEqual(len(history), 3)
        self.assertEqual([h["price"] for h in history], [4000.0, 4200.0, 3900.0])

    def test_save_and_retrieve_shortlist(self):
        """Verifies saving approved plan shortlists."""
        session_id = "sess-12345"
        plan_dict = {
            "total_cost": 13250.0,
            "flight_id": "FL-IND-GOA-001",
            "hotel_id": "HT-GOA-001",
            "status": "approved",
        }
        row_id = save_shortlist(session_id=session_id, plan_dict=plan_dict, db_path=self.temp_db_path)
        self.assertGreater(row_id, 0)

        saved = get_saved_shortlists(session_id=session_id, db_path=self.temp_db_path)
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["session_id"], session_id)
        self.assertEqual(saved[0]["plan"]["total_cost"], 13250.0)


class TestTrackerServerTools(unittest.TestCase):
    """Verifies the FastMCP tracker tools interface."""

    def test_tracker_tools_execution(self):
        """Tests that tracker server functions execute and return expected schemas."""
        snap_res = tool_save_snapshot(
            item_id="FL-MCP-01",
            item_type="flight",
            name="Air India",
            price=4200.0,
        )
        self.assertIn("item_id", snap_res)
        self.assertEqual(snap_res["price"], 4200.0)

        compare_res = tool_compare_with_last(
            item_id="FL-MCP-01",
            current_price=3900.0,
            name="Air India",
        )
        self.assertEqual(compare_res["direction"], "dropped")
        self.assertEqual(compare_res["difference"], -300.0)

        hist = tool_get_price_history(item_id="FL-MCP-01")
        self.assertGreaterEqual(len(hist), 1)

        plan_res = tool_save_approved_plan(
            session_id="session-mcp",
            plan_json='{"total_cost": 12000, "approved": true}',
        )
        self.assertEqual(plan_res["status"], "success")
        self.assertIn("record_id", plan_res)


if __name__ == "__main__":
    unittest.main()
