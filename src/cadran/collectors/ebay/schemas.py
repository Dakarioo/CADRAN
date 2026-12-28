"""Subset of the eBay Browse API answers used by CADRAN.

Seller fields are deliberately left out: usernames and feedback are personal data that the
project does not need, so they are dropped before anything reaches the pipeline.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class EbayModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="ignore", frozen=True)


class TokenResponse(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    access_token: str = Field(min_length=1, repr=False)
    expires_in: int = Field(gt=0)


class Amount(EbayModel):
    value: str
    currency: str


class ItemLocation(EbayModel):
    country: str | None = None


class Category(EbayModel):
    category_name: str | None = None


class ItemSummary(EbayModel):
    item_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    price: Amount | None = None
    current_bid_price: Amount | None = None
    buying_options: tuple[str, ...] = ()
    condition: str | None = None
    categories: tuple[Category, ...] = ()
    item_web_url: str | None = None
    item_location: ItemLocation | None = None
    item_creation_date: datetime | None = None


class SearchPage(EbayModel):
    """Items stay untyped here so that one invalid item does not discard the whole page."""

    total: int = 0
    next: str | None = None
    item_summaries: tuple[dict[str, object], ...] = ()
