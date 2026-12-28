import random
import statistics as reference
from datetime import date, timedelta
from decimal import Decimal

import pytest

from cadran.analytics.statistics import PricePoint, ScopeType, Statistic, StatisticStatus, by_scope, compute, quantile

TODAY = date(2026, 1, 31)


def point(listing: int, price: str | int, day: date = TODAY, **fields: object) -> PricePoint:
    defaults = {"brand": "Testora", "collection": "Alpha", "reference_key": f"R{listing}", "currency": "EUR"}
    amount = Decimal(price)
    return PricePoint(
        **{"listing_id": listing, "day": day, "price_eur": amount, "amount": amount, **defaults, **fields}
    )


def overall(points: list[PricePoint], **options: object) -> Statistic:
    defaults = {"as_of": TODAY, "window_days": 45, "min_listings": 5, "with_changes": True}
    return by_scope(compute(points, **{**defaults, **options}), ScopeType.ALL)["*"]  # type: ignore[arg-type]


def test_quantiles_agree_with_the_standard_library() -> None:
    generator = random.Random(7)
    for size in (2, 3, 5, 8, 101):
        values = sorted(Decimal(generator.randrange(1, 100_000)) for _ in range(size))
        expected = reference.quantiles(values, n=4, method="inclusive")
        assert [quantile(values, Decimal(part) / 4) for part in (1, 2, 3)] == expected


def test_descriptive_statistics() -> None:
    result = overall([point(rank, price) for rank, price in enumerate((100, 200, 300, 400, 1000))])
    assert (result.min_eur, result.q1_eur, result.median_eur, result.q3_eur, result.max_eur, result.iqr_eur) == (
        100,
        200,
        300,
        400,
        1000,
        200,
    )
    assert (result.listings, result.references, result.observations) == (5, 5, 5)
    assert result.last_observed_on == TODAY


def test_a_listing_seen_every_day_counts_once() -> None:
    expensive = [point(0, 9000, TODAY - timedelta(days=age)) for age in range(30)]
    others = [point(rank, 100) for rank in range(1, 5)]
    result = overall(expensive + others)
    assert (result.listings, result.observations) == (5, 34)
    assert result.median_eur == 100


def test_the_latest_price_of_each_listing_is_used() -> None:
    points = [point(rank, 100, TODAY - timedelta(days=3)) for rank in range(5)] + [point(rank, 90) for rank in range(5)]
    random.Random(1).shuffle(points)
    assert overall(points).median_eur == 90


def test_below_the_threshold_no_value_is_given() -> None:
    result = overall([point(rank, 100) for rank in range(4)])
    assert result.status is StatisticStatus.INSUFFICIENT_DATA
    assert result.listings == 4
    values = result.model_dump(include={"min_eur", "median_eur", "max_eur", "iqr_eur", "change_7d", "change_30d"})
    assert set(values.values()) == {None}
    assert overall([point(rank, 100) for rank in range(4)], min_listings=4).status is StatisticStatus.OK


def test_scopes() -> None:
    points = [point(rank, 100, reference_key="SAME") for rank in range(5)]
    points += [point(9, 50, brand="Voidex", collection=None)]
    found = {
        (item.scope_type.value, item.scope_key): item.listings
        for item in compute(points, as_of=TODAY, window_days=45, min_listings=5, with_changes=True)
    }
    assert found == {
        ("all", "*"): 6,
        ("brand", "Testora"): 5,
        ("brand", "Voidex"): 1,
        ("model", "Testora|Alpha"): 5,
        ("reference", "Testora|SAME"): 5,  # the single price of Voidex gives no reference statistic
    }


def test_only_the_window_is_used_and_never_the_future() -> None:
    points = [point(rank, 100) for rank in range(5)]
    points += [point(8, 9999, TODAY - timedelta(days=45)), point(9, 9999, TODAY + timedelta(days=1))]
    assert overall(points).listings == 5
    assert compute([points[-1]], as_of=TODAY, window_days=45, min_listings=5, with_changes=True) == []


def test_a_change_compares_the_same_listings_only() -> None:
    week_ago = TODAY - timedelta(days=7)
    points = [point(rank, 100, week_ago) for rank in range(5)] + [point(rank, 110) for rank in range(5)]
    points += [point(rank, 5000) for rank in range(10, 20)]  # new and expensive: no influence on the change
    result = overall(points)
    assert (result.change_7d, result.change_7d_listings) == (Decimal("0.1000"), 5)
    assert (result.change_30d, result.change_30d_listings) == (None, 0)


@pytest.mark.parametrize(("age", "expected"), [(6, 0), (7, 5), (9, 5), (10, 0)])
def test_a_change_needs_an_observation_close_to_the_date(age: int, expected: int) -> None:
    points = [point(rank, 100, TODAY - timedelta(days=age)) for rank in range(5)]
    points += [point(rank, 120) for rank in range(5)]
    assert overall(points).change_7d_listings == expected


def test_a_change_ignores_exchange_rates_and_currency_switches() -> None:
    month_ago = TODAY - timedelta(days=30)
    points = [point(rank, 100, month_ago, currency="USD") for rank in range(6)]
    points += [point(rank, 80, amount=Decimal(100), currency="USD") for rank in range(5)] + [point(5, 90)]
    result = overall(points)
    assert (result.change_30d, result.change_30d_listings) == (Decimal("0.0000"), 5)


def test_transactions_have_no_change() -> None:
    points = [point(rank, 100, TODAY - timedelta(days=7)) for rank in range(5)] + [point(rank, 90) for rank in range(5)]
    assert overall(points, with_changes=False).change_7d_listings == 0
