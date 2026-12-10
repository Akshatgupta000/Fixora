# 09 — AISHE & University Intelligence System

## 1. Official AISHE Dataset & Verified Local Counts
- **Data Directory**: `data/aishe/`
- **ETL Script**: `backend/app/scripts/import_aishe.py` (uses `openpyxl`, verifies local PostgreSQL before connecting, supports `--dry-run`, logs `DataImportBatch` and `DataQualityIssue` records).
- **Verified Local PostgreSQL Counts**:
  - `aishe_universities`: **1,440** rows (includes `U-0379` — *Lovely Professional University*, Punjab, Kapurthala, State Private University, Est. 2005)
  - `aishe_colleges`: **54,333** rows (linked via `parent_university_id` and `parent_relationship_status`)

## 2. AISHE vs Partner Organizations (Strict Separation)
- **AISHE Directory (`aishe_universities`, `aishe_colleges`)**: Read-only official reference catalog confirming institution identity, code, state, district, type, and website.
- **Partner Organizations (`organizations`)**: Registered, active Fixora collaborators with explicit `verified_status`, contact details, capacity, and capability records.
- **Database Link & Duplicate Prevention**:
  - `organizations.aishe_university_id` -> `aishe_universities.id` (`ON DELETE SET NULL`)
  - `organizations.aishe_college_id` -> `aishe_colleges.id` (`ON DELETE SET NULL`)
  - `ck_organizations_single_aishe_link` prevents linking both a university and a college to one organization.
  - Partial unique indexes `uq_organizations_aishe_university_id` and `uq_organizations_aishe_college_id` prevent duplicate partner registrations for the same AISHE institution (returning `409 Conflict` unless `idempotent=True`).

## 3. Registration, Verification & Capability Lifecycle
1. **Discovery**: Admin searches AISHE Universities in `Universities.tsx` (`AISHE Universities` tab) and clicks a card to open the **AISHE University Detail Modal**.
2. **Registration**: Clicking **Register as Partner** prefills official AISHE fields and submits `POST /api/v1/organizations/from-aishe/{aishe_id}`. Initial status is `PENDING_VERIFICATION` (or `DRAFT`). No fictional capabilities are auto-generated.
3. **Capability Management**: Admin adds genuine `UniversityDepartment`, `FacultyProfile`, `Laboratory` (each tagged with `source="organization_profile"` and `verification_status="PENDING"`), or `IndustryCapability` via `GET/POST/DELETE /api/v1/organizations/{id}/*`.
4. **Verification**: Admin reviews and updates status via `PATCH /api/v1/organizations/{id}/verification` (`DRAFT`, `PENDING_VERIFICATION`, `VERIFIED`, `REJECTED`, `SUSPENDED`), recording `verified_by_id`, `verified_at`, `verification_notes`, and an `AuditEvent`. Editing `areas_of_expertise` or `available_resources` on a `VERIFIED` org automatically triggers re-review (`PENDING_VERIFICATION`).

## 4. Safe Addition of New University Intelligence
- Never drop/truncate `aishe_universities` or `aishe_colleges`.
- Use `.\.venv\Scripts\python.exe -m app.scripts.import_aishe --dry-run` before committing dataset updates.
- Never infer laboratories, faculty, or research areas solely from an AISHE university name.
