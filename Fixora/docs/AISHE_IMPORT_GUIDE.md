# AISHE Import Guide

This guide explains how to run, validate, and troubleshoot the AISHE ETL pipeline (`backend/app/scripts/import_aishe.py`).

---

## Prerequisites

1. **Local PostgreSQL 16** running on `localhost:5432`, database `fixora`, user `fixora`.
2. **Alembic migrations applied** up to head (`7c304870ab20` or later):
   ```powershell
   Set-Location D:\Capstone\Fix\Fixora\Fixora\backend
   ..\.venv\Scripts\alembic.exe upgrade head
   ```
3. **Excel data files present** under `data/aishe/universities/` and `data/aishe/colleges/`.
4. **`openpyxl` installed** in the project `.venv`.

---

## Safety Guard

Before opening a database session, `import_aishe.py` parses `DATABASE_URL` from `app.core.config.get_settings()` (without printing credentials) and **aborts immediately** unless:

- Driver is `postgresql+psycopg` (or `postgresql+asyncpg` / `postgresql`)
- Host is `localhost` or `127.0.0.1`
- Database is `fixora`
- Username is `fixora`

---

## Usage

Run all commands from the `backend/` directory using the project `.venv`:

### 1. Dry-Run (No Database Writes)

```powershell
Set-Location D:\Capstone\Fix\Fixora\Fixora\backend
..\.venv\Scripts\python.exe -m app.scripts.import_aishe --dry-run
```

You can also target a single dataset:

```powershell
..\.venv\Scripts\python.exe -m app.scripts.import_aishe --dry-run --source universities
..\.venv\Scripts\python.exe -m app.scripts.import_aishe --dry-run --source colleges
```

### 2. Live Import

Import universities first (so parent `aishe_universities.id` lookups succeed for colleges), or run `--source all`:

```powershell
Set-Location D:\Capstone\Fix\Fixora\Fixora\backend
..\.venv\Scripts\python.exe -m app.scripts.import_aishe --source all
```

### 3. Idempotency

Re-running `import_aishe.py` is safe:
- Existing `aishe_universities` and `aishe_colleges` are matched by `aishe_code` and updated in-place.
- Existing `data_quality_issues` for `(record_identifier, issue_type)` are deduplicated so repeated runs do not create duplicate open issues.
- Each run creates a new `data_import_batches` audit record.

---

## Troubleshooting

- **`Permission denied (0x0000271D/10013)` connecting to `127.0.0.1:5432`**: Ensure PostgreSQL service is running and that the command is not blocked by a network-restricted sandbox.
- **`openpyxl is required`**: Install via `.\.venv\Scripts\pip.exe install openpyxl`.
- **Missing parent university links**: Run `--source universities` before `--source colleges` so `aishe_universities` is populated first.
