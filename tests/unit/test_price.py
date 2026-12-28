from datetime import date
from decimal import Decimal

import pytest

from cadran.models import ConversionStatus, ExchangeRate
from cadran.normalization.fx import RateTable
from cadran.normalization.price import PriceStatus, parse_currency, parse_price


@pytest.mark.parametrize(
    ("text", "amount", "currency"),
    [
        ("1 234,56 €", "1234.56", "EUR"),
        ("1\u202f234,56\u00a0€", "1234.56", "EUR"),
        ("€ 12.500,00", "12500.00", "EUR"),
        ("US$12,500.00", "12500.00", "USD"),
        ("CHF 1'234.50", "1234.50", "CHF"),
        ("£950", "950", "GBP"),
        ("7500 EUR", "7500", "EUR"),
        ("1.234.567 €", "1234567", "EUR"),
        ("99,9 EUR", "99.9", "EUR"),
        ("HK$ 88,000.00", "88000.00", "HKD"),
    ],
)
def test_reads_usual_price_formats(text: str, amount: str, currency: str) -> None:
    price = parse_price(text)
    assert (price.status, price.amount, price.currency) == (PriceStatus.OK, Decimal(amount), currency)
    assert not price.assumed_thousands


@pytest.mark.parametrize("text", ["1.234 €", "1,234 EUR"])
def test_a_single_separator_before_three_digits_is_flagged_as_an_assumption(text: str) -> None:
    price = parse_price(text)
    assert price.amount == Decimal(1234)
    assert price.assumed_thousands


@pytest.mark.parametrize(
    ("text", "status"),
    [
        (None, PriceStatus.MISSING),
        ("  ", PriceStatus.MISSING),
        ("Prix sur demande", PriceStatus.MISSING),
        ("à débattre", PriceStatus.UNREADABLE),
        ("5000 - 6000 EUR", PriceStatus.UNREADABLE),
        ("12,34,56 EUR", PriceStatus.UNREADABLE),
        ("0 €", PriceStatus.NOT_POSITIVE),
        ("-150 €", PriceStatus.NOT_POSITIVE),
        ("$5000", PriceStatus.AMBIGUOUS_CURRENCY),
        ("¥500000", PriceStatus.AMBIGUOUS_CURRENCY),
        ("5000", PriceStatus.UNKNOWN_CURRENCY),
        ("5000 XYZ", PriceStatus.UNKNOWN_CURRENCY),
    ],
)
def test_uncertain_prices_are_reported(text: str | None, status: PriceStatus) -> None:
    assert parse_price(text).status is status


def test_the_currency_field_wins_over_the_price_text() -> None:
    assert parse_price("$5000", "CAD").currency == "CAD"
    assert parse_currency("euros") == ("EUR", False)


RATES = [
    ExchangeRate(currency="USD", rate_date=date(2026, 1, 9), rate=Decimal("1.25")),
    ExchangeRate(currency="USD", rate_date=date(2026, 1, 12), rate=Decimal("1.60")),
]


def test_conversion_keeps_the_rate_and_its_date() -> None:
    result = RateTable(RATES, max_age_days=5).convert(Decimal("100"), "USD", date(2026, 1, 11))
    assert result.status is ConversionStatus.CONVERTED
    assert result.amount_eur == Decimal("80.00")
    assert (result.rate, result.rate_date) == (Decimal("1.25"), date(2026, 1, 9))


def test_conversion_rounds_half_up_to_the_cent() -> None:
    rates = [ExchangeRate(currency="USD", rate_date=date(2026, 1, 9), rate=Decimal("8"))]
    result = RateTable(rates, max_age_days=5).convert(Decimal("1"), "USD", date(2026, 1, 9))
    assert result.amount_eur == Decimal("0.13")  # 0.125


@pytest.mark.parametrize(
    ("currency", "on", "status"),
    [
        ("USD", date(2026, 1, 8), ConversionStatus.MISSING_RATE),  # a later rate is never used
        ("GBP", date(2026, 1, 12), ConversionStatus.MISSING_RATE),
        ("USD", date(2026, 1, 18), ConversionStatus.STALE_RATE),
        ("XYZ", date(2026, 1, 12), ConversionStatus.UNKNOWN_CURRENCY),
        (None, date(2026, 1, 12), ConversionStatus.UNKNOWN_CURRENCY),
    ],
)
def test_no_euro_amount_without_a_valid_rate(currency: str | None, on: date, status: ConversionStatus) -> None:
    result = RateTable(RATES, max_age_days=5).convert(Decimal("100"), currency, on)
    assert result.status is status
    assert result.amount_eur is None


def test_euros_need_no_rate() -> None:
    result = RateTable([], max_age_days=5).convert(Decimal("100"), "EUR", date(2026, 1, 12))
    assert (result.status, result.amount_eur) == (ConversionStatus.IDENTITY, Decimal("100.00"))
