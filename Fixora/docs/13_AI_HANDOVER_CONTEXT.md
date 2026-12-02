> **IMPORTANT FOR ANY AI ASSISTANT:** Read this document before making any changes to Fixora. It describes the verified project state as of the latest read-only repository audit. Do not assume planned features are implemented, and never expose credentials or `DATABASE_URL`.

# Fixora — Portable AI Handover Context

## 1. Project Identity & Purpose
- **Name**: Fixora
- **Domain**: AI-powered CivicTech feedback, issue clustering, innovation challenge, and university/industry collaboration platform.
- **Core Workflow**:
  `Citizen Feedback -> Validation & Urgency -> AI Analysis & Priority Scoring -> Problem Clustering -> Innovation Challenge -> AISHE/Partner Registration & Verification -> 8-Dimension Smart Matching -> Collaboration Lifecycle -> Project Workspace (IRL-0..IRL-9) -> Impact Measurement`

## 2. Verified Technology Stack
| Layer | Verified Implementation | Source Evidence |
|---|---|---|
| Backend | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic | `backend/pyproject.toml`, `backend/app/main.py` |
| Frontend | React 19, TypeScript 5.7, Vite 6.1 (`port: 5174`), Tailwind CSS v4, Zustand, Axios, Leaflet / react-leaflet | `frontend/package.json`, `frontend/vite.config.ts` |
| Database (Local) | PostgreSQL 16 (`postgresql+psycopg`, `localhost:5432`, db `fixora`, user `fixora`) | `backend/app/core/config.py`, `run_all.ps1` |
| Database (Tests) | In-memory SQLite (`sqlite:///:memory:`) via `StaticPool` | `backend/tests/conftest.py` |
| AI Providers | Gemini (`google-genai`), OpenAI (`openai`), Mock fallback (`AIProvider` factory) | `backend/app/integrations/ai/` |
| Background Jobs | FastAPI `BackgroundTasks` (default) + optional Celery/Redis | `backend/app/tasks/background.py`, `celery_app.py` |
| Geocoding | OpenStreetMap Nominatim (`countrycodes=in`) with coordinate fallback | `backend/app/services/geocoding_service.py` |

## 3. Directory Structure
```text
Fixora/
├── .venv/                       # Project Python virtual environment (ALWAYS use .\.venv\Scripts\python.exe)
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, security headers, /health
│   │   ├── api/deps.py          # Auth & RBAC dependencies (OFFICER_ROLES = {"admin"})
│   │   ├── api/v1/              # 14 routers, 115 total OpenAPI endpoints
│   │   ├── core/                # config.py, security.py, logging.py
│   │   ├── database/            # base.py, session.py
│   │   ├── integrations/ai/     # base.py, factory.py, gemini_provider.py, openai_provider.py, mock_provider.py
│   │   ├── models/              # models.py (39 tables), aishe.py (4 tables), enums.py (43 unique tables total)
│   │   ├── schemas/             # aishe.py, analytics.py, auth.py, chat.py, civic.py, feedback.py, matching.py
│   │   ├── scripts/             # create_admin.py, import_aishe.py
│   │   ├── services/            # ai_service, smart_matching_service, matching_service, lifecycle_service, etc.
│   │   └── tasks/               # background.py, celery_app.py
│   ├── migrations/versions/     # 7 Alembic revisions; head = dfc8f5798186
│   └── tests/                   # 13 pytest test files
├── frontend/src/
│   ├── App.tsx                  # 17 frontend routes (RequireAuth, RequireAdmin, RequireGuest)
│   ├── layouts/AppLayout.tsx    # Role-filtered sidebar navigation
│   ├── pages/                   # 17 page components
│   ├── components/              # feedback/ & landing/ components
│   ├── services/api.ts          # Axios client (withCredentials, FormData handling)
│   └── store/auth.ts            # Zustand auth store
├── data/aishe/                  # Official AISHE datasets
├── docs/                        # Master documentation & 13 handover guides
└── run_all.ps1                  # Supported Windows PowerShell launcher
```

## 4. Database & Alembic State (Verified Read-Only)
- **Alembic Head**: `dfc8f5798186` (`add_aishe_unique_links_and_org_verification_metadata`)
- **Total SQLAlchemy Tables**: `43` unique tables (`39` in `backend/app/models/models.py` + `4` in `backend/app/models/aishe.py`, zero overlapping table names).
- **Verified Local Row Counts**:
  - `aishe_universities`: `1,440` (includes `U-0379` Lovely Professional University)
  - `aishe_colleges`: `54,333`
  - `users`: `2`, `feedback`: `4`, `a_i_analyses`: `4`, `problem_clusters`: `1`, `innovation_challenges`: `2`
  - `organizations`: `0` (hence Smart Matching returns 0 registered partners until institutions are registered & verified).
