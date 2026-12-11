# Fixora — Complete Technical & Architectural Explanation

This document provides an in-depth technical explanation of the **Fixora** repository based strictly on the implemented source code in `backend/` and `frontend/`.

---

## 1. Introduction

Fixora is a full-stack civic feedback, community collaboration, and civic innovation platform built with **FastAPI**, **SQLAlchemy 2.0**, **PostgreSQL** (with SQLite support for local development), **React 19**, **TypeScript 5.7**, **Vite 6.1**, and **Tailwind CSS v4**.

Unlike traditional complaint portals that terminate at ticket logging, Fixora connects:
1. Citizen issue reporting, geolocation, and AI-assisted triage.
2. Community groups, volunteer recruitment, task tracking, and resource pledges/confirmations.
3. The **Fixora Civic Innovation** administrative intelligence suite (problem clustering, innovation challenges, 8-dimension smart matching against AISHE-registered universities and industry partners, and IRL-based project impact tracking).

---

## 2. Problem Statement

Civic issue management and local problem solving commonly fail in four areas:
- **Isolated Ticket Reporting:** Citizens cannot easily see duplicate reports, how urgency/severity is scored, or which department was assigned.
- **Fragmented Community Action:** Local clubs, NGOs, student groups, and resident associations lack a unified workspace to link civic issues to collaborative projects, volunteers, and material resources.
- **Opaque Prioritization:** Officials need explainable priority scoring rather than black-box rankings, along with an audit trail when human overrides occur.
- **Disconnected Academic & Industry Capacity:** Public agencies lack structured discovery to match recurring civic challenges with verified university departments, laboratories, and industry capabilities.

---

## 3. Project Objectives

- Provide a unified account model (`citizen` and `admin`) with role-scoped access to civic reporting, community collaboration, and administrative intelligence.
- Deliver asynchronous AI triage with deterministic fallback so feedback submission never blocks on external LLM availability.
- Enforce explainable, auditable priority scoring (`priority-v1.0.0`) and partner matching (`smart-match-v2.0.0`).
- Support an end-to-end **Issue-to-Impact** workflow from initial report to verified project outcome.

---

## 4. Target Users

| Role | Current Implementation Status | Capabilities |
|---|---|---|
| **Citizen (`citizen`)** | Active | Submit public/private feedback, vote, comment, follow issues, create/join groups, launch/manage community projects, apply as volunteers, pledge resources, use Map & AI Chat, view personal/community analytics. |
| **Administrator (`admin`)** | Active (`OFFICER_ROLES = {"admin"}`) | All citizen capabilities plus issue status/priority overrides, AI analytics generation, user status/role management, group verification, issue clustering, innovation challenges, smart matching, AISHE partner onboarding, and audit log inspection. |
| **Future Roles** (`government_officer`, `university_admin`, `faculty`, `student`, `industry_partner`) | Deferred in `backend/app/models/enums.py` | Defined in `UserRole` enum for Phase 2+ but not yet activated in `ACTIVE_USER_ROLES` or `backend/app/api/deps.py`. |

---

## 5. Overall Solution

Fixora bridges civic reporting and community execution in a single relational schema:
- **Issue Reporting & Triage:** `Feedback` records receive a 10-character `tracking_code`, optional coordinates/address, and optional image attachment. A background task populates `AIAnalysis` and `PriorityAssessment`.
- **Community Execution:** `Group` and `Project` records allow citizens to link one or more `Feedback` items (`ProjectIssueLink`), recruit `ProjectMember`s via `VolunteerApplication`, track `ProjectTask`s, and manage `ResourceRequirement` / `ResourceContribution` pledges.
- **Administrative Intelligence:** Admins group related issues into `ProblemCluster`s, create `InnovationChallenge`s, run `SmartMatchRecommendation`s against `Organization` and `AISHEUniversity` / `AISHECollege` directories, and verify `ImpactAssessment`s.

---

## 6. Complete Feature Explanation

