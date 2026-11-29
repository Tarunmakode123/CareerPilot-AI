"""
Comprehensive Unit and Integration Test Suite for JobScout AI.

Tests:
1. Pydantic Models & State Schemas
2. ATS Engine: Keyword extraction, deterministic scoring, resume tailoring, and Q&A
3. SQLite Pipeline Tracker: Record persistence, metrics, and querying
4. GitHub Evidence Audit
5. Job Browser Form Detection
6. LangGraph State Machine: Execution, Human-in-the-Loop Interrupt, and Resumption
"""

import os
import tempfile
import pytest
from pathlib import Path

# Force offline deterministic mode for fast, rock-solid tests
os.environ["JOBSCOUT_OFFLINE_MODE"] = "1"
os.environ["JOBSCOUT_CONNECT_MCP"] = "0"

from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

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
from jobscout.ats_engine import (
    extract_keywords_from_text,
    compute_ats_match_score,
    generate_tailored_resume,
    generate_form_answers,
)
from jobscout.tracker import (
    init_db,
    save_application_record,
    list_application_records,
    get_pipeline_statistics,
    update_application_status,
)
from jobscout.graph import create_jobscout_graph


# ============================================================================
# 1. Pydantic Models & Validation Tests
# ============================================================================
class TestJobScoutModels:
    def test_job_description_model(self):
        field = FormField(
            name="years_experience",
            label="Years of Experience",
            field_type="number",
            is_required=True,
        )
        jd = JobDescription(
            role_title="Senior AI Engineer",
            company_name="Anthropic",
            location="San Francisco, CA / Remote",
            raw_text="We need someone proficient in Python, PyTorch, LangGraph, and Kubernetes.",
            required_skills=["Python", "PyTorch", "LangGraph"],
            preferred_skills=["Kubernetes", "FastAPI"],
            ats_keywords=["python", "pytorch", "langgraph", "kubernetes", "fastapi"],
            application_url="https://jobs.lever.co/anthropic/123",
            form_fields=[field],
        )
        assert jd.role_title == "Senior AI Engineer"
        assert len(jd.ats_keywords) == 5
        assert jd.form_fields[0].name == "years_experience"

    def test_candidate_profile_and_projects(self):
        project = GitHubProject(
            name="rag-optimizer",
            description="High-throughput RAG search using Milvus and LangChain",
            primary_language="Python",
            stars=142,
            topics=["rag", "llm", "milvus"],
            tech_stack=["Python", "Milvus", "FastAPI", "Docker"],
            key_highlights=["Reduced search latency by 45%", "142 GitHub stars"],
        )
        candidate = CandidateProfile(
            full_name="Tarun Engineer",
            email="tarun@example.com",
            github_username="tarun-dev",
            master_skills=["Python", "Docker", "FastAPI", "PyTorch", "LangGraph"],
            github_projects=[project],
            master_resume_text="Experienced Software Engineer with strong background in distributed systems and LLMs.",
        )
        assert candidate.github_username == "tarun-dev"
        assert len(candidate.github_projects) == 1
        assert candidate.github_projects[0].stars == 142

    def test_ats_match_report_model(self):
        report = ATSMatchReport(
            match_score=87.5,
            matched_keywords=["python", "fastapi", "docker"],
            missing_keywords=["kubernetes"],
            keyword_density_pct=75.0,
            strength_summary="Strong technical alignment with target competencies",
            improvement_suggestions=["Emphasize cluster orchestration in summary"],
        )
        assert report.match_score == 87.5
        assert "kubernetes" in report.missing_keywords
        assert report.keyword_density_pct == 75.0


