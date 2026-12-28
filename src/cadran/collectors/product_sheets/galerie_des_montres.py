"""Galerie des Montres: prices displayed by one retailer for new watches (Licence Ouverte 2.0).

Only the dataset files are read. The rest of the site is protected by its legal notice.
"""

from datetime import datetime

from cadran.collectors.base import HttpFetcher
from cadran.collectors.product_sheets.reader import Row, collect, millimetres, read_rows, required_text
from cadran.models import CollectedListings, ItemKind, PriceType, RawListing

COLUMNS = frozenset({"reference", "marque", "titre", "prix_public_ttc_eur", "prix_promo_ttc_eur", "url_fiche"})


class GalerieDesMontresCollector:
    def __init__(self, http: HttpFetcher, url: str) -> None:
        self._http = http
        self._url = url

    def fetch(self, at: datetime) -> CollectedListings:
        payload = self._http.request("GET", self._url).content
        rows = read_rows(payload, source="Galerie des Montres", delimiter=",", required=COLUMNS)
        return collect(rows, to_raw_listing, at, payload=payload)


def to_raw_listing(row: Row) -> RawListing:
    brand, reference = required_text(row, "marque"), required_text(row, "reference")
    # The price a buyer would pay: the reduced one when there is one.
    price = row["prix_promo_ttc_eur"] or row["prix_public_ttc_eur"] or None
    return RawListing(
        external_id=f"{brand}:{reference}",
        title=required_text(row, "titre"),
        url=row["url_fiche"] or None,
        price_text=price,
        currency_text="EUR" if price else None,
        price_type=PriceType.RETAIL_OFFER,
        brand_hint=brand,
        reference_hint=reference,
        category_text=row.get("genre") or None,
        kind_hint=ItemKind.WATCH,
        identity_from_source=True,
        gtin=row.get("ean_gtin13") or None,
        case_diameter_mm=millimetres(row, "diametre_cadran_mm"),
    )
