"""Run trigger and lock, product attributes, second-hand attributes, relative dispersion.

Revision ID: 0003
Revises: 0002
"""

from typing import Any

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

TIMESTAMP = sa.DateTime(timezone=True)


def decimal(precision: int, scale: int) -> sa.types.TypeEngine[Any]:
    """SQLite has no exact decimal: values are stored as floats and rounded back when read."""
    return sa.Numeric(precision, scale).with_variant(sa.Float(), "sqlite")


LISTING_COLUMNS: tuple[tuple[str, sa.types.TypeEngine[Any]], ...] = (
    ("gtin", sa.String(length=14)),
    ("case_diameter_mm", decimal(5, 2)),
    ("category", sa.String(length=20)),
    ("condition_grade", sa.String(length=20)),
    ("production_year", sa.Integer()),
    ("has_box", sa.Boolean()),
    ("has_papers", sa.Boolean()),
)


def upgrade() -> None:
    op.create_table(
        "run_locks",
        sa.Column("name", sa.String(length=40), nullable=False),
        sa.Column("holder", sa.String(length=36), nullable=False),
        sa.Column("acquired_at", TIMESTAMP, nullable=False),
        sa.Column("expires_at", TIMESTAMP, nullable=False),
        sa.PrimaryKeyConstraint("name", name=op.f("pk_run_locks")),
    )
    # Adding nullable columns does not rebuild the tables: history is not rewritten.
    op.add_column("pipeline_runs", sa.Column("trigger", sa.String(length=20), server_default="unknown", nullable=False))
    op.add_column("price_statistics", sa.Column("dispersion", decimal(9, 4), nullable=True))
    for name, kind in LISTING_COLUMNS:
        op.add_column("listings", sa.Column(name, kind, nullable=True))
    op.create_index(op.f("ix_listings_gtin"), "listings", ["gtin"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_listings_gtin"), table_name="listings")
    with op.batch_alter_table("listings", schema=None) as batch_op:
        for name, _ in reversed(LISTING_COLUMNS):
            batch_op.drop_column(name)
    with op.batch_alter_table("price_statistics", schema=None) as batch_op:
        batch_op.drop_column("dispersion")
    with op.batch_alter_table("pipeline_runs", schema=None) as batch_op:
        batch_op.drop_column("trigger")
    op.drop_table("run_locks")
