"""
FastMCP Server: Job Application Pipeline Tracker.

Maintains persistent records of applications, ATS match scores, and interview statuses in SQLite.
"""

import logging
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional
from mcp.server.fastmcp import FastMCP

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from jobscout.tracker import (
    save_application_record,
    list_application_records,
    get_pipeline_statistics,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("PipelineTrackerMCP")

server = FastMCP(
    name="pipeline_tracker",
    instructions="Application Pipeline Tracker managing applied jobs, interview stages, and ATS statistics in SQLite."
)


@server.tool()
def save_application(
    company: str,
    role: str,
    ats_score: float,
    job_url: Optional[str] = None,
    resume_path: Optional[str] = None,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Saves a new job application to the pipeline tracker.

    Args:
        company: Company applied to
        role: Position title
        ats_score: Computed ATS compatibility percentage
        job_url: Optional posting URL
        resume_path: Optional path to tailored markdown/PDF resume
        notes: Optional custom notes

    Returns:
        Structured record confirming tracking with unique application ID.
    """
    rec = save_application_record(
        company=company,
        role=role,
        ats_score=ats_score,
        job_url=job_url,
        tailored_resume_path=resume_path,
        notes=notes,
    )
    return rec.model_dump()


@server.tool()
def get_pipeline_summary() -> Dict[str, Any]:
    """
    Retrieves statistical metrics across the complete job hunt pipeline.

    Returns:
        Summary metrics including total applications, average ATS match score, and status breakdown.
    """
    return get_pipeline_statistics()


@server.tool()
def list_applications(status_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Lists tracked applications with optional filter (e.g. 'Interview', 'Applied', 'Offer').

    Args:
        status_filter: Optional filter string

    Returns:
        List of application records.
    """
    records = list_application_records(status_filter=status_filter)
    return [r.model_dump() for r in records]


if __name__ == "__main__":
    server.run(transport="stdio")
