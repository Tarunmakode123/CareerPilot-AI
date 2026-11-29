"""
LangGraph workflow for TripScout AI Travel Deal Agent.

Implements the 7-stage state graph:
1. parse_request (Gemini structured extraction / clarification question)
2. search (MCP flight & hotel search with resilient error handling & fallback)
3. filter_and_rank (pure deterministic Python scoring & plan generation)
4. explain (Gemini data-verified explanation with anti-hallucination constraints)
5. track (FastMCP / SQLite price snapshotting and delta tracking)
6. approval (LangGraph interrupt pause for human-in-the-loop approval)
7. finalize (SQLite shortlist persistence & markdown itinerary generation upon approval)
"""

import os
import time
import asyncio
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command

logger = logging.getLogger(__name__)

from tripscout.state import TripScoutState
from tripscout.models import Plan, Constraints, PriceChange
from tripscout.llm import parse_travel_request, generate_plan_explanation
from tripscout.mcp_clients import (
    MCPClientManager,
    load_offline_flight_fixtures,
    load_offline_hotel_fixtures,
)
from tripscout.scoring import rank_flights, rank_hotels, build_and_rank_plans
from tripscout.tracker import save_snapshot, compare_with_last, save_shortlist
from tripscout.itinerary import generate_itinerary_markdown
from tripscout.logging_utils import log_event
from tripscout.calendar_sync import export_calendar_ics
from tripscout.transit import get_transit_commute_info
from tripscout.alerts import (
    format_price_drop_alert_message,
    format_approved_plan_alert_message,
    send_telegram_alert,
)


# ---------------------------------------------------------------------------
# Node 1: parse_request
# ---------------------------------------------------------------------------
def parse_request_node(state: TripScoutState) -> Dict[str, Any]:
    """
    Parses user natural language query into validated Constraints.
    If required fields are missing, formulates a clarifying question.
    """
    start_time = time.time()
    user_req = state.get("user_request", "")
    
    constraints, clarification, missing, partial_dict = parse_travel_request(user_req, return_partial=True)
    duration = (time.time() - start_time) * 1000

    if clarification:
        log_event(
            step_name="parse_request",
            tool_name="gemini_request_parser",
            arguments={"query": user_req},
            duration_ms=duration,
            success=True,
            result_summary=f"Clarification requested: {clarification}",
        )
        return {
            "constraints": None,
            "partial_constraints": partial_dict,
            "clarification_needed": clarification,
            "missing_fields": missing,
            "current_node": "parse_request",
        }

    log_event(
        step_name="parse_request",
        tool_name="gemini_request_parser",
        arguments={"origin": constraints.origin, "destination": constraints.destination, "budget": constraints.budget_inr},
        duration_ms=duration,
        success=True,
        result_summary=f"Parsed: {constraints.origin} -> {constraints.destination}, budget ₹{constraints.budget_inr:,.0f}",
    )
    return {
        "constraints": constraints,
        "clarification_needed": None,
        "missing_fields": [],
        "current_node": "parse_request",
    }


def route_after_parse(state: TripScoutState) -> str:
    """Routes to END if clarifying questions are required, otherwise proceeds to search."""
    if state.get("clarification_needed"):
        return END
    return "search"


def run_coroutine_sync(coro):
    """
    Executes an async coroutine synchronously.
    Handles existing event loops (such as Streamlit or Tornado) using nest_asyncio.
    """
    try:
        return asyncio.run(coro)
    except RuntimeError:
        # Event loop is already running in current thread
        try:
            import nest_asyncio
            nest_asyncio.apply()
            loop = asyncio.get_event_loop()
            return loop.run_until_complete(coro)
        except Exception as e:
            raise RuntimeError(f"Failed to execute coroutine in running event loop: {e}") from e


