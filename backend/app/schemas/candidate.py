"""
CareerPilot AI: Candidate Profile, Skills, and Goals Pydantic Schemas.
Enforces strict type validation on all incoming API requests and outgoing responses.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Skill Schemas
# ---------------------------------------------------------------------------
class SkillBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    category: str = Field(default="Technical")
    proficiency: str = Field(default="Intermediate")
    is_verified_github: bool = Field(default=False)
    evidence_source: Optional[str] = Field(default=None)


class SkillCreate(SkillBase):
    pass


class SkillResponse(SkillBase):
    id: str
    candidate_id: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Career Goal Schemas
# ---------------------------------------------------------------------------
class CareerGoalBase(BaseModel):
    target_role: str = Field(..., min_length=2, max_length=120)
    target_companies: Optional[str] = Field(default=None)
    target_timeline_months: int = Field(default=3, ge=1, le=24)
    current_gap_score: float = Field(default=0.0, ge=0.0, le=100.0)
    status: str = Field(default="Active")


class CareerGoalCreate(CareerGoalBase):
    pass


class CareerGoalResponse(CareerGoalBase):
    id: str
    candidate_id: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Candidate Profile Schemas
# ---------------------------------------------------------------------------
class CandidateProfileBase(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=120)
    phone: Optional[str] = Field(default=None)
    location: Optional[str] = Field(default="Remote")
    current_title: Optional[str] = Field(default=None)
    target_role: Optional[str] = Field(default=None)
    experience_level: str = Field(default="Fresher")
    years_of_experience: float = Field(default=0.0, ge=0.0)
    bio: Optional[str] = Field(default=None)
    github_username: Optional[str] = Field(default=None)
    linkedin_url: Optional[str] = Field(default=None)
    portfolio_url: Optional[str] = Field(default=None)
    resume_raw_text: Optional[str] = Field(default=None)
    readiness_score: float = Field(default=0.0, ge=0.0, le=100.0)


class CandidateProfileCreate(CandidateProfileBase):
    skills: Optional[List[SkillCreate]] = Field(default_factory=list)
    goals: Optional[List[CareerGoalCreate]] = Field(default_factory=list)


class CandidateProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    current_title: Optional[str] = None
    target_role: Optional[str] = None
    experience_level: Optional[str] = None
    years_of_experience: Optional[float] = None
    bio: Optional[str] = None
    github_username: Optional[str] = None
    linkedin_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    resume_raw_text: Optional[str] = None
    readiness_score: Optional[float] = None


class CandidateProfileResponse(CandidateProfileBase):
    id: str
    created_at: datetime
    updated_at: datetime
    skills: List[SkillResponse] = Field(default_factory=list)
    goals: List[CareerGoalResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class DashboardSummaryResponse(BaseModel):
    """High-level metrics for dashboard cards and readiness visualization."""
    candidate_id: Optional[str] = None
    full_name: str
    target_role: str
    experience_level: str
    readiness_score: float
    total_skills: int
    verified_skills: int
    active_goals_count: int
    primary_goal: Optional[str] = None
    completion_percentage: float
