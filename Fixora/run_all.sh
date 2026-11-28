#!/usr/bin/env bash

#============================================================
# Fixora – one‑shot setup & run script
# -----------------------------------------------------------
# This script performs, in order:
#   1. Create (or reuse) a Python virtual environment
#   2. Install backend dependencies (editable install)
#   3. Ensure a minimal .env file exists
#   4. Apply Alembic migrations (creates SQLite DB)
#   5. Create a test user (email/password printed on screen)
#   6. Start the FastAPI backend (uvicorn)
#   7. Install and start the Vite‑React frontend
#
# Run it from the project root:
#   chmod +x run_all.sh && ./run_all.sh
#
# The backend will be reachable at http://localhost:8000
# The frontend will be reachable at http://localhost:5173
#============================================================

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_ROOT"

# ---------- 1️⃣ virtualenv ----------
VENV_DIR="$PROJECT_ROOT/.venv"
if [ ! -d "$VENV_DIR" ]; then
  echo "Creating virtual environment…"
  python3 -m venv "$VENV_DIR"
fi
source "$VENV_DIR/bin/activate"

# upgrade pip for newer wheel support
pip install --quiet --upgrade pip setuptools wheel

# ---------- 2️⃣ backend deps ----------
echo "Installing backend dependencies (editable)…"
pip install -e ./backend

# ---------- 3️⃣ .env setup ----------
ENV_FILE="$PROJECT_ROOT/.env"
if [ ! -f "$ENV_FILE" ]; then
  echo "Creating minimal .env file…"
  cat > "$ENV_FILE" <<EOF
# Minimal environment for local development
SECRET_KEY=$(openssl rand -hex 16)
DATABASE_URL=sqlite:///./backend/fixora.db
AUTH_DISABLED=False
CORS_ORIGINS=http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173
EOF
fi

# ---------- 4️⃣ migrations ----------
echo "Running Alembic migrations…"
# Alembic expects to be run from the backend directory where the "migrations" folder lives.
pushd backend > /dev/null
../.venv/bin/alembic -c alembic.ini upgrade head
popd > /dev/null

# ---------- 5️⃣ test user ----------
PY_CREATE_USER="$PROJECT_ROOT/scripts/create_test_user.py"
if [ -f "$PY_CREATE_USER" ]; then
  echo "Creating a test user (email/password will be printed)…"
  python "$PY_CREATE_USER"
else
  echo "⚠️  No test‑user script found – skip step 5"
fi

# ---------- 6️⃣ start backend (in background) ----------
echo "Starting FastAPI backend on http://localhost:8000 …"
# Use nohup to keep it alive after script exits, redirect logs to a file
nohup uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 > backend.log 2>&1 &
BACKEND_PID=$!

echo "Backend PID $BACKEND_PID"

# ---------- 7️⃣ frontend ----------
cd "$PROJECT_ROOT/frontend"
if [ ! -d "node_modules" ]; then
  echo "Installing frontend npm dependencies…"
  npm ci
fi

echo "Starting frontend dev server on http://localhost:5173 …"
# Start Vite; it will stay in the foreground so the script ends when you stop it.
# Use exec so Ctrl‑C terminates both processes.
exec npm run dev

# -----------------------------------------------------------
# When you stop the script (Ctrl‑C), the frontend stops automatically.
# The backend stays running – you may kill it manually: kill $BACKEND_PID
# -----------------------------------------------------------

