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
| Database | PostgreSQL 16 (SQLite supported for local dev) |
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
├── run_all.ps1                # Windows PowerShell setup & run script
├── run_all.sh                 # Linux/macOS setup & run script
└── README.md
```

---

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 20+
- PostgreSQL 16+ (or use SQLite for quick dev)

### Run the project (single command)

#### Windows (PowerShell)

```powershell
`.\run_all.ps1`
```

> If PowerShell blocks script execution, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry. Pass `-ReinstallDeps` to force reinstalling backend packages.

#### Linux / macOS

```bash
chmod +x run_all.sh && ./run_all.sh
```

*The script sets up `.venv`, installs dependencies, ensures `backend/.env` exists, runs database migrations, starts the FastAPI backend on **http://localhost:8000**, and launches the Vite React frontend on **http://localhost:5174**.*

### Manual Setup (Step-by-Step)

#### 1. Clone & configure

```bash
git clone https://github.com/Akshatgupta000/Fixora.git
cd Fixora

# Backend env
cp backend/.env.example backend/.env
# Edit backend/.env — set DATABASE_URL, SECRET_KEY, AI_PROVIDER + keys
```

#### 2. Backend (FastAPI)

```bash
cd backend

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install dependencies
python -m pip install -e ".[dev]"

# Run database migrations
python -m alembic upgrade head

# Start the backend
python -m uvicorn app.main:app --reload --port 8000
```

Backend available at: **http://localhost:8000**
API docs: **http://localhost:8000/api/docs**

#### 3. Frontend (React)

```bash
cd frontend
npm install
npm run dev
```

Frontend available at: **http://localhost:5174**

Vite auto-proxies `/api/*` → `http://localhost:8000` (no extra config needed).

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

### SQLite (zero-setup local dev)

```bash
# In backend/.env:
DATABASE_URL=sqlite:///./fixora.db

cd backend
python -m alembic upgrade head
```

### PostgreSQL (recommended)

```bash
# Start Postgres
docker run -d --name fixora-pg \
  -e POSTGRES_USER=fixora -e POSTGRES_PASSWORD=fixora -e POSTGRES_DB=fixora \
  -p 5432:5432 postgres:16-alpine

# In backend/.env:
DATABASE_URL=postgresql+psycopg://fixora:fixora@localhost:5432/fixora

cd backend
python -m alembic upgrade head
```

### Alembic commands

```bash
cd backend
python -m alembic upgrade head           # apply all migrations
python -m alembic downgrade -1           # roll back one step
python -m alembic revision --autogenerate -m "description"  # create new migration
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

```bash
cd backend
source .venv/bin/activate
python -m pytest tests/ -v
```

Expected output:
```
tests/test_api.py::test_health_check PASSED
tests/test_api.py::test_auth_register_login_me_and_laravel_hash PASSED
tests/test_api.py::test_feedback_crud_comments_votes_and_ai PASSED
tests/test_api.py::test_analytics_dashboard_and_chat PASSED

4 passed in ~3s
```

Tests use an in-memory SQLite database and mock AI provider — no external dependencies required.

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

| Role | Capabilities |
|---|---|
| `citizen` | Submit, view, vote, comment on feedback |
| `admin` | All citizen actions + status updates, AI analysis triggers, analytics |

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
├── run_all.ps1                # Windows PowerShell setup & run script (kills stale port 8000, runs migrations, starts backend & frontend)
├── run_all.sh                 # Linux/macOS counterpart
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
├── run_all.ps1                # Windows PowerShell setup & run script (kills stale port 8000, runs migrations, starts backend & frontend)
├── run_all.sh                 # Linux/macOS counterpart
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