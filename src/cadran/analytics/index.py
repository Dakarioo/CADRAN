"""Price index at constant composition: the same references, compared from one date to the next.

A median moves when expensive watches enter an assortment, although no price changed. This index only
follows references present from start to end, so that only prices can move it. It needs a history that a
young database does not have: until then it says ``insufficient_data`` and gives no value.

Method: elementary Jevons index, the unweighted geometric mean of the price ratios of each reference
between a date and the base date, in the currency of the price. No quantity is known, hence no weight.
"""

import math
from collections import defaultdict
from collections.abc import Iterable, Mapping
from datetime import date, timedelta

from pydantic import BaseModel, ConfigDict

from cadran.analytics.statistics import PricePoint, StatisticStatus
from cadran.labels import counted

INDEX_VERSION = "1"
STEP_DAYS = 7
MIN_DATES = 5
MIN_SPAN_DAYS = 90
MIN_PANEL = 30
MIN_COVERAGE = 0.7
"""Share of the references present at the base date that must still be there at the end."""
CARRY_DAYS = 14
"""A price stands for the following dates during this time. Beyond, the reference leaves the panel."""
MAX_BRAND_EFFECT = 0.02
"""Leaving out one brand may not move the last value by more than two percent."""

Key = tuple[str, str, str]
"""Brand, reference, currency."""


class IndexPoint(BaseModel):
    model_config = ConfigDict(frozen=True)

    day: date
    value: float


class ConstantIndex(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: StatisticStatus
    index_version: str = INDEX_VERSION
    reasons: tuple[str, ...]
    """Conditions that are not met. Empty when the index is published."""
    base_day: date | None
    last_day: date | None
    dates: int
    panel: int
    """References followed from the base date to the end."""
    coverage: float | None
    points: tuple[IndexPoint, ...] = ()


def constant_index(points: Iterable[PricePoint]) -> ConstantIndex:
    """Index of one source and one price type, or the list of the conditions it does not meet."""
    prices = _prices(points)
    observed = sorted({day for series in prices.values() for day in series})
    if not observed:
        return _refused(["aucun prix"], [], 0, None)
    # Sources seen every day would only add noise: one date a week, counted back from the latest.
    dates = [
        day
        for rank in range((observed[-1] - observed[0]).days // STEP_DAYS + 1)
        if (day := observed[-1] - timedelta(days=rank * STEP_DAYS)) >= observed[0]
    ][::-1]
    carried = {key: [_price_on(series, day) for day in dates] for key, series in prices.items()}
    # A date without enough prices of its own is no date at all.
    dated = [
        rank
        for rank, day in enumerate(dates)
        if any(day - timedelta(days=STEP_DAYS) < seen <= day for seen in observed)
    ]
    dates = [dates[rank] for rank in dated]
    at_base = {key: values for key, values in carried.items() if values[dated[0]] is not None}
    panel = {
        key: complete
        for key, values in at_base.items()
        if len(complete := [value for rank in dated if (value := values[rank]) is not None]) == len(dated)
    }
    coverage = len(panel) / len(at_base) if at_base else 0.0
    span = (dates[-1] - dates[0]).days
    reasons = [
        text
        for is_missing, text in (
            (len(dates) < MIN_DATES, f"{counted(len(dates), 'date hebdomadaire')} sur {MIN_DATES} nécessaires"),
            (span < MIN_SPAN_DAYS, f"{counted(span, 'jour')} d'historique sur {MIN_SPAN_DAYS} nécessaires"),
            (
                len(panel) < MIN_PANEL,
                f"{counted(len(panel), 'référence suivie')} de bout en bout sur {MIN_PANEL} nécessaires",
            ),
            (coverage < MIN_COVERAGE, f"{coverage:.0%} du panier initial encore présent sur {MIN_COVERAGE:.0%}"),
        )
        if is_missing
    ]
    if not reasons:
        gap = _largest_brand_effect(panel)
        if gap > MAX_BRAND_EFFECT:
            reasons.append(f"une seule marque déplace la dernière valeur de {gap:.1%}")
    if reasons:
        return _refused(reasons, dates, len(panel), coverage)
    return ConstantIndex(
        status=StatisticStatus.OK,
        reasons=(),
        base_day=dates[0],
        last_day=dates[-1],
        dates=len(dates),
        panel=len(panel),
        coverage=round(coverage, 4),
        points=tuple(
            IndexPoint(day=day, value=round(100 * _mean_ratio(panel.values(), rank), 2))
            for rank, day in enumerate(dates)
        ),
    )


def _refused(reasons: list[str], dates: list[date], panel: int, coverage: float | None) -> ConstantIndex:
    return ConstantIndex(
        status=StatisticStatus.INSUFFICIENT_DATA,
        reasons=tuple(reasons),
        base_day=dates[0] if dates else None,
        last_day=dates[-1] if dates else None,
        dates=len(dates),
        panel=panel,
        coverage=None if coverage is None else round(coverage, 4),
    )


def _prices(points: Iterable[PricePoint]) -> Mapping[Key, Mapping[date, float]]:
    """One price per reference and per day: the lowest, so that a listing added next to another changes nothing."""
    prices: dict[Key, dict[date, float]] = defaultdict(dict)
    for point in points:
        if point.reference_key is None:
            continue
        series = prices[point.brand, point.reference_key, point.currency]
        amount = float(point.amount)
        series[point.day] = min(amount, series.get(point.day, amount))
    return prices


def _price_on(series: Mapping[date, float], day: date) -> float | None:
    known = [seen for seen in series if day - timedelta(days=CARRY_DAYS) <= seen <= day]
    return series[max(known)] if known else None


def _mean_ratio(series: Iterable[list[float]], rank: int) -> float:
    logs = [math.log(values[rank] / values[0]) for values in series]
    return math.exp(sum(logs) / len(logs))


def _largest_brand_effect(panel: Mapping[Key, list[float]]) -> float:
    """How far the last value moves when one brand is left out."""
    whole = _mean_ratio(panel.values(), -1)
    brands = {brand for brand, _, _ in panel}
    if len(brands) < 2:  # an index of one brand claims nothing else
        return 0.0
    return max(
        abs(_mean_ratio([values for key, values in panel.items() if key[0] != brand], -1) / whole - 1)
        for brand in brands
    )
