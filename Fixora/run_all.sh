#!/usr/bin/env bash

#============================================================
# Fixora – one-shot setup & run script (Linux/macOS)
# -----------------------------------------------------------
# This script performs, in order:
#   1. Create (or reuse) a Python virtual environment (.venv)
#   2. Install backend dependencies (editable install)
#   3. Ensure a minimal backend/.env file exists
#   4. Apply Alembic migrations (creates SQLite DB if configured)
#   5. Start the FastAPI backend (uvicorn on http://localhost:8000)
#   6. Install and start the Vite-React frontend (http://localhost:5174)
#
# Run it from the project root:
#   chmod +x run_all.sh && ./run_all.sh
#============================================================

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"
VENV_DIR="$PROJECT_ROOT/.venv"

# ---------- 1. virtualenv ----------
if [ ! -d "$VENV_DIR" ]; then
  echo "Creating virtual environment…"
  python3 -m venv "$VENV_DIR"
fi
source "$VENV_DIR/bin/activate"

# upgrade pip for newer wheel support
pip install --quiet --upgrade pip setuptools wheel

# ---------- 2. backend deps ----------
echo "Installing backend dependencies (editable)…"
pip install -e "$BACKEND_DIR"

# ---------- 3. backend/.env setup ----------
ENV_FILE="$BACKEND_DIR/.env"
if [ ! -f "$ENV_FILE" ]; then
  echo "Creating minimal backend/.env file…"
  SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
  cat > "$ENV_FILE" <<EOF
# -------------------------------------------------------
# Fixora backend – local development defaults
# -------------------------------------------------------
# IMPORTANT: Replace DATABASE_URL with your shared PostgreSQL URI
# before running migrations or working with teammates.
# Format: postgresql+psycopg://USER:PASSWORD@HOST:5432/DB?sslmode=require
#
# Leave as sqlite:///./fixora.db ONLY for solo offline development.
# -------------------------------------------------------
SECRET_KEY=$SECRET_KEY
DATABASE_URL=sqlite:///./fixora.db
AUTH_DISABLED=False
CORS_ORIGINS=http://localhost:5174,http://localhost:5173,http://localhost:3000,http://127.0.0.1:5174,http://127.0.0.1:5173
AI_PROVIDER=mock
EOF
  echo ""
  echo "⚠️  A default backend/.env was created with SQLite."
  echo "   For shared team access, update DATABASE_URL in backend/.env"
  echo "   to your hosted PostgreSQL URI before running migrations."
  echo ""
fi

# ---------- 4. migrations ----------
echo "Running Alembic migrations…"
pushd "$BACKEND_DIR" > /dev/null
python -m alembic -c alembic.ini upgrade head

# ---------- 5. start backend (in background) ----------
echo "Starting FastAPI backend on http://localhost:8000 …"
nohup python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > "$PROJECT_ROOT/backend.log" 2>&1 &
BACKEND_PID=$!
popd > /dev/null

cleanup() {
  if kill -0 "$BACKEND_PID" 2>/dev/null; then
    echo "Stopping FastAPI backend (PID $BACKEND_PID)…"
    kill "$BACKEND_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

echo "Backend running (PID $BACKEND_PID) -> http://localhost:8000"

# ---------- 6. frontend ----------
cd "$FRONTEND_DIR"
if [ ! -d "node_modules" ]; then
  echo "Installing frontend npm dependencies…"
  npm ci
fi

echo "Starting frontend dev server on http://localhost:5174 …"
npm run dev
