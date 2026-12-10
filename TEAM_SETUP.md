# Fixora — Local Development & Team Setup Guide

> **Goal:** Every developer runs Fixora locally against **PostgreSQL 16** (`localhost:5432`, database `fixora`, user `fixora`, SQLAlchemy driver `postgresql+psycopg`) using the project-root `.venv`, keeping production **Supabase PostgreSQL** strictly separate.

---

## Prerequisites

| Tool | Minimum Version | Notes |
| :--- | :--- | :--- |
| Python | 3.12+ | `python --version` |
| Node.js | 20+ | `node --version` |
| npm | 10+ | Included with Node.js |
| PostgreSQL | 16 | Running locally on `localhost:5432` |
| Git | Any recent | — |

---

## 1. Clone & Configure Environment

```powershell
git clone <your-repo-url>
Set-Location Fixora
Copy-Item backend\.env.example backend\.env
```

Edit `backend\.env` and configure local PostgreSQL (never commit `.env` files or real credentials):

```env
DATABASE_URL=postgresql+psycopg://fixora:<your-local-password>@localhost:5432/fixora
SECRET_KEY=<your-random-32-byte-hex-key>
AI_PROVIDER=gemini
GEMINI_API_KEY=<your-gemini-api-key>
```

> [!IMPORTANT]
> - Local development uses **PostgreSQL 16**, not SQLite.
> - Production uses **Supabase PostgreSQL** and must remain completely separate from local `.env` files.
> - Do not set a shell `$env:DATABASE_URL` pointing to Supabase, as PowerShell environment variables override `.env` files.

---

## 2. One-Command Startup (`run_all.ps1`)

From the project root (`D:\Capstone\Fix\Fixora\Fixora`):

```powershell
.\run_all.ps1
```

`run_all.ps1` performs these checks before starting:
1. Verifies the existing project-root `.venv\Scripts\python.exe` and `backend\.env` (never creates or modifies `.env` files).
2. Warns if an inherited PowerShell `$env:DATABASE_URL` is set.
3. Checks that ports `8000` (backend) and `5174` (frontend) are free without killing unrelated processes.
4. Validates `get_settings().DATABASE_URL` (`postgresql+psycopg`, `localhost` or `127.0.0.1`, port `5432`, database `fixora`, user `fixora`) and runs a read-only `SELECT 1` check.
5. Applies Alembic migrations (`alembic -c alembic.ini upgrade head`).
6. Starts FastAPI on **http://localhost:8000** and verifies `/health` returns `status: "ok"`.
7. Starts Vite on **http://localhost:5174**.

Press **Ctrl+C** to stop both the frontend and backend servers cleanly. Pass `-ReinstallDeps` only when you explicitly want to reinstall Python/npm dependencies.

---

## 3. Manual Commands (Backend, Migrations, Admin Bootstrap, Frontend)

```powershell
# 1. Activate root virtual environment
.\.venv\Scripts\Activate.ps1

# 2. Apply migrations (from backend\)
Set-Location backend
..\.venv\Scripts\python.exe -m alembic -c alembic.ini upgrade head

# 3. Create a local Admin account (interactive, never promotes existing Citizens)
..\.venv\Scripts\python.exe -m app.scripts.create_admin

# 4. Start backend (Terminal 1)
..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000

# 5. Start frontend (Terminal 2)
Set-Location frontend
npm run dev
```

Press **Ctrl+C** in each terminal to stop the services.

---

## 4. Verify Health & Create a Citizen Account

Check backend health:
```powershell
Invoke-RestMethod -Uri http://localhost:8000/health
```
Expected response: `{"status": "ok", "app": "Fixora", "database": "connected"}`.

Public registration (`POST /api/v1/auth/register` or `/register` in the UI) always creates a `citizen` account:
```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/auth/register `
  -ContentType "application/json" `
  -Body '{"name": "Dev Citizen", "email": "dev@fixora.local", "password": "TeamPass123!"}'
```

---

## Troubleshooting

| Problem | Likely Cause | Fix |
| :--- | :--- | :--- |
| `Invalid driver` / `Non-local host` in `run_all.ps1` | `backend\.env` or `$env:DATABASE_URL` points to SQLite or Supabase | Set `backend\.env` `DATABASE_URL` to `postgresql+psycopg://fixora:<password>@localhost:5432/fixora` and clear `$env:DATABASE_URL` |
| `Port 8000` or `5174` already in use | An existing server is running | Stop the reported PID manually, then re-run `.\run_all.ps1` |
| `/health` returns `503` | Local PostgreSQL 16 service is stopped | Start PostgreSQL 16 on `localhost:5432` |
