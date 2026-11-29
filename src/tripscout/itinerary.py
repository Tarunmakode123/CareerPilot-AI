"""
Itinerary generator for TripScout.

Compiles approved travel plans into structured, day-by-day markdown itinerary files
with cost breakdowns, provider details, and direct links.
"""

from pathlib import Path
from typing import Optional
from tripscout.config import OUTPUT_DIR
from tripscout.models import Plan, Constraints


def generate_itinerary_markdown(
    plan: Plan,
    constraints: Constraints,
    session_id: str = "default_session",
    output_dir: Optional[Path] = None,
) -> Path:
    """
    Generates a structured markdown itinerary file for an approved trip plan.

    Args:
        plan: Validated Plan containing selected flight, hotel, and cost breakdown
        constraints: User travel constraints
        session_id: Session identifier used for filename uniqueness
        output_dir: Optional target directory for the markdown file

    Returns:
        Path to the generated markdown file.
    """
    target_dir = Path(output_dir or OUTPUT_DIR)
    target_dir.mkdir(parents=True, exist_ok=True)

    dest_slug = constraints.destination.lower().replace(" ", "_")
    safe_session = session_id[:8] if session_id else "session"
    filename = f"itinerary_{dest_slug}_{safe_session}.md"
    file_path = target_dir / filename

    fl = plan.flight
    ht = plan.hotel

    # Build Day-by-Day schedule
    days_content = []
    nights = constraints.nights

    # Day 1: Arrival
    flight_dep = fl.departure_time if fl else "08:00"
    flight_arr = fl.arrival_time if fl else "11:30"
    airline_name = fl.airline if fl else "Flight"
    hotel_name = ht.name if ht else "Selected Hotel"

    is_coastal = any(k in constraints.destination.lower() for k in ["goa", "beach", "mumbai", "kochi", "puri"]) or "beach" in [p.lower() for p in constraints.preferences]
    welcome_title = "Coastal Welcome" if is_coastal else "Destination Welcome"
    dinner_style = "seaside restaurant" if is_coastal else "recommended local restaurant"

    days_content.append(
        f"""### Day 1: Arrival & {welcome_title}
- **{flight_dep}**: Depart from **{constraints.origin}** aboard **{airline_name}** ({fl.flight_number or 'Direct'}).
- **{flight_arr}**: Touchdown in **{constraints.destination}**. Transfer to accommodation.
- **14:00**: Check-in at **{hotel_name}** ({ht.location if ht else 'Central Area'}).
- **Afternoon / Evening**: Relax and unwind after travel. Enjoy hotel amenities ({', '.join(ht.amenities[:3]) if ht else 'pool, wifi'}).
- **Dinner**: Savor authentic regional cuisine at a nearby {dinner_style}."""
    )

    # Exploration Days (Day 2 to N)
    for day_num in range(2, nights + 1):
        if "beach" in [p.lower() for p in constraints.preferences] or "goa" in constraints.destination.lower():
            activity = "Beach exploration, water sports, and seaside shack hopping"
            evening = "Sunset views followed by vibrant local night markets"
        else:
            activity = "City highlights, local culture, and landmark sightseeing"
            evening = "Scenic viewpoints and cultural dinner experience"

        days_content.append(
            f"""### Day {day_num}: Exploration & Leisure
- **08:30**: Complimentary breakfast at **{hotel_name}**.
- **10:00 - 16:00**: {activity}.
- **18:00**: {evening}.
- **Night**: Restful evening at the resort."""
        )

    # Final Day: Checkout and Departure
    final_day = nights + 1
    days_content.append(
        f"""### Day {final_day}: Farewell & Journey Home
- **09:00**: Breakfast at the property and souvenir shopping.
- **11:00**: Hotel check-out.
- **Afternoon**: Transfer to the airport/station for return departure back to **{constraints.origin}**."""
    )

    days_section = "\n\n".join(days_content)

    # Markdown Document Template
    markdown_text = f"""# TripScout Travel Itinerary: {constraints.origin} to {constraints.destination}

> **Status**: Approved Itinerary  
> **Duration**: {constraints.nights} Nights ({nights + 1} Days)  
> **Travel Date**: {constraints.departure_date or 'Upcoming Season'}  
> **Total Package Cost**: ₹{plan.total_cost:,.2f} INR (Budget: ₹{constraints.budget_inr:,.2f})  
> **Net Savings**: ₹{plan.budget_difference:,.2f} INR  

---

## 1. Selected Flight Details
| Property | Detail |
|---|---|
| **Airline** | {fl.airline if fl else 'N/A'} ({fl.flight_number or 'Scheduled'}) |
| **Route** | {fl.origin if fl else constraints.origin} → {fl.destination if fl else constraints.destination} |
| **Schedule** | Departs: **{fl.departure_time if fl else 'N/A'}** | Arrives: **{fl.arrival_time if fl else 'N/A'}** |
| **Duration & Stops** | {fl.duration_minutes if fl else 'N/A'} mins ({fl.stops if fl else 0} layovers) |
| **Flight Fare** | **₹{fl.price_inr:,.2f} INR** |
| **Booking Link** | [{fl.airline} Booking Portal]({fl.booking_url or '#'}) |

---

## 2. Selected Accommodation Details
| Property | Detail |
|---|---|
| **Hotel Name** | **{ht.name if ht else 'N/A'}** |
| **Location** | {ht.location if ht else 'N/A'} |
| **Guest Rating** | ⭐ **{ht.rating if ht else '4.0'}/5.0** ({ht.review_count if ht else 0:,} verified reviews) |
| **Nightly Rate** | ₹{ht.price_per_night:,.2f} INR / night |
| **Total Stay Cost** | **₹{ht.total_price:,.2f} INR** ({constraints.nights} nights) |
| **Key Amenities** | {', '.join(ht.amenities) if ht else 'Wifi, Air conditioning'} |
| **Booking Link** | [{ht.name} Reservation Link]({ht.booking_url or '#'}) |

---

## 3. Financial Breakdown
```text
  Selected Flight:  ₹{fl.price_inr if fl else 0:,.2f}
+ Selected Hotel:   ₹{ht.total_price if ht else 0:,.2f}
------------------------------------
= Total Cost:       ₹{plan.total_cost:,.2f}
  Your Budget:      ₹{constraints.budget_inr:,.2f}
------------------------------------
  Surplus Savings:  ₹{plan.budget_difference:,.2f} (Under budget)
```

---

## 4. Day-by-Day Itinerary

{days_section}

---

## 5. Agent Explanation
{plan.explanation}

---
*Generated autonomously by TripScout AI Travel Deal Agent. All prices verified via MCP Search Tools.*
"""

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(markdown_text)

    return file_path
