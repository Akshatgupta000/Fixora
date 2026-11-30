"""AISHE Data Import CLI Script.

Usage (run from backend/ directory):
    python -m app.scripts.import_aishe [--dry-run] [--source universities|colleges|all]

Safety:
  - Verifies that the active DATABASE_URL targets localhost / 127.0.0.1 before connecting.
  - Never prints credentials or the full connection URL.
  - Commits only when --dry-run is NOT specified.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

# ---------------------------------------------------------------------------
# Ensure backend/ is on the path when invoked as a module from that directory
# ---------------------------------------------------------------------------
_BACKEND_DIR = Path(__file__).resolve().parents[2]  # backend/app/scripts -> backend
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

# ---------------------------------------------------------------------------
# Check openpyxl before anything else
# ---------------------------------------------------------------------------
try:
    import openpyxl
except ImportError:
    print("ERROR: openpyxl is required. Install it: pip install openpyxl")
    sys.exit(1)

from sqlalchemy import create_engine, text, select, func
from sqlalchemy.orm import Session

# Project imports
from app.core.config import get_settings

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("aishe_import")

# ---------------------------------------------------------------------------
# Safety guard: abort if not local
# ---------------------------------------------------------------------------

def _get_safe_engine():
    """Load DATABASE_URL from settings, verify it targets localhost, return engine."""
    settings = get_settings()
    raw_url: str = settings.DATABASE_URL

    parsed = urlparse(raw_url)
    host = parsed.hostname or ""
    driver = parsed.scheme or ""
    dbname = (parsed.path or "").lstrip("/")
    username = parsed.username or ""
    port = parsed.port or 5432

    # Assertions
    if driver not in ("postgresql+psycopg", "postgresql+asyncpg", "postgresql"):
        log.error("ABORT: Unexpected driver '%s'. Expected postgresql+psycopg.", driver)
        sys.exit(1)

    if host not in ("localhost", "127.0.0.1"):
        log.error("ABORT: Database host is '%s' — not localhost. Refusing to run.", host)
        sys.exit(1)

    if dbname != "fixora":
        log.error("ABORT: Database name is '%s' — expected 'fixora'.", dbname)
        sys.exit(1)

    if username != "fixora":
        log.error("ABORT: Database user is '%s' — expected 'fixora'.", username)
        sys.exit(1)

    log.info(
        "DB verified: driver=%s host=%s port=%s db=%s user=%s",
        driver, host, port, dbname, username,
    )

    # Build a synchronous engine (use psycopg sync URL)
    sync_url = raw_url.replace("postgresql+asyncpg://", "postgresql+psycopg://")
    engine = create_engine(sync_url, pool_pre_ping=True)
    return engine


# ---------------------------------------------------------------------------
# Project root (data/ lives at the Fixora root, one level above backend/)
# ---------------------------------------------------------------------------
_PROJECT_ROOT = _BACKEND_DIR.parent  # Fixora/
_DATA_ROOT = _PROJECT_ROOT / "data" / "aishe"

# University category files mapping:  filename → university_type label
_UNIVERSITY_FILES = {
    "University-Central University.xlsx": "Central University",
    "University-Central Open University.xlsx": "Central Open University",
    "University-State Public University.xlsx": "State Public University",
    "University-State Private University.xlsx": "State Private University",
    "University-State Open University.xlsx": "State Open University",
    "University-Deemed University-Government.xlsx": "Deemed University-Government",
    "University-Deemed University-Government Aided.xlsx": "Deemed University-Government Aided",
    "University-Deemed University-Private.xlsx": "Deemed University-Private",
    "University-Institute of National Importance.xlsx": "Institute of National Importance",
    "University-Institute under State Legislature Act.xlsx": "Institute under State Legislature Act",
}

_COLLEGES_FILE = "colleges/AISHE_University_College_Reconciliation_Audit.xlsx"
_COLLEGES_SHEET = "College_Row_Audit"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _clean_str(val) -> Optional[str]:
    if val is None:
        return None
    s = str(val).strip()
    return s if s else None


def _clean_int(val) -> Optional[int]:
    if val is None:
        return None
    try:
        return int(str(val).strip())
    except (ValueError, TypeError):
        return None


def _read_sheet(path: Path, sheet_name=None, header_row=0) -> list[dict]:
    """Read an xlsx sheet into a list of dicts.
    header_row: 0-based index of the row containing column names.
    """
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb[sheet_name] if sheet_name else wb.active
    rows_iter = ws.iter_rows(values_only=True)

    # Skip rows before the header
    headers = None
    for i, row in enumerate(rows_iter):
        if i == header_row:
            headers = [str(c).strip() if c is not None else f"col_{i}" for i, c in enumerate(row)]
            break

    if headers is None:
        wb.close()
        return []

    records = []
    for row in rows_iter:
        record = {headers[i]: row[i] for i in range(min(len(headers), len(row)))}
        records.append(record)

    wb.close()
    return records


# ---------------------------------------------------------------------------
# University import
# ---------------------------------------------------------------------------

def import_universities(session: Session, dry_run: bool) -> dict:
    """Import all university category files. Returns summary dict."""
    from app.models.aishe import AISHEUniversity, DataImportBatch
    from app.models.enums import ImportStatus

    total_inserted = 0
    total_updated = 0
    total_skipped = 0
    total_failed = 0
    all_batches = []

    univ_dir = _DATA_ROOT / "universities"

    for filename, university_type in _UNIVERSITY_FILES.items():
        filepath = univ_dir / filename
        if not filepath.exists():
            log.warning("File not found, skipping: %s", filepath)
            continue

        log.info("Processing: %s", filename)
        # Category files have 2 header rows (title + date), data starts at row 3
        # row 0 = title, row 1 = date, row 2 = header, row 3+ = data
        records = _read_sheet(filepath, header_row=2)

        inserted = updated = skipped = failed = 0
        batch = DataImportBatch(
            dataset_name="aishe_universities",
            source_file=filename,
            total_records=len(records),
            inserted_records=0,
            updated_records=0,
            skipped_records=0,
            failed_records=0,
            import_status=ImportStatus.RUNNING.value,
            started_at=datetime.now(timezone.utc),
        )
        if not dry_run:
            session.add(batch)
            session.flush()

        for rec in records:
            aishe_code = _clean_str(rec.get("Aishe Code"))
            name = _clean_str(rec.get("Name"))

            if not aishe_code or not name:
                skipped += 1
                continue

            # Normalize code to uppercase
            aishe_code = aishe_code.upper()

            existing = session.execute(
                select(AISHEUniversity).where(AISHEUniversity.aishe_code == aishe_code)
            ).scalar_one_or_none()

            est_year = _clean_int(rec.get("Year Of Establishment"))
            # Validate range
            if est_year is not None and not (1700 <= est_year <= 2100):
                est_year = None

            row_data = dict(
                aishe_code=aishe_code,
                name=name,
                state=_clean_str(rec.get("State")),
                district=_clean_str(rec.get("District")),
                website=_clean_str(rec.get("Website")),
                establishment_year=est_year,
                location=_clean_str(rec.get("Location")),
                university_type=university_type,
                source_file=filename,
                source_dataset="aishe_universities",
                source_record={
                    k: str(v) for k, v in rec.items() if v is not None
                },
            )

            try:
                if existing:
                    for k, v in row_data.items():
                        if k != "aishe_code":
                            setattr(existing, k, v)
                    updated += 1
                else:
                    obj = AISHEUniversity(**row_data)
                    if not dry_run:
                        session.add(obj)
                    inserted += 1

            except Exception as exc:
                log.warning("Failed row aishe_code=%s: %s", aishe_code, exc)
                failed += 1

        if not dry_run:
            batch.inserted_records = inserted
            batch.updated_records = updated
            batch.skipped_records = skipped
            batch.failed_records = failed
            batch.import_status = ImportStatus.COMPLETED.value
            batch.completed_at = datetime.now(timezone.utc)

        total_inserted += inserted
        total_updated += updated
        total_skipped += skipped
        total_failed += failed

        log.info(
            "  %s: inserted=%d updated=%d skipped=%d failed=%d",
            filename, inserted, updated, skipped, failed,
        )

    return dict(
        inserted=total_inserted,
        updated=total_updated,
        skipped=total_skipped,
        failed=total_failed,
    )


# ---------------------------------------------------------------------------
# College import
# ---------------------------------------------------------------------------

def import_colleges(session: Session, dry_run: bool) -> dict:
    """Import colleges from the College_Row_Audit sheet. Returns summary dict."""
    from app.models.aishe import (
        AISHECollege,
        AISHEUniversity,
        DataImportBatch,
        DataQualityIssue,
    )
    from app.models.enums import (
        DataQualityResolutionStatus,
        DataQualitySeverity,
        ImportStatus,
        ParentRelationshipStatus,
    )

    filepath = _DATA_ROOT / _COLLEGES_FILE
    if not filepath.exists():
        log.error("Colleges file not found: %s", filepath)
        return dict(inserted=0, updated=0, skipped=0, failed=0, quality_issues=0)

    log.info("Loading colleges from College_Row_Audit sheet (this may take a moment)...")
    records = _read_sheet(filepath, sheet_name=_COLLEGES_SHEET, header_row=0)
    log.info("Loaded %d college records.", len(records))

    # Build a cache of university aishe_code -> id for parent linking
    log.info("Building university lookup cache...")
    uni_cache: dict[str, int] = {}
    uni_rows = session.execute(
        select(AISHEUniversity.aishe_code, AISHEUniversity.id)
    ).all()
    for aishe_code, uid in uni_rows:
        uni_cache[aishe_code.upper()] = uid
    log.info("Loaded %d universities into cache.", len(uni_cache))

    # Preload existing colleges to avoid 54k individual SELECTs
    existing_colleges: dict[str, AISHECollege] = {}
    for col_obj in session.execute(select(AISHECollege)).scalars():
        existing_colleges[col_obj.aishe_code.upper()] = col_obj

    # Preload existing open quality issue keys to keep re-imports idempotent
    existing_issues: set[tuple[str, str]] = set(
        session.execute(
            select(DataQualityIssue.record_identifier, DataQualityIssue.issue_type).where(
                DataQualityIssue.dataset_type == "aishe_colleges"
            )
        ).all()
    )

    # Map Excel parent_code_status -> ParentRelationshipStatus enum value
    _STATUS_MAP = {
        "MATCHED": ParentRelationshipStatus.MATCHED.value,
        "MISSING": ParentRelationshipStatus.MISSING_PARENT_CODE.value,
        "MISSING_PARENT_CODE": ParentRelationshipStatus.MISSING_PARENT_CODE.value,
        "INVALID": ParentRelationshipStatus.INVALID_PARENT_CODE.value,
        "INVALID FORMAT": ParentRelationshipStatus.INVALID_PARENT_CODE.value,
        "INVALID_PARENT_CODE": ParentRelationshipStatus.INVALID_PARENT_CODE.value,
        "UNIVERSITY_NOT_FOUND": ParentRelationshipStatus.UNIVERSITY_NOT_FOUND.value,
        "UNIVERSITY_NAME_MISMATCH": ParentRelationshipStatus.UNIVERSITY_NAME_MISMATCH.value,
        "NEEDS_REVIEW": ParentRelationshipStatus.NEEDS_REVIEW.value,
    }

    batch = DataImportBatch(
        dataset_name="aishe_colleges",
        source_file=_COLLEGES_FILE,
        total_records=len(records),
        inserted_records=0,
        updated_records=0,
        skipped_records=0,
        failed_records=0,
        import_status=ImportStatus.RUNNING.value,
        started_at=datetime.now(timezone.utc),
    )
    if not dry_run:
        session.add(batch)
        session.flush()

    inserted = updated = skipped = failed = quality_issues_logged = 0
    CHUNK = 1000
    total = len(records)

    for i, rec in enumerate(records):
        aishe_code = _clean_str(rec.get("aishe_code"))
        name = _clean_str(rec.get("Name"))

        if not aishe_code or not name:
            skipped += 1
            continue

        aishe_code = aishe_code.upper()

        # Determine parent relationship status
        raw_status = _clean_str(rec.get("parent_code_status")) or "NEEDS_REVIEW"
        name_check = (_clean_str(rec.get("university_name_check")) or "").upper()
        parent_status = _STATUS_MAP.get(raw_status.upper(), ParentRelationshipStatus.NEEDS_REVIEW.value)

        # Parent university id
        raw_uni_code = _clean_str(rec.get("university_aishe_code")) or ""
        uni_code_upper = raw_uni_code.upper() if raw_uni_code else ""
        parent_university_id = (
            uni_cache.get(uni_code_upper)
            if uni_code_upper and uni_code_upper != "U-"
            else None
        )

        if name_check == "NAME MISMATCH":
            parent_status = ParentRelationshipStatus.UNIVERSITY_NAME_MISMATCH.value
        elif parent_status == ParentRelationshipStatus.MATCHED.value and parent_university_id is None:
            parent_status = ParentRelationshipStatus.UNIVERSITY_NOT_FOUND.value

        est_year = _clean_int(rec.get("Year Of Establishment"))
        if est_year is not None and not (1700 <= est_year <= 2100):
            est_year = None

        reported_uni_name = _clean_str(rec.get("university_name"))
        ref_uni_name = _clean_str(rec.get("reference_university_name"))

        row_data = dict(
            aishe_code=aishe_code,
            name=name,
            state=_clean_str(rec.get("State")),
            district=_clean_str(rec.get("District")),
            website=_clean_str(rec.get("Website")),
            establishment_year=est_year,
            location=_clean_str(rec.get("Location")),
            management=_clean_str(rec.get("management")),
            college_type=_clean_str(rec.get("College Type")),
            reported_university_code=raw_uni_code or None,
            reported_university_name=reported_uni_name,
            reported_university_type=_clean_str(rec.get("university_type")),
            parent_university_id=parent_university_id,
            parent_relationship_status=parent_status,
            source_file=_clean_str(rec.get("source_file")) or _COLLEGES_FILE,
            source_dataset="aishe_colleges",
            source_record=None,  # Omit to save space; full record is large
        )

        try:
            existing = existing_colleges.get(aishe_code)

            if existing:
                for k, v in row_data.items():
                    if k != "aishe_code":
                        setattr(existing, k, v)
                updated += 1
            else:
                obj = AISHECollege(**row_data)
                if not dry_run:
                    session.add(obj)
                existing_colleges[aishe_code] = obj
                inserted += 1

            # Log DataQualityIssue for non-MATCHED parent relationships
            if parent_status != ParentRelationshipStatus.MATCHED.value:
                issue_key = (aishe_code, parent_status)
                if issue_key not in existing_issues:
                    severity = (
                        DataQualitySeverity.ERROR.value
                        if parent_status in (
                            ParentRelationshipStatus.INVALID_PARENT_CODE.value,
                            ParentRelationshipStatus.UNIVERSITY_NOT_FOUND.value,
                        )
                        else DataQualitySeverity.WARNING.value
                    )
                    if parent_status == ParentRelationshipStatus.MISSING_PARENT_CODE.value:
                        desc = f"College '{name}' is missing parent university AISHE code."
                        src_val = None
                        sug_val = reported_uni_name
                    elif parent_status == ParentRelationshipStatus.INVALID_PARENT_CODE.value:
                        desc = f"College '{name}' has malformed parent university code '{raw_uni_code}'."
                        src_val = raw_uni_code
                        sug_val = reported_uni_name
                    elif parent_status == ParentRelationshipStatus.UNIVERSITY_NAME_MISMATCH.value:
                        desc = (
                            f"College '{name}' reported university '{reported_uni_name}' "
                            f"differs from reference university '{ref_uni_name}' for code {uni_code_upper}."
                        )
                        src_val = reported_uni_name
                        sug_val = ref_uni_name
                    else:
                        desc = f"College '{name}' parent relationship status: {parent_status}."
                        src_val = raw_uni_code or None
                        sug_val = ref_uni_name

                    if not dry_run:
                        session.add(
                            DataQualityIssue(
                                dataset_type="aishe_colleges",
                                record_identifier=aishe_code,
                                issue_type=parent_status,
                                severity=severity,
                                description=desc,
                                source_value=src_val,
                                suggested_value=sug_val,
                                resolution_status=DataQualityResolutionStatus.OPEN.value,
                                import_batch_id=batch.id,
                            )
                        )
                    existing_issues.add(issue_key)
                    quality_issues_logged += 1

        except Exception as exc:
            log.warning("Failed college aishe_code=%s: %s", aishe_code, exc)
            failed += 1

        # Flush and progress report every CHUNK records
        if not dry_run and (i + 1) % CHUNK == 0:
            session.flush()
        if (i + 1) % 5000 == 0:
            log.info("  Progress: %d/%d (%.0f%%)", i + 1, total, (i + 1) / total * 100)

    if not dry_run:
        batch.inserted_records = inserted
        batch.updated_records = updated
        batch.skipped_records = skipped
        batch.failed_records = failed
        batch.import_status = ImportStatus.COMPLETED.value
        batch.completed_at = datetime.now(timezone.utc)

    log.info(
        "Colleges: inserted=%d updated=%d skipped=%d failed=%d quality_issues=%d",
        inserted, updated, skipped, failed, quality_issues_logged,
    )
    return dict(
        inserted=inserted,
        updated=updated,
        skipped=skipped,
        failed=failed,
        quality_issues=quality_issues_logged,
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Import AISHE data into the local Fixora DB")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse and validate data but do NOT commit to the database.",
    )
    parser.add_argument(
        "--source",
        choices=["universities", "colleges", "all"],
        default="all",
        help="Which dataset to import (default: all).",
    )
    args = parser.parse_args()

    if args.dry_run:
        log.info("=== DRY-RUN MODE — no database writes will be committed ===")

    engine = _get_safe_engine()

    with Session(engine) as session:
        uni_summary = {}
        col_summary = {}

        if args.source in ("universities", "all"):
            log.info("--- Importing universities ---")
            uni_summary = import_universities(session, dry_run=args.dry_run)

        if args.source in ("colleges", "all"):
            log.info("--- Importing colleges ---")
            col_summary = import_colleges(session, dry_run=args.dry_run)

        if not args.dry_run:
            log.info("Committing transaction...")
            session.commit()
            log.info("Commit successful.")
        else:
            session.rollback()
            log.info("Dry-run complete — transaction rolled back.")

    # Final summary
    print("\n" + "=" * 60)
    print("AISHE IMPORT SUMMARY")
    print("=" * 60)
    if args.dry_run:
        print("Mode: DRY RUN (no data written)")
    else:
        print("Mode: LIVE IMPORT")
    if uni_summary:
        print(f"\nUniversities:")
        print(f"  Inserted : {uni_summary.get('inserted', 0)}")
        print(f"  Updated  : {uni_summary.get('updated', 0)}")
        print(f"  Skipped  : {uni_summary.get('skipped', 0)}")
        print(f"  Failed   : {uni_summary.get('failed', 0)}")
    if col_summary:
        print(f"\nColleges:")
        print(f"  Inserted : {col_summary.get('inserted', 0)}")
        print(f"  Updated  : {col_summary.get('updated', 0)}")
        print(f"  Skipped  : {col_summary.get('skipped', 0)}")
        print(f"  Failed   : {col_summary.get('failed', 0)}")
    print("=" * 60)


if __name__ == "__main__":
    main()
