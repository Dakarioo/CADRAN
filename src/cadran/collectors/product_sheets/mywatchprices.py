"""MyWatchPrices: public prices recommended by the brands for affordable new watches (CC BY 4.0)."""

from datetime import date, datetime

from cadran.collectors.base import HttpFetcher
from cadran.collectors.product_sheets.reader import Row, collect, millimetres, read_rows, required_text
from cadran.models import CollectedListings, ItemKind, PriceType, RawListing

COLUMNS = frozenset({"marque", "modele", "collection", "reference", "prix_public_eur", "prix_public_verifie", "fiche"})


class MyWatchPricesCollector:
    def __init__(self, http: HttpFetcher, url: str) -> None:
        self._http = http
        self._url = url

    def fetch(self, at: datetime, *, url: str | None = None) -> CollectedListings:
        """Read the current file, or an earlier edition when ``url`` names one."""
        payload = self._http.request("GET", url or self._url).content
        rows = read_rows(payload, source="MyWatchPrices", delimiter=";", required=COLUMNS)
        return collect(rows, to_raw_listing, at, payload=payload)


def to_raw_listing(row: Row) -> RawListing:
    brand, reference = required_text(row, "marque"), required_text(row, "reference")
    price, checked = row["prix_public_eur"] or None, row["prix_public_verifie"]
    return RawListing(
        external_id=f"{brand}:{reference}",
        title=f"{brand} {row['modele'] or reference}",
        url=row["fiche"] or None,
        price_text=price,
        currency_text="EUR" if price else None,
        price_type=PriceType.RETAIL_LIST,
        price_dated_on=date.fromisoformat(checked) if price and checked else None,
        brand_hint=brand,
        reference_hint=reference,
        collection_hint=row["collection"] or None,
        category_text=row.get("style") or None,
        kind_hint=ItemKind.WATCH,
        identity_from_source=True,
        gtin=row.get("ean") or None,
        case_diameter_mm=millimetres(row, "diametre_mm"),
    )
