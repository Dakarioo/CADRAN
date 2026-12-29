"""The index at constant composition. Prices are invented so that the right answer is known."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from cadran.analytics.index import constant_index
from cadran.analytics.statistics import PricePoint, StatisticStatus

START = date(2026, 1, 5)
WEEKS = 14


def series(name: str, prices: list[float | None], brand: str = "A") -> list[PricePoint]:
    """One observation a week. ``None`` marks a week without any."""
    return [
        PricePoint(
            listing_id=hash((brand, name)),
            brand=brand,
            collection=None,
            reference_key=name,
            day=START + timedelta(weeks=week),
            price_eur=Decimal(str(price)),
            amount=Decimal(str(price)),
            currency="EUR",
        )
        for week, price in enumerate(prices)
        if price is not None
    ]


def panel(count: int = 40, last: float = 110) -> list[PricePoint]:
    points = []
    for rank in range(count):
        price = 100.0 * (rank + 1)
        points += series(f"R{rank}", [price] * (WEEKS - 1) + [price * last / 100], brand="AB"[rank % 2])
    return points


def test_the_index_follows_prices() -> None:
    index = constant_index(panel())
    assert (index.status, index.reasons, index.panel, index.coverage) == (StatisticStatus.OK, (), 40, 1.0)
    assert (index.base_day, index.last_day, index.dates) == (START, START + timedelta(weeks=WEEKS - 1), WEEKS)
    assert (index.points[0].value, index.points[-2].value, index.points[-1].value) == (100.0, 100.0, 110.0)


def test_a_new_expensive_watch_does_not_move_it() -> None:
    arrival = series("NEW", [None] * (WEEKS - 1) + [90_000])
    assert constant_index([*panel(last=100), *arrival]).points[-1].value == 100.0


def test_a_short_absence_is_bridged_and_a_long_one_leaves_the_panel() -> None:
    short = series("SHORT", [500, 500, None, *[500] * (WEEKS - 3)])
    long = series("LONG", [500, None, None, None, None, *[500] * (WEEKS - 5)])
    index = constant_index([*panel(), *short, *long])
    assert (index.panel, index.coverage) == (41, round(41 / 42, 4))


@pytest.mark.parametrize(
    ("points", "reason"),
    [
        ([], "aucun prix"),
        (panel(count=10), "10 références suivies"),
        (panel(count=1), "1 référence suivie de bout en bout sur 30"),
        ([point for point in panel() if point.day == START], "0 jour d'historique"),
        ([point for point in panel() if point.day < START + timedelta(weeks=3)], "3 dates hebdomadaires"),
        ([point for point in panel() if point.day < START + timedelta(weeks=8)], "49 jours d'historique"),
    ],
)
def test_it_gives_no_value_before_its_conditions_are_met(points: list[PricePoint], reason: str) -> None:
    index = constant_index(points)
    assert (index.status, index.points) == (StatisticStatus.INSUFFICIENT_DATA, ())
    assert any(reason in text for text in index.reasons)


def test_it_stops_when_the_basket_is_renewed() -> None:
    gone = [point for rank in range(40) for point in series(f"G{rank}", [100, 100, *[None] * (WEEKS - 2)])]
    assert "50% du panier initial" in constant_index([*panel(), *gone]).reasons[0]


def test_it_is_refused_when_one_brand_makes_it() -> None:
    risen = [
        point.model_copy(update={"amount": point.amount * 2})
        if point.brand == "B" and point.day == START + timedelta(weeks=WEEKS - 1)
        else point
        for point in panel(last=100)
    ]
    assert "une seule marque" in constant_index(risen).reasons[0]
