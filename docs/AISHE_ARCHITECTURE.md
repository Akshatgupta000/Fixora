# AISHE Architecture

## Overview

AISHE (All India Survey on Higher Education) data is integrated into Fixora as a **read-only Indian university and college directory**, separate from the operational `Organization` model.

## Architecture Decision

```
AISHE Directory (read-only reference data)
    AISHEUniversity  →  aishe_universities table
    AISHECollege     →  aishe_colleges table

Operational Partners (editable by admins/users)
    Organization     →  organizations table
                         └─ aishe_university_id (optional FK → aishe_universities)
                         └─ aishe_college_id    (optional FK → aishe_colleges)
```

AISHE records are **never automatically** converted to Organizations. A human operator must explicitly link an Organization to its AISHE record.

## Data Flow

```
Excel files in data/aishe/
    ↓  (python -m app.scripts.import_aishe)
DataImportBatch (tracks each run)
    ↓
AISHEUniversity + AISHECollege records
    ↓  (parent matching by AISHE code)
parent_university_id set on AISHECollege
    ↓
DataQualityIssue (logs anomalies)
```

## Civic Problem → Partner Matching

```
Feedback (citizen report)
    ↓  AI analysis
InnovationChallenge
    ↓  matching_service.py
UniversityRecommendation (points to Organization)
IndustryRecommendation   (points to Organization)
```

The AISHE directory enriches Organizations with verified data (AISHE code, type, state) but the matching engine operates on `Organization` records which contain expertise areas, faculty, labs, etc.

## Tables Created by Migration 7c304870ab20

| Table | Purpose |
|-------|---------|
| `aishe_universities` | 1,000+ university records from AISHE |
| `aishe_colleges` | 40,000+ college records |
| `data_import_batches` | Tracks each ETL run |
| `data_quality_issues` | Anomalies and mismatches found during import |

## API Endpoints

| Endpoint | Auth | Purpose |
|----------|------|---------|
| `GET /api/v1/aishe/stats` | Public | Summary counts |
| `GET /api/v1/aishe/universities` | Public | Paginated list |
| `GET /api/v1/aishe/universities/{code}` | Public | Detail |
| `GET /api/v1/aishe/colleges` | Public | Paginated list |
| `GET /api/v1/aishe/colleges/{code}` | Public | Detail |
| `GET /api/v1/aishe/import/batches` | Admin | Import history |
| `GET /api/v1/aishe/import/quality-issues` | Admin | Data quality log |

## Parent Matching Logic

Colleges are matched to universities by AISHE code, not name:

| Status | Meaning |
|--------|---------|
| `MATCHED` | University found by code, FK set |
| `MISSING_PARENT_CODE` | College has no reported university code |
| `INVALID_PARENT_CODE` | Code format is invalid |
| `UNIVERSITY_NOT_FOUND` | Code valid but no matching university |
| `UNIVERSITY_NAME_MISMATCH` | University found but name differs — FK still set, flagged for review |
| `NEEDS_REVIEW` | Ambiguous — human review required |
