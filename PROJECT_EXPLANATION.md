# Fixora — Complete Project Explanation & Architecture Guide

> **Tagline:** AI-powered civic feedback and engagement platform.  
> **Core Concept:** *"Citizens report issues, government responds, AI bridges the gap."*

---

## 1. Introduction

**Fixora** is a full-stack **civic technology (CivicTech)** web application designed to organize, analyze, and improve communication between citizens and government authorities.

At its core, Fixora provides a centralized digital space where citizens can report public issues (such as broken streetlights, potholes, or water supply disruptions), share improvement suggestions, ask questions, and recognize positive public initiatives. Instead of leaving these submissions as unstructured text in separate inboxes, Fixora pairs citizen reporting with **community participation** (voting and threaded discussions), **geographic mapping**, **automated AI-assisted triage** (sentiment, urgency, spam/toxicity screening, and department routing), and **administrative analytics**.

In addition to its core feedback platform, the backend includes an extended **civic intelligence and innovation ecosystem** (referred to in the codebase as the *JanSamadhan* module) that supports explainable priority scoring, automatic issue clustering, and matching civic challenges with universities and industry partners—though parts of this extended workflow are currently exposed primarily through the backend API rather than fully wired into the frontend router.

This document explains Fixora from both a **product perspective** (why it exists, who it serves, and what problems it solves) and a **technical perspective** (how the frontend, backend, database, AI layer, and deployment setup are built).

---

## 2. The Problem Fixora Solves

Public institutions often struggle to collect, organize, and act on citizen feedback effectively. While not every municipality or government agency experiences all of these issues in the same way, traditional civic complaint and feedback systems commonly face several structural challenges:

### Fragmented Communication
Citizens frequently have to navigate multiple disconnected channels—phone hotlines, paper forms, email addresses, social media pages, or department-specific portals—depending on whether an issue involves roads, sanitation, parks, or utilities. This fragmentation discourages participation and splits related reports across silos.

### Lack of Transparency
In many traditional systems, once a citizen submits a complaint, they receive little or no visibility into what happens next. They may not know whether the report was received, which department is responsible, whether work is in progress, or why a request was closed.

### Difficulty Prioritizing Public Issues
Authorities can receive high volumes of feedback without a consistent, structured way to distinguish urgent public-safety hazards from routine suggestions, or to identify issues affecting large numbers of residents.

### Limited Citizen Participation
Conventional ticketing portals are often one-way submission forms. Residents cannot easily see what neighbors have already reported, upvote urgent local problems, or contribute helpful context and solutions in a shared discussion.

### Poor Understanding of Public Sentiment
Without structured analysis, decision-makers can easily miss shifts in public sentiment—whether residents are increasingly frustrated with a recurring service failure, concerned about safety, or appreciative of a recent improvement.

### Difficulty Identifying Responsible Departments
Free-text citizen reports rarely arrive pre-labeled with the right municipal department. Manual reading, categorization, and forwarding create bottlenecks and slow down initial triage.

### Lack of Centralized Civic Insights
Even when feedback, location details, and resolution records exist, they often remain disconnected across spreadsheets or legacy databases—making it difficult to spot geographic hotspots, recurring trends, or departmental workloads.

**Impact on Citizens and Authorities:**  
For citizens, these challenges lead to frustration, duplicate reporting, and distrust in responsiveness. For government authorities, they result in manual triage overhead, missed urgent hazards, and limited data to guide resource allocation.

---

## 3. Fixora's Proposed Solution

Fixora addresses these challenges by combining feedback collection, AI-assisted triage, community interaction, spatial mapping, and administrative analytics in a single unified web platform.

| Civic Challenge | Fixora's Approach | Expected Benefit |
|---|---|---|
| **Fragmented communication** | Single web portal supporting complaints, problems, suggestions, questions, and praise with unique tracking codes | Citizens use one consistent entry point regardless of issue type or department |
| **Lack of transparency** | Explicit feedback lifecycle statuses (`submitted` → `under_review` → `verified` → `assigned` → `in_progress` → `resolved`/`implemented` or `rejected`/`reopened`) with status history comments and notifications | Citizens can follow progress over time; officials maintain an auditable status trail |
| **Difficulty prioritizing issues** | AI-assisted urgency/severity detection combined with a deterministic 5-factor priority scoring engine and community upvoting | Urgent and high-impact issues surface faster while preserving human officer override |
| **Limited citizen participation** | Public feedback feed with upvoting/downvoting and nested threaded comments (including pinned official/helpful replies) | Residents validate shared concerns and contribute local context |
| **Poor understanding of sentiment** | Automated sentiment classification (`positive`, `negative`, `neutral`) aggregated on dashboards and analytics pages | Officials gain a structured view of public mood alongside raw counts |
| **Manual department routing** | AI-suggested department assignment (`department_suggestion` / `department_assigned`) and keyword-based/LLM classification | Reduces manual sorting time during initial intake |
| **Disconnected civic insights** | Combined dashboard summaries, AI-generated topic prioritization, interactive Leaflet map, and conversational AI Civic Chat | Decision-makers can explore trends, hotspots, and specific reports from one interface |

