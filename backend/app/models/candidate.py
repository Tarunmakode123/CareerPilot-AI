"""
CareerPilot AI: Candidate Profile, Skills, and Goals Database Models.
"""

from typing import List, Optional
from sqlalchemy import String, Float, Text, Boolean, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.models.base import Base, UUIDMixin, TimestampMixin


class CandidateProfile(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "candidate_profiles"

    full_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, default="Remote")
    
    # Career Persona
    current_title: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    target_role: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    experience_level: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="Fresher",  # Fresher, Junior (1-3y), Mid-Level (3-5y), Senior (5+y)
    )
    years_of_experience: Mapped[float] = mapped_column(Float, default=0.0)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Online Presence & Proof
    github_username: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    portfolio_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    resume_raw_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Readiness & Progression Score (0.0 to 100.0)
    readiness_score: Mapped[float] = mapped_column(Float, default=0.0)

    # Relationships
    skills: Mapped[List["Skill"]] = relationship(
        "Skill", back_populates="candidate", cascade="all, delete-orphan", lazy="selectin"
    )
    goals: Mapped[List["CareerGoal"]] = relationship(
        "CareerGoal", back_populates="candidate", cascade="all, delete-orphan", lazy="selectin"
    )


class Skill(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "candidate_skills"

    candidate_id: Mapped[str] = mapped_column(String(36), ForeignKey("candidate_profiles.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    category: Mapped[str] = mapped_column(
        String(50), default="Technical"  # Language, Framework, Database, Cloud/DevOps, System Design, Soft Skill
    )
    proficiency: Mapped[str] = mapped_column(
        String(30), default="Intermediate"  # Beginner, Intermediate, Advanced, Expert
    )
    is_verified_github: Mapped[bool] = mapped_column(Boolean, default=False)
    evidence_source: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    candidate: Mapped["CandidateProfile"] = relationship("CandidateProfile", back_populates="skills")


class CareerGoal(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "career_goals"

    candidate_id: Mapped[str] = mapped_column(String(36), ForeignKey("candidate_profiles.id"), nullable=False)
    target_role: Mapped[str] = mapped_column(String(120), nullable=False)
    target_companies: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)  # Comma-separated or JSON
    target_timeline_months: Mapped[int] = mapped_column(Integer, default=3)
    current_gap_score: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(40), default="Active")  # Active, In Progress, Achieved

    candidate: Mapped["CandidateProfile"] = relationship("CandidateProfile", back_populates="goals")
