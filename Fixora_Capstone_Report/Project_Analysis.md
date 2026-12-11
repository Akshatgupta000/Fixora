# Fixora — Technical Project Analysis (Phase 1)

This document presents a source-verified technical analysis of **Fixora**, conducted prior to drafting the LPU B.Tech CSE Capstone Project Report. Every claim below is grounded in direct inspection of the repository (`backend/`, `frontend/`, `docs/`, `docker-compose.yml`, and `backend/migrations/versions/`).

---

## 1. Actual Project Objectives
- **Unified Issue-to-Impact Civic Workflow:** Bridge the gap between citizen issue reporting, automated AI triage, deterministic prioritization, community-driven resolution projects, and university/industry innovation partnerships.
- **Explainable Prioritization & Matching:** Replace opaque manual triage with deterministic, auditable scoring formulas (`priority-v1.0.0` for 5-factor issue priority; `smart-match-v2.0.0` for 8-dimension partner matching).
- **Resilient Hybrid AI Integration:** Provide AI-assisted feedback analysis (sentiment, urgency, severity, department routing, spam/toxicity) and a hybrid AI Civic Chat that degrades gracefully across cloud LLMs (`GeminiProvider`, `OpenAIProvider`), local NLP (`LocalNLPProvider`), and a zero-dependency rule-based fallback (`MockAIProvider`).
- **Geospatial & Institutional Intelligence:** Support India-bounded OpenStreetMap Nominatim geocoding, interactive Leaflet issue mapping, and an AISHE-backed directory of Indian universities and colleges for civic innovation matching.

## 2. Problem Being Solved
Conventional civic grievance portals end at ticket submission. They suffer from:
1. **Isolated Reporting:** Citizens cannot see duplicate reports, priority rationale, or department routing.
2. **Unstructured Community Collaboration:** Neighbourhood groups, NGOs, and student clubs lack shared workspaces to link reported issues to projects, recruit volunteers, manage tasks, and confirm material resource deliveries.
3. **Manual Partner Discovery:** Routing complex civic challenges (e.g., stormwater drainage, water contamination, smart lighting) to capable university departments, labs, or industry/startup partners is manual and unsystematic.
4. **Unverified Impact:** Distinguishing unverified resource pledges or informal updates from confirmed contributions and measured outcomes is difficult.

## 3. Target Users
- **Citizens (`citizen` role, active):** Residents who report public or private civic issues, attach photos/locations, vote, comment, follow issues, join/create community groups, participate in community projects, volunteer, pledge resources, and query the AI Civic Chat.
- **Platform Administrators (`admin` role, active):** Municipal/platform operators who triage issues, override priority scores with audit trails, verify community groups, trigger AI analytics reports, manage problem clusters, publish innovation challenges, run 8-dimension Smart Matching, onboard AISHE institutions, and verify project impact assessments.
- **Planned Phase 2+ Roles (`UserRole` enum in `backend/app/models/enums.py`, currently inactive):** `government_officer`, `university_admin`, `faculty`, `student`, and `industry_partner`. Currently `OFFICER_ROLES = {"admin"}` in `backend/app/api/deps.py`.

## 4. Existing System Limitations
- Traditional municipal portals (e.g., basic web forms or email/helpline ticketing) offer no automated sentiment/urgency triage, no duplicate/cluster detection, no community project/volunteer coordination, and no structured linkage to academic/industry R&D ecosystems.

## 5. Proposed Solution
Fixora is a full-stack web platform built with **FastAPI**, **SQLAlchemy 2.0**, **PostgreSQL / SQLite**, **React 19**, **TypeScript**, and **Tailwind CSS v4**. It unifies:
1. **Civic Feedback & AI Triage** (public/private issues, 10-char tracking codes, image uploads, background AI analysis, 5-factor priority scoring, 9-state status lifecycle).
2. **Community Collaboration (`Issue-to-Impact`)** (groups with 5 group roles, admin group verification, projects, task boards, volunteer applications, resource pledges/confirmations/deliveries).
3. **Civic Innovation & AISHE Ecosystem** (text-cosine issue clustering, innovation challenges, 8-dimension Smart Matching, Investment Readiness Levels `IRL_0`–`IRL_9`, pilots, deployments, impact verification).

## 6. Complete Feature List & Implementation Status

