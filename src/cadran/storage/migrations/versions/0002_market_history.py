"""Providers, versioned contracts, listing states and events, statistics, publications.

Revision ID: 0002
Revises: 0001
"""

from typing import Any

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

TIMESTAMP = sa.DateTime(timezone=True)


def decimal(precision: int, scale: int) -> sa.types.TypeEngine[Any]:
    """SQLite has no exact decimal: values are stored as floats and rounded back when read."""
    return sa.Numeric(precision, scale).with_variant(sa.Float(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "providers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("country", sa.String(length=10), nullable=True),
        sa.Column("url", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_providers")),
        sa.UniqueConstraint("name", name=op.f("uq_providers_name")),
    )
    op.create_table(
        "publications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("published_at", TIMESTAMP, nullable=False),
        sa.Column("data_as_of", sa.Date(), nullable=True),
        sa.Column("files", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_publications")),
    )
    with op.batch_alter_table("publications", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_publications_published_at"), ["published_at"], unique=False)

    op.create_table(
        "price_statistics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("run_id", sa.Integer(), nullable=True),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("as_of", sa.Date(), nullable=False),
        sa.Column("computed_at", TIMESTAMP, nullable=False),
        sa.Column("method_version", sa.String(length=10), nullable=False),
        sa.Column("price_type", sa.String(length=20), nullable=False),
        sa.Column("scope_type", sa.String(length=12), nullable=False),
        sa.Column("scope_key", sa.String(length=250), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("listings", sa.Integer(), nullable=False),
        sa.Column("reference_count", sa.Integer(), nullable=False),
        sa.Column("observations", sa.Integer(), nullable=False),
        sa.Column("window_days", sa.Integer(), nullable=False),
        sa.Column("last_observed_on", sa.Date(), nullable=True),
        sa.Column("min_eur", decimal(14, 2), nullable=True),
        sa.Column("q1_eur", decimal(14, 2), nullable=True),
        sa.Column("median_eur", decimal(14, 2), nullable=True),
        sa.Column("q3_eur", decimal(14, 2), nullable=True),
        sa.Column("max_eur", decimal(14, 2), nullable=True),
        sa.Column("iqr_eur", decimal(14, 2), nullable=True),
        sa.Column("change_7d", decimal(9, 4), nullable=True),
        sa.Column("change_7d_listings", sa.Integer(), nullable=False),
        sa.Column("change_30d", decimal(9, 4), nullable=True),
        sa.Column("change_30d_listings", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "status <> 'insufficient_data' OR median_eur IS NULL",
            name=op.f("ck_price_statistics_no_value_without_data"),
        ),
        sa.ForeignKeyConstraint(
            ["run_id"], ["pipeline_runs.id"], name=op.f("fk_price_statistics_run_id_pipeline_runs")
        ),
        sa.ForeignKeyConstraint(
            ["source_id"], ["sources.id"], name=op.f("fk_price_statistics_source_id_sources"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_price_statistics")),
        sa.UniqueConstraint(
            "as_of", "source_id", "price_type", "scope_type", "scope_key", name="uq_price_statistics_perimeter"
        ),
    )
    with op.batch_alter_table("price_statistics", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_price_statistics_run_id"), ["run_id"], unique=False)
        batch_op.create_index(
            batch_op.f("ix_price_statistics_scope_type_scope_key"), ["scope_type", "scope_key"], unique=False
        )

    op.create_table(
        "source_contracts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("permission_status", sa.String(length=20), nullable=False),
        sa.Column("terms", sa.JSON(), nullable=False),
        sa.Column("last_verified_at", sa.Date(), nullable=False),
        sa.Column("expires_at", sa.Date(), nullable=True),
        sa.Column("effective_from", TIMESTAMP, nullable=False),
        sa.Column("effective_to", TIMESTAMP, nullable=True),
        sa.ForeignKeyConstraint(
            ["source_id"], ["sources.id"], name=op.f("fk_source_contracts_source_id_sources"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_source_contracts")),
    )
    with op.batch_alter_table("source_contracts", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_source_contracts_source_id_effective_to"), ["source_id", "effective_to"], unique=False
        )

    op.create_table(
        "listing_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("listing_id", sa.Integer(), nullable=False),
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(length=20), nullable=False),
        sa.Column("occurred_at", TIMESTAMP, nullable=False),
        sa.Column("old_price", decimal(14, 2), nullable=True),
        sa.Column("new_price", decimal(14, 2), nullable=True),
        sa.Column("currency", sa.String(length=3), nullable=True),
        sa.ForeignKeyConstraint(
            ["listing_id"], ["listings.id"], name=op.f("fk_listing_events_listing_id_listings"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["run_id"], ["pipeline_runs.id"], name=op.f("fk_listing_events_run_id_pipeline_runs")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_listing_events")),
    )
    with op.batch_alter_table("listing_events", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_listing_events_event_type"), ["event_type"], unique=False)
        batch_op.create_index(
            batch_op.f("ix_listing_events_listing_id_occurred_at"), ["listing_id", "occurred_at"], unique=False
        )
        batch_op.create_index(batch_op.f("ix_listing_events_run_id"), ["run_id"], unique=False)

    with op.batch_alter_table("listing_observations", schema=None) as batch_op:
        batch_op.add_column(sa.Column("price_dated_on", sa.Date(), nullable=True))

    with op.batch_alter_table("listings", schema=None) as batch_op:
        batch_op.add_column(sa.Column("state", sa.String(length=10), server_default="unknown", nullable=False))
        batch_op.add_column(sa.Column("state_changed_at", TIMESTAMP, nullable=True))
        batch_op.add_column(sa.Column("category_text", sa.String(length=300), nullable=True))
        batch_op.add_column(sa.Column("brand", sa.String(length=80), nullable=True))
        batch_op.add_column(sa.Column("collection", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("reference_key", sa.String(length=60), nullable=True))
        batch_op.add_column(sa.Column("reference_display", sa.String(length=80), nullable=True))
        batch_op.add_column(sa.Column("identity_origin", sa.String(length=10), nullable=True))
        batch_op.add_column(sa.Column("match_explanation", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("matcher_version", sa.String(length=10), nullable=True))
        batch_op.create_index(batch_op.f("ix_listings_brand_reference_key"), ["brand", "reference_key"], unique=False)
        batch_op.create_index(batch_op.f("ix_listings_state"), ["state"], unique=False)

    with op.batch_alter_table("sources", schema=None) as batch_op:
        batch_op.add_column(sa.Column("provider_id", sa.Integer(), nullable=True))
        batch_op.create_index(batch_op.f("ix_sources_provider_id"), ["provider_id"], unique=False)
        batch_op.create_foreign_key(
            batch_op.f("fk_sources_provider_id_providers"), "providers", ["provider_id"], ["id"]
        )


def downgrade() -> None:
    with op.batch_alter_table("sources", schema=None) as batch_op:
        batch_op.drop_constraint(batch_op.f("fk_sources_provider_id_providers"), type_="foreignkey")
        batch_op.drop_index(batch_op.f("ix_sources_provider_id"))
        batch_op.drop_column("provider_id")

    with op.batch_alter_table("listings", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_listings_state"))
        batch_op.drop_index(batch_op.f("ix_listings_brand_reference_key"))
        batch_op.drop_column("matcher_version")
        batch_op.drop_column("match_explanation")
        batch_op.drop_column("identity_origin")
        batch_op.drop_column("reference_display")
        batch_op.drop_column("reference_key")
        batch_op.drop_column("collection")
        batch_op.drop_column("brand")
        batch_op.drop_column("category_text")
        batch_op.drop_column("state_changed_at")
        batch_op.drop_column("state")

    with op.batch_alter_table("listing_observations", schema=None) as batch_op:
        batch_op.drop_column("price_dated_on")

    with op.batch_alter_table("listing_events", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_listing_events_run_id"))
        batch_op.drop_index(batch_op.f("ix_listing_events_listing_id_occurred_at"))
        batch_op.drop_index(batch_op.f("ix_listing_events_event_type"))

    op.drop_table("listing_events")
    with op.batch_alter_table("source_contracts", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_source_contracts_source_id_effective_to"))

    op.drop_table("source_contracts")
    with op.batch_alter_table("price_statistics", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_price_statistics_scope_type_scope_key"))
        batch_op.drop_index(batch_op.f("ix_price_statistics_run_id"))

    op.drop_table("price_statistics")
    with op.batch_alter_table("publications", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_publications_published_at"))

    op.drop_table("publications")
    op.drop_table("providers")
