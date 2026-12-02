# 12 — Fixora Future Roadmap

## 1. Critical Fixes (Immediate)
- Align `tests/test_api.py:130` with the intended feedback deletion policy (owner delete vs admin-only delete).
- Register and verify initial real Partner Organizations (e.g., `U-0379` Lovely Professional University) in local PostgreSQL via the UI so Smart Matching has live verified partners.
- Update `README.md` to remove stale `Recharts` and `4 integration tests` references.

## 2. Complete Existing Features & Server-Side Scaling
- Add server-side pagination envelope to `GET /api/v1/organizations` and `GET /api/v1/matching/collaborations`.
- Add per-capability verification toggle endpoint (`PATCH /api/v1/organizations/{id}/capabilities/{cap_id}`) in addition to organization-level verification.
- Add frontend Vitest / Playwright E2E tests for AISHE -> Partner Registration -> Smart Matching click-throughs.

## 3. University Intelligence & AISHE Expansion
- Implement AISHE College-to-Partner onboarding (`aishe_college_id`) alongside Universities.
- Support periodic AISHE dataset refresh batches via Admin UI instead of CLI-only `import_aishe.py`.

## 4. Smart Matching & Collaboration Ecosystem
- Activate deferred RBAC roles (`university_admin`, `faculty`, `student`, `industry_partner`, `government_officer`) with dedicated Partner/University Portals so partners can self-manage capabilities and accept collaboration requests directly.
- Add semantic embedding similarity (optional) alongside deterministic 8-dimension matching while preserving full explainability.

## 5. Production Deployment & Scalability
- Configure Redis for `CacheService` and Celery workers (`backend/app/tasks/celery_app.py`) for multi-worker production deployments.
- Replace local `/uploads` storage (`storage_service.py`) with S3/GCS/Supabase Storage.
- Enforce production `SECRET_KEY`, strict `CORS_ORIGINS`, HTTPS, and automated backups on production PostgreSQL.
