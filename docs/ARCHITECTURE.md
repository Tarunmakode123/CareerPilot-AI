# CareerPilot AI: System Architecture & Technical Specifications

> **Autonomous Career Preparation & Job Application Agent System**
> Production-grade architecture orchestrating Google Gemini AI, LangGraph stateful agent workflows, FastAPI, PostgreSQL, and Next.js App Router.

---

## 1. System Overview

CareerPilot AI is designed to guide software engineers through their complete career transition:
1. **Career Intelligence**: Dynamic role matching and market requirement mapping.
2. **Personalized Preparation**: Personalized sprint roadmaps targeting verified skill deltas.
3. **Practical Assessment**: System design scenarios and automated code reviews.
4. **Interview Simulation**: Stateful LangGraph interviewer probing technical tradeoffs.
5. **Job Readiness Evaluation**: Mathematical Readiness Index (0-100%) backed by GitHub repository proof.
6. **Job Discovery & Auto-Application**: Targeted opening discovery, Playwright form pre-filling, and human-in-the-loop review checkpoints.

---

## 2. Milestone 1 Architecture

```mermaid
flowchart TD
    subgraph Frontend["Next.js App Router Frontend (Port 3000)"]
        Layout["Root Layout (Sidebar + Header)"]
        OverviewPage["Overview Dashboard (app/page.tsx)"]
        ProfilePage["Candidate Profile (app/profile/page.tsx)"]
        ModulePlaceholders["Locked Milestone Placeholders (M2-M6)"]
        APIClient["Typed API Client (lib/api.ts)"]
    end

    subgraph Backend["FastAPI Backend (Port 8000)"]
        Router["API v1 Router (/api/v1)"]
        HealthEP["Health & Telemetry Endpoint (/health)"]
        ProfileEP["Candidate Profile Endpoints (/profile/*)"]
        CandService["Candidate Service Layer"]
        GeminiService["Centralized Gemini Service Layer"]
    end

    subgraph DataLayer["Data & Persistence Layer"]
        DBEngine["SQLAlchemy Engine (Connection Pool)"]
        PG["PostgreSQL (Production / Docker)"]
        SQLite["SQLite (Local Resilient Fallback)"]
        Models["Models: CandidateProfile, Skill, CareerGoal"]
    end

    subgraph LLM["Exclusive AI Engine"]
        GeminiSDK["Google Gen AI Python SDK (google.genai)"]
        GeminiModel["gemini-2.5-flash / text-embedding-004"]
    end

    Layout --> OverviewPage
    Layout --> ProfilePage
    Layout --> ModulePlaceholders
    OverviewPage --> APIClient
    ProfilePage --> APIClient
    APIClient -- "REST / JSON" --> Router
    Router --> HealthEP
    Router --> ProfileEP
    ProfileEP --> CandService
    HealthEP --> GeminiService
    CandService --> DBEngine
    DBEngine --> PG
    DBEngine --> SQLite
    DBEngine --> Models
    GeminiService --> GeminiSDK
    GeminiSDK --> GeminiModel
```

---

## 3. Directory Layout

