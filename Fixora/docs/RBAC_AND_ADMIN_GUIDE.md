# Fixora RBAC & Admin Guide

## 1. Current Supported Roles

In the current development phase, Fixora enforces **two active roles**:

- **`admin`**: Full administrative access across all modules, including platform-wide dashboard metrics, AI analytics generation & cache clearing, user management, feedback status/priority overrides, clusters, challenges, partner verification, projects/IRL workflows, and AISHE import audit reports.
- **`citizen`**: Can register, log in/out, manage their own profile, submit feedback (with images & urgency level), view public/own feedback, track report status, use Map/AI Chat, and view personal notifications.

### Deferred Future Roles
The `UserRole` enum in `backend/app/models/enums.py` keeps placeholders for future phases (`government_officer`, `university_admin`, `faculty`, `student`, `industry_partner`), which are **not active** yet.

---

## 2. How to Create the First Local Admin

Use the interactive bootstrap script `backend/app/scripts/create_admin.py`. It verifies the effective `DATABASE_URL` via `get_settings()` (`postgresql+psycopg`, `localhost:5432`, database `fixora`, user `fixora`) before connecting, uses `getpass` for hidden password entry, and never promotes or modifies existing Citizen accounts.

```powershell
Set-Location D:\Capstone\Fix\Fixora\Fixora\backend
..\.venv\Scripts\python.exe -m app.scripts.create_admin
```

---

## 3. Public Citizen Registration

- `POST /api/v1/auth/register` always creates `role="citizen"` and `is_active=True`.
- Any `role` field sent in a public registration request is ignored.
- Inactive accounts (`is_active=False`) are rejected at login (`403`) and cannot authenticate via JWT.

---

## 4. Admin Permissions & User Management

- **Backend enforcement** (`backend/app/api/deps.py`):
  - `require_admin` and `require_officer_or_admin` both enforce `role == "admin"` (`401` if unauthenticated, `403` for non-admin users).
  - Admin User Management endpoints under `/api/v1/auth`:
    - `GET /api/v1/auth/users` (paginated, searchable, role-filterable, excludes password hashes)
    - `GET /api/v1/auth/users/{user_id}`
    - `PATCH /api/v1/auth/users/{user_id}/role` (`admin` or `citizen`, self-demotion blocked, audited)
    - `PATCH /api/v1/auth/users/{user_id}/status` (activate/deactivate, self-deactivation blocked, audited)
    - `GET /api/v1/auth/audit-logs`
- **Frontend enforcement** (`frontend/src/App.tsx`, `frontend/src/layouts/AppLayout.tsx`):
  - `RequireAdmin` blocks direct URL access to `/clusters`, `/challenges`, `/universities`, `/projects`, `/analytics`, and `/admin/users` for non-admin users.
  - `AppLayout` hides administrative sidebar links from Citizens.

---

## 5. How to Add Future Roles Later

1. Add the role to `ACTIVE_USER_ROLES` in `backend/app/models/enums.py`.
2. Add or expand role dependencies in `backend/app/api/deps.py` (e.g., add `"government_officer"` to `OFFICER_ROLES` or create `require_roles(...)` guards per module).
3. Update `UserRoleUpdate.role` in `backend/app/schemas/auth.py` and the role filter/selector in `frontend/src/pages/AdminUsers.tsx` and `frontend/src/App.tsx`.

---

## 6. Local Development Commands

**Backend:**
```powershell
Set-Location D:\Capstone\Fix\Fixora\Fixora\backend
..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

**Frontend:**
```powershell
Set-Location D:\Capstone\Fix\Fixora\Fixora\frontend
npm run dev
```