### Why Combining These Capabilities Matters
Separating complaint forms from maps, analytics, and discussions forces both citizens and officials to piece together context manually. By linking every feedback record to its geographic coordinates, AI metadata, community votes, comment thread, and status history in one relational database, Fixora ensures that a single citizen report immediately enriches the map, dashboard metrics, duplicate detection, and AI chat context.

---

## 4. Project Vision and Objectives

Fixora's broader vision is to move civic feedback beyond passive "ticket collection" toward an organized, transparent, and data-informed civic loop.

### Key Objectives
1. **Make civic participation easier:** Provide a clean, accessible web interface where citizens can submit structured or free-text feedback in seconds.
2. **Improve visibility into public issues:** Offer public browsing, tracking codes, status histories, and map-based views of reported issues.
3. **Help authorities organize feedback:** Use AI analysis and explainable priority scoring to categorize, screen for spam/toxicity, and route incoming reports.
4. **Support data-informed decision-making:** Aggregate sentiment, urgency, departmental workload, and geographic hotspots into actionable summaries.
5. **Encourage community participation:** Allow residents to upvote, downvote, and discuss local issues in threaded comments.
6. **Improve communication between citizens and administrators:** Enable officials to post status updates, pin comments, and trigger notifications.
7. **Make civic information easier to access:** Provide an AI Civic Chat interface so users can query civic feedback trends using natural language.

### Vision vs. Current Implementation
- **Implemented Today:** User authentication, feedback submission/browsing/editing, AI analysis (Gemini, OpenAI, and deterministic Mock fallback), threaded comments with pinning, voting, Leaflet map, dashboard summaries, AI analytics generation, AI Civic Chat, and backend APIs for priority scoring, clustering, and innovation challenges.
- **Vision / Future Direction:** Full production hardening, real-time notifications (SMS/WhatsApp/push), mobile apps, multilingual/voice intake, and direct integration with external municipal ERP/work-order systems.

---

## 5. Target Users and Stakeholders

### Citizens
- **Implemented capabilities:** Register and log in; submit public or private feedback with optional geolocation; receive a unique `tracking_code`; browse and filter public feedback; upvote or downvote issues; post and reply in threaded comments; edit their own feedback; reopen their own feedback with a reason; view the feedback map, dashboard summary, and AI chat.

### Government Officials and Administrators
- **Implemented capabilities:** Access admin-only dashboard statistics (`/api/v1/dashboard/feedback-stats`) and recent/critical activity feeds (`/api/v1/dashboard/recent-activity`); view private as well as public feedback; update feedback statuses (`under_review`, `verified`, `assigned`, `in_progress`, `resolved`, `implemented`, `rejected`) and assign departments/officers; trigger on-demand AI re-analysis; delete feedback; pin/unpin or moderate comments; override calculated priority scores with recorded reasons; trigger auto-clustering and manage innovation challenges (via API).
- **Roles in code:** `admin` and `government_officer` (grouped as `OFFICER_ROLES` in `backend/app/api/deps.py`, though some endpoints such as `DELETE /feedback/{id}`, `POST /feedback/{id}/analyze`, and `/dashboard/feedback-stats` strictly check `require_admin`).

### Civic Organizations, Universities, and Industry Partners
- **Implemented backend support:** The database schema and API (`organizations.py`, `challenges.py`, `projects.py`) define roles (`university_admin`, `faculty`, `student`, `industry_partner`) and endpoints for registering organizations, matching universities/industry partners to civic challenges, forming teams, submitting proposals, and tracking project Impact Readiness Levels (`IRL_1` to `IRL_9`).
- **Frontend status / Future use cases:** Dedicated React pages (`Clusters.tsx`, `Challenges.tsx`, `Universities.tsx`, `Projects.tsx`) and sidebar links exist in `AppLayout.tsx`, but their routes are not yet registered in `frontend/src/App.tsx`. Broader multi-stakeholder collaboration with NGOs, neighborhood associations, and academic labs represents a **partially implemented / future-ready** use case.

---

## 6. Complete Feature Explanation

### Citizen Feedback Management
Implemented in `backend/app/api/v1/feedback.py` and `frontend/src/pages/Feedback/Index.tsx` & `Show.tsx`:
- **Supported Feedback Types (`FeedbackType` enum):**
  - `complaint` / `problem`: Reporting broken infrastructure, service failures, or hazards.
  - `suggestion`: Proposing improvements to public services or spaces.
  - `question`: Asking authorities for clarification on policies or services.
  - `praise` / `compliment`: Recognizing well-functioning services or positive civic initiatives.
