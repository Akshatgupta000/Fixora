# Fixora

**An AI-powered, community-driven platform for civic collaboration and real-world impact.**

> *"People identify problems. Communities organize themselves. Organizations contribute resources. Together, they create real-world impact."*

---

## Documentation Navigation

| Document | Description |
|---|---|
| [Project Overview](docs/PROJECT_OVERVIEW.md) | Vision, mission, problem statement, target users, and module summary |
| [Architecture](docs/ARCHITECTURE.md) | System architecture, frontend/backend layers, auth flow, AI & DB diagrams |
| [Features](docs/FEATURES.md) | Feature-by-feature breakdown with routes, APIs, permissions, and status |
| [Database](docs/DATABASE.md) | SQLAlchemy models, foreign keys, constraints, enums, and Alembic migrations |
| [API Reference](docs/API_REFERENCE.md) | Route groups, HTTP methods, authentication, and RBAC requirements |
| [Setup Guide](docs/SETUP.md) | Local development, Docker Compose, database migrations, and admin CLI |
| [Security](docs/SECURITY.md) | JWT HttpOnly cookies, RBAC, privacy isolation, uploads, and limitations |
| [Analytics](docs/ANALYTICS.md) | Personal vs community metrics, formulas, AI sentiment coverage, and filters |
| [Roadmap](docs/ROADMAP.md) | Implemented, partially implemented, and planned capabilities |

---

## Project Overview

Fixora is a full-stack civic engagement and community collaboration platform built with **FastAPI**, **SQLAlchemy**, **PostgreSQL**, **React 19**, **TypeScript**, and **Tailwind CSS v4**.

Conventional civic complaint portals often stop at ticket submission, leaving residents disconnected from how issues are prioritized or resolved. Fixora connects **issue reporting**, **public/private community groups**, **community-led projects**, **volunteer coordination**, **resource pledges & confirmations**, **AI-assisted triage**, and **impact reporting** inside one unified workspace.

Standard users (`citizen` role) share a single unified account model and can report issues, join or create communities, start projects, apply as volunteers, and contribute resources without needing separate account types for each affiliation. Platform administrators (`admin` role) oversee moderation, group verification, AISHE university/partner matching, and AI analytics.

---

## Problem Statement

Civic engagement efforts frequently stall due to:
- **Isolated reporting:** Residents submit complaints with little visibility into follow-up or collective action.
- **Unorganized collaboration:** Local groups, student clubs, NGOs, and residential societies lack shared project workspaces.
- **Volunteer & resource friction:** Matching skilled volunteers and physical/material resources to local initiatives is manual and fragmented.
- **Opaque outcomes:** Distinguishing unverified pledges or self-reported updates from confirmed contributions and verified outcomes is difficult.

---

## Our Solution

Fixora supports an end-to-end **Issue-to-Impact** workflow:

```text
Identify an Issue ──▶ Discover/Create Community ──▶ Organize a Project ──▶ Recruit Volunteers ──▶ Coordinate Resources ──▶ Track Outcomes & Impact
```

- **Implemented end-to-end:** Issue reporting/voting/following/commenting, public & private groups with role-based permissions and admin verification, standalone/group-owned projects, volunteer applications & review, resource requirements with pledged vs. confirmed tracking, group collaborations, project discussions, impact reports, notifications, and live community/personal analytics.
- **Advisory / Assisted:** AI issue analysis (sentiment, urgency, department suggestion), AI chat assistant, and university/industry smart matching (with deterministic fallback when external AI providers are disabled).

---

## Key Features

