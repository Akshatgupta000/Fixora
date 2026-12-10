r"""Secure Admin provisioning CLI.

Usage (run from backend/ directory):
    ../.venv/bin/python -m app.scripts.create_admin

Safety:
  - Loads configuration through get_settings().DATABASE_URL (supports Supabase PostgreSQL).
  - Displays ONLY the database hostname and database name (never credentials or the full URL).
  - Requires explicit operator confirmation before connecting to the database.
  - Uses getpass for password input and never stores or prints plaintext passwords.
  - Rejects duplicate email addresses and never promotes or modifies existing accounts.
"""

from __future__ import annotations

import getpass
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

_BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.enums import UserRole
from app.models.models import User


def validate_database_url(raw_url: str) -> tuple[str, str, str]:
    """Validate DATABASE_URL and return (url, host, dbname) without exposing credentials."""
    url = (raw_url or "").strip()
    if not url:
        raise RuntimeError("DATABASE_URL is not configured.")

    parsed = urlparse(url)
    driver = parsed.scheme or ""
    host = parsed.hostname or ""
    dbname = (parsed.path or "").lstrip("/")

    if driver not in ("postgresql+psycopg", "postgresql", "postgres"):
        raise RuntimeError(
            f"Unsupported database driver '{driver}'. Expected a PostgreSQL connection URI."
        )
    if not host:
        raise RuntimeError("DATABASE_URL is missing a database hostname.")
    if not dbname:
        raise RuntimeError("DATABASE_URL is missing a database name.")

    return url, host, dbname


def create_admin_user(session: Session, *, name: str, email: str, password: str) -> User:
    """Create a new active Admin user inside a transaction without modifying existing accounts."""
    cleaned_name = name.strip()
    cleaned_email = email.strip().lower()

    if not cleaned_name:
        raise ValueError("Admin name cannot be empty.")
    if "@" not in cleaned_email or "." not in cleaned_email.split("@")[-1]:
        raise ValueError("Please enter a valid email address.")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")

    existing = session.query(User).filter(User.email == cleaned_email).first()
    if existing is not None:
        raise ValueError(
            f"An account with email '{cleaned_email}' already exists (role={existing.role}). "
            "Existing accounts are never modified or promoted by this script."
        )

    admin_user = User(
        name=cleaned_name,
        email=cleaned_email,
        password=hash_password(password),
        role=UserRole.ADMIN.value,
        is_active=True,
        email_verified_at=datetime.now(timezone.utc),
    )
    session.add(admin_user)
    session.commit()
    session.refresh(admin_user)
    return admin_user


def main() -> int:
    settings = get_settings()
    try:
        db_url, host, dbname = validate_database_url(settings.DATABASE_URL)
    except RuntimeError as exc:
        print(f"ABORT: {exc}", file=sys.stderr)
        return 1

    print(f"Target database: host={host}, database={dbname}")
    confirmation = input("Type 'yes' to confirm connecting to this database: ").strip().lower()
    if confirmation != "yes":
        print("ABORT: Database connection was not confirmed.", file=sys.stderr)
        return 1

    print("Create a new Fixora Admin account:")
    name = input("Admin Name: ").strip()
    email = input("Admin Email: ").strip().lower()
    password = getpass.getpass("Admin Password (min 8 chars): ")
    confirm = getpass.getpass("Confirm Password: ")

    if password != confirm:
        print("ERROR: Passwords do not match.", file=sys.stderr)
        return 1

    engine = create_engine(db_url, pool_pre_ping=True)
    with Session(engine) as session:
        try:
            admin = create_admin_user(session, name=name, email=email, password=password)
        except Exception as exc:
            session.rollback()
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1

    print(f"SUCCESS: Created active Admin account id={admin.id}, email={admin.email}, role={admin.role}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