| Module | Status | Evidence |
|---|---|---|
| Core Auth & RBAC (`citizen`, `admin`) | **Fully Implemented** | `backend/app/api/v1/auth.py`, `backend/app/api/deps.py`, `frontend/src/App.tsx` |
| Feedback CRUD, Image Upload, Lifecycle, Reopen | **Fully Implemented** | `backend/app/api/v1/feedback.py`, `storage_service.py`, `frontend/src/pages/Feedback/` |
| Community Votes, Nested Comments, Follows | **Fully Implemented** | `votes.py`, `comments.py`, `community_profile.py` |
| Community Groups & Admin Verification | **Fully Implemented** | `groups.py`, `frontend/src/pages/Groups/`, `AdminGroupVerifications.tsx` |
| Community Projects, Volunteers, Tasks, Resources | **Fully Implemented** | `community_projects.py`, `frontend/src/pages/CommunityProjects/`, `Volunteer.tsx` |
| AI Feedback Analysis & 5-Factor Priority | **Fully Implemented** | `ai_service.py`, `priority_service.py`, `integrations/ai/*` |
| Hybrid AI Civic Chat & Streaming | **Fully Implemented** | `chat.py`, `chat_service.py`, `faq_service.py`, `doc_rag_service.py`, `ai_data_tools.py`, `ai_response_cache.py` |
| Interactive Map & India Geocoding | **Fully Implemented** | `map.py`, `geocoding_service.py`, `frontend/src/pages/Map.tsx` |
| Citizen & Admin Dashboards / AI Analytics | **Fully Implemented** | `analytics.py`, `Dashboard.tsx`, `CommunityAnalytics.tsx`, `Analytics.tsx` |
| Problem Clustering, Challenges, Smart Matching v2, AISHE, IRL Projects | **Fully Implemented** | `clusters.py`, `challenges.py`, `matching.py`, `aishe.py`, `organizations.py`, `projects.py` |
| `InstitutionAutocomplete` Component | **Partially Implemented** | Backend `/api/v1/institutions/search` works; `InstitutionAutocomplete.tsx` is unused and omits `/api/v1` |
| Dedicated Officer / University / Industry Logins | **Not Implemented** | Defined in `UserRole` enum only; deferred to Phase 2+ |
| Distributed Celery + Redis Workers | **Backend Implemented (Optional)** | `celery_app.py` exists under `[workers]` extra; FastAPI `BackgroundTasks` is default |

## 7. Frontend Architecture
- **Framework:** React `^19.0.0`, TypeScript `^5.7.2`, Vite `^6.1.0`, Tailwind CSS `^4.0.6`.
- **Routing & Guards:** `react-router-dom` `^7.1.5` in `frontend/src/App.tsx` with lazy-loaded pages and `RequireAuth`, `RequireAdmin`, `RequireGuest` route guards.
- **State & HTTP:** `zustand` `^5.0.3` (`frontend/src/store/auth.ts`) + `axios` `^1.7.9` (`frontend/src/services/api.ts`) featuring Bearer token injection, `withCredentials: true`, a 15-second in-memory GET cache, and in-flight GET request deduplication.
- **Maps & UI:** `leaflet` `^1.9.4` + `react-leaflet` `^5.0.0`, `lucide-react`, `sonner`, `react-markdown` + `remark-gfm`.

