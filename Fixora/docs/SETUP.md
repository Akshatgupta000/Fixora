# Fixora — Setup Guide

## Local Development (Linux / macOS)

### 1. Backend Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ./backend
cp backend/.env.example backend/.env
```
Configure `backend/.env`:
- `DATABASE_URL`: PostgreSQL URI (e.g. Supabase PostgreSQL) or `sqlite:///./fixora.db` for quick local testing.
- `SECRET_KEY`: Random string (at least 32 characters for non-local environments).
- `AI_PROVIDER`: `mock` (offline deterministic mode), `gemini`, or `openai`.

Run Alembic migrations and start FastAPI:
```bash
cd backend
alembic -c alembic.ini upgrade head
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

### 3. Provisioning an Admin Account
Public registration always creates `citizen` accounts. To create an administrator account against the configured `DATABASE_URL`:
```bash
cd backend
../.venv/bin/python -m app.scripts.create_admin
```
The CLI prints only the target database hostname and database name for confirmation before prompting for admin details.

### 4. Docker Compose
```bash
docker compose up --build
```
Starts `postgres:16-alpine` (port 5432), `backend` (port 8001 -> 8000, runs `alembic upgrade head` automatically), and `frontend` (port 5173 -> 80 via Nginx).

### 5. Running Verification Checks
- **Frontend typecheck & build:**
  ```bash
  cd frontend
  ./node_modules/.bin/tsc --noEmit
  ./node_modules/.bin/vite build
  ```
- **Backend tests:**
  ```bash
  cd backend
  AI_PROVIDER=mock DATABASE_URL=sqlite:///:memory: ../.venv/bin/python -m pytest
  ```

