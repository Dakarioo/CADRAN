"""Descriptive price statistics. Pure functions: no database, no clock, no source.

A sample holds one source and one price type. The unit is the listing, never the observation: a
watch seen thirty days in a row weighs as much as a watch seen once.
"""

from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

METHOD_VERSION = "2"
"""Version 2 adds dispersion and the category, country and condition perimeters. The values of version 1
are computed in the same way in version 2: a series may go through both."""
CENT = Decimal("0.01")
RATIO = Decimal("0.0001")
CHANGE_TOLERANCE = {7: 2, 30: 5}
"""How many days a compared observation may be off. Beyond, no change is given."""


class ScopeType(StrEnum):
    ALL = "all"
    BRAND = "brand"
    MODEL = "model"
    REFERENCE = "reference"
    CATEGORY = "category"
    COUNTRY = "country"
    CONDITION = "condition"


class StatisticStatus(StrEnum):
    OK = "ok"
    INSUFFICIENT_DATA = "insufficient_data"


class PricePoint(BaseModel):
    """The price of one listing on one day."""

    model_config = ConfigDict(frozen=True)

    listing_id: int
    brand: str
    collection: str | None
    reference_key: str | None
    category: str | None = None
    country: str | None = None
    condition: str | None = None
    day: date
    price_eur: Decimal
    amount: Decimal
    currency: str


class Statistic(BaseModel):
    model_config = ConfigDict(frozen=True)

    scope_type: ScopeType
    scope_key: str
    status: StatisticStatus
    listings: int
    references: int
    observations: int
    window_days: int
    last_observed_on: date
    min_eur: Decimal | None = None
    q1_eur: Decimal | None = None
    median_eur: Decimal | None = None
    q3_eur: Decimal | None = None
    max_eur: Decimal | None = None
    iqr_eur: Decimal | None = None
    dispersion: Decimal | None = None
    """Interquartile range divided by the median: comparable between cheap and expensive brands."""
    change_7d: Decimal | None = None
    change_7d_listings: int = 0
    change_30d: Decimal | None = None
    change_30d_listings: int = 0


def quantile(ordered: Sequence[Decimal], share: Decimal) -> Decimal:
    """Linear interpolation between ranks, bounds included (the default of NumPy and of R)."""
    position = share * (len(ordered) - 1)
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def compute(
    points: Iterable[PricePoint], *, as_of: date, window_days: int, min_listings: int, with_changes: bool
) -> list[Statistic]:
    """Statistics of every perimeter found in the sample.

    Perimeters below the threshold are listed as ``insufficient_data``, without any value.
    References are listed only above it: most of them have a single price, by nature.
    """
    history: dict[int, list[PricePoint]] = defaultdict(list)
    for point in points:
        if point.day <= as_of:
            history[point.listing_id].append(point)
    start = as_of - timedelta(days=window_days)
    scopes: dict[tuple[ScopeType, str], list[list[PricePoint]]] = defaultdict(list)
    for series in history.values():
        series.sort(key=lambda point: point.day)
        if series[-1].day > start:
            for scope in _scopes(series[-1]):
                scopes[scope].append(series)

    statistics = []
    for (scope_type, scope_key), group in sorted(scopes.items()):
        if scope_type is ScopeType.REFERENCE and len(group) < min_listings:
            continue
        statistics.append(
            _describe(scope_type, scope_key, group, as_of, start, window_days, min_listings, with_changes=with_changes)
        )
    return statistics


def _scopes(point: PricePoint) -> list[tuple[ScopeType, str]]:
    """A watch whose reference, category, country or condition is unknown is left out of that perimeter."""
    optional = {
        ScopeType.MODEL: point.collection and f"{point.brand}|{point.collection}",
        ScopeType.REFERENCE: point.reference_key and f"{point.brand}|{point.reference_key}",
        ScopeType.CATEGORY: point.category,
        ScopeType.COUNTRY: point.country,
        ScopeType.CONDITION: point.condition,
    }
    return [
        (ScopeType.ALL, "*"),
        (ScopeType.BRAND, point.brand),
        *((scope, key) for scope, key in optional.items() if key),
    ]


def _describe(
    scope_type: ScopeType,
    scope_key: str,
    group: list[list[PricePoint]],
    as_of: date,
    start: date,
    window_days: int,
    min_listings: int,
    *,
    with_changes: bool,
) -> Statistic:
    latest = [series[-1] for series in group]
    values: dict[str, Decimal | None] = {}
    if len(latest) >= min_listings:
        prices = sorted(point.price_eur for point in latest)
        q1, median, q3 = (quantile(prices, Decimal(part) / 4) for part in (1, 2, 3))
        values = {
            "min_eur": prices[0],
            "q1_eur": q1,
            "median_eur": median,
            "q3_eur": q3,
            "max_eur": prices[-1],
            "iqr_eur": q3 - q1,
        }
        values = {name: _rounded(value, CENT) for name, value in values.items()}
        values["dispersion"] = _rounded((q3 - q1) / median, RATIO)
    changes = {days: _changes(group, as_of, days) if with_changes else [] for days in CHANGE_TOLERANCE}
    return Statistic(
        scope_type=scope_type,
        scope_key=scope_key,
        status=StatisticStatus.OK if values else StatisticStatus.INSUFFICIENT_DATA,
        listings=len(latest),
        references=len({(point.brand, point.reference_key) for point in latest if point.reference_key}),
        observations=sum(point.day > start for series in group for point in series),
        window_days=window_days,
        last_observed_on=max(point.day for point in latest),
        **values,
        **{f"change_{days}d_listings": len(ratios) for days, ratios in changes.items()},
        **{
            f"change_{days}d": _rounded(quantile(sorted(ratios), Decimal("0.5")), RATIO)
            for days, ratios in changes.items()
            if len(ratios) >= min_listings
        },
    )


def _changes(group: Iterable[Sequence[PricePoint]], as_of: date, days: int) -> list[Decimal]:
    """Relative change of each listing observed at both dates, in its own currency.

    Comparing the same listings keeps the arrival of expensive watches from looking like a rise,
    and the original currency keeps exchange rates out of it.
    """
    tolerance = timedelta(days=CHANGE_TOLERANCE[days])
    reference_day = as_of - timedelta(days=days)
    ratios = []
    for series in group:
        now = series[-1]
        earlier = [point for point in series if reference_day - tolerance <= point.day <= reference_day]
        if earlier and now.day >= as_of - tolerance and earlier[-1].currency == now.currency:
            ratios.append(now.amount / earlier[-1].amount - 1)
    return ratios


def _rounded(value: Decimal | None, step: Decimal) -> Decimal | None:
    return None if value is None else value.quantize(step, ROUND_HALF_UP)


def by_scope(statistics: Iterable[Statistic], scope_type: ScopeType) -> Mapping[str, Statistic]:
    return {statistic.scope_key: statistic for statistic in statistics if statistic.scope_type is scope_type}
