"""
Mobile Alert Notification module for TripScout.

Dispatches instant push alerts for price drops, volatility changes,
and approved travel packages via Telegram Bot API, with automatic fallback
to formatted preview cards if no Telegram credentials are configured.
"""

import os
import json
import logging
import urllib.request
import urllib.parse
from typing import Dict, Any, Optional, Tuple

logger = logging.getLogger(__name__)


def format_price_drop_alert_message(
    item_title: str,
    item_type: str,
    old_price: float,
    new_price: float,
    savings: float,
    origin: str = "Indore",
    destination: str = "Goa",
    booking_url: Optional[str] = None,
) -> str:
    """
    Constructs a high-impact, formatted travel deal alert for mobile messaging.
    """
    percent_drop = round((savings / old_price) * 100, 1) if old_price > 0 else 0.0

    lines = [
        "🚨 *TRIPSCOUT PRICE DROP ALERT!* 🌴",
        "",
        f"Great news! A tracked {item_type} for your *{origin} ➔ {destination}* trip just dropped in price:",
        "",
        f"🏷️ *{item_title}*",
        f"📉 *New Fare*: ₹{new_price:,.0f} INR",
        f"~~Old Fare: ₹{old_price:,.0f} INR~~",
        f"💰 *You Save*: ₹{savings:,.0f} INR ({percent_drop}% OFF)",
        "",
        "⏱️ *Act Fast*: Travel deals can fluctuate within hours.",
    ]
    if booking_url:
        lines.append(f"🔗 [Book Now on Official Portal]({booking_url})")

    return "\n".join(lines)


def format_approved_plan_alert_message(
    origin: str,
    destination: str,
    total_cost: float,
    budget: float,
    savings: float,
    airline: str,
    hotel: str,
    nights: int,
) -> str:
    """
    Constructs a confirmation summary alert for approved travel plans.
    """
    lines = [
        "✅ *TRIPSCOUT TRIP CONFIRMATION* ✈️",
        "",
        f"Your custom travel package for *{origin} ➔ {destination}* has been approved!",
        "",
        f"🛫 *Flight*: {airline}",
        f"🏨 *Hotel*: {hotel} ({nights} Nights)",
        f"💳 *Total Cost*: ₹{total_cost:,.0f} INR (Budget: ₹{budget:,.0f})",
        f"🎉 *Total Savings*: ₹{savings:,.0f} INR under budget",
        "",
        "📅 Your day-by-day itinerary and calendar sync are ready in TripScout.",
    ]
    return "\n".join(lines)


def send_telegram_alert(
    message_text: str,
    bot_token: Optional[str] = None,
    chat_id: Optional[str] = None,
) -> Tuple[bool, str]:
    """
    Sends a message via Telegram Bot API using urllib (zero external dependencies).
    
    Returns:
        (success: bool, status_message: str)
    """
    token = bot_token or os.getenv("TELEGRAM_BOT_TOKEN")
    cid = chat_id or os.getenv("TELEGRAM_CHAT_ID")

    # If credentials are not set, return simulated success for testing & demo
    if not token or not cid or token.startswith("your_"):
        logger.info("Telegram credentials not configured; simulation mode active.")
        return True, "Simulated Dispatch: Message formatted successfully (configure TELEGRAM_BOT_TOKEN in .env for live push)"

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": cid,
        "text": message_text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": False,
    }

    try:
        data = urllib.parse.urlencode(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST")
        with urllib.request.urlopen(req, timeout=10) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            if res_data.get("ok"):
                return True, "Alert sent successfully to your Telegram account!"
            else:
                return False, f"Telegram API error: {res_data.get('description', 'Unknown error')}"
    except Exception as e:
        logger.error(f"Failed to dispatch Telegram message: {e}")
        return False, f"Dispatch failed: {e}"