- **Core Feedback (`/feedback`, `/feedback/:id`):** Full CRUD (delete is admin-only), public/private visibility isolation, search/filter/sort, image uploads (`save_feedback_image`), status transitions (`FeedbackStatus`), citizen reopening, and similar issue discovery.
- **Community Groups (`/groups`, `/groups/:id`):** Public and private groups across 9 categories (`GroupCategory`), slug generation, join requests, 5 group roles (`owner`, `admin`, `project_lead`, `coordinator`, `member`), and admin verification (`GroupVerificationRequest`).
- **Community Projects (`/community-projects`, `/community-projects/:id`):** Standalone or group-owned projects with tasks, progress updates (before/after images), threaded project comments with flagging, volunteer applications, resource pledges/confirmations, inter-group collaboration invites, and impact reports.
- **Volunteer Hub (`/volunteer`):** Aggregates open volunteer opportunities and community hub context from `/api/v1/community/home`.
- **Interactive Map (`/map`):** Leaflet map displaying geolocated feedback markers (`GET /api/v1/map/feedback`) with Nominatim India search and reverse geocoding.
- **AI Civic Chat (`/chat` & `FixoraAIDrawer`):** Multi-turn persistent conversations (`Conversation`, `Message`) with both standard and streaming endpoints.
- **Admin Suite (`/analytics`, `/clusters`, `/challenges`, `/matching`, `/universities`, `/projects`, `/admin/users`, `/admin/group-verifications`):** Role-guarded React routes backed by admin-only FastAPI dependencies.

---

## 7. Citizen Workflow

1. **Register / Login:** `POST /api/v1/auth/register` or `/login` issues an HS256 JWT (stored in `localStorage` and `fixora_access_token` HttpOnly cookie).
2. **Submit Feedback:** Citizens use `ReportProblemForm` (`POST /api/v1/feedback` multipart/form-data) with title, body, type, optional location (`IndiaLocationPicker`), and optional image (`ImageAttachmentField`).
3. **Track & Engage:** Citizens view public issues and their own private issues, upvote/downvote, post nested comments, follow issues, and reopen resolved/rejected issues if needed (`POST /api/v1/feedback/{id}/reopen`).
4. **Collaborate:** Citizens create or join groups, launch community projects, link civic issues, apply to volunteer, and pledge resources.

---

## 8. Government Officer Workflow

In the current codebase (`backend/app/api/deps.py`), `OFFICER_ROLES = {"admin"}` and `UserRole.GOVERNMENT_OFFICER` is marked as a deferred Phase 2+ role. Consequently, all officer triage, department assignment, status transition (`POST /api/v1/feedback/status`), and priority override (`POST /api/v1/feedback/{id}/priority/override`) workflows are executed by `admin` users through the `require_officer_or_admin` dependency.

---

## 9. Admin Workflow

1. **Triage & Overrides:** Update feedback status with mandatory audit comment (`FeedbackStatus` + `Notification`), or override calculated priority (`PriorityDecision` + `AuditEvent`).
2. **User & Group Governance:** Activate/deactivate users, change roles (`/admin/users`), and approve/reject group verification requests (`/admin/group-verifications`).
3. **AI Analytics:** Trigger background AI analytics (`POST /api/v1/analytics/generate-ai`) and poll `/api/v1/job-progress/{key}`.
4. **Fixora Civic Innovation Operations:** Run auto-clustering (`/clusters`), publish challenges (`/challenges`), execute 8-dimension smart matching (`/matching`), onboard AISHE institutions as verified partners (`/universities`), and advance project IRLs / verify impact (`/projects`).

---

## 10. Feedback Lifecycle

1. **Creation (`POST /api/v1/feedback`):** Validates `FeedbackCreate` schema, generates a 10-char `tracking_code`, saves optional image, inserts `Feedback` (default status `under_review`), computes initial `PriorityAssessment`, and schedules `run_feedback_analysis_sync` via `BackgroundTasks`.
2. **AI Enrichment:** Background task runs `analyze_feedback_item()`, persists `AIAnalysis`, populates unset `Feedback` fields (preserving any human-entered values), and recomputes `PriorityAssessment`.
3. **Community Engagement:** Citizens vote (`FeedbackVote`), comment (`FeedbackComment`), follow (`FeedbackFollow`), and link to projects (`ProjectIssueLink`).
4. **Administrative Resolution:** Admins transition status (`submitted`, `under_review`, `verified`, `assigned`, `in_progress`, `resolved`, `implemented`, `rejected`, `reopened`), appending `FeedbackStatus` history and notifying the author and followers.

