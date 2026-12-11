# Fixora

**AI-Assisted Civic Feedback, Community Collaboration, and Impact Platform**

Fixora is a full-stack civic engagement platform built with **FastAPI**, **SQLAlchemy 2.0**, **PostgreSQL**, **React 19**, **TypeScript**, and **Tailwind CSS v4**. It connects citizen issue reporting, AI-assisted triage, deterministic priority scoring, community groups, volunteer and resource coordination, and an AISHE-backed university/industry innovation ecosystem in a single web application.

---

## Table of Contents

- [Quick Start (Windows & Linux)](#quick-start-windows--linux)
- [Project Overview](#project-overview)
- [Problem Statement](#problem-statement)
- [Solution](#solution)
- [Key Features](#key-features)
- [Feature Implementation Status](#feature-implementation-status)
- [Screenshots](#screenshots)
- [Architecture Overview](#architecture-overview)
- [Architecture Diagrams](#architecture-diagrams)
- [Technology Stack](#technology-stack)
- [Frontend Structure](#frontend-structure)
- [Backend Structure](#backend-structure)
- [Database Architecture](#database-architecture)
- [AI Architecture](#ai-architecture)
- [API Overview](#api-overview)
- [Authentication and Security](#authentication-and-security)
- [Local Installation](#local-installation)
- [Environment Setup](#environment-setup)
- [Database Migrations](#database-migrations)
- [Running the Application](#running-the-application)
- [Docker Setup](#docker-setup)
- [Testing](#testing)
- [Deployment Information](#deployment-information)
- [Known Limitations](#known-limitations)
- [Future Improvements](#future-improvements)
- [Contribution Guidelines](#contribution-guidelines)
- [Author and Repository Information](#author-and-repository-information)

---

## Quick Start (Windows & Linux)

> [!IMPORTANT]
> **One-Command Launch (Requires Python 3.12+ & Node.js 20+)**
> - **Linux (`run_all.sh`):** Auto-creates `.venv`, installs dependencies, creates a default SQLite `backend/.env` if missing, runs Alembic migrations, and starts Backend (`http://localhost:8000`) + Frontend (`http://localhost:5174`).
> - **Windows (`run_all.ps1`):** Validates existing `.venv`, `backend\.env` (local PostgreSQL), and `frontend\node_modules`, runs Alembic migrations, and starts Backend (`http://localhost:8000`) + Frontend (`http://localhost:5174`).

### Windows (PowerShell)

```powershell
git clone https://github.com/Akshatgupta000/Fixora.git
cd Fixora
.\run_all.ps1
```

*(If PowerShell blocks script execution, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first.)*

### Linux / macOS (Bash)

```bash
git clone https://github.com/Akshatgupta000/Fixora.git
cd Fixora
chmod +x run_all.sh
./run_all.sh
```

> [!TIP]
> Once running, open **Frontend:** `http://localhost:5174` | **API Docs:** `http://localhost:8000/api/docs`. For manual setup or PostgreSQL/Supabase configuration, see [Local Installation](#local-installation) and [Environment Setup](#environment-setup).

---

## Project Overview

Conventional civic complaint portals stop at ticket submission, leaving residents disconnected from triage, prioritization, and local resolution. Fixora unifies three connected workflows:

1. **Civic Feedback & Triage:** Citizens submit public or private issues with optional geolocation and images (`JPG`/`PNG`/`WebP`). Background tasks run AI analysis (sentiment, urgency, severity, department suggestion, spam/toxicity flags) and compute a deterministic 5-factor priority score.
2. **Community Collaboration (`Issue-to-Impact`):** Citizens form public or private groups, launch community projects linked to reported issues, recruit volunteers, manage tasks, pledge and confirm resources, and publish impact reports.
3. **Fixora Civic Innovation & AISHE Directory:** Administrators cluster related issues, publish innovation challenges, run an 8-dimension smart matching engine against verified organizations and AISHE-imported Indian universities/colleges, and track projects through Investment Readiness Levels (`IRL_0`–`IRL_9`), pilots, deployments, and verified impact assessments.

---

## Problem Statement

Civic issue resolution and community-driven problem solving often break down due to:

- **Isolated Reporting:** Citizens submit complaints without visibility into duplicate reports, priority rationale, or department routing.
- **Unstructured Collaboration:** Local groups, NGOs, student clubs, and residential societies lack shared workspaces to organize projects, volunteers, and material resources around civic issues.
- **Manual Partner Discovery:** Matching complex civic challenges to capable university departments, laboratories, or industry partners is manual and opaque.
- **Unverified Impact:** Distinguishing unconfirmed resource pledges or informal updates from confirmed contributions and measured outcomes is difficult.

---

## Solution

Fixora implements an end-to-end **Issue-to-Impact** architecture backed by a single PostgreSQL (or SQLite for local dev) database:

- **Role-Scoped Platform:** Active platform roles are `citizen` and `admin` (`backend/app/models/enums.py`, `backend/app/api/deps.py`). Future roles (`government_officer`, `university_admin`, `faculty`, `student`, `industry_partner`) are defined in `UserRole` for Phase 2+ expansion, while `OFFICER_ROLES = {"admin"}` currently governs triage and administrative endpoints.
- **Explainable Prioritization & Matching:** Priority scoring (`priority-v1.0.0`) and partner matching (`smart-match-v2.0.0`) use transparent weighted formulas with stored factor breakdowns and human override/review audit trails.
- **Multi-Provider AI with Deterministic Fallback:** Supports Google Gemini (`google-genai`), OpenAI (`openai`), a local NLP/ML provider (`LocalNLPProvider`), and a zero-dependency keyword-based `MockAIProvider` fallback.

---

## Key Features

- **Civic Issue Management:** Public/private feedback creation, 10-character tracking codes, image uploads (max 5 MB, magic-byte validated), status lifecycle (`submitted` → `under_review` → `verified` → `assigned` → `in_progress` → `resolved` / `implemented` / `rejected` / `reopened`), and citizen reopening.
- **Community Participation:** Upvotes/downvotes with toggle support, nested threaded comments with official pinning, issue following, public/private groups with 5 group roles (`owner`, `admin`, `project_lead`, `coordinator`, `member`), and admin group verification.
- **Community Projects, Volunteers & Resources:** Standalone or group-owned projects, issue linking, task boards (`todo`, `in_progress`, `done`), volunteer applications & review, resource requirements with `pledged` → `confirmed` → `delivered` tracking, group collaborations, and project discussions.
- **Interactive Mapping & Geocoding:** Leaflet map (`/map`) with India-bounded OpenStreetMap Nominatim search and reverse geocoding (`backend/app/services/geocoding_service.py`).
- **AI Triage & Civic Chat:** Asynchronous feedback analysis via FastAPI `BackgroundTasks`, duplicate/similar issue detection, admin AI analytics generation with progress polling, and a hybrid AI Civic Chat (`/chat` and `FixoraAIDrawer`) combining FAQ matching, two-layer response caching, TF-IDF documentation retrieval, read-only SQL tools (`AIDataTools`), and LLM/local-NLP generation.
- **AISHE & Fixora Innovation Admin Suite:** AISHE university/college directory import and quality tracking, issue clustering with deduplicated population estimation, innovation challenges, 8-dimension smart matching, IRL lifecycle tracking, pilots, deployments, impact verification, notifications, and audit logs.

---

## Feature Implementation Status

| Module | Status | Summary |
|---|---|---|
| Core Platform (Auth, JWT, Feedback CRUD, Status Lifecycle) | **Fully Implemented** | End-to-end React + FastAPI + SQLAlchemy implementation |
| Community Engagement (Votes, Nested Comments, Groups, Projects, Volunteers, Resources) | **Fully Implemented** | Full UI, API, and RBAC across `groups` and `community_projects` |
| AI Feedback Analysis & Priority Scoring | **Fully Implemented** | Background analysis + 5-factor deterministic scoring + admin override |
| AI Civic Chat & Documentation/DB Retrieval | **Fully Implemented** | Hybrid FAQ + TF-IDF DocRAG + `AIDataTools` + streaming/non-streaming chat |
| Interactive Map & Geocoding | **Fully Implemented** | Leaflet map + Nominatim India search/reverse-geocode with caching |
| Dashboards & Analytics (Citizen & Admin) | **Fully Implemented** | Live DB summaries + background AI topic/recommendation generation |
| Fixora Civic Innovation Ecosystem (Clusters, Challenges, Matching, AISHE, IRL Projects) | **Fully Implemented** | Admin-gated UI (`/clusters`, `/challenges`, `/matching`, `/universities`, `/projects`) + backend APIs |
| Dedicated `government_officer` / University / Industry Logins | **Not Implemented** | Deferred to Phase 2+ (`OFFICER_ROLES = {"admin"}`) |
| `InstitutionAutocomplete` Component (`/institutions/search`) | **Partially Implemented** | Backend `/api/v1/institutions` exists; frontend component is unused and omits `/api/v1` prefix |
| Distributed Celery + Redis Workers | **Backend Implemented (Optional)** | `celery_app.py` and tasks exist under `[workers]` extra; FastAPI `BackgroundTasks` is used by default |

For a granular module-by-module audit, see [`docs/FEATURE_STATUS.md`](docs/FEATURE_STATUS.md).

---

## Screenshots

> Legacy UI screenshots from July 2025 are stored in [`screenshots/`](screenshots/). They predate the current sidebar workspace layout and Community Collaboration pages.

| View | File |
|---|---|
| Dashboard | [`screenshots/dashboard.png`](screenshots/dashboard.png) |
| Analytics | [`screenshots/analytics.png`](screenshots/analytics.png) |
| Map | [`screenshots/Maps.png`](screenshots/Maps.png) |
| Admin Chat | [`screenshots/admin-chat.png`](screenshots/admin-chat.png) |
| Feedback Light / Dark | [`screenshots/feedback-lightmodepng.png`](screenshots/feedback-lightmodepng.png), [`screenshots/feedback-darkmode.png`](screenshots/feedback-darkmode.png) |

---

## Architecture Overview

Fixora follows a layered client-server architecture:

- **Frontend (`frontend/`):** React 19 SPA built with Vite 6.1 and TypeScript 5.7. State is managed via Zustand (`useAuthStore`) and component state. `frontend/src/services/api.ts` wraps Axios with Bearer token injection, `withCredentials: true` for HttpOnly cookies, a 15-second in-memory GET response cache, and automatic in-flight GET deduplication.
- **Backend (`backend/`):** FastAPI application (`app/main.py`) exposing 18 versioned routers under `/api/v1` (`app/api/v1/router.py`), plus `/health` and static `/uploads`. Security headers (`X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`), GZip compression, and CORS middleware are configured globally.
- **Service & AI Layer (`backend/app/services/`, `backend/app/integrations/ai/`):** Encapsulates business logic for AI analysis, 5-factor priority scoring, text-cosine clustering, 8-dimension smart matching, hybrid chat, Nominatim geocoding, local file storage, and audit logging.
- **Persistence (`backend/app/models/`, `backend/migrations/`):** SQLAlchemy 2.0 ORM with 57 models managed across 12 Alembic migrations, supporting PostgreSQL (local or Supabase) and SQLite.

---

## Architecture Diagrams

### System Architecture

```mermaid
flowchart LR
    Browser["Browser (Citizen / Admin)"] -->|"Vite Proxy / Nginx"| FE["React 19 + TypeScript SPA<br/>(Zustand + Axios Cache)"]
    FE -->|"/api/v1/* (JWT Cookie / Bearer)"| API["FastAPI Backend<br/>(18 Routers + Middleware)"]
    API --> Auth["RBAC & JWT Auth<br/>(python-jose + bcrypt)"]
    API --> Services["Service Layer<br/>(Priority, Clustering, Matching, Chat, Geo)"]
    API --> BG["FastAPI BackgroundTasks<br/>(Optional Celery/Redis)"]
    Services --> ORM["SQLAlchemy 2.0 ORM"]
    ORM --> DB[("PostgreSQL / Supabase / SQLite")]
    Services --> AI["AI Providers<br/>(Gemini / OpenAI / LocalNLP / Mock)"]
    Services --> Cache["CacheService<br/>(In-Memory TTL / Optional Redis)"]
    API --> Uploads["Local Disk Storage (/uploads)"]
    Services --> Nominatim["OpenStreetMap Nominatim API"]
```

### Authentication Flow

```mermaid
sequenceDiagram
    actor User
    participant FE as React SPA (Zustand)
    participant API as FastAPI /api/v1/auth
    participant DB as Database (users)

    User->>FE: Submit credentials (email, password, expected_role)
    FE->>API: POST /api/v1/auth/login
    API->>DB: Query User by email & verify bcrypt hash
    DB-->>API: User record (role, is_active)
    API-->>FE: 200 OK { access_token, user } + Set-Cookie: fixora_access_token (HttpOnly)
    FE->>FE: Persist token in localStorage & Zustand store
    FE->>API: Subsequent requests (Authorization: Bearer + HttpOnly Cookie)
    API->>API: get_optional_user() decodes JWT & checks is_active
    API-->>FE: Protected resource or 401/403
```

### Feedback Lifecycle

```mermaid
flowchart TD
    Submit["Citizen submits Feedback<br/>(POST /api/v1/feedback)"] --> Validate["Pydantic validation &<br/>image magic-byte check"]
    Validate --> Persist["Persist Feedback + tracking_code<br/>+ PriorityAssessment (5-factor)"]
    Persist --> BG["BackgroundTask:<br/>run_feedback_analysis_sync"]
    BG --> AI["AIProvider.analyze_feedback()<br/>(Fallback: MockAIProvider)"]
    AI --> SaveAI["Persist AIAnalysis &<br/>recompute PriorityAssessment"]
    Persist --> Engage["Community Engagement:<br/>Votes, Comments, Follows, Project Links"]
    SaveAI --> Triage["Admin Review:<br/>Status update / Priority override"]
    Triage --> History["Append FeedbackStatus +<br/>AuditEvent + Notification"]
```

### AI Analysis Architecture

```mermaid
flowchart LR
    Trigger["Feedback Created or<br/>POST /feedback/{id}/analyze"] --> Factory["get_ai_provider()<br/>(AI_PROVIDER env)"]
    Factory -->|gemini| Gemini["GeminiProvider<br/>(google-genai)"]
    Factory -->|openai| OpenAI["OpenAIProvider<br/>(openai)"]
    Factory -->|local / local_nlp / dl| Local["LocalNLPProvider<br/>(TF-IDF + MLP / Hash Embedder)"]
    Factory -->|mock / default| Mock["MockAIProvider<br/>(Keyword Rules)"]
    Gemini -->|Missing key or error| Mock
    OpenAI -->|Missing key or error| Mock
    Gemini & OpenAI & Local & Mock --> Result["AIAnalysisResult -> AIAnalysis table"]
    Result --> Priority["upsert_priority_assessment()<br/>(5-Factor Deterministic Formula)"]
```

### AI Civic Chat Architecture

```mermaid
flowchart TD
    Msg["User Message<br/>(POST /chat/conversations/{id}/messages)"] --> CacheCheck{"AIResponseCache<br/>(Exact + TF-IDF Semantic)"}
    CacheCheck -->|Hit| ReturnCached["Return cached reply"]
    CacheCheck -->|Miss| FAQ{"FAQService<br/>(TF-IDF / Token Match)"}
    FAQ -->|High-confidence match| ReturnFAQ["Return FAQ answer & cache"]
    FAQ -->|No match| Context["Gather Context:<br/>1. Keyword SQL Feedback + AISHE stats<br/>2. AIDataTools (read-only allowlisted SQL)<br/>3. DocRAGService (TF-IDF over docs)<br/>4. TokenOptimizationService (6000-token cap)"]
    Context --> Provider["AIProvider.chat() / stream_chat()<br/>(Gemini / OpenAI / LocalNLP / Mock)"]
    Provider --> PersistMsg["Persist Message + token_count<br/>& update Conversation"]
```

### Database Entity Relationship Diagram (Core & Community)

```mermaid
erDiagram
    users ||--o{ feedback : submits
    users ||--o{ feedback_comments : writes
    users ||--o{ feedback_votes : casts
    users ||--o{ conversations : owns
    users ||--o{ notifications : receives
    feedback ||--o| a_i_analyses : has
    feedback ||--o| priority_assessments : has
    feedback ||--o{ priority_decisions : has
    feedback ||--o{ feedback_comments : has
    feedback ||--o{ feedback_votes : has
    feedback ||--o{ feedback_statuses : tracks
    feedback ||--o{ feedback_follows : followed_by
    conversations ||--o{ messages : contains
    groups ||--o{ group_memberships : has
    groups ||--o{ group_verification_requests : requests
    groups ||--o{ projects : owns
    projects ||--o{ project_issue_links : links
    feedback ||--o{ project_issue_links : linked_to
    projects ||--o{ volunteer_applications : receives
    projects ||--o{ project_tasks : tracks
    projects ||--o{ resource_requirements : needs
    resource_requirements ||--o{ resource_contributions : receives
```

---

## Technology Stack

| Layer | Technology | Version (Verified) | Actual Usage in Fixora |
|---|---|---|---|
| **Frontend Core** | React, TypeScript, Vite | React `^19.0.0`, TS `^5.7.2`, Vite `^6.1.0` | SPA UI, strict TypeScript, dev server on port `5174` with `/api` proxy |
| **Styling & UI** | Tailwind CSS, Lucide React, Sonner | Tailwind `^4.0.6`, Lucide `^0.475.0`, Sonner `^2.0.1` | Utility styling via `@tailwindcss/vite`, icons, toast notifications |
| **Routing & State** | React Router DOM, Zustand, Axios | RRD `^7.1.5`, Zustand `^5.0.3`, Axios `^1.7.9` | Protected/admin routes, JWT token store, cached/deduped HTTP client |
| **Maps & Markdown** | Leaflet, React Leaflet, React Markdown | Leaflet `^1.9.4`, RL `^5.0.0`, RM `^9.0.3` | Interactive civic issue map, markdown rendering in AI chat (`remark-gfm`) |
| **Backend Core** | Python, FastAPI, Uvicorn | Python `>=3.12`, FastAPI `>=0.115.0`, Uvicorn `>=0.32.0` | Async/sync REST API under `/api/v1`, OpenAPI docs at `/api/docs` |
| **ORM & Migrations** | SQLAlchemy, Alembic, `psycopg` | SQLAlchemy `>=2.0.35`, Alembic `>=1.14.0`, `psycopg >=3.2.0` | 57 ORM models, 12 versioned migrations, PostgreSQL & SQLite support |
| **Validation & Config** | Pydantic, `pydantic-settings` | Pydantic `>=2.9.0`, `pydantic-settings >=2.6.0` | Request/response schemas and `.env` validation |
| **Auth & Security** | `python-jose`, `bcrypt` | `python-jose >=3.3.0`, `bcrypt >=4.2.0` | HS256 JWT tokens (HttpOnly cookie + Bearer) and 12-round password hashing |
| **AI & ML** | `google-genai`, `openai`, `scikit-learn` (optional) | `google-genai >=0.8.0`, `openai >=1.55.0` | Gemini/OpenAI providers + optional local TF-IDF/MLP classifiers (`[local-ai]`) |
| **Background & Cache** | FastAPI `BackgroundTasks`, Celery/Redis (optional) | `celery >=5.4.0`, `redis >=5.2.0` (`[workers]`) | In-process background tasks + `CacheService` (memory with optional Redis) |
| **Containers & Proxy** | Docker, Docker Compose, Nginx | `postgres:16-alpine`, `python:3.12-slim`, `node:22-alpine` | Multi-stage frontend build served by Nginx, backend + Postgres containers |
| **Testing** | `pytest`, Vitest, Testing Library | `pytest >=8.3.0`, Vitest `^5.1.2`, RTL `^16.3.3` | 24 backend test modules (`backend/tests/`), frontend smoke tests (`frontend/src/test/`) |

---

## Frontend Structure

```text
frontend/src/
├── App.tsx                     # React Router routes, RequireAuth, RequireAdmin, RequireGuest
├── main.tsx                    # React 19 entry point
├── index.css                   # Tailwind CSS v4 styles and theme variables
├── layouts/
│   ├── AppLayout.tsx           # Collapsible sidebar workspace + FixoraAIDrawer trigger
│   └── AuthLayout.tsx          # Guest authentication shell
├── services/
│   └── api.ts                  # Axios instance, Bearer/cookie auth, 15s GET cache & dedup
├── store/
│   └── auth.ts                 # Zustand auth store (user, token, isAuthReady)
├── types/                      # Domain TypeScript interfaces (feedback.ts, civic.ts)
├── components/
│   ├── FixoraAIDrawer.tsx      # Slide-over AI chat drawer
│   ├── InstitutionAutocomplete.tsx # Unused/incomplete autocomplete component
│   ├── feedback/               # ReportProblemForm, IndiaLocationPicker, ImageAttachmentField
│   ├── landing/                # Landing page hero, nav, sections, illustrations
│   ├── map/                    # MapLayers, IssueSidePanel
│   └── ui/                     # Shared FixoraUI primitives
└── pages/
    ├── Landing.tsx             # Public landing page (/)
    ├── auth/                   # Login.tsx, Register.tsx
    ├── Dashboard.tsx           # Citizen/Admin home (/dashboard)
    ├── dashboard/              # CivicCopilot, CivicMetrics, CommunityHubSections, FeedbackCard
    ├── Feedback/               # Index.tsx (/feedback), Show.tsx (/feedback/:id)
    ├── Groups/                 # Index.tsx (/groups), Detail.tsx (/groups/:id)
    ├── CommunityProjects/      # Index.tsx (/community-projects), Detail.tsx (/community-projects/:id)
    ├── Volunteer.tsx           # Volunteer discovery (/volunteer)
    ├── Map.tsx                 # Interactive Leaflet map (/map)
    ├── Chat.tsx                # Full-page AI Civic Chat (/chat)
    ├── CommunityAnalytics.tsx  # Citizen/community analytics (/community-analytics)
    ├── Notifications.tsx       # Notifications & admin audit view (/notifications)
    ├── settings/               # Profile.tsx, Password.tsx
    └── [Admin-Only Pages]      # Analytics.tsx, Clusters.tsx, Challenges.tsx, Matching.tsx,
                                # Universities.tsx, Projects.tsx, AdminUsers.tsx, AdminGroupVerifications.tsx
```

---

## Backend Structure

```text
backend/
├── alembic.ini                 # Alembic configuration
├── pyproject.toml              # Python >=3.12 dependencies and optional extras ([workers], [dev], [local-ai])
├── Dockerfile                  # python:3.12-slim container
├── migrations/versions/        # 12 Alembic migration scripts
├── tests/                      # 24 pytest test files
└── app/
    ├── main.py                 # FastAPI app, CORS, GZip, security headers, /health, /uploads
    ├── api/
    │   ├── deps.py             # get_optional_user, get_current_user, require_admin, require_officer_or_admin
    │   └── v1/                 # 18 router modules + router.py aggregator
    ├── core/
    │   ├── config.py           # Pydantic BaseSettings & production security validator
    │   ├── logging.py          # Application logger
    │   └── security.py         # bcrypt hashing + HS256 JWT creation/decoding
    ├── database/               # SQLAlchemy Base and SessionLocal
    ├── integrations/ai/        # base.py, factory.py, gemini_provider.py, openai_provider.py, local_provider.py, mock_provider.py
    ├── ml/                     # LocalIntentClassifier, CivicComplaintClassifier, intents.json, training scripts
    ├── models/                 # models.py (39), community.py (13), aishe.py (4), institution.py (1), enums.py
    ├── schemas/                # Pydantic v2 schemas for all domains
    ├── scripts/                # create_admin.py, import_aishe.py, import_institutions.py
    ├── services/               # ai_service, priority_service, clustering_service, smart_matching_service,
    │                           # chat_service, ai_data_tools, doc_rag_service, faq_service,
    │                           # ai_response_cache, cache_service, geocoding_service, storage_service, audit_service, etc.
    └── tasks/                  # background.py (FastAPI sync/bg runners) & optional celery_app.py
```

---

## Database Architecture

Fixora defines **57 SQLAlchemy ORM models** across four modules:

- **Core Platform (`backend/app/models/models.py`):** `User`, `Feedback`, `Category`, `FeedbackCategory`, `AIAnalysis`, `AIModelMetrics`, `FeedbackStatus`, `FeedbackComment`, `FeedbackVote`, `Departament`, `Conversation`, `Message`, `Changelog`, `Notification`, `AuditEvent`.
- **Community Collaboration (`backend/app/models/community.py`):** `Group`, `GroupMembership`, `GroupVerificationRequest`, `FeedbackFollow`, `ProjectIssueLink`, `ProjectMember`, `VolunteerApplication`, `ProjectTask`, `ProjectUpdate`, `ResourceRequirement`, `ResourceContribution`, `GroupProjectCollaboration`, `ProjectComment`.
- **Fixora Civic Intelligence (`backend/app/models/models.py`):** `PriorityAssessment`, `PriorityDecision`, `ProblemCluster`, `ClusterMember`, `Organization`, `UniversityDepartment`, `FacultyProfile`, `Laboratory`, `IndustryCapability`, `InnovationChallenge`, `UniversityRecommendation`, `IndustryRecommendation`, `SmartMatchRecommendation`, `Team`, `TeamMember`, `Proposal`, `ProposalReview`, `Project`, `ProjectMilestone`, `IRLTransition`, `Collaboration`, `Pilot`, `Deployment`, `ImpactAssessment`.
- **AISHE & Institutions (`backend/app/models/aishe.py`, `backend/app/models/institution.py`):** `AISHEUniversity`, `AISHECollege`, `DataImportBatch`, `DataQualityIssue`, `Institution`.

Both **PostgreSQL** (recommended for production/Supabase, with Row-Level Security migration `c3d4e5f6a7b8`) and **SQLite** (convenient for solo local development and `pytest`) are supported.

---

## AI Architecture

Fixora does **not** use external vector databases (such as Pinecone or pgvector) or autonomous multi-agent loops. Instead, it uses a pragmatic, transparent hybrid architecture:

1. **Provider Abstraction (`backend/app/integrations/ai/factory.py`):** Selects `GeminiProvider` (`gemini-3.8-flash` default), `OpenAIProvider` (`gpt-4o` default), `LocalNLPProvider` (`scikit-learn` TF-IDF + MLP / hashed n-gram embedder), or `MockAIProvider` (deterministic keyword rules) based on `AI_PROVIDER`. Missing API keys or runtime errors automatically fall back to `MockAIProvider`.
2. **Feedback Analysis (`ai_service.py`):** Runs asynchronously via `BackgroundTasks` on creation (or on-demand by admins). Extracts sentiment, urgency, severity, feedback type, tags, department suggestion, summary, spam, and toxicity flags.
3. **Deterministic 5-Factor Priority Engine (`priority_service.py`):** Computes a weighted `0–100` score (`Severity 30% + Affected Population 25% + Urgency 20% + Public Safety 15% + Recurrence 10%`) and stores an explainable `factor_breakdown` JSON array.
4. **Similarity & Clustering (`ai_service.py`, `clustering_service.py`):** Uses `difflib.SequenceMatcher` and bag-of-words cosine similarity (`text_cosine_similarity`) with domain/location boosts—not dense neural embeddings—to detect similar issues and cluster reports.
5. **AI Civic Chat (`chat_service.py`):** Combines `AIResponseCache` (exact + TF-IDF n-gram semantic cache), `FAQService` (static FAQ matcher), `DocRAGService` (in-memory TF-IDF over `README.md` and `docs/*.md`), `AIDataTools` (RBAC-scoped read-only SQL queries), and `TokenOptimizationService` (6,000-token history budget) before calling the active AI provider.

---

## API Overview

All API routers are mounted under `/api/v1` (`backend/app/api/v1/router.py`). Interactive Swagger/ReDoc documentation is served at `/api/docs` and `/api/redoc`.

| Router Group | Prefix | Key Capabilities | Access Level |
|---|---|---|---|
| `auth` | `/api/v1/auth` | Register, login, token, logout, profile, password, user management, audit logs | Public / Auth / Admin |
| `feedback` | `/api/v1/feedback` | CRUD, image upload, similar issues, AI analyze, status updates, reopen, priority | Optional / Auth / Admin |
| `comments` & `votes` | `/api/v1/feedback/...` | Threaded comments, pinning, upvote/downvote toggling | Public / Auth |
| `groups` | `/api/v1/groups` | Group CRUD, join/leave, membership review, role updates, verification requests | Optional / Auth / Admin |
| `community_projects` | `/api/v1/projects/...` | Project discovery, workspace, tasks, updates, volunteers, resources, collaborations, comments | Optional / Auth |
| `community_profile` | `/api/v1/...` | Issue following, community profile, `/community/home` hub | Optional / Auth |
| `map` | `/api/v1/map` | Public/scoped map markers, Nominatim geocode & reverse-geocode | Auth |
| `chat` | `/api/v1/chat` | Conversations, message send, SSE/chunked streaming (`messages/stream`) | Auth |
| `analytics` | `/api/v1/...` | Dashboard summaries, admin AI analytics generation, cache clear, job progress | Public / Auth / Admin |
| `clusters` | `/api/v1/clusters` | List, auto-cluster, create, update, split clusters | Public / Admin |
| `challenges` & `matching` | `/api/v1/challenges`, `/api/v1/matching` | Innovation challenges, teams, proposals, 8-dim smart matching, collaborations | Public / Auth / Admin |
| `organizations` & `aishe` | `/api/v1/organizations`, `/api/v1/aishe` | Partner orgs, capabilities, CSV import, AISHE university/college lookup | Public / Optional / Admin |
| `projects` | `/api/v1/projects` | Fixora IRL lifecycle, milestones, pilots, deployments, impact verification | Public / Auth / Admin |
| `institutions` | `/api/v1/institutions` | Centralized AISHE institution directory search | Auth |
| `notifications` | `/api/v1/...` | User notifications, unread count, mark read, `/audit` events | Auth / Admin |

---

## Authentication and Security

- **Dual Token Transport:** Login/register issues an HS256 JWT (`python-jose`) both in the JSON response (`access_token`) and as an `HttpOnly`, `SameSite=Lax` cookie (`fixora_access_token`). The frontend persists the token in `localStorage` and sends `Authorization: Bearer <token>` alongside `withCredentials: true`.
- **Password Hashing:** `bcrypt` with 12 salt rounds (`backend/app/core/security.py`), including `$2y$` normalization for legacy hashes.
- **Rate Limiting:** In-memory IP-based rate limiting on `/auth/login` and `/auth/register` (20 attempts per 60 seconds).
- **Production Guardrails:** `Settings.validate_production_security()` in `backend/app/core/config.py` blocks startup in non-local environments if `AUTH_DISABLED=True` or `SECRET_KEY` is weak/default (< 32 chars).
- **Upload Validation:** `storage_service.py` enforces a 5 MB limit and inspects file magic bytes (`JPEG`, `PNG`, `WEBP`) before saving to `UPLOAD_DIR`.

---

## Local Installation

### Prerequisites

- **Python:** `3.12+`
- **Node.js:** `20+` (or `22+` as used in `frontend/Dockerfile`) and `npm`
- **PostgreSQL:** `16+` (optional if using SQLite for quick solo development)

### 1. Clone the Repository

```bash
git clone https://github.com/Akshatgupta000/Fixora.git
cd Fixora
```

### 2. Install Backend Dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip setuptools wheel
pip install -e "./backend[dev]"
```

Optional extras in `backend/pyproject.toml`:
- `.[workers]` — installs `celery` and `redis` for distributed background workers.
- `.[local-ai]` — installs `torch`, `sentence-transformers`, `scikit-learn`, and `numpy` for `LocalNLPProvider`.

### 3. Install Frontend Dependencies

```bash
cd frontend
npm install
cd ..
```

---

## Environment Setup

Copy the example templates without committing real secrets:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

### Key Backend Variables (`backend/.env`)

| Variable | Required | Description | Safe Example |
|---|---|---|---|
| `APP_ENV` | No | Environment mode (`local`, `staging`, `production`) | `local` |
| `DATABASE_URL` | **Yes** | PostgreSQL (`postgresql+psycopg://...`) or SQLite URI | `sqlite:///./fixora.db` |
| `SECRET_KEY` | **Yes** | JWT signing secret (>=32 chars required outside local) | `replace-with-64-char-hex-secret` |
| `CORS_ORIGINS` | No | Comma-separated allowed frontend origins | `http://localhost:5174,http://localhost:5173` |
| `AI_PROVIDER` | No | `gemini`, `openai`, `local`, or `mock` | `mock` |
| `GEMINI_API_KEY` | If `gemini` | Google Gemini API key | `""` |
| `GEMINI_MODEL` | No | Gemini model identifier | `gemini-3.8-flash` |
| `OPENAI_API_KEY` | If `openai` | OpenAI API key | `""` |
| `OPENAI_MODEL` | No | OpenAI model identifier | `gpt-4o` |
| `REDIS_URL` | No | Optional Redis URL for `CacheService` / Celery | `redis://localhost:6379/0` |
| `UPLOAD_DIR` | No | Directory for uploaded feedback images | `uploads` |

### Key Frontend Variables (`frontend/.env`)

| Variable | Required | Description | Safe Example |
|---|---|---|---|
| `VITE_API_URL` | No | Backend base URL; leave empty in dev to use Vite's `/api` proxy | `""` |

> **Local PostgreSQL vs. Supabase:** For local PostgreSQL, use `postgresql+psycopg://fixora:fixora@localhost:5432/fixora`. For Supabase, use your pooler/direct URI with `?sslmode=require`. `Settings.normalize_database_url` automatically normalizes `postgres://` and `postgresql://` prefixes to `postgresql+psycopg://`.

---

## Database Migrations

Run Alembic migrations from `backend/`:

```bash
cd backend
alembic -c alembic.ini upgrade head
```

To provision an initial admin account interactively (PostgreSQL):

```bash
cd backend
../.venv/bin/python -m app.scripts.create_admin
```

---

## Running the Application

### Option A: One-Command Script (Linux/macOS or Windows)

```bash
chmod +x run_all.sh
./run_all.sh
```

Or on Windows PowerShell: `.\run_all.ps1`.

### Option B: Manual Terminals

**Terminal 1 — Backend (port `8000`):**

```bash
source .venv/bin/activate
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 — Frontend (port `5174`):**

```bash
cd frontend
npm run dev
```

- Frontend Dev URL: `http://localhost:5174` (configured in `frontend/vite.config.ts` with `strictPort: true`, proxying `/api` and `/uploads` to `http://localhost:8000`)
- Backend API Docs: `http://localhost:8000/api/docs`

---

## Docker Setup

`docker-compose.yml` orchestrates `postgres` (`postgres:16-alpine`), `backend` (mapped to host port `8001`), and `frontend` (Nginx mapped to host port `5173`):

```bash
# Ensure backend/.env exists first
docker compose up --build
```

- Frontend (Nginx): `http://localhost:5173`
- Backend API: `http://localhost:8001`

---

## Testing

### Backend (`pytest`)

```bash
cd backend
pytest -q
```

24 test modules exist under `backend/tests/` covering auth/RBAC, feedback privacy/uploads, AI analytics/streaming, community collaboration, AISHE ETL/API, smart matching, and project lifecycles.

### Frontend (`Vitest`, TypeScript & ESLint)

```bash
cd frontend
npm test        # vitest run
npm run types   # tsc --noEmit
npm run lint    # eslint
npm run build   # tsc && vite build
```

---

## Deployment Information

- **Frontend (`frontend/vercel.json` & `frontend/Dockerfile`):** Configured for Vercel (rewriting `/api/:path*` to `https://fixora-backend-17ff.onrender.com/api/:path*`) or Nginx container serving `dist/` with SPA fallback (`frontend/nginx.conf`).
- **Backend (`backend/Dockerfile`):** Containerized with `python:3.12-slim`, running `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- **Database:** Supports Supabase-hosted PostgreSQL with Alembic-managed RLS policies (`c3d4e5f6a7b8_enable_rls_and_revoke_postgrest_public_grants.py`).

---

## Known Limitations

- **Deferred Multi-Role Portal:** Only `citizen` and `admin` roles are active; `government_officer`, `university_admin`, `faculty`, `student`, and `industry_partner` are defined in `UserRole` but not yet enabled in `deps.py`.
- **In-Memory Rate Limiting & Ephemeral Cache:** Auth rate limiting (`auth.py`) and `AIResponseCache` are process-local in-memory structures; multi-worker deployments require Redis for shared caching (`CacheService`).
- **Local Disk Image Storage:** Uploaded feedback images are stored on local disk (`uploads/`), which is ephemeral on stateless container hosts unless replaced with object storage (S3/GCS/Supabase Storage).
- **Unused Frontend Component:** `frontend/src/components/InstitutionAutocomplete.tsx` is not wired into any page and calls `/institutions/search` without the `/api/v1` prefix.
- **Nested Archive Folder:** A nested `Fixora/` directory exists inside the repository containing historical AI assistant audit reports and duplicate service files; the active application lives in `backend/` and `frontend/`.

---

## Future Improvements

- Activate Phase 2+ role-specific dashboards (`government_officer`, `university_admin`, `industry_partner`).
- Migrate local file uploads (`storage_service.py`) to S3/Supabase Storage.
- Wire Redis-backed Celery workers (`backend/app/tasks/celery_app.py`) for production background processing.
- Integrate `InstitutionAutocomplete.tsx` (fixing its `/api/v1/institutions/search` path) into organization/group onboarding flows.

---

## Contribution Guidelines

1. Fork the repository and create a feature branch (`git checkout -b feature/your-feature`).
2. Keep changes scoped and follow existing code style (TypeScript strict mode / ESLint on frontend; Pydantic v2 & SQLAlchemy 2.0 patterns on backend).
3. Run `pytest` and `npm run build` / `npm test` before opening a pull request.
4. Never commit `.env` files, API keys, or database credentials.

---

## Author and Repository Information

- **Author:** Akshat Gupta
- **Repository:** [https://github.com/Akshatgupta000/Fixora.git](https://github.com/Akshatgupta000/Fixora.git)
- **Additional Documentation:**
  - [`docs/PROJECT_EXPLANATION.md`](docs/PROJECT_EXPLANATION.md) — Deep-dive technical & architectural guide
  - [`docs/FEATURE_STATUS.md`](docs/FEATURE_STATUS.md) — Verified feature-by-feature implementation audit
