"""Listings supplied by a partner as a CSV or JSON export.

A feed is a pair of files in the inbox: ``<name>.csv`` or ``<name>.json``, and
``<name>.manifest.json`` stating who granted which rights. Without a valid manifest the feed is
refused: a file that merely exists is not an authorisation.
"""

import csv
import io
import json
from datetime import date
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from cadran.collectors.base import MalformedResponseError, SourceNotConfiguredError
from cadran.models import CollectedListings, RawListing, RejectedRecord
from cadran.utils.clock import Clock, utc_now

MANIFEST_SUFFIX = ".manifest.json"
FIELDS = frozenset(RawListing.model_fields)


class FeedManifest(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    provider: str = Field(min_length=1)
    license: str = Field(min_length=1)
    granted_by: str = Field(min_length=1)
    granted_on: date
    storage_allowed: bool
    price_modeling_allowed: bool
    redistribution_allowed: bool = False


class PartnerFeedCollector:
    def __init__(self, inbox: Path, *, clock: Clock = utc_now) -> None:
        self._inbox = inbox
        self._clock = clock

    def fetch(self) -> CollectedListings:
        feeds = sorted(
            path
            for path in self._inbox.glob("*")
            if path.suffix in {".csv", ".json"} and not path.name.endswith(MANIFEST_SUFFIX)
        )
        if not feeds:
            raise SourceNotConfiguredError(f"no authorised feed in {self._inbox.name}/")
        listings: dict[str, RawListing] = {}
        rejected: list[RejectedRecord] = []
        for feed in feeds:
            manifest = read_manifest(feed)
            for position, record in enumerate(_read_records(feed), start=1):
                try:
                    listing = RawListing.model_validate(_clean(record))
                except ValidationError as error:
                    fields = ", ".join(sorted({str(detail["loc"][0]) for detail in error.errors()}))
                    rejected.append(
                        RejectedRecord(external_id=f"{feed.name}#{position}", reason=f"invalid fields: {fields}")
                    )
                    continue
                # Two partners may use the same identifiers: the provider makes them unique.
                identifier = f"{manifest.provider}:{listing.external_id}"
                listings[identifier] = listing.model_copy(update={"external_id": identifier})
        return CollectedListings(listings=tuple(listings.values()), rejected=tuple(rejected), fetched_at=self._clock())


def read_manifest(feed: Path) -> FeedManifest:
    path = feed.with_name(feed.stem + MANIFEST_SUFFIX)
    if not path.exists():
        raise SourceNotConfiguredError(f"{feed.name}: missing {path.name}, feed refused")
    try:
        manifest = FeedManifest.model_validate_json(path.read_text(encoding="utf-8"))
    except ValidationError as error:
        raise MalformedResponseError(f"{path.name}: invalid manifest") from error
    if not (manifest.storage_allowed and manifest.price_modeling_allowed):
        raise SourceNotConfiguredError(f"{feed.name}: the manifest does not allow storage and price analysis")
    return manifest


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
