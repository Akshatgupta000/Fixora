"""Idempotent AISHE institution directory importer.

Usage (from backend/):
    python -m app.scripts.import_institutions
    python -m app.scripts.import_institutions --data-dir ../data/aishe/universities --academic-year 2023-24
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any, Optional

from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.models.institution import Institution

CATEGORY_PREFIX = "University-"


def normalize_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text if text else None


def parse_year(value: Any) -> Optional[int]:
    text = normalize_text(value)
    if not text:
        return None
    try:
        year = int(float(text))
        return year if 1700 <= year <= 2100 else None
    except ValueError:
        return None


def extract_rows_from_xlsx(path: Path, header_row: int) -> list[dict[str, Any]]:
    wb = load_workbook(filename=path, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    wb.close()

    if len(rows) <= header_row:
        return []

    headers = [normalize_text(h) or f"col_{idx}" for idx, h in enumerate(rows[header_row])]
    parsed: list[dict[str, Any]] = []
    for raw in rows[header_row + 1 :]:
        if not raw or all(cell is None or str(cell).strip() == "" for cell in raw):
            continue
        row_dict = {headers[i]: raw[i] if i < len(raw) else None for i in range(len(headers))}
        parsed.append(row_dict)
    return parsed


def load_aishe_universities(data_dir: Path) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Load master dashboard + category files, returning deduplicated records and stats."""
    stats = {
        "files_processed": 0,
        "raw_rows": 0,
        "invalid_rows": 0,
        "duplicate_rows_in_source": 0,
    }

    type_by_code: dict[str, str] = {}
    for xlsx_path in sorted(data_dir.glob("University-*.xlsx")):
        stats["files_processed"] += 1
        inst_type = xlsx_path.stem.removeprefix(CATEGORY_PREFIX).strip()
        for row in extract_rows_from_xlsx(xlsx_path, header_row=2):
            code = normalize_text(row.get("Aishe Code"))
            if code:
                type_by_code[code] = inst_type

    master_path = data_dir / "All Universities AISHE Dashboard.xlsx"
    if not master_path.exists():
        raise FileNotFoundError(f"Master AISHE file not found: {master_path}")

    stats["files_processed"] += 1
    seen_codes: set[str] = set()
    records: list[dict[str, Any]] = []

    for row in extract_rows_from_xlsx(master_path, header_row=0):
        stats["raw_rows"] += 1
        code = normalize_text(row.get("Aishe Code"))
        name = normalize_text(row.get("Name"))
        if not code or not name:
            stats["invalid_rows"] += 1
            continue

        if code in seen_codes:
            stats["duplicate_rows_in_source"] += 1
            continue
        seen_codes.add(code)

        records.append(
            {
                "aishe_code": code,
                "name": name,
                "institution_type": type_by_code.get(code, "University"),
                "state": normalize_text(row.get("State")),
                "district": normalize_text(row.get("District")),
                "website": normalize_text(row.get("Website")),
                "establishment_year": parse_year(row.get("Year Of Establishment")),
                "location": normalize_text(row.get("Location")),
                "address": None,
                "source": "AISHE",
            }
        )

    return records, stats


def import_institutions(
    db: Session,
    data_dir: Path,
    academic_year: Optional[str] = None,
) -> dict[str, int]:
    records, stats = load_aishe_universities(data_dir)

    existing_by_code = {
        inst.aishe_code: inst
        for inst in db.execute(
            select(Institution).where(Institution.aishe_code.is_not(None))
        ).scalars()
        if inst.aishe_code
    }

    inserted = 0
    updated = 0
    unchanged = 0

    for rec in records:
        rec["academic_year"] = academic_year
        existing = existing_by_code.get(rec["aishe_code"])
        if existing is None:
            db.add(Institution(**rec))
            inserted += 1
        else:
            changed = False
            for field, val in rec.items():
                if getattr(existing, field) != val:
                    setattr(existing, field, val)
                    changed = True
            if changed:
                updated += 1
            else:
                unchanged += 1

    db.commit()
    return {
        **stats,
        "valid_unique_records": len(records),
        "inserted": inserted,
        "updated": updated,
        "unchanged": unchanged,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Import AISHE institutions idempotently.")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(__file__).resolve().parents[3] / "data" / "aishe" / "universities",
        help="Directory containing AISHE university Excel files.",
    )
    parser.add_argument("--academic-year", type=str, default=None, help="Optional academic year label.")
    args = parser.parse_args()

    with SessionLocal() as db:
        summary = import_institutions(db, args.data_dir, academic_year=args.academic_year)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