# ---------------------------------------------------------------------------
# Node 2: search
# ---------------------------------------------------------------------------
def search_node(state: TripScoutState) -> Dict[str, Any]:
    """
    Calls MCP search tools for flights and hotels with resilient error handling.
    Falls back to verified offline fixtures if live tools are unavailable or TRIPSCOUT_OFFLINE_MODE is set.
    """
    start_time = time.time()
    constraints = state.get("constraints")
    errors = list(state.get("errors", []))
    flights = []
    hotels = []
    is_offline = False

    if not constraints:
        errors.append("Search attempted without valid constraints.")
        return {
            "flight_candidates": [],
            "hotel_candidates": [],
            "errors": errors,
            "current_node": "search",
        }

    # Fast offline path when requested or in unit tests
    if os.getenv("TRIPSCOUT_OFFLINE_MODE", "").lower() in ("1", "true", "yes"):
        flights = load_offline_flight_fixtures(origin=constraints.origin, destination=constraints.destination)
        hotels = load_offline_hotel_fixtures(location=constraints.destination)
        is_offline = True
    else:
        async def _do_search():
            client_mgr = MCPClientManager()
            fl, fl_off = await client_mgr.search_flights(
                origin=constraints.origin,
                destination=constraints.destination,
                departure_date=constraints.departure_date or "2025-01-15",
            )
            ht, ht_off = await client_mgr.search_hotels(
                location=constraints.destination,
                check_in_date=constraints.departure_date or "2025-01-15",
                check_out_date="2025-01-18",
                nights=constraints.nights,
            )
            return fl, ht, fl_off or ht_off

        try:
            flights, hotels, is_offline = run_coroutine_sync(_do_search())
        except Exception as e:
            errors.append(f"MCP search error: {e}")
            flights = load_offline_flight_fixtures(origin=constraints.origin, destination=constraints.destination)
            hotels = load_offline_hotel_fixtures(location=constraints.destination)
            is_offline = True

    duration = (time.time() - start_time) * 1000
    log_event(
        step_name="search",
        tool_name="mcp_travel_search",
        arguments={"origin": constraints.origin, "destination": constraints.destination, "nights": constraints.nights},
        duration_ms=duration,
        success=True,
        result_summary=f"Found {len(flights)} flights, {len(hotels)} hotels (offline: {is_offline})",
    )

    return {
        "flight_candidates": flights,
        "hotel_candidates": hotels,
        "errors": errors,
        "is_offline_data": is_offline,
        "current_node": "search",
    }


# ---------------------------------------------------------------------------
# Node 3: filter_and_rank
# ---------------------------------------------------------------------------
def filter_and_rank_node(state: TripScoutState) -> Dict[str, Any]:
    """
    Executes pure deterministic Python scoring and ranking on candidates.
    Pairs top candidates into valid travel plans within the user's budget.
    """
    start_time = time.time()
    constraints = state.get("constraints")
    flights = state.get("flight_candidates", [])
    hotels = state.get("hotel_candidates", [])
    errors = list(state.get("errors", []))

    if not constraints:
        return {"current_node": "filter_and_rank"}

    ranked_flights = rank_flights(flights, constraints)
    ranked_hotels = rank_hotels(hotels, constraints)
    plans = build_and_rank_plans(ranked_flights, ranked_hotels, constraints)

    top_plan = plans[0] if plans else None
    if not top_plan:
        errors.append("No flight and hotel combination met both budget and rating constraints.")

    duration = (time.time() - start_time) * 1000
    log_event(
        step_name="filter_and_rank",
        tool_name="scoring_engine",
        arguments={"flights_in": len(flights), "hotels_in": len(hotels)},
        duration_ms=duration,
        success=True,
        result_summary=f"Generated {len(plans)} plans. Top plan cost: ₹{top_plan.total_cost if top_plan else 0:,.0f}",
    )

    all_ranked = list(ranked_flights) + list(ranked_hotels)
    
    # Calculate transit commute details for the recommended hotel
    transit_info_dict = None
    if top_plan and top_plan.hotel:
        try:
            t_info = get_transit_commute_info(
                airport_code_or_city=constraints.destination,
                hotel_location=top_plan.hotel.location,
                destination=constraints.destination,
            )
            transit_info_dict = t_info.model_dump()
        except Exception:
            pass

    return {
        "ranked_flights": ranked_flights,
        "ranked_hotels": ranked_hotels,
        "ranked": all_ranked,
        "plan": top_plan,
        "transit_info": transit_info_dict,
        "errors": errors,
        "current_node": "filter_and_rank",
    }


