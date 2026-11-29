"""
FastMCP Server: ATS Resume Optimizer & Application Tailoring.

Analyzes Job Descriptions, computes mathematical ATS match scores, tailors resume bullet points
anchored in verified GitHub code evidence, and crafts application responses.
"""

import json
import logging
import sys
from pathlib import Path
from typing import Dict, Any, List
from mcp.server.fastmcp import FastMCP

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from jobscout.models import JobDescription, CandidateProfile, GitHubProject
from jobscout.ats_engine import (
    extract_keywords_from_text,
    compute_ats_match_score,
    generate_tailored_resume,
    generate_form_answers,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ResumeOptimizerMCP")

server = FastMCP(
    name="resume_optimizer",
    instructions="ATS Keyword Analysis, Deterministic Compatibility Scoring, and Resume Tailoring."
)


@server.tool()
def score_resume_ats(jd_text: str, candidate_skills: List[str]) -> Dict[str, Any]:
    """
    Computes mathematical ATS match score and gap analysis for a job description.

    Args:
        jd_text: Full text of the target job description
        candidate_skills: List of candidate's skills and competencies

    Returns:
        Structured ATS Match Report dictionary with match score, matched, and missing keywords.
    """
    target_keywords = extract_keywords_from_text(jd_text)
    report = compute_ats_match_score(
        jd_keywords=target_keywords,
        candidate_skills=candidate_skills,
        github_projects=[],
        raw_resume_text="",
    )
    return report.model_dump()


@server.tool()
def tailor_resume_markdown(
    role_title: str,
    company_name: str,
    jd_text: str,
    candidate_name: str,
    github_username: str,
    candidate_skills: List[str],
) -> Dict[str, Any]:
    """
    Synthesizes an ATS-tailored resume in GitHub-flavored markdown.

    Args:
        role_title: Target role
        company_name: Target company
        jd_text: Job description text
        candidate_name: Full name
        github_username: GitHub username
        candidate_skills: List of candidate's skills

    Returns:
        Dictionary containing executive summary, tailored markdown content, and ATS score.
    """
    job = JobDescription(
        role_title=role_title,
        company_name=company_name,
        raw_text=jd_text,
    )
    candidate = CandidateProfile(
        full_name=candidate_name,
        github_username=github_username,
        master_skills=candidate_skills,
    )
    target_keywords = extract_keywords_from_text(jd_text)
    ats_report = compute_ats_match_score(
        jd_keywords=target_keywords,
        candidate_skills=candidate_skills,
        github_projects=[],
    )
    tailored = generate_tailored_resume(candidate, job, ats_report)
    return tailored.model_dump()


if __name__ == "__main__":
    server.run(transport="stdio")
