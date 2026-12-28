"""From a raw listing to a normalised, classified and matched one. Pure function, no I/O."""

from datetime import date

from cadran.matching.matcher import CatalogMatcher
from cadran.models import RawListing
from cadran.normalization.classify import classify
from cadran.normalization.fx import RateTable
from cadran.normalization.price import PriceStatus, parse_price
from cadran.storage.repository import NormalizedListing


def normalize(raw: RawListing, matcher: CatalogMatcher, rates: RateTable, on: date) -> NormalizedListing:
    price = parse_price(raw.price_text, raw.currency_text)
    evidence = matcher.read(raw.title, brand_hint=raw.brand_hint, reference_hint=raw.reference_hint)
    classification = classify(raw.title, has_reference=bool(evidence.found), brands=matcher.brands)
    readable = price.status in (PriceStatus.OK, PriceStatus.UNKNOWN_CURRENCY, PriceStatus.AMBIGUOUS_CURRENCY)
    return NormalizedListing(
        raw=raw,
        price=price,
        conversion=rates.convert(price.amount if readable else None, price.currency, on),
        classification=classification,
        match=matcher.decide(raw.title, classification.kind, evidence),
    )
