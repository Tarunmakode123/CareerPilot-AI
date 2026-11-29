"""
CareerPilot AI: Candidate Profile & Progress Business Logic Service.
Handles database transactions, default seeding, and dashboard metric computations.
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from backend.app.models.candidate import CandidateProfile, Skill, CareerGoal
from backend.app.schemas.candidate import (
    CandidateProfileCreate,
    CandidateProfileUpdate,
    SkillCreate,
    DashboardSummaryResponse,
)


class CandidateService:
    @staticmethod
    def get_candidate(db: Session, candidate_id: str) -> Optional[CandidateProfile]:
        return db.get(CandidateProfile, candidate_id)

    @staticmethod
    def get_candidate_by_email(db: Session, email: str) -> Optional[CandidateProfile]:
        stmt = select(CandidateProfile).where(CandidateProfile.email == email)
        return db.scalar(stmt)

    @staticmethod
    def get_or_create_default_profile(db: Session) -> CandidateProfile:
        """
        Retrieves the primary active candidate profile, or seeds a clean foundation
        profile if the database is newly initialized.
        """
        stmt = select(CandidateProfile).order_by(CandidateProfile.created_at.asc())
        candidate = db.scalar(stmt)
        if candidate:
            return candidate

        # Seed clean default profile with unverified skills awaiting audit
        new_candidate = CandidateProfile(
            full_name="Alex Mercer",
            email="alex.mercer@careerpilot.ai",
            location="Remote / Hybrid",
            current_title="Software Engineer",
            target_role="AI Systems Engineer",
            experience_level="Junior (1-3y)",
            years_of_experience=2.0,
            bio="Backend engineer transitioning into autonomous AI systems, LangGraph workflows, and scalable tool pipelines.",
            github_username="alex-mercer-dev",
            readiness_score=0.0,  # Un-evaluated in Milestone 1 (Honest baseline)
        )
        db.add(new_candidate)
        db.flush()

        # Seed baseline declared skills
        sample_skills = [
            ("Python", "Language", "Advanced", False),
            ("FastAPI", "Framework", "Intermediate", False),
            ("Docker", "Cloud/DevOps", "Intermediate", False),
            ("PostgreSQL", "Database", "Intermediate", False),
            ("Git", "Tools", "Advanced", False),
        ]
        for name, cat, prof, verified in sample_skills:
            skill = Skill(
                candidate_id=new_candidate.id,
                name=name,
                category=cat,
                proficiency=prof,
                is_verified_github=verified,
            )
            db.add(skill)

        # Seed initial goal
        goal = CareerGoal(
            candidate_id=new_candidate.id,
            target_role="AI Systems Engineer",
            target_companies="Vercel, OpenAI, Anthropic, Databricks",
            target_timeline_months=3,
            status="Active",
        )
        db.add(goal)
        db.commit()
        db.refresh(new_candidate)
        return new_candidate

    @staticmethod
    def create_candidate(db: Session, profile_in: CandidateProfileCreate) -> CandidateProfile:
        candidate = CandidateProfile(
            full_name=profile_in.full_name,
            email=profile_in.email,
            phone=profile_in.phone,
            location=profile_in.location,
            current_title=profile_in.current_title,
            target_role=profile_in.target_role,
            experience_level=profile_in.experience_level,
            years_of_experience=profile_in.years_of_experience,
            bio=profile_in.bio,
            github_username=profile_in.github_username,
            linkedin_url=profile_in.linkedin_url,
            portfolio_url=profile_in.portfolio_url,
            resume_raw_text=profile_in.resume_raw_text,
            readiness_score=profile_in.readiness_score,
        )
        db.add(candidate)
        db.flush()

        if profile_in.skills:
            for s in profile_in.skills:
                db.add(
                    Skill(
                        candidate_id=candidate.id,
                        name=s.name,
                        category=s.category,
                        proficiency=s.proficiency,
                        is_verified_github=s.is_verified_github,
                        evidence_source=s.evidence_source,
                    )
                )

        if profile_in.goals:
            for g in profile_in.goals:
                db.add(
                    CareerGoal(
                        candidate_id=candidate.id,
                        target_role=g.target_role,
                        target_companies=g.target_companies,
                        target_timeline_months=g.target_timeline_months,
                        current_gap_score=g.current_gap_score,
                        status=g.status,
                    )
                )

        db.commit()
        db.refresh(candidate)
        return candidate

    @staticmethod
    def update_candidate(
        db: Session, candidate_id: str, update_in: CandidateProfileUpdate
    ) -> Optional[CandidateProfile]:
        candidate = db.get(CandidateProfile, candidate_id)
        if not candidate:
            return None

        update_data = update_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(candidate, field, value)

        db.commit()
        db.refresh(candidate)
        return candidate

    @staticmethod
    def add_skill(db: Session, candidate_id: str, skill_in: SkillCreate) -> Optional[Skill]:
        candidate = db.get(CandidateProfile, candidate_id)
        if not candidate:
            return None

        skill = Skill(
            candidate_id=candidate_id,
            name=skill_in.name,
            category=skill_in.category,
            proficiency=skill_in.proficiency,
            is_verified_github=skill_in.is_verified_github,
            evidence_source=skill_in.evidence_source,
        )
        db.add(skill)
        db.commit()
        db.refresh(skill)
        return skill

    @staticmethod
    def get_dashboard_summary(db: Session, candidate_id: Optional[str] = None) -> DashboardSummaryResponse:
        if candidate_id:
            candidate = db.get(CandidateProfile, candidate_id)
        else:
            candidate = CandidateService.get_or_create_default_profile(db)

        if not candidate:
            return DashboardSummaryResponse(
                full_name="New Candidate",
                target_role="Not Specified",
                experience_level="Fresher",
                readiness_score=0.0,
                total_skills=0,
                verified_skills=0,
                active_goals_count=0,
                completion_percentage=0.0,
            )

        total_skills = len(candidate.skills)
        verified_skills = sum(1 for s in candidate.skills if s.is_verified_github)
        active_goals = [g for g in candidate.goals if g.status == "Active"]
        primary_goal = active_goals[0].target_role if active_goals else candidate.target_role

        # Profile completeness heuristic
        fields = [
            candidate.full_name,
            candidate.email,
            candidate.current_title,
            candidate.target_role,
            candidate.github_username,
            candidate.bio,
        ]
        completed_fields = sum(1 for f in fields if f)
        completion_pct = round((completed_fields / len(fields)) * 100, 1)

        return DashboardSummaryResponse(
            candidate_id=candidate.id,
            full_name=candidate.full_name,
            target_role=candidate.target_role or "AI Systems Engineer",
            experience_level=candidate.experience_level,
            readiness_score=candidate.readiness_score,
            total_skills=total_skills,
            verified_skills=verified_skills,
            active_goals_count=len(active_goals),
            primary_goal=primary_goal,
            completion_percentage=completion_pct,
        )
