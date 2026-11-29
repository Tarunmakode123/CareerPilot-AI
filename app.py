"""
TripScout - Autonomous AI Travel Deal Agent
Streamlit Web User Interface

---------------------------------------------------------------------------
Streamlit Async Architecture Note:
Streamlit executes its script runner in a worker thread where an asyncio event
loop may already be running or managed by Tornado/uvicorn. Directly invoking
`asyncio.run()` in such environments raises "RuntimeError: This event loop is
already running". To handle MCP async clients correctly and prevent UI hangs,
TripScout uses `nest_asyncio` alongside a synchronous bridging helper in
`src/tripscout/graph.py` to seamlessly orchestrate async MCP tool calls.
---------------------------------------------------------------------------
"""

import os
import sys
import uuid
import json
from pathlib import Path
from datetime import datetime
import streamlit as st
import pandas as pd
import altair as alt

# Ensure tripscout package is in python search path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(PROJECT_ROOT))

from langgraph.types import Command
from langgraph.checkpoint.memory import MemorySaver

from tripscout.config import (
    GEMINI_MODEL,
    validate_api_key_present,
    DEFAULT_CURRENCY,
)
from tripscout.models import Constraints, Plan, FlightOption, HotelOption, ScoredOption
from tripscout.graph import create_tripscout_graph
from tripscout.tracker import get_price_history, get_saved_shortlists
from tripscout.logging_utils import read_tool_logs, clear_tool_logs
from tripscout.calendar_sync import generate_google_calendar_url
from tripscout.transit import get_transit_commute_info
from tripscout.alerts import send_telegram_alert
from tripscout.mcp_clients import MCPClientManager
from tripscout.graph import run_coroutine_sync