---

## 11. Community Participation

- **Voting (`backend/app/api/v1/votes.py`):** Toggleable `upvote` / `downvote` per `(feedback_id, user_id)`.
- **Threaded Comments (`backend/app/api/v1/comments.py`):** Self-referential `FeedbackComment.parent_id` supports nested replies; admins/authors can edit/delete, and admins can pin official responses (`is_pinned`).
- **Groups & Projects (`groups.py`, `community_projects.py`):** Group-scoped RBAC checks (`owner`, `admin`, `project_lead`, `coordinator`, `member`) govern who can edit projects, accept volunteers, confirm resource contributions (`pledged` → `confirmed` → `delivered`), and publish impact reports.

---

## 12. AI Analysis Pipeline

Defined across `backend/app/integrations/ai/` and `backend/app/services/ai_service.py`:
- **Provider Factory (`get_ai_provider()`):** Reads `AI_PROVIDER` (`gemini`, `openai`, `local`/`local_nlp`/`dl`, or `mock`).
- **GeminiProvider:** Uses `google-genai` (`GEMINI_MODEL`, default `gemini-3.8-flash`) with thread-safe client reuse, 1 retry on transient HTTP errors (`429`, `502`, `503`, `504`, timeout), and JSON mode.
- **OpenAIProvider:** Uses `openai` (`OPENAI_MODEL`, default `gpt-4o`) with `response_format={"type": "json_object"}`.
- **LocalNLPProvider:** Uses `CivicComplaintClassifier` (TF-IDF word+char n-grams + LogisticRegression/MLP artifacts in `backend/app/ml/artifacts/`) and `LocalIntentClassifier` (`sentence-transformers/all-MiniLM-L6-v2` if installed, or deterministic 256-dim CRC32 n-gram hash embedder).
- **MockAIProvider:** Deterministic keyword-matching fallback for sentiment, urgency, department, spam, and toxicity. Automatically invoked whenever an API key is missing or an external provider fails.

---

## 13. Priority Scoring Logic

Implemented in `backend/app/services/priority_service.py` (`algorithm_version = "priority-v1.0.0"`). It computes a deterministic weighted score from 0 to 100:

$$\text{PriorityScore} = 0.30 \cdot S + 0.25 \cdot P + 0.20 \cdot U + 0.15 \cdot H + 0.10 \cdot R$$

- **Severity ($S$, 30%):** `critical=100`, `high=75`, `medium=50`, `low=25`.
- **Estimated Affected Population ($P$, 25%):** `0→10`, `1–25→20`, `26–100→40`, `101–500→65`, `501–1500→80`, `1501–5000→90`, `>5000→100`.
- **Urgency ($U$, 20%):** `critical=100`, `high=75`, `medium=50`, `low=25`.
- **Public Safety Hazard ($H$, 15%):** `True=100`, `False=20`.
- **Recurrence ($R$, 10%):** `continuous=100`, `recurring_daily=85`, `recurring_weekly=70`, `recurring_seasonal=50`, `once=20`.

**Recommended Priority Thresholds:** `>=80` → `critical`, `>=60` → `high`, `>=40` → `medium`, `<40` → `low`.
Admins can override via `override_priority()`, which creates a `PriorityDecision` record and an `AuditEvent`.

---

## 14. Duplicate Detection Logic

`find_similar_feedback()` in `backend/app/services/ai_service.py` does **not** use vector embeddings. Instead, it:
1. Queries the 60 most recent public `Feedback` items (excluding the target).
2. Computes `SequenceMatcher` ratio on the first 300 characters of `title + body`.
3. Computes bag-of-words cosine similarity (`text_cosine_similarity()` in `clustering_service.py`) after stopword removal.
4. Takes `max(seq_ratio, cos_ratio)` and adds `+0.10` for matching `domain` and `+0.10` for matching `location` (capped at `1.0`).
5. Returns up to `limit` items with `score >= 0.35` and human-readable `reasons`.

---

## 15. Geographic Mapping

