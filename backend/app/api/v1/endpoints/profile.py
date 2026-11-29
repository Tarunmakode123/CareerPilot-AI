"""
CareerPilot AI: Candidate Profile REST API Endpoints.
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.schemas.candidate import (
    CandidateProfileCreate,
    CandidateProfileResponse,
    CandidateProfileUpdate,
    SkillCreate,
    SkillResponse,
    DashboardSummaryResponse,
)
from backend.app.services.candidate_service import CandidateService

router = APIRouter()


@router.get(
    "/current",
    response_model=CandidateProfileResponse,
    summary="Get Active Candidate Profile",
)
def get_current_profile(db: Session = Depends(get_db)) -> CandidateProfileResponse:
    """Retrieves current candidate profile or creates initial baseline."""
    return CandidateService.get_or_create_default_profile(db)


@router.get(
    "/dashboard/summary",
    response_model=DashboardSummaryResponse,
    summary="Get Dashboard Summary Metrics",
)
def get_dashboard_summary(
    candidate_id: Optional[str] = None,
    db: Session = Depends(get_db),
) -> DashboardSummaryResponse:
    """Computes high-level metrics for dashboard cards and readiness indicators."""
    return CandidateService.get_dashboard_summary(db, candidate_id)


@router.get(
    "/{candidate_id}",
    response_model=CandidateProfileResponse,
    summary="Get Candidate Profile by ID",
)
def get_profile_by_id(
    candidate_id: str,
    db: Session = Depends(get_db),
) -> CandidateProfileResponse:
    candidate = CandidateService.get_candidate(db, candidate_id)
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate profile with ID '{candidate_id}' not found.",
        )
    return candidate


@router.post(
    "",
    response_model=CandidateProfileResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create New Candidate Profile",
)
def create_profile(
    profile_in: CandidateProfileCreate,
    db: Session = Depends(get_db),
) -> CandidateProfileResponse:
    existing = CandidateService.get_candidate_by_email(db, profile_in.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Candidate with email '{profile_in.email}' already exists.",
        )
    return CandidateService.create_candidate(db, profile_in)


@router.patch(
    "/{candidate_id}",
    response_model=CandidateProfileResponse,
    summary="Update Candidate Profile",
)
def update_profile(
    candidate_id: str,
    update_in: CandidateProfileUpdate,
    db: Session = Depends(get_db),
) -> CandidateProfileResponse:
    updated = CandidateService.update_candidate(db, candidate_id, update_in)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate profile with ID '{candidate_id}' not found.",
        )
    return updated


@router.post(
    "/{candidate_id}/skills",
    response_model=SkillResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add Skill to Candidate Profile",
)
def add_skill(
    candidate_id: str,
    skill_in: SkillCreate,
    db: Session = Depends(get_db),
) -> SkillResponse:
    skill = CandidateService.add_skill(db, candidate_id, skill_in)
    if not skill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Candidate profile with ID '{candidate_id}' not found.",
        )
    return skill