```
careerpilot-ai/
├── frontend/                     # Next.js 14 App Router Frontend
│   ├── app/                      # Routes & Pages
│   │   ├── layout.tsx            # Root layout with Sidebar and Header
│   │   ├── globals.css           # Tailwind base styles and theme
│   │   ├── page.tsx              # Overview Dashboard (Server Component)
│   │   ├── profile/page.tsx      # Candidate Profile Editor (Client Component)
│   │   ├── skill-gap/page.tsx    # Milestone 2 placeholder
│   │   ├── roadmap/page.tsx      # Milestone 3 placeholder
│   │   ├── assessments/page.tsx  # Milestone 3 placeholder
│   │   ├── interviews/page.tsx   # Milestone 4 placeholder
│   │   ├── readiness/page.tsx    # Milestone 5 placeholder
│   │   ├── jobs/page.tsx         # Milestone 6 placeholder
│   │   ├── applications/page.tsx # Milestone 6 placeholder
│   │   └── settings/page.tsx     # Telemetry & Settings page
│   ├── components/
│   │   ├── navigation/           # Sidebar & Header components
│   │   ├── dashboard/            # OverviewCards, CandidateHero, SkillsGrid, MilestoneProgress
│   │   └── ui/                   # Card, Button, Badge, Progress, MilestonePlaceholder
│   ├── lib/
│   │   ├── api.ts                # Typed REST client
│   │   └── utils.ts              # Tailwind merger utility
│   ├── types/                    # Shared TypeScript interfaces
│   ├── package.json              # Frontend dependencies
│   ├── tsconfig.json             # TypeScript configuration
│   └── tailwind.config.js        # Design tokens (brand indigo & accent violet)
│
├── backend/                      # Python FastAPI Backend
│   ├── app/
│   │   ├── api/v1/               # API version 1 endpoints and router
│   │   │   ├── endpoints/
│   │   │   │   ├── health.py     # Database and Gemini health check
│   │   │   │   └── profile.py    # Candidate profile CRUD & dashboard summary
│   │   │   └── router.py         # Router aggregation
│   │   ├── core/
│   │   │   ├── config.py         # Pydantic Settings & environment variables
│   │   │   └── gemini.py         # Centralized Google Gemini SDK integration layer
│   │   ├── database/
│   │   │   └── session.py        # SQLAlchemy engine, session maker, and schema initialization
│   │   ├── models/
│   │   │   ├── base.py           # Declarative base with UUID & Timestamp mixins
│   │   │   └── candidate.py      # CandidateProfile, Skill, and CareerGoal models
│   │   ├── schemas/
│   │   │   ├── candidate.py      # Pydantic request/response schemas
│   │   │   └── health.py         # Health telemetry schemas
│   │   ├── services/
│   │   │   └── candidate_service.py # Database transactions & metric calculations
│   │   └── main.py               # FastAPI entry point with CORS and lifespan
│   ├── tests/                    # Unit & integration tests
│   │   ├── test_candidate_api.py # Candidate CRUD tests
│   │   ├── test_gemini_service.py# Gemini AI layer tests
│   │   └── test_health.py        # Health endpoint tests
│   └── requirements.txt          # Python dependencies
│
├── infrastructure/
│   └── docker/
│       ├── Dockerfile.backend    # Container build for FastAPI
│       └── Dockerfile.frontend   # Multi-stage container build for Next.js
│
├── docs/
│   └── ARCHITECTURE.md           # System design & specifications
├── .env.example                  # Environment template
├── docker-compose.yml            # Multi-container orchestration (Postgres, Backend, Frontend)
└── README.md                     # Project documentation
```

---

## 4. Google Gemini AI Integration Specification

Google Gemini is configured as the **exclusive primary LLM provider**:
- **Official SDK**: Uses `google.genai` Client from Google's official Python SDK.
- **LangChain Integration**: Provides `ChatGoogleGenerativeAI` for LangGraph agent workflows.
- **Structured Output**: Supports Pydantic schemas via `response_mime_type="application/json"` and `response_schema`.
- **Telemetry**: Tracks token consumption (`prompt_tokens`, `candidate_tokens`, `total_tokens`), call counts, and execution latency.
- **Fault-Tolerance**: Implements exponential backoff retries on rate-limits (HTTP 429) and network timeouts.

---

## 5. Database Strategy & PostgreSQL Connectivity

1. **Production / Docker**:
   - Primary target: PostgreSQL 16.
   - Connection URL: `postgresql+psycopg2://postgres:postgres@localhost:5432/careerpilot_db`
   - Configurable via `DATABASE_URL` in `.env`.
2. **Local Development & Automated Testing**:
   - Automatic resilient fallback to SQLite (`sqlite:///./careerpilot.db`) if PostgreSQL is unreachable or uninstalled on the developer machine.
   - Zero-configuration start: Developers can clone and run tests immediately without local PostgreSQL service barriers.
