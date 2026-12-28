"""From a raw listing to a normalised, classified and matched one. Pure functions, no I/O."""

from datetime import date

from cadran.catalog.brands import canonical_brand
from cadran.contracts.models import SourceContract
from cadran.matching.matcher import CatalogMatcher, MatchResult, explain
from cadran.models import TRANSACTION_TYPES, RawListing
from cadran.normalization.attributes import condition_grade, watch_category
from cadran.normalization.classify import (
    Classification,
    category_kind,
    classify,
    leading_accessory,
    with_category,
)
from cadran.normalization.fx import RateTable
from cadran.normalization.gtin import valid_gtin
from cadran.normalization.price import PriceStatus, parse_price
from cadran.normalization.reference import reference_key
from cadran.normalization.text import clean
from cadran.storage.repository import NormalizedListing, ProductIdentity

_REQUIRED = frozenset({"external_id", "title", "price_type", "condition_hint"})
"""``condition_hint`` is only a reading of ``condition_text``: it is ignored when that field is refused."""


def restrict(raw: RawListing, contract: SourceContract) -> RawListing:
    """Drop every field the contract does not name, before anything is stored."""
    refused = set(RawListing.model_fields) - set(contract.allowed_fields) - _REQUIRED
    defaults = {name: RawListing.model_fields[name].get_default() for name in refused}
    return raw.model_copy(update=defaults)


def normalize(raw: RawListing, matcher: CatalogMatcher, rates: RateTable, on: date) -> NormalizedListing:
    price = parse_price(raw.price_text, raw.currency_text)
    evidence = matcher.read(raw.title, brand_hint=raw.brand_hint, reference_hint=raw.reference_hint)
    classification = _classify(raw, has_reference=bool(evidence.found), brands=matcher.brands)
    match = matcher.decide(raw.title, classification.kind, evidence)
    # A sale is converted at the rate of its own day, whenever CADRAN happens to read it.
    if raw.price_type in TRANSACTION_TYPES and raw.price_dated_on is not None:
        on = raw.price_dated_on
    readable = price.status in (PriceStatus.OK, PriceStatus.UNKNOWN_CURRENCY, PriceStatus.AMBIGUOUS_CURRENCY)
    return NormalizedListing(
        raw=raw.model_copy(update={"gtin": valid_gtin(raw.gtin)}),
        price=price,
        conversion=rates.convert(price.amount if readable else None, price.currency, on),
        classification=classification,
        match=match,
        explanation=explain(match, evidence, classification.kind, classification.rule),
        identity=_identify(raw, match, matcher),
        condition=(raw.condition_hint or condition_grade(raw.condition_text)) if raw.condition_text else None,
        category=watch_category(raw.category_text),
    )


def _classify(raw: RawListing, *, has_reference: bool, brands: tuple[str, ...]) -> Classification:
    from_title = classify(raw.title, has_reference=has_reference, brands=brands)
    if raw.kind_hint is not None:
        # The scope of the source is documented: its titles describe the product, they do not sell parts.
        # A product file may still hold a battery or a strap, named as such at the very start of its title.
        accessory = leading_accessory(raw.title)
        if accessory is not None:
            return Classification(accessory, "accessory_in_product_file")
        return Classification(raw.kind_hint, "source_scope")
    return with_category(from_title, category_kind(raw.category_text) if raw.category_text else None)


def _identify(raw: RawListing, match: MatchResult, matcher: CatalogMatcher) -> ProductIdentity | None:
    """The catalogue first. Otherwise, a brand and a reference stated by a product database.

    A documented sale may lack the reference: many auction lots are unique pieces without any.
    """
    # Within a product database, its own collection names keep one collection in one piece.
    own_collection = clean(raw.collection_hint) if raw.identity_from_source and raw.collection_hint else None
    if match.watch_id is not None and match.is_reliable:
        watch = matcher.watch(match.watch_id)
        return ProductIdentity(
            brand=watch.brand,
            reference_key=watch.reference_key,
            reference_display=watch.reference_number,
            collection=own_collection or watch.collection,
            origin="catalog",
        )
    if not raw.identity_from_source or not raw.brand_hint:
        return None
    brand = canonical_brand(raw.brand_hint)
    key = reference_key(brand, raw.reference_hint) if raw.reference_hint else None
    if not key and raw.price_type not in TRANSACTION_TYPES:
        return None
    return ProductIdentity(
        brand=brand,
        reference_key=key or None,
        reference_display=clean(raw.reference_hint) if key and raw.reference_hint else None,
        collection=own_collection,
        origin="source",
    )
