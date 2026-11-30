r"""Secure local development Admin bootstrap CLI.

Usage (run from backend/ directory):
    ..\.venv\Scripts\python.exe -m app.scripts.create_admin

Safety:
  - Loads configuration through get_settings().
  - Verifies the database target BEFORE connecting:
      driver=postgresql+psycopg, host=localhost|127.0.0.1, port=5432, db=fixora, user=fixora.
  - Never connects to Supabase.
  - Never prints passwords, credentials, or DATABASE_URL.
  - Never promotes or modifies an existing Citizen account.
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


def verify_local_database_url(raw_url: str) -> str:
    """Validate that the configured database URL points exclusively to local PostgreSQL."""
    parsed = urlparse(raw_url)
    driver = parsed.scheme or ""
    host = parsed.hostname or ""
    port = parsed.port or 5432
    dbname = (parsed.path or "").lstrip("/")
    username = parsed.username or ""

    if driver != "postgresql+psycopg":
        raise RuntimeError(f"Unsafe database driver '{driver}'. Expected 'postgresql+psycopg'.")
    if host not in ("localhost", "127.0.0.1"):
        raise RuntimeError(f"Unsafe database host '{host}'. Refusing to connect to non-local host.")
    if port != 5432:
        raise RuntimeError(f"Unexpected database port '{port}'. Expected 5432.")
    if dbname != "fixora":
        raise RuntimeError(f"Unexpected database name '{dbname}'. Expected 'fixora'.")
    if username != "fixora":
        raise RuntimeError(f"Unexpected database user '{username}'. Expected 'fixora'.")

    return raw_url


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
        safe_url = verify_local_database_url(settings.DATABASE_URL)
    except RuntimeError as exc:
        print(f"ABORT: {exc}", file=sys.stderr)
        return 1

    print("Local PostgreSQL target verified (localhost:5432, db=fixora, user=fixora).")
    print("Create a new Fixora Admin account:")

    name = input("Admin Name: ").strip()
    email = input("Admin Email: ").strip().lower()
    password = getpass.getpass("Admin Password (min 8 chars): ")
    confirm = getpass.getpass("Confirm Password: ")

    if password != confirm:
        print("ERROR: Passwords do not match.", file=sys.stderr)
        return 1

    engine = create_engine(safe_url, pool_pre_ping=True)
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