- **Submission & Visibility:** Authenticated users submit a title, body, optional location/address, service, feedback type, coordinates (`latitude`, `longitude`), and `is_public` flag. Each submission receives a random 10-character alphanumeric `tracking_code` and starts with status `under_review`.
- **Browsing & Filtering:** Supports pagination (`page`, `per_page`) and filtering by `feedback_type`, `status`, `urgency_level`, `department`, `mine=true`, and sort order (`latest` / `oldest`). Note: `Feedback/Index.tsx` also passes a `search` query parameter, though the backend `list_feedback` endpoint does not currently filter by `search`.
- **Editing & Deletion:** Feedback authors (and admins) can update allowed fields via `PUT /api/v1/feedback/{id}`. Only `admin` users can delete feedback (`DELETE /api/v1/feedback/{id}`).

### AI-Powered Feedback Analysis
Implemented in `backend/app/services/ai_service.py` and `backend/app/integrations/ai/`:
- **Sentiment Analysis (`sentiment`):** Classifies feedback as `positive`, `negative`, or `neutral` to track public mood.
- **Urgency & Severity Identification (`urgency_level`, `severity`):** Rates urgency (`low`, `medium`, `high`, `critical`) to help surface hazards early.
- **Department Recommendation (`department_suggestion` / `department_assigned`):** Suggests the responsible department (e.g., `Public Works`, `Parks and Recreation`, `Public Safety`, `Transportation`, `Environment`, `General Services`).
- **Spam & Toxicity Detection (`is_spam`, `is_toxic`):** Flags abusive or promotional submissions in the `AIAnalysis` record.
- **Keyword / Tag Extraction (`suggested_tags`) & Summary (`summary`):** Produces concise 1–2 sentence summaries and searchable tags for faster reading.
- **Duplicate / Similar Feedback Identification (`GET /api/v1/feedback/{id}/similar`):** Implemented in `find_similar_feedback()` using Python's `SequenceMatcher` and token-based cosine similarity (`text_cosine_similarity`), boosted by matching `domain` and `location`, returning explainable similarity reasons.
- **Workflow Integration:** Analysis runs automatically as a FastAPI `BackgroundTask` upon feedback creation (`create_feedback`), or can be re-triggered manually by an admin (`POST /api/v1/feedback/{id}/analyze`).

### Community Voting
Implemented in `backend/app/api/v1/votes.py`:
- Authenticated users can cast an `upvote` or `downvote` on a feedback item (`POST /api/v1/feedback/vote`).
- Submitting the same vote again toggles (removes) the vote; submitting the opposite vote updates it. One vote per user per feedback item is enforced.
- **Governance distinction:** Community voting indicates citizen interest and perceived importance, but it does **not** automatically change official status or override administrative priority decisions.

### Threaded Comments
Implemented in `backend/app/api/v1/comments.py`:
- Users can post top-level comments or nested replies (`parent_id`) on any feedback item.
- Comment authors and admins can edit or delete their comments and toggle `is_pinned` to highlight official responses or key community context.

### Geographic Feedback Map
Implemented in `backend/app/api/v1/map.py` and `frontend/src/pages/Map.tsx`:
- `GET /api/v1/map/feedback` returns all feedback items that have non-null `latitude` and `longitude`, along with sentiment, urgency, department, status, and AI summary/tags.
- The frontend renders an interactive **Leaflet** map (`react-leaflet`) backed by **OpenStreetMap** tiles, displaying clickable markers with popups showing the title, excerpt, type, status, urgency, author, and timestamp.

