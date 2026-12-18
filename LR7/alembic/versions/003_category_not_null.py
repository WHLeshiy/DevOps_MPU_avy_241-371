"""Backfill existing lots and require category for new records.

Revision ID: 003_category_not_null
Revises: 002_lot_category
"""

import sqlalchemy as sa

from alembic import op

revision = "003_category_not_null"
down_revision = "002_lot_category"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("UPDATE lots SET category = 'other' WHERE category IS NULL")
    op.alter_column(
        "lots",
        "category",
        existing_type=sa.String(length=50),
        nullable=False,
        server_default="other",
    )


def downgrade():
    op.alter_column(
        "lots",
        "category",
        existing_type=sa.String(length=50),
        nullable=True,
        server_default=None,
    )
