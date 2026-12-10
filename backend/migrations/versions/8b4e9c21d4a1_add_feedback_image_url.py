"""add_feedback_image_url

Revision ID: 8b4e9c21d4a1
Revises: 1ac7575b03b7
Create Date: 2026-11-29 00:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8b4e9c21d4a1"
down_revision: Union[str, None] = "1ac7575b03b7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("feedback", sa.Column("image_url", sa.String(length=500), nullable=True))


def downgrade() -> None:
    op.drop_column("feedback", "image_url")

