"""Medians computed and published by a third party.

Revision ID: 0004
Revises: 0003
"""

from typing import Any

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

TIMESTAMP = sa.DateTime(timezone=True)


def decimal(precision: int, scale: int) -> sa.types.TypeEngine[Any]:
    """SQLite has no exact decimal: values are stored as floats and rounded back when read."""
    return sa.Numeric(precision, scale).with_variant(sa.Float(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "published_medians",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("snapshot_on", sa.Date(), nullable=False),
        sa.Column("brand", sa.String(length=80), nullable=False),
        sa.Column("reference_key", sa.String(length=60), nullable=False),
        sa.Column("reference_display", sa.String(length=80), nullable=False),
        sa.Column("model", sa.String(length=160), nullable=False),
        sa.Column("area", sa.String(length=2), nullable=False),
        sa.Column("price_type", sa.String(length=20), nullable=False),
        sa.Column("listings", sa.Integer(), nullable=True),
        sa.Column("sellers", sa.Integer(), nullable=True),
        sa.Column("amount", decimal(14, 2), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("amount_eur", decimal(14, 2), nullable=True),
        sa.Column("fx_rate", decimal(18, 6), nullable=True),
        sa.Column("fx_rate_date", sa.Date(), nullable=True),
        sa.Column("retrieved_at", TIMESTAMP, nullable=False),
        sa.CheckConstraint("amount > 0", name=op.f("ck_published_medians_amount_positive")),
        sa.ForeignKeyConstraint(
            ["run_id"], ["pipeline_runs.id"], name=op.f("fk_published_medians_run_id_pipeline_runs")
        ),
        sa.ForeignKeyConstraint(
            ["source_id"], ["sources.id"], name=op.f("fk_published_medians_source_id_sources"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_published_medians")),
        sa.UniqueConstraint(
            "source_id", "snapshot_on", "brand", "reference_key", "area", name="uq_published_medians_perimeter"
        ),
    )
    op.create_index(op.f("ix_published_medians_run_id"), "published_medians", ["run_id"], unique=False)
    op.create_index(
        op.f("ix_published_medians_brand_reference_key"),
        "published_medians",
        ["brand", "reference_key"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("published_medians")
