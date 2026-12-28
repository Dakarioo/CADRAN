"""Euro foreign exchange reference rates of the European Central Bank."""

import xml.etree.ElementTree as ET
from datetime import date
from decimal import Decimal, InvalidOperation

from pydantic import ValidationError

from cadran.collectors.base import HttpFetcher, MalformedResponseError
from cadran.models import ExchangeRate

# Ninety days rather than the latest day: a missed run repairs itself at the next one.
RATES_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml"
# Every rate since 1999, several megabytes: read once, to convert sales older than ninety days.
HISTORY_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.xml"

_CUBE = "{http://www.ecb.int/vocabulary/2002-08-01/eurofxref}Cube"


class EcbCollector:
    def __init__(self, http: HttpFetcher) -> None:
        self._http = http

    def fetch(self) -> list[ExchangeRate]:
        return parse_rates(self._http.request("GET", RATES_URL).content)

    def fetch_history(self, since: date) -> list[ExchangeRate]:
        rates = parse_rates(self._http.request("GET", HISTORY_URL).content)
        return [rate for rate in rates if rate.rate_date >= since]


def parse_rates(payload: bytes) -> list[ExchangeRate]:
    if b"<!DOCTYPE" in payload or b"<!ENTITY" in payload:
        raise MalformedResponseError("ECB: unexpected document type declaration")
    try:
        root = ET.fromstring(payload)  # noqa: S314 - DTD and entities are refused above
    except ET.ParseError as error:
        raise MalformedResponseError("ECB: invalid XML") from error

    rates: list[ExchangeRate] = []
    try:
        for day in root.iter(_CUBE):
            if "time" not in day.attrib:
                continue
            rate_date = date.fromisoformat(day.attrib["time"])
            for entry in day.findall(_CUBE):
                currency, rate = entry.attrib["currency"], Decimal(entry.attrib["rate"])
                rates.append(ExchangeRate(currency=currency, rate_date=rate_date, rate=rate))
    except (KeyError, ValueError, InvalidOperation, ValidationError) as error:
        raise MalformedResponseError(f"ECB: unexpected structure ({error})") from error
    if not rates:
        raise MalformedResponseError("ECB: no rate in the document")
    return rates
