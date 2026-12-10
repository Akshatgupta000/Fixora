<#
.SYNOPSIS
    Fixora - safe one-command local launcher for Windows PowerShell.

.DESCRIPTION
    Safely validates and starts Fixora using the existing local environment:
      1. Verifies the existing project-root .venv and backend/.env (never modifies .env files)
      2. Checks for inherited PowerShell DATABASE_URL overrides
      3. Checks that ports 8000 (backend) and 5174 (frontend) are free without killing existing processes
      4. Validates effective DATABASE_URL via get_settings() (postgresql+psycopg, localhost:5432, db=fixora, user=fixora)
      5. Performs a read-only SELECT 1 check against local PostgreSQL
      6. Runs Alembic migrations (alembic upgrade head)
      7. Starts FastAPI backend on http://localhost:8000 and verifies /health
      8. Starts Vite React frontend on http://localhost:5174 (Ctrl+C stops both cleanly)

    Run from the project root:
      .\run_all.ps1
      .\run_all.ps1 -ReinstallDeps
#>

[CmdletBinding()]
param(
    [switch]$ReinstallDeps
)

$ErrorActionPreference = "Stop"

$ProjectRoot = $PSScriptRoot
$BackendDir  = Join-Path $ProjectRoot "backend"
$FrontendDir = Join-Path $ProjectRoot "frontend"
$VenvDir     = Join-Path $ProjectRoot ".venv"
$VenvPython  = Join-Path $VenvDir "Scripts\python.exe"
$BackendEnv  = Join-Path $BackendDir ".env"

# ---------- 1. Virtual environment & env file checks (read-only) ----------
if (-not (Test-Path $VenvPython)) {
    throw "Project virtual environment not found at $VenvPython. Create or restore the root .venv before running .\run_all.ps1."
}

if (-not (Test-Path $BackendEnv)) {
    throw "Missing $BackendEnv. Create backend\.env configured for local PostgreSQL (postgresql+psycopg://fixora:<password>@localhost:5432/fixora). This script will never create or overwrite .env files."
}

if ($env:DATABASE_URL) {
    Write-Host "WARNING: An inherited PowerShell DATABASE_URL environment variable is set and overrides .env files." -ForegroundColor Yellow
}

# Optional explicit dependency reinstall (never automatic)
if ($ReinstallDeps) {
    Write-Host "Reinstalling backend dependencies into .venv..." -ForegroundColor Cyan
    & $VenvPython -m pip install -e $BackendDir
    if ($LASTEXITCODE -ne 0) { throw "Failed to install backend dependencies." }

    if (Test-Path (Join-Path $FrontendDir "package-lock.json")) {
        Write-Host "Reinstalling frontend dependencies..." -ForegroundColor Cyan
        Push-Location $FrontendDir
        try {
            npm ci
            if ($LASTEXITCODE -ne 0) { throw "Failed to install frontend dependencies." }
        } finally {
            Pop-Location
        }
    }
}

$uvicornCheck = & $VenvPython -c "import uvicorn, alembic; print('OK')" 2>$null
if ($LASTEXITCODE -ne 0 -or $uvicornCheck -ne "OK") {
    throw "Backend dependencies (uvicorn/alembic) are missing in .venv. Re-run with .\run_all.ps1 -ReinstallDeps."
}

if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    throw "Frontend node_modules not found in $FrontendDir. Run 'npm install' inside frontend\ or pass .\run_all.ps1 -ReinstallDeps."
}

# ---------- 2. Port availability checks (never kill unrelated processes) ----------
foreach ($port in @(8000, 5174)) {
    $listeners = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($listeners) {
        $details = @()
        foreach ($conn in $listeners) {
            $owner = Get-Process -Id $conn.OwningProcess -ErrorAction SilentlyContinue
            $procName = if ($owner) { $owner.ProcessName } else { "unknown" }
            $details += "$procName (PID $($conn.OwningProcess))"
        }
        $summary = ($details | Select-Object -Unique) -join ", "
        throw "Port $port is already in use by: $summary. Stop that process manually and re-run .\run_all.ps1."
    }
}

# ---------- 3. Validate local PostgreSQL configuration via get_settings() ----------
Write-Host "Validating local PostgreSQL configuration..." -ForegroundColor Cyan
$validateScript = @"
import sys
from urllib.parse import urlparse
from sqlalchemy import create_engine, text
from app.core.config import get_settings

