"""Add institutions table and optional groups.institution_id

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-12-10 22:35:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, Sequence[str], None] = "c3d4e5f6a7b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "institutions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("aishe_code", sa.String(length=32), nullable=True),
        sa.Column("name", sa.String(length=500), nullable=False),
        sa.Column("institution_type", sa.String(length=120), nullable=True),
        sa.Column("state", sa.String(length=120), nullable=True),
        sa.Column("district", sa.String(length=120), nullable=True),
        sa.Column("website", sa.String(length=500), nullable=True),
        sa.Column("establishment_year", sa.Integer(), nullable=True),
        sa.Column("location", sa.String(length=50), nullable=True),
        sa.Column("address", sa.String(length=500), nullable=True),
        sa.Column("source", sa.String(length=120), nullable=False, server_default="AISHE"),
        sa.Column("academic_year", sa.String(length=32), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=True,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=True,
        ),
        sa.CheckConstraint(
            "aishe_code IS NULL OR aishe_code <> ''",
            name="ck_institutions_aishe_code_nonempty",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_institutions_aishe_code", "institutions", ["aishe_code"], unique=True)
    op.create_index("ix_institutions_name", "institutions", ["name"], unique=False)
    op.create_index("ix_institutions_institution_type", "institutions", ["institution_type"], unique=False)
    op.create_index("ix_institutions_state", "institutions", ["state"], unique=False)
    op.create_index("ix_institutions_district", "institutions", ["district"], unique=False)
    op.create_index("ix_institutions_state_district", "institutions", ["state", "district"], unique=False)
    op.create_index("ix_institutions_type_state", "institutions", ["institution_type", "state"], unique=False)

    with op.batch_alter_table("groups", schema=None) as batch_op:
        batch_op.add_column(sa.Column("institution_id", sa.Integer(), nullable=True))
        batch_op.create_index("ix_groups_institution_id", ["institution_id"], unique=False)
        batch_op.create_foreign_key(
            "fk_groups_institution_id",
            "institutions",
            ["institution_id"],
            ["id"],
            ondelete="SET NULL",
        )

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE public.institutions ENABLE ROW LEVEL SECURITY;")
        op.execute("REVOKE ALL ON TABLE public.institutions FROM anon, authenticated;")


def downgrade() -> None:
    with op.batch_alter_table("groups", schema=None) as batch_op:
        batch_op.drop_constraint("fk_groups_institution_id", type_="foreignkey")
        batch_op.drop_index("ix_groups_institution_id")
        batch_op.drop_column("institution_id")

    op.drop_index("ix_institutions_type_state", table_name="institutions")
    op.drop_index("ix_institutions_state_district", table_name="institutions")
    op.drop_index("ix_institutions_district", table_name="institutions")
    op.drop_index("ix_institutions_state", table_name="institutions")
    op.drop_index("ix_institutions_institution_type", table_name="institutions")
    op.drop_index("ix_institutions_name", table_name="institutions")
    op.drop_index("ix_institutions_aishe_code", table_name="institutions")
    op.drop_table("institutions")
