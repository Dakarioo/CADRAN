"""Add to the verified catalogue the references confirmed by ``verify_catalog.py``. Never replaces an entry.

    uv run python scripts/add_verified_watches.py evidence.jsonl caracteristiques-montres.csv

The evidence says that the manufacturer publishes the reference. The product file only gives the collection and
model names; its diameter and water resistance are kept when the page of the manufacturer shows the same value.
"""

import argparse
import csv
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from cadran.catalog.brands import canonical_brand, watch_identifier
from cadran.catalog.models import Catalog
from cadran.config.settings import PROJECT_ROOT
from cadran.normalization.reference import reference_key
from cadran.normalization.text import clean

CATALOG = PROJECT_ROOT / "data" / "catalog" / "watches.json"
TOLERANCE_MM = Decimal("0.06")
MAX_WATER_VALUES = 2
"""A page showing more values than that explains the ratings in general. It no longer confirms the one of the watch."""


def number(text: str) -> Decimal | None:
    try:
        return Decimal(text.replace(",", "."))
    except InvalidOperation:
        return None


def confirmed_diameter(row: dict[str, str], evidence: dict[str, Any]) -> float | None:
    """The value of the manufacturer, when it is the one of the product file."""
    stated = number(row["diametre_mm"])
    if stated is None:
        return None
    official = [value for text in evidence["diameters_mm"] if (value := number(text)) is not None]
    closest = min(official, key=lambda value: abs(value - stated), default=None)
    return float(closest) if closest is not None and abs(closest - stated) <= TOLERANCE_MM else None


def confirmed_water(row: dict[str, str], evidence: dict[str, Any]) -> int | None:
    stated, official = number(row["etancheite_m"]), evidence["water_resistance_m"]
    if stated is None or len(official) > MAX_WATER_VALUES or int(stated) not in official:
        return None
    return int(stated)


def without_reference(brand: str, name: str, reference: str) -> str:
    """ "Prospex Speedtimer SSC813 SSC813P1" becomes "Prospex Speedtimer"."""
    key = reference_key(brand, reference)
    kept = [word for word in clean(name).split() if not key.startswith(reference_key(brand, word) or "-")]
    return " ".join(kept)


def entry(row: dict[str, str], evidence: dict[str, Any]) -> dict[str, Any]:
    brand, reference = canonical_brand(row["marque"]), row["reference"].strip()
    model = without_reference(brand, row["modele"], reference)
    collection = clean(row["collection"]).removeprefix(f"{brand} ") or model or brand
    return {
        "watch_id": watch_identifier(brand, reference_key(brand, reference)),
        "brand": brand,
        "collection": collection,
        "model": model or collection,
        "reference_number": reference,
        "display_name": " ".join([brand, (model or collection).removeprefix(f"{brand} "), reference]),
        "movement_type": None,
        "case_material": None,
        "case_diameter_mm": confirmed_diameter(row, evidence),
        "water_resistance_m": confirmed_water(row, evidence),
        "release_year": None,
        "discontinued_year": None,
        "source_url": evidence["url"],
        "source_verified_at": evidence["checked_at"],
        "verification_method": "official_page",
        "as_published": {
            "reference": evidence["published_reference"],
            "name": clean(evidence["published_name"].split(" | ")[0]),
            "movement": None,
            "case_material": None,
        },
        "notes": None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("product_file", type=Path)
    arguments = parser.parse_args()
    document = json.loads(CATALOG.read_text(encoding="utf-8"))
    known = {watch["watch_id"] for watch in document["watches"]}
    with arguments.product_file.open(encoding="utf-8-sig", newline="") as stream:
        rows = {(row["marque"], row["reference"]): row for row in csv.DictReader(stream, delimiter=";")}
    added = []
    for line in arguments.evidence.read_text(encoding="utf-8").splitlines():
        evidence = json.loads(line)
        if not evidence["confirmed"]:
            continue
        watch = entry(rows[evidence["brand"], evidence["reference"]], evidence)
        if watch["watch_id"] not in known:
            known.add(watch["watch_id"])
            added.append(watch)
    document["watches"] += sorted(added, key=lambda watch: (watch["brand"], watch["collection"], watch["watch_id"]))
    Catalog.model_validate(document)
    CATALOG.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(added)} references added, {len(document['watches'])} in the catalogue")


if __name__ == "__main__":
    main()