- **Civic Issue Management:** Submit public or private issues with optional geolocation, image uploads (JPG/PNG/WebP), upvotes/downvotes, threaded comments, status history, and issue-following.
- **Community & Group Management:** Create public or private communities across categories (local community, university, NGO, residential society, etc.), manage membership requests, assign group roles (`owner`, `admin`, `project_lead`, `coordinator`, `member`), and request platform verification.
- **Community Project Management:** Launch projects owned by individuals or groups, link multiple issues without auto-closing them, manage tasks, post updates, host threaded project discussions, invite collaborating groups, and publish impact reports.
- **Volunteer Coordination:** Browse open volunteer opportunities, submit applications with offered skills, withdraw or review applications, and assign responsibilities to accepted project members.
- **Resource Management:** Define project resource needs (materials, equipment, transport, venue, skills, volunteer hours, etc.), accept pledges, and require manager confirmation before pledges count as fulfilled.
- **AI-Powered Assistance:** Automatic/on-demand issue analysis (Gemini, OpenAI, or deterministic mock fallback), conversational AI Assistant (`/chat`), issue clustering, and AISHE university/industry capability matching.
- **Analytics & Impact Tracking:** Personal impact overview (`/dashboard`, `/community-analytics`), database-accurate community response rate, category breakdown, AI sentiment coverage with low-sample warnings, and timeframe filtering (`All Time`, `30 Days`, `7 Days`).
- **Administration & Moderation:** Role-protected admin workspace for user status/role management, group verification approvals/rejections, AI analytics generation, AISHE university directory management, and audit logging.

---

## User Roles and Permissions

| Scope | Role | Capabilities |
|---|---|---|
| **Platform** | `citizen` (standard user) | Report/vote/follow issues, create/join communities, create/join projects, apply to volunteer, pledge resources, view public community analytics & personal impact. Cannot access `/analytics` (Admin AI) or admin endpoints. |
| **Platform** | `admin` | All platform capabilities plus user management, group verification decisions, issue status/priority overrides, AISHE/organization matching, admin AI analytics, and audit log access. |
| **Group** | `owner` | Full control of a group: edit/delete group, manage roles, approve/reject requests, request verification. |
| **Group** | `admin` | Manage members, approve/reject join requests, edit group details, respond to project collaboration invites. |
| **Group** | `project_lead` | Create and manage group-affiliated projects and execution. |
| **Group** | `coordinator` | Coordinate volunteers and community activities. |
| **Group** | `member` | Participate in group discussions and join eligible projects. |

A single `citizen` account can hold different group roles across multiple communities simultaneously.

---

## Application Screenshots

Legacy UI screenshots from July 2025 are stored in [`screenshots/`](screenshots/) (predating the dark-sidebar layout and Community Collaboration modules). Updated screenshots of the redesigned sidebar Citizen Portal, Community Projects workspace, and Citizen Analytics view can be added to [`screenshots/`](screenshots/) as needed.

---

## Technology Stack

| Layer | Technologies (Verified in Repository) |
|---|---|
| **Frontend** | React 19, TypeScript 5.7, Vite 6.1, Tailwind CSS v4, React Router DOM v7, Zustand 5, Axios, Lucide React, Sonner, React Markdown + `remark-gfm` |
| **Maps** | Leaflet, React Leaflet 5, OpenStreetMap Nominatim geocoding |
| **Backend** | Python 3.12+, FastAPI, Uvicorn, Pydantic v2, `pydantic-settings`, SQLAlchemy 2.0, Alembic 1.14 |
| **Database** | PostgreSQL (via `psycopg[binary]`, Supabase-hosted PostgreSQL supported) and SQLite (local dev/tests) |
| **Auth & Security** | JWT (`python-jose`), `bcrypt`, HttpOnly cookie + Bearer token support |
| **AI Integrations** | `google-genai` (Gemini), `openai` (GPT), plus built-in deterministic `mock` provider |
| **Background / Cache** | FastAPI `BackgroundTasks`, optional Celery + Redis (`pyproject.toml` `[workers]` extra), in-memory TTL cache |
| **Containers** | Docker & Docker Compose (`postgres:16-alpine`, Python backend, Nginx frontend) |
| **Testing & Tooling** | `pytest` / FastAPI `TestClient`, Vitest, `@testing-library/react`, ESLint 9, `tsc` |

---

## Architecture

### System Architecture

