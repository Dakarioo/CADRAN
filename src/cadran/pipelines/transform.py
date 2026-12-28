"""From a raw listing to a normalised, classified and matched one. Pure functions, no I/O."""

from datetime import date

from cadran.contracts.models import SourceContract
from cadran.matching.matcher import CatalogMatcher, MatchResult, explain
from cadran.models import RawListing
from cadran.normalization.classify import Classification, category_kind, classify, with_category
from cadran.normalization.fx import RateTable
from cadran.normalization.price import PriceStatus, parse_price
from cadran.normalization.reference import reference_key
from cadran.normalization.text import clean
from cadran.storage.repository import NormalizedListing, ProductIdentity

_REQUIRED = frozenset({"external_id", "title", "price_type"})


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
    readable = price.status in (PriceStatus.OK, PriceStatus.UNKNOWN_CURRENCY, PriceStatus.AMBIGUOUS_CURRENCY)
    return NormalizedListing(
        raw=raw,
        price=price,
        conversion=rates.convert(price.amount if readable else None, price.currency, on),
        classification=classification,
        match=match,
        explanation=explain(match, evidence, classification.kind, classification.rule),
        identity=_identify(raw, match, matcher),
    )


def _classify(raw: RawListing, *, has_reference: bool, brands: tuple[str, ...]) -> Classification:
    from_title = classify(raw.title, has_reference=has_reference, brands=brands)
    if raw.kind_hint is not None:
        # The scope of the source is documented: its titles describe the product, they do not sell parts.
        return Classification(raw.kind_hint, "source_scope")
    return with_category(from_title, category_kind(raw.category_text) if raw.category_text else None)


def _identify(raw: RawListing, match: MatchResult, matcher: CatalogMatcher) -> ProductIdentity | None:
    """The catalogue first. Otherwise, a brand and a reference stated by a product database."""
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
    if raw.identity_from_source and raw.brand_hint and raw.reference_hint:
        brand = clean(raw.brand_hint)
        key = reference_key(brand, raw.reference_hint)
        if key:
            return ProductIdentity(
                brand=brand,
                reference_key=key,
                reference_display=clean(raw.reference_hint),
                collection=own_collection,
                origin="source",
            )
    return None
