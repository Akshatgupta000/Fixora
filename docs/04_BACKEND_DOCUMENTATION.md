# 04 — Complete Backend Documentation

## FastAPI Application Structure (`backend/app/`)
- **Entry Point (`main.py`)**: Instantiates `FastAPI`, configures CORS from `settings.cors_origins_list`, attaches HTTP security header & timing middleware, global 500 exception handler, `GET /health` (runs `SELECT 1`), static mount `/uploads`, and `api_router` under `/api/v1`.
- **Router Registration (`api/v1/router.py`)**: Combines 14 routers (`auth`, `feedback`, `comments`, `votes`, `analytics`, `map`, `chat`, `clusters`, `organizations`, `challenges`, `matching`, `projects`, `notifications`, `aishe`).

## Backend Module Inventory
| Module Path | Responsibility |
|---|---|
| `core/config.py` | `Settings` (Pydantic `BaseSettings` reading `backend/.env` & `.env`), DB URL normalization, AI/timeout/upload/geocoding config |
| `core/security.py` | `hash_password`, `verify_password` (`bcrypt` + `$2y$` Laravel compat), `create_access_token`, `decode_access_token` |
| `core/logging.py` | Structured Python `logger` (`fixora`) |
| `api/deps.py` | `OFFICER_ROLES = {"admin"}`, `get_current_user`, `get_optional_current_user`, `require_admin`, `require_citizen`, `require_officer_or_admin` |
| `database/base.py`, `session.py` | SQLAlchemy `Base`, engine, `SessionLocal`, `get_db` generator |
| `models/enums.py` | `UserRole`, `ACTIVE_USER_ROLES = (ADMIN, CITIZEN)`, `FeedbackStatus`, `FeedbackType`, `UrgencyLevel`, `Sentiment` |
| `models/models.py` | 39 core/civic ORM models (`User` through `AuditEvent`) |
| `models/aishe.py` | 4 AISHE & ETL ORM models (`AISHEUniversity`, `AISHECollege`, `DataImportBatch`, `DataQualityIssue`) |
| `services/ai_service.py` | `analyze_feedback_item`, `find_similar_feedback`, `generate_and_cache_analytics`, job progress cache |
| `services/priority_service.py` | 5-factor deterministic priority scoring & `PriorityDecision` override |
| `services/clustering_service.py` | Cosine-similarity auto-clustering, `calculate_deduplicated_population`, cluster split |
| `services/smart_matching_service.py` | Capability extraction, 8-dimension Smart Matching, eligibility diagnostics, AISHE outreach discovery |
| `services/matching_service.py` | `haversine_km`, `score_geographic_suitability`, legacy 6-factor university/industry matching |
| `services/lifecycle_service.py` | `IRL_DEFINITIONS` (IRL-0..9), sequential `advance_project_irl`, 5-factor `calculate_impact` |
| `services/chat_service.py` | Privacy-scoped feedback retrieval + token optimization + AI chat completion |
| `services/token_service.py` | Context truncation & token budget management |
| `services/audit_service.py` | `record_audit_event` & `create_notification` helpers |
| `services/cache_service.py` | In-memory TTL cache (with optional Redis support) |
| `services/geocoding_service.py` | Nominatim India search/reverse-geocode + coordinate fallback |
| `services/storage_service.py` | Magic-byte image validation (JPG/PNG/WebP, 5 MB max) & `/uploads` persistence |
| `integrations/ai/*` | `AIProvider` ABC, `factory.py`, `GeminiProvider` (25s timeout), `OpenAIProvider`, `MockAIProvider` |
| `tasks/background.py`, `celery_app.py` | Sync background runners + optional Celery task wrappers |
| `scripts/create_admin.py`, `import_aishe.py` | Local-PostgreSQL-guarded admin bootstrap & AISHE Excel/CSV importer |