```mermaid
flowchart LR
    Browser["Citizen / Admin Browser"] -->|"HTTPS / Vite Proxy"| FE["React 19 + Vite SPA (Zustand + Axios)"]
    FE -->|"/api/v1/* (JWT Cookie / Bearer)"| API["FastAPI Backend"]
    API --> Auth["RBAC & JWT Security"]
    API --> ORM["SQLAlchemy 2.0 ORM"]
    ORM --> DB[("PostgreSQL / SQLite")]
    API --> Storage["Local Upload Storage (/uploads)"]
    API --> AI["AI Service (Gemini / OpenAI / Mock)"]
    API --> Geo["Nominatim Geocoding"]
```

### Issue-to-Impact Workflow

```mermaid
flowchart LR
    Issue["Public Issue Reported"] --> Project["Community Project Linked"]
    Group["Public/Private Group"] -->|"Invited / Owns"| Project
    Project --> Volunteers["Volunteer Applications & Approval"]
    Project --> Resources["Resource Pledges -> Confirmed"]
    Volunteers --> Impact["Project Completion & Impact Report"]
    Resources --> Impact
```

---

## Database Design

Core SQLAlchemy entities are defined in [`backend/app/models/models.py`](backend/app/models/models.py), [`backend/app/models/community.py`](backend/app/models/community.py), and [`backend/app/models/aishe.py`](backend/app/models/aishe.py):

- **Users & Auth:** `User`, `AuditEvent`
- **Issues & Feedback:** `Feedback`, `Category`, `FeedbackCategory`, `FeedbackComment`, `FeedbackVote`, `FeedbackStatus`, `FeedbackFollow`, `IssueCluster`, `ClusterMember`
- **Communities & Groups:** `Group`, `GroupMembership`, `GroupVerificationRequest`
- **Projects & Execution:** `Project`, `ProjectIssueLink`, `ProjectMember`, `ProjectTask`, `ProjectUpdate`, `ProjectComment`, `ProjectMilestone`, `GroupProjectCollaboration`, `ImpactReport`
- **Volunteers & Resources:** `VolunteerApplication`, `ResourceRequirement`, `ResourceContribution`
- **AI & Intelligence:** `AIAnalysis`, `AIModelMetrics`, `PriorityAssessment`, `PriorityDecision`, `ChatConversation`, `ChatMessage`
- **Organizations & AISHE:** `Organization`, `Department`, `Faculty`, `Laboratory`, `IndustryCapability`, `InnovationChallenge`, `Team`, `TeamMember`, `SolutionProposal`, `SmartMatchRecommendation`, `Collaboration`, `PilotDeployment`, `AISHEInstitution`
- **Notifications:** `Notification`

See [docs/DATABASE.md](docs/DATABASE.md) for table relationships, constraints, and migrations.

---

## Project Directory Structure

```text
Fixora/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # FastAPI route modules (auth, feedback, groups, community_projects, analytics, etc.)
│   │   ├── core/            # Settings, JWT/bcrypt security, logging
│   │   ├── database/        # SQLAlchemy base and session management
│   │   ├── models/          # ORM models (models.py, community.py, aishe.py, enums.py)
│   │   ├── schemas/         # Pydantic v2 request/response schemas
│   │   ├── scripts/         # CLI utilities (create_admin.py, import_aishe.py)
│   │   ├── services/        # AI, clustering, geocoding, matching, storage, audit services
│   │   ├── tasks/           # Background tasks and optional Celery app
│   │   └── main.py          # FastAPI application entrypoint
│   ├── migrations/          # Alembic configuration and versioned migrations
│   ├── tests/               # Backend RBAC, community collaboration, and analytics tests
│   ├── alembic.ini
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/      # Reusable UI, feedback, map, and landing components
│   │   ├── layouts/         # AppLayout (sidebar shell) and AuthLayout
│   │   ├── pages/           # Citizen & Admin pages (Dashboard, CommunityAnalytics, Groups, etc.)
│   │   ├── services/        # Axios API client
│   │   ├── store/           # Zustand auth store
│   │   ├── types/           # TypeScript domain interfaces
│   │   ├── App.tsx          # React Router route definitions and guards
│   │   └── index.css        # Global Tailwind v4 + Cormorant Garamond / DM Sans typography
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   └── .env.example
├── docs/                    # Technical documentation suite
├── docker-compose.yml       # Local PostgreSQL + backend + frontend stack
└── README.md
```

