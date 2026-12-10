# AISHE Dataset — All India Survey on Higher Education

This directory contains datasets sourced from the **All India Survey on Higher Education (AISHE)**, published by the Ministry of Education, Government of India.

AISHE is the primary national survey that collects data on institutions of higher education across India, covering universities, colleges, and standalone institutions.

---

## Folder Structure

```text
data/aishe/
├── README.md                           ← This file
├── universities/                       ← University-level datasets (11 files)
│   ├── All Universities AISHE Dashboard.xlsx
│   ├── University-Central Open University.xlsx
│   ├── University-Central University.xlsx
│   ├── University-Deemed University-Government.xlsx
│   ├── University-Deemed University-Government Aided.xlsx
│   ├── University-Deemed University-Private.xlsx
│   ├── University-Institute of National Importance.xlsx
│   ├── University-Institute under State Legislature Act.xlsx
│   ├── University-State Open University.xlsx
│   ├── University-State Private University.xlsx
│   └── University-State Public University.xlsx
├── colleges/                           ← College-level dataset
│   └── AISHE_University_College_Reconciliation_Audit.xlsx
└── reports/                            ← Audit outputs (generated, not source data)
    ├── aishe_audit_report.json
    └── AISHE_Data_Quality_Audit_Report.xlsx
```

---

## Data Source