# ============================================================================
# 2. ATS Engine Tests (Deterministic Keyword Extraction & Scoring)
# ============================================================================
class TestATSEngine:
    SAMPLE_JD = """
    Job Title: Senior Backend & AI Systems Engineer at Scale AI
    Requirements:
    - Minimum 4+ years experience with Python and FastAPI.
    - Deep hands-on experience building agents using LangChain or LangGraph.
    - Solid understanding of Docker, Kubernetes, PostgreSQL, and Redis caching.
    - Strong familiarity with REST APIs, Microservices, and CI/CD pipelines.
    - Nice to have: AWS or GCP cloud infrastructure and PyTorch fine-tuning.
    """

    def test_extract_keywords(self):
        keywords = extract_keywords_from_text(self.SAMPLE_JD)
        assert isinstance(keywords, list)
        assert len(keywords) > 0
        # Check standard technical terms are detected
        lower_keywords = [k.lower() for k in keywords]
        assert "python" in lower_keywords
        assert any(k in lower_keywords for k in ["fastapi", "docker", "kubernetes", "langgraph", "redis", "postgresql"])

    def test_deterministic_scoring(self):
        jd_keywords = ["python", "fastapi", "langgraph", "docker", "kubernetes", "redis", "postgresql"]
        candidate_skills = ["Python", "FastAPI", "Docker", "PostgreSQL", "Redis"]
        project = GitHubProject(
            name="langgraph-agent",
            description="Multi-agent workflow engine built on LangGraph and Python",
            primary_language="Python",
            stars=50,
            topics=["langgraph", "agent"],
            tech_stack=["Python", "LangGraph", "FastAPI"],
            key_highlights=["Integrated multi-server tools"],
        )

        report1 = compute_ats_match_score(
            jd_keywords=jd_keywords,
            candidate_skills=candidate_skills,
            github_projects=[project],
            raw_resume_text="Senior Engineer building Python, FastAPI, Docker systems and LangGraph agents.",
        )
        report2 = compute_ats_match_score(
            jd_keywords=jd_keywords,
            candidate_skills=candidate_skills,
            github_projects=[project],
            raw_resume_text="Senior Engineer building Python, FastAPI, Docker systems and LangGraph agents.",
        )

        # Determinism guarantee: identical inputs yield identical score
        assert report1.match_score == report2.match_score
        assert report1.match_score >= 70.0
        assert "kubernetes" in report1.missing_keywords
        assert "python" in report1.matched_keywords

    def test_tailored_resume_generation(self):
        candidate = CandidateProfile(
            full_name="Tarun | AI Engineer",
            email="tarun@example.com",
            github_username="tarun",
            master_skills=["Python", "FastAPI", "Docker", "LangGraph"],
            github_projects=[
                GitHubProject(
                    name="agent-core",
                    description="Autonomous agent system",
                    primary_language="Python",
                    stars=30,
                    topics=["agents"],
                    tech_stack=["Python", "LangGraph"],
                    key_highlights=["Zero-hallucination execution"],
                )
            ],
            master_resume_text="AI and Backend Engineer with 4 years experience.",
        )
        job = JobDescription(
            role_title="AI Systems Engineer",
            company_name="Cohere",
            location="Remote",
            raw_text="Seeking AI Systems Engineer experienced in Python and LangGraph.",
            required_skills=["Python", "LangGraph"],
            preferred_skills=["Docker"],
            ats_keywords=["python", "langgraph", "docker"],
        )
        report = compute_ats_match_score(
            jd_keywords=job.ats_keywords,
            candidate_skills=candidate.master_skills,
            github_projects=candidate.github_projects,
            raw_resume_text=candidate.master_resume_text,
        )

        tailored = generate_tailored_resume(candidate, job, report)
        assert isinstance(tailored, TailoredResume)
        assert "Cohere" in tailored.markdown_content or "AI Systems Engineer" in tailored.markdown_content
        assert len(tailored.core_competencies) > 0
        assert len(tailored.tailored_projects) > 0

    def test_form_answers_crafting(self):
        candidate = CandidateProfile(
            full_name="Tarun",
            email="tarun@example.com",
            github_username="tarun",
            master_skills=["Python", "FastAPI", "LangGraph"],
            github_projects=[],
            master_resume_text="Experienced engineer",
        )
        job = JobDescription(
            role_title="Backend Engineer",
            company_name="Stripe",
            location="Remote",
            raw_text="Build scalable financial infrastructure.",
            required_skills=["Python", "FastAPI"],
            preferred_skills=[],
            ats_keywords=["python", "fastapi"],
            form_fields=[
                FormField(name="why_join", label="Why do you want to join Stripe?", field_type="textarea"),
                FormField(name="experience_years", label="Years of Python experience?", field_type="number"),
            ],
        )
        report = compute_ats_match_score(
            jd_keywords=job.ats_keywords,
            candidate_skills=candidate.master_skills,
            github_projects=[],
            raw_resume_text="4 years experience",
        )

        answers = generate_form_answers(job, candidate, report)
        assert len(answers) >= 1
        assert all(isinstance(a, FormAnswer) for a in answers)
        assert any("interested in joining" in a.question_prompt.lower() for a in answers)
        assert all(len(a.generated_answer) > 20 for a in answers)


