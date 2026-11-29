"""
Pure deterministic filtering and ranking engine for TripScout.

Evaluates flight and hotel candidates purely through mathematical Python code.
Enforces hard constraints (budget, minimum star rating, maximum layovers)
and calculates weighted multi-factor composite scores (0 - 100) with detailed
breakdowns. No LLMs are involved in ranking, filtering, or scoring.
"""

from typing import List, Dict, Any, Optional, Tuple
from tripscout.config import (
    FLIGHT_SCORING_WEIGHTS,
    HOTEL_SCORING_WEIGHTS,
)
from tripscout.models import (
    Constraints,
    FlightOption,
    HotelOption,
    ScoreBreakdown,
    ScoredOption,
    Plan,
)


def parse_departure_hour(departure_time: str) -> int:
    """
    Extracts the hour (0-23) from an ISO timestamp or HH:MM string.
    """
    try:
        clean = departure_time.strip()
        if "T" in clean:
            # ISO timestamp: 2025-01-15T06:15:00
            time_part = clean.split("T")[1]
            return int(time_part.split(":")[0])
        elif ":" in clean:
            # HH:MM string
            return int(clean.split(":")[0])
        return 12  # fallback default midday
    except Exception:
        return 12


def calculate_departure_time_score(departure_time: str, preference: Optional[str]) -> float:
    """
    Scores flight departure time alignment with user's preferred time window (0-100).

    Windows:
    - morning:   06:00 - 11:59
    - afternoon: 12:00 - 17:59
    - evening:   18:00 - 23:59
    - night:     00:00 - 05:59
    """
    if not preference or preference.lower() in ("any", "none", "flexible"):
        return 100.0

    pref = preference.lower().strip()
    hour = parse_departure_hour(departure_time)

    # Classify departure time
    if 6 <= hour < 12:
        flight_window = "morning"
    elif 12 <= hour < 18:
        flight_window = "afternoon"
    elif 18 <= hour <= 23:
        flight_window = "evening"
    else:
        flight_window = "night"

    if flight_window == pref:
        return 100.0

    # Adjacent window penalties
    adjacent_map = {
        "morning": ["afternoon", "night"],
        "afternoon": ["morning", "evening"],
        "evening": ["afternoon", "night"],
        "night": ["evening", "morning"],
    }
    if flight_window in adjacent_map.get(pref, []):
        return 50.0

    return 15.0


def filter_flights(flights: List[FlightOption], constraints: Constraints) -> Tuple[List[FlightOption], List[Tuple[FlightOption, List[str]]]]:
    """
    Filters flights against hard constraints (budget, maximum stops).

    Returns:
        (passed_flights, rejected_flights_with_reasons)
    """
    passed: List[FlightOption] = []
    rejected: List[Tuple[FlightOption, List[str]]] = []

    for fl in flights:
        reasons = []

        # Hard constraint 1: Price must not exceed total budget
        if fl.price_inr > constraints.budget_inr:
            reasons.append(f"Price ₹{fl.price_inr:,.0f} exceeds budget of ₹{constraints.budget_inr:,.0f}")

        # Hard constraint 2: Max stops if specified
        if constraints.max_flight_stops is not None and fl.stops > constraints.max_flight_stops:
            reasons.append(f"Flight has {fl.stops} stops; max allowed is {constraints.max_flight_stops}")

        if reasons:
            rejected.append((fl, reasons))
        else:
            passed.append(fl)

    return passed, rejected


def score_single_flight(
    flight: FlightOption,
    all_flights: List[FlightOption],
    constraints: Constraints,
) -> ScoredOption:
    """
    Computes deterministic multi-factor score for a single flight option.
    """
    weights = FLIGHT_SCORING_WEIGHTS

    # 1. Price Score (0 - 100): Lower is better relative to candidate pool
    prices = [f.price_inr for f in all_flights]
    min_price = min(prices) if prices else flight.price_inr
    max_price = max(prices) if prices else flight.price_inr

    if max_price == min_price:
        price_score = 100.0
    else:
        # Min price gets 100, max price gets 30 (instead of 0, so viable options aren't zeroed out)
        price_score = 30.0 + 70.0 * (max_price - flight.price_inr) / (max_price - min_price)

    # 2. Duration Score (0 - 100): Shorter duration is better
    durations = [f.duration_minutes for f in all_flights]
    min_dur = min(durations) if durations else flight.duration_minutes
    max_dur = max(durations) if durations else flight.duration_minutes

    if max_dur == min_dur:
        duration_score = 100.0
    else:
        duration_score = 40.0 + 60.0 * (max_dur - flight.duration_minutes) / (max_dur - min_dur)

    # 3. Stops Score (0 - 100): Direct flights score highest
    stops_score_map = {0: 100.0, 1: 60.0, 2: 25.0}
    stops_score = stops_score_map.get(flight.stops, 10.0)

    # 4. Departure Time Score (0 - 100)
    time_score = calculate_departure_time_score(flight.departure_time, constraints.preferred_flight_time)

    # Composite weighted score
    total_score = (
        price_score * weights["price_weight"]
        + duration_score * weights["duration_weight"]
        + stops_score * weights["stops_weight"]
        + time_score * weights["departure_time_weight"]
    )
    total_score = round(max(0.0, min(100.0, total_score)), 2)

    explanation = (
        f"Flight {flight.airline} ({flight.departure_time} -> {flight.arrival_time}) scored {total_score}/100: "
        f"₹{flight.price_inr:,.0f} price (score: {price_score:.1f}), "
        f"{flight.duration_minutes} min duration (score: {duration_score:.1f}), "
        f"{flight.stops} stops (score: {stops_score:.1f}), "
        f"{flight.departure_time} departure alignment with {constraints.preferred_flight_time or 'any'} (score: {time_score:.1f})."
    )

    breakdown = ScoreBreakdown(
        price_score=round(price_score, 2),
        quality_or_duration_score=round(duration_score, 2),
        stops_or_reviews_score=round(stops_score, 2),
        preference_score=round(time_score, 2),
        total_score=total_score,
        explanation=explanation,
        details={
            "price_inr": flight.price_inr,
            "duration_minutes": float(flight.duration_minutes),
            "stops": float(flight.stops),
            "departure_time": parse_departure_hour(flight.departure_time),
        },
    )

    return ScoredOption(
        item_type="flight",
        flight=flight,
        score=total_score,
        breakdown=breakdown,
        passed_filters=True,
    )


