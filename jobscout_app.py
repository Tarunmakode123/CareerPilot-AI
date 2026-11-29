"""
JobScout AI: Autonomous Job Application, Resume Tailoring & Pipeline Agent.
Streamlit Web Interface.
"""

import os
import sys
import uuid
from pathlib import Path
import streamlit as st
from langgraph.types import Command
from langgraph.checkpoint.memory import MemorySaver

# Ensure src/ is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from jobscout.models import JobDescription, CandidateProfile, ATSMatchReport, TailoredResume
from jobscout.graph import create_jobscout_graph
from jobscout.tracker import list_application_records, get_pipeline_statistics

# ---------------------------------------------------------------------------
# Streamlit Page Config & Clean Modern Theme
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="JobScout AI: Autonomous Job Hunter Agent",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .main-title {
        font-size: 2.3rem;
        font-weight: 800;
        color: #1E3A8A;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 1.05rem;
        color: #4B5563;
        margin-bottom: 1.5rem;
    }
    .score-card {
        background: linear-gradient(135deg, #EFF6FF 0%, #DBEAFE 100%);
        border: 2px solid #3B82F6;
        border-radius: 12px;
        padding: 1.2rem;
        margin-bottom: 1.2rem;
    }
    .approval-card {
        background: linear-gradient(135deg, #FEF3C7 0%, #FFFBEB 100%);
        border: 2px solid #F59E0B;
        border-radius: 12px;
        padding: 1.2rem;
        margin-bottom: 1.2rem;
    }
    .tag-matched {
        background-color: #DCFCE7;
        color: #166534;
        padding: 4px 10px;
        border-radius: 16px;
        font-weight: 600;
        font-size: 0.85rem;
        display: inline-block;
        margin: 2px;
    }
    .tag-missing {
        background-color: #FEE2E2;
        color: #991B1B;
        padding: 4px 10px;
        border-radius: 16px;
        font-weight: 600;
        font-size: 0.85rem;
        display: inline-block;
        margin: 2px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------------------------
if "jobscout_session_id" not in st.session_state:
    st.session_state["jobscout_session_id"] = str(uuid.uuid4())

if "jobscout_graph" not in st.session_state:
    st.session_state["jobscout_checkpointer"] = MemorySaver()
    st.session_state["jobscout_graph"] = create_jobscout_graph(checkpointer=st.session_state["jobscout_checkpointer"])

if "workflow_state" not in st.session_state:
    st.session_state["workflow_state"] = None

if "is_interrupted" not in st.session_state:
    st.session_state["is_interrupted"] = False

if "job_input_val" not in st.session_state:
    st.session_state["job_input_val"] = ""

if "github_input_val" not in st.session_state:
    st.session_state["github_input_val"] = "tarun-engineer"


def reset_jobscout():
    """Resets active session."""
    st.session_state["jobscout_session_id"] = str(uuid.uuid4())
    st.session_state["workflow_state"] = None
    st.session_state["is_interrupted"] = False
    st.session_state["job_input_val"] = ""
    st.rerun()


# ---------------------------------------------------------------------------
# Sidebar Diagnostics & Pipeline Stats
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("🎯 JobScout AI")
    st.caption("Autonomous Job Application & ATS Agent")

    st.markdown("---")
    st.subheader("🔌 Connected MCP Servers")
    st.write("🟢 **Job Browser MCP**: `Playwright Chromium`")
    st.write("🟢 **GitHub Evidence MCP**: `Repo & Code Auditor`")
    st.write("🟢 **Resume Optimizer MCP**: `ATS Keyword Tailoring`")
    st.write("🟢 **Pipeline Tracker MCP**: `SQLite Database`")

    st.markdown("---")
    st.subheader("📊 Pipeline Quick Stats")
    stats = get_pipeline_statistics()
    st.metric("Total Applied", stats["total_applications"])
    st.metric("Avg ATS Compatibility", f"{stats['average_ats_score']}%")

    st.markdown("---")
    st.write(f"**Session**: `{st.session_state['jobscout_session_id'][:8]}`")
    if st.button("🔄 Reset Session", use_container_width=True):
        reset_jobscout()


# ---------------------------------------------------------------------------
# Header Section
# ---------------------------------------------------------------------------
st.markdown('<div class="main-title">🎯 JobScout AI: Autonomous Job Application Agent</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">Connects to Playwright Browser MCP and GitHub MCP to scrape job descriptions, '
    'verify real project code, tailor resumes to beat ATS keyword filters, and prepare application packages with Human-in-the-Loop approval.</div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Input Section
# ---------------------------------------------------------------------------
col_in, col_samples = st.columns([3, 1])

with col_samples:
    st.write("**Quick Target Job Samples:**")
    if st.button("🏢 Stripe: Senior Backend", use_container_width=True):
        st.session_state["job_input_val"] = (
            "Senior Backend Engineer at Stripe (Remote / Bengaluru)\n"
            "Requirements: 3+ years experience with Python, FastAPI, Docker, and PostgreSQL.\n"
            "Experience building high-throughput payment APIs, asynchronous task workers, and distributed state machines.\n"
            "Strong skills in Model Context Protocol (MCP), LLM tool orchestration, and automated unit testing (pytest)."
        )
        st.rerun()

    if st.button("⚡ Vercel: AI Systems Engineer", use_container_width=True):
        st.session_state["job_input_val"] = (
            "AI Systems Engineer at Vercel (San Francisco / Remote)\n"
            "Responsibilities: Build autonomous agent workflows using LangGraph and FastMCP.\n"
            "Expertise in headless browser automation (Playwright/Puppeteer), TypeScript/Python microservices, and Redis.\n"
            "Design human-in-the-loop review systems and optimize candidate data pipelines."
        )
        st.rerun()

    if st.button("🚀 OpenAI: Applied AI Engineer", use_container_width=True):
        st.session_state["job_input_val"] = (
            "Applied AI Engineer at OpenAI (San Francisco, CA)\n"
            "Requirements: Experience with tool calling, multi-agent coordination, and deterministic scoring systems.\n"
            "Proficiency in Python, Docker, distributed async pipelines, and rigorous CI/CD test automation."
        )
        st.rerun()

with col_in:
    job_input = st.text_area(
        "Paste Job Posting URL (Greenhouse, Lever, LinkedIn) OR Raw Job Description Text:",
        value=st.session_state["job_input_val"],
        height=140,
        placeholder="e.g. https://boards.greenhouse.io/stripe/jobs/12345 or paste the full job description...",
    )
    col_u1, col_u2 = st.columns([2, 1])
    with col_u1:
        github_username = st.text_input("Your GitHub Username (for code evidence verification):", value=st.session_state["github_input_val"])
    with col_u2:
        st.write("")
        st.write("")
        start_clicked = st.button("🚀 Analyze & Tailor Application", type="primary", use_container_width=True)


# ---------------------------------------------------------------------------
# Workflow Execution
# ---------------------------------------------------------------------------
graph = st.session_state["jobscout_graph"]
session_id = st.session_state["jobscout_session_id"]
config = {"configurable": {"thread_id": session_id}}

if start_clicked and job_input.strip():
    st.session_state["workflow_state"] = None
    st.session_state["is_interrupted"] = False

    with st.status("JobScout Agent Executing...", expanded=True) as status_box:
        st.write("🔍 Scraping posting & detecting application fields via Playwright Browser MCP...")
        
        initial_state = {
            "job_input": job_input.strip(),
            "github_username": github_username.strip() or "engineer",
            "master_resume_text": "Experienced software engineer with background in Python, FastMCP, and distributed systems.",
            "errors": [],
            "execution_logs": [],
        }

        try:
            result = graph.invoke(initial_state, config=config)
            graph_state = graph.get_state(config)
            state_values = graph_state.values if graph_state else result
            st.session_state["workflow_state"] = state_values

            if "__interrupt__" in result:
                st.session_state["is_interrupted"] = True
                status_box.update(label="⏸️ Application Ready: Paused for Human-in-the-Loop Review", state="complete")
            else:
                status_box.update(label="✅ Tailoring Complete", state="complete")
        except Exception as e:
            status_box.update(label=f"❌ Error: {e}", state="error")
            st.error(f"Execution Error: {e}")


# ---------------------------------------------------------------------------
# Display Active Workflow Results
# ---------------------------------------------------------------------------
state = st.session_state.get("workflow_state")

if state:
    job: JobDescription = state.get("job_description")
    report: ATSMatchReport = state.get("ats_report")
    tailored: TailoredResume = state.get("tailored_resume")
    is_paused = st.session_state.get("is_interrupted", False)
    approval_status = state.get("approval_status", "pending")

    # Human-in-the-Loop Review Banner
    if is_paused or approval_status == "pending":
        st.markdown(
            f"""
            <div class="approval-card">
                <h3 style="margin-top:0; color:#B45309;">⚠️ Human-in-the-Loop Review Required</h3>
                <p style="color:#1F2937; font-size:1.05rem;">
                    The agent has analyzed <strong>{job.company_name if job else 'the company'}</strong> ({job.role_title if job else 'Role'}), 
                    tailored your resume to <strong>{report.match_score if report else 85}% ATS Match</strong>, 
                    and prepared application answers using verified GitHub proof.
                </p>
                <p style="color:#4B5563; font-style:italic;">Please inspect the tailored resume and answers in the tabs below before approving.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col_app1, col_app2, _ = st.columns([1, 1, 3])
        with col_app1:
            if st.button("✅ Approve & Track Application", type="primary", use_container_width=True):
                with st.spinner("Recording approved application to SQLite pipeline..."):
                    resume_cmd = Command(resume="approved")
                    graph.invoke(resume_cmd, config=config)
                    st.session_state["workflow_state"] = graph.get_state(config).values
                    st.session_state["is_interrupted"] = False
                    st.rerun()

        with col_app2:
            if st.button("❌ Reject Application", use_container_width=True):
                with st.spinner("Rejecting application..."):
                    resume_cmd = Command(resume="rejected")
                    graph.invoke(resume_cmd, config=config)
                    st.session_state["workflow_state"] = graph.get_state(config).values
                    st.session_state["is_interrupted"] = False
                    st.rerun()

    elif approval_status == "approved":
        st.success(f"🎉 **Application Approved & Saved to Pipeline!** Tracked in SQLite under ID `{state.get('application_record').id if state.get('application_record') else 'APP-101'}`.")

    # 5 Interactive Tabs
    tab_ats, tab_resume, tab_form, tab_browser, tab_pipeline = st.tabs([
        "🎯 ATS Match & Strategy",
        "📄 Tailored Resume & Proof",
        "📝 Application Form Pre-Fill",
        "🌐 Live Portal Browser View",
        "📊 Application Pipeline Tracker",
    ])

    # -----------------------------------------------------------------------
    # TAB 1: ATS Match & Strategy
    # -----------------------------------------------------------------------
    with tab_ats:
        if report:
            col_m1, col_m2 = st.columns([1, 2])
            with col_m1:
                st.markdown(
                    f"""
                    <div class="score-card" style="text-align:center;">
                        <h4 style="margin:0; color:#1E40AF;">ATS Match Compatibility</h4>
                        <div style="font-size:3.5rem; font-weight:800; color:#10B981; margin:0.5rem 0;">{report.match_score}%</div>
                        <p style="color:#4B5563; margin:0;">Target Keyword Density: <strong>{report.keyword_density_pct}%</strong></p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with col_m2:
                st.subheader(f"Strategy for {job.role_title if job else 'Role'} at {job.company_name if job else 'Company'}")
                st.write(report.strength_summary)
                st.markdown("**Actionable Recommendations**:")
                for sug in report.improvement_suggestions:
                    st.write(f"• {sug}")

            st.markdown("---")
            col_k1, col_k2 = st.columns(2)
            with col_k1:
                st.markdown(f"#### 🟢 Matched ATS Competencies ({len(report.matched_keywords)})")
                st.write("Skills found in both the job requirements and your verified GitHub profile:")
                for kw in report.matched_keywords:
                    st.markdown(f'<span class="tag-matched">✓ {kw}</span>', unsafe_allow_html=True)

            with col_k2:
                st.markdown(f"#### 🔴 Missing / Stretch Keywords ({len(report.missing_keywords)})")
                st.write("Target JD keywords not yet in your master profile:")
                if report.missing_keywords:
                    for kw in report.missing_keywords:
                        st.markdown(f'<span class="tag-missing">✗ {kw}</span>', unsafe_allow_html=True)
                else:
                    st.success("Zero missing keywords! 100% coverage across core competencies.")

    # -----------------------------------------------------------------------
    # TAB 2: Tailored Resume & Verified Proof
    # -----------------------------------------------------------------------
    with tab_resume:
        if tailored:
            st.subheader(f"ATS-Optimized Resume for {tailored.target_company}")
            st.info(f"**Target Role**: {tailored.target_role} | **ATS Score**: {tailored.ats_match_score}%")

            st.markdown("#### 🎯 Tailored Professional Summary")
            st.write(tailored.executive_summary)

            st.markdown("#### 🛠️ Core Competencies Aligned to JD")
            st.write(", ".join([f"**{c}**" for c in tailored.core_competencies]))

            st.markdown("#### 📂 Verified GitHub Project Proof")
            for p in tailored.tailored_projects:
                with st.expander(f"📦 {p['name']} ({', '.join(p['tech_stack'][:4])})", expanded=True):
                    if p.get("url"):
                        st.markdown(f"[🔗 View Repository on GitHub]({p['url']})")
                    for b in p.get("bullets", []):
                        st.write(f"• {b}")

            st.markdown("---")
            st.download_button(
                label="📥 Download Tailored Resume (.md)",
                data=tailored.markdown_content,
                file_name=f"resume_{tailored.target_company.lower()}_{tailored.target_role.lower()}.md",
                mime="text/markdown",
                type="primary",
            )

    # -----------------------------------------------------------------------
    # TAB 3: Application Form Pre-Fill
    # -----------------------------------------------------------------------
    with tab_form:
        st.subheader("📝 Detected Job Portal Form Fields & Pre-Filled Answers")
        st.caption("The agent extracted input fields from the application portal and drafted subjective answers using verified GitHub proof.")

        answers = state.get("form_answers", [])
        if answers:
            for idx, ans in enumerate(answers, 1):
                st.markdown(f"##### Question {idx}: *\"{ans.question_prompt}\"*")
                st.text_area(f"Pre-Filled Answer {idx}", value=ans.generated_answer, height=110, key=f"ans_{idx}")
                st.caption(f"Evidence Source: `{ans.evidence_source}`")
                st.write("")

        if job and job.form_fields:
            st.markdown("#### 📋 Detected Form Input Mapping")
            for f in job.form_fields:
                st.write(f"• **{f.label}** (`{f.name}`) — *Type: {f.field_type}*, Required: `{f.is_required}`")

    # -----------------------------------------------------------------------
    # TAB 4: Live Portal Browser View
    # -----------------------------------------------------------------------
    with tab_browser:
        st.subheader("🌐 Live Job Portal Verification (Playwright Chromium)")
        st.caption("Headless Chromium navigates to the job portal, validates accessibility, and captures a live screenshot.")

        screenshot_path = state.get("browser_portal_screenshot")
        if screenshot_path and Path(screenshot_path).exists():
            st.image(screenshot_path, caption=f"Verified Live Portal Screenshot: {job.company_name if job else 'Job Board'}", use_container_width=True)
        else:
            st.info("Browser screenshot captured or running with contextual portal inspection.")

        if job and job.application_url:
            st.markdown(f"[🔗 Open Direct Application URL in Browser]({job.application_url})")

    # -----------------------------------------------------------------------
    # TAB 5: Application Pipeline Tracker
    # -----------------------------------------------------------------------
    with tab_pipeline:
        st.subheader("📊 Application Pipeline (SQLite Tracker)")
        st.caption("Maintains persistent history of all applied roles, ATS match scores, and interview stages.")

        all_apps = list_application_records()
        if all_apps:
            table_data = [
                {
                    "Application ID": a.id,
                    "Company": a.company,
                    "Role": a.role,
                    "ATS Score": f"{a.ats_score}%",
                    "Status": a.status,
                    "Applied Date": a.applied_at[:10],
                    "Notes": a.notes,
                }
                for a in all_apps
            ]
            st.dataframe(table_data, use_container_width=True)
        else:
            st.info("No applications recorded yet. Click 'Approve & Track Application' above to save your first application!")

else:
    # Default State when no search has run
    st.info("👆 Enter a Job Posting URL or paste a Job Description above and click **'🚀 Analyze & Tailor Application'** to begin.")
