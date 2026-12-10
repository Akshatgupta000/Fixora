"""Enable PostgreSQL RLS and revoke anon/authenticated PostgREST table grants.

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-12-10
"""

from alembic import op
from sqlalchemy import text


revision = "c3d4e5f6a7b8"
down_revision = "b2c3d4e5f6a7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    tables = [
        row[0]
        for row in bind.execute(
            text("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename")
        ).fetchall()
    ]

    for tbl in tables:
        quoted = tbl.replace('"', '""')
        bind.execute(text(f'ALTER TABLE public."{quoted}" ENABLE ROW LEVEL SECURITY'))
        bind.execute(text(f'REVOKE ALL ON TABLE public."{quoted}" FROM anon, authenticated'))


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    tables = [
        row[0]
        for row in bind.execute(
            text("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename")
        ).fetchall()
    ]

    for tbl in tables:
        quoted = tbl.replace('"', '""')
        bind.execute(text(f'ALTER TABLE public."{quoted}" DISABLE ROW LEVEL SECURITY'))
        bind.execute(
            text(
                f'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE public."{quoted}" TO anon, authenticated'
            )
        )

