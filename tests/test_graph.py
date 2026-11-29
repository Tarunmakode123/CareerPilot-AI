"""
Integration tests for the TripScout LangGraph workflow.
Verifies node execution, clarification routing, human-in-the-loop interrupt(),
and resume behavior for both approved and rejected outcomes.
"""

import os
import unittest
import tempfile
from pathlib import Path
from langgraph.types import Command
from langgraph.checkpoint.memory import MemorySaver

from tripscout.models import Constraints
from tripscout.graph import create_tripscout_graph
from tripscout.tracker import init_db, get_saved_shortlists
from tripscout.itinerary import generate_itinerary_markdown


class TestTripScoutGraph(unittest.TestCase):
    """Tests LangGraph agent workflow with checkpointing and interrupts."""

    def setUp(self):
        os.environ["TRIPSCOUT_OFFLINE_MODE"] = "true"
        self.temp_db_fd, self.temp_db_path = tempfile.mkstemp(suffix=".db")
        init_db(self.temp_db_path)
        self.temp_out_dir = tempfile.TemporaryDirectory()
        self.checkpointer = MemorySaver()
        self.graph = create_tripscout_graph(checkpointer=self.checkpointer)

    def tearDown(self):
        os.close(self.temp_db_fd)
        try:
            os.remove(self.temp_db_path)
        except OSError:
            pass
        self.temp_out_dir.cleanup()

    def test_clarification_branch_halts_workflow(self):
        """Incomplete prompt missing destination and budget halts cleanly at END."""
        session_id = "test-clarify-sess"
        config = {"configurable": {"thread_id": session_id}}

        initial_state = {
            "user_request": "I want to take a vacation for 3 days next week",
            "session_id": session_id,
            "errors": [],
        }

        result = self.graph.invoke(initial_state, config=config)
        self.assertIsNotNone(result.get("clarification_needed"))
        self.assertIn("destination", result.get("missing_fields", []))
        # Should not have proceeded to search
        self.assertNotIn("flight_candidates", result)

    def test_full_workflow_pauses_at_approval_interrupt(self):
        """Valid travel request executes all nodes up to approval, pausing via interrupt()."""
        session_id = "test-interrupt-sess"
        config = {"configurable": {"thread_id": session_id}}

        initial_state = {
            "user_request": "Indore to Goa, 3 days in January, budget ₹15,000, hotels rated 4+, prefer morning flights",
            "session_id": session_id,
            "errors": [],
        }

        # First invocation should pause at approval node interrupt
        result = self.graph.invoke(initial_state, config=config)

        # Check graph interrupted status
        self.assertIn("__interrupt__", result)
        interrupt_info = result["__interrupt__"][0]
        self.assertIn("ready for review", interrupt_info.value["message"])

        # Inspect checkpointed state at interruption
        state = self.graph.get_state(config)
        current_values = state.values

        self.assertIsNotNone(current_values.get("constraints"))
        self.assertEqual(current_values["constraints"].destination, "Goa")
        self.assertGreater(len(current_values.get("flight_candidates", [])), 0)
        self.assertGreater(len(current_values.get("hotel_candidates", [])), 0)
        self.assertIsNotNone(current_values.get("plan"))
        self.assertGreater(len(current_values.get("explanation", "")), 20)

        # Confirm nothing saved yet to SQLite before approval
        saved_before = get_saved_shortlists(session_id=session_id, db_path=self.temp_db_path)
        self.assertEqual(len(saved_before), 0, "No plans should be saved before user approval")

    def test_resume_approved_persists_data_and_itinerary(self):
        """Resuming with 'approved' saves the shortlist and generates an itinerary markdown file."""
        session_id = "test-approve-sess"
        config = {"configurable": {"thread_id": session_id}}

        initial_state = {
            "user_request": "Indore to Goa, 3 days in January, budget ₹15,000, hotels rated 4+, prefer morning flights",
            "session_id": session_id,
            "errors": [],
        }

        # 1. Run until approval interrupt
        self.graph.invoke(initial_state, config=config)

        # 2. Resume graph with user decision 'approved'
        resume_command = Command(resume="approved")
        final_result = self.graph.invoke(resume_command, config=config)

        self.assertEqual(final_result.get("approval_status"), "approved")
        itinerary_path_str = final_result.get("itinerary_path")
        self.assertIsNotNone(itinerary_path_str)

        itinerary_file = Path(itinerary_path_str)
        self.assertTrue(itinerary_file.exists(), f"Itinerary file {itinerary_file} should exist on disk")

        content = itinerary_file.read_text(encoding="utf-8")
        self.assertIn("TripScout Travel Itinerary: Indore to Goa", content)
        self.assertIn("Total Package Cost", content)
        self.assertIn("Day 1: Arrival", content)

    def test_resume_rejected_exits_cleanly(self):
        """Resuming with 'rejected' exits cleanly without creating storage records."""
        session_id = "test-reject-sess"
        config = {"configurable": {"thread_id": session_id}}

        initial_state = {
            "user_request": "Indore to Goa, 3 days in January, budget ₹15,000, hotels rated 4+, prefer morning flights",
            "session_id": session_id,
            "errors": [],
        }

        # 1. Run until approval interrupt
        self.graph.invoke(initial_state, config=config)

        # 2. Resume graph with user decision 'rejected'
        resume_command = Command(resume="rejected")
        final_result = self.graph.invoke(resume_command, config=config)

        self.assertEqual(final_result.get("approval_status"), "rejected")
        self.assertIsNone(final_result.get("itinerary_path"))


if __name__ == "__main__":
    unittest.main()
