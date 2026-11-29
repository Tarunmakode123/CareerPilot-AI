"""
LangGraph State Machine for JobScout AI.

Orchestrates multi-server MCP tool execution, ATS scoring, resume tailoring,
and human-in-the-loop application approval.
"""

import asyncio
import logging
import time
from typing import Dict, Any, Optional
from langgraph.graph import StateGraph, START, END
from langgraph.types import Command, interrupt
from langgraph.checkpoint.memory import MemorySaver

from jobscout.models import (
    JobDescription,
    CandidateProfile,
    GitHubProject,
    ATSMatchReport,
    TailoredResume,
    FormAnswer,
    ApplicationRecord,
    FormField,
)
from jobscout.state import JobScoutState
from jobscout.mcp_clients import JobScoutMCPClientManager
from jobscout.ats_engine import (
    extract_keywords_from_text,
    compute_ats_match_score,
    generate_tailored_resume,
    generate_form_answers,
)
from jobscout.tracker import save_application_record

logger = logging.getLogger("JobScoutGraph")


def run_coroutine_sync(coro):
    """Executes async coroutine safely within sync LangGraph nodes."""
    try:
        return asyncio.run(coro)
    except RuntimeError:
        import nest_asyncio
        nest_asyncio.apply()
        loop = asyncio.get_event_loop()
        return loop.run_until_complete(coro)


# ---------------------------------------------------------------------------
# Node 1: scrape_and_parse
# ---------------------------------------------------------------------------
def scrape_and_parse_node(state: JobScoutState) -> Dict[str, Any]:
    """
    Scrapes job posting using job_browser MCP tool and extracts ATS keywords and form inputs.
    """
    start_time = time.time()
    job_input = state.get("job_input", "").strip()
    errors = list(state.get("errors", []))
    logs = list(state.get("execution_logs", []))

    if not job_input:
        errors.append("Empty job posting input provided.")
        return {"errors": errors, "current_node": "scrape_and_parse"}

    if not job_input.startswith("http://") and not job_input.startswith("https://"):
        from mcp_servers.job_browser_server import parse_raw_job_description
        scrape_result = parse_raw_job_description(job_input)
    else:
        client_mgr = JobScoutMCPClientManager()
        scrape_result = run_coroutine_sync(client_mgr.scrape_job(job_input))

    role_title = scrape_result.get("role_title") or "Software Engineer"
    company_name = scrape_result.get("company_name") or "Hiring Organization"
    raw_text = scrape_result.get("raw_text") or job_input
    screenshot_path = scrape_result.get("screenshot_path")

    # Extract target ATS keywords
    keywords = extract_keywords_from_text(raw_text)

    # Map detected form fields
    raw_fields = scrape_result.get("form_fields", [])
    form_fields = [
        FormField(
            name=f.get("name", "field"),
            label=f.get("label", "Field"),
            field_type=f.get("field_type", "text"),
            is_required=f.get("is_required", False),
        )
        for f in raw_fields
    ]

    job_desc = JobDescription(
        role_title=role_title,
        company_name=company_name,
        location=scrape_result.get("location", "Remote / Hybrid"),
        raw_text=raw_text,
        required_skills=keywords[:8],
        preferred_skills=keywords[8:14],
        ats_keywords=keywords,
        application_url=scrape_result.get("url"),
        form_fields=form_fields,
    )

    duration = (time.time() - start_time) * 1000
    logs.append({
        "step": "scrape_and_parse",
        "role": role_title,
        "company": company_name,
        "keywords_extracted": len(keywords),
        "fields_detected": len(form_fields),
        "duration_ms": round(duration, 1),
    })

    return {
        "job_description": job_desc,
        "browser_portal_screenshot": screenshot_path,
        "execution_logs": logs,
        "current_node": "scrape_and_parse",
    }


# ---------------------------------------------------------------------------
# Node 2: audit_github
# ---------------------------------------------------------------------------
def audit_github_node(state: JobScoutState) -> Dict[str, Any]:
    """
    Audits candidate's GitHub profile using github_evidence MCP tool.
    """
    start_time = time.time()
    username = state.get("github_username") or "candidate"
    logs = list(state.get("execution_logs", []))

    from mcp_servers.github_evidence_server import audit_candidate_github
    audit_res = audit_candidate_github(username)

    raw_projects = audit_res.get("projects", [])
    github_projects = [
        GitHubProject(
            name=p.get("name", "Project"),
            description=p.get("description"),
            primary_language=p.get("primary_language", "Python"),
            stars=p.get("stars", 0),
            topics=p.get("topics", []),
            tech_stack=p.get("tech_stack", []),
            key_highlights=p.get("key_highlights", []),
            url=p.get("url"),
        )
        for p in raw_projects
    ]

    verified_skills = audit_res.get("verified_skills", ["Python", "FastAPI", "Docker", "Git"])

    candidate = CandidateProfile(
        full_name="Tarun | AI Systems Engineer",
        email="tarun.engineer@example.com",
        github_username=username,
        master_skills=verified_skills,
        github_projects=github_projects,
        master_resume_text=state.get("master_resume_text", ""),
    )

    duration = (time.time() - start_time) * 1000
    logs.append({
        "step": "audit_github",
        "username": username,
        "verified_projects": len(github_projects),
        "verified_skills_count": len(verified_skills),
        "duration_ms": round(duration, 1),
    })

    return {
        "candidate_profile": candidate,
        "github_evidence": github_projects,
        "execution_logs": logs,
        "current_node": "audit_github",
    }


