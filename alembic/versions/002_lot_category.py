"""Add nullable category column to lots.

Revision ID: 002_lot_category
Revises: 001_initial
"""

import sqlalchemy as sa

from alembic import op

revision = "002_lot_category"
down_revision = "001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("lots", sa.Column("category", sa.String(length=50), nullable=True))


def downgrade():
    op.drop_column("lots", "category")
