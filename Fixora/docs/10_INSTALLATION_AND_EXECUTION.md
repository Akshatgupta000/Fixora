# 10 — Installation & Execution Guide (Windows)

## Prerequisites
- **Python**: 3.12+ (project uses root `.venv\Scripts\python.exe`)
- **Node.js & npm**: Node 18+ / 22+
- **Database**: Local PostgreSQL 16 (`localhost:5432`, database `fixora`, user `fixora`)

## Environment Configuration (Placeholders Only)
Create `backend/.env` (never commit or overwrite existing `.env` files):
```ini
DATABASE_URL=postgresql+psycopg://fixora:<LOCAL_PASSWORD>@localhost:5432/fixora
SECRET_KEY=<LONG_RANDOM_SECRET>
AI_PROVIDER=gemini
GEMINI_API_KEY=<OPTIONAL_GEMINI_KEY>
```

## Supported One-Command Windows Launcher (`.\run_all.ps1`)
`.\run_all.ps1` is the **verified, supported Windows development launcher**. *(Do NOT use `run_all.sh` — it is a legacy script lacking the Windows launcher's PostgreSQL safety assertions.)*

What `.\run_all.ps1` performs in order:
1. Verifies `.venv\Scripts\python.exe` and `backend\.env` exist (never modifies `.env`).
2. Checks ports `8000` (backend) and `5174` (frontend) are free; aborts without killing unrelated processes.
3. Validates `get_settings().DATABASE_URL` targets `postgresql+psycopg`, `localhost`/`127.0.0.1`, port `5432`, database `fixora`, user `fixora`.
4. Runs a read-only `SELECT 1` check.
5. Executes `alembic upgrade head`.
6. Starts Uvicorn on `http://127.0.0.1:8000` and verifies `GET /health`.
7. Starts Vite dev server on `http://localhost:5174` (`strictPort: true`).
8. Pressing `Ctrl+C` stops both frontend and backend cleanly.

## Manual Commands
- **Create Admin User** (from `backend/`):
  ```powershell
  ..\.venv\Scripts\python.exe -m app.scripts.create_admin
  ```
- **Run Migrations** (from `backend/`):
  ```powershell
  ..\.venv\Scripts\python.exe -m alembic upgrade head
  ```
- **Import AISHE Data (Dry Run)** (from `backend/`):
  ```powershell
  ..\.venv\Scripts\python.exe -m app.scripts.import_aishe --dry-run
  ```

## Application URLs
- Frontend: `http://localhost:5174`
- Backend API Docs: `http://localhost:8000/api/docs`
- Health Check: `http://localhost:8000/health`
