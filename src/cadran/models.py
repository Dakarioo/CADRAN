"""Domain models shared by collectors, transformations and storage."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class DataOrigin(StrEnum):
    """Real and synthetic data never share a database."""

    REAL = "real"
    SYNTHETIC = "synthetic"


class PriceType(StrEnum):
    """None of these is a sale price: CADRAN has no access to concluded sales."""

    ASKING = "asking"
    CURRENT_BID = "current_bid"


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
    fetched_at: datetime
    truncated: bool = False
