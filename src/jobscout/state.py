"""
State schema for the JobScout AI LangGraph workflow.
"""

from typing import List, Dict, Any, Optional
from typing_extensions import TypedDict
from jobscout.models import (
    JobDescription,
    CandidateProfile,
    GitHubProject,
    ATSMatchReport,
    TailoredResume,
    FormAnswer,
    ApplicationRecord,
)


class JobScoutState(TypedDict, total=False):
    """
    Workflow state tracked across all LangGraph nodes.
    """
    job_input: str
    github_username: str
    master_resume_text: str
    candidate_profile: Optional[CandidateProfile]
    job_description: Optional[JobDescription]
    github_evidence: List[GitHubProject]
    ats_report: Optional[ATSMatchReport]
    tailored_resume: Optional[TailoredResume]
    form_answers: List[FormAnswer]
    browser_portal_screenshot: Optional[str]
    application_record: Optional[ApplicationRecord]
    approval_status: str  # "pending", "approved", "rejected"
    resume_export_path: Optional[str]
    errors: List[str]
    execution_logs: List[Dict[str, Any]]
    current_node: str
    is_offline: bool
