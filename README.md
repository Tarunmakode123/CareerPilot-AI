# 🚀 CareerPilot AI
## Autonomous Career Preparation & Job Application Agent

> **A production-oriented AI Agent platform engineered to guide software engineers through their complete career journey: Market Skill Gap Auditing, Hands-on Preparation, Practical Assessment, Interview Simulation, Evidence-Based Readiness Certification, and Targeted Job Applications.**

[![Next.js 14](https://img.shields.io/badge/Frontend-Next.js%2014%20App%20Router-black.svg)](https://nextjs.org/)
[![React 18](https://img.shields.io/badge/UI-React%2018%20%2B%20Tailwind-blue.svg)](https://react.dev/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI%20Python%203.13-teal.svg)](https://fastapi.tiangolo.com/)
[![Google Gemini](https://img.shields.io/badge/LLM-Google%20Gemini%20API-orange.svg)](https://ai.google.dev/)
[![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL%20%2F%20SQLAlchemy-blue.svg)](https://www.postgresql.org/)
[![Tests](https://img.shields.io/badge/Tests-9%20Passed%20(100%25)-brightgreen.svg)](file:///backend/tests/)

---

## 1. Milestone 1 Foundation Overview

In accordance with the **Milestone-Based Execution Rules**, Milestone 1 establishes the rock-solid foundation for CareerPilot AI:

1. **Frontend Architecture**: Built from scratch using **Next.js 14 (App Router)**, **React 18**, **TypeScript**, and **Tailwind CSS**. Streamlit has been completely removed in favor of a clean, responsive, professional SaaS interface.
2. **Backend Architecture**: Built with **FastAPI**, **Pydantic v2**, and **SQLAlchemy**. Provides typed REST APIs, input validation, structured logging, and health monitoring.
3. **Google Gemini Centralized AI Layer**: Configured exclusively as the primary LLM provider using the official `google.genai` SDK and `ChatGoogleGenerativeAI` with latency, token tracking, and structured output support.
4. **Database Connectivity**: Full PostgreSQL configuration with SQLAlchemy models (`CandidateProfile`, `Skill`, `CareerGoal`), UUID & Timestamp mixins, and transparent local SQLite fallback for immediate testing.
5. **Responsive Dashboard UI**: Includes 4 KPI overview cards, candidate profile hero, declared skills grid, and visual 6-milestone architecture roadmap.
6. **Docker & DevOps**: Complete `docker-compose.yml`, `infrastructure/docker/Dockerfile.backend`, `infrastructure/docker/Dockerfile.frontend`, and `.env.example`.
7. **Automated Test Suite**: 9 unit and integration tests passing with 100% success rate.

---

## 2. Quick Start & How to Run

### Prerequisites
- Node.js 20+ and pnpm (or npm)
- Python 3.11+ (Python 3.13 tested)
- (Optional) Docker & PostgreSQL

### Step 1: Clone and Configure Environment
Copy the environment template:
```powershell
cp .env.example .env
```
Edit `.env` and configure your Google Gemini API key:
```ini
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
```

### Step 2: Run FastAPI Backend
```powershell
# Set PYTHONPATH and launch uvicorn
$env:PYTHONPATH="."
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
- **Backend API**: `http://localhost:8000`
- **Interactive Swagger Docs**: `http://localhost:8000/docs`
- **Health Check**: `http://localhost:8000/api/v1/health`

### Step 3: Run Next.js Frontend
In a separate terminal:
```powershell
cd frontend
pnpm install
pnpm dev
```
- **Frontend Web Application**: [**http://localhost:3000**](http://localhost:3000)

### Step 4: Run with Docker Compose (Full Stack)
```powershell
docker-compose up --build
```
This boots up PostgreSQL on port 5432, FastAPI on port 8000, and Next.js on port 3000.

---

## 3. Product Modules & Milestone Roadmap

| Milestone | Module | Description | Status |
| :--- | :--- | :--- | :--- |
| **Milestone 1** | **Project Foundation** | Next.js App Router, FastAPI backend, PostgreSQL connectivity, Gemini service layer, Docker setup, Health check API. | **COMPLETED** ✓ |
| **Milestone 2** | **Career Intelligence & Market Gap** | Playwright live JD scraping, GitHub commit & repository auditing, and honest skill gap calculation. | *Next Focus* |
| **Milestone 3** | **Personalized Prep & Practical Assessment** | Adaptive learning sprints, hands-on project challenges, and automated code review with feedback. | *Planned* |
| **Milestone 4** | **Technical Interview Simulation** | Stateful LangGraph interrogator probing deep architecture decisions and systems tradeoffs. | *Planned* |
| **Milestone 5** | **Evidence-Based Job Readiness** | Deterministic Readiness Index (0-100%) and verified candidate engineering proof dossier. | *Planned* |
| **Milestone 6** | **Job Discovery & Application Pipeline** | Targeted portal pre-filling, LangGraph `interrupt()` approval gate, and SQLite/PostgreSQL pipeline tracker. | *Planned* |

---

## 4. Test Suite Execution

Run backend unit and integration tests:
```powershell
$env:PYTHONPATH="."
python -m pytest backend/tests/ -v
```

**Results:**
```
============================= test session starts =============================
collected 9 items

backend/tests/test_candidate_api.py::test_get_current_profile PASSED     [ 11%]
backend/tests/test_candidate_api.py::test_get_dashboard_summary PASSED   [ 22%]
backend/tests/test_candidate_api.py::test_update_candidate_profile PASSED [ 33%]
backend/tests/test_candidate_api.py::test_add_candidate_skill PASSED     [ 44%]
backend/tests/test_gemini_service.py::test_gemini_service_initialization PASSED [ 55%]
backend/tests/test_gemini_service.py::test_gemini_service_text_generation PASSED [ 66%]
backend/tests/test_gemini_service.py::test_gemini_service_structured_output_graceful_fallback PASSED [ 77%]
backend/tests/test_health.py::test_root_endpoint PASSED                  [ 88%]
backend/tests/test_health.py::test_health_check_endpoint PASSED          [100%]

============================== 9 passed in 1.01s ==============================
```
