#!/usr/bin/env bash
# -------------------------------------------------
#  fixora‑only‑git‑setup.sh
# -------------------------------------------------
#  1️⃣ Initialise a new Git repo (if none exists)
#  2️⃣ Add a .gitignore that excludes all build artefacts
#  3️⃣ Make an initial commit with every file present
#  4️⃣ Remove generated files from the index (they stay on disk)
#  5️⃣ Commit the clean‑up
#  6️⃣ (Optional) push to a remote you provide
# -------------------------------------------------

set -euo pipefail
cd "$(dirname "$0")"   # run from the repo root (where this script lives)

# -------------------------------------------------
# 1️⃣ If this folder isn’t a Git repo yet, initialise it
# -------------------------------------------------
if ! git rev-parse --git-dir >/dev/null 2>&1; then
  echo "🔧 Initialising a new Git repository…"
  git init
else
  echo "ℹ️  Git repository already exists."
fi

# -------------------------------------------------
# 2️⃣ Create / overwrite .gitignore
# -------------------------------------------------
cat > .gitignore <<'EOF'
# Python / virtual‑env artefacts
.venv/
__pycache__/
*.py[cod]
*.pyo
*.pyd
*.egg-info/
*.egg
*.dist-info/

# Environment files
.env
.env.*

# Log / runtime files
backend.log
*.log

# SQLite DB (generated locally)
backend/fixora.db
*.sqlite3

# Vite / Node artefacts
node_modules/
dist/
.vite/
npm-debug.log*
yarn-debug.log*
yarn-error.log*

# IDE / editor artefacts
.idea/
.vscode/
*.sublime-workspace
*.sublime-project

# Images / screenshots that are not source files
screenshots/
*.png
*.jpg
*.jpeg
*.gif

# Misc documentation that is generated
MIGRATION_REPORT.md
EOF

git add .gitignore

# -------------------------------------------------
# 3️⃣ Add everything that currently exists (including the files we’ll later delete)
# -------------------------------------------------
git add .

# -------------------------------------------------
# 4️⃣ First commit – the “raw” snapshot of the whole folder
# -------------------------------------------------
git commit -m "🗂️ Initial commit – full Fixora workspace (including generated artefacts)"

# -------------------------------------------------
# 5️⃣ Remove unwanted artefacts from the *index* (they stay on disk)
# -------------------------------------------------
# (If a path does not exist, git rm will fail – we silence the error with || true)
git rm -r --cached .venv               2>/dev/null || true
git rm -r --cached backend.log         2>/dev/null || true
git rm -r --cached .env                2>/dev/null || true
git rm -r --cached screenshots          2>/dev/null || true
git rm -r --cached MIGRATION_REPORT.md 2>/dev/null || true
git rm -r --cached frontend/node_modules 2>/dev/null || true
git rm -r --cached frontend/dist      2>/dev/null || true
git rm -r --cached frontend/.vite     2>/dev/null || true

# -------------------------------------------------
# 6️⃣ Second commit – records the clean‑up
# -------------------------------------------------
git commit -m "🧹 Clean repo – keep only source files, drop generated artefacts"

# -------------------------------------------------
# 7️⃣ (Optional) Push to a remote
# -------------------------------------------------
if [[ "${1:-}" == "--push" ]]; then
  # You must supply the remote URL as the second argument, e.g.
  #   ./fixora-only-git-setup.sh --push git@github.com:your‑user/fixora.git
  REMOTE_URL="${2:-}"
  if [[ -z "$REMOTE_URL" ]]; then
    echo "⚠️  No remote URL supplied. Usage:"
    echo "   $0 --push <remote‑url>"
    exit 1
  fi
  echo "🚀 Adding remote ‘origin’ → $REMOTE_URL"
  git remote add origin "$REMOTE_URL"
  echo "📤 Pushing master (or main) to remote…"
  # Use the branch name you prefer – here we use ‘main’
  git branch -M main
  git push -u origin main
  echo "✅ Push complete."
else
  echo "✅ Repository set up locally. If you later want to push, run:"
  echo "   git remote add origin <your‑remote‑url>"
  echo "   git push -u origin main"
fi

echo "🎉 All done – the repository now contains only the essential Fixora source."