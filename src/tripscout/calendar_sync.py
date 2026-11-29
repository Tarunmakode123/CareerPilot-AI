"""
Calendar Sync module for TripScout.

Compiles approved travel packages into standard iCalendar (.ics) files
compatible with Google Calendar, Apple Calendar, and Microsoft Outlook.
Also generates 1-click 'Add to Google Calendar' web redirect links.
"""

import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional, Dict, Any, List

from tripscout.config import OUTPUT_DIR
from tripscout.models import Plan, Constraints


def format_ics_datetime(dt: datetime) -> str:
    """Format datetime as UTC iCalendar string (YYYYMMDDTHHMMSSZ)."""
    utc_dt = dt.astimezone(timezone.utc)
    return utc_dt.strftime("%Y%m%dT%H%M%SZ")


def generate_google_calendar_url(
    title: str,
    start_dt: datetime,
    end_dt: datetime,
    location: str = "",
    details: str = "",
) -> str:
    """
    Generates a 1-click Google Calendar event creation URL.
    """
    base_url = "https://calendar.google.com/calendar/render"
    dates_param = f"{format_ics_datetime(start_dt)}/{format_ics_datetime(end_dt)}"
    params = {
        "action": "TEMPLATE",
        "text": title,
        "dates": dates_param,
        "details": details,
        "location": location,
    }
    return f"{base_url}?{urllib.parse.urlencode(params)}"


def generate_ics_content(plan: Plan, constraints: Constraints) -> str:
    """
    Builds RFC 5545 compliant iCalendar (.ics) content for the entire approved itinerary.
    """
    now_str = format_ics_datetime(datetime.now(timezone.utc))
    
    # Parse departure date
    dep_date_str = constraints.departure_date or "2025-01-15"
    try:
        base_date = datetime.strptime(dep_date_str, "%Y-%m-%d")
    except ValueError:
        base_date = datetime.now() + timedelta(days=14)

    fl = plan.flight
    ht = plan.hotel

    # 1. Flight Departure & Arrival Times
    fl_dep_time = fl.departure_time if fl and fl.departure_time else "08:00"
    fl_arr_time = fl.arrival_time if fl and fl.arrival_time else "10:30"
    
    dep_hour, dep_min = [int(x) for x in fl_dep_time.split(":")[:2]]
    arr_hour, arr_min = [int(x) for x in fl_arr_time.split(":")[:2]]

    flight_start = base_date.replace(hour=dep_hour, minute=dep_min, second=0)
    flight_end = base_date.replace(hour=arr_hour, minute=arr_min, second=0)
    if flight_end <= flight_start:
        flight_end += timedelta(days=1)

    # 2. Hotel Check-in and Check-out
    checkin_dt = base_date.replace(hour=14, minute=0, second=0)
    checkout_dt = (base_date + timedelta(days=constraints.nights)).replace(hour=11, minute=0, second=0)

    ics_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//TripScout//Autonomous Travel Agent//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:TripScout Itinerary: " + f"{constraints.origin} to {constraints.destination}",
        "X-WR-TIMEZONE:Asia/Kolkata",
    ]

    # --- EVENT 1: Flight Event ---
    fl_airline = fl.airline if fl else "Flight"
    fl_num = fl.flight_number or "Direct"
    fl_title = f"🛫 Flight: {fl_airline} ({fl_num}) {constraints.origin} ➔ {constraints.destination}"
    fl_desc = (
        f"TripScout Flight Booking\\n"
        f"Airline: {fl_airline} ({fl_num})\\n"
        f"Route: {constraints.origin} to {constraints.destination}\\n"
        f"Fare: ₹{fl.price_inr:,.0f} INR\\n"
        f"Stops: {fl.stops} layover(s)\\n"
        f"Duration: {fl.duration_minutes} mins"
    )
    if fl and fl.booking_url:
        fl_desc += f"\\nBooking Link: {fl.booking_url}"

    ics_lines.extend([
        "BEGIN:VEVENT",
        f"UID:flight-{base_date.strftime('%Y%m%d')}-{fl_num}@tripscout.ai",
        f"DTSTAMP:{now_str}",
        f"DTSTART:{format_ics_datetime(flight_start)}",
        f"DTEND:{format_ics_datetime(flight_end)}",
        f"SUMMARY:{fl_title}",
        f"DESCRIPTION:{fl_desc}",
        f"LOCATION:{constraints.origin} Airport",
        "STATUS:CONFIRMED",
        "END:VEVENT",
    ])

    # --- EVENT 2: Hotel Stay Event ---
    ht_name = ht.name if ht else "Selected Hotel"
    ht_loc = ht.location if ht else constraints.destination
    ht_title = f"🏨 Stay: {ht_name} ({constraints.nights} Nights)"
    ht_desc = (
        f"TripScout Hotel Reservation\\n"
        f"Hotel: {ht_name}\\n"
        f"Location: {ht_loc}\\n"
        f"Rating: {ht.rating} / 5.0\\n"
        f"Total Price: ₹{ht.total_price:,.0f} INR\\n"
        f"Amenities: {', '.join(ht.amenities[:4]) if ht else 'wifi, pool'}"
    )
    if ht and ht.booking_url:
        ht_desc += f"\\nReservation: {ht.booking_url}"

    ics_lines.extend([
        "BEGIN:VEVENT",
        f"UID:hotel-{base_date.strftime('%Y%m%d')}-stay@tripscout.ai",
        f"DTSTAMP:{now_str}",
        f"DTSTART:{format_ics_datetime(checkin_dt)}",
        f"DTEND:{format_ics_datetime(checkout_dt)}",
        f"SUMMARY:{ht_title}",
        f"DESCRIPTION:{ht_desc}",
        f"LOCATION:{ht_loc}",
        "STATUS:CONFIRMED",
        "END:VEVENT",
    ])

    ics_lines.append("END:VCALENDAR")
    return "\r\n".join(ics_lines)


def export_calendar_ics(
    plan: Plan,
    constraints: Constraints,
    session_id: str = "session",
    output_dir: Optional[Path] = None,
) -> Path:
    """
    Writes the .ics file to the output directory and returns its absolute path.
    """
    target_dir = Path(output_dir or OUTPUT_DIR)
    target_dir.mkdir(parents=True, exist_ok=True)

    dest_slug = constraints.destination.lower().replace(" ", "_")
    safe_session = session_id[:8] if session_id else "session"
    filename = f"trip_{dest_slug}_{safe_session}.ics"
    file_path = target_dir / filename

    content = generate_ics_content(plan, constraints)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

    return file_path
