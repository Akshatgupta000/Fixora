# Fixora 🏛️

> **AI-powered civic feedback and engagement platform.**
> Citizens report issues, government responds, AI bridges the gap.

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/Frontend-React_19-61DAFB)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/Language-TypeScript-3178C6)](https://typescriptlang.org)
[![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL_16-336791)](https://postgresql.org)

---

## Overview

Fixora is a full-stack civic engagement platform that enables:

- 📝 **Citizen feedback** — complaints, suggestions, questions, praise
- 🤖 **AI analysis** — sentiment, urgency, department routing, spam detection
- 🗳️ **Community voting** — upvotes/downvotes, threaded comments
- 🗺️ **Geographic visualization** — interactive map of geolocated feedback
- 📊 **Government dashboards** — analytics, resolution tracking, status updates
- 💬 **AI Chat** — conversational interface over civic data

---

## Stack

| Layer | Technology |
|---|---|
| Frontend | React 19 + TypeScript + Vite + Tailwind CSS v4 |
| Backend | Python 3.12 + FastAPI + Pydantic v2 |
| Database | PostgreSQL 16 (`postgresql+psycopg` locally; Supabase PostgreSQL in production; in-memory SQLite for pytest only) |
| ORM | SQLAlchemy 2.x + Alembic migrations |
| Auth | JWT (python-jose + bcrypt, Laravel `$2y$` compatible) |
| AI | Gemini 2.0 Flash / OpenAI GPT-4o / Mock (configurable) |
| Cache | In-memory (default) or Redis |
| Background | FastAPI BackgroundTasks (Celery + Redis optional) |
| State | Zustand (frontend) |
| Maps | Leaflet + react-leaflet |
| Charts | Recharts |

---

## Project Structure

```
fixora/
├── frontend/                  # React + TypeScript SPA
│   ├── src/
│   │   ├── pages/             # Dashboard, Feedback, Analytics, Chat, Map, Auth
│   │   ├── layouts/           # AppLayout (sidebar), AuthLayout
│   │   ├── services/api.ts    # Axios client + interceptors
│   │   ├── store/auth.ts      # Zustand auth store (persisted)
│   │   └── lib/utils.ts       # Shared helpers
│   ├── Dockerfile
│   ├── nginx.conf
│   └── vite.config.ts         # /api proxy → localhost:8000
│
├── backend/                   # FastAPI application
│   ├── app/
│   │   ├── main.py            # FastAPI app + CORS + middleware
│   │   ├── api/v1/            # Route handlers (auth, feedback, comments, votes, analytics, map, chat)
│   │   ├── core/              # config.py, security.py, logging.py
│   │   ├── database/          # SQLAlchemy engine + session factory
│   │   ├── models/            # SQLAlchemy ORM models
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   ├── services/          # Business logic (ai_service, chat_service, cache_service)
│   │   ├── integrations/ai/   # AIProvider base + Gemini, OpenAI, Mock implementations
│   │   └── tasks/             # BackgroundTasks + Celery app
│   ├── migrations/            # Alembic migration scripts
│   ├── tests/                 # Pytest suite (4 integration tests, all passing)
│   ├── Dockerfile
│   ├── alembic.ini
│   └── pyproject.toml
│
├── docker-compose.yml
├── run_all.ps1                # Supported Windows PowerShell launcher (validates local PostgreSQL, checks ports 8000 & 5174, runs migrations)
├── run_all.sh                 # Linux/macOS local development launcher
└── README.md
```

---

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 20+
- PostgreSQL 16+ running locally on `localhost:5432` (local development uses PostgreSQL, not SQLite)

### Run the project

#### Linux (Backend + Frontend)

Start the FastAPI backend from the project root:

```bash
source .venv/bin/activate
cd backend
uvicorn app.main:app --reload --port 8000
```

In a second terminal, start the Vite React frontend from the project root:

```bash
cd frontend
npm run dev
```

| Service | URL |
|---|---|
| Frontend | http://localhost:5174 |
| Backend API | http://localhost:8000 |
| API Docs | http://localhost:8000/api/docs |

#### Windows (PowerShell — Supported)

```powershell
.\run_all.ps1
```

> `run_all.ps1` is the currently supported Windows development launcher. If PowerShell blocks script execution, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry. Pass `-ReinstallDeps` to explicitly reinstall backend/frontend dependencies.

*`run_all.ps1` uses the project-root `.venv`, verifies `backend\.env` exists (never modifying `.env` files), checks that ports `8000` and `5174` are free (aborting if either is occupied without killing unrelated processes), validates that `get_settings().DATABASE_URL` targets local PostgreSQL (`postgresql+psycopg`, `localhost:5432`, database `fixora`, user `fixora`), runs a `SELECT 1` check, applies `alembic upgrade head`, starts FastAPI on **http://127.0.0.1:8000**, and launches Vite on **http://localhost:5174**. Press **Ctrl+C** to stop both frontend and backend servers.*

> **Note on `run_all.sh`:** `run_all.sh` is a legacy, unverified Linux/macOS script that does not include `run_all.ps1`'s local PostgreSQL safety checks, port checks, or `.env` protection, and is **not recommended** for use. On Linux/macOS, use the manual setup steps below.

### Manual Setup (Step-by-Step)

#### 1. Clone & configure

```powershell
git clone https://github.com/Akshatgupta000/Fixora.git
cd Fixora

# Backend env (configure local PostgreSQL; never commit .env files)
Copy-Item backend\.env.example backend\.env
```

Edit `backend\.env` (and ensure any root `.env` or shell `$env:DATABASE_URL` does not override it with a remote URL):

```env
DATABASE_URL=postgresql+psycopg://fixora:<your-local-password>@localhost:5432/fixora
SECRET_KEY=<your-random-secret-key>
AI_PROVIDER=gemini
GEMINI_API_KEY=<your-gemini-api-key>
```

> **Production separation:** Production uses Supabase PostgreSQL. Keep production credentials out of local `.env` files; local scripts and migrations must never target Supabase.

#### 2. Backend (FastAPI, using project-root `.venv`)

```powershell
# From project root (D:\Capstone\Fix\Fixora\Fixora)
.\.venv\Scripts\Activate.ps1

# Install dependencies if creating a fresh venv
.\.venv\Scripts\python.exe -m pip install -e ".\backend[dev]"

# Run database migrations from backend\
Set-Location backend
..\.venv\Scripts\python.exe -m alembic -c alembic.ini upgrade head

# Create the first local Admin account (interactive, never promotes existing Citizens)
..\.venv\Scripts\python.exe -m app.scripts.create_admin

# Start the backend
..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

Backend available at: **http://localhost:8000**  
API docs: **http://localhost:8000/api/docs**  
Press **Ctrl+C** in the terminal to stop the backend.

#### 3. Frontend (React)

```powershell
Set-Location frontend
npm install   # first run only
npm run dev
```

Frontend available at: **http://localhost:5174** (Press **Ctrl+C** to stop).

Vite auto-proxies `/api/*` → `http://localhost:8000` (configured in `frontend/vite.config.ts`).

---

## Docker Setup

```bash
# Copy and configure environment
cp backend/.env.example backend/.env
# Edit backend/.env with your values

# Build and start all services
docker compose up --build
```

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8001 |
| API Docs | http://localhost:8001/api/docs |
| PostgreSQL | localhost:5432 |

---

## Database

Local development uses **PostgreSQL 16** (`localhost:5432`, database `fixora`, user `fixora`, SQLAlchemy driver `postgresql+psycopg`). SQLite is used **only** as an in-memory database inside automated `pytest` unit tests.

### Local PostgreSQL 16

```powershell
# In backend/.env:
DATABASE_URL=postgresql+psycopg://fixora:<your-local-password>@localhost:5432/fixora

Set-Location backend
..\.venv\Scripts\python.exe -m alembic -c alembic.ini upgrade head
```

### Production (Supabase PostgreSQL)

Production deployments use Supabase PostgreSQL and must be configured separately in production environment variables. Never point local `.env` files or `run_all.ps1` at Supabase.

### Alembic commands

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m alembic -c alembic.ini current          # check current revision
..\.venv\Scripts\python.exe -m alembic -c alembic.ini upgrade head     # apply all migrations
..\.venv\Scripts\python.exe -m alembic -c alembic.ini downgrade -1     # roll back one step
..\.venv\Scripts\python.exe -m alembic -c alembic.ini revision --autogenerate -m "description"
```

---

## AI Configuration

Gemini is the default AI provider. Set `GEMINI_API_KEY` in `backend/.env` to enable live Gemini responses:

```bash
AI_PROVIDER=gemini
GEMINI_API_KEY=your-gemini-api-key
```

`GEMINI_API_KEY` can be created in Google AI Studio. Keep it private and do not commit it.

To select a different provider, set `AI_PROVIDER` in `backend/.env`:

| Value | Description |
|---|---|
| `gemini` | Google Gemini 3.8 Flash — requires `GEMINI_API_KEY` |
| `mock` | Deterministic fake responses — no API key needed |
| `openai` | OpenAI GPT-4o — requires `OPENAI_API_KEY` |

AI analyzes feedback for: sentiment, urgency, department routing, spam/toxicity detection, keyword extraction, and duplicate detection.

> **Note:** AI suggestions never automatically override government decisions. Human review is always required.

---

## API Endpoints

All endpoints are versioned under `/api/v1/`.

| Resource | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `/auth/login`, `/auth/logout`, `GET /auth/me` |
| Profile | `PATCH /auth/profile`, `PUT /auth/password`, `DELETE /auth/profile` |
| Feedback | `GET/POST /feedback`, `GET/PUT/DELETE /feedback/{id}` |
| AI Analysis | `POST /feedback/{id}/analyze`, `GET /feedback/{id}/similar` |
| Status | `POST /feedback/status` (admin) |
| Comments | `GET/POST /feedback/{id}/comments`, `PUT/DELETE /feedback/comments/{id}` |
| Votes | `POST /feedback/vote`, `GET /feedback/{id}/votes` |
| Dashboard | `GET /dashboard/summary`, `GET /dashboard/feedback-stats` (admin) |
| Analytics | `GET /analytics`, `POST /analytics/generate-ai`, `POST /analytics/clear-cache` |
| Map | `GET /map/feedback` |
| Chat | `GET/POST /chat/conversations`, `POST /chat/conversations/{id}/messages` |
| Health | `GET /health` |

Full interactive docs: **http://localhost:8000/api/docs**

---

## Running Tests

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m pytest tests/ -v
```

Tests use an in-memory SQLite database (`tests/conftest.py`) and mock AI provider — no external database or API key required.

---

## Frontend Build

```bash
cd frontend
npm run build      # production build → dist/
npm run types      # TypeScript type check
npm run lint       # ESLint
```

---

## Background Workers (Optional)

For heavy AI workloads, Redis + Celery workers can be enabled:

```bash
cd backend
# Start Redis first
docker run -d -p 6379:6379 redis:7-alpine

# Install optional worker dependencies
pip install -e ".[workers]"

# Start Celery worker
celery -A app.tasks.celery_app worker --loglevel=info --concurrency=2
```

---

## User Roles

Currently active roles:

| Role | Capabilities |
|---|---|
| `citizen` | Public registration, submit/view/vote/comment on feedback, Map, AI Chat, Notifications |
| `admin` | Full platform administration, User Management, AI Analytics generation, Clusters, Challenges, Partners, Projects & IRL, AISHE import audit |

See [docs/RBAC_AND_ADMIN_GUIDE.md](docs/RBAC_AND_ADMIN_GUIDE.md) for Admin bootstrap instructions and deferred future roles.

---

## Troubleshooting

**Backend fails to start — `DATABASE_URL` error**
- Verify PostgreSQL is running and credentials match `backend/.env`
- Run `python -m alembic upgrade head` before starting the backend

**Frontend shows blank or 401 errors**
- Ensure the Fixora backend is running on port 8000
- Vite proxy (`/api` → `localhost:8000`) is configured in `vite.config.ts`

**AI analysis does nothing / mock responses**
- Check `AI_PROVIDER` and corresponding API key in `backend/.env`
- With `AI_PROVIDER=mock` all analysis returns deterministic placeholder data

**Tests fail with import errors**
- Activate the virtual environment: `source backend/.venv/bin/activate`
- Ensure dependencies are installed: `pip install -e ".[dev]"`

---

## Migration History

This application was migrated from Laravel 12 / PHP to React + TypeScript + FastAPI + PostgreSQL.
See `MIGRATION_REPORT.md` for the full migration inventory and status.

## Updated Project Structure

```text
fixora/
├── frontend/                  # React + TypeScript SPA
│   ├── src/
│   │   ├── pages/             # Dashboard, Feedback, Analytics, Chat, Map, Auth
│   │   ├── layouts/           # AppLayout (sidebar), AuthLayout
│   │   ├── services/api.ts    # Axios client + interceptors
│   │   ├── store/auth.ts      # Zustand auth store (persisted)
│   │   └── lib/utils.ts       # Shared helpers
│   ├── Dockerfile
│   ├── nginx.conf
│   └── vite.config.ts         # /api proxy → localhost:8000
│
├── backend/                   # FastAPI application
│   ├── app/
│   │   ├── main.py            # FastAPI app + CORS + middleware
│   │   ├── api/v1/            # Route handlers (auth, feedback, comments, votes, analytics, map, chat)
│   │   ├── core/              # config.py, security.py, logging.py
│   │   ├── database/          # SQLAlchemy engine + session factory
│   │   ├── models/            # SQLAlchemy ORM models
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   ├── services/          # Business logic (ai_service, chat_service, cache_service, storage_service)
│   │   ├── integrations/ai/   # AIProvider base + Gemini, OpenAI, Mock implementations
│   │   └── tasks/             # BackgroundTasks + Celery app
│   ├── migrations/            # Alembic migration scripts
│   ├── tests/                 # Pytest suite (integration tests)
│   ├── Dockerfile
│   ├── alembic.ini
│   └── pyproject.toml
│
├── uploads/                   # Uploaded feedback images (generated at runtime, ignored by git)
│
├── run_all.ps1                # Supported Windows PowerShell launcher (checks ports 8000 & 5174 and aborts if occupied, validates local PostgreSQL, runs migrations, starts backend & frontend)
├── run_all.sh                 # Legacy Linux/macOS script (unverified; lacks local PostgreSQL safety checks — not recommended)
└── README.md
```

> [!NOTE] The `uploads/` directory is created at runtime to store optional feedback images. It is added to `.gitignore`.

## Feedback Submission Flow

```mermaid
flowchart TD
    A[User fills Feedback form] --> B{Is photo attached?}
    B -- Yes --> C[FormData with image]
    B -- No --> D[JSON payload]
    C --> E[POST /api/v1/feedback (multipart/form-data)]
    D --> E
    E --> F[FastAPI endpoint validates data]
    F --> G[Save image via storage_service (if any)]
    G --> H[Create Feedback ORM object & persist]
    H --> I[Trigger AI analysis background task]
    I --> J[Return Feedback response (incl. image_url)]
    J --> K[Frontend shows success toast and displays new feedback]
```

## Updated Project Structure

```text
fixora/
├── frontend/                  # React + TypeScript SPA
│   ├── src/
│   │   ├── pages/             # Dashboard, Feedback, Analytics, Chat, Map, Auth
│   │   ├── layouts/           # AppLayout (sidebar), AuthLayout
│   │   ├── services/api.ts    # Axios client + interceptors
│   │   ├── store/auth.ts      # Zustand auth store (persisted)
│   │   └── lib/utils.ts       # Shared helpers
│   ├── Dockerfile
│   ├── nginx.conf
│   └── vite.config.ts         # /api proxy → localhost:8000
│
├── backend/                   # FastAPI application
│   ├── app/
│   │   ├── main.py            # FastAPI app + CORS + middleware
│   │   ├── api/v1/            # Route handlers (auth, feedback, comments, votes, analytics, map, chat)
│   │   ├── core/              # config.py, security.py, logging.py
│   │   ├── database/          # SQLAlchemy engine + session factory
│   │   ├── models/            # SQLAlchemy ORM models
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   ├── services/          # Business logic (ai_service, chat_service, cache_service, storage_service)
│   │   ├── integrations/ai/   # AIProvider base + Gemini, OpenAI, Mock implementations
│   │   └── tasks/             # BackgroundTasks + Celery app
│   ├── migrations/            # Alembic migration scripts
│   ├── tests/                 # Pytest suite (integration tests)
│   ├── Dockerfile
│   ├── alembic.ini
│   └── pyproject.toml
│
├── uploads/                   # Uploaded feedback images (generated at runtime, ignored by git)
│
├── run_all.ps1                # Supported Windows PowerShell launcher (checks ports 8000 & 5174 and aborts if occupied, validates local PostgreSQL, runs migrations, starts backend & frontend)
├── run_all.sh                 # Legacy Linux/macOS script (unverified; lacks local PostgreSQL safety checks — not recommended)
└── README.md
```

> [!NOTE] The `uploads/` directory is created at runtime to store optional feedback images. It is added to `.gitignore`.

## Feedback Submission Flow

```mermaid
flowchart TD
    A[User fills Feedback form] --> B{Is photo attached?}
    B -- Yes --> C[FormData with image]
    B -- No --> D[JSON payload]
    C --> E[POST /api/v1/feedback (multipart/form-data)]
    D --> E
    E --> F[FastAPI endpoint validates data]
    F --> G[Save image via storage_service (if any)]
    G --> H[Create Feedback ORM object & persist]
    H --> I[Trigger AI analysis background task]
    I --> J[Return Feedback response (incl. image_url)]
    J --> K[Frontend shows success toast and displays new feedback]
```