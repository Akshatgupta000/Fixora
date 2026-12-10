# Fixora — System Architecture

## High-Level Architecture

```mermaid
flowchart TB
    subgraph Client["Frontend (React 19 + Vite + TypeScript)"]
        Router["React Router v7 (RequireAuth / RequireAdmin / RequireGuest)"]
        Store["Zustand Auth Store"]
        Axios["Axios Client (withCredentials: true)"]
        Shell["AppLayout (Dark Sidebar + Single Main Scroll)"]
    end

    subgraph Server["Backend (FastAPI + Python 3.12)"]
        MW["CORS + Security Headers + Logging Middleware"]
        V1["API v1 Routers (/api/v1/*)"]
        Deps["Auth & RBAC Dependencies (get_current_user, require_admin)"]
        Services["Services: AI, Clustering, Geocoding, Matching, Storage, Audit"]
        BG["FastAPI BackgroundTasks / Optional Celery"]
    end

    subgraph Data["Data & External Services"]
        DB[("PostgreSQL (Supabase / Local) or SQLite")]
        Uploads["Local Disk Uploads (/uploads)"]
        AIProviders["Gemini / OpenAI / Deterministic Mock"]
        Nominatim["OpenStreetMap Nominatim Geocoding"]
    end

    Router --> Shell
    Shell --> Axios
    Store --> Router
    Axios -->|"HTTP/JSON + Cookies"| MW
    MW --> V1
    V1 --> Deps
    V1 --> Services
    V1 --> BG
    Services --> DB
    Services --> Uploads
    Services --> AIProviders
    Services --> Nominatim
```

## Frontend Architecture

- **Entry & Routing:** [`frontend/src/App.tsx`](../frontend/src/App.tsx) initializes session state via `GET /api/v1/auth/me` on mount and enforces `RequireAuth`, `RequireAdmin`, and `RequireGuest`.
- **Global Shell:** [`frontend/src/layouts/AppLayout.tsx`](../frontend/src/layouts/AppLayout.tsx) provides a persistent collapsible left sidebar on desktop and a slide-out drawer on mobile, with a single scrollable `<main>` region.
- **State & Networking:** [`frontend/src/store/auth.ts`](../frontend/src/store/auth.ts) stores authenticated user state in memory (no role spoofing in localStorage). [`frontend/src/services/api.ts`](../frontend/src/services/api.ts) uses Axios with `withCredentials: true`.
- **Typography & Styling:** Tailwind CSS v4 with `Cormorant Garamond` for editorial headings and `DM Sans` for UI text, forms, and metrics.

## Backend Architecture

- **Application Entry:** [`backend/app/main.py`](../backend/app/main.py) configures FastAPI, OpenAPI (`/api/docs`, `/api/redoc`), CORS, security headers (`X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`), `/health`, `/uploads` static serving, and mounts [`api_router`](../backend/app/api/v1/router.py) at `/api/v1`.
- **Database Layer:** SQLAlchemy 2.0 ORM (`SessionLocal`, `get_db`) with Alembic migrations under `backend/migrations/versions/`.
- **Background Processing:** AI issue analysis and analytics jobs run via FastAPI `BackgroundTasks` (with optional Celery/Redis configuration in `app/tasks/celery_app.py`).