---

## Installation and Setup

### Prerequisites
- **Python 3.12+**
- **Node.js 20+** and **npm**
- **PostgreSQL 16+** (or Supabase PostgreSQL connection URI; SQLite is also supported for local dev/testing)

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd Fixora
```

### 2. Backend Setup

**Linux / macOS (Bash):**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ./backend
cp backend/.env.example backend/.env
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .\backend
Copy-Item backend\.env.example backend\.env
```
*(If PowerShell blocks script activation, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or invoke `.venv\Scripts\python.exe` directly.)*

Edit `backend/.env` to set `DATABASE_URL`, `SECRET_KEY`, and `AI_PROVIDER` (`mock` for offline local dev, or `gemini`/`openai` with an API key).

Run database migrations and start the backend:

**Linux / macOS:**
```bash
cd backend
alembic -c alembic.ini upgrade head
uvicorn app.main:app --reload --port 8000
```

**Windows (PowerShell):**
```powershell
cd backend
..\.venv\Scripts\alembic.exe -c alembic.ini upgrade head
..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### 3. Frontend Setup

**Linux / macOS:**
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

**Windows (PowerShell — in a second terminal):**
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

The Vite dev server runs on `http://localhost:5174` (or `5173` depending on `vite.config.ts`) and proxies `/api` requests to the backend.

> **Windows One-Command Launcher (Local PostgreSQL only):** If you are using a local PostgreSQL instance on `localhost:5432` with database `fixora` and user `fixora`, you can also run `.\run_all.ps1` from the project root after creating `.venv` and `backend\.env`.

### 4. Create a Platform Admin (CLI)

**Linux / macOS:**
```bash
cd backend
../.venv/bin/python -m app.scripts.create_admin
```

**Windows (PowerShell):**
```powershell
cd backend
..\.venv\Scripts\python.exe -m app.scripts.create_admin
```

See [docs/SETUP.md](docs/SETUP.md) for Docker Compose and troubleshooting details.

---

## Environment Variables

### Backend (`backend/.env.example`)

| Variable | Required | Default | Description |
|---|---|---|---|
| `APP_ENV` | No | `local` | Runtime environment (`local`, `development`, `production`). Non-local enforces strong `SECRET_KEY` and `AUTH_DISABLED=false`. |
| `DATABASE_URL` | Yes | `postgresql+psycopg://...` | PostgreSQL or SQLite connection URI. |
| `SECRET_KEY` | Yes (prod) | dev placeholder | HS256 JWT signing key (min 32 chars in non-local). |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `1440` | JWT expiration in minutes. |
| `CORS_ORIGINS` | No | `http://localhost:5173,...` | Comma-separated allowed origins. |
| `AI_PROVIDER` | No | `gemini` | `gemini`, `openai`, or `mock`. |
| `GEMINI_API_KEY` / `GEMINI_MODEL` | If Gemini | `""` / `gemini-3.8-flash` | Google Gemini credentials and model. |
| `OPENAI_API_KEY` / `OPENAI_MODEL` | If OpenAI | `""` / `gpt-4o` | OpenAI credentials and model. |
| `UPLOAD_DIR` / `UPLOAD_BASE_URL` | No | `uploads` / `/uploads` | Local image attachment storage directory and URL prefix. |
| `MAX_IMAGE_UPLOAD_BYTES` | No | `5242880` | Max upload size (5 MB). |
| `GEOCODING_PROVIDER` | No | `nominatim` | Geocoding provider (OpenStreetMap Nominatim). |

### Frontend (`frontend/.env.example`)