- **Frontend (`frontend/src/pages/Map.tsx`, `IndiaLocationPicker.tsx`):** Uses `leaflet` and `react-leaflet` v5 to render issue markers, popups, and location pickers.
- **Backend (`backend/app/api/v1/map.py`, `geocoding_service.py`):**
  - `GET /api/v1/map/feedback` returns geolocated issues scoped by user role (admins see all; citizens see public + own).
  - `GET /api/v1/map/geocode` and `/reverse-geocode` query OpenStreetMap Nominatim (`countrycodes=in`) with `CacheService` caching and coordinate fallback when offline.

---

## 16. Dashboard Architecture

- **Citizen Dashboard (`/dashboard`, `Dashboard.tsx`):** Fetches `/api/v1/dashboard/summary` and `/api/v1/community/home`. Displays personal/community metrics (`CivicMetrics`), recent feedback stream (`FeedbackScrollPanel`), `CivicCopilot`, and `CommunityHubSections` (groups, projects, volunteer opportunities).
- **Community Analytics (`/community-analytics`, `CommunityAnalytics.tsx`):** Displays database-computed response rates, category distributions, AI sentiment coverage, and timeframe filtering (`All Time`, `30 Days`, `7 Days`).

---

## 17. Analytics Architecture

Admin AI Analytics (`GET /api/v1/analytics`, `POST /api/v1/analytics/generate-ai`) in `backend/app/api/v1/analytics.py` and `ai_service.py`:
1. Aggregates real database counts (sentiment, urgency, department distribution, topics).
2. Dispatches `run_ai_analytics_sync` in `BackgroundTasks`, updating `ai_analytics_status` in `CacheService` (180s processing TTL, 120s stale threshold).
3. Frontend (`Analytics.tsx`) polls `GET /api/v1/job-progress/ai_analytics_status`.
4. Results (`prioritized_topics` and `ai_recommendations`) are cached under `ai_analytics_data` (3600s TTL) and invalidated when feedback changes (`invalidate_analytics_cache()`).

---

## 18. AI Civic Chat

`ChatService` (`backend/app/services/chat_service.py`) implements a multi-stage hybrid pipeline:
1. **Response Cache (`AIResponseCache`):** Thread-safe bounded in-memory cache (500 entries) with Layer A exact normalized match and Layer B TF-IDF bigram cosine similarity (`>= 0.80`), bypassed for real-time keywords (`latest`, `real-time`, `right now`).
2. **FAQ Matcher (`FAQService`):** Matches common platform questions against `FAQ_ENTRIES` using TF-IDF / token similarity.
3. **Live DB Context & Allowlisted Tools:** Extracts keywords from the user query, runs RBAC-scoped SQL queries on `Feedback` (public + own for citizens; all for admins), caches AISHE summary counts (60s TTL), and invokes `AIDataTools` for structured read-only queries (blocking SQL injection patterns).
4. **Documentation RAG (`DocRAGService`):** In-memory TF-IDF cosine-similarity retriever over `README.md` and `docs/*.md` (excluding `*AUDIT*`, `*REPORT*`, `*PROGRESS*`, `*VERIFICATION*`).
5. **Token Optimization (`TokenOptimizationService`):** Enforces a 6,000-token history budget, keeping the 5 most recent messages and compressing messages older than 7 days into a system summary.
6. **Provider Execution:** Calls `AIProvider.chat()` or `stream_chat()` and persists `Message` + `token_usage`.

---

## 19. Authentication and Security

