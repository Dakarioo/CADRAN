"""Price and currency parsing. An uncertain reading is reported, never silently accepted."""

import re
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from cadran.normalization.text import clean, fold

# Currencies published by the ECB, plus the euro itself.
KNOWN_CURRENCIES = frozenset(
    [
        "EUR",
        "USD",
        "JPY",
        "CZK",
        "DKK",
        "GBP",
        "HUF",
        "PLN",
        "RON",
        "SEK",
        "CHF",
        "ISK",
        "NOK",
        "TRY",
        "AUD",
        "BRL",
        "CAD",
        "CNY",
        "HKD",
        "IDR",
        "ILS",
        "INR",
        "KRW",
        "MXN",
        "MYR",
        "NZD",
        "PHP",
        "SGD",
        "THB",
        "ZAR",
    ]
)

# Longest symbols first: "US$" must win over "$".
_SYMBOLS = (
    ("US$", "USD"),
    ("HK$", "HKD"),
    ("NZ$", "NZD"),
    ("AU$", "AUD"),
    ("CA$", "CAD"),
    ("A$", "AUD"),
    ("C$", "CAD"),
    ("S$", "SGD"),
    ("R$", "BRL"),
    ("€", "EUR"),
    ("£", "GBP"),
    ("₩", "KRW"),
    ("₺", "TRY"),
    ("₹", "INR"),
)
_WORDS = {"EURO": "EUR", "EUROS": "EUR", "SFR": "CHF", "FR.": "CHF", "GBP": "GBP"}
_AMBIGUOUS_SYMBOLS = ("$", "¥", "KR")
_ON_REQUEST = re.compile(r"\b(on request|sur demande|auf anfrage|poa|n/?a|nous consulter)\b")
_NUMBER = re.compile(r"\d[\d\s.,'\u2019]*")


class PriceStatus(StrEnum):
    OK = "ok"
    MISSING = "missing"
    UNREADABLE = "unreadable"
    NOT_POSITIVE = "not_positive"
    AMBIGUOUS_CURRENCY = "ambiguous_currency"
    UNKNOWN_CURRENCY = "unknown_currency"


class ParsedPrice(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: PriceStatus
    amount: Decimal | None = None
    currency: str | None = None
    assumed_thousands: bool = False
    """True when "1.234" or "1,234" was read as 1234: plausible for a watch, but an assumption."""


def parse_currency(text: str | None) -> tuple[str | None, bool]:
    """Return ``(currency, ambiguous)``. Unknown three-letter codes are returned as they are."""
    if not text:
        return None, False
    upper = clean(text).upper()
    for symbol, code in _SYMBOLS:
        if symbol in upper:
            return code, False
    tokens = re.findall(r"[A-Z]+\.?", upper)
    for token in tokens:
        if token in KNOWN_CURRENCIES:
            return token, False
        if token in _WORDS:
            return _WORDS[token], False
    if "$" in upper or "¥" in upper or any(token in _AMBIGUOUS_SYMBOLS for token in tokens):
        return None, True
    codes = [token for token in tokens if len(token) == 3]
    return (codes[0], False) if codes else (None, False)


def parse_price(price_text: str | None, currency_text: str | None = None) -> ParsedPrice:
    if price_text is None or not price_text.strip() or _ON_REQUEST.search(fold(price_text)):
        return ParsedPrice(status=PriceStatus.MISSING)

    text = clean(price_text)
    numbers = _NUMBER.findall(text)
    if len(numbers) != 1:  # none, or a range such as "5000 - 6000"
        return ParsedPrice(status=PriceStatus.UNREADABLE)
    negative = re.search(r"[-−]\s*(?:[^\d\s]\s*)?$", text[: text.index(numbers[0])]) is not None
    amount, assumed = _parse_number(numbers[0])
    if amount is None:
        return ParsedPrice(status=PriceStatus.UNREADABLE)

    # The dedicated field, when the source provides one, is more reliable than the price text.
    currency, ambiguous = parse_currency(currency_text) if currency_text else parse_currency(price_text)
    if negative or amount <= 0:
        status = PriceStatus.NOT_POSITIVE
        amount = -amount if negative else amount
    elif currency is None:
        status = PriceStatus.AMBIGUOUS_CURRENCY if ambiguous else PriceStatus.UNKNOWN_CURRENCY
    elif currency not in KNOWN_CURRENCIES:
        status = PriceStatus.UNKNOWN_CURRENCY
    else:
        status = PriceStatus.OK
    return ParsedPrice(status=status, amount=amount, currency=currency, assumed_thousands=assumed)


def _parse_number(raw: str) -> tuple[Decimal | None, bool]:
    compact = re.sub(r"[\s'\u2019]", "", raw).rstrip(".,")
    separators = [char for char in compact if char in ".,"]
    if not separators:
        return Decimal(compact), False

    if len(set(separators)) == 2:  # the last one is decimal, the other groups thousands
        decimal_mark = separators[-1]
        grouping = "," if decimal_mark == "." else "."
        if separators.count(decimal_mark) > 1:
            return None, False
        integer, fraction = compact.rsplit(decimal_mark, 1)
        groups = integer.split(grouping)
        if not _valid_groups(groups):
            return None, False
        return Decimal("".join(groups) + "." + fraction), False

    mark = separators[0]
    groups = compact.split(mark)
    if len(groups) > 2:  # "1.234.567"
        return (Decimal("".join(groups)), False) if _valid_groups(groups) else (None, False)
    integer, fraction = groups
    if len(fraction) == 3 and 1 <= len(integer) <= 3 and integer != "0":
        return Decimal(integer + fraction), True
    return Decimal(f"{integer}.{fraction}"), False


def _valid_groups(groups: list[str]) -> bool:
    return 1 <= len(groups[0]) <= 3 and all(len(group) == 3 for group in groups[1:])
