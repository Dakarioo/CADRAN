"""Conversion to euros with the ECB reference rate available on the observation date."""

from bisect import bisect_right
from collections import defaultdict
from collections.abc import Iterable
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from cadran.models import Conversion, ConversionStatus, ExchangeRate
from cadran.normalization.price import KNOWN_CURRENCIES

CENT = Decimal("0.01")


class RateTable:
    def __init__(self, rates: Iterable[ExchangeRate], *, max_age_days: int) -> None:
        by_currency: dict[str, dict[date, ExchangeRate]] = defaultdict(dict)
        for rate in rates:
            by_currency[rate.currency][rate.rate_date] = rate
        self._rates = {currency: sorted(days.items()) for currency, days in by_currency.items()}
        self._max_age_days = max_age_days

    def convert(self, amount: Decimal | None, currency: str | None, on: date) -> Conversion:
        """No euro amount is produced when the rate is missing or too old."""
        if amount is None or amount <= 0:
            return Conversion(status=ConversionStatus.NO_PRICE)
        if currency is None or currency not in KNOWN_CURRENCIES:
            return Conversion(status=ConversionStatus.UNKNOWN_CURRENCY)
        if currency == "EUR":
            return Conversion(status=ConversionStatus.IDENTITY, amount_eur=amount.quantize(CENT, ROUND_HALF_UP))

        days = self._rates.get(currency, [])
        position = bisect_right(days, on, key=lambda item: item[0])
        if position == 0:  # never use a rate published after the observation
            return Conversion(status=ConversionStatus.MISSING_RATE)
        rate_date, rate = days[position - 1]
        if (on - rate_date).days > self._max_age_days:
            return Conversion(status=ConversionStatus.STALE_RATE, rate=rate.rate, rate_date=rate_date)
        return Conversion(
            status=ConversionStatus.CONVERTED,
            amount_eur=(amount / rate.rate).quantize(CENT, ROUND_HALF_UP),
            rate=rate.rate,
            rate_date=rate_date,
        )