# ============================================================================
# 3. SQLite Pipeline Tracker Tests
# ============================================================================
class TestPipelineTracker:
    def setup_method(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_pipeline.db"
        init_db(self.db_path)

    def teardown_method(self):
        self.temp_dir.cleanup()

    def test_save_and_retrieve_application(self):
        record = save_application_record(
            company="OpenAI",
            role="Research Engineer",
            ats_score=94.2,
            job_url="https://openai.com/careers/1",
            notes="Applied with tailored GitHub highlights",
            status="Applied",
            db_path=self.db_path,
        )
        assert record.id is not None
        assert record.company == "OpenAI"
        assert record.ats_score == 94.2

        all_records = list_application_records(db_path=self.db_path)
        assert len(all_records) == 1
        assert all_records[0].role == "Research Engineer"

    def test_update_status_and_stats(self):
        rec1 = save_application_record(
            company="Meta",
            role="Systems Engineer",
            ats_score=88.0,
            status="Applied",
            db_path=self.db_path,
        )
        rec2 = save_application_record(
            company="Google",
            role="Cloud Engineer",
            ats_score=92.0,
            status="Applied",
            db_path=self.db_path,
        )

        update_application_status(rec1.id, "Interviewing", db_path=self.db_path)

        stats = get_pipeline_statistics(db_path=self.db_path)
        assert stats["total_applications"] == 2
        assert stats["status_breakdown"]["Interviewing"] == 1
        assert stats["status_breakdown"]["Applied"] == 1
        assert stats["average_ats_score"] == 90.0


# ============================================================================
# 4. LangGraph State Machine & Human Approval Interrupt Tests
# ============================================================================
class TestJobScoutGraph:
    def test_graph_compilation_and_structure(self):
        checkpointer = MemorySaver()
        graph = create_jobscout_graph(checkpointer=checkpointer)
        assert graph is not None

    def test_graph_execution_pauses_at_approval_interrupt(self):
        checkpointer = MemorySaver()
        graph = create_jobscout_graph(checkpointer=checkpointer)
        thread_id = "test-thread-approval-gate"
        config = {"configurable": {"thread_id": thread_id}}

        initial_state = {
            "job_input": "Company: Databricks\nRole: Platform Engineer\nSkills: Python, Spark, Kubernetes, Docker, Go",
            "candidate_name": "Tarun",
            "candidate_email": "tarun@example.com",
            "github_username": "tarun-dev",
            "master_resume_text": "Experienced Systems Engineer proficient in Python, Docker, Kubernetes, and Spark.",
            "execution_logs": [],
            "errors": [],
        }

        # Step 1: Run graph until the interrupt in human_approval
        result = graph.invoke(initial_state, config=config)

        # Check that it paused at human_approval
        assert "__interrupt__" in result
        assert len(result["__interrupt__"]) > 0
        interrupt_data = result["__interrupt__"][0].value
        assert interrupt_data["action"] == "human_approval_required"
        assert interrupt_data["company"] == "Databricks"

        # Step 2: Resume with approved decision
        resumed_result = graph.invoke(
            Command(resume={"decision": "approved"}),
            config=config,
        )

        # Confirm completion to finalize_application
        assert resumed_result.get("approval_status") == "approved"
        assert resumed_result.get("application_record") is not None
        assert resumed_result["application_record"].company == "Databricks"
        assert resumed_result["application_record"].status == "Applied"


# ============================================================================
# 5. FastMCP Server Tools Direct Verification Tests
# ============================================================================
class TestFastMCPServers:
    def test_job_browser_server_parse_raw_text(self):
        from mcp_servers.job_browser_server import parse_raw_job_description
        raw = "Company: Stripe\nRole: Staff Backend Engineer\nLooking for Go, Python, and Distributed Systems."
        res = parse_raw_job_description(raw)
        assert res["status"] == "success"
        assert res["company_name"] == "Stripe"
        assert res["role_title"] == "Staff Backend Engineer"
        assert len(res["form_fields"]) > 0

    def test_github_evidence_server_offline_audit(self):
        from mcp_servers.github_evidence_server import audit_candidate_github, verify_skill_in_github
        audit = audit_candidate_github("tarun-engineer")
        assert "projects" in audit
        assert len(audit["projects"]) >= 2
        assert any("tripscout" in p["name"].lower() or "distributed" in p["name"].lower() for p in audit["projects"])

        # Test skill verification
        verified = verify_skill_in_github(skill_name="Python", github_username="tarun-engineer")
        assert verified["verified"] is True
        assert len(verified["evidence_sources"]) > 0

    def test_resume_optimizer_server_tools(self):
        from mcp_servers.resume_optimizer_server import score_resume_ats
        res = score_resume_ats(
            jd_text="Senior Python Engineer with Docker and Kubernetes experience",
            candidate_skills=["Python", "Docker", "FastAPI"],
        )
        assert res["match_score"] > 50.0
        assert "python" in [k.lower() for k in res["matched_keywords"]]

    def test_pipeline_tracker_server_tools(self):
        from mcp_servers.pipeline_tracker_server import save_application, get_pipeline_summary
        app_res = save_application(
            company="Anthropic",
            role="Systems Engineer",
            ats_score=91.5,
            notes="Evaluated via FastMCP tool suite",
        )
        assert app_res["company"] == "Anthropic"
        assert app_res["ats_score"] == 91.5

        summary = get_pipeline_summary()
        assert summary["total_applications"] >= 1

