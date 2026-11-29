"""
FastMCP Price Tracker Server for TripScout.

Provides MCP tools over stdio for taking price snapshots, retrieving
historical price trends, and calculating price deltas against previous checks.
"""

import sys
import json
from pathlib import Path
from typing import Dict, Any, List

# Ensure tripscout package is discoverable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(PROJECT_ROOT))

from mcp.server.fastmcp import FastMCP
from tripscout.tracker import (
    save_snapshot as db_save_snapshot,
    get_price_history as db_get_price_history,
    compare_with_last as db_compare_with_last,
    save_shortlist as db_save_shortlist,
)

server = FastMCP(
    name="price-tracker-server",
    instructions="Tracks prices for flights and hotels, maintains historical snapshots, and detects price drops/increases.",
)


@server.tool()
def save_snapshot(
    item_id: str,
    item_type: str,
    name: str,
    price: float,
    currency: str = "INR",
) -> Dict[str, Any]:
    """
    Saves a price observation snapshot for a flight or hotel item.

    Args:
        item_id: Unique identifier for the flight or hotel (e.g. 'FL-IND-GOA-001')
        item_type: Type of travel item ('flight' or 'hotel')
        name: Human-readable name of flight or property
        price: Observed price in indicated currency
        currency: Currency code (defaults to 'INR')

    Returns:
        Snapshot record containing item_id, price, and timestamp.
    """
    snap = db_save_snapshot(
        item_id=item_id,
        item_type=item_type,
        name=name,
        price=price,
        currency=currency,
    )
    return snap.model_dump(mode="json")


@server.tool()
def get_price_history(item_id: str, limit: int = 50) -> List[Dict[str, Any]]:
    """
    Retrieves chronological price history snapshots for a flight or hotel.

    Args:
        item_id: Unique identifier of the item
        limit: Maximum number of historical records to return

    Returns:
        List of historical price snapshots with timestamps.
    """
    return db_get_price_history(item_id=item_id, limit=limit)


@server.tool()
def compare_with_last(
    item_id: str,
    current_price: float,
    name: str = "",
    item_type: str = "flight",
) -> Dict[str, Any]:
    """
    Compares the current price against the most recent prior snapshot.

    Args:
        item_id: Unique identifier of the item
        current_price: The new/current price to compare
        name: Name of flight or hotel
        item_type: 'flight' or 'hotel'

    Returns:
        Price change delta including difference, percentage change, and direction
        ('dropped', 'increased', 'unchanged', or 'new').
    """
    delta = db_compare_with_last(
        item_id=item_id,
        current_price=current_price,
        name=name,
        item_type=item_type,
    )
    return delta.model_dump(mode="json")


@server.tool()
def save_approved_plan(session_id: str, plan_json: str) -> Dict[str, Any]:
    """
    Saves an approved travel shortlist/plan to permanent SQLite storage.

    Args:
        session_id: Active user session identifier
        plan_json: Serialized JSON representation of the approved Plan

    Returns:
        Confirmation status and database record ID.
    """
    try:
        plan_dict = json.loads(plan_json)
    except json.JSONDecodeError:
        plan_dict = {"raw_content": plan_json}

    record_id = db_save_shortlist(session_id=session_id, plan_dict=plan_dict)
    return {
        "status": "success",
        "record_id": record_id,
        "session_id": session_id,
        "message": f"Plan successfully saved to SQLite database with record ID {record_id}.",
    }


if __name__ == "__main__":
    server.run(transport="stdio")