settings = get_settings()
raw_url = settings.DATABASE_URL
parsed = urlparse(raw_url)
driver = parsed.scheme or ""
host = parsed.hostname or ""
port = parsed.port or 5432
dbname = (parsed.path or "").lstrip("/")
username = parsed.username or ""

if driver != "postgresql+psycopg":
    print(f"ABORT: Invalid driver '{driver}'. Expected 'postgresql+psycopg'.")
    sys.exit(1)
if host not in ("localhost", "127.0.0.1"):
    print(f"ABORT: Non-local host '{host}'. Refusing to connect.")
    sys.exit(1)
if port != 5432:
    print(f"ABORT: Invalid port '{port}'. Expected 5432.")
    sys.exit(1)
if dbname != "fixora":
    print(f"ABORT: Invalid database '{dbname}'. Expected 'fixora'.")
    sys.exit(1)
if username != "fixora":
    print(f"ABORT: Invalid username '{username}'. Expected 'fixora'.")
    sys.exit(1)

print(f"Config verified: driver={driver} host={host} port={port} db={dbname} user={username}")

engine = create_engine(raw_url, pool_pre_ping=True)
with engine.connect() as conn:
    val = conn.execute(text("SELECT 1")).scalar_one()
    if val != 1:
        print("ABORT: SELECT 1 check returned unexpected result.")
        sys.exit(1)
print("Local PostgreSQL SELECT 1 check passed.")
"@

Push-Location $BackendDir
try {
    $validateScript | & $VenvPython -
    if ($LASTEXITCODE -ne 0) {
        throw "Local PostgreSQL validation or connection check failed. Ensure PostgreSQL 16 is running on localhost:5432 with database 'fixora' and user 'fixora'."
    }
} finally {
    Pop-Location
}

# ---------- 4. Database migrations ----------
Write-Host "Running Alembic migrations against local PostgreSQL..." -ForegroundColor Cyan
Push-Location $BackendDir
try {
    & $VenvPython -m alembic -c alembic.ini upgrade head
    if ($LASTEXITCODE -ne 0) { throw "Alembic migrations failed." }
} finally {
    Pop-Location
}

# ---------- 5. Start FastAPI backend ----------
$BackendOutLog = Join-Path $ProjectRoot "backend.log"
$BackendErrLog = Join-Path $ProjectRoot "backend.err.log"
$backendProc = $null

try {
    Write-Host "Starting FastAPI backend on http://localhost:8000 ..." -ForegroundColor Cyan
    $backendProc = Start-Process -FilePath $VenvPython `
        -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
        -WorkingDirectory $BackendDir `
        -RedirectStandardOutput $BackendOutLog `
        -RedirectStandardError $BackendErrLog `
        -NoNewWindow `
        -PassThru

    $backendReady = $false
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Seconds 1
        if ($backendProc.HasExited) {
            Write-Host "Backend exited unexpectedly. Check $BackendErrLog for details." -ForegroundColor Red
            if (Test-Path $BackendErrLog) { Get-Content $BackendErrLog -Tail 30 }
            if (Test-Path $BackendOutLog) { Get-Content $BackendOutLog -Tail 20 }
            throw "FastAPI backend failed to start."
        }
        try {
            $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2
            if ($health.status -eq "ok") {
                $backendReady = $true
                break
            }
        } catch {
            # Still starting up
        }
    }

    if (-not $backendReady) {
        if (Test-Path $BackendErrLog) { Get-Content $BackendErrLog -Tail 30 }
        throw "Backend did not pass /health within 20s. Check $BackendErrLog and $BackendOutLog."
    }

    Write-Host "Backend running (PID $($backendProc.Id)) -> http://localhost:8000 (API docs: http://localhost:8000/api/docs)" -ForegroundColor Green

    # ---------- 6. Frontend dev server ----------
    Push-Location $FrontendDir
    try {
        Write-Host "Starting frontend dev server on http://localhost:5174 ..." -ForegroundColor Green
        Write-Host "Press Ctrl+C to stop both frontend and backend servers." -ForegroundColor DarkGray
        npm run dev
    } finally {
        Pop-Location
    }
} finally {
    if ($backendProc -and -not $backendProc.HasExited) {
        Write-Host "Stopping FastAPI backend (PID $($backendProc.Id))..." -ForegroundColor Yellow
        Stop-Process -Id $backendProc.Id -Force -ErrorAction SilentlyContinue
    }
}
