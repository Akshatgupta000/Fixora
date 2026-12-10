# 02 — Complete Project Architecture

## High-Level System Architecture
```mermaid
flowchart LR
    User["Citizen / Admin Browser (React 19 + Vite :5174)"]
    ViteProxy["Vite Dev Proxy (/api, /uploads)"]
    FastAPI["FastAPI App (:8000) + Security Middleware"]
    Routers["14 API v1 Routers (115 Endpoints)"]
    Services["Domain Services (AI, Smart Matching, Clustering, Priority, Lifecycle, Chat)"]
    BG["BackgroundTasks / Optional Celery"]
    DB["PostgreSQL 16 (fixora, 43 Tables)"]
    AI["AIProvider (Gemini / OpenAI / Mock Fallback)"]
    Geo["OpenStreetMap Nominatim (India Geocoding)"]
    Uploads["Local File Storage (/uploads)"]

    User --> ViteProxy --> FastAPI --> Routers --> Services
    Services --> DB
    Services --> AI
    Services --> Geo
    Routers --> BG --> DB
    Routers --> Uploads
```

## Layer Breakdown
### 1. Frontend Architecture (`frontend/src/`)
- **Entry**: `main.tsx` -> `App.tsx` (React Router v7 with `RequireAuth`, `RequireAdmin`, `RequireGuest`).
- **Layout**: `layouts/AppLayout.tsx` renders a role-filtered sidebar (`adminOnly` items hidden for citizens) and `layouts/AuthLayout.tsx` wraps login/register.
- **State & Networking**: `store/auth.ts` (Zustand auth state hydrated via `GET /api/v1/auth/me`) and `services/api.ts` (Axios with `withCredentials: true`, automatic `FormData` header handling, and 401 logout interceptor).
- **Maps**: `leaflet` + `react-leaflet` in `pages/Map.tsx` and `components/feedback/IndiaLocationPicker.tsx`.

### 2. Backend Architecture (`backend/app/`)
- **Entry**: `main.py` configures CORS, security response headers (`X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`), global exception handler, `/health` DB-aware check, `/uploads` static mount, and `/api/v1` router.
- **Auth & RBAC**: `core/security.py` (bcrypt round 12 with Laravel `$2y$` compatibility + HS256 JWT) and `api/deps.py` (`get_current_user`, `require_admin`, `require_officer_or_admin` where `OFFICER_ROLES = {"admin"}`).
- **Database**: `database/session.py` + `database/base.py` using SQLAlchemy 2.x `Mapped` models in `models/models.py` and `models/aishe.py`.

### 3. Authentication & Request Flow
```mermaid
sequenceDiagram
    participant B as Browser (React)
    participant A as FastAPI (/api/v1/auth)
    participant DB as PostgreSQL 16
    B->>A: POST /api/v1/auth/login (email, password)
    A->>DB: Query User by email, verify bcrypt hash
    A-->>B: Set HttpOnly cookie + return access_token & UserOut
    B->>A: Subsequent API requests (Cookie / Bearer JWT)
    A->>A: decode_access_token() -> get_current_user / require_admin
    A-->>B: Authorized JSON response or 401/403
```

### 4. Background Processing & Caching
- **Default**: FastAPI `BackgroundTasks` executes `run_feedback_analysis_sync` and `run_ai_analytics_sync` (`backend/app/tasks/background.py`) using a fresh `SessionLocal()`.
- **Cache**: `services/cache_service.py` defaults to in-memory TTL cache (Redis optional if `REDIS_URL` is active), tracking analytics job progress via `GET /api/v1/job-progress/{key}`.
- **Optional Celery**: `tasks/celery_app.py` registers tasks only when `celery` is installed.