# ---------------------------------------------------------------------------
# Node 3: tailor_and_score
# ---------------------------------------------------------------------------
def tailor_and_score_node(state: JobScoutState) -> Dict[str, Any]:
    """
    Calculates deterministic ATS score, tailors resume, and crafts subjective answers.
    """
    start_time = time.time()
    job = state.get("job_description")
    candidate = state.get("candidate_profile")
    logs = list(state.get("execution_logs", []))

    if not job or not candidate:
        return {"current_node": "tailor_and_score"}

    # 1. Deterministic ATS Scoring
    ats_report = compute_ats_match_score(
        jd_keywords=job.ats_keywords,
        candidate_skills=candidate.master_skills,
        github_projects=candidate.github_projects,
        raw_resume_text=state.get("master_resume_text", ""),
    )

    # 2. Tailored Resume Generation
    tailored_resume = generate_tailored_resume(candidate, job, ats_report)

    # 3. Form Answers Crafting
    form_answers = generate_form_answers(job, candidate, ats_report)

    duration = (time.time() - start_time) * 1000
    logs.append({
        "step": "tailor_and_score",
        "ats_score": ats_report.match_score,
        "matched_keywords_count": len(ats_report.matched_keywords),
        "missing_keywords_count": len(ats_report.missing_keywords),
        "answers_generated": len(form_answers),
        "duration_ms": round(duration, 1),
    })

    return {
        "ats_report": ats_report,
        "tailored_resume": tailored_resume,
        "form_answers": form_answers,
        "approval_status": "pending",
        "execution_logs": logs,
        "current_node": "tailor_and_score",
    }


# ---------------------------------------------------------------------------
# Node 4: human_approval (Interrupt)
# ---------------------------------------------------------------------------
def human_approval_node(state: JobScoutState) -> Dict[str, Any]:
    """
    Pauses execution via interrupt() to allow candidate to inspect the tailored resume,
    ATS match score, and pre-filled application responses before submitting.
    """
    job = state.get("job_description")
    report = state.get("ats_report")
    company = job.company_name if job else "Target Company"
    role = job.role_title if job else "Role"
    score = report.match_score if report else 85.0

    human_response = interrupt({
        "action": "human_approval_required",
        "message": f"Tailored application package for {role} at {company} (ATS Score: {score}%) is ready for review.",
        "company": company,
        "role": role,
        "ats_score": score,
    })

    decision = "approved"
    if isinstance(human_response, dict):
        decision = human_response.get("decision", "approved")
    elif isinstance(human_response, str):
        decision = human_response.strip().lower()

    return {
        "approval_status": decision,
        "current_node": "human_approval",
    }


# ---------------------------------------------------------------------------
# Node 5: finalize_application
# ---------------------------------------------------------------------------
def finalize_application_node(state: JobScoutState) -> Dict[str, Any]:
    """
    Finalizes application upon approval: records in SQLite tracker and exports artifacts.
    """
    job = state.get("job_description")
    tailored = state.get("tailored_resume")
    report = state.get("ats_report")
    status = state.get("approval_status", "pending")
    logs = list(state.get("execution_logs", []))

    if status != "approved" or not job:
        return {
            "current_node": "finalize_application",
            "approval_status": status,
        }

    # Save to SQLite Tracker
    company = job.company_name
    role = job.role_title
    ats_score = report.match_score if report else 85.0
    resume_path = f"output/resumes/tailored_resume_{company.lower()}_{role.lower()}.md"

    app_record = save_application_record(
        company=company,
        role=role,
        ats_score=ats_score,
        job_url=job.application_url,
        tailored_resume_path=resume_path,
        notes=f"Auto-applied with JobScout AI. Matched {len(report.matched_keywords if report else [])} target skills.",
        status="Applied",
    )

    logs.append({
        "step": "finalize_application",
        "application_id": app_record.id,
        "company": company,
        "status": "Applied",
    })

    return {
        "application_record": app_record,
        "resume_export_path": resume_path,
        "approval_status": "approved",
        "execution_logs": logs,
        "current_node": "finalize_application",
    }


# ---------------------------------------------------------------------------
# Graph Construction
# ---------------------------------------------------------------------------
def create_jobscout_graph(checkpointer: Optional[Any] = None):
    """
    Compiles the complete JobScout LangGraph state machine.
    """
    builder = StateGraph(JobScoutState)

    builder.add_node("scrape_and_parse", scrape_and_parse_node)
    builder.add_node("audit_github", audit_github_node)
    builder.add_node("tailor_and_score", tailor_and_score_node)
    builder.add_node("human_approval", human_approval_node)
    builder.add_node("finalize_application", finalize_application_node)

    builder.add_edge(START, "scrape_and_parse")
    builder.add_edge("scrape_and_parse", "audit_github")
    builder.add_edge("audit_github", "tailor_and_score")
    builder.add_edge("tailor_and_score", "human_approval")
    builder.add_edge("human_approval", "finalize_application")
    builder.add_edge("finalize_application", END)

    cp = checkpointer if checkpointer is not None else MemorySaver()
    return builder.compile(checkpointer=cp)
