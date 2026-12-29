"""Shape of the public files. A frontend reads these files, and nothing else: it never knows the database.

Versioning: a new optional field raises the minor version. Removing, renaming or retyping a field raises the
major one. ``schemas/exports/`` keeps the JSON Schema and one synthetic example of every published version.
"""

from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from cadran.contracts.models import SourceKind
from cadran.models import DataOrigin

SCHEMA_VERSION = "2.1"

Euros = Annotated[float, Field(gt=0, description="Montant en euros")]
Ratio = Annotated[float, Field(description="Rapport sans unité : 0,05 signifie 5 %")]


class Availability(StrEnum):
    AVAILABLE = "available"
    PARTIAL = "partial"
    """The value is exact for what the source covers, and the source leaves out a known part."""
    INSUFFICIENT_DATA = "insufficient_data"
    STALE = "stale"
    NOT_AUTHORIZED = "not_authorized"


class Public(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class PublicSource(Public):
    source_id: str
    provider: str
    license: str
    attribution: str
    """To be shown next to any value drawn from this source."""
    terms_url: str
    coverage_limits: str | None


class Envelope(Public):
    """Common to every file."""

    schema_version: str = Field(default=SCHEMA_VERSION, pattern=r"^2\.\d+$")
    name: str
    data_origin: DataOrigin
    """``synthetic`` marks invented data: a site must refuse to show it."""
    generated_at: datetime
    data_as_of: date | None
    status: Availability
    perimeter: str
    price_nature: dict[str, str]
    observations: int = Field(ge=0)
    sources: tuple[PublicSource, ...]
    methodology: str
    restrictions: tuple[str, ...]
    warning: str


class PublicStatistic(Public):
    source_id: str
    price_type: str
    status: Availability
    unit: Literal["EUR"] = "EUR"
    as_of: date
    last_observed_on: date | None
    window_days: int
    method_version: str
    listings: int
    references: int
    observations: int
    min_eur: Euros | None
    q1_eur: Euros | None
    median_eur: Euros | None
    q3_eur: Euros | None
    max_eur: Euros | None
    iqr_eur: float | None
    dispersion: Ratio | None
    change_7d: Ratio | None
    change_7d_listings: int
    change_30d: Ratio | None
    change_30d_listings: int


class GroupStatistic(PublicStatistic):
    group: str


class BrandStatistic(PublicStatistic):
    brand: str


class ModelStatistic(BrandStatistic):
    collection: str


class Totals(Public):
    """Counts over the sources whose contract allows publishing aggregates."""

    references: int
    brands: int
    priced_watches: int
    references_in_several_sources: int
    catalog_references: int
    catalog_references_observed: int


class MarketOverviewData(Public):
    totals: Totals
    statistics: tuple[PublicStatistic, ...]
    categories: tuple[GroupStatistic, ...]
    countries: tuple[GroupStatistic, ...]
    conditions: tuple[GroupStatistic, ...]


class MarketOverview(Envelope):
    name: Literal["market_overview"] = "market_overview"
    data: MarketOverviewData


class BrandsSummaryData(Public):
    brands: tuple[BrandStatistic, ...]
    models: tuple[ModelStatistic, ...]


class BrandsSummary(Envelope):
    name: Literal["brands_summary"] = "brands_summary"
    data: BrandsSummaryData


class RecordedPrice(Public):
    source_id: str
    price_type: str
    price_label: str
    amount: float
    currency: str
    price_eur: Euros
    price_dated_on: date | None
    observed_on: date
    url: str | None


class ReferencePrice(Public):
    watch_id: str
    brand: str
    collection: str
    model: str
    reference: str
    status: Availability
    prices: tuple[RecordedPrice, ...]
    statistics: tuple[PublicStatistic, ...]


class ReferencePrices(Envelope):
    name: Literal["reference_prices"] = "reference_prices"
    data: tuple[ReferencePrice, ...]


class SeriesPoint(Public):
    day: date
    """Day of the latest observation used."""
    listings: int
    q1_eur: Euros | None
    median_eur: Euros | None
    q3_eur: Euros | None


class PriceSeries(Public):
    """Statistics of one perimeter, day after day. A move may come from the assortment, not from prices."""

    source_id: str
    price_type: str
    brand: str | None
    """``null`` for the whole source."""
    status: Availability
    points: tuple[SeriesPoint, ...]


class RecordedPoint(Public):
    observed_on: date
    price_dated_on: date | None
    amount: float


class ReferenceSeries(Public):
    """Price of one reference in one source: first observation, each change, latest observation."""

    watch_id: str
    source_id: str
    price_type: str
    currency: str
    points: tuple[RecordedPoint, ...]


class IndexValue(Public):
    day: date
    value: float


class PublicIndex(Public):
    source_id: str
    price_type: str
    status: Availability
    index_version: str
    reasons: tuple[str, ...]
    base_day: date | None
    last_day: date | None
    dates: int
    panel: int
    coverage: float | None
    points: tuple[IndexValue, ...]


class PriceHistoryData(Public):
    series: tuple[PriceSeries, ...]
    references: tuple[ReferenceSeries, ...]
    constant_indexes: tuple[PublicIndex, ...]


class PriceHistory(Envelope):
    name: Literal["price_history"] = "price_history"
    data: PriceHistoryData


class ComparedPrice(Public):
    source_id: str
    price_type: str
    price_label: str
    price_eur: Euros
    price_dated_on: date | None
    observed_on: date
    url: str | None


class ComparedReference(Public):
    brand: str
    reference: str
    verdict: Literal["comparable", "gtin_conflict", "diameter_conflict"]
    prices: tuple[ComparedPrice, ComparedPrice]
    gap_eur: float | None
    gap_ratio: Ratio | None
    days_apart: int


class ComparedSources(Public):
    sources: tuple[str, str]
    status: Availability
    references: int
    median_gap_ratio: Ratio | None


class PriceComparisonData(Public):
    pairs: tuple[ComparedSources, ...]
    references: tuple[ComparedReference, ...]


class PriceComparison(Envelope):
    name: Literal["price_comparison"] = "price_comparison"
    data: PriceComparisonData


class AreaMedian(Public):
    area: str = Field(pattern=r"^[A-Z]{2}$")
    """Country of the sellers."""
    listings: int
    sellers: int
    amount: float
    amount_eur: Euros | None
    gap_ratio: Ratio
    """Gap with the median of every country."""


class MedianPoint(Public):
    snapshot_on: date
    amount: float
    amount_eur: Euros | None


class SecondHandReference(Public):
    """Median of the prices asked for one pre-owned reference, as computed by its publisher."""

    source_id: str
    price_type: str
    price_label: str
    watch_id: str | None
    """``null`` when the reference is not in the verified catalogue."""
    brand: str
    model: str
    reference: str
    status: Availability
    snapshot_on: date
    currency: str
    amount: float
    amount_eur: Euros | None
    fx_rate_date: date | None
    listings_located: int
    """Listings of the countries shown: the worldwide median rests on at least that many."""
    areas: tuple[AreaMedian, ...]
    history: tuple[MedianPoint, ...]
    """One point for each edition, never presented as a trend before enough editions exist."""


class SecondHandMarketData(Public):
    editions: tuple[date, ...]
    references: tuple[SecondHandReference, ...]


class SecondHandMarket(Envelope):
    name: Literal["second_hand_market"] = "second_hand_market"
    data: SecondHandMarketData


class CoveredSource(Public):
    source_id: str
    status: Availability
    listings: int
    watches: int
    brands: int
    references: int
    priced: int
    catalog_references: int
    first_day: date
    last_day: date
    filled: dict[str, float]


class SourceOverlap(Public):
    sources: tuple[str, str]
    brands: int
    references: int


class ClosedSource(Public):
    source_id: str
    provider: str
    status: Literal[Availability.NOT_AUTHORIZED] = Availability.NOT_AUTHORIZED
    reason: str


class SourceCoverageData(Public):
    sources: tuple[CoveredSource, ...]
    overlaps: tuple[SourceOverlap, ...]
    closed: tuple[ClosedSource, ...]


class SourceCoverage(Envelope):
    name: Literal["source_coverage"] = "source_coverage"
    data: SourceCoverageData


class FreshSource(Public):
    source_id: str
    kind: SourceKind
    status: Availability
    first_day: date
    last_day: date
    age_days: int
    observations: int


class DataFreshness(Envelope):
    name: Literal["data_freshness"] = "data_freshness"
    data: tuple[FreshSource, ...]


class PublicPersistence(Public):
    kind: Literal["temporary_relay", "local_file", "local_server", "remote_server"]
    is_long_term: bool
    guarantee: str
    run_days: int
    observation_days: int


class PublicSourceState(Public):
    source_id: str
    provider: str
    state: Literal["healthy", "degraded", "failed", "disabled", "waiting_for_permission"]
    reasons: tuple[str, ...]
    last_attempt_at: datetime | None
    last_success_at: datetime | None
    consecutive_failures: int
    success_rate: float | None
    attempts: int
    fetched: int | None
    valid_prices: int | None
    rejected: int | None
    matching_rate: float | None
    observations: int


class PipelineStatusData(Public):
    state: Literal["healthy", "degraded", "failed", "disabled", "waiting_for_permission"]
    last_run_at: datetime | None
    last_run_status: str | None
    last_run_trigger: str | None
    last_successful_run_at: datetime | None
    first_scheduled_run_at: datetime | None
    issues_of_last_run: dict[str, int]
    persistence: PublicPersistence
    sources: tuple[PublicSourceState, ...]


class PipelineStatus(Envelope):
    name: Literal["pipeline_status"] = "pipeline_status"
    data: PipelineStatusData


EXPORTS: tuple[type[Envelope], ...] = (
    MarketOverview,
    BrandsSummary,
    ReferencePrices,
    PriceHistory,
    PriceComparison,
    SecondHandMarket,
    SourceCoverage,
    DataFreshness,
    PipelineStatus,
)
EXPORT_NAMES: tuple[str, ...] = tuple(model.model_fields["name"].default for model in EXPORTS)