def rank_flights(flights: List[FlightOption], constraints: Constraints) -> List[ScoredOption]:
    """
    Filters and ranks flight candidates deterministically.
    Passed flights are returned sorted in descending order of composite score.
    """
    passed_flights, rejected = filter_flights(flights, constraints)
    scored_list: List[ScoredOption] = []

    if passed_flights:
        for fl in passed_flights:
            scored = score_single_flight(fl, passed_flights, constraints)
            scored_list.append(scored)

    # Sort descending by score
    scored_list.sort(key=lambda s: s.score, reverse=True)

    # Include rejected items with passed_filters=False for auditability
    for fl, reasons in rejected:
        dummy_breakdown = ScoreBreakdown(
            price_score=0.0,
            quality_or_duration_score=0.0,
            stops_or_reviews_score=0.0,
            preference_score=0.0,
            total_score=0.0,
            explanation=f"Rejected: {', '.join(reasons)}",
        )
        scored_list.append(
            ScoredOption(
                item_type="flight",
                flight=fl,
                score=0.0,
                breakdown=dummy_breakdown,
                passed_filters=False,
                rejection_reasons=reasons,
            )
        )

    return scored_list


def filter_hotels(hotels: List[HotelOption], constraints: Constraints) -> Tuple[List[HotelOption], List[Tuple[HotelOption, List[str]]]]:
    """
    Filters hotels against hard constraints (minimum rating, budget).

    Returns:
        (passed_hotels, rejected_hotels_with_reasons)
    """
    passed: List[HotelOption] = []
    rejected: List[Tuple[HotelOption, List[str]]] = []

    for ht in hotels:
        reasons = []

        # Hard constraint 1: Minimum star / guest rating
        if ht.rating < constraints.min_hotel_rating:
            reasons.append(f"Rating {ht.rating:.1f} is below minimum requirement of {constraints.min_hotel_rating:.1f}")

        # Hard constraint 2: Total price must not exceed total budget
        if ht.total_price > constraints.budget_inr:
            reasons.append(f"Total price ₹{ht.total_price:,.0f} exceeds budget of ₹{constraints.budget_inr:,.0f}")

        if reasons:
            rejected.append((ht, reasons))
        else:
            passed.append(ht)

    return passed, rejected


