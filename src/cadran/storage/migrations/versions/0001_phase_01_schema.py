"""Schema delivered by Phase 01.

Revision ID: 0001
Revises: nothing
"""

from typing import Any

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TIMESTAMP = sa.DateTime(timezone=True)


def decimal(precision: int, scale: int) -> sa.types.TypeEngine[Any]:
    """SQLite has no exact decimal: values are stored as floats and rounded back when read."""
    return sa.Numeric(precision, scale).with_variant(sa.Float(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "pipeline_runs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("run_uid", sa.String(length=36), nullable=False),
        sa.Column("data_origin", sa.String(length=10), nullable=False),
        sa.Column("mode", sa.String(length=10), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("started_at", TIMESTAMP, nullable=False),
        sa.Column("finished_at", TIMESTAMP, nullable=True),
        sa.Column("steps", sa.JSON(), nullable=False),
        sa.Column("metrics", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pipeline_runs")),
        sa.UniqueConstraint("run_uid", name=op.f("uq_pipeline_runs_run_uid")),
    )
    with op.batch_alter_table("pipeline_runs", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_pipeline_runs_started_at"), ["started_at"], unique=False)

    op.create_table(
        "sources",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("license", sa.String(length=160), nullable=False),
        sa.Column("attribution", sa.String(length=200), nullable=False),
        sa.Column("terms_url", sa.Text(), nullable=False),
        sa.Column("redistribution_allowed", sa.Boolean(), nullable=False),
        sa.Column("price_modeling_allowed", sa.Boolean(), nullable=False),
        sa.Column("retention_days", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sources")),
        sa.UniqueConstraint("code", name=op.f("uq_sources_code")),
    )
    op.create_table(
        "watches",
        sa.Column("watch_id", sa.String(length=80), nullable=False),
        sa.Column("brand", sa.String(length=80), nullable=False),
        sa.Column("collection", sa.String(length=120), nullable=False),
        sa.Column("model", sa.String(length=160), nullable=False),
        sa.Column("reference_number", sa.String(length=60), nullable=False),
        sa.Column("reference_key", sa.String(length=60), nullable=False),
        sa.Column("display_name", sa.String(length=240), nullable=False),
        sa.Column("movement_type", sa.String(length=20), nullable=True),
        sa.Column("case_material", sa.String(length=40), nullable=True),
        sa.Column("case_diameter_mm", decimal(5, 2), nullable=True),
        sa.Column("water_resistance_m", sa.Integer(), nullable=True),
        sa.Column("release_year", sa.Integer(), nullable=True),
        sa.Column("discontinued_year", sa.Integer(), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("source_verified_at", sa.Date(), nullable=False),
        sa.Column("verification_method", sa.String(length=20), nullable=False),
        sa.PrimaryKeyConstraint("watch_id", name=op.f("pk_watches")),
        sa.UniqueConstraint("brand", "reference_key", name=op.f("uq_watches_brand_reference_key")),
    )
    with op.batch_alter_table("watches", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_watches_reference_key"), ["reference_key"], unique=False)

    op.create_table(
        "exchange_rates",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("rate_date", sa.Date(), nullable=False),
        sa.Column("rate", decimal(18, 6), nullable=False),
        sa.Column("retrieved_at", TIMESTAMP, nullable=False),
        sa.CheckConstraint("rate > 0", name=op.f("ck_exchange_rates_rate_positive")),
        sa.ForeignKeyConstraint(["source_id"], ["sources.id"], name=op.f("fk_exchange_rates_source_id_sources")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_exchange_rates")),
        sa.UniqueConstraint(
            "source_id", "currency", "rate_date", name=op.f("uq_exchange_rates_source_id_currency_rate_date")
        ),
    )
    op.create_table(
        "listings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("external_id", sa.String(length=300), nullable=False),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("raw_title", sa.Text(), nullable=False),
        sa.Column("country", sa.String(length=80), nullable=True),
        sa.Column("listed_at", TIMESTAMP, nullable=True),
        sa.Column("first_seen_at", TIMESTAMP, nullable=False),
        sa.Column("last_seen_at", TIMESTAMP, nullable=False),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.Column("item_kind", sa.String(length=20), nullable=False),
        sa.Column("item_kind_rule", sa.String(length=60), nullable=False),
        sa.Column("watch_id", sa.String(length=80), nullable=True),
        sa.Column("match_status", sa.String(length=20), nullable=False),
        sa.Column("match_method", sa.String(length=30), nullable=False),
        sa.Column("match_confidence", sa.Double(), nullable=False),
        sa.Column("match_reason", sa.String(length=60), nullable=False),
        sa.Column("match_candidates", sa.JSON(), nullable=False),
        sa.CheckConstraint("external_id <> ''", name=op.f("ck_listings_external_id_not_empty")),
        sa.CheckConstraint("last_seen_at >= first_seen_at", name=op.f("ck_listings_seen_order")),
        sa.CheckConstraint(
            "match_confidence >= 0 AND match_confidence <= 1", name=op.f("ck_listings_confidence_range")
        ),
        sa.ForeignKeyConstraint(["source_id"], ["sources.id"], name=op.f("fk_listings_source_id_sources")),
        sa.ForeignKeyConstraint(["watch_id"], ["watches.watch_id"], name=op.f("fk_listings_watch_id_watches")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_listings")),
        sa.UniqueConstraint("source_id", "external_id", name=op.f("uq_listings_source_id_external_id")),
    )
    with op.batch_alter_table("listings", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_listings_fingerprint"), ["fingerprint"], unique=False)
        batch_op.create_index(batch_op.f("ix_listings_item_kind"), ["item_kind"], unique=False)
        batch_op.create_index(batch_op.f("ix_listings_last_seen_at"), ["last_seen_at"], unique=False)
        batch_op.create_index(batch_op.f("ix_listings_match_status"), ["match_status"], unique=False)
        batch_op.create_index(batch_op.f("ix_listings_watch_id"), ["watch_id"], unique=False)

    op.create_table(
        "listing_observations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("listing_id", sa.Integer(), nullable=False),
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("observed_on", sa.Date(), nullable=False),
        sa.Column("observed_at", TIMESTAMP, nullable=False),
        sa.Column("raw_price", sa.String(length=120), nullable=True),
        sa.Column("raw_currency", sa.String(length=40), nullable=True),
        sa.Column("raw_condition", sa.String(length=200), nullable=True),
        sa.Column("price_type", sa.String(length=20), nullable=False),
        sa.Column("price_status", sa.String(length=30), nullable=False),
        sa.Column("price_amount", decimal(14, 2), nullable=True),
        sa.Column("price_currency", sa.String(length=3), nullable=True),
        sa.Column("price_eur", decimal(14, 2), nullable=True),
        sa.Column("conversion_status", sa.String(length=20), nullable=False),
        sa.Column("fx_rate", decimal(18, 6), nullable=True),
        sa.Column("fx_rate_date", sa.Date(), nullable=True),
        sa.CheckConstraint(
            "price_amount IS NULL OR price_amount > 0", name=op.f("ck_listing_observations_price_positive")
        ),
        sa.CheckConstraint(
            "price_eur IS NULL OR price_eur > 0", name=op.f("ck_listing_observations_price_eur_positive")
        ),
        sa.ForeignKeyConstraint(
            ["listing_id"],
            ["listings.id"],
            name=op.f("fk_listing_observations_listing_id_listings"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["run_id"], ["pipeline_runs.id"], name=op.f("fk_listing_observations_run_id_pipeline_runs")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_listing_observations")),
        sa.UniqueConstraint("listing_id", "observed_on", name=op.f("uq_listing_observations_listing_id_observed_on")),
    )
    with op.batch_alter_table("listing_observations", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_listing_observations_observed_on"), ["observed_on"], unique=False)
        batch_op.create_index(batch_op.f("ix_listing_observations_run_id"), ["run_id"], unique=False)

    op.create_table(
        "quality_issues",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("source_code", sa.String(length=40), nullable=True),
        sa.Column("listing_id", sa.Integer(), nullable=True),
        sa.Column("rule", sa.String(length=60), nullable=False),
        sa.Column("severity", sa.String(length=10), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("created_at", TIMESTAMP, nullable=False),
        sa.ForeignKeyConstraint(
            ["listing_id"], ["listings.id"], name=op.f("fk_quality_issues_listing_id_listings"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["run_id"], ["pipeline_runs.id"], name=op.f("fk_quality_issues_run_id_pipeline_runs"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quality_issues")),
    )
    with op.batch_alter_table("quality_issues", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_quality_issues_listing_id"), ["listing_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_quality_issues_run_id_rule"), ["run_id", "rule"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("quality_issues", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_quality_issues_run_id_rule"))
        batch_op.drop_index(batch_op.f("ix_quality_issues_listing_id"))

    op.drop_table("quality_issues")
    with op.batch_alter_table("listing_observations", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_listing_observations_run_id"))
        batch_op.drop_index(batch_op.f("ix_listing_observations_observed_on"))

    op.drop_table("listing_observations")
    with op.batch_alter_table("listings", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_listings_watch_id"))
        batch_op.drop_index(batch_op.f("ix_listings_match_status"))
        batch_op.drop_index(batch_op.f("ix_listings_last_seen_at"))
        batch_op.drop_index(batch_op.f("ix_listings_item_kind"))
        batch_op.drop_index(batch_op.f("ix_listings_fingerprint"))

    op.drop_table("listings")
    op.drop_table("exchange_rates")
    with op.batch_alter_table("watches", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_watches_reference_key"))

    op.drop_table("watches")
    op.drop_table("sources")
    with op.batch_alter_table("pipeline_runs", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_pipeline_runs_started_at"))

    op.drop_table("pipeline_runs")
