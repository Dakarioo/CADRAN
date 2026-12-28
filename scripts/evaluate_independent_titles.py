"""Measure the matcher on the titles of a product file that no rule was ever written from.

    uv run python scripts/evaluate_independent_titles.py titles.csv --out result.json

The file needs three columns: marque, reference, titre. Half of its references make a catalogue, the other half
must not match. A reference already present in the local database belongs to a file the rules were written from:
the result is given with and without them, and only the second one is independent.
"""

import argparse
import csv
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from cadran.catalog.brands import canonical_brand
from cadran.catalog.models import load_catalog
from cadran.config.settings import Settings
from cadran.matching import evaluation
from cadran.matching.matcher import MATCHER_VERSION, CatalogMatcher
from cadran.normalization.reference import reference_key
from cadran.storage.database import open_database
from cadran.storage.schema import ListingRow


def read(path: Path) -> list[ListingRow]:
    """One row for each reference: two titles of one watch would count twice."""
    rows: dict[tuple[str, str], ListingRow] = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for position, line in enumerate(csv.DictReader(stream), start=1):
            brand = canonical_brand(line["marque"])
            key = reference_key(brand, line["reference"])
            if key and line["titre"]:
                rows[brand, key] = ListingRow(
                    id=position,
                    raw_title=line["titre"],
                    brand=brand,
                    reference_key=key,
                    reference_display=line["reference"],
                )
    return list(rows.values())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("titles", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=2028)
    arguments = parser.parse_args()
    settings = Settings()
    rows = read(arguments.titles)
    engine = open_database(settings.database_url)
    with Session(engine) as session:
        known = {(brand, key) for brand, key in session.execute(select(ListingRow.brand, ListingRow.reference_key))}
    engine.dispose()
    unseen = [row for row in rows if (row.brand, row.reference_key) not in known]
    watches = load_catalog(settings.catalog_path).watches
    verified, identifiers = CatalogMatcher(watches), {(w.brand, w.reference_key): w.watch_id for w in watches}
    result: dict[str, object] = {"matcher_version": MATCHER_VERSION, "references": len(rows), "unseen": len(unseen)}
    for name, sample in (("whole_file", rows), ("unseen_references", unseen)):
        titles, half = evaluation.against_half_of_the_file(sample, arguments.seed)
        measured = evaluation.evaluate(titles, half)
        result[f"half_{name}"] = measured.model_dump(mode="json")
        truth = [
            title.model_copy(update={"expected_watch_id": identifiers.get((row.brand or "", row.reference_key or ""))})
            for title, row in zip(titles, sample, strict=True)
        ]
        result[f"verified_catalog_{name}"] = evaluation.evaluate(truth, verified).model_dump(mode="json")
        print(name, measured.overall.model_dump())
        print("  ", evaluation.evaluate(truth, verified).overall.model_dump())
    arguments.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
