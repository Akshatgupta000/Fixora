# Fixora — Security Architecture

## Authentication
- **Password Hashing:** `bcrypt` via `app/core/security.py`.
- **JWT Tokens:** HS256 JWTs issued on `/api/v1/auth/login` and `/api/v1/auth/register`, delivered via HttpOnly cookie and response body, accepted via cookie or `Authorization: Bearer` header.
- **Production Startup Guard:** `Settings.validate_production_security` in `backend/app/core/config.py` blocks startup in non-local `APP_ENV` if `AUTH_DISABLED=true` or `SECRET_KEY` is weak/default (`< 32` chars).

## Authorization & RBAC
- Public registration (`/api/v1/auth/register`) always sets `role="citizen"`.
- Role-based login in `Login.tsx` validates the backend-returned role against the selected workspace (Citizen vs. Administrator) and rejects mismatches; backend dependencies (`require_admin`, `require_officer_or_admin`) enforce authorization independently on every protected endpoint.
- Admin accounts are provisioned only via the trusted operator CLI (`app/scripts/create_admin.py`).

## Privacy Isolation
- `GET /api/v1/dashboard/summary` and `GET /api/v1/feedback` filter `Feedback.is_public == True` for non-admin community views.
- `GET /api/v1/groups/{id}` returns `403 Forbidden` for private groups when the caller is not an active member or platform admin.
- `GET /api/v1/projects/{id}/workspace` and `/api/v1/projects/{id}/comments` restrict private projects (`visibility="private"`) to project members and managers.

## File Upload Security
`backend/app/services/storage_service.py` enforces:
- Allowed extensions: `.jpg`, `.jpeg`, `.png`, `.webp`
- Magic-byte signature verification (rejecting disguised non-image files)
- Maximum size: `MAX_IMAGE_UPLOAD_BYTES` (default 5 MB)

## Known Security Limitations
- Local file uploads are stored on the backend container/host filesystem (`uploads/`). Production multi-instance deployments should swap `save_feedback_image` to object storage (S3/GCS).
- In-memory TTL cache in `cache_service.py` is process-local unless Redis is configured.

