# 11 — Testing, Quality Assurance & Known Issues

## Automated Test Suite (`backend/tests/`)
All backend tests run against an isolated in-memory SQLite database (`sqlite:///:memory:`) configured in `backend/tests/conftest.py` with `AI_PROVIDER=mock`.

### Test Files (13 Files)
| Test File | Coverage |
|---|---|
| `test_api.py` | Auth register/login/me/Laravel `$2y$` hash, feedback CRUD, comments, votes, AI analyze |
| `test_rbac_and_admin.py` | Active 2-role RBAC (`admin` vs `citizen`), admin user mgmt, inactive user rejection |
| `test_feedback_privacy.py` | Private feedback isolation on Map and AI Chat |
| `test_feedback_upload_and_map.py` | Image upload magic-byte validation, India geocoding/reverse-geocoding |
| `test_citizen_urgency.py` | Citizen-reported urgency preservation & priority scoring |
| `test_ai_analytics.py` | AI analytics generation, Gemini timeout fallback, job progress tracking |
| `test_jansamadhan.py` | Clustering, challenges, legacy matching, IRL-0..9 progression, impact calculation |
| `test_aishe_models.py`, `test_aishe_etl.py`, `test_aishe_api.py` | AISHE models, Excel/CSV ETL dry-run/import, paginated AISHE endpoints |
| `test_organizations_registration.py` | Partner registration (university + AISHE prefill, industry, startup, CSR) |
| `test_smart_matching.py` | 8-dimension Smart Matching, capability extraction, collaboration workflow, project creation, RBAC |
| `test_aishe_partner_integration.py` | LPU (`U-0379`) AISHE detail, AISHE->Partner registration, duplicate `409`, verification, capability CRUD, outreach discovery, `REJECTED`/`SUSPENDED` exclusion |

### Latest Verified Execution Results
- **Backend (`..\.venv\Scripts\python.exe -m pytest -q`)**: **57 passed, 1 failed**
  - **Pre-existing failure**: `tests/test_api.py::test_feedback_crud_comments_votes_and_ai` (line 130 expects `403` when citizen deletes their own feedback, receives `200`).
- **Frontend (`npm run build` -> `tsc && vite build`)**: **Passed** (`0` TypeScript errors, `1992` modules built in `13.00s`).
- **Manual Browser Testing**: Not executed in a live browser during this audit; all verification is from automated pytest suites, TypeScript/Vite builds, and read-only PostgreSQL inspection.

## Known Bugs, Discrepancies & Limitations
1. **Pre-existing Test Failure**: `test_api.py:130` expects `403` on citizen self-deletion of feedback, whereas the API allows owners to delete their own feedback (`200`).
2. **Legacy `README.md` Drift**: `README.md` still lists `Recharts` (not in `frontend/package.json`) and `4 integration tests` (there are 13 test files).
3. **Empty Local `organizations` Table**: Local PostgreSQL currently has `0` registered `organizations`, so Smart Matching returns `0` matches until an Admin registers & verifies institutions from AISHE or adds industry/startup partners.
4. **Non-Paginated `GET /api/v1/organizations`**: Returns a filtered list rather than a paginated envelope (sufficient now, will need pagination if partner count scales into thousands).
5. **Legacy Table Name `departaments`**: Existing spelling preserved in `models.py` for DB compatibility.
6. **Deferred User Roles**: `government_officer`, `university_admin`, `faculty`, `student`, and `industry_partner` exist in `UserRole` enum (`enums.py`) but are inactive; only `admin` and `citizen` are active.
