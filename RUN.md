# How to Run Fixora (Linux & Windows)

This guide covers how to set up and run **Fixora** locally on **Linux** and **Windows**.

> [!IMPORTANT]
> **Quick Start (One-Command Launch)**
> - **Windows (PowerShell):** `.\run_all.ps1` *(expects existing `.venv`, `backend\.env` with local PostgreSQL, and `frontend\node_modules`)*
> - **Linux / macOS (Bash):** `chmod +x run_all.sh && ./run_all.sh` *(auto-creates `.venv` and default SQLite `backend/.env` if missing)*
>
> **URLs:** Frontend `http://localhost:5174` · Backend `http://localhost:8000` · Swagger Docs `http://localhost:8000/api/docs`

---

## Prerequisites

- **Python 3.12+**
- **Node.js 20+** and **npm**
- **Database:**
  - **PostgreSQL 16+** (recommended / required by `run_all.ps1`), **or**
  - **SQLite** (supported for solo offline development on Linux/manual setup)
- *(Optional)* **Docker & Docker Compose** if you prefer containerized execution

---

## Quick Start (One-Command Scripts)

### Linux (`run_all.sh`)

`run_all.sh` automatically creates `.venv`, installs backend dependencies, creates a default `backend/.env` (with `sqlite:///./fixora.db` and `AI_PROVIDER=mock` if `backend/.env` does not exist), runs Alembic migrations, starts the FastAPI backend on port `8000`, installs frontend dependencies if needed, and starts Vite on port `5174`.

```bash
chmod +x run_all.sh
./run_all.sh
```

Press `Ctrl+C` to stop both servers.

### Windows (`run_all.ps1`)

`run_all.ps1` is a safe launcher for **local PostgreSQL** (`postgresql+psycopg://fixora:<password>@localhost:5432/fixora`). Before running it, ensure:
1. Root `.venv` exists with backend dependencies installed.
2. `backend\.env` exists and `DATABASE_URL` points to `localhost:5432/fixora` with user `fixora`.
3. `frontend\node_modules` is installed.
4. Ports `8000` and `5174` are free.

```powershell
.\run_all.ps1
```

To reinstall backend and frontend dependencies before starting:

```powershell
.\run_all.ps1 -ReinstallDeps
```

Press `Ctrl+C` to stop both servers.

---

## Manual Setup & Run

Use two terminals: one for the **backend** and one for the **frontend**.

### 1. Linux (Bash)

#### Terminal 1 — Backend (`http://localhost:8000`)

```bash
# From project root
python3 -m venv .venv
source .venv/bin/activate
pip install -e ./backend

# Configure environment (skip if backend/.env already exists)
cp backend/.env.example backend/.env
```

Edit `backend/.env` and set at least:
- `DATABASE_URL` (e.g., `postgresql+psycopg://fixora:fixora@localhost:5432/fixora` or `sqlite:///./fixora.db`)
- `SECRET_KEY` (any random string for local dev; min 32 chars in non-local)
- `AI_PROVIDER` (`mock` for offline dev, or `gemini` / `openai` with an API key)
- `CORS_ORIGINS=http://localhost:5174,http://localhost:5173,http://127.0.0.1:5174`

Run database migrations and start the backend:

```bash
cd backend
alembic -c alembic.ini upgrade head
uvicorn app.main:app --reload --port 8000
```

#### Terminal 2 — Frontend (`http://localhost:5174`)

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

---

### 2. Windows (PowerShell)

#### Terminal 1 — Backend (`http://localhost:8000`)

```powershell
# From project root
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .\backend

# Configure environment (skip if backend\.env already exists)
Copy-Item backend\.env.example backend\.env
```

> If PowerShell blocks script activation, run this once:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
> ```

Edit `backend\.env` and set `DATABASE_URL`, `SECRET_KEY`, `AI_PROVIDER` (`mock`, `gemini`, or `openai`), and `CORS_ORIGINS=http://localhost:5174,http://localhost:5173,http://127.0.0.1:5174`.

Run database migrations and start the backend:

```powershell
cd backend
..\.venv\Scripts\alembic.exe -c alembic.ini upgrade head
..\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

#### Terminal 2 — Frontend (`http://localhost:5174`)

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

---

## Running with Docker Compose (Linux & Windows)

From the project root:

```bash
docker compose up --build
```

- **Frontend:** `http://localhost:5173`
- **Backend:** `http://localhost:8001`
- **PostgreSQL:** `localhost:5432` (user `fixora`, password `fixora`, db `fixora`)

To stop:

```bash
docker compose down
```

---

## Create an Admin User (Optional)

Run after migrations have been applied:

**Linux:**
```bash
cd backend
../.venv/bin/python -m app.scripts.create_admin
```

**Windows (PowerShell):**
```powershell
cd backend
..\.venv\Scripts\python.exe -m app.scripts.create_admin
```

---

## Service URLs

| Service | Local Dev | Docker Compose |
|---|---|---|
| **Frontend (UI)** | `http://localhost:5174` | `http://localhost:5173` |
| **Backend API** | `http://localhost:8000` | `http://localhost:8001` |
| **Swagger Docs** | `http://localhost:8000/api/docs` | `http://localhost:8001/api/docs` |
| **Health Check** | `http://localhost:8000/health` | `http://localhost:8001/health` |

---

## Troubleshooting

- **Port `8000` or `5174` already in use:** Stop the existing process listening on that port before starting. (`frontend/vite.config.ts` sets `strictPort: true` on `5174`.)
- **CORS errors in browser:** Ensure `http://localhost:5174` is included in `CORS_ORIGINS` inside `backend/.env`.
- **PowerShell `DATABASE_URL` override:** If `$env:DATABASE_URL` is set in your shell session, it overrides `backend/.env`. Clear it with `Remove-Item Env:DATABASE_URL`.
- **Backend logs:** When using `run_all.sh` or `run_all.ps1`, backend output is written to `backend.log` (and `backend.err.log` on Windows) in the project root.

