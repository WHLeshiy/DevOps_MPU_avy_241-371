"""Index lot categories for efficient filtering.

Revision ID: 004_category_index
Revises: 003_category_not_null
"""

from alembic import op

revision = "004_category_index"
down_revision = "003_category_not_null"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index("ix_lots_category", "lots", ["category"])


def downgrade():
    op.drop_index("ix_lots_category", table_name="lots")