def score_single_hotel(
    hotel: HotelOption,
    all_hotels: List[HotelOption],
    constraints: Constraints,
) -> ScoredOption:
    """
    Computes deterministic multi-factor score for a single hotel option.
    """
    weights = HOTEL_SCORING_WEIGHTS

    # 1. Price Score (0 - 100): Lower total stay price is better
    prices = [h.total_price for h in all_hotels]
    min_price = min(prices) if prices else hotel.total_price
    max_price = max(prices) if prices else hotel.total_price

    if max_price == min_price:
        price_score = 100.0
    else:
        # Scale: cheapest gets 100, most expensive gets 35
        price_score = 35.0 + 65.0 * (max_price - hotel.total_price) / (max_price - min_price)

    # 2. Rating Score (0 - 100): 5.0 scale normalized to 0-100
    # Minimum required rating maps to 60, 5.0 maps to 100
    if hotel.rating >= 5.0:
        rating_score = 100.0
    else:
        # Normalized: 4.0 -> 80, 4.5 -> 90, 4.8 -> 96
        rating_score = (hotel.rating / 5.0) * 100.0

    # 3. Review Count Score (0 - 100): Popularity / confidence
    reviews = [h.review_count for h in all_hotels]
    max_reviews = max(reviews) if reviews else hotel.review_count
    min_reviews = min(reviews) if reviews else hotel.review_count

    if max_reviews == min_reviews:
        review_score = 80.0
    else:
        review_score = 50.0 + 50.0 * (hotel.review_count - min_reviews) / (max_reviews - min_reviews)

    # Composite weighted score
    total_score = (
        price_score * weights["price_weight"]
        + rating_score * weights["rating_weight"]
        + review_score * weights["review_weight"]
    )
    total_score = round(max(0.0, min(100.0, total_score)), 2)

    explanation = (
        f"Hotel '{hotel.name}' scored {total_score}/100: "
        f"₹{hotel.total_price:,.0f} total price (score: {price_score:.1f}), "
        f"{hotel.rating:.1f}/5.0 rating (score: {rating_score:.1f}), "
        f"{hotel.review_count:,} reviews (score: {review_score:.1f})."
    )

    breakdown = ScoreBreakdown(
        price_score=round(price_score, 2),
        quality_or_duration_score=round(rating_score, 2),
        stops_or_reviews_score=round(review_score, 2),
        preference_score=round(rating_score, 2),
        total_score=total_score,
        explanation=explanation,
        details={
            "total_price_inr": hotel.total_price,
            "rating": hotel.rating,
            "review_count": float(hotel.review_count),
        },
    )

    return ScoredOption(
        item_type="hotel",
        hotel=hotel,
        score=total_score,
        breakdown=breakdown,
        passed_filters=True,
    )


def rank_hotels(hotels: List[HotelOption], constraints: Constraints) -> List[ScoredOption]:
    """
    Filters and ranks hotel candidates deterministically.
    Passed hotels are returned sorted in descending order of composite score.
    """
    passed_hotels, rejected = filter_hotels(hotels, constraints)
    scored_list: List[ScoredOption] = []

    if passed_hotels:
        for ht in passed_hotels:
            scored = score_single_hotel(ht, passed_hotels, constraints)
            scored_list.append(scored)

    # Sort descending by score
    scored_list.sort(key=lambda s: s.score, reverse=True)

    # Include rejected items with passed_filters=False
    for ht, reasons in rejected:
        dummy_breakdown = ScoreBreakdown(
            price_score=0.0,
            quality_or_duration_score=0.0,
            stops_or_reviews_score=0.0,
            preference_score=0.0,
            total_score=0.0,
            explanation=f"Rejected: {', '.join(reasons)}",
        )
        scored_list.append(
            ScoredOption(
                item_type="hotel",
                hotel=ht,
                score=0.0,
                breakdown=dummy_breakdown,
                passed_filters=False,
                rejection_reasons=reasons,
            )
        )

    return scored_list


def build_and_rank_plans(
    scored_flights: List[ScoredOption],
    scored_hotels: List[ScoredOption],
    constraints: Constraints,
) -> List[Plan]:
    """
    Pairs top scored flights and hotels into complete travel plans.
    Enforces that combined cost (flight + hotel) strictly satisfies the total budget.
    Plans are sorted by combined composite score and budget efficiency.
    """
    valid_flights = [s.flight for s in scored_flights if s.passed_filters and s.flight]
    valid_hotels = [s.hotel for s in scored_hotels if s.passed_filters and s.hotel]

    plans: List[Plan] = []

    if not valid_flights or not valid_hotels:
        return plans

    # Pair top candidates
    for fl in valid_flights[:4]:
        for ht in valid_hotels[:4]:
            total_cost = round(fl.price_inr + ht.total_price, 2)
            within_budget = total_cost <= constraints.budget_inr
            budget_diff = round(constraints.budget_inr - total_cost, 2)

            # Hard filter: only include combinations that satisfy the total budget
            if not within_budget:
                continue

            # Find individual scores
            fl_score = next((s.score for s in scored_flights if s.flight and s.flight.id == fl.id), 50.0)
            ht_score = next((s.score for s in scored_hotels if s.hotel and s.hotel.id == ht.id), 50.0)
            combo_score = round(0.5 * fl_score + 0.5 * ht_score, 2)

            explanation = (
                f"Combined package with {fl.airline} (₹{fl.price_inr:,.0f}) and {ht.name} (₹{ht.total_price:,.0f}) "
                f"totals ₹{total_cost:,.0f}, leaving ₹{budget_diff:,.0f} savings under your ₹{constraints.budget_inr:,.0f} budget."
            )

            plan = Plan(
                flight=fl,
                hotel=ht,
                total_cost=total_cost,
                currency="INR",
                within_budget=within_budget,
                budget_difference=budget_diff,
                explanation=explanation,
                shortlist_flights=valid_flights[:3],
                shortlist_hotels=valid_hotels[:3],
                approval_status="pending",
            )
            # Store combo score on plan for sorting
            setattr(plan, "_combo_score", combo_score)
            plans.append(plan)

    # Sort plans by composite score
    plans.sort(key=lambda p: getattr(p, "_combo_score", 0.0), reverse=True)
    return plans
