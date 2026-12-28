"""Write the public files, and the schemas that describe them."""

import csv
import hashlib
import io
import json
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from cadran.exports.models import EXPORTS, SCHEMA_VERSION, BrandsSummary, Envelope, ReferencePrices
from cadran.storage.schema import PublicationRow

_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def write_exports(session: Session, exports: Mapping[str, Envelope], directory: Path, now: datetime) -> dict[str, str]:
    """Write each file whole or not at all, and keep the checksum of what was published."""
    contents = {f"{name}.json": envelope.model_dump_json(indent=2) + "\n" for name, envelope in exports.items()}
    for envelope in exports.values():
        if isinstance(envelope, BrandsSummary):
            contents["brands_summary.csv"] = _csv(_flat_statistics(envelope))
        elif isinstance(envelope, ReferencePrices):
            contents["reference_prices.csv"] = _csv(_flat_references(envelope))
    checksums = write_files(contents, directory)
    session.add(PublicationRow(published_at=now, data_as_of=exports["market_overview"].data_as_of, files=checksums))
    session.commit()
    return checksums


def write_files(contents: Mapping[str, str], directory: Path) -> dict[str, str]:
    directory.mkdir(parents=True, exist_ok=True)
    checksums = {}
    for name, content in contents.items():
        payload = content.encode("utf-8")
        temporary = directory / f"{name}.tmp"
        temporary.write_bytes(payload)
        temporary.replace(directory / name)
        checksums[name] = hashlib.sha256(payload).hexdigest()
    return checksums


def json_schemas() -> dict[str, str]:
    """JSON Schema of every file, as a frontend or another language can read it."""
    schemas = {}
    for model in EXPORTS:
        schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            **model.model_json_schema(mode="serialization"),
            "description": f"Export public CADRAN, version {SCHEMA_VERSION}",
        }
        name = model.model_fields["name"].default
        schemas[f"{name}.schema.json"] = json.dumps(schema, ensure_ascii=False, indent=2) + "\n"
    return schemas


def _flat_statistics(envelope: BrandsSummary) -> list[dict[str, Any]]:
    attributions = {source.source_id: source.attribution for source in envelope.sources}
    return [
        {"level": level, "brand": row.brand, "collection": None, **row.model_dump(mode="json")}
        | {"attribution": attributions[row.source_id]}
        for level, rows in (("brand", envelope.data.brands), ("model", envelope.data.models))
        for row in rows
    ]


def _flat_references(envelope: ReferencePrices) -> list[dict[str, Any]]:
    attributions = {source.source_id: source.attribution for source in envelope.sources}
    rows: list[dict[str, Any]] = []
    for reference in envelope.data:
        identity = reference.model_dump(mode="json", exclude={"prices", "statistics"})
        rows += [
            {**identity, **price.model_dump(mode="json"), "attribution": attributions[price.source_id]}
            for price in reference.prices
        ] or [identity]
    return sorted(rows, key=lambda row: "price_eur" not in row)  # priced rows first: they carry every column


def _csv(rows: list[dict[str, Any]]) -> str:
    stream = io.StringIO(newline="")
    columns = list(dict.fromkeys(column for row in rows for column in row))
    writer = csv.DictWriter(stream, columns or ["status"], lineterminator="\n")
    writer.writeheader()
    writer.writerows({key: _inert(value) for key, value in row.items()} for row in rows)
    return stream.getvalue()


def _inert(value: Any) -> Any:
    """A spreadsheet runs a cell that starts like a formula, and part of these texts comes from sources."""
    return f"'{value}" if isinstance(value, str) and value.startswith(_FORMULA) else value
