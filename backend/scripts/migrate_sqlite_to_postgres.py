"""Safe data migration script from legacy Laravel SQLite to PostgreSQL.

Usage:
    python scripts/migrate_sqlite_to_postgres.py \
        --sqlite ../database/database.sqlite \
        --postgres postgresql+psycopg://fixora:fixora@localhost:5432/fixora
"""

import argparse
import json
import sqlite3
from datetime import datetime
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
import app.models  # noqa: F401


TABLES_IN_ORDER = [
    "users",
    "categories",
    "departaments",
    "changelogs",
    "feedback",
    "feedback_categories",
    "a_i_analyses",
    "a_i_model_metrics",
    "feedback_statuses",
    "feedback_comments",
    "feedback_votes",
    "conversations",
    "messages",
]

BOOLEAN_COLUMNS = {"is_public", "is_pinned", "is_active"}
JSON_COLUMNS = {"suggested_tags", "context_data", "metadata"}


def _coerce_value(col: str, val: Any) -> Any:
    if val is None:
        return None
    if col in BOOLEAN_COLUMNS:
        return bool(val)
    if col in JSON_COLUMNS and isinstance(val, str):
        try:
            return json.loads(val)
        except Exception:
            return val
    return val


def migrate(sqlite_path: str, postgres_url: str) -> None:
    pg_engine = create_engine(postgres_url)
    Base.metadata.create_all(bind=pg_engine)
    PGSession = sessionmaker(bind=pg_engine)

    sq_conn = sqlite3.connect(sqlite_path)
    sq_conn.row_factory = sqlite3.Row
    sq_cur = sq_conn.cursor()

    pg_session = PGSession()
    try:
        for table in TABLES_IN_ORDER:
            rows = sq_cur.execute(f'SELECT * FROM "{table}"').fetchall()
            if not rows:
                print(f"[skip] {table}: 0 rows")
                continue

            cols = rows[0].keys()
            col_list = ", ".join(f'"{c}"' for c in cols)
            param_list = ", ".join(f":{c}" for c in cols)
            insert_sql = text(f'INSERT INTO "{table}" ({col_list}) VALUES ({param_list}) ON CONFLICT (id) DO NOTHING')

            payloads = [{c: _coerce_value(c, row[c]) for c in cols} for row in rows]
            pg_session.execute(insert_sql, payloads)

            # Reset PostgreSQL sequence to max(id)
            if postgres_url.startswith("postgresql"):
                seq_sql = text(
                    f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), COALESCE((SELECT MAX(id) FROM {table}), 1), true)"
                )
                pg_session.execute(seq_sql)

            print(f"[ok]   {table}: migrated {len(payloads)} rows")

        pg_session.commit()
        print("Migration completed successfully.")
    except Exception:
        pg_session.rollback()
        raise
    finally:
        pg_session.close()
        sq_conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate Fixora SQLite data to PostgreSQL")
    parser.add_argument("--sqlite", required=True, help="Path to SQLite database")
    parser.add_argument("--postgres", required=True, help="Target PostgreSQL SQLAlchemy URL")
    args = parser.parse_args()
    migrate(args.sqlite, args.postgres)