# ---------------------------------------------------------------------------
# Streamlit Page Configuration & Styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="TripScout - AI Travel Deal Agent",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Clean CSS Styling
st.markdown(
    """
    <style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E3A8A;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #4B5563;
        margin-bottom: 1.5rem;
    }
    .deal-card {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 1.2rem;
        margin-bottom: 1rem;
    }
    .highlight-card {
        background: linear-gradient(135deg, #EFF6FF 0%, #DBEAFE 100%);
        border: 2px solid #3B82F6;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
    }
    .score-badge {
        background-color: #10B981;
        color: white;
        padding: 0.25rem 0.6rem;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.9rem;
    }
    .status-badge-live {
        color: #059669;
        font-weight: 600;
    }
    .status-badge-offline {
        color: #D97706;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------------------------
if "session_id" not in st.session_state:
    st.session_state["session_id"] = str(uuid.uuid4())

if "graph" not in st.session_state:
    st.session_state["checkpointer"] = MemorySaver()
    st.session_state["graph"] = create_tripscout_graph(checkpointer=st.session_state["checkpointer"])

if "workflow_state" not in st.session_state:
    st.session_state["workflow_state"] = None

if "is_interrupted" not in st.session_state:
    st.session_state["is_interrupted"] = False

if "user_query_input" not in st.session_state:
    st.session_state["user_query_input"] = ""

if "auto_search" not in st.session_state:
    st.session_state["auto_search"] = False


def reset_session():
    """Resets session state for a fresh search."""
    st.session_state["session_id"] = str(uuid.uuid4())
    st.session_state["workflow_state"] = None
    st.session_state["is_interrupted"] = False
    st.session_state["user_query_input"] = ""
    st.session_state["auto_search"] = False
    clear_tool_logs()
    st.rerun()


# ---------------------------------------------------------------------------
# Sidebar: System Health & Diagnostics
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("✈️ TripScout")
    st.caption("Autonomous AI Travel Deal Agent")

    st.markdown("---")
    st.subheader("🤖 Agent Configuration")
    st.write(f"**Model**: `{GEMINI_MODEL}`")
    api_ready = validate_api_key_present()
    if api_ready:
        st.success("API Key: Configured (Google AI Studio)")
    else:
        st.warning("API Key: Fallback/Offline Mode")

    st.markdown("---")
    st.subheader("🔌 MCP Tool Status")
    
    # Check live MCP / offline fallback status
    current_state = st.session_state.get("workflow_state", {}) or {}
    is_offline = current_state.get("is_offline_data", False)
    
    if is_offline or not api_ready:
        st.markdown("🟡 **Data Source**: `Offline Verified Fixtures`")
        st.info("Running with verified MCP fixtures for Pune, Indore, Goa, Delhi, and dynamic routes.")
    else:
        st.markdown("🟢 **Data Source**: `Live MCP Tools`")

    st.write("**Travel Search Server**: Ready")
    st.write("**SQLite Price Tracker**: Active")

    st.markdown("---")
    st.subheader("📋 Session Stats")
    st.write(f"**Session ID**: `{st.session_state['session_id'][:8]}`")
    
    if st.button("🔄 Clear Session & Reset", use_container_width=True):
        reset_session()


# ---------------------------------------------------------------------------
# Header Section
# ---------------------------------------------------------------------------
st.markdown('<div class="main-header">✈️ TripScout: AI Travel Deal Agent</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-header">Finds, ranks, and tracks flight & hotel packages using MCP tools, '
    'deterministic mathematical scoring (never LLM hallucinations), and human-in-the-loop approval.</div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Main Query Input Section
# ---------------------------------------------------------------------------
col_input, col_examples = st.columns([3, 1])

with col_examples:
    st.write("**Quick Example Queries:**")
    if st.button("✈️ Pune → Indore (₹15,000)", use_container_width=True):
        st.session_state["user_query_input"] = "Pune to Indore, 3 days, budget ₹15,000, hotels rated 4+, prefer morning flights"
        st.rerun()
    if st.button("🌴 Indore → Goa (₹15,000)", use_container_width=True):
        st.session_state["user_query_input"] = "Indore to Goa, 3 days in January, budget ₹15,000, hotels rated 4+, prefer morning flights"
        st.rerun()
    if st.button("🏙️ Delhi → Mumbai (₹20,000)", use_container_width=True):
        st.session_state["user_query_input"] = "Delhi to Mumbai, 2 nights, budget ₹20,000, hotel rating 4.2+, non-stop flights"
        st.rerun()

with col_input:
    user_query = st.text_input(
        "Enter your travel goal (origin, destination, budget, duration, preferences):",
        value=st.session_state["user_query_input"],
        placeholder="e.g. Pune to Indore, 3 days, budget ₹15,000, hotels rated 4+, prefer morning flights",
    )
    search_clicked = st.button("🚀 Search Deals", type="primary", use_container_width=False)


# ---------------------------------------------------------------------------
# Workflow Execution Handler
# ---------------------------------------------------------------------------
graph = st.session_state["graph"]
session_id = st.session_state["session_id"]
config = {"configurable": {"thread_id": session_id}}

should_search = search_clicked or st.session_state.get("auto_search", False)
if st.session_state.get("auto_search", False):
    st.session_state["auto_search"] = False
    user_query = st.session_state.get("user_query_input", "")

if should_search and user_query:
    st.session_state["workflow_state"] = None
    st.session_state["is_interrupted"] = False

    with st.status("TripScout Agent Executing...", expanded=True) as status_box:
        st.write("🔍 Parsing travel query and validating constraints with Gemini...")
        
        initial_state = {
            "user_request": user_query,
            "session_id": session_id,
            "errors": [],
        }

        # Run workflow up to approval interrupt
        try:
            result = graph.invoke(initial_state, config=config)
            
            # Retrieve checkpointed state
            graph_state = graph.get_state(config)
            state_values = graph_state.values if graph_state else result
            st.session_state["workflow_state"] = state_values

            # Check if interrupted for approval
            if "__interrupt__" in result:
                st.session_state["is_interrupted"] = True
                status_box.update(label="⏸️ Paused at Human-in-the-Loop Approval", state="complete")
            elif state_values.get("clarification_needed"):
                status_box.update(label="❓ Additional Details Needed", state="complete")
            else:
                status_box.update(label="✅ Search Complete", state="complete")

        except Exception as e:
            status_box.update(label=f"❌ Error during execution: {e}", state="error")
            st.error(f"Execution Error: {e}")


# ---------------------------------------------------------------------------
# Display Active Results & State
# ---------------------------------------------------------------------------
state = st.session_state.get("workflow_state")

if state:
    # 1. Clarification & Personalized Form (if prompt was incomplete or missing budget/details)
    if state.get("clarification_needed"):
        partial = state.get("partial_constraints") or {}
        missing = state.get("missing_fields") or []
        
        extracted_origin = partial.get("origin") or ""
        extracted_dest = partial.get("destination") or ""
        extracted_nights = int(partial.get("nights") or 3)
        extracted_pref_time = partial.get("preferred_flight_time") or "morning"
        
        st.markdown(
            f"""
            <div style="background: linear-gradient(135deg, #EFF6FF 0%, #F0FDF4 100%); border: 2px solid #3B82F6; border-radius: 12px; padding: 1.5rem; margin-bottom: 1.5rem;">
                <h3 style="margin-top:0; color:#1E40AF;">🎯 Let's Complete Your Trip Details</h3>
                <p style="color:#374151; font-size:1.05rem; margin-bottom: 0.8rem;">
                    TripScout analyzed your query: <em>"{user_query}"</em>.<br>
                    We extracted key details below. Please set your budget and preferences to proceed:
                </p>
                <div style="display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 0.5rem;">
                    <span style="background:#DBEAFE; color:#1E40AF; padding: 4px 12px; border-radius: 20px; font-weight:600;">🛫 Origin: {extracted_origin if extracted_origin else 'Please Specify'}</span>
                    <span style="background:#DCFCE7; color:#166534; padding: 4px 12px; border-radius: 20px; font-weight:600;">📍 Destination: {extracted_dest if extracted_dest else 'Please Specify'}</span>
                    <span style="background:#FEF3C7; color:#92400E; padding: 4px 12px; border-radius: 20px; font-weight:600;">🗓️ Duration: {extracted_nights} {'nights' if extracted_nights > 1 else 'night'}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("personalized_trip_form"):
            col_f1, col_f2 = st.columns(2)
            with col_f1:
                form_origin = st.text_input("🛫 Origin City / Airport:", value=extracted_origin or "Indore", placeholder="e.g. Indore, Delhi, Mumbai, Pune")
                form_dest = st.text_input("📍 Destination City / Airport:", value=extracted_dest or "Patna", placeholder="e.g. Patna, Goa, Jaipur, Bengaluru")
                form_nights = st.number_input("🗓️ Number of Nights / Days:", min_value=1, max_value=30, value=extracted_nights)

            with col_f2:
                form_budget = st.number_input(
                    "💰 Total Trip Budget (₹ INR for Flights + Hotels):",
                    min_value=1000.0,
                    max_value=1000000.0,
                    value=float(partial.get("budget_inr") or 20000.0),
                    step=1000.0,
                    help="We use this to guarantee 100% budget compliance without LLM hallucinations."
                )
                
                col_sub1, col_sub2 = st.columns(2)
                with col_sub1:
                    time_opts = ["morning", "afternoon", "evening", "night", "any"]
                    cur_idx = time_opts.index(extracted_pref_time) if extracted_pref_time in time_opts else 0
                    form_flight_time = st.selectbox("Preferred Flight Time:", options=time_opts, index=cur_idx)
                with col_sub2:
                    form_rating = st.slider("Min Hotel Rating ⭐:", min_value=3.0, max_value=5.0, value=float(partial.get("min_hotel_rating") or 4.0), step=0.1)

            st.write("")
            submitted = st.form_submit_button("🚀 Find My Travel Deals Now", type="primary", use_container_width=True)

            if submitted:
                new_query = (
                    f"{form_origin} to {form_dest}, {form_nights} days, "
                    f"budget ₹{form_budget:,.0f}, hotels rated {form_rating}+, prefer {form_flight_time} flights"
                )
                st.session_state["user_query_input"] = new_query
                st.session_state["auto_search"] = True
                st.rerun()

    # 2. Editable Constraints Card
    constraints: Constraints = state.get("constraints")
    if constraints:
        with st.expander("🛠️ Extracted Constraints (Click to modify and re-search)", expanded=False):
            col_c1, col_c2, col_c3, col_c4 = st.columns(4)
            with col_c1:
                edit_origin = st.text_input("Origin", value=constraints.origin)
                edit_dest = st.text_input("Destination", value=constraints.destination)
            with col_c2:
                edit_budget = st.number_input("Budget (₹ INR)", min_value=1000.0, max_value=5000000.0, value=float(constraints.budget_inr), step=1000.0)
                edit_nights = st.number_input("Nights", min_value=1, max_value=30, value=int(constraints.nights))
            with col_c3:
                edit_rating = st.slider("Min Hotel Rating", min_value=0.0, max_value=5.0, value=float(constraints.min_hotel_rating), step=0.1)
                time_options = ["morning", "afternoon", "evening", "night", "any"]
                current_time_idx = time_options.index(constraints.preferred_flight_time) if constraints.preferred_flight_time in time_options else 0
                edit_time = st.selectbox("Preferred Flight Time", options=time_options, index=current_time_idx)
            with col_c4:
                edit_prefs = st.text_input("Preferences (comma-separated)", value=", ".join(constraints.preferences))
                st.write("")
                if st.button("🔁 Re-search with Tweak"):
                    new_query = f"{edit_origin} to {edit_dest}, {edit_nights} days, budget ₹{edit_budget:,.0f}, hotels rated {edit_rating}+, prefer {edit_time} flights, preferences: {edit_prefs}"
                    st.session_state["user_query_input"] = new_query
                    st.rerun()

    # 3. Main Tabs View
    plan: Plan = state.get("plan")
    ranked_flights: list[ScoredOption] = state.get("ranked_flights", [])
    ranked_hotels: list[ScoredOption] = state.get("ranked_hotels", [])

    tab_plan, tab_flights, tab_hotels, tab_intel, tab_trace = st.tabs([
        "⭐ Recommended Package & Approval",
        f"🛫 Flights ({len([f for f in ranked_flights if f.passed_filters])})",
        f"🏨 Hotels ({len([h for h in ranked_hotels if h.passed_filters])})",
        "🌐 Live Web Intel & Browser Actions",
        "📊 Agent Trace & Audit Logs",
    ])

    # -----------------------------------------------------------------------
    # TAB 1: Recommended Package & Human Approval
    # -----------------------------------------------------------------------
    with tab_plan:
        if plan:
            # Highlighted Package Summary Card
            st.markdown(
                f"""
                <div class="highlight-card">
                    <h3 style="margin-top:0; color:#1E40AF;">Recommended Travel Package: {constraints.origin} ➔ {constraints.destination}</h3>
                    <p style="font-size:1.1rem; color:#1F2937;"><strong>Total Cost: ₹{plan.total_cost:,.2f} INR</strong> &nbsp;|&nbsp; 
                       Budget: ₹{constraints.budget_inr:,.2f} INR &nbsp;|&nbsp; 
                       <span style="color:#059669; font-weight:700;">₹{plan.budget_difference:,.2f} Savings Under Budget</span>
                    </p>
                    <p style="color:#374151; font-style:italic;">"{plan.explanation}"</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            col_p1, col_p2 = st.columns(2)
            with col_p1:
                fl = plan.flight
                st.markdown("#### 🛫 Flight Selection")
                if fl:
                    st.write(f"**Airline**: {fl.airline} ({fl.flight_number or 'Scheduled'})")
                    st.write(f"**Timing**: Departs {fl.departure_time} ➔ Arrives {fl.arrival_time} ({fl.duration_minutes} mins)")
                    st.write(f"**Stops**: {fl.stops} layover(s)")
                    st.write(f"**Fare**: **₹{fl.price_inr:,.2f} INR**")
                    if fl.booking_url:
                        st.markdown(f"[🔗 View Flight Details]({fl.booking_url})")

            with col_p2:
                ht = plan.hotel
                st.markdown("#### 🏨 Hotel Selection")
                if ht:
                    st.write(f"**Property**: **{ht.name}**")
                    st.write(f"**Location**: {ht.location}")
                    st.write(f"**Rating**: ⭐ **{ht.rating:.1f}/5.0** ({ht.review_count:,} reviews)")
                    st.write(f"**Total Stay ({constraints.nights} nights)**: **₹{ht.total_price:,.2f} INR** (₹{ht.price_per_night:,.2f}/night)")
                    st.write(f"**Amenities**: {', '.join(ht.amenities[:4])}")
                    if ht.booking_url:
                        st.markdown(f"[🔗 View Property Details]({ht.booking_url})")

            # Commute & Transit Proximity Card
            transit_dict = state.get("transit_info")
            if not transit_dict and plan and plan.hotel:
                try:
                    t_info = get_transit_commute_info(
                        airport_code_or_city=constraints.destination,
                        hotel_location=plan.hotel.location,
                        destination=constraints.destination,
                    )
                    transit_dict = t_info.model_dump()
                except Exception:
                    pass

            if transit_dict:
                st.markdown("---")
                st.subheader("🗺️ Commute & Local Proximity")
                col_t1, col_t2 = st.columns([1, 1])
                with col_t1:
                    st.write(f"**Arrival Hub**: {transit_dict['airport']}")
                    st.write(f"**Commute to Property**: **{transit_dict['distance_km']} km** (~{transit_dict['drive_time_mins']} mins drive)")
                    st.write(f"**Est. Prepaid Taxi**: ~₹{transit_dict['taxi_fare_estimate_inr']:,.0f} INR ({transit_dict['recommended_transport']})")
                with col_t2:
                    st.write("**Nearby Attractions & Proximity**:")
                    for att in transit_dict.get("nearby_attractions", []):
                        st.write(f"• **{att['name']}**: {att['distance']}")

            # Price Tracking & Deltas Section
            st.markdown("---")
            st.subheader("📈 Price Tracking & Trend Analysis")
            
            price_changes = plan.price_changes or []
            if price_changes:
                col_tr1, col_tr2 = st.columns(2)
                for i, pc in enumerate(price_changes):
                    target_col = col_tr1 if i % 2 == 0 else col_tr2
                    with target_col:
                        dir_icon = "🟢" if pc.direction == "dropped" else "🔴" if pc.direction == "increased" else "⚪" if pc.direction == "unchanged" else "🔵"
                        st.markdown(f"**{pc.item_name}** ({pc.item_type.title()})")
                        st.write(f"Status: {dir_icon} **{pc.direction.upper()}** | Current: ₹{pc.new_price:,.2f} (Prev: ₹{pc.old_price:,.2f})")
                        if pc.direction != "new":
                            st.write(f"Delta: ₹{pc.difference:+,.2f} ({pc.percentage_change:+.1f}%)")

            # Price History Chart for Selected Flight & Hotel
            if fl:
                history_data = get_price_history(fl.id)
                if len(history_data) >= 2:
                    st.markdown("##### Historical Price Snapshot Trend")
                    df_chart = pd.DataFrame(history_data)
                    df_chart["timestamp"] = pd.to_datetime(df_chart["timestamp"])
                    line_chart = alt.Chart(df_chart).mark_line(point=True).encode(
                        x=alt.X("timestamp:T", title="Snapshot Time"),
                        y=alt.Y("price:Q", title="Price (INR)"),
                        tooltip=["timestamp:T", "price:Q", "name:N"]
                    ).properties(height=220)
                    st.altair_chart(line_chart, use_container_width=True)

            # Human-in-the-Loop Approval Container
            st.markdown("---")
            st.subheader("🛡️ Human Approval Gate (LangGraph Checkpoint)")

            approval_status = state.get("approval_status", "pending")
            is_paused = st.session_state.get("is_interrupted", False)

            if approval_status == "approved":
                st.success("✅ **Plan Approved!** The shortlist has been saved to SQLite, calendar events are compiled, and your itinerary is ready.")
                
                # Action Buttons: Download Itinerary & Calendar Integration
                col_act1, col_act2, col_act3 = st.columns([1, 1, 1])
                
                # 1. Download Markdown Itinerary
                itinerary_path_str = state.get("itinerary_path")
                with col_act1:
                    if itinerary_path_str and Path(itinerary_path_str).exists():
                        itinerary_content = Path(itinerary_path_str).read_text(encoding="utf-8")
                        st.download_button(
                            label="📥 Download Itinerary (.md)",
                            data=itinerary_content,
                            file_name=Path(itinerary_path_str).name,
                            mime="text/markdown",
                            type="primary",
                        )
                
                # 2. Calendar Sync (.ics file)
                with col_act2:
                    ics_path_str = state.get("calendar_ics_path")
                    if not ics_path_str:
                        try:
                            from tripscout.calendar_sync import export_calendar_ics
                            ics_path_str = str(export_calendar_ics(plan, constraints, session_id))
                        except Exception:
                            ics_path_str = None
                    
                    if ics_path_str and Path(ics_path_str).exists():
                        ics_data = Path(ics_path_str).read_bytes()
                        st.download_button(
                            label="📅 Download Calendar (.ics)",
                            data=ics_data,
                            file_name=Path(ics_path_str).name,
                            mime="text/calendar",
                        )

                # 3. Direct Google Calendar 1-Click Link
                with col_act3:
                    dep_date_str = constraints.departure_date or "2025-01-15"
                    try:
                        base_d = datetime.strptime(dep_date_str, "%Y-%m-%d")
                    except Exception:
                        base_d = datetime.now()
                    gcal_url = generate_google_calendar_url(
                        title=f"Trip: {constraints.origin} to {constraints.destination}",
                        start_dt=base_d.replace(hour=8, minute=0),
                        end_dt=base_d.replace(hour=11, minute=0),
                        location=f"{constraints.destination} ({plan.hotel.name if plan.hotel else ''})",
                        details=f"TripScout package: Flight {plan.flight.airline if plan.flight else ''}, Hotel {plan.hotel.name if plan.hotel else ''}. Total: ₹{plan.total_cost:,.0f} INR",
                    )
                    st.markdown(f'<a href="{gcal_url}" target="_blank"><button style="width:100%; padding:0.5rem; background:#2563EB; color:white; border:none; border-radius:6px; font-weight:600; cursor:pointer;">🗓️ Add to Google Calendar</button></a>', unsafe_allow_html=True)

                # 4. Mobile Telegram Alert Status
                st.markdown("#### 📱 Mobile Telegram Deal Alert")
                alert_status = state.get("telegram_alert_status", "Alert ready for dispatch")
                st.info(f"**Alert Dispatch Status**: {alert_status}")
                if st.button("📲 Send Push Notification Alert via Telegram"):
                    alert_msg = f"🌴 TripScout Alert: Your trip to {constraints.destination} is confirmed! Total: ₹{plan.total_cost:,.0f} INR."
                    ok, msg = send_telegram_alert(alert_msg)
                    st.success(f"{msg}")

                if itinerary_path_str and Path(itinerary_path_str).exists():
                    with st.expander("📄 View Full Generated Itinerary", expanded=True):
                        st.markdown(Path(itinerary_path_str).read_text(encoding="utf-8"))

            elif approval_status == "rejected":
                st.info("❌ **Plan Rejected.** No records were saved to permanent storage. Adjust your constraints above to explore other options.")

            elif is_paused or approval_status == "pending":
                st.warning("⚠️ **Human Approval Required**: No files will be generated and no database records will be saved until you explicitly approve this plan.")

                col_btn1, col_btn2, _ = st.columns([1, 1, 3])
                with col_btn1:
                    if st.button("✅ Approve Plan", type="primary", use_container_width=True):
                        with st.spinner("Finalizing approved plan and writing itinerary..."):
                            resume_cmd = Command(resume="approved")
                            final_res = graph.invoke(resume_cmd, config=config)
                            st.session_state["workflow_state"] = graph.get_state(config).values
                            st.session_state["is_interrupted"] = False
                            st.rerun()

                with col_btn2:
                    if st.button("❌ Reject Plan", use_container_width=True):
                        with st.spinner("Rejecting plan..."):
                            resume_cmd = Command(resume="rejected")
                            final_res = graph.invoke(resume_cmd, config=config)
                            st.session_state["workflow_state"] = graph.get_state(config).values
                            st.session_state["is_interrupted"] = False
                            st.rerun()
        else:
            if state.get("clarification_needed"):
                st.info("🎯 **Next Step**: Complete your budget or travel preferences in the personalized form above and click **'🚀 Find My Travel Deals Now'**.")
            else:
                st.info("No approved or compliant package generated yet. Search for a trip above.")

    # -----------------------------------------------------------------------
    # TAB 2: Ranked Flights
    # -----------------------------------------------------------------------
    with tab_flights:
        st.subheader("🛫 Ranked Flight Options")
        st.caption("Filtered and ranked strictly via deterministic Python algorithms (weights: 40% price, 25% duration, 20% stops, 15% departure time).")

        passed_fl = [s for s in ranked_flights if s.passed_filters and s.flight]
        rejected_fl = [s for s in ranked_flights if not s.passed_filters and s.flight]

        if not passed_fl:
            st.warning("No flights passed the hard constraints (budget, stops).")

        for rank_idx, s in enumerate(passed_fl, start=1):
            fl = s.flight
            with st.container():
                st.markdown(
                    f"""
                    <div class="deal-card">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <h4 style="margin:0;">#{rank_idx} {fl.airline} ({fl.flight_number or 'Scheduled'})</h4>
                            <span class="score-badge">Score: {s.score:.1f}/100</span>
                        </div>
                        <p style="margin:0.4rem 0;">
                            <strong>Timing:</strong> {fl.departure_time} ➔ {fl.arrival_time} ({fl.duration_minutes} mins) &nbsp;|&nbsp; 
                            <strong>Stops:</strong> {fl.stops} layover(s) &nbsp;|&nbsp; 
                            <strong>Fare:</strong> <span style="font-size:1.1rem; color:#1E40AF; font-weight:700;">₹{fl.price_inr:,.2f} INR</span>
                        </p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                with st.expander(f"🔍 Why this ranked here (Score: {s.score:.1f}/100)", expanded=False):
                    st.write(s.breakdown.explanation)
                    col_b1, col_b2, col_b3, col_b4 = st.columns(4)
                    col_b1.metric("Price Score (40%)", f"{s.breakdown.price_score:.1f}/100")
                    col_b2.metric("Duration Score (25%)", f"{s.breakdown.quality_or_duration_score:.1f}/100")
                    col_b3.metric("Stops Score (20%)", f"{s.breakdown.stops_or_reviews_score:.1f}/100")
                    col_b4.metric("Time Match (15%)", f"{s.breakdown.preference_score:.1f}/100")

        if rejected_fl:
            with st.expander(f"⚠️ Eliminated by Hard Constraints ({len(rejected_fl)} flights)", expanded=False):
                for s in rejected_fl:
                    st.write(f"• **{s.flight.airline}** (₹{s.flight.price_inr:,.0f}, {s.flight.stops} stops) — *Reason: {', '.join(s.rejection_reasons)}*")

    # -----------------------------------------------------------------------
    # TAB 3: Ranked Hotels
    # -----------------------------------------------------------------------
    with tab_hotels:
        st.subheader("🏨 Ranked Hotel Accommodations")
        st.caption("Filtered and ranked strictly via deterministic Python algorithms (weights: 45% total price, 40% rating, 15% review confidence).")

        passed_ht = [s for s in ranked_hotels if s.passed_filters and s.hotel]
        rejected_ht = [s for s in ranked_hotels if not s.passed_filters and s.hotel]

        if not passed_ht:
            st.warning("No hotels met the minimum star rating or budget constraints.")

        for rank_idx, s in enumerate(passed_ht, start=1):
            ht = s.hotel
            with st.container():
                st.markdown(
                    f"""
                    <div class="deal-card">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <h4 style="margin:0;">#{rank_idx} {ht.name}</h4>
                            <span class="score-badge">Score: {s.score:.1f}/100</span>
                        </div>
                        <p style="margin:0.4rem 0;">
                            <strong>Location:</strong> {ht.location} &nbsp;|&nbsp; 
                            <strong>Rating:</strong> ⭐ {ht.rating:.1f}/5.0 ({ht.review_count:,} reviews) &nbsp;|&nbsp; 
                            <strong>Total Stay:</strong> <span style="font-size:1.1rem; color:#1E40AF; font-weight:700;">₹{ht.total_price:,.2f} INR</span> (₹{ht.price_per_night:,.2f}/night)
                        </p>
                        <p style="color:#64748B; font-size:0.85rem; margin:0;">
                            Amenities: {', '.join(ht.amenities)}
                        </p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                with st.expander(f"🔍 Why this ranked here (Score: {s.score:.1f}/100)", expanded=False):
                    st.write(s.breakdown.explanation)
                    col_h1, col_h2, col_h3 = st.columns(3)
                    col_h1.metric("Price Score (45%)", f"{s.breakdown.price_score:.1f}/100")
                    col_h2.metric("Rating Score (40%)", f"{s.breakdown.quality_or_duration_score:.1f}/100")
                    col_h3.metric("Review Score (15%)", f"{s.breakdown.stops_or_reviews_score:.1f}/100")

        if rejected_ht:
            with st.expander(f"⚠️ Eliminated by Hard Constraints ({len(rejected_ht)} hotels)", expanded=False):
                for s in rejected_ht:
                    st.write(f"• **{s.hotel.name}** (Rating: {s.hotel.rating}, Total: ₹{s.hotel.total_price:,.0f}) — *Reason: {', '.join(s.rejection_reasons)}*")

    # -----------------------------------------------------------------------
    # TAB 4: Live Web Intel & Browser Actions
    # -----------------------------------------------------------------------
    with tab_intel:
        st.subheader("🌐 Live Web Intelligence & Browser Actions")
        st.caption("Demonstrating multi-server MCP capabilities: Brave Search web intelligence and Playwright headless browser automation.")

        col_intel1, col_intel2 = st.columns(2)
        with col_intel1:
            st.markdown("### 🔍 Live Web Deal Intelligence (Brave MCP)")
            st.write("Extracts real-time flight trends, baggage allowances, and neighborhood travel guides.")
            if st.button("🔎 Fetch Live Web Insights for This Route"):
                with st.spinner("Querying Brave Search MCP Server..."):
                    async def _get_intel():
                        mgr = MCPClientManager()
                        return await mgr.search_travel_web_intel(f"{constraints.origin} to {constraints.destination} travel deals")
                    intel_res = run_coroutine_sync(_get_intel())
                    st.session_state["cached_intel"] = intel_res

            intel = st.session_state.get("cached_intel")
            if intel and "results" in intel:
                for item in intel["results"]:
                    st.markdown(f"**[{item['title']}]({item['url']})**")
                    st.write(item["snippet"])
                    st.divider()

        with col_intel2:
            st.markdown("### 🎭 Playwright Live Browser Automation")
            st.write("Launches a real Chromium browser, navigates to Google Flights, and captures a live visual screenshot.")
            if st.button("🚀 Launch Playwright Chromium Inspection"):
                with st.spinner("Launching Chromium, navigating to Google Flights, capturing screenshot..."):
                    async def _browse():
                        mgr = MCPClientManager()
                        return await mgr.browse_flight_deals(
                            origin=constraints.origin,
                            destination=constraints.destination,
                            departure_date=constraints.departure_date or "2025-01-15",
                        )
                    browser_res = run_coroutine_sync(_browse())
                    st.session_state["cached_browser_res"] = browser_res

            b_res = st.session_state.get("cached_browser_res")
            if b_res:
                st.success(b_res.get("message", "Browser navigation completed"))
                st.write(f"**Target URL**: {b_res.get('target_url')}")
                sc_path = b_res.get("screenshot_path")
                if sc_path and Path(sc_path).exists():
                    st.image(str(sc_path), caption=f"Live Chromium capture: {constraints.origin} -> {constraints.destination}")

    # -----------------------------------------------------------------------
    # TAB 5: Agent Trace & Audit Logs
    # -----------------------------------------------------------------------
    with tab_trace:
        st.subheader("📊 Agent Execution Trace & Tool Audit Log")
        st.caption("Step-by-step history read from logs/tool_calls.jsonl for complete execution transparency.")

        logs = read_tool_logs(limit=40)
        if logs:
            df_logs = pd.DataFrame(logs)
            st.dataframe(
                df_logs[["timestamp", "step_name", "tool_name", "duration_ms", "success", "result_summary"]],
                use_container_width=True,
            )
        else:
            st.info("No tool log records captured yet.")

        # Show recorded errors if any
        errors = state.get("errors", [])
        if errors:
            st.markdown("##### ⚠️ Logged Warnings & Handled Errors")
            for err in errors:
                st.error(err)
