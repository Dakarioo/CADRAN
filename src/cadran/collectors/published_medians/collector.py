"""Medians of asking prices for pre-owned Rolex watches, published by Timepiece Hunter (CC BY 4.0).

One folder per month, each one a snapshot of a single day. The file holds medians, never a listing, and CADRAN
cannot recompute them: they are stored apart, under the name of their publisher, and never enter its own
statistics. Each row states a reference, the country of the sellers and the number of listings behind the median.
"""

import re
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation

from pydantic import Field

from cadran.collectors.base import HttpFetcher, MalformedResponseError, SuspiciousBatchError
from cadran.collectors.product_sheets.reader import Row, content_hash, read_rows
from cadran.models import FrozenModel, RejectedRecord

WORLD = "*"
"""Every country the publisher follows."""
BRAND, CURRENCY = "Rolex", "USD"
COLUMNS = frozenset(
    {"reference", "model", "country_code", "listings", "sources", "median_asking_usd", "worldwide_median_usd"}
    | {"gap_percent", "snapshot_date"}
)
# Rules stated by the publisher. A row that breaks one was not produced by the method described.
MIN_LISTINGS = 5
RATIO_RANGE = (Decimal("0.6"), Decimal("1.6"))
GAP_TOLERANCE = Decimal("0.1")
"""In points: the publisher rounds its medians and its gaps separately."""
MAX_REJECTED_SHARE = 0.05

_EDITION = re.compile(r"^\d{4}-(?:0[1-9]|1[0-2])$")
_REFERENCE = re.compile(r"^\d[0-9A-Z]{2,14}$")
_COUNTRY = re.compile(r"^[A-Z]{2}$")


class PublishedMedian(FrozenModel):
    reference: str
    model: str
    area: str
    """Country of the sellers, or ``*`` for all of them."""
    listings: int | None = Field(ge=1)
    """``None`` for the worldwide median: the file does not say how many listings it rests on."""
    sellers: int | None = Field(ge=1)
    amount: Decimal = Field(gt=0)


class Edition(FrozenModel):
    name: str
    snapshot_on: date
    medians: tuple[PublishedMedian, ...]
    rejected: tuple[RejectedRecord, ...]
    received: int
    columns: tuple[str, ...]
    content_hash: str

    @property
    def references(self) -> frozenset[str]:
        return frozenset(median.reference for median in self.medians)


class PublishedMediansCollector:
    def __init__(self, http: HttpFetcher, url: str) -> None:
        self._http = http
        self._files = f"{url}/raw/main"
        self._listing = f"{url.replace('/datasets/', '/api/datasets/', 1)}/tree/main"

    def editions(self) -> tuple[str, ...]:
        """Names of the monthly folders, oldest first."""
        entries = self._http.get_json(self._listing)
        if not isinstance(entries, list):
            raise MalformedResponseError("Timepiece Hunter: unexpected list of editions")
        names = {str(entry.get("path")) for entry in entries if isinstance(entry, dict)}
        found = tuple(sorted(name for name in names if _EDITION.match(name)))
        if not found:
            raise MalformedResponseError("Timepiece Hunter: no edition in the data set")
        return found

    def fetch(self, name: str) -> Edition:
        payload = self._http.request("GET", f"{self._files}/{name}/reference_country_prices.csv").content
        return parse_edition(name, payload)


def parse_edition(name: str, payload: bytes) -> Edition:
    rows = read_rows(payload, source="Timepiece Hunter", delimiter=",", required=COLUMNS)
    days = {row["snapshot_date"] for row in rows}
    try:
        snapshot_on = date.fromisoformat(next(iter(days)))
    except ValueError as error:
        raise MalformedResponseError(f"Timepiece Hunter: unreadable date in edition {name}") from error
    if len(days) > 1 or f"{snapshot_on:%Y-%m}" != name:
        raise SuspiciousBatchError(f"edition {name} is dated {', '.join(sorted(days))}")

    medians: dict[tuple[str, str], PublishedMedian] = {}
    worldwide: dict[str, dict[Decimal, str]] = defaultdict(dict)
    rejected: list[RejectedRecord] = []
    for position, row in enumerate(rows, start=1):
        try:
            median, world = _read(row)
            if (median.reference, median.area) in medians:
                raise ValueError("repeated reference and country")
        except (ValueError, InvalidOperation) as error:
            reason = str(error) if type(error) is ValueError else "invalid number"
            rejected.append(RejectedRecord(external_id=row["reference"] or None, reason=f"row {position}: {reason}"))
            continue
        medians[median.reference, median.area] = median
        worldwide[median.reference][world] = median.model
    for reference, values in worldwide.items():
        if len(values) > 1:
            rejected.append(RejectedRecord(external_id=reference, reason="several worldwide medians"))
            continue
        amount, model = next(iter(values.items()))
        medians[reference, WORLD] = PublishedMedian(
            reference=reference, model=model, area=WORLD, listings=None, sellers=None, amount=amount
        )
    if len(rejected) > MAX_REJECTED_SHARE * len(rows):
        raise SuspiciousBatchError(f"edition {name}: {len(rejected)} rows out of {len(rows)} break the stated rules")
    return Edition(
        name=name,
        snapshot_on=snapshot_on,
        medians=tuple(medians[key] for key in sorted(medians)),
        rejected=tuple(rejected),
        received=len(rows),
        columns=tuple(rows[0]),
        content_hash=content_hash(payload),
    )


def _read(row: Row) -> tuple[PublishedMedian, Decimal]:
    """A median with the worldwide median of the same row, once the row was found coherent."""
    reference, country = row["reference"].upper(), row["country_code"]
    if not _REFERENCE.match(reference):
        raise ValueError("unreadable reference")
    if not _COUNTRY.match(country):
        raise ValueError("unreadable country")
    listings, sellers = int(row["listings"]), int(row["sources"])
    if listings < MIN_LISTINGS or not 1 <= sellers <= listings:
        raise ValueError("fewer listings than the publisher requires")
    amount, world = Decimal(row["median_asking_usd"]), Decimal(row["worldwide_median_usd"])
    if not (amount.is_finite() and world.is_finite() and amount > 0 and world > 0):
        raise ValueError("a median is not positive")
    ratio = amount / world
    if not RATIO_RANGE[0] <= ratio <= RATIO_RANGE[1]:
        raise ValueError("gap outside the range kept by the publisher")
    if abs((ratio - 1) * 100 - Decimal(row["gap_percent"])) > GAP_TOLERANCE:
        raise ValueError("gap different from the one of the two medians")
    median = PublishedMedian(
        reference=reference, model=row["model"], area=country, listings=listings, sellers=sellers, amount=amount
    )
    return median, world