# ---------------------------------------------------------------------------
# Node 4: explain
# ---------------------------------------------------------------------------
def explain_node(state: TripScoutState) -> Dict[str, Any]:
    """
    Generates a data-verified LLM explanation quoting exact numbers from state.
    """
    start_time = time.time()
    plan = state.get("plan")
    constraints = state.get("constraints")

    if not plan or not constraints:
        explanation = "Unable to formulate explanation: no compliant travel plan available."
        return {
            "explanation": explanation,
            "current_node": "explain",
        }

    explanation = generate_plan_explanation(
        plan=plan,
        constraints=constraints,
        shortlist_flights=[s.flight for s in state.get("ranked_flights", []) if s.flight and s.passed_filters],
        shortlist_hotels=[s.hotel for s in state.get("ranked_hotels", []) if s.hotel and s.passed_filters],
    )
    plan.explanation = explanation

    duration = (time.time() - start_time) * 1000
    log_event(
        step_name="explain",
        tool_name="gemini_deal_explainer",
        arguments={"plan_cost": plan.total_cost},
        duration_ms=duration,
        success=True,
        result_summary=f"Generated explanation ({len(explanation)} chars)",
    )

    return {
        "explanation": explanation,
        "plan": plan,
        "current_node": "explain",
    }


# ---------------------------------------------------------------------------
# Node 5: track
# ---------------------------------------------------------------------------
def track_node(state: TripScoutState) -> Dict[str, Any]:
    """
    Records price observations to SQLite and evaluates price deltas.
    """
    start_time = time.time()
    plan = state.get("plan")
    price_changes: List[PriceChange] = []

    if plan:
        if plan.flight:
            fl_change = compare_with_last(
                item_id=plan.flight.id,
                current_price=plan.flight.price_inr,
                name=plan.flight.airline,
                item_type="flight",
            )
            price_changes.append(fl_change)
            save_snapshot(
                item_id=plan.flight.id,
                item_type="flight",
                name=plan.flight.airline,
                price=plan.flight.price_inr,
            )

        if plan.hotel:
            ht_change = compare_with_last(
                item_id=plan.hotel.id,
                current_price=plan.hotel.total_price,
                name=plan.hotel.name,
                item_type="hotel",
            )
            price_changes.append(ht_change)
            save_snapshot(
                item_id=plan.hotel.id,
                item_type="hotel",
                name=plan.hotel.name,
                price=plan.hotel.total_price,
            )

        plan.price_changes = price_changes

    duration = (time.time() - start_time) * 1000
    log_event(
        step_name="track",
        tool_name="sqlite_price_tracker",
        arguments={"tracked_count": len(price_changes)},
        duration_ms=duration,
        success=True,
        result_summary=f"Tracked {len(price_changes)} price deltas",
    )

    return {
        "price_changes": price_changes,
        "plan": plan,
        "current_node": "track",
    }


# ---------------------------------------------------------------------------
# Node 6: approval (Human-in-the-Loop Interrupt)
# ---------------------------------------------------------------------------
def approval_node(state: TripScoutState) -> Dict[str, Any]:
    """
    Pauses execution via LangGraph's interrupt() mechanism.
    Awaiting explicit user approval or rejection before taking any saving actions.
    """
    plan = state.get("plan")
    
    # Surface plan to the client and halt until resume command
    decision = interrupt({
        "message": "TripScout plan ready for review. Approve or Reject to continue.",
        "plan": plan.model_dump(mode="json") if plan else None,
    })

    # Normalized decision upon resumption
    status = "approved"
    if isinstance(decision, str):
        status = decision.lower().strip()
    elif isinstance(decision, dict):
        status = decision.get("decision", "approved").lower().strip()

    return {
        "approval_status": status,
        "current_node": "approval",
    }


