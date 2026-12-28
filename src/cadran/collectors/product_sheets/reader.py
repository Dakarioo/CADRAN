"""Reading of open product files: one row per watch reference, published as CSV.

These sources describe new watches, not marketplace listings. Brand and reference are columns of
their own, so the identity of the product comes from the source and not from the title.
"""

import csv
import hashlib
import io
from collections import defaultdict
from collections.abc import Callable
from datetime import datetime
from decimal import Decimal, InvalidOperation

from pydantic import ValidationError

from cadran.collectors.base import MalformedResponseError
from cadran.models import CollectedListings, RawListing, RejectedRecord

Row = dict[str, str]


def read_rows(payload: bytes, *, source: str, delimiter: str, required: frozenset[str]) -> list[Row]:
    try:
        reader = csv.DictReader(io.StringIO(payload.decode("utf-8-sig"), newline=""), delimiter=delimiter, strict=True)
        rows = [{key: (value or "").strip() for key, value in row.items() if key} for row in reader]
    except (UnicodeDecodeError, csv.Error, AttributeError) as error:
        raise MalformedResponseError(f"{source}: unreadable file") from error
    missing = sorted(required - set(reader.fieldnames or ()))
    if missing:
        raise MalformedResponseError(f"{source}: missing columns: {', '.join(missing)}")
    if not rows:
        raise MalformedResponseError(f"{source}: the file holds no row")
    return rows


def collect(
    rows: list[Row], to_listing: Callable[[Row], RawListing], fetched_at: datetime, *, payload: bytes = b""
) -> CollectedListings:
    """One listing per reference. A reference published with two prices is refused, not guessed."""
    grouped: dict[str, list[RawListing]] = defaultdict(list)
    rejected: list[RejectedRecord] = []
    for position, row in enumerate(rows, start=1):
        try:
            listing = to_listing(row)
        except (ValidationError, ValueError) as error:
            reason = "invalid fields"
            if isinstance(error, ValidationError):
                reason += ": " + ", ".join(sorted({str(detail["loc"][0]) for detail in error.errors()}))
            rejected.append(RejectedRecord(external_id=None, reason=f"row {position}: {reason}"))
            continue
        grouped[listing.external_id].append(listing)

    listings = []
    duplicates = 0
    for identifier, group in grouped.items():
        if len({(listing.price_text, listing.currency_text) for listing in group}) > 1:
            rejected += [RejectedRecord(external_id=identifier, reason="same reference, several prices")] * len(group)
            continue
        listings.append(group[0])
        duplicates += len(group) - 1
    return CollectedListings(
        listings=tuple(listings),
        rejected=tuple(rejected),
        duplicates=duplicates,
        fetched_at=fetched_at,
        columns=tuple(rows[0]),
        content_hash=content_hash(payload) if payload else None,
    )


def content_hash(payload: bytes) -> str:
    """Tells a file published again without any change from a new edition."""
    return hashlib.sha256(payload).hexdigest()


def millimetres(row: Row, column: str) -> Decimal | None:
    """A diameter that a wristwatch can have. Anything else counts as not stated: it never rejects the row."""
    try:
        value = Decimal(row.get(column, "").replace(",", "."))
    except InvalidOperation:
        return None
    return value if 10 < value < 70 else None


def required_text(row: Row, column: str) -> str:
    if not row[column]:
        raise ValueError(f"{column} is empty")
    return row[column]