| Variable | Required | Default | Description |
|---|---|---|---|
| `VITE_API_URL` | No | `""` | Backend base URL. Leave empty in dev to use Vite proxy. |

---

## API Documentation

All API routes are mounted under `/api/v1` (with `/health` at root). When running the backend, interactive OpenAPI docs are available at:
- **Swagger UI:** `http://localhost:8000/api/docs`
- **ReDoc:** `http://localhost:8000/api/redoc`

See [docs/API_REFERENCE.md](docs/API_REFERENCE.md) for the complete endpoint reference.

---

## Security

- **Password Hashing:** `bcrypt` via `app/core/security.py`.
- **Session & Token Auth:** HS256 JWT stored in HttpOnly cookie and/or `Authorization: Bearer` header.
- **Role-Based Access Control:** `citizen` accounts are always assigned on public `/auth/register`; `admin` accounts are provisioned via the trusted `create_admin.py` CLI. Backend dependencies (`require_admin`, `require_officer_or_admin`) enforce role checks independently of frontend UI.
- **Privacy Isolation:** Private feedback (`is_public=False`), private groups (`visibility="private"`), and private project discussions are restricted on the backend.
- **Upload Validation:** Magic-byte inspection + extension/MIME checks + 5 MB size limit in `storage_service.py`.

See [docs/SECURITY.md](docs/SECURITY.md) for details and known security limitations.

---

## Testing

### Backend Integration Tests

```bash
cd backend
AI_PROVIDER=mock DATABASE_URL=sqlite:///:memory: ../.venv/bin/python -m pytest
```

If `pytest` is not installed in `.venv`, tests can also be executed directly via FastAPI `TestClient` against in-memory SQLite (see [docs/SETUP.md](docs/SETUP.md)). Currently **26 backend test cases** across `test_rbac_and_admin.py`, `test_community_collaboration.py`, and `test_citizen_dashboard_analytics.py` verify RBAC, group/project lifecycles, and dashboard analytics accuracy.

### Frontend TypeScript & Build Checks

```bash
cd frontend
./node_modules/.bin/tsc --noEmit
./node_modules/.bin/vite build
```

> **Note:** `frontend/src/test/App.test.tsx` requires `@testing-library/react` and `vitest` to be installed in `frontend/node_modules`, and `npm run lint` requires `eslint-plugin-react-hooks`.

---

## Deployment

- `docker-compose.yml` defines a 3-service stack: `postgres:16-alpine`, FastAPI `backend` (running `alembic upgrade head` on startup), and Nginx-served `frontend`.
- Production deployments should set `APP_ENV=production`, a strong `SECRET_KEY`, managed PostgreSQL (`DATABASE_URL`), and object storage for `/uploads` if multi-instance scaling is required.

---

## Current Development Status

- **Implemented:** Unified citizen/admin auth & RBAC, issue reporting/voting/following/commenting, public/private communities with group roles & admin verification, standalone/group projects, volunteer applications/review, resource pledges/confirmations, group collaborations, project discussions, impact reports, notifications, interactive Leaflet map, AI chat & issue analysis (with mock fallback), and personal/community analytics.
- **Partially Implemented:** Confirmed volunteer hours tracking (currently displays `"Not yet tracked"` in UI rather than fabricating hours); AISHE university intelligence depends on imported dataset files.
- **Known Limitations:** Live Chrome browser E2E tests are not automated in CI; local file uploads in `uploads/` are single-node disk storage.

---

## Future Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md) for the breakdown of completed, in-progress, and planned enhancements (such as verified volunteer time-logging, automated CI test pipelines, and cloud object storage).

---

## Contributing

1. Fork the repository and create a feature branch (`git checkout -b feat/your-feature`).
2. Keep backend and frontend changes covered by tests and type checks.
3. Run `tsc --noEmit`, `vite build`, and backend tests before opening a pull request.

---

## License and Acknowledgements

No `LICENSE` file is currently specified in this repository. Please check with the repository owner before redistributing or using this code in production.
