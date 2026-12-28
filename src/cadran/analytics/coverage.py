"""What the stored data covers: brands, references, filled fields, and what the sources share.

Coverage is a fact about the sources read, never an estimate of the market.
"""

from collections import defaultdict
from collections.abc import Collection, Mapping
from datetime import date
from itertools import combinations

from pydantic import BaseModel, ConfigDict
from sqlalchemy import Integer, case, func, select
from sqlalchemy.orm import Session

from cadran.models import UNUSABLE_TYPES, ItemKind, ListingState
from cadran.storage.schema import ListingObservationRow, ListingRow, SourceRow, WatchRow

FIELDS = ("collection", "reference_key", "gtin", "case_diameter_mm", "category", "country", "condition_grade")
"""Fields whose fill rate is measured for every source."""

Identity = tuple[str, str]
"""Brand and normalized reference."""


class SourceCoverage(BaseModel):
    model_config = ConfigDict(frozen=True)

    source_id: str
    listings: int
    watches: int
    brands: int
    references: int
    priced: int
    """Watches with at least one usable price in euros."""
    first_day: date
    last_day: date
    filled: dict[str, float]
    """Share of the listings that carry each field."""


class Overlap(BaseModel):
    """References that two sources both describe."""

    model_config = ConfigDict(frozen=True)

    sources: tuple[str, str]
    brands: int
    references: int


def coverage_snapshot(session: Session, sources: Collection[str] | None = None) -> dict[str, int]:
    """A few counts, stored with every run: their series shows how the coverage evolves."""
    identities = identities_by_source(session, sources)
    every = set().union(*identities.values()) if identities else set()
    seen_in: dict[Identity, int] = defaultdict(int)
    for held in identities.values():
        for identity in held:
            seen_in[identity] += 1
    catalogue = {(brand, key) for brand, key in session.execute(select(WatchRow.brand, WatchRow.reference_key))}
    return {
        "brands": len({brand for brand, _ in every}),
        "references": len(every),
        "references_in_several_sources": sum(count > 1 for count in seen_in.values()),
        "catalog_references": len(catalogue),
        "catalog_references_observed": len(catalogue & every),
    }


def identities_by_source(session: Session, sources: Collection[str] | None = None) -> Mapping[str, set[Identity]]:
    """Complete watches with a known brand and reference, withdrawn listings left out."""
    statement = (
        select(SourceRow.code, ListingRow.brand, ListingRow.reference_key)
        .join(ListingRow, ListingRow.source_id == SourceRow.id)
        .where(
            ListingRow.item_kind == ItemKind.WATCH.value,
            ListingRow.state != ListingState.REMOVED.value,
            ListingRow.brand.is_not(None),
            ListingRow.reference_key.is_not(None),
        )
        .distinct()
    )
    if sources is not None:
        statement = statement.where(SourceRow.code.in_(sorted(sources)))
    rows = session.execute(statement)
    held: dict[str, set[Identity]] = defaultdict(set)
    for code, brand, key in rows:
        held[code].add((brand or "", key or ""))
    return held


def source_coverage(session: Session) -> list[SourceCoverage]:
    is_watch = ListingRow.item_kind == ItemKind.WATCH.value
    priced = (
        select(ListingObservationRow.listing_id)
        .where(
            ListingObservationRow.price_eur.is_not(None),
            ListingObservationRow.price_type.not_in(sorted(UNUSABLE_TYPES)),
        )
        .distinct()
    )
    counts = session.execute(
        select(
            SourceRow.code,
            func.count(ListingRow.id),
            func.sum(case((is_watch, 1), else_=0)).cast(Integer),
            func.sum(case((is_watch & ListingRow.id.in_(priced), 1), else_=0)).cast(Integer),
            func.min(ListingRow.first_seen_at),
            func.max(ListingRow.last_seen_at),
            *(func.count(getattr(ListingRow, field)) for field in FIELDS),
        )
        .join(ListingRow, ListingRow.source_id == SourceRow.id)
        .group_by(SourceRow.code)
        .order_by(SourceRow.code)
    ).all()
    identities = identities_by_source(session)
    result = []
    for code, listings, watches, with_price, first, last, *filled in counts:
        held = identities.get(code, set())
        result.append(
            SourceCoverage(
                source_id=code,
                listings=listings,
                watches=watches,
                brands=len({brand for brand, _ in held}),
                references=len(held),
                priced=with_price,
                first_day=first.date(),
                last_day=last.date(),
                filled={field: round(count / listings, 4) for field, count in zip(FIELDS, filled, strict=True)},
            )
        )
    return result


def overlaps(identities: Mapping[str, set[Identity]]) -> list[Overlap]:
    return [
        Overlap(
            sources=(first, second),
            brands=len({brand for brand, _ in identities[first]} & {brand for brand, _ in identities[second]}),
            references=len(identities[first] & identities[second]),
        )
        for first, second in combinations(sorted(identities), 2)
    ]