### Government Dashboard
Implemented in `backend/app/api/v1/analytics.py` and `frontend/src/pages/Dashboard.tsx`:
- **General Dashboard Summary (`/api/v1/dashboard/summary`):** Available to authenticated users; displays total feedback count, active citizens (distinct submitters), resolution rate (`resolved` + `implemented` / total), resolved count, breakdowns by type, sentiment, and top 5 locations, plus the 5 most recent submissions.
- **Admin-Only Endpoints:** `/api/v1/dashboard/feedback-stats` (counts of analyzed vs. pending items, 30-day submission trends, top departments, top AI tags) and `/api/v1/dashboard/recent-activity` (recent items, critical-urgency items, and today's positive/negative counts).

### Analytics and Insights
Implemented in `backend/app/api/v1/analytics.py` and `backend/app/services/ai_service.py`:
- `GET /api/v1/analytics` returns cached AI analytics if available, or computes live database aggregations (`build_fallback_analytics`) covering sentiment distribution, urgency distribution, department workload, and location hotspots.
- `POST /api/v1/analytics/generate-ai` queues a background job (`run_ai_analytics_sync`) that asks the configured `AIProvider` to generate `prioritized_topics` and structured `ai_recommendations` (`immediate_actions`, `long_term_strategies`, `resource_allocation`, `communication_strategies`), caching the result for 24 hours.

### AI Civic Chat
Implemented in `backend/app/api/v1/chat.py`, `backend/app/services/chat_service.py`, and `backend/app/services/token_service.py`:
- Users create persistent `Conversation` threads and send natural-language questions.
- `ChatService` extracts keywords from the user's prompt, queries the SQL database for matching `Feedback` records (ordered by urgency and recency), computes live sentiment/urgency totals, and injects this summary into a system prompt before calling `AIProvider.chat()`.
- `TokenOptimizationService` estimates token counts, trims conversation history to fit `CHAT_MAX_CONTEXT_TOKENS` (default `8000`), and compresses messages older than 7 days when `token_usage` exceeds `6000`.

### Authentication and User Management
Implemented in `backend/app/api/v1/auth.py`, `backend/app/core/security.py`, and `backend/app/api/deps.py`:
- **Registration & Login:** `POST /api/v1/auth/register` creates a user with role `citizen` and returns a JWT access token. `POST /api/v1/auth/login` (and alias `/token`) verifies credentials and returns a JWT (`HS256`, default 24-hour expiry).
- **Password Hashing:** Uses `bcrypt` (12 rounds) and normalizes Laravel `$2y$` prefixes to `$2b$` for backward compatibility with migrated data.
- **Profile & Password Management:** Authenticated users can view `/me`, update name/email (`PATCH /profile`), change passwords (`PUT /password`), or delete their account (`DELETE /profile`).
- **Role-Based Access Control:** Enforced via FastAPI dependencies (`get_current_user`, `require_admin`, `require_officer_or_admin`, `require_roles`). A configurable `AUTH_DISABLED` flag exists for local testing/development (currently `False` in `config.py`).

### Feedback Status Tracking
Supported statuses in `FeedbackStatusEnum` (`backend/app/models/enums.py`):
- `submitted`, `under_review` (default on creation), `verified`, `assigned`, `in_progress`, `resolved`, `implemented`, `rejected`, `reopened`.
- Every status change by an officer/admin (`POST /api/v1/feedback/status`) creates a `FeedbackStatus` history entry with a mandatory comment, records an `AuditEvent`, and creates an in-app `Notification` for the submitting citizen.
- Citizens (or officers) can reopen an issue via `POST /api/v1/feedback/{id}/reopen` with a reason.

---

## 7. Real-World Use Cases

### Scenario 1: Reporting a Damaged Road
- **Initial Problem:** A deep pothole develops near a bus stand, damaging vehicles.
- **User Interaction:** A citizen logs into Fixora, submits a `complaint` with a title, description, location, and map coordinates.
- **Platform Workflow:** The backend assigns a tracking code, computes an initial 5-factor `PriorityAssessment`, and queues AI analysis in the background. The AI service classifies the sentiment as `negative`, recommends `Public Works`, and extracts tags.
- **Expected Outcome:** The report appears in the public feed and on the Leaflet map, ready for community votes and official triage.

### Scenario 2: Water Supply Issue
- **Initial Problem:** Multiple residents in the same district experience recurring water outages.
- **User Interaction:** Several citizens submit separate `problem` reports mentioning water supply and affected households.
- **Platform Workflow:** The similarity endpoint (`GET /feedback/{id}/similar`) surfaces related reports using cosine/sequence similarity and shared domain/location. An officer can run `POST /clusters/auto-cluster` to group them into a `ProblemCluster` with a deduplicated affected-population estimate (`Max(P) + 0.7 * Sum(Others)`).
- **Expected Outcome:** Authorities see a consolidated cluster rather than isolated tickets.

### Scenario 3: Waste Management Problem
- **Initial Problem:** Garbage accumulates near a public park.
- **User Interaction:** A resident submits a report with location details and photos/coordinates (note: coordinates are supported; file upload UI is not wired in the feedback form).
- **Platform Workflow:** AI analysis routes the suggestion toward `Environment` (or `Parks and Recreation`), and the geolocated marker appears on the map.
- **Expected Outcome:** Officials can filter by department and view the exact marker location on the map.

### Scenario 4: Community Prioritization
- **Initial Problem:** Residents want broken street lighting fixed ahead of less urgent requests.
- **User Interaction:** Neighbors upvote the existing report and add threaded comments noting near-miss accidents at night.
- **Platform Workflow:** Vote counts and comments accumulate on the feedback detail page, providing qualitative and quantitative context alongside the system's priority score.
- **Expected Outcome:** Administrators see strong community backing without the system making an automated budget or dispatch decision on its own.

### Scenario 5: Administrative Review
- **Initial Problem:** A municipal officer needs to triage incoming high-urgency items.
- **User Interaction:** The officer reviews the dashboard, opens a critical report, inspects the AI summary and priority factor breakdown, and updates the status to `in_progress` (or overrides the priority level with a justification).
- **Platform Workflow:** Fixora updates `Feedback.status`, appends a `FeedbackStatus` log, writes an `AuditEvent`, and generates a `Notification` for the citizen.
- **Expected Outcome:** The citizen sees transparent progress; Fixora facilitates visibility and workflow tracking, while human officials execute the real-world repair.

---

## 8. End-to-End Application Workflow

1. **Authentication (User-triggered):** Citizen registers or logs in; frontend stores JWT in Zustand (`useAuthStore`) and attaches it via Axios interceptors.
2. **Submission (User-triggered):** Citizen fills out the feedback form; frontend validates required fields (`title`, `body`) and sends `POST /api/v1/feedback`.
3. **Persistence & Priority Scoring (Automatic):** Backend creates the `Feedback` row with a `tracking_code`, sets status to `under_review`, and computes `PriorityAssessment`.
4. **AI Analysis (Automatic Background Task):** FastAPI `BackgroundTasks` runs `run_feedback_analysis_sync`, calling the configured `AIProvider` and saving `AIAnalysis` (plus updating unset fields like `sentiment`, `urgency_level`, `department_assigned`).
5. **Community Engagement (User-triggered):** Other citizens view public feedback, cast upvotes/downvotes, and post threaded comments.
6. **Administrative Review & Status Update (Officer/Admin-controlled):** Officials inspect AI insights, optionally override priority (`POST /feedback/{id}/priority/override`), and update status (`POST /feedback/status`), triggering audit logs and citizen notifications.
7. **Insights & Exploration (User/Admin-triggered):** Dashboard summaries, Leaflet map markers, AI analytics reports, and AI Civic Chat reflect the stored feedback data.

```mermaid
flowchart TD
    A["Citizen Registers / Logs In"] --> B["Submit Feedback (Frontend Form)"]
    B --> C["POST /api/v1/feedback (FastAPI)"]
    C --> D["Save Feedback + Tracking Code in DB"]
    D --> E["Compute 5-Factor PriorityAssessment"]
    D --> F["Queue Background AI Analysis"]
    F --> G{"AIProvider (Gemini / OpenAI / Mock)"}
    G --> H["Persist AIAnalysis (Sentiment, Urgency, Dept, Spam/Toxic, Tags)"]
    D --> I["Community Voting & Threaded Comments"]
    H --> J["Admin / Officer Review"]
    I --> J
    J --> K["Update Status / Override Priority"]
    K --> L["Record AuditEvent & Notify Citizen"]
    H --> M["Dashboard, Map, Analytics & AI Chat"]
    K --> M
```

---

## 9. AI Architecture and Intelligence Layer

Fixora uses a **provider-based AI abstraction** located in `backend/app/integrations/ai/`:

- **Abstract Interface (`AIProvider` in `base.py`):** Defines three methods: `analyze_feedback(title, body)`, `chat(messages, max_tokens, temperature)`, and `generate_analytics(summary_data)`, returning typed Pydantic models (`AIAnalysisResult`, `ChatAIResult`).
- **Gemini Integration (`GeminiProvider`):** Uses the `google-genai` SDK (`gemini-3.8-flash` default in `config.py`) with JSON response MIME type for structured feedback analysis and analytics, plus retry logic (2 attempts).
- **OpenAI Integration (`OpenAIProvider`):** Uses the `openai` SDK (`gpt-4o` default in `config.py`) with `response_format={"type": "json_object"}` and configurable timeouts.
- **Mock AI Provider (`MockAIProvider`):** A deterministic, keyword-based fallback provider used when `AI_PROVIDER=mock`, when API keys are missing, or when an external AI API call fails.
- **Provider Selection (`factory.py`):** `get_ai_provider()` reads `settings.AI_PROVIDER` (`gemini`, `openai`, or `mock`).
- **Caching & Background Processing:** AI analytics results are cached via `CacheService` (key `ai_analytics_data`, 24-hour TTL) and executed via FastAPI `BackgroundTasks` (with optional Celery tasks defined in `backend/app/tasks/background.py`).

### Honest Assessment of AI Scope
Fixora uses **direct, prompt-based LLM API calls** (with JSON output) and **keyword/SQL-filtered database context injection** for chat—it is **not** an autonomous agentic system or a vector-embedding RAG pipeline. Similarity search uses `SequenceMatcher` and word-frequency cosine similarity.

### Separating AI Suggestions from Official Decisions
In `ai_service.py` (lines 128–142), AI outputs only populate `urgency_level`, `severity`, and `department_assigned` if they have not already been manually set, and `PriorityDecision` explicitly logs when an officer accepts or modifies the calculated priority. Keeping AI as an advisory triage layer ensures human government officials remain accountable for official classifications and actions.

---

## 10. System Architecture

```mermaid
graph TB
    User["Citizen / Officer Browser"] --> FE["React 19 + TypeScript + Vite SPA"]
    FE -->|"Axios + JWT (/api/v1/*)"| BE["FastAPI Backend (Python 3.12)"]
    BE --> Auth["JWT & Role Guards (python-jose + bcrypt)"]
    BE --> Services["Service Layer (AI, Chat, Priority, Clustering, Audit, Cache)"]
    Services --> DB[("PostgreSQL 16 (Local / Supabase Prod)")]
    Services --> Cache["In-Memory Cache (Optional Redis)"]
    Services --> AI["AIProvider (Gemini / OpenAI / Mock)"]
    BE --> BG["FastAPI BackgroundTasks (Optional Celery)"]
    BG --> Services
```

- **Frontend:** Built with React 19, TypeScript, Vite 6, Tailwind CSS v4, Zustand (persisted auth state), Axios (JWT bearer injection), React Router v7, Sonner (toasts), Lucide icons, and Leaflet / `react-leaflet` for maps.
- **Backend:** Python 3.12 with FastAPI, Pydantic v2, SQLAlchemy 2.x ORM, Alembic migrations, and modular service/router layers.
- **Database:** PostgreSQL 16 (`postgresql+psycopg`) for local development (`localhost:5432`, db `fixora`, user `fixora`) and Supabase PostgreSQL for production. Automated `pytest` unit tests use an isolated in-memory SQLite fixture (`tests/conftest.py`).
- **Cache & Background Tasks:** Thread-safe in-memory TTL cache (`CacheService`) that automatically connects to Redis if reachable; `BackgroundTasks` by default with optional Celery worker definitions.
- **Deployment:** `docker-compose.yml` orchestrates `postgres` (`postgres:16-alpine`), `backend` (Uvicorn on port `8000`, mapped to host `8001`), and `frontend` (multi-stage build served via `nginx`, mapped to host `5173`).

---

## 11. Technology Stack Explained

| Technology | Layer | Why It Is Used in Fixora |
|---|---|---|
| **React 19 + TypeScript** | Frontend | Component-based SPA with static typing for API payloads and UI state |
| **Vite 6** | Frontend | Fast dev server with `/api` proxy and optimized production bundling |
| **Tailwind CSS v4** | Frontend | Utility-first styling for responsive layouts, dashboards, and cards |
| **Zustand 5** | Frontend | Lightweight state management for persisting the user's JWT and profile |
| **Axios** | Frontend | HTTP client with request interceptors to attach `Authorization: Bearer` headers |
| **Leaflet + react-leaflet** | Maps | Open-source interactive map rendering OpenStreetMap tiles without proprietary map fees |
| **FastAPI** | Backend | High-performance Python API framework with automatic OpenAPI docs (`/api/docs`) |
| **Pydantic v2 / pydantic-settings** | Backend | Request/response schema validation and typed `.env` configuration |
| **SQLAlchemy 2.x + Alembic** | Database | Relational ORM modeling and versioned schema migrations |
| **PostgreSQL 16** | Database | Production-grade relational storage (local PostgreSQL 16 for development, Supabase PostgreSQL for production; in-memory SQLite for pytest only) |
| **python-jose + bcrypt** | Authentication | HS256 JWT token issuance/verification and salted password hashing (`$2y$` compatible) |
| **google-genai & openai** | AI | Official SDKs for Gemini and OpenAI behind a swappable `AIProvider` interface |
| **Celery + Redis** *(optional)* | Background / Cache | Optional distributed task queue and cache backend when scaling beyond single-process memory |
| **Pytest + pytest-asyncio** | Testing | Automated API integration testing using FastAPI `TestClient` and isolated test DB |
| **Docker + Nginx** | Deployment | Containerized multi-service setup (`postgres`, `backend`, `frontend`) |

*(Note: `recharts` is mentioned in `README.md`, but is not present in `frontend/package.json`; dashboard and analytics visualizations currently use styled Tailwind cards and progress/distribution bars.)*

---

## 12. Database and Data Model

The core relational models in `backend/app/models/models.py` include:

- **`User` (`users`):** Stores `id`, `name`, `email` (unique), `role` (default `"citizen"`), `password` (bcrypt hash), and `email_verified_at`. Owns feedbacks, comments, votes, conversations, and notifications.
- **`Feedback` (`feedback`):** Central entity storing `title`, `body`, `location`, `tracking_code`, `service`, `is_public`, `sentiment`, `status`, `feedback_type`, `urgency_level`, `department_assigned`, `latitude`, `longitude`, `domain`, `district`, `severity`, `estimated_affected_population`, `public_safety_concern`, and `recurrence`.
- **`AIAnalysis` (`a_i_analyses`):** One-to-one with `Feedback`; stores `sentiment`, `suggested_tags` (JSON), `summary`, `department_suggestion`, `severity`, `urgency`, `is_spam`, `is_toxic`, `is_fallback`, `confidence`, and `model_version`.
- **`FeedbackComment` (`feedback_comments`):** Supports nested replies via self-referential `parent_id` and `is_pinned`.
- **`FeedbackVote` (`feedback_votes`):** Links `user_id` and `feedback_id` with `vote` (`upvote` or `downvote`).
- **`FeedbackStatus` (`feedback_statuses`):** Audit trail of status changes (`status`, `admin_id`, `comment`, `changed_at`).
- **`Conversation` & `Message` (`conversations`, `messages`):** Persist AI Civic Chat threads, token usage, and message metadata.
- **Extended JanSamadhan Models:** `PriorityAssessment`, `PriorityDecision`, `ProblemCluster`, `ClusterMember`, `Organization`, `UniversityDepartment`, `FacultyProfile`, `Laboratory`, `IndustryCapability`, `InnovationChallenge`, `UniversityRecommendation`, `IndustryRecommendation`, `Team`, `TeamMember`, `Proposal`, `ProposalReview`, `Project`, `ProjectMilestone`, `IRLTransition`, `Collaboration`, `Pilot`, `Deployment`, `ImpactAssessment`, `Notification`, and `AuditEvent`.

```mermaid
erDiagram
    User ||--o{ Feedback : submits
    User ||--o{ FeedbackComment : writes
    User ||--o{ FeedbackVote : casts
    User ||--o{ Conversation : owns
    User ||--o{ Notification : receives
    Feedback ||--o| AIAnalysis : has
    Feedback ||--o| PriorityAssessment : has
    Feedback ||--o{ PriorityDecision : receives
    Feedback ||--o{ FeedbackComment : has
    Feedback ||--o{ FeedbackVote : receives
    Feedback ||--o{ FeedbackStatus : tracks
    FeedbackComment ||--o{ FeedbackComment : replies
    Conversation ||--o{ Message : contains
    ProblemCluster ||--o{ ClusterMember : groups
    Feedback ||--o{ ClusterMember : belongs_to
    ProblemCluster ||--o{ InnovationChallenge : inspires
    InnovationChallenge ||--o{ Proposal : receives
    InnovationChallenge ||--o{ Project : spawns
```

---

## 13. API Architecture

All application endpoints are versioned under `/api/v1` (configured via `API_V1_PREFIX`), with interactive OpenAPI documentation exposed at `/api/docs` and `/api/redoc`, and a root health check at `GET /health`.

### Resource Groups
- **Authentication (`/api/v1/auth`):** `/register`, `/login`, `/token`, `/logout`, `/me`, `/profile`, `/password`.
- **Feedback (`/api/v1/feedback`):** `GET/POST ""`, `GET/PUT/DELETE /{id}`, `POST /{id}/analyze`, `GET /{id}/similar`, `POST /status`, `POST /{id}/reopen`, `POST /{id}/priority`, `POST /{id}/priority/override`.
- **Comments & Votes:** `GET/POST /feedback/{id}/comments`, `PUT/DELETE /feedback/comments/{id}`, `POST /feedback/comments/{id}/toggle-pin`, `POST /feedback/vote`, `GET /feedback/{id}/votes`.
- **Dashboard & Analytics:** `GET /dashboard/summary`, `GET /dashboard/feedback-stats`, `GET /dashboard/recent-activity`, `GET /analytics`, `POST /analytics/generate-ai`, `POST /analytics/clear-cache`, `GET /job-progress/{key}`.
- **Map & Chat:** `GET /map/feedback`, `GET/POST /chat/conversations`, `GET/DELETE /chat/conversations/{id}`, `POST /chat/conversations/{id}/messages`.
- **Extended Civic Ecosystem:** `/clusters`, `/organizations`, `/challenges`, `/teams`, `/proposals`, `/projects`, `/notifications`, `/audit`.

### Representative Examples
- **Create Feedback (`POST /api/v1/feedback`):** Requires Bearer JWT. Accepts `FeedbackCreate` JSON (`title`, `body`, `feedback_type`, `is_public`, optional coordinates) and returns `201 Created` with `tracking_code` and initial `priority_assessment`.
- **Update Status (`POST /api/v1/feedback/status`):** Requires `admin` or `government_officer` role. Updates `Feedback.status`, writes `FeedbackStatus` + `AuditEvent`, and notifies the citizen.

---

## 14. Security and Privacy

### Implemented Security Controls
- **Password Hashing:** `bcrypt` with 12 salt rounds (`backend/app/core/security.py`).
- **JWT Authentication:** Signed `HS256` tokens via `python-jose` with expiration (`ACCESS_TOKEN_EXPIRE_MINUTES=1440`).
- **Role-Based Access Control:** `require_admin`, `require_officer_or_admin`, and ownership checks on private feedback, profile updates, comments, and chat conversations.
- **Security Headers & Error Handling:** Middleware in `main.py` sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `X-XSS-Protection: 1; mode=block`, while a global exception handler hides stack traces behind a generic `500` JSON response.
- **CORS & Input Validation:** Configurable `CORS_ORIGINS` and Pydantic schema validation on all endpoints.
- **Secret Management:** API keys (`GEMINI_API_KEY`, `OPENAI_API_KEY`) and `SECRET_KEY` are loaded from `.env` via `pydantic-settings` and kept server-side.

### Civic Platform Considerations & Recommended Improvements
- **Private vs. Public Feedback:** `is_public=False` restricts viewing to the author and `OFFICER_ROLES`, protecting sensitive reports.
- **Vote & Spam Integrity:** One vote per user per item is enforced in `votes.py`, and AI flags `is_spam`/`is_toxic`, though automated rate limiting and email verification enforcement are not yet implemented.
- **Production Hardening Needed:** Enforce a strong non-default `SECRET_KEY`, ensure `AUTH_DISABLED=False`, add rate limiting on auth/submission endpoints, and configure HTTPS/TLS termination.

---

## 15. Performance and Scalability

### Current Design
- **Database & Queries:** SQLAlchemy `joinedload` is used in feedback detail and list queries to avoid N+1 loading of users, comments, votes, and AI analyses. Key foreign keys, emails, tracking codes, and timestamps are indexed.
- **Caching:** `CacheService` caches expensive AI analytics responses (`ttl_seconds=86400`) in memory or Redis.
- **Background Execution:** AI analysis and analytics generation run asynchronously in FastAPI `BackgroundTasks` so HTTP requests return immediately.

### Potential Bottlenecks & Future Scaling Path
- **Single-process memory cache:** Without Redis running, each worker process maintains its own `_memory` dict. Enabling **Redis** (`REDIS_URL`) shares cache state across workers.
- **In-process BackgroundTasks:** Heavy traffic could overload the web server threads; installing the `[workers]` extra enables **Celery + Redis** workers (`backend/app/tasks/celery_app.py`).
- **Other scaling steps:** Database connection pooling tuning, horizontal backend scaling behind a load balancer, CDN delivery for the built Vite static bundle, and structured observability/metrics.

---

## 16. Testing and Reliability

- **Backend Test Suite (`backend/tests/`):**
  - `test_api.py` (3 tests): Health check, auth registration/login/Laravel `$2y$` hash verification, and end-to-end feedback CRUD, map, comments, pinning, voting, status updates, AI analysis trigger, dashboard, analytics, and chat ownership.
  - `test_jansamadhan.py` (3 tests): 5-factor priority scoring & officer override, duplicate detection & clustering/splitting, and the innovation challenge → university/industry matching → proposal → IRL 1–9 → pilot → deployment → impact verification workflow.
- **Why MockAIProvider Matters:** Using `MockAIProvider` in tests (and as an automatic fallback) ensures deterministic, fast, zero-cost test execution without depending on external LLM availability or network access.
- **Frontend Checks:** `frontend/package.json` provides TypeScript type-checking (`npm run types`), linting (`npm run lint`), and production build verification (`npm run build`).

*(Note: Tests were inspected directly in `backend/tests/`; a `.venv` with `pytest` was not present in the workspace during this documentation audit, so test execution was not re-run in this session.)*

---

## 17. Limitations and Current Scope

1. **External AI Key Dependency:** Live LLM analysis requires `GEMINI_API_KEY` or `OPENAI_API_KEY`. Without a key (or on API failure), Fixora falls back to `MockAIProvider`, which uses simple keyword matching and simulated templates.
2. **Manual Administrative Action:** Fixora assists with triage and status tracking, but officials must manually review items, update statuses, and coordinate real-world field repairs.
3. **Partial Frontend Wiring for Extended Modules:** While backend APIs and React page files exist for `Clusters`, `Challenges`, `Universities`, `Projects`, and `Notifications`, those routes are not yet registered in `frontend/src/App.tsx`.
4. **Search & File Upload Gaps:** The frontend feedback page includes a search box, but the backend `GET /api/v1/feedback` endpoint does not currently filter by a `search` parameter. `UPLOAD_DIR` is configured in `config.py`, but photo/attachment upload endpoints are not implemented.
5. **Prototype / Development Scope:** The application has not been load-tested or integrated with live municipal ERP systems, and default local configuration uses SQLite and in-memory caching.

---

## 18. Future Scope

- **Wire Remaining Frontend Routes:** Connect `Clusters`, `Challenges`, `Universities`, `Projects`, and `Notifications` pages in `App.tsx` and add backend `search` filtering on feedback.
- **Real-Time & Omnichannel Notifications:** Add WebSockets, email alerts, SMS, or WhatsApp integration for citizen status updates.
- **Multilingual & Voice Intake:** Support regional languages and speech-to-text reporting for broader accessibility.
- **Mobile Application:** Dedicated iOS/Android or PWA client with GPS auto-tagging and camera photo uploads.
- **Semantic Vector Search & Duplicate Merging:** Upgrade keyword/cosine similarity to embedding-based duplicate detection and automated merging workflows.
- **Government System Integrations & SLA Tracking:** Connect to municipal work-order APIs and track department response-time SLAs.
- **Production Observability:** Add centralized logging, Prometheus/OpenTelemetry metrics, and automated CI/CD pipelines.

---

## 19. Why Fixora Matters

Civic technology succeeds when it bridges the gap between **expression** and **actionable understanding**. Collecting complaints in a form is only the first step; without structure, prioritization, and feedback loops, both citizens and officials lose visibility.

Fixora demonstrates how modern web architecture and AI-assisted triage can connect the full civic loop:

**Citizens → Structured Feedback → AI-Assisted Understanding → Community Participation → Administrative Review → Civic Insights**

By combining accessible reporting, transparent status histories, spatial mapping, and human-in-the-loop AI triage, Fixora provides a practical blueprint for how local governments and communities can collaborate around shared public data.

---

## 20. Project Information

- **Project Name:** Fixora
- **Project Category:** Civic Technology (CivicTech) / AI-Powered Civic Feedback & Engagement Platform
- **Main Technologies:** React 19, TypeScript, Vite 6, Tailwind CSS v4, Leaflet, Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, PostgreSQL 16 / SQLite, Google Gemini & OpenAI SDKs, Docker
- **Repository:** `https://github.com/Akshatgupta000/Fixora.git` (referenced in `README.md`)
- **API Documentation (when running locally):** `http://localhost:8000/api/docs` (or port `8001` via Docker Compose)

