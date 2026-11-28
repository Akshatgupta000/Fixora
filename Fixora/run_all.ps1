<#
.SYNOPSIS
    Fixora - one-shot setup & run script for Windows PowerShell.

.DESCRIPTION
    Performs, in order:
      1. Create (or reuse) a Python virtual environment (.venv)
      2. Install backend dependencies (editable install) if needed
      3. Ensure a minimal backend\.env file exists
      4. Apply Alembic migrations (creates SQLite DB if configured)
      5. Start the FastAPI backend (uvicorn on http://localhost:8000)
      6. Install frontend dependencies if needed and start Vite (http://localhost:5174)

    Run from the project root:
      .\run_all.ps1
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

# ---------- 1. Virtual environment ----------
if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating virtual environment in .venv..." -ForegroundColor Cyan
    $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
    if (-not $pythonCmd) {
        throw "Python was not found on PATH. Please install Python 3.12+ and try again."
    }
    & $pythonCmd.Source -m venv $VenvDir
    if ($LASTEXITCODE -ne 0) { throw "Failed to create virtual environment." }
}

# ---------- 2. Backend dependencies ----------
$uvicornExe = Join-Path $VenvDir "Scripts\uvicorn.exe"
$alembicExe = Join-Path $VenvDir "Scripts\alembic.exe"
if ($ReinstallDeps -or -not (Test-Path $uvicornExe) -or -not (Test-Path $alembicExe)) {
    Write-Host "Installing backend dependencies (editable)..." -ForegroundColor Cyan
    & $VenvPython -m pip install --quiet --upgrade pip setuptools wheel
    if ($LASTEXITCODE -ne 0) { throw "Failed to upgrade pip/setuptools/wheel." }
    & $VenvPython -m pip install -e $BackendDir
    if ($LASTEXITCODE -ne 0) { throw "Failed to install backend dependencies." }
}

# ---------- 3. backend/.env setup ----------
$BackendEnv = Join-Path $BackendDir ".env"
if (-not (Test-Path $BackendEnv)) {
    Write-Host "Creating minimal backend\.env file..." -ForegroundColor Cyan
    $secretBytes = New-Object byte[] 32
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($secretBytes)
    $secretKey = ($secretBytes | ForEach-Object { $_.ToString("x2") }) -join ""

    @"
# Minimal environment for local development
SECRET_KEY=$secretKey
DATABASE_URL=sqlite:///./fixora.db
AUTH_DISABLED=False
CORS_ORIGINS=http://localhost:5174,http://localhost:5173,http://localhost:3000,http://127.0.0.1:5174,http://127.0.0.1:5173
AI_PROVIDER=mock
"@ | Set-Content -Path $BackendEnv -Encoding UTF8
}

# ---------- 4. Database migrations ----------
Write-Host "Running Alembic migrations..." -ForegroundColor Cyan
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

$existingListeners = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if ($existingListeners) {
    foreach ($conn in $existingListeners) {
        $ownerProc = Get-Process -Id $conn.OwningProcess -ErrorAction SilentlyContinue
        if ($ownerProc -and $ownerProc.ProcessName -match "^python") {
            Write-Host "Stopping existing backend process (PID $($ownerProc.Id)) on port 8000..." -ForegroundColor Yellow
            Stop-Process -Id $ownerProc.Id -Force -ErrorAction SilentlyContinue
        } elseif ($ownerProc) {
            throw "Port 8000 is already in use by $($ownerProc.ProcessName) (PID $($ownerProc.Id)). Stop it and re-run .\run_all.ps1."
        }
    }
    Start-Sleep -Seconds 1
}

Write-Host "Starting FastAPI backend on http://localhost:8000 ..." -ForegroundColor Cyan
$backendProc = Start-Process -FilePath $VenvPython `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000" `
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
        exit 1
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
    Write-Host "Backend did not pass /health within 20s. Check $BackendErrLog and $BackendOutLog." -ForegroundColor Red
    if (Test-Path $BackendErrLog) { Get-Content $BackendErrLog -Tail 30 }
    if (-not $backendProc.HasExited) { Stop-Process -Id $backendProc.Id -Force -ErrorAction SilentlyContinue }
    exit 1
}
Write-Host "Backend running (PID $($backendProc.Id)) -> http://localhost:8000 (API docs: http://localhost:8000/api/docs)" -ForegroundColor Green

# ---------- 6. Frontend setup & dev server ----------
try {
    Push-Location $FrontendDir
    try {
        if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
            Write-Host "Installing frontend npm dependencies..." -ForegroundColor Cyan
            if (Test-Path (Join-Path $FrontendDir "package-lock.json")) {
                npm ci
            } else {
                npm install
            }
            if ($LASTEXITCODE -ne 0) { throw "Failed to install frontend dependencies." }
        }

        Write-Host "Starting frontend dev server on http://localhost:5174 ..." -ForegroundColor Green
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