- **Publisher:** Ministry of Education, Government of India
- **Survey:** All India Survey on Higher Education (AISHE)
- **Portal:** [https://aishe.gov.in](https://aishe.gov.in)

---

## University Dataset

### Overview

| Metric | Value |
|--------|-------|
| Total files | 11 (1 dashboard + 10 category) |
| Dashboard records | 1,362 |
| Category records (combined) | 1,440 |
| **Total unique universities** | **1,440** |
| Duplicate codes across categories | 0 |
| In categories but not dashboard | 78 |
| In dashboard but not categories | 0 |
| Name conflicts (dashboard vs category) | 21 |
| State conflicts | 0 |

### Column Schema (all files share the same 7 columns)

| Column | Description |
|--------|-------------|
| `Aishe Code` | Unique AISHE identifier (e.g., `U-0496`). Primary key. |
| `Name` | Institution name. |
| `State` | Indian state or union territory. |
| `District` | District within the state. |
| `Website` | Official website URL. Missing in 26 dashboard records; up to 18 in some categories. |
| `Year Of Establishment` | Founding year (integer). |
| `Location` | `Urban` or `Rural`. Missing in 2 dashboard records. |

### Category Breakdown

| Category | File | Records |
|----------|------|---------|
| Central Open University | `University-Central Open University.xlsx` | 1 |
| Central University | `University-Central University.xlsx` | 59 |
| Deemed University — Government | `University-Deemed University-Government.xlsx` | 43 |
| Deemed University — Government Aided | `University-Deemed University-Government Aided.xlsx` | 11 |
| Deemed University — Private | `University-Deemed University-Private.xlsx` | 103 |
| Institute of National Importance | `University-Institute of National Importance.xlsx` | 160 |
| Institute under State Legislature Act | `University-Institute under State Legislature Act.xlsx` | 6 |
| State Open University | `University-State Open University.xlsx` | 19 |
| State Private University | `University-State Private University.xlsx` | 546 |
| State Public University | `University-State Public University.xlsx` | 492 |
| **Total (categories)** | | **1,440** |

### File Format Notes

- **Dashboard file** (`All Universities AISHE Dashboard.xlsx`): Column headers are in row 1 (standard).
- **Category files**: Row 1 contains the category title, row 2 contains a timestamp (e.g., "As on Date: 29-11-2026 21:47:12"), and row 3 contains the actual column headers. When reading with pandas, use `header=2`.
- All files have a single worksheet named `University-`.

### Data Quality Observations

- **78 universities** exist in category files but are missing from the dashboard. These appear to be recently added institutions (codes U-1357 through U-1485+).
- **21 name conflicts** between the dashboard and category files — mostly renaming (e.g., `IIT Bombay` vs `IIT Mumbai`, `Dhirubhai Ambani Institute` → `Dhirubhai Ambani University`).
- **0 state conflicts** — all state values are consistent.
- **0 duplicate AISHE codes** within or across any file.
- Missing `Website` values: 37 total across all files. No other columns have missing values (except 2 missing `Location` in the dashboard).

---

## College Dataset

### Overview

| Metric | Value |
|--------|-------|
| File | `AISHE_University_College_Reconciliation_Audit.xlsx` |
| Main data sheet | `College_Row_Audit` |
| Total records | 54,333 |
| Total columns | 21 |
| Unique AISHE codes | 54,333 (zero duplicates) |
| States/UTs covered | 36 |
| Possible duplicate institutions (same name + state) | 228 |

### Worksheets

| Sheet | Records | Purpose |
|-------|---------|---------|
| `Summary` | 11 | High-level audit summary (Check / Result / Interpretation) |
| `Matched_Parent_Codes` | 535 | Successfully matched college→university parent codes |
| `Missing_Parent_Codes` | 52 | Colleges with no parent university code |
| `Invalid_Parent_Codes` | 7 | Colleges with malformed parent codes |
| `University_Name_Mismatches` | 31 | College-reported vs university-reported name differences |
| `College_Row_Audit` | 54,333 | Complete college dataset with audit columns |

### Column Schema (`College_Row_Audit`)

| Column | Type | Description | Missing |
|--------|------|-------------|---------|
| `aishe_code` | string | Unique AISHE code for the college | 0 |
| `Name` | string | College name | 0 |
| `State` | string | State or UT | 0 |
| `District` | string | District | 0 |
| `Website` | string | College website URL | 4,687 (8.6%) |
| `Year Of Establishment` | integer | Founding year (range: 1810–2026) | 917 (1.7%) |
| `Location` | string | Urban / Rural | 717 (1.3%) |
| `College Type` | string | Affiliated / Constituent / Autonomous / etc. | 0 |
| `management` | string | Management type (see below) | 275 (0.5%) |
| `university_aishe_code` | string | Parent university AISHE code | 52 (0.1%) |
| `university_name` | string | Parent university name (as reported by college) | 0 |
| `university_type` | string | University type | 0 |
| `source_file` | string | Original AISHE source file | 0 |
| `parent_code_status` | string | Audit status of parent code | 0 |
| `matched_university_aishe_code` | string | Verified parent code | 59 (0.1%) |
| `reference_university_name` | string | University name from university dataset | 59 (0.1%) |
| `reference_state` | string | University state from university dataset | 59 (0.1%) |
| `reference_district` | string | University district from university dataset | 59 (0.1%) |
| `reference_university_category` | string | University category from university dataset | 59 (0.1%) |
| `university_source_file` | string | University source file | 59 (0.1%) |
| `university_name_check` | string | Whether college's university name matches the reference | 0 |

### College Type Distribution

| College Type | Count |
|-------------|-------|
| Affiliated College | 49,744 |
| Constituent / University College | 2,628 |
| Recognized Center | 1,125 |
| Autonomous College | 583 |
| PG Center / Off-Campus Center | 252 |
| Other | 1 |

### Management Distribution

The column is named `management` (correctly spelled in this file).

| Management | Count |
|-----------|-------|
| Private Un-Aided | 37,509 |
| State Government | 6,898 |
| Private Aided (Government Aided) | 5,902 |
| University | 2,677 |
| Local Body | 673 |
| Central Government | 399 |
| *NULL* | 275 |

> [!NOTE]
> In some original AISHE source files, this column is named `Manegement` (misspelled). The reconciliation audit file has already corrected it to `management`. When importing, map the source column `Manegement` → database column `management`.

### Top 10 States by College Count

| State | Colleges |
|-------|----------|
| Uttar Pradesh | 9,219 |
| Maharashtra | 6,331 |
| Karnataka | 5,167 |
| Rajasthan | 4,759 |
| Madhya Pradesh | 3,551 |
| Gujarat | 3,304 |
| Tamil Nadu | 3,176 |
| Andhra Pradesh | 2,799 |
| Telangana | 2,280 |
| Odisha | 1,755 |

---

## Parent University Relationship

### Matching Results

| Metric | Value |
|--------|-------|
| University codes available | 1,440 |
| College records | 54,333 |
| Null parent code | 52 |
| Malformed parent code (e.g., `U-`) | 7 |
| Valid & matched to university | 54,274 (100% of valid codes) |
| Valid but unmatched | 0 |
| **Match rate** | **100%** (of well-formed codes) |

### Issues Requiring Manual Review

1. **52 colleges** have a NULL `university_aishe_code` — these have no parent university assignment.
2. **7 colleges** have a malformed code `U-` (empty suffix) — likely data entry errors.
3. **9 unique university name mismatches** — the college dataset reports a different university name than the university dataset for the same AISHE code. These appear to be cases where universities were renamed, merged, or reassigned:

| Code | College Says | University Dataset Says |
|------|-------------|------------------------|
| U-0219 | RAICHUR UNIVERSITY | Gulbarga University, Gulbarga |
| U-0270 | MADHYA PRADESH AYURVIGYAN VISHWAVIDHLAYA | Devi Ahilya Vishwavidyalaya, Indore |
| U-0524 | MAHAYOGI GURU GORAKHNATH AYUSH UNIVERSITY | UNIVERSITY OF LUCKNOW |
| U-0017 | Kakatiya University, Warangal | JNTU Hyderabad |
| U-0413 | Govind Guru Tribal University, Banswara | Mohan Lal Sukhadia University, Uaipur |
| U-0015 | JNTU Gurajada Vizianagaram | JNTU Kakinada |
| U-0562 | SOBAN SINGH JEENA UNIVERSITY | Kumaun University, Nainital |
| U-0135 | SARVAJANIK UNIVERSITY | Gujarat Technological University |
| U-0280 | Anna University, Chennai | Maharishi Mahesh Yogi Vedic Vishwavidyalaya |

> [!WARNING]
> Do **not** auto-correct these mismatches. They require manual verification — some may be legitimate university code reassignments, others may be data errors in the original AISHE survey.

---

## Missing Files

> [!WARNING]
> The file **`AISHE_India_Colleges_Consolidated.xlsx`** (originally requested for `colleges/`) was **not found**. The available college file is `AISHE_University_College_Reconciliation_Audit.xlsx`, which is a pre-audited reconciliation dataset containing the full college records plus audit columns.

---

## Audit Reports

The `reports/` directory contains generated audit artifacts:

| File | Description |
|------|-------------|
| `aishe_audit_report.json` | Full machine-readable audit results |
| `AISHE_Data_Quality_Audit_Report.xlsx` | Multi-sheet Excel report with breakdowns |

---

## Future Import Instructions

Once Fixora's backend import pipeline is designed:

1. **University import:** Read all 10 category files with `header=2` (skip the title and timestamp rows). Use `Aishe Code` as the primary key. Add the category name derived from the filename.
2. **College import:** Read the `College_Row_Audit` sheet. Use `aishe_code` as primary key. Map `university_aishe_code` as the foreign key to the university table.
3. **Deduplication:** Resolve the 228 possible college duplicates (same name + state but different AISHE codes) before or during import.
4. **Management mapping:** Map source `Manegement` / `management` → database `management`.
5. **Validation:** Skip or flag records with NULL/malformed parent codes (59 total).
6. **Name conflicts:** Decide which name to use for the 21 universities and 9 college parent-name mismatches.

> [!IMPORTANT]
> Do not modify backend models, database configuration, or migrations until the import strategy is approved.

---

## Notes

- All files are `.xlsx` (Office Open XML) format.
- University files range from ~17 KB to ~213 KB. The college file is ~7.5 MB.
- Establishment years range from 1810 to 2026 (universities) and 1810 to 2026 (colleges).
- The dataset covers 36 Indian states and union territories.
