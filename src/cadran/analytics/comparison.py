"""The same new watch in two sources: a list price next to a displayed price.

The gap describes two commercial practices for a new watch. It is neither a depreciation, nor a return,
nor a second-hand value. Prices of pre-owned watches never enter this comparison.
"""

from collections import defaultdict
from collections.abc import Iterable
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum
from itertools import combinations

from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cadran.analytics.statistics import RATIO, quantile
from cadran.models import RETAIL_TYPES, ItemKind, ListingState, PriceType
from cadran.storage.schema import ListingObservationRow, ListingRow, SourceRow

DIAMETER_TOLERANCE_MM = Decimal(1)
"""Two sources round, or measure with the crown. Beyond one millimetre they describe different watches."""


class Verdict(StrEnum):
    COMPARABLE = "comparable"
    GTIN_CONFLICT = "gtin_conflict"
    """Both sources give a valid product code, and the codes differ."""
    DIAMETER_CONFLICT = "diameter_conflict"


class SourcePrice(BaseModel):
    model_config = ConfigDict(frozen=True)

    source_id: str
    price_type: PriceType
    price_eur: Decimal
    observed_on: date
    price_dated_on: date | None
    url: str | None
    gtin: str | None
    case_diameter_mm: Decimal | None
    listings: int
    """Listings of this reference in the source. The lowest price is kept, because it can be paid."""


class Comparison(BaseModel):
    model_config = ConfigDict(frozen=True)

    brand: str
    reference: str
    prices: tuple[SourcePrice, SourcePrice]
    verdict: Verdict
    gap_eur: Decimal | None
    """Second price minus first price. ``None`` when the watches may differ."""
    gap_ratio: Decimal | None
    days_apart: int


def compare_new_watches(session: Session, sources: Iterable[str], as_of: date, max_age_days: int) -> list[Comparison]:
    """References described by at least two of the given sources, new watches only."""
    allowed = sorted(sources)
    recent = (
        select(ListingObservationRow.listing_id, func.max(ListingObservationRow.observed_on).label("day"))
        .where(ListingObservationRow.observed_on <= as_of)
        .group_by(ListingObservationRow.listing_id)
        .subquery()
    )
    rows = session.execute(
        select(SourceRow.code, ListingRow, ListingObservationRow)
        .join(ListingRow, ListingRow.source_id == SourceRow.id)
        .join(ListingObservationRow, ListingObservationRow.listing_id == ListingRow.id)
        .join(recent, (recent.c.listing_id == ListingRow.id) & (recent.c.day == ListingObservationRow.observed_on))
        .where(
            SourceRow.code.in_(allowed),
            ListingRow.item_kind == ItemKind.WATCH.value,
            ListingRow.state == ListingState.ACTIVE.value,
            ListingRow.brand.is_not(None),
            ListingRow.reference_key.is_not(None),
            ListingObservationRow.price_eur.is_not(None),
            ListingObservationRow.price_type.in_(sorted(RETAIL_TYPES)),
            ListingObservationRow.observed_on > as_of - timedelta(days=max_age_days),
        )
    )
    found: dict[tuple[str, str], dict[str, list[tuple[ListingRow, ListingObservationRow]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for code, listing, observation in rows:
        found[listing.brand or "", listing.reference_key or ""][code].append((listing, observation))
    return [
        _compare(brand, (_source_price(first, held[first]), _source_price(second, held[second])), held[first][0][0])
        for (brand, _), held in sorted(found.items())
        for first, second in combinations(sorted(held, key=lambda code: _order(held[code][0][1], code)), 2)
    ]


def summary(comparisons: Iterable[Comparison], min_references: int) -> dict[tuple[str, str], dict[str, Decimal | int]]:
    """Median gap of each pair of sources, given only above the threshold."""
    ratios: dict[tuple[str, str], list[Decimal]] = defaultdict(list)
    for item in comparisons:
        if item.gap_ratio is not None:
            ratios[item.prices[0].source_id, item.prices[1].source_id].append(item.gap_ratio)
    result: dict[tuple[str, str], dict[str, Decimal | int]] = {}
    for pair, values in ratios.items():
        result[pair] = {"references": len(values)}
        if len(values) >= min_references:
            result[pair]["median_gap_ratio"] = quantile(sorted(values), Decimal("0.5")).quantize(RATIO)
    return result


def _order(observation: ListingObservationRow, code: str) -> tuple[bool, str]:
    """The list price of the brand comes first: the other price is read against it."""
    return observation.price_type != PriceType.RETAIL_LIST.value, code


def _source_price(code: str, held: list[tuple[ListingRow, ListingObservationRow]]) -> SourcePrice:
    listing, observation = min(held, key=lambda pair: (pair[1].price_eur or Decimal(0), pair[0].id))
    return SourcePrice(
        source_id=code,
        price_type=PriceType(observation.price_type),
        price_eur=observation.price_eur or Decimal(0),
        observed_on=observation.observed_on,
        price_dated_on=observation.price_dated_on,
        url=listing.url,
        gtin=listing.gtin,
        case_diameter_mm=listing.case_diameter_mm,
        listings=len(held),
    )


def _compare(brand: str, prices: tuple[SourcePrice, SourcePrice], listing: ListingRow) -> Comparison:
    first, second = prices
    verdict = Verdict.COMPARABLE
    if first.gtin and second.gtin and first.gtin != second.gtin:
        verdict = Verdict.GTIN_CONFLICT
    elif (
        first.case_diameter_mm
        and second.case_diameter_mm
        and abs(first.case_diameter_mm - second.case_diameter_mm) > DIAMETER_TOLERANCE_MM
    ):
        verdict = Verdict.DIAMETER_CONFLICT
    gap = second.price_eur - first.price_eur if verdict is Verdict.COMPARABLE else None
    return Comparison(
        brand=brand,
        reference=listing.reference_display or listing.reference_key or "",
        prices=prices,
        verdict=verdict,
        gap_eur=gap,
        gap_ratio=None if gap is None else (gap / first.price_eur).quantize(RATIO),
        days_apart=abs((_dated(first) - _dated(second)).days),
    )


def _dated(price: SourcePrice) -> date:
    return price.price_dated_on or price.observed_on