- **JWT & Cookies:** HS256 JWTs (`ACCESS_TOKEN_EXPIRE_MINUTES=1440`) returned in JSON and set as `fixora_access_token` (`HttpOnly`, `SameSite=Lax`, `Secure` in production).
- **Password Hashing:** `bcrypt` (12 rounds).
- **RBAC:** `get_optional_user`, `get_current_user`, `require_admin`, `require_officer_or_admin`, and `require_roles` in `backend/app/api/deps.py`.
- **Rate Limiting:** 20 requests / 60s per IP on `/auth/login` and `/auth/register`.
- **Production Validator:** `Settings.validate_production_security()` rejects `AUTH_DISABLED=True` or weak `SECRET_KEY` (<32 chars) outside `local`/`dev`/`test`.
- **Security Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection: 1; mode=block`.

---

## 20. Database Schema

57 SQLAlchemy 2.0 models across 4 files:
- `backend/app/models/models.py` (39 models): `User`, `Feedback`, `Category`, `FeedbackCategory`, `AIAnalysis`, `AIModelMetrics`, `FeedbackStatus`, `FeedbackComment`, `FeedbackVote`, `Departament`, `Conversation`, `Message`, `Changelog`, `PriorityAssessment`, `PriorityDecision`, `ProblemCluster`, `ClusterMember`, `Organization`, `UniversityDepartment`, `FacultyProfile`, `Laboratory`, `IndustryCapability`, `InnovationChallenge`, `UniversityRecommendation`, `IndustryRecommendation`, `SmartMatchRecommendation`, `Team`, `TeamMember`, `Proposal`, `ProposalReview`, `Project`, `ProjectMilestone`, `IRLTransition`, `Collaboration`, `Pilot`, `Deployment`, `ImpactAssessment`, `Notification`, `AuditEvent`.
- `backend/app/models/community.py` (13 models): `Group`, `GroupMembership`, `GroupVerificationRequest`, `FeedbackFollow`, `ProjectIssueLink`, `ProjectMember`, `VolunteerApplication`, `ProjectTask`, `ProjectUpdate`, `ResourceRequirement`, `ResourceContribution`, `GroupProjectCollaboration`, `ProjectComment`.
- `backend/app/models/aishe.py` (4 models): `AISHEUniversity`, `AISHECollege`, `DataImportBatch`, `DataQualityIssue`.
- `backend/app/models/institution.py` (1 model): `Institution`.

---

## 21. API Architecture

18 FastAPI routers mounted under `/api/v1` in `backend/app/api/v1/router.py`, plus `/health` (DB `SELECT 1` check) and `/uploads` static mount in `backend/app/main.py`. Every router uses Pydantic v2 schemas for request validation and response serialization.

---

## 22. Frontend Architecture

- **Routing:** React Router v7 (`App.tsx`) with lazy-loaded pages, `RequireGuest`, `RequireAuth`, and `RequireAdmin` guards.
- **HTTP Client (`frontend/src/services/api.ts`):** Axios instance with `withCredentials: true`, Bearer token interceptor, 15s in-memory GET cache (max 120 entries, invalidated on any non-GET response), in-flight GET deduplication, and 401 redirect handling.
- **State:** Zustand `useAuthStore` (`frontend/src/store/auth.ts`) persists `fixora_access_token` in `localStorage`.

---

## 23. Backend Architecture

Modular FastAPI layout separating HTTP routes (`api/v1/`), dependency injection (`api/deps.py`), business services (`services/`), AI integrations (`integrations/ai/`), ORM models (`models/`), and Pydantic schemas (`schemas/`).

---

## 24. Extended Fixora Civic Innovation Ecosystem

All Fixora Civic Innovation modules have operational backend APIs, database tables, and admin-gated React pages:
- **Clustering (`/clusters`, `clustering_service.py`):** Auto-clusters unclustered feedback by domain + token cosine similarity (`>=0.25`), calculates deduplicated population (`Max(P) + 0.7 * Sum(Others)`), and supports cluster splitting.
- **Challenges, Teams & Proposals (`/challenges`):** Create innovation challenges, form teams, submit proposals, and review proposals.
- **Smart Matching (`/matching`, `smart_matching_service.py`):** 8-dimension weighted scoring (`DOMAIN_MATCH 25%`, `CAPABILITY_MATCH 20%`, `GEOGRAPHIC_PROXIMITY 15%`, `RESOURCE_READINESS 15%`, `SUPPORT_FIT 10%`, `TRACK_RECORD 5%`, `CAPACITY_FIT 5%`, `CREDIBILITY 5%`) with admin review and collaboration initiation.
- **AISHE & Organizations (`/universities`, `aishe.py`, `organizations.py`):** Query imported AISHE universities/colleges, onboard them as partner `Organization`s, manage departments/faculty/labs/industry capabilities, and import capabilities via CSV.
- **IRL Projects, Pilots & Impact (`/projects`):** Track `IRL_0`–`IRL_9` transitions, milestones, pilots, deployments, and verified 5-factor `ImpactAssessment`s.

---

## 25. Background Processing

FastAPI `BackgroundTasks` executes `run_feedback_analysis_sync` and `run_ai_analytics_sync` in-process using fresh `SessionLocal()` sessions (`backend/app/tasks/background.py`). Optional Celery task wrappers (`celery_app.py`) exist for deployments installing the `[workers]` extra.

---

## 26. Caching

Three caching layers exist:
1. **`CacheService` (`cache_service.py`):** In-memory TTL dictionary with automatic Redis upgrade if `REDIS_URL` is reachable. Used for AI analytics cache/status and Nominatim geocoding.
2. **`AIResponseCache` (`ai_response_cache.py`):** Process-local bounded (500 entries) exact + TF-IDF semantic cache for chat responses.
3. **Frontend Axios GET Cache (`api.ts`):** 15-second in-memory cache (120 entries) with in-flight deduplication.

---

## 27. Deployment Architecture

- **Docker Compose:** `postgres:16-alpine` + `backend` (`python:3.12-slim` on port `8001:8000`) + `frontend` (Node 22 build → `nginx:alpine` on port `5173:80` with `/api/` and `/uploads/` reverse proxy).
- **Cloud Targets:** `frontend/vercel.json` configures SPA rewrites to `https://fixora-backend-17ff.onrender.com/api/:path*`. Supabase PostgreSQL is supported via `DATABASE_URL` and Alembic RLS migration.

