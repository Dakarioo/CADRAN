"""Relational model, shared by SQLite and PostgreSQL. ``migrations/`` creates and evolves it.

Only portable types are used. Timestamps are stored in UTC and come back timezone-aware.
"""

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    Dialect,
    Float,
    ForeignKey,
    Index,
    MetaData,
    Numeric,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import TypeEngine

from cadran.utils.clock import ensure_utc


class UtcDateTime(TypeDecorator[datetime]):
    """Refuse naive datetimes on the way in, restore UTC on the way out (SQLite drops it)."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        return None if value is None else ensure_utc(value)

    def process_result_value(self, value: Any | None, dialect: Dialect) -> datetime | None:
        if not isinstance(value, datetime):
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


class FixedDecimal(TypeDecorator[Decimal]):
    """NUMERIC on PostgreSQL; on SQLite, a float rounded back to the declared scale."""

    impl = Numeric
    cache_ok = True

    def __init__(self, precision: int, scale: int) -> None:
        super().__init__(precision, scale)
        self.scale = scale

    def load_dialect_impl(self, dialect: Dialect) -> TypeEngine[Any]:
        return dialect.type_descriptor(Float() if dialect.name == "sqlite" else self.impl_instance)

    def process_bind_param(self, value: Decimal | None, dialect: Dialect) -> Any:
        if value is None:
            return None
        return float(value) if dialect.name == "sqlite" else value

    def process_result_value(self, value: Any | None, dialect: Dialect) -> Decimal | None:
        return None if value is None else Decimal(f"{value:.{self.scale}f}")


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


class WatchRow(Base):
    __tablename__ = "watches"
    __table_args__ = (UniqueConstraint("brand", "reference_key"),)

    watch_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    brand: Mapped[str] = mapped_column(String(80))
    collection: Mapped[str] = mapped_column(String(120))
    model: Mapped[str] = mapped_column(String(160))
    reference_number: Mapped[str] = mapped_column(String(60))
    reference_key: Mapped[str] = mapped_column(String(60), index=True)
    display_name: Mapped[str] = mapped_column(String(240))
    movement_type: Mapped[str | None] = mapped_column(String(20))
    case_material: Mapped[str | None] = mapped_column(String(40))
    case_diameter_mm: Mapped[Decimal | None] = mapped_column(FixedDecimal(5, 2))
    water_resistance_m: Mapped[int | None]
    release_year: Mapped[int | None]
    discontinued_year: Mapped[int | None]
    source_url: Mapped[str] = mapped_column(Text)
    source_verified_at: Mapped[date] = mapped_column(Date)
    verification_method: Mapped[str] = mapped_column(String(20))


class ProviderRow(Base):
    """Organisation that supplies one or several sources."""

    __tablename__ = "providers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    country: Mapped[str | None] = mapped_column(String(10))
    url: Mapped[str] = mapped_column(Text)


class SourceRow(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    provider_id: Mapped[int | None] = mapped_column(ForeignKey("providers.id"), index=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(160))
    kind: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20))
    license: Mapped[str] = mapped_column(String(160))
    attribution: Mapped[str] = mapped_column(String(200))
    terms_url: Mapped[str] = mapped_column(Text)
    redistribution_allowed: Mapped[bool]
    price_modeling_allowed: Mapped[bool]
    retention_days: Mapped[int | None]


class SourceContractRow(Base):
    """Every version of a contract applied by CADRAN. The current one has no ``effective_to``."""

    __tablename__ = "source_contracts"
    __table_args__ = (Index(None, "source_id", "effective_to"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id", ondelete="CASCADE"))
    content_hash: Mapped[str] = mapped_column(String(64))
    permission_status: Mapped[str] = mapped_column(String(20))
    terms: Mapped[dict[str, Any]] = mapped_column(JSON)
    last_verified_at: Mapped[date] = mapped_column(Date)
    expires_at: Mapped[date | None] = mapped_column(Date)
    effective_from: Mapped[datetime] = mapped_column(UtcDateTime)
    effective_to: Mapped[datetime | None] = mapped_column(UtcDateTime)


class PipelineRunRow(Base):
    __tablename__ = "pipeline_runs"
    __table_args__ = (Index(None, "started_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    run_uid: Mapped[str] = mapped_column(String(36), unique=True)
    data_origin: Mapped[str] = mapped_column(String(10))
    mode: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10))
    started_at: Mapped[datetime] = mapped_column(UtcDateTime)
    finished_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    trigger: Mapped[str] = mapped_column(String(20), server_default="unknown")
    """What started the run. A run asked for by hand never counts as a scheduled success."""
    steps: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class ExchangeRateRow(Base):
    __tablename__ = "exchange_rates"
    __table_args__ = (
        UniqueConstraint("source_id", "currency", "rate_date"),
        CheckConstraint("rate > 0", name="rate_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"))
    currency: Mapped[str] = mapped_column(String(3))
    rate_date: Mapped[date] = mapped_column(Date)
    rate: Mapped[Decimal] = mapped_column(FixedDecimal(18, 6))
    retrieved_at: Mapped[datetime] = mapped_column(UtcDateTime)


class ListingRow(Base):
    """One row per listing, however many days it is observed."""

    __tablename__ = "listings"
    __table_args__ = (
        UniqueConstraint("source_id", "external_id"),
        CheckConstraint("external_id <> ''", name="external_id_not_empty"),
        CheckConstraint("match_confidence >= 0 AND match_confidence <= 1", name="confidence_range"),
        CheckConstraint("last_seen_at >= first_seen_at", name="seen_order"),
        Index(None, "brand", "reference_key"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"))
    external_id: Mapped[str] = mapped_column(String(300))
    url: Mapped[str | None] = mapped_column(Text)
    raw_title: Mapped[str] = mapped_column(Text)
    country: Mapped[str | None] = mapped_column(String(80))
    listed_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    first_seen_at: Mapped[datetime] = mapped_column(UtcDateTime)
    last_seen_at: Mapped[datetime] = mapped_column(UtcDateTime, index=True)
    fingerprint: Mapped[str] = mapped_column(String(64), index=True)

    state: Mapped[str] = mapped_column(String(10), index=True, server_default="unknown")
    state_changed_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    category_text: Mapped[str | None] = mapped_column(String(300))

    # Identity: from the catalogue when matched, otherwise from a source that is a product database.
    brand: Mapped[str | None] = mapped_column(String(80))
    collection: Mapped[str | None] = mapped_column(String(160))
    reference_key: Mapped[str | None] = mapped_column(String(60))
    reference_display: Mapped[str | None] = mapped_column(String(80))
    identity_origin: Mapped[str | None] = mapped_column(String(10))
    gtin: Mapped[str | None] = mapped_column(String(14), index=True)
    case_diameter_mm: Mapped[Decimal | None] = mapped_column(FixedDecimal(5, 2))
    category: Mapped[str | None] = mapped_column(String(20))

    # What makes two pre-owned watches of one reference differ.
    condition_grade: Mapped[str | None] = mapped_column(String(20))
    production_year: Mapped[int | None]
    has_box: Mapped[bool | None]
    has_papers: Mapped[bool | None]

    item_kind: Mapped[str] = mapped_column(String(20), index=True)
    item_kind_rule: Mapped[str] = mapped_column(String(60))
    watch_id: Mapped[str | None] = mapped_column(ForeignKey("watches.watch_id"), index=True)
    match_status: Mapped[str] = mapped_column(String(20), index=True)
    match_method: Mapped[str] = mapped_column(String(30))
    match_confidence: Mapped[float]
    match_reason: Mapped[str] = mapped_column(String(60))
    match_candidates: Mapped[list[str]] = mapped_column(JSON, default=list)
    match_explanation: Mapped[list[str] | None] = mapped_column(JSON)
    matcher_version: Mapped[str | None] = mapped_column(String(10))

    observations: Mapped[list["ListingObservationRow"]] = relationship(
        back_populates="listing", cascade="all, delete-orphan", passive_deletes=True
    )


class ListingObservationRow(Base):
    """State of a listing on one UTC day. Running the pipeline again the same day updates it."""

    __tablename__ = "listing_observations"
    __table_args__ = (
        UniqueConstraint("listing_id", "observed_on"),
        CheckConstraint("price_amount IS NULL OR price_amount > 0", name="price_positive"),
        CheckConstraint("price_eur IS NULL OR price_eur > 0", name="price_eur_positive"),
        Index(None, "observed_on"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id", ondelete="CASCADE"))
    run_id: Mapped[int] = mapped_column(ForeignKey("pipeline_runs.id"), index=True)
    observed_on: Mapped[date] = mapped_column(Date)
    observed_at: Mapped[datetime] = mapped_column(UtcDateTime)

    raw_price: Mapped[str | None] = mapped_column(String(120))
    raw_currency: Mapped[str | None] = mapped_column(String(40))
    raw_condition: Mapped[str | None] = mapped_column(String(200))
    price_type: Mapped[str] = mapped_column(String(20))
    price_status: Mapped[str] = mapped_column(String(30))
    price_amount: Mapped[Decimal | None] = mapped_column(FixedDecimal(14, 2))
    price_currency: Mapped[str | None] = mapped_column(String(3))
    price_eur: Mapped[Decimal | None] = mapped_column(FixedDecimal(14, 2))
    conversion_status: Mapped[str] = mapped_column(String(20))
    fx_rate: Mapped[Decimal | None] = mapped_column(FixedDecimal(18, 6))
    fx_rate_date: Mapped[date | None] = mapped_column(Date)
    price_dated_on: Mapped[date | None] = mapped_column(Date)

    listing: Mapped[ListingRow] = relationship(back_populates="observations")


class ListingEventRow(Base):
    """What changed in the life of a listing. ``disappeared`` never means sold."""

    __tablename__ = "listing_events"
    __table_args__ = (Index(None, "listing_id", "occurred_at"), Index(None, "event_type"))

    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(ForeignKey("listings.id", ondelete="CASCADE"))
    run_id: Mapped[int] = mapped_column(ForeignKey("pipeline_runs.id"), index=True)
    event_type: Mapped[str] = mapped_column(String(20))
    occurred_at: Mapped[datetime] = mapped_column(UtcDateTime)
    old_price: Mapped[Decimal | None] = mapped_column(FixedDecimal(14, 2))
    new_price: Mapped[Decimal | None] = mapped_column(FixedDecimal(14, 2))
    currency: Mapped[str | None] = mapped_column(String(3))


class PriceStatisticRow(Base):
    """One descriptive statistic: a source, a price type, a perimeter and a day."""

    __tablename__ = "price_statistics"
    __table_args__ = (
        # Named by hand: the generated name exceeds the 63 characters of PostgreSQL.
        UniqueConstraint(
            "as_of", "source_id", "price_type", "scope_type", "scope_key", name="uq_price_statistics_perimeter"
        ),
        CheckConstraint("status <> 'insufficient_data' OR median_eur IS NULL", name="no_value_without_data"),
        Index(None, "scope_type", "scope_key"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int | None] = mapped_column(ForeignKey("pipeline_runs.id"), index=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id", ondelete="CASCADE"))
    as_of: Mapped[date] = mapped_column(Date)
    computed_at: Mapped[datetime] = mapped_column(UtcDateTime)
    method_version: Mapped[str] = mapped_column(String(10))
    price_type: Mapped[str] = mapped_column(String(20))
    scope_type: Mapped[str] = mapped_column(String(12))
    scope_key: Mapped[str] = mapped_column(String(250))
    status: Mapped[str] = mapped_column(String(20))
    listings: Mapped[int]
    references: Mapped[int] = mapped_column("reference_count")
    observations: Mapped[int]
    window_days: Mapped[int]
    last_observed_on: Mapped[date | None] = mapped_column(Date)
    min_eur: Mapped[Decimal | None] = mapped_column(FixedDecimal(14, 2))
    q1_eur: Mapped[Decimal | None] = mapped_column(FixedDecimal(14, 2))
    median_eur: Mapped[Decimal | None] = mapped_column(FixedDecimal(14, 2))
    q3_eur: Mapped[Decimal | None] = mapped_column(FixedDecimal(14, 2))
    max_eur: Mapped[Decimal | None] = mapped_column(FixedDecimal(14, 2))
    iqr_eur: Mapped[Decimal | None] = mapped_column(FixedDecimal(14, 2))
    dispersion: Mapped[Decimal | None] = mapped_column(FixedDecimal(9, 4))
    """Interquartile range divided by the median."""
    change_7d: Mapped[Decimal | None] = mapped_column(FixedDecimal(9, 4))
    change_7d_listings: Mapped[int]
    change_30d: Mapped[Decimal | None] = mapped_column(FixedDecimal(9, 4))
    change_30d_listings: Mapped[int]


class PublishedMedianRow(Base):
    """A median computed by its publisher, on a day and for an area. CADRAN stores it and never recomputes it."""

    __tablename__ = "published_medians"
    __table_args__ = (
        UniqueConstraint(
            "source_id", "snapshot_on", "brand", "reference_key", "area", name="uq_published_medians_perimeter"
        ),
        CheckConstraint("amount > 0", name="amount_positive"),
        Index(None, "brand", "reference_key"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id", ondelete="CASCADE"))
    run_id: Mapped[int] = mapped_column(ForeignKey("pipeline_runs.id"), index=True)
    snapshot_on: Mapped[date] = mapped_column(Date)
    brand: Mapped[str] = mapped_column(String(80))
    reference_key: Mapped[str] = mapped_column(String(60))
    reference_display: Mapped[str] = mapped_column(String(80))
    model: Mapped[str] = mapped_column(String(160))
    area: Mapped[str] = mapped_column(String(2))
    """Country of the sellers, or ``*`` for every country the publisher follows."""
    price_type: Mapped[str] = mapped_column(String(20))
    listings: Mapped[int | None]
    sellers: Mapped[int | None]
    amount: Mapped[Decimal] = mapped_column(FixedDecimal(14, 2))
    currency: Mapped[str] = mapped_column(String(3))
    amount_eur: Mapped[Decimal | None] = mapped_column(FixedDecimal(14, 2))
    fx_rate: Mapped[Decimal | None] = mapped_column(FixedDecimal(18, 6))
    fx_rate_date: Mapped[date | None] = mapped_column(Date)
    retrieved_at: Mapped[datetime] = mapped_column(UtcDateTime)


class PublicationRow(Base):
    """A set of public exports, with the checksum of each file."""

    __tablename__ = "publications"

    id: Mapped[int] = mapped_column(primary_key=True)
    published_at: Mapped[datetime] = mapped_column(UtcDateTime, index=True)
    data_as_of: Mapped[date | None] = mapped_column(Date)
    files: Mapped[dict[str, Any]] = mapped_column(JSON)


class RunLockRow(Base):
    """Held by the run in progress. Two runs on one database would write the same day twice."""

    __tablename__ = "run_locks"

    name: Mapped[str] = mapped_column(String(40), primary_key=True)
    holder: Mapped[str] = mapped_column(String(36))
    acquired_at: Mapped[datetime] = mapped_column(UtcDateTime)
    expires_at: Mapped[datetime] = mapped_column(UtcDateTime)


class QualityIssueRow(Base):
    __tablename__ = "quality_issues"
    __table_args__ = (Index(None, "run_id", "rule"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("pipeline_runs.id", ondelete="CASCADE"))
    source_code: Mapped[str | None] = mapped_column(String(40))
    listing_id: Mapped[int | None] = mapped_column(ForeignKey("listings.id", ondelete="CASCADE"), index=True)
    rule: Mapped[str] = mapped_column(String(60))
    severity: Mapped[str] = mapped_column(String(10))
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime)
