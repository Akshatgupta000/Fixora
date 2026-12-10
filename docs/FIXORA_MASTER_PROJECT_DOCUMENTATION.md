# Fixora — Master Project Documentation

> **Self-Contained Project Knowledge Base (Read-Only Verified Audit)**
> This master document links to the full 13-part documentation suite in `docs/`. Every architectural claim, endpoint, table, and test result below was verified directly against the Fixora codebase and local PostgreSQL 16 database.

## Quick Links to Detailed Documentation
| Document | Scope |
|---|---|
| [01_PROJECT_OVERVIEW.md](./01_PROJECT_OVERVIEW.md) | Purpose, users, end-to-end civic innovation workflow, differentiators |
| [02_ARCHITECTURE.md](./02_ARCHITECTURE.md) | System, frontend, backend, auth, and background architecture + Mermaid diagrams |
| [03_FEATURE_INVENTORY.md](./03_FEATURE_INVENTORY.md) | Complete module-by-module feature inventory & implementation status |
| [04_BACKEND_DOCUMENTATION.md](./04_BACKEND_DOCUMENTATION.md) | FastAPI app, routers, services, AI providers, tasks, CLI scripts |
| [05_FRONTEND_DOCUMENTATION.md](./05_FRONTEND_DOCUMENTATION.md) | React 19 SPA, 17 routes, guards, Zustand store, Axios, components |
| [06_DATABASE_SCHEMA.md](./06_DATABASE_SCHEMA.md) | All 43 SQLAlchemy tables, ER diagram, constraints, 7 Alembic migrations |
| [07_API_REFERENCE.md](./07_API_REFERENCE.md) | All 115 OpenAPI endpoints grouped by domain with auth/role requirements |
| [08_AI_AND_SMART_MATCHING.md](./08_AI_AND_SMART_MATCHING.md) | AI providers, deterministic vs external AI, 8-dim Smart Matching & Outreach |
| [09_AISHE_UNIVERSITY_INTELLIGENCE.md](./09_AISHE_UNIVERSITY_INTELLIGENCE.md) | 1,440 universities, 54,333 colleges, AISHE->Partner uniqueness & verification |
| [10_INSTALLATION_AND_EXECUTION.md](./10_INSTALLATION_AND_EXECUTION.md) | Windows setup, `.\run_all.ps1` launcher, local PostgreSQL 16 safety |
| [11_TESTING_AND_KNOWN_ISSUES.md](./11_TESTING_AND_KNOWN_ISSUES.md) | 13 pytest files (`57 passed, 1 failed`), Vite build, known bugs & drift |
| [12_PROJECT_ROADMAP.md](./12_PROJECT_ROADMAP.md) | Prioritized roadmap from critical fixes to production scaling |
| [13_AI_HANDOVER_CONTEXT.md](./13_AI_HANDOVER_CONTEXT.md) | **Portable AI Handover Context** for immediate continuation in any AI assistant |

---

## A. Project Overview
Fixora is an AI-powered civic feedback and innovation collaboration platform. Citizens submit geolocated civic issues, Admins analyze, prioritize, and cluster recurring problems into **Innovation Challenges**, onboard and verify real Indian universities and industry partners from the **AISHE directory** (`1,440` universities, `54,333` colleges), run an **8-dimension explainable Smart Matching engine**, manage **Collaborations**, and track **Projects** from **IRL-0 to IRL-9** through verified **Impact Assessments**.

