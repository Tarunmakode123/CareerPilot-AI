"""
SQLite storage and price tracking module for TripScout.

Provides persistent storage for travel price snapshots, historical trends,
price delta calculations (drops, increases, unchanged), and approved trip shortlists.
Used directly and exposed via the custom tracker MCP server.
"""

import sqlite3
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from tripscout.config import DATABASE_PATH, DEFAULT_CURRENCY
from tripscout.models import PriceSnapshot, PriceChange


def get_connection(db_path: Optional[Union[Path, str]] = None) -> sqlite3.Connection:
    """
    Returns an open SQLite connection with Row factory enabled.
    """
    target_path = Path(db_path or DATABASE_PATH)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Optional[Union[Path, str]] = None) -> None:
    """
    Initializes SQLite tables and performance indices for snapshots and shortlists.
    """
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        
        # Table for recording price snapshots over time
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS price_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id TEXT NOT NULL,
                item_type TEXT NOT NULL,
                name TEXT NOT NULL,
                price REAL NOT NULL,
                currency TEXT NOT NULL DEFAULT 'INR',
                timestamp TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_snapshots_item_time ON price_snapshots(item_id, timestamp DESC)"
        )

        # Table for persisting approved shortlists and plans
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_shortlists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                plan_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'approved'
            )
            """
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_shortlists_session ON saved_shortlists(session_id)"
        )
        conn.commit()


def save_snapshot(
    item_id: str,
    item_type: str,
    name: str,
    price: float,
    currency: str = DEFAULT_CURRENCY,
    db_path: Optional[Union[Path, str]] = None,
    timestamp: Optional[str] = None,
) -> PriceSnapshot:
    """
    Saves a single price observation to the database.
    """
    init_db(db_path)
    ts = timestamp or datetime.now(timezone.utc).isoformat()
    
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO price_snapshots (item_id, item_type, name, price, currency, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (item_id, item_type, name, float(price), currency, ts),
        )
        conn.commit()

    return PriceSnapshot(
        item_id=item_id,
        item_type=item_type,  # type: ignore
        name=name,
        price=price,
        currency=currency,
        timestamp=datetime.fromisoformat(ts),
    )


def get_price_history(
    item_id: str,
    limit: int = 50,
    db_path: Optional[Union[Path, str]] = None,
) -> List[Dict[str, Any]]:
    """
    Retrieves chronological price history for a given flight or hotel item.
    """
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, item_id, item_type, name, price, currency, timestamp
            FROM price_snapshots
            WHERE item_id = ?
            ORDER BY timestamp ASC
            LIMIT ?
            """,
            (item_id, limit),
        )
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


def compare_with_last(
    item_id: str,
    current_price: float,
    name: str = "",
    item_type: str = "flight",
    db_path: Optional[Union[Path, str]] = None,
) -> PriceChange:
    """
    Compares current price with the most recent prior snapshot for this item.
    Categorizes direction as 'dropped', 'increased', 'unchanged', or 'new'.
    """
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT price, name, item_type
            FROM price_snapshots
            WHERE item_id = ?
            ORDER BY timestamp DESC
            LIMIT 1
            """,
            (item_id,),
        )
        row = cursor.fetchone()

    if not row:
        return PriceChange(
            item_id=item_id,
            item_name=name or item_id,
            item_type=item_type,  # type: ignore
            old_price=current_price,
            new_price=current_price,
            difference=0.0,
            percentage_change=0.0,
            direction="new",
        )

    old_price = float(row["price"])
    resolved_name = name or row["name"]
    resolved_type = item_type or row["item_type"]

    difference = round(current_price - old_price, 2)
    pct_change = round((difference / old_price) * 100, 2) if old_price > 0 else 0.0

    if difference < -0.01:
        direction = "dropped"
    elif difference > 0.01:
        direction = "increased"
    else:
        direction = "unchanged"

    return PriceChange(
        item_id=item_id,
        item_name=resolved_name,
        item_type=resolved_type,  # type: ignore
        old_price=old_price,
        new_price=current_price,
        difference=difference,
        percentage_change=pct_change,
        direction=direction,
    )


def save_shortlist(
    session_id: str,
    plan_dict: Dict[str, Any],
    db_path: Optional[Union[Path, str]] = None,
) -> int:
    """
    Persists an approved travel shortlist/plan to SQLite.
    Returns the inserted primary key ID.
    """
    init_db(db_path)
    ts = datetime.now(timezone.utc).isoformat()
    plan_json = json.dumps(plan_dict, default=str)

    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO saved_shortlists (session_id, timestamp, plan_json, status)
            VALUES (?, ?, ?, 'approved')
            """,
            (session_id, ts, plan_json),
        )
        conn.commit()
        return cursor.lastrowid or 0


def get_saved_shortlists(
    session_id: Optional[str] = None,
    db_path: Optional[Union[Path, str]] = None,
) -> List[Dict[str, Any]]:
    """
    Retrieves saved shortlists, optionally filtered by session_id.
    """
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        if session_id:
            cursor.execute(
                """
                SELECT id, session_id, timestamp, plan_json, status
                FROM saved_shortlists
                WHERE session_id = ?
                ORDER BY timestamp DESC
                """,
                (session_id,),
            )
        else:
            cursor.execute(
                """
                SELECT id, session_id, timestamp, plan_json, status
                FROM saved_shortlists
                ORDER BY timestamp DESC
                """
            )
        rows = cursor.fetchall()
        results = []
        for r in rows:
            item = dict(r)
            try:
                item["plan"] = json.loads(item["plan_json"])
            except Exception:
                item["plan"] = {}
            results.append(item)
        return results