- **Critical Relationship**: `Organization.aishe_university_id` / `aishe_college_id` use partial unique indexes (`uq_organizations_aishe_university_id`, `uq_organizations_aishe_college_id`) + `ck_organizations_single_aishe_link`. AISHE directory records and registered Partner Organizations are **distinct concepts**—AISHE confirms identity only, never technical capabilities.

## 5. Active Roles & RBAC (Do Not Break)
- **Active Roles (`backend/app/models/enums.py`)**: ONLY `admin` and `citizen` (`ACTIVE_USER_ROLES`).
- **Deferred Roles**: `government_officer`, `university_admin`, `faculty`, `student`, `industry_partner` exist in `UserRole` enum for future phases but are **not active** (`OFFICER_ROLES = {"admin"}` in `backend/app/api/deps.py`).
- **Privacy Enforcement**: Citizens can only view public feedback or their own private feedback on Map (`/api/v1/map/feedback`), Feedback list/detail, and AI Chat (`ChatService._get_feedback_context`).

## 6. AI, Smart Matching & AISHE Architecture
- **AI Provider Factory (`backend/app/integrations/ai/factory.py`)**: Supports `gemini`, `openai`, `mock`. `GeminiProvider` enforces a 25-second timeout (`AI_REQUEST_TIMEOUT * 1000` ms) with automatic fallback to `MockAIProvider` on failure/timeout.
- **Smart Matching Engine (`backend/app/services/smart_matching_service.py`)**:
  - Deterministic **8-dimension scoring** (100% total): Domain/Subdomain (`25%`), Technical/Research Capability (`20%`), Geographic Proximity (`15%`), Resource/Lab/Infrastructure (`15%`), Funding/Mentorship/Pilot Support (`10%`), Track Record (`5%`), Availability/Capacity Fit (`5%`), Verification/Credibility (`5%`).
  - Excludes `REJECTED` and `SUSPENDED` organizations; never fabricates missing capabilities (`matched_capabilities` vs `missing_capabilities`).
- **AISHE Outreach Discovery**: `GET /api/v1/matching/challenges/{id}/aishe-outreach` surfaces unregistered AISHE institutions labeled `"AISHE Outreach Candidate — Not a Registered Partner"`, separate from verified Smart Matching recommendations.

## 7. Known Issues & Current Status
- **Backend Tests**: `57 passed, 1 pre-existing failure` (`tests/test_api.py::test_feedback_crud_comments_votes_and_ai` line 130 expects `403` when citizen deletes own feedback, gets `200`).
- **Frontend Build**: `npm run build` (`tsc && vite build`) passes cleanly.
- **Documentation Discrepancies in Legacy Files**: `README.md` mentions `Recharts` (not in `frontend/package.json`) and `4 integration tests` (actually 13 test files).
- **Empty Partner Registry**: Local DB has `0` registered `organizations` by default; Admin must register & verify partners (e.g., via AISHE Universities tab -> `Register as Partner`).

## 8. Rules Future AI Assistants Must Never Violate
1. **Local DB Only**: Never connect to or modify Supabase. Always verify `postgresql+psycopg`, `localhost:5432`, db `fixora`, user `fixora`.
2. **Use `.venv`**: Always run Python via `.\.venv\Scripts\python.exe` (never global Python).
3. **Never Print Secrets**: Never print `DATABASE_URL`, `SECRET_KEY`, or AI API keys.
4. **Preserve Active RBAC**: Keep active roles strictly `admin` and `citizen` unless explicitly instructed to activate future roles.
5. **Preserve AISHE Data**: Never drop/truncate `aishe_universities` or `aishe_colleges`, and never fabricate capabilities from AISHE names.
6. **Supported Launcher**: Use `.\run_all.ps1` on Windows (`localhost:8000` backend, `localhost:5174` frontend).

## 9. Detailed Documentation Index
See [FIXORA_MASTER_PROJECT_DOCUMENTATION.md](./FIXORA_MASTER_PROJECT_DOCUMENTATION.md) and docs `01`–`12` in `docs/` for complete schemas, API tables, architecture diagrams, and roadmap.