## B. Architecture & Data Flow
- **Frontend**: React 19 + TypeScript + Vite (`http://localhost:5174`, proxying `/api` and `/uploads` to `http://127.0.0.1:8000`).
- **Backend**: FastAPI (`backend/app/main.py`) with 14 v1 routers (`115` OpenAPI endpoints), Pydantic v2 schemas, SQLAlchemy 2.x ORM (`43` unique tables: `39` in `backend/app/models/models.py` + `4` in `backend/app/models/aishe.py`, zero overlap), and Alembic (`head = dfc8f5798186`).
- **Database**: Local PostgreSQL 16 (`postgresql+psycopg`, `localhost:5432`, db `fixora`, user `fixora`). Tests use in-memory SQLite (`conftest.py`).
- **AI & Services**: Configurable `AIProvider` (`gemini` with 25s timeout, `openai`, `mock` fallback) plus deterministic services for Priority (`priority_service.py`), Clustering (`clustering_service.py`), Smart Matching (`smart_matching_service.py`), and IRL/Impact (`lifecycle_service.py`).

## C. User Roles & Permissions (`backend/app/models/enums.py`, `api/deps.py`)
- **Active Roles**: Strictly `admin` and `citizen` (`ACTIVE_USER_ROLES`).
- **Admin (`OFFICER_ROLES = {"admin"}`)**: Full access to Analytics, Clustering, Challenges, Smart Matching, AISHE-to-Partner Registration, Organization Verification, Capability Management, Collaborations, Projects/IRL, Impact Verification, User Management, and Audit Logs.
- **Citizen**: Submit/view public & own private feedback, vote, comment, view privacy-scoped Map & AI Chat, manage own profile/password, view notifications.
- **Deferred Roles (Not Active)**: `government_officer`, `university_admin`, `faculty`, `student`, `industry_partner` exist in `UserRole` enum for future phases only.

## D. Security & Data Protection
- **Auth**: Bcrypt (12 rounds, Laravel `$2y$` compatible) + HS256 JWT (`core/security.py`).
- **Privacy**: Private feedback (`is_public = False`) is filtered at the DB query level (`Feedback.is_public IS TRUE OR Feedback.user_id == current_user.id`) in Feedback, Map (`api/v1/map.py`), and AI Chat (`services/chat_service.py`).
- **Uploads**: Magic-byte validation (`storage_service.py`) allowing JPG/PNG/WebP up to 5 MB.
- **Auditability**: `AuditEvent` records administrative actions across auth, feedback priority/status, clusters, challenges, organizations, smart matching, collaborations, projects, IRL, and impact verification.

## E. Current Project Status Matrix
| Feature | Status | Evidence | Remaining Work |
|---|---|---|---|
| Auth, 2-Role RBAC & Admin User Mgmt | Implemented and tested | `auth.py`, `test_rbac_and_admin.py` | Activate deferred roles in future phase |
| Feedback, Comments, Votes & Privacy | Implemented (1 pre-existing test failure) | `feedback.py`, `test_feedback_privacy.py`, `test_api.py:130` | Align `test_api.py:130` delete expectation |
| Priority Scoring & Clustering | Implemented and tested | `priority_service.py`, `clustering_service.py`, `test_jansamadhan.py` | Tune similarity thresholds on larger datasets |
| Map, India Geocoding & AI Chat | Implemented and tested | `map.py`, `chat.py`, `test_feedback_upload_and_map.py` | Optional Redis caching in prod |
| AI Analytics & Gemini Timeout Fix | Implemented and tested | `analytics.py`, `gemini_provider.py`, `test_ai_analytics.py` | Celery/Redis worker for multi-instance prod |
| AISHE Directory (`1,440` univs, `54,333` colleges) | Implemented and tested | `aishe.py`, `import_aishe.py`, `test_aishe_*.py` | Admin UI trigger for batch imports |
| AISHE->Partner Registration, Verification & Capabilities | Implemented and tested (backend); UI built | `organizations.py`, `Universities.tsx`, `test_aishe_partner_integration.py` | Manual browser walkthrough & per-row cap verify |
| 8-Dim Smart Matching & AISHE Outreach | Implemented and tested (backend); UI built | `smart_matching_service.py`, `Matching.tsx`, `test_smart_matching.py` | Register & verify partners in local DB |
| Collaborations, Projects (IRL-0..9) & Impact | Implemented and tested | `matching.py`, `projects.py`, `Projects.tsx` | Partner-facing portal when future roles activate |
