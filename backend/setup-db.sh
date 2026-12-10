#!/usr/bin/env bash
# =============================================================
# Fixora – database setup helper
# -------------------------------------------------------------
# Run this once after cloning (or after any schema change):
#   cd backend
#   chmod +x setup-db.sh
#   ./setup-db.sh
#
# Requires backend/.env to contain a valid DATABASE_URL.
# =============================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# Pick the Python / alembic binary from the venv if present, else PATH
if [ -f ".venv/bin/python" ]; then
  PYTHON=".venv/bin/python"
elif [ -f "../.venv/bin/python" ]; then
  PYTHON="../.venv/bin/python"
else
  PYTHON="python"
fi

echo ""
echo "======================================================"
echo "  Fixora — Database Migration Setup"
echo "======================================================"

# Confirm .env exists
if [ ! -f ".env" ]; then
  echo ""
  echo "ERROR: backend/.env not found."
  echo "Copy backend/.env.example to backend/.env and fill in DATABASE_URL."
  exit 1
fi

# Check DATABASE_URL is set and not empty
DB_URL="$(grep -E '^DATABASE_URL=' .env | head -1 | cut -d= -f2- | tr -d '[:space:]')"
if [ -z "$DB_URL" ]; then
  echo ""
  echo "ERROR: DATABASE_URL is not set in backend/.env."
  echo "Add your PostgreSQL connection URI before running migrations."
  exit 1
fi

echo ""
echo "Current migration state:"
"$PYTHON" -m alembic -c alembic.ini current 2>&1 || true

echo ""
echo "Applying migrations to head…"
"$PYTHON" -m alembic -c alembic.ini upgrade head

echo ""
echo "Migration complete. Current state:"
"$PYTHON" -m alembic -c alembic.ini current

echo ""
echo "✅  Database is up to date."
echo ""
echo "Next steps:"
echo "  • Start backend:  cd backend && $PYTHON -m uvicorn app.main:app --reload --port 8000"
echo "  • Health check:   curl http://localhost:8000/health"
echo ""

