# Fixora — Team Setup Guide

> **Goal:** Every team member who clones this repo can connect to the **shared PostgreSQL database**, run Alembic migrations once, and immediately share feedback, comments, votes, and accounts with everyone else.

---

## Prerequisites

| Tool | Minimum version | Notes |
|------|----------------|-------|
| Python | 3.11+ | `python3 --version` |
| Node.js | 18+ | `node --version` |
| npm | 9+ | comes with Node |
| Git | any recent | — |

---

## 1. Clone the repository

```bash
git clone <your-repo-url>
cd Fixora
```

---

## 2. Configure the backend environment

Copy the example env file:

```bash
cp backend/.env.example backend/.env
```

Open `backend/.env` and **replace the `DATABASE_URL` value** with the shared PostgreSQL URI provided by your team lead:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DB?sslmode=require
```

> [!IMPORTANT]
> Never commit `backend/.env` — it is listed in `.gitignore`. Share credentials with teammates out-of-band (e.g. a private group chat or a shared password manager).

The other variables in `.env.example` have sensible defaults for local development. You may leave them unchanged unless you have a specific API key to add (Gemini, etc.).

---

## 3. Run the project (all-in-one)

### Linux / macOS

```bash
chmod +x run_all.sh
./run_all.sh
```

This single command will:
1. Create a Python virtual environment (`.venv`) if it does not exist
2. Install all backend Python dependencies
3. Create `backend/.env` **only if it does not already exist** (you already created it in step 2 — it will not be overwritten)
4. Apply Alembic database migrations against the configured `DATABASE_URL`
5. Start the FastAPI backend at **http://localhost:8000**
6. Install frontend npm packages (first run only)
7. Start the Vite + React frontend at **http://localhost:5174**

> [!TIP]
> Press **Ctrl+C** to stop both servers. The backend process is cleaned up automatically.

### Windows (PowerShell)

```powershell
# From the Fixora root directory
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e backend

# Apply migrations
cd backend
python -m alembic -c alembic.ini upgrade head
cd ..

# Start backend (new terminal)
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Start frontend (another new terminal)
cd frontend
npm install   # first run only
npm run dev
```

---

## 4. Apply database migrations (separately if needed)

If you only need to run migrations without starting the servers — for example after a `git pull` that includes new migration files:

```bash
cd backend
chmod +x setup-db.sh   # first time only
./setup-db.sh
```

Or manually:

```bash
cd backend
python -m alembic -c alembic.ini upgrade head
```

**On Windows (PowerShell):**

```powershell
cd backend
python -m alembic -c alembic.ini upgrade head
```

---

## 5. Verify the connection

Once the backend is running, check the health endpoint:

```bash
curl http://localhost:8000/health
```

Expected response when the database is reachable:

```json
{"status": "ok", "app": "Fixora", "database": "connected"}
```

If `"database": "unreachable"` is returned (HTTP 503), the `DATABASE_URL` in `backend/.env` is invalid or the database server is down.

---

## 6. Create the shared development account

Once migrations are applied, any team member can register an account that all teammates will use for testing:

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "dev@fixora.local", "password": "TeamPass123!", "full_name": "Dev Account"}'
```

Share the credentials in your team chat. Everyone can log in with the same account, **or** each member can register their own account — both approaches work since all data goes to the shared database.

---

## 7. After every `git pull`

```bash
git pull
cd backend
./setup-db.sh       # applies any new migrations
```

Then restart the backend server if it was already running.

---

## Known limitations

### Image uploads are machine-local

Uploaded images (feedback photos) are stored in the `uploads/` folder on each developer's machine. This folder is listed in `.gitignore` and is **not** committed.

**Consequence:** An image uploaded by one teammate will not appear on another teammate's machine.

**Workaround options:**
- **Option A (quick):** Copy `backend/uploads/` between machines via a shared drive or scp.
- **Option B (proper):** Configure cloud storage (e.g. Supabase Storage, AWS S3) in `backend/app/services/storage_service.py` and set the relevant environment variables in `backend/.env`.

For a demo or presentation, one person serves as the "source of truth" machine and all teammates view the app through that machine's URL instead of localhost.

---

## Environment variables reference

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | ✅ Yes | PostgreSQL connection URI (`postgresql+psycopg://...`) |
| `SECRET_KEY` | ✅ Yes | 32-byte hex string for JWT signing (auto-generated by `run_all.sh`) |
| `CORS_ORIGINS` | Recommended | Comma-separated allowed frontend origins |
| `AI_PROVIDER` | No | `mock` (default), `gemini`, or `openai` |
| `GEMINI_API_KEY` | Only if AI_PROVIDER=gemini | Google Gemini API key |
| `OPENAI_API_KEY` | Only if AI_PROVIDER=openai | OpenAI API key |
| `AUTH_DISABLED` | No | Set `True` only for local testing without login |

---

## Troubleshooting

| Problem | Likely cause | Fix |
|---------|-------------|-----|
| `ValueError: DATABASE_URL must not be empty` | `.env` has blank `DATABASE_URL` | Paste the PostgreSQL URI |
| `ValueError: DATABASE_URL looks like a psql CLI command` | Pasted the `psql -h ...` shell command instead of a URI | Use `postgresql+psycopg://USER:PASS@HOST:5432/DB?sslmode=require` |
| `ModuleNotFoundError: psycopg` | psycopg3 not installed | `pip install psycopg[binary]` |
| `alembic: command not found` | Not using the venv | `python -m alembic upgrade head` |
| `CORS error in browser` | Frontend port not in `CORS_ORIGINS` | Add `http://localhost:<PORT>` to `CORS_ORIGINS` in `backend/.env` |
| `/health` returns 503 | DB unreachable | Check `DATABASE_URL`, VPN, firewall, Supabase paused project |

---

## Project URLs (local dev)

| Service | URL |
|---------|-----|
| Frontend | http://localhost:5174 |
| Backend API | http://localhost:8000 |
| Interactive API docs | http://localhost:8000/api/docs |
| Health check | http://localhost:8000/health |

