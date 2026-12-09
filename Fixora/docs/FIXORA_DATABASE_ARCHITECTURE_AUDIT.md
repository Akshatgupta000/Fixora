# FIXORA — DATABASE ARCHITECTURE & CONNECTION AUDIT

**Audit Type:** Read-only inspection of source code, configuration, Alembic setup, and active local database connection.

---

## 1. Verified Current Architecture

- **ORM & Session Management:** [session.py](file:///D:/Capstone/Fixora/Fixora/backend/app/database/session.py) creates a single SQLAlchemy `engine` from `settings.DATABASE_URL` and exposes `SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)` and `get_db()`.
- **Driver:** `postgresql+psycopg` (psycopg v3 binary) for PostgreSQL; SQLite is also supported for tests (`check_same_thread=False`).
- **Connection Pooling (`session.py:11-22`):**
  - `pool_pre_ping=True`
  - For non-SQLite databases (PostgreSQL): `pool_size=5`, `max_overflow=10`, `pool_recycle=300` (5 minutes).
- **Configuration & Precedence ([config.py](file:///D:/Capstone/Fixora/Fixora/backend/app/core/config.py)):**
  - Uses `pydantic_settings.BaseSettings` with `env_file=(str(_BACKEND_DIR / ".env"), ".env")`.
  - Process environment variables take precedence over `backend/.env`, which takes precedence over class defaults.
  - `normalize_database_url` automatically rewrites `postgres://` and `postgresql://` URIs to `postgresql+psycopg://`.
- **Migrations:** Alembic (`backend/alembic.ini`, `backend/migrations/env.py`) runs against `get_settings().DATABASE_URL`; current head is `4ebc41619f5b`.

---

## 2. Actual Active Database Target & Evidence

Verified via a read-only SQLAlchemy connection using `get_settings().DATABASE_URL`:
- **Driver:** `postgresql+psycopg`
- **Host:** `localhost`
- **Port:** `5432`
- **Database Name:** `fixora`
- **Server Version:** `PostgreSQL 16.16, compiled by Visual C++ build 1944, 64-bit`
- **Target Classification:** **Local PostgreSQL 16** (not remote Supabase).

---

## 3. Local vs. Supabase Responsibilities & Environment Separation

- **Local Development:** Uses local PostgreSQL 16 (`localhost:5432/fixora`) configured in `backend/.env` with `APP_ENV=local`.
- **Production / Hosted (Supabase):** [`.env.example`](file:///D:/Capstone/Fixora/Fixora/backend/.env.example#L10-L12) documents a remote PostgreSQL URI format (`postgresql+psycopg://USER:PASSWORD@HOST:5432/postgres?sslmode=require`) for hosted/Supabase deployments.
- **Environment Separation:** Local development and production are completely separated by `DATABASE_URL` and `APP_ENV`. Non-local `APP_ENV` values are guarded by `validate_production_security` in `backend/app/core/config.py` against `AUTH_DISABLED=True` or weak/default `SECRET_KEY`.

---

## 4. Current Configuration Flow

```text
Process Env Vars  ──(highest priority)──▶  Settings (config.py)
backend/.env      ──(dev config)──────▶  normalize_database_url()
Class Defaults    ──(fallback)────────▶  engine = create_engine(DATABASE_URL)
                                           └─▶ SessionLocal / get_db() & Alembic
```

---

## 5. Teammate Database Access Options Supported by the Code

**No code changes are required** for either option—everything is controlled by `backend/.env`:

1. **Each teammate runs their own local PostgreSQL 16:**
   - Install PostgreSQL 16, create a `fixora` database, set `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/fixora` in `backend/.env`, and run `alembic upgrade head`.
2. **Multiple teammates connect to one shared remote PostgreSQL (e.g., Supabase):**
   - Each teammate sets `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:PORT/DBNAME?sslmode=require` in their local `backend/.env`.
   - **Pooling & Migration Concerns:**
     - With `pool_size=5, max_overflow=10`, each running backend instance can open up to 15 connections; if using Supabase Transaction/Session Pooler (`pgbouncer` on port `6543`), prepared statements or high connection counts should be monitored.
     - Only **one** teammate/CI process should run `alembic upgrade head` at a time to avoid concurrent DDL lock contention.
     - Teammates should **not** share the production Supabase database for active development/testing; use a separate staging/dev project if sharing remotely.

---

## 6. Recommended Safest Arrangement for Shared Development

- **Recommended:** Each teammate runs **local PostgreSQL 16** (`localhost:5432/fixora`) for daily development and `pytest` (which uses in-memory SQLite), and optionally connects to a **dedicated staging/dev Supabase instance** (separate from production) when shared seed data is needed.
- **Configuration:** Copy `backend/.env.example` to `backend/.env`, set `APP_ENV=local`, `DATABASE_URL`, and `AI_PROVIDER` (`mock` or personal API key). Never commit `backend/.env`.
