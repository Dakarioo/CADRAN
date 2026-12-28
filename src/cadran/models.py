"""Domain models shared by collectors, transformations and storage."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from cadran.normalization.attributes import ConditionGrade


class DataOrigin(StrEnum):
    """Real and synthetic data never share a database."""

    REAL = "real"
    SYNTHETIC = "synthetic"


class PriceType(StrEnum):
    """What a price means. Two types are never mixed in one statistic."""

    ASKING = "asking"
    """Asked by a seller for a watch that may be pre-owned."""
    CURRENT_BID = "current_bid"
    """Running auction: says nothing about the final price."""
    RETAIL_LIST = "retail_list"
    """Public price recommended by the brand for a new watch."""
    RETAIL_OFFER = "retail_offer"
    """Price displayed by a retailer for a new watch."""
    AUCTION_ESTIMATE = "auction_estimate"
    STARTING_PRICE = "starting_price"
    HAMMER = "hammer"
    """Winning bid, buyer's fees excluded."""
    HAMMER_WITH_FEES = "hammer_with_fees"
    AUCTION_RESULT = "auction_result"
    """Winning bid whose source does not say whether the buyer's fees are included."""
    SOLD = "sold"
    """Transaction confirmed by its source, outside auctions."""
    PROVIDER_ESTIMATE = "provider_estimate"


# Prices that describe an outcome. They are dated by their event, not by the day of collection.
TRANSACTION_TYPES = frozenset({PriceType.HAMMER, PriceType.HAMMER_WITH_FEES, PriceType.AUCTION_RESULT, PriceType.SOLD})
# Prices of new watches. They are never compared with a pre-owned price as if the watch were the same.
RETAIL_TYPES = frozenset({PriceType.RETAIL_LIST, PriceType.RETAIL_OFFER})
# Never used in statistics: neither an offer nor an outcome.
UNUSABLE_TYPES = frozenset({PriceType.CURRENT_BID, PriceType.STARTING_PRICE})


class ListingState(StrEnum):
    ACTIVE = "active"
    MISSING = "missing"
    """Absent from the latest complete collection. This does not prove a sale."""
    REMOVED = "removed"
    """Withdrawn, as stated by the source."""
    SOLD = "sold"
    """Sale confirmed by the source."""
    UNKNOWN = "unknown"


class EventType(StrEnum):
    FIRST_SEEN = "first_seen"
    PRICE_CHANGED = "price_changed"
    DISAPPEARED = "disappeared"
    REAPPEARED = "reappeared"
    REMOVED = "removed"
    SALE_CONFIRMED = "sale_confirmed"


class ItemKind(StrEnum):
    WATCH = "watch"
    STRAP = "strap"
    CASE = "case"
    BOX = "box"
    PART = "part"
    REPAIR = "repair"
    OTHER = "other"
    AMBIGUOUS = "ambiguous"


class MatchStatus(StrEnum):
    MATCHED = "matched"  # reliable: the reference itself was found
    PROBABLE = "probable"  # consistent title, reference not confirmed
    AMBIGUOUS = "ambiguous"  # several candidates or contradictory evidence
    UNMATCHED = "unmatched"
    EXCLUDED = "excluded"  # not a complete watch: matching would be a false positive


class MatchMethod(StrEnum):
    EXACT_REFERENCE = "exact_reference"
    NORMALIZED_REFERENCE = "normalized_reference"
    PARTIAL_REFERENCE = "partial_reference"
    TITLE_FEATURES = "title_features"
    NONE = "none"


class ConversionStatus(StrEnum):
    IDENTITY = "identity"
    CONVERTED = "converted"
    STALE_RATE = "stale_rate"
    MISSING_RATE = "missing_rate"
    UNKNOWN_CURRENCY = "unknown_currency"
    NO_PRICE = "no_price"


class FrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class RawListing(FrozenModel):
    """A listing as published by its source, before any interpretation."""

    external_id: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=1000)
    url: str | None = None
    price_text: str | None = None
    currency_text: str | None = None
    price_type: PriceType = PriceType.ASKING
    condition_text: str | None = None
    country: str | None = None
    brand_hint: str | None = None
    reference_hint: str | None = None
    listed_at: AwareDatetime | None = None
    price_dated_on: date | None = None
    """Day the source says the price was valid, when it differs from the day of collection."""
    collection_hint: str | None = None
    category_text: str | None = None
    kind_hint: ItemKind | None = None
    """Kind stated by a source whose whole scope is known, for example a catalogue of watches."""
    identity_from_source: bool = False
    """The source is a product database: its brand and manufacturer reference can be trusted."""
    status_hint: ListingState | None = None
    gtin: str | None = None
    """Barcode stated by the source. Evidence only: sellers sometimes give one code to several references."""
    case_diameter_mm: Decimal | None = Field(default=None, gt=10, lt=70)
    production_year: int | None = Field(default=None, ge=1850, le=2100)
    has_box: bool | None = None
    has_papers: bool | None = None
    condition_hint: ConditionGrade | None = None
    """Condition read with the scale of the supplier. The words of the supplier stay in ``condition_text``."""


class ExchangeRate(FrozenModel):
    """Units of ``currency`` for one euro, as published by the ECB."""

    currency: str = Field(pattern=r"^[A-Z]{3}$")
    rate_date: date
    rate: Decimal = Field(gt=0)


class Conversion(FrozenModel):
    status: ConversionStatus
    amount_eur: Decimal | None = None
    rate: Decimal | None = None
    rate_date: date | None = None


class RejectedRecord(FrozenModel):
    """A record the source returned but that does not satisfy the expected schema."""

    external_id: str | None
    reason: str


class CollectedListings(FrozenModel):
    listings: tuple[RawListing, ...] = ()
    rejected: tuple[RejectedRecord, ...] = ()
    duplicates: int = 0
    """Records left out because they repeat another one exactly."""
    fetched_at: datetime
    truncated: bool = False
    columns: tuple[str, ...] = ()
    """Columns of the file that was read: a change is reported before it becomes a silent loss."""
    content_hash: str | None = None
    """Tells a source that answers without publishing anything new."""
