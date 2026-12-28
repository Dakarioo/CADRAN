"""Listings supplied by a partner as a CSV or JSON export.

Each partner is a source of its own: a contract ``partner-<name>`` states who granted which rights,
and the export is dropped in the inbox under the same name. Without a contract the file is never
opened: a file that merely exists is not an authorisation.
"""

import csv
import io
import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from cadran.collectors.base import MalformedResponseError, SourceNotConfiguredError
from cadran.models import CollectedListings, RawListing, RejectedRecord
from cadran.utils.clock import Clock, utc_now

SUFFIXES = (".csv", ".json")
FIELDS = frozenset(RawListing.model_fields)


class PartnerFeedCollector:
    def __init__(self, inbox: Path, source_id: str, *, clock: Clock = utc_now) -> None:
        self._inbox = inbox
        self._source_id = source_id
        self._clock = clock

    def fetch(self) -> CollectedListings:
        feeds = [path for suffix in SUFFIXES if (path := self._inbox / f"{self._source_id}{suffix}").exists()]
        if not feeds:
            raise SourceNotConfiguredError(f"no feed named {self._source_id} in {self._inbox.name}/")
        if len(feeds) > 1:
            raise MalformedResponseError(f"{self._source_id}: both a CSV and a JSON feed, keep one")
        listings: dict[str, RawListing] = {}
        rejected: list[RejectedRecord] = []
        for position, record in enumerate(_read_records(feeds[0]), start=1):
            try:
                listing = RawListing.model_validate(_clean(record))
            except ValidationError as error:
                fields = ", ".join(sorted({str(detail["loc"][0]) for detail in error.errors()}))
                rejected.append(
                    RejectedRecord(
                        external_id=str(record.get("external_id") or "") or None,
                        reason=f"record {position}: invalid fields: {fields}",
                    )
                )
                continue
            listings[listing.external_id] = listing
        return CollectedListings(listings=tuple(listings.values()), rejected=tuple(rejected), fetched_at=self._clock())


def _read_records(feed: Path) -> list[dict[str, Any]]:
    try:
        text = feed.read_text(encoding="utf-8-sig")
        if feed.suffix == ".csv":
            return list(csv.DictReader(io.StringIO(text, newline="")))
        records = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError, csv.Error) as error:
        raise MalformedResponseError(f"{feed.name}: unreadable feed") from error
    if not isinstance(records, list) or not all(isinstance(record, dict) for record in records):
        raise MalformedResponseError(f"{feed.name}: a list of objects is expected")
    return records


def _clean(record: dict[str, Any]) -> dict[str, Any]:
    """Keep known columns and turn blank cells into missing values."""
    return {key: value for key, value in record.items() if key in FIELDS and value not in ("", None)}
