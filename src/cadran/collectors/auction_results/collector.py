"""Documented auction results of pre-owned watches, published as an open file by MostExpensiveWatches (CC BY 4.0).

The file only holds results of at least 250,000 US dollars: it describes the top of the auction market, not
the second-hand market. The listings of dealers shown by the same site belong to them and are never read.

The amount is the one published by the auction house, in the currency of the sale. The source says for each
lot whether the buyer's fees are included. When it does not say, the price keeps a nature of its own.
"""

import re
from datetime import date, datetime

from cadran.collectors.base import HttpFetcher
from cadran.collectors.product_sheets.reader import Row, collect, read_rows, required_text
from cadran.models import CollectedListings, ItemKind, PriceType, RawListing

COLUMNS = frozenset(
    {"id", "house", "city", "sale_name", "sale_date", "lot_number", "maker", "model", "reference", "price"}
    | {"currency", "buyers_premium", "source_url"}
)
_NATURES = {
    "included": PriceType.HAMMER_WITH_FEES,
    "not_applicable": PriceType.SOLD,  # the house states that no fee applied to this sale
    "not_stated": PriceType.AUCTION_RESULT,
}
_COUNTRIES = {
    "Geneva": "CH",
    "Hong Kong": "HK",
    "London": "GB",
    "Monaco": "MC",
    "New York": "US",
    "Paris": "FR",
    "Zurich": "CH",
}
# "126595 SARO" and "AK-02" are references. "No. 007" is a serial number, "London Crash" a nickname.
_REFERENCE = re.compile(r"^(?!No?[. ])(?=.*\d)[A-Z0-9][A-Z0-9 ./\-]{1,30}$")


class AuctionResultsCollector:
    def __init__(self, http: HttpFetcher, url: str) -> None:
        self._http = http
        self._url = url

    def fetch(self, at: datetime) -> CollectedListings:
        payload = self._http.request("GET", self._url).content
        rows = read_rows(payload, source="MostExpensiveWatches", delimiter=",", required=COLUMNS)
        return collect(rows, to_raw_listing, at, payload=payload)


def to_raw_listing(row: Row) -> RawListing:
    maker, model = required_text(row, "maker"), required_text(row, "model")
    nature = _NATURES.get(required_text(row, "buyers_premium"))
    if nature is None:
        raise ValueError(f"unknown fee statement: {row['buyers_premium']}")
    return RawListing(
        external_id=required_text(row, "id"),
        title=f"{maker} {model}",
        # The page of the auction house: anyone can check the amount there.
        url=row["source_url"] or None,
        price_text=required_text(row, "price"),
        currency_text=required_text(row, "currency"),
        price_type=nature,
        price_dated_on=date.fromisoformat(required_text(row, "sale_date")),
        country=_COUNTRIES.get(row["city"]),
        brand_hint=maker,
        reference_hint=manufacturer_reference(row["reference"]),
        kind_hint=ItemKind.WATCH,
        identity_from_source=True,
    )


def manufacturer_reference(text: str) -> str | None:
    """The reference of a lot, or ``None`` when the column holds something else.

    "6262, inside caseback stamped 6239" describes a watch sold as a 6262: only the first part is read.
    """
    first = text.split(",")[0].strip()
    return first if _REFERENCE.match(first) else None
