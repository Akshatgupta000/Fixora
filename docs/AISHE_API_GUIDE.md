# AISHE Directory API Guide

Base prefix: `/api/v1/aishe` (router file: `backend/app/api/v1/aishe.py`, schemas: `backend/app/schemas/aishe.py`).

All endpoints are **read-only**. Bulk ingestion is handled exclusively by `app.scripts.import_aishe`.

---

## Public Endpoints

### 1. `GET /api/v1/aishe/stats`

Returns aggregate directory counts and the timestamp of the latest completed import batch.

**Example Response (`200 OK`):**
```json
{
  "total_universities": 1440,
  "total_colleges": 54333,
  "states_covered": 36,
  "unmatched_colleges": 90,
  "last_import": "2026-11-30T17:32:00Z"
}
```

### 2. `GET /api/v1/aishe/universities`

Paginated, filterable list of AISHE universities.

**Query Parameters:**
- `page` (int, default `1`, min `1`)
- `page_size` (int, default `20`, min `1`, max `100`)
- `search` (string, optional) — case-insensitive match on `name` or `aishe_code`
- `state` (string, optional) — case-insensitive substring match on `state`
- `university_type` (string, optional) — case-insensitive substring match on `university_type`

### 3. `GET /api/v1/aishe/universities/{aishe_code}`

Returns full metadata (`AISHEUniversityOut`) for a single university (case-insensitive `aishe_code`, e.g. `U-0496`). Returns `404` if not found.

### 4. `GET /api/v1/aishe/colleges`

Paginated, filterable list of AISHE colleges.

**Query Parameters:**
- `page` (int, default `1`, min `1`)
- `page_size` (int, default `20`, min `1`, max `100`)
- `search` (string, optional) — case-insensitive match on `name` or `aishe_code`
- `state` (string, optional) — case-insensitive substring match on `state`
- `district` (string, optional) — case-insensitive substring match on `district`
- `parent_relationship_status` (string, optional) — exact status enum (`MATCHED`, `MISSING_PARENT_CODE`, `INVALID_PARENT_CODE`, `UNIVERSITY_NOT_FOUND`, `UNIVERSITY_NAME_MISMATCH`, `NEEDS_REVIEW`)
- `management` (string, optional) — case-insensitive substring match on `management`

### 5. `GET /api/v1/aishe/colleges/{aishe_code}`

Returns full metadata (`AISHECollegeOut`) for a single college (e.g. `C-59634`). Returns `404` if not found.

---

## Officer / Admin Endpoints

Require a valid Bearer JWT belonging to a user with role `officer` or `admin` (`require_officer_or_admin` dependency). Unauthenticated requests return `401`; non-officer/non-admin users return `403`.

### 6. `GET /api/v1/aishe/import/batches`

Paginated list of ETL import batch records (`DataImportBatchOut`).

**Query Parameters:** `page`, `page_size`, `dataset_name`, `import_status`.

### 7. `GET /api/v1/aishe/import/quality-issues`

Paginated list of data quality issues (`DataQualityIssueOut`) discovered during import.

**Query Parameters:** `page`, `page_size`, `resolution_status`, `dataset_type`, `severity`, `import_batch_id`.