## 8. Backend Architecture
- **Framework:** FastAPI `>=0.115.0` running on Uvicorn `>=0.32.0` (`backend/app/main.py`).
- **Routers:** 18 versioned routers aggregated under `/api/v1` (`backend/app/api/v1/router.py`), plus `/health` (DB-aware) and static `/uploads`.
- **Middleware & Error Handling:** `GZipMiddleware` (min size 500 bytes), `CORSMiddleware`, HTTP security/timing middleware (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection: 1; mode=block`), and a global `Exception` handler returning HTTP 500 JSON.
- **Services:** Modular service layer in `backend/app/services/` encapsulating AI, priority, clustering, matching, chat, RAG, caching, geocoding, storage, lifecycle, and audit logging.

## 9. Database Architecture
- **ORM & Migrations:** SQLAlchemy `>=2.0.35` with **57 ORM models** across `models.py` (39), `community.py` (13), `aishe.py` (4), and `institution.py` (1), managed via **12 Alembic migrations** in `backend/migrations/versions/`.
- **Engines:** PostgreSQL (`psycopg >=3.2.0`, including Supabase with RLS migration `c3d4e5f6a7b8`) and SQLite for local development/testing.

## 10. API Communication Flow
- Frontend sends requests via Axios (`api.ts`) to `/api/v1/*` (proxied by Vite on port `5174` to `http://localhost:8000` in dev, or Nginx/Vercel in production).
- FastAPI validates payloads using Pydantic v2 schemas (`backend/app/schemas/`), resolves auth via `deps.py`, executes service/ORM logic, and returns typed JSON (or chunked SSE stream for `/chat/conversations/{id}/messages/stream`).

## 11. Authentication Workflow
- Password hashing uses `bcrypt` (12 salt rounds, `$2y$` normalization for legacy hashes) in `backend/app/core/security.py`.
- `/api/v1/auth/login` and `/register` issue an HS256 JWT (`python-jose`, 24-hour default expiry) both in JSON (`access_token`) and as an `HttpOnly`, `SameSite=Lax` cookie (`fixora_access_token`).
- `get_optional_user()` checks the `Authorization: Bearer` header first, then falls back to `fixora_access_token` cookie, and verifies `user.is_active`.

## 12. AI Integration & Processing Workflow
- **Feedback Analysis:** `BackgroundTasks` invokes `run_feedback_analysis_sync`, calling `get_ai_provider()` (`gemini-3.8-flash`, `gpt-4o`, `LocalNLPProvider`, or `MockAIProvider` fallback) to populate `AIAnalysis` and recompute `PriorityAssessment`.
- **Priority Scoring (`priority_service.py`):** `Severity (30%) + Population (25%) + Urgency (20%) + Public Safety (15%) + Recurrence (10%)` -> `0–100` score mapped to `critical` (>=80), `high` (>=60), `medium` (>=40), `low` (<40).
- **Similarity & Clustering:** `difflib.SequenceMatcher` + bag-of-words cosine similarity (`text_cosine_similarity`) with domain/location boosts (no external vector DB).
- **AI Civic Chat (`chat_service.py`):** Multi-stage pipeline: `AIResponseCache` (exact + TF-IDF cache) -> `FAQService` -> Context assembly (`Feedback` + `AISHE` SQL stats + `AIDataTools` read-only allowlisted SQL + `DocRAGService` TF-IDF over `README.md`/`docs/*.md` + `TokenOptimizationService` 6,000-token cap) -> AI Provider generation.
- **Smart Matching v2 (`smart_matching_service.py`):** 8-dimension weighted score (`Domain 25%`, `Capability 20%`, `Geographic Proximity 15%`, `Resource Readiness 15%`, `Support Fit 10%`, `Track Record 5%`, `Capacity Fit 5%`, `Credibility 5%`).

## 13. Third-Party Services & APIs
- **Google Gemini API (`google-genai`)** & **OpenAI API (`openai`)** — configurable LLM providers.
- **OpenStreetMap Nominatim (`nominatim.openstreetmap.org`)** — India-bounded (`countrycodes=in`) forward and reverse geocoding via `httpx` with TTL caching.
- **Leaflet / OpenStreetMap Tiles** — interactive map rendering in the browser.
- **AISHE Dataset** — Indian higher education directory (`https://dashboard.aishe.gov.in/hedirectory/#/hedirectory`) imported via `backend/app/scripts/import_aishe.py`.

## 14. Deployment Architecture
- **Docker Compose (`docker-compose.yml`):** 3 services — `postgres` (`postgres:16-alpine`), `backend` (`python:3.12-slim` running `alembic upgrade head && uvicorn`), and `frontend` (`node:22-alpine` build -> `nginx` serving `dist/` on port `5173`).
- **Cloud Targets:** `frontend/vercel.json` (rewriting `/api/:path*` to Render backend) and Supabase PostgreSQL with RLS.

## 15. Security Mechanisms
- `bcrypt` 12-round password hashing; HS256 JWT in `HttpOnly` cookie + Bearer header.
- IP-based in-memory rate limiting on `/auth/login` and `/auth/register` (20 attempts / 60s).
- `Settings.validate_production_security()` prevents non-local startup with `AUTH_DISABLED=True` or weak `SECRET_KEY` (< 32 chars).
- `storage_service.py` enforces 5 MB upload cap and magic-byte inspection (`JPEG`, `PNG`, `WEBP`).
- Security headers (`X-Content-Type-Options`, `X-Frame-Options`, `X-XSS-Protection`).
- `AIDataTools` enforces read-only allowlisted SQL queries respecting user RBAC.

## 16. Error Handling & Validation
- Pydantic v2 request/response validation (`422 Unprocessable Entity` on invalid schemas).
- Global FastAPI exception handler logging stack traces and returning sanitized `500 Internal server error`.
- Database-aware `/health` endpoint returning `503` if `SELECT 1` fails.
- Frontend Axios interceptor handling `401` / network errors and Sonner toast feedback.

## 17. Testing Possibilities & Actual Testing Evidence
- **Backend Test Suite:** 24 test files (`92` `def test_*` functions) in `backend/tests/` using `pytest` and isolated in-memory SQLite (`AI_PROVIDER=mock`).
- **Frontend Test Suite:** `frontend/src/test/App.test.tsx` using Vitest + React Testing Library.
- **Current Session Observation:** Neither `pytest` nor `vitest` could be executed in the current Linux container because `.venv/bin/pytest` and `frontend/node_modules` are not installed in this environment. Prior documented runs (`docs/11_TESTING_AND_KNOWN_ISSUES.md`) recorded 57 passed, 1 pre-existing failure (`test_api.py:130` on citizen self-deletion returning `200` vs expected `403`), and `npm run build` passing (`0` TS errors, `1992` modules). All test cases in Chapter 7 will distinguish between prior documented results and unexecuted/pending validation in the current environment.