# ---------------------------------------------------------------------------
# Node 7: finalize
# ---------------------------------------------------------------------------
def finalize_node(state: TripScoutState) -> Dict[str, Any]:
    """
    Executes post-approval tasks:
    - On 'approved': persists shortlist to SQLite and writes markdown itinerary.
    - On 'rejected': exits cleanly without saving and invites constraint modification.
    """
    start_time = time.time()
    approval_status = state.get("approval_status", "pending")
    session_id = state.get("session_id", "default_session")
    plan = state.get("plan")
    constraints = state.get("constraints")

    if approval_status == "approved" and plan and constraints:
        # Save approved shortlist
        record_id = save_shortlist(session_id=session_id, plan_dict=plan.model_dump(mode="json"))

        # Generate markdown itinerary file
        itinerary_path = generate_itinerary_markdown(
            plan=plan,
            constraints=constraints,
            session_id=session_id,
        )

        # Generate standard .ics calendar file for Google / Apple Calendar
        ics_path = None
        try:
            ics_path = export_calendar_ics(
                plan=plan,
                constraints=constraints,
                session_id=session_id,
            )
        except Exception as e:
            logger.warning(f"Calendar export error: {e}")

        # Dispatch confirmation alert (Telegram Bot / Mobile)
        alert_status_msg = "Alert notification generated"
        try:
            alert_msg = format_approved_plan_alert_message(
                origin=constraints.origin,
                destination=constraints.destination,
                total_cost=plan.total_cost,
                budget=constraints.budget_inr,
                savings=plan.budget_difference,
                airline=plan.flight.airline if plan.flight else "Flight",
                hotel=plan.hotel.name if plan.hotel else "Hotel",
                nights=constraints.nights,
            )
            _, alert_status_msg = send_telegram_alert(alert_msg)
        except Exception as e:
            alert_status_msg = f"Alert formatting: {e}"

        duration = (time.time() - start_time) * 1000
        log_event(
            step_name="finalize",
            tool_name="itinerary_and_db_writer",
            arguments={"record_id": record_id, "path": str(itinerary_path)},
            duration_ms=duration,
            success=True,
            result_summary=f"Saved shortlist record #{record_id}, wrote {itinerary_path.name} & calendar {Path(ics_path).name if ics_path else ''}",
        )

        return {
            "itinerary_path": str(itinerary_path),
            "calendar_ics_path": str(ics_path) if ics_path else None,
            "telegram_alert_status": alert_status_msg,
            "approval_status": "approved",
            "current_node": "finalize",
        }
    else:
        duration = (time.time() - start_time) * 1000
        log_event(
            step_name="finalize",
            tool_name="clean_exit_handler",
            arguments={"status": approval_status},
            duration_ms=duration,
            success=True,
            result_summary="User rejected plan; nothing was written to storage",
        )
        return {
            "approval_status": "rejected",
            "current_node": "finalize",
        }


# ---------------------------------------------------------------------------
# Graph Assembly & Compilation
# ---------------------------------------------------------------------------
def create_tripscout_graph(checkpointer: Optional[Any] = None):
    """
    Assembles and compiles the TripScout LangGraph workflow with checkpointer support.
    """
    builder = StateGraph(TripScoutState)

    # Register all workflow nodes
    builder.add_node("parse_request", parse_request_node)
    builder.add_node("search", search_node)
    builder.add_node("filter_and_rank", filter_and_rank_node)
    builder.add_node("explain", explain_node)
    builder.add_node("track", track_node)
    builder.add_node("approval", approval_node)
    builder.add_node("finalize", finalize_node)

    # Define edges and conditional transitions
    builder.add_edge(START, "parse_request")
    builder.add_conditional_edges(
        "parse_request",
        route_after_parse,
        {"search": "search", END: END},
    )
    builder.add_edge("search", "filter_and_rank")
    builder.add_edge("filter_and_rank", "explain")
    builder.add_edge("explain", "track")
    builder.add_edge("track", "approval")
    builder.add_edge("approval", "finalize")
    builder.add_edge("finalize", END)

    # Enable checkpointer for interrupt/resume capabilities
    cp = checkpointer or MemorySaver()
    return builder.compile(checkpointer=cp)
