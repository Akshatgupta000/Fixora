# AISHE Data Dictionary

This document describes the canonical AISHE reference tables added to Fixora and how columns map from the source Excel workbooks in `data/aishe/`.

---

## 1. `aishe_universities`

Canonical Indian University directory imported from the 10 category workbooks under `data/aishe/universities/`.

| Column | Type | Nullable | Constraints / Index | Source Column (`University-*.xlsx`, header row 3) |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | No | PK, auto-increment | — |
| `aishe_code` | `VARCHAR(32)` | No | Unique, Indexed, non-empty | `Aishe Code` (normalized uppercase, e.g. `U-0496`) |
| `name` | `VARCHAR(500)` | No | Indexed | `Name` |
| `state` | `VARCHAR(120)` | Yes | Indexed, composite `(state, district)` | `State` |
| `district` | `VARCHAR(120)` | Yes | Indexed, composite `(state, district)` | `District` |
| `website` | `VARCHAR(500)` | Yes | — | `Website` |
| `establishment_year` | `INTEGER` | Yes | `1700 <= year <= 2100` or `NULL` | `Year Of Establishment` |
| `location` | `VARCHAR(50)` | Yes | — | `Location` (`Urban` / `Rural`) |
| `university_type` | `VARCHAR(120)` | Yes | Indexed | Derived from workbook filename (10 AISHE categories) |
| `source_file` | `VARCHAR(255)` | Yes | — | Source `.xlsx` filename |
| `source_dataset` | `VARCHAR(120)` | Yes | — | `"aishe_universities"` |
| `source_record` | `JSON` | Yes | — | Raw row key/value snapshot |
| `created_at` | `TIMESTAMPTZ` | Yes | Server default `now()` | — |
| `updated_at` | `TIMESTAMPTZ` | Yes | Server default `now()`, on-update | — |

---

## 2. `aishe_colleges`

Canonical Indian College directory imported from `data/aishe/colleges/AISHE_University_College_Reconciliation_Audit.xlsx` (sheet `College_Row_Audit`).

| Column | Type | Nullable | Constraints / Index | Source Column (`College_Row_Audit`) |
| :--- | :--- | :--- | :--- | :--- |
| `id` | `INTEGER` | No | PK, auto-increment | — |
| `aishe_code` | `VARCHAR(32)` | No | Unique, Indexed, non-empty | `aishe_code` (normalized uppercase, e.g. `C-59634`) |
| `name` | `VARCHAR(500)` | No | Indexed | `Name` |
| `state` | `VARCHAR(120)` | Yes | Indexed, composite `(state, district)` | `State` |
| `district` | `VARCHAR(120)` | Yes | Indexed, composite `(state, district)` | `District` |
| `website` | `VARCHAR(500)` | Yes | — | `Website` |
| `establishment_year` | `INTEGER` | Yes | `1700 <= year <= 2100` or `NULL` | `Year Of Establishment` |
| `location` | `VARCHAR(50)` | Yes | — | `Location` |
| `management` | `VARCHAR(120)` | Yes | Indexed | `management` |
| `college_type` | `VARCHAR(120)` | Yes | Indexed | `College Type` |
| `reported_university_code` | `VARCHAR(64)` | Yes | Indexed | `university_aishe_code` |
| `reported_university_name` | `VARCHAR(500)` | Yes | — | `university_name` |
| `reported_university_type` | `VARCHAR(120)` | Yes | — | `university_type` |
| `parent_university_id` | `INTEGER` | Yes | FK → `aishe_universities.id` (`ON DELETE SET NULL`), Indexed | Resolved via `aishe_code` lookup |
| `parent_relationship_status` | `VARCHAR(50)` | No | Indexed, Check enum | Derived from `parent_code_status` & `university_name_check` |
| `source_file` | `VARCHAR(255)` | Yes | — | `source_file` |
| `source_dataset` | `VARCHAR(120)` | Yes | — | `"aishe_colleges"` |
| `source_record` | `JSON` | Yes | — | `NULL` (omitted for college bulk size) |
| `created_at` | `TIMESTAMPTZ` | Yes | Server default `now()` | — |
| `updated_at` | `TIMESTAMPTZ` | Yes | Server default `now()`, on-update | — |

### `parent_relationship_status` Enum Values

- `MATCHED` — Valid parent code matched to `aishe_universities` and university name check passed.
- `MISSING_PARENT_CODE` — Blank parent university code in source data.
- `INVALID_PARENT_CODE` — Malformed parent code (e.g., `U-`).
- `UNIVERSITY_NOT_FOUND` — Parent code present but not found in `aishe_universities`.
- `UNIVERSITY_NAME_MISMATCH` — Parent code matched an existing university, but `university_name_check == NAME MISMATCH`.
- `NEEDS_REVIEW` — Fallback status requiring manual review.

---

## 3. `data_import_batches`

Tracks each ETL execution per dataset/file.

- Key columns: `id`, `dataset_name`, `source_file`, `total_records`, `inserted_records`, `updated_records`, `skipped_records`, `failed_records`, `import_status` (`pending`, `running`, `completed`, `completed_with_errors`, `failed`), `started_at`, `completed_at`, `error_summary`, `created_at`.

---

## 4. `data_quality_issues`

Logs anomalies detected during college reconciliation and import.

- Key columns: `id`, `dataset_type`, `record_identifier` (e.g., college `aishe_code`), `issue_type`, `severity` (`info`, `warning`, `error`, `critical`), `description`, `source_value`, `suggested_value`, `resolution_status` (`open`, `in_review`, `resolved`, `ignored`), `resolved_by` (FK → `users.id`), `resolved_at`, `import_batch_id` (FK → `data_import_batches.id`), `created_at`.

---

## 5. `organizations` Integration Columns

The operational `organizations` table retains its existing schema and gains two nullable foreign keys:

- `aishe_university_id` → `aishe_universities.id` (FK `fk_organizations_aishe_university_id`, `ON DELETE SET NULL`)
- `aishe_college_id` → `aishe_colleges.id` (FK `fk_organizations_aishe_college_id`, `ON DELETE SET NULL`)