---

## 28. Testing and Reliability

- **Backend:** 24 `pytest` files under `backend/tests/` using `TestClient` and isolated test databases.
- **Frontend:** Vitest + `@testing-library/react` setup in `frontend/src/test/App.test.tsx`.
- **Reliability:** Graceful fallback to `MockAIProvider` on missing keys or LLM timeouts, coordinate fallback in geocoding, and DB-aware `/health` endpoint.

---

## 29. Current Implementation Limitations

- `government_officer`, `university_admin`, `faculty`, `student`, and `industry_partner` roles are deferred (`OFFICER_ROLES = {"admin"}`).
- `InstitutionAutocomplete.tsx` is unused and omits the `/api/v1` prefix.
- Local disk image uploads (`uploads/`) are not backed by cloud object storage.
- Auth rate limiting and `AIResponseCache` are process-local (not shared across multiple workers).
- A legacy nested `Fixora/` directory exists inside the repo root alongside the active `backend/` and `frontend/` directories.

---

## 30. Future Development Roadmap

- Enable Phase 2+ role-specific portals (`government_officer`, `university_admin`, `industry_partner`).
- Replace local disk uploads with S3/Supabase Storage.
- Enable Celery + Redis workers in production Docker/cloud deployments.
- Wire `InstitutionAutocomplete.tsx` into organization onboarding.

---

## 31. Complete End-to-End Workflow

1. Citizen submits an issue via `ReportProblemForm` → `POST /api/v1/feedback` → persisted with `tracking_code` and `PriorityAssessment` → `BackgroundTasks` runs `analyze_feedback_item()` → `AIAnalysis` persisted.
2. Community members upvote, comment, follow, or link the issue to a `Project` in `/community-projects`, recruiting volunteers and confirming resource pledges.
3. Admins review issues, cluster related problems (`/clusters`), publish `InnovationChallenge`s, run 8-dimension smart matching (`/matching`) against AISHE-backed partners (`/universities`), and verify `ImpactAssessment`s (`/projects`).

---

## 32. Key Technical Decisions and Trade-offs

- **Deterministic Formulas + Audit Trails over Black-Box ML:** Priority (`priority-v1.0.0`) and Smart Matching (`smart-match-v2.0.0`) use transparent weighted math so officials can inspect factor breakdowns and override decisions with `AuditEvent` logging.
- **TF-IDF + SQL Tools over External Vector DBs:** `DocRAGService`, `FAQService`, and `AIResponseCache` run in-memory with `scikit-learn` (or pure-Python fallbacks) and allowlisted SQL queries, eliminating vector DB infrastructure overhead.
- **Dual Cookie + Bearer Auth:** Supports both browser HttpOnly cookies and explicit `Authorization: Bearer` headers for API clients.

