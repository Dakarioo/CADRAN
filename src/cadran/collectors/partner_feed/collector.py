"""Listings supplied by a partner as a CSV, JSON or XML export.

Each partner is a source of its own: a contract ``partner-<name>`` states who granted which rights,
and the export is dropped in the inbox under the same name. Without a contract the file is never
opened: a file that merely exists is not an authorisation.

Without ``partner-<name>.feed.json``, the columns must carry the names of CADRAN and the file is CSV or JSON.
"""

import csv
import io
import json
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from cadran.collectors.base import MalformedResponseError, SourceNotConfiguredError, StaleFeedError
from cadran.collectors.partner_feed.config import FIELDS, FeedConfig, load_config
from cadran.collectors.product_sheets.reader import content_hash
from cadran.models import CollectedListings, RawListing, RejectedRecord
from cadran.normalization.attributes import condition_grade
from cadran.utils.clock import Clock, utc_now

SUFFIXES = (".csv", ".json", ".xml")
MAX_BYTES = 200_000_000
_FLAGS = ("has_box", "has_papers")


class PartnerFeedCollector:
    def __init__(self, inbox: Path, source_id: str, *, clock: Clock = utc_now) -> None:
        self._inbox = inbox
        self._source_id = source_id
        self._clock = clock

    def fetch(self) -> CollectedListings:
        feed = self._feed()
        config = load_config(self._inbox, self._source_id)
        if config is not None and feed.suffix != f".{config.format}":
            raise MalformedResponseError(f"{feed.name}: the configuration announces {config.format}")
        exported_at = self._exported_at(feed, config)
        payload = feed.read_bytes()
        records = _read_records(feed, payload, config)
        listings: dict[str, RawListing] = {}
        rejected: list[RejectedRecord] = []
        for position, record in enumerate(records, start=1):
            values = _mapped(record, config) if config else _named(record)
            try:
                listing = RawListing.model_validate(values)
            except ValidationError as error:
                fields = ", ".join(sorted({str(detail["loc"][0]) for detail in error.errors()}))
                rejected.append(
                    RejectedRecord(
                        external_id=str(values.get("external_id") or "") or None,
                        reason=f"record {position}: invalid fields: {fields}",
                    )
                )
                continue
            listings[listing.external_id] = listing
        return CollectedListings(
            listings=tuple(listings.values()),
            rejected=tuple(rejected),
            fetched_at=exported_at,
            duplicates=len(records) - len(listings) - len(rejected),
            columns=tuple(sorted({key for record in records for key in record})),
            content_hash=content_hash(payload),
        )

    def _feed(self) -> Path:
        feeds = [path for suffix in SUFFIXES if (path := self._inbox / f"{self._source_id}{suffix}").exists()]
        if not feeds:
            raise SourceNotConfiguredError(f"no feed named {self._source_id} in {self._inbox.name}/")
        if len(feeds) > 1:
            raise MalformedResponseError(f"{self._source_id}: several feeds, keep one")
        if feeds[0].stat().st_size > MAX_BYTES:
            raise MalformedResponseError(f"{feeds[0].name}: larger than {MAX_BYTES // 1_000_000} MB")
        return feeds[0]

    def _exported_at(self, feed: Path, config: FeedConfig | None) -> datetime:
        """Prices are dated by the file. Reading an old export again does not make them recent."""
        now = self._clock()
        written = datetime.fromtimestamp(feed.stat().st_mtime, tz=UTC)
        if config is not None and now - written > timedelta(days=config.max_age_days):
            raise StaleFeedError(f"{feed.name}: written on {written.date()}, limit of {config.max_age_days} days")
        return min(now, written)


def _read_records(feed: Path, payload: bytes, config: FeedConfig | None) -> list[dict[str, Any]]:
    try:
        if feed.suffix == ".xml":
            if config is None:
                raise MalformedResponseError(f"{feed.name}: an XML feed needs a configuration")
            return _read_xml(feed, payload, config)
        text = payload.decode(config.encoding if config else "utf-8-sig").replace("\r\n", "\n")
        if feed.suffix == ".csv":
            delimiter = config.delimiter if config else ","
            return list(csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter))
        records = json.loads(text)
    except (UnicodeDecodeError, LookupError, json.JSONDecodeError, csv.Error, ET.ParseError) as error:
        raise MalformedResponseError(f"{feed.name}: unreadable feed") from error
    for key in config.records.split("/") if config and config.records else ():
        records = records.get(key) if isinstance(records, dict) else None
    if not isinstance(records, list) or not all(isinstance(record, dict) for record in records):
        raise MalformedResponseError(f"{feed.name}: a list of objects is expected")
    return records


def _read_xml(feed: Path, payload: bytes, config: FeedConfig) -> list[dict[str, Any]]:
    """Every path of the configuration, read in every record."""
    if b"<!DOCTYPE" in payload or b"<!ENTITY" in payload:
        raise MalformedResponseError(f"{feed.name}: document type declarations are refused")
    root = ET.fromstring(payload)  # noqa: S314 - DTD and entities are refused above
    # The path is written from the root, as the supplier documents it.
    first, _, rest = config.records.partition("/")
    if root.tag != first or not rest:
        raise MalformedResponseError(f"{feed.name}: no record at {config.records or 'an empty path'}")
    return [
        {path: value for path in config.fields.values() if (value := _xml_value(element, path)) is not None}
        for element in root.findall(rest)
    ]


def _xml_value(element: ET.Element, path: str) -> str | None:
    parent, _, attribute = path.rpartition("@")
    if not path.startswith("@") and "@" not in path:
        return element.findtext(path)
    owner = element.find(parent.rstrip("/")) if parent else element
    return None if owner is None else owner.get(attribute)


def _mapped(record: dict[str, Any], config: FeedConfig) -> dict[str, Any]:
    values: dict[str, Any] = dict(config.constants)
    for field, path in config.fields.items():
        value = _reach(record, path)
        if value is not None and str(value).strip():
            values[field] = value if field in _FLAGS else str(value).strip()
    for flag in _FLAGS:
        if flag in values:
            values[flag] = _as_flag(values[flag], config)
    values["condition_hint"] = condition_grade(values.get("condition_text"), config.conditions)
    return values


def _reach(record: dict[str, Any], path: str) -> Any:
    """A column of that exact name first, then a path in nested objects."""
    if path in record:
        return record[path]
    value: Any = record
    for key in path.split("/"):
        value = value.get(key) if isinstance(value, dict) else None
    return value


def _as_flag(value: Any, config: FeedConfig) -> bool | None:
    """An unknown word stays unknown: a box that is not mentioned is not a missing box."""
    folded = str(value).strip().casefold()
    if folded in config.true_values:
        return True
    return False if folded in config.false_values else None


def _named(record: dict[str, Any]) -> dict[str, Any]:
    """Keep known columns and turn blank cells into missing values."""
    return {key: value for key, value in record.items() if key in FIELDS and value not in ("", None)}
