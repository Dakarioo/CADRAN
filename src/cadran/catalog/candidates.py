"""Candidate level of the catalogue: references extracted from open product files, awaiting a verification.

A candidate is a lead, never a fact. It is not used to identify a listing, and a score is not a proof: only the
page of the manufacturer moves a reference to the verified level. The score adds up named reasons, so that
anyone can see why one candidate deserves to be checked before another.
"""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from datetime import date
from decimal import Decimal
from itertools import chain
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from cadran.catalog.brands import TARGETS, watch_identifier
from cadran.catalog.models import Watch
from cadran.contracts.policy import Use, is_allowed
from cadran.contracts.registry import ContractRegistry
from cadran.matching.matcher import looks_like_reference
from cadran.models import RETAIL_TYPES, ItemKind, ListingState
from cadran.storage.schema import ListingRow, SourceRow

DIAMETER_TOLERANCE_MM = Decimal(1)
BASE_SCORE = 0.4
WEIGHTS = {
    "second_source": 0.2,
    "same_gtin_in_two_sources": 0.2,
    "valid_gtin": 0.1,
    "diameters_agree": 0.1,
    "reference_shape": 0.1,
    "gtin_differs": -0.3,
    "gtin_shared_with_another_reference": -0.3,
    "diameters_differ": -0.3,
}
MIN_SCORE, MAX_SCORE = 0.05, 0.95
"""1 is the score of a verified reference: no candidate reaches it."""


class CandidateSource(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    source_id: str
    published_reference: str
    """Spelling of the source, market suffix included."""
    gtin: str | None
    case_diameter_mm: float | None
    url: str | None


class Candidate(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    candidate_id: str
    """Same rule as ``watch_id``: the identifier does not change on the day the reference is verified."""
    brand: str
    reference_key: str
    collection: str | None
    category: str | None
    confidence: float = Field(ge=MIN_SCORE, le=MAX_SCORE)
    reasons: tuple[str, ...]
    conflicts: tuple[str, ...]
    sources: tuple[CandidateSource, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _explained(self) -> "Candidate":
        if self.candidate_id != watch_identifier(self.brand, self.reference_key):
            raise ValueError(f"{self.candidate_id}: identifier does not match brand and reference")
        if self.confidence != _score(chain(self.reasons, self.conflicts)):
            raise ValueError(f"{self.candidate_id}: the score is not the sum of its reasons")
        return self


class CandidateCatalog(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: Literal[1] = 1
    level: Literal["candidate"] = "candidate"
    warning: str = "Références extraites automatiquement, en attente de vérification : ne pas les dire validées."
    generated_on: date
    attributions: tuple[str, ...]
    candidates: tuple[Candidate, ...]


def load_candidates(path: Path) -> CandidateCatalog:
    return CandidateCatalog.model_validate_json(path.read_text(encoding="utf-8"))


def extract_candidates(
    session: Session, contracts: ContractRegistry, verified: Iterable[Watch], today: date
) -> CandidateCatalog:
    """Target brands only, from the product files whose records may be redistributed: the result is public.

    Auction results are left out: a lot is an old watch described by hand, not an entry of a product file.
    """
    allowed = sorted(
        code
        for code, contract in contracts.items()
        if contract.price_types
        and RETAIL_TYPES.issuperset(contract.price_types)
        and is_allowed(contract, Use.REDISTRIBUTE, today)
    )
    rows = session.execute(
        select(SourceRow.code, ListingRow)
        .join(ListingRow, ListingRow.source_id == SourceRow.id)
        .where(
            SourceRow.code.in_(allowed),
            ListingRow.brand.in_(TARGETS),
            ListingRow.reference_key.is_not(None),
            ListingRow.item_kind == ItemKind.WATCH.value,
            ListingRow.state != ListingState.REMOVED.value,
        )
        .order_by(SourceRow.code, ListingRow.id)
    )
    known = {(watch.brand, watch.reference_key) for watch in verified}
    found: dict[tuple[str, str], dict[str, ListingRow]] = defaultdict(dict)
    holders: dict[str, set[tuple[str, str]]] = defaultdict(set)
    for code, listing in rows:
        identity = (listing.brand or "", listing.reference_key or "")
        if listing.gtin:
            holders[listing.gtin].add(identity)
        if identity not in known:
            found[identity].setdefault(code, listing)
    candidates = [
        _candidate(brand, key, held, shared={gtin for gtin, owners in holders.items() if len(owners) > 1})
        for (brand, key), held in sorted(found.items())
    ]
    used = {source.source_id for candidate in candidates for source in candidate.sources}
    return CandidateCatalog(
        generated_on=today,
        attributions=tuple(contracts[code].attribution for code in sorted(used)),
        candidates=tuple(candidates),
    )


def _candidate(brand: str, key: str, held: Mapping[str, ListingRow], *, shared: set[str]) -> Candidate:
    listings = list(held.values())
    codes = {listing.gtin for listing in listings if listing.gtin}
    diameters = [listing.case_diameter_mm for listing in listings if listing.case_diameter_mm is not None]
    several = len(listings) > 1
    agree = len(diameters) > 1 and max(diameters) - min(diameters) <= DIAMETER_TOLERANCE_MM
    facts = {
        "second_source": several,
        "same_gtin_in_two_sources": several and len(codes) == 1 and all(listing.gtin for listing in listings),
        "valid_gtin": bool(codes),
        "diameters_agree": agree,
        "reference_shape": looks_like_reference(brand, listings[0].reference_display or key) is True,
        "gtin_differs": len(codes) > 1,
        "gtin_shared_with_another_reference": bool(codes & shared),
        "diameters_differ": len(diameters) > 1 and not agree,
    }
    present = [name for name, is_true in facts.items() if is_true]
    return Candidate(
        candidate_id=watch_identifier(brand, key),
        brand=brand,
        reference_key=key,
        collection=next((listing.collection for listing in listings if listing.collection), None),
        category=next((listing.category for listing in listings if listing.category), None),
        confidence=_score(present),
        reasons=tuple(name for name in present if WEIGHTS[name] > 0),
        conflicts=tuple(name for name in present if WEIGHTS[name] < 0),
        sources=tuple(
            CandidateSource(
                source_id=code,
                published_reference=listing.reference_display or key,
                gtin=listing.gtin,
                case_diameter_mm=None if listing.case_diameter_mm is None else float(listing.case_diameter_mm),
                url=listing.url,
            )
            for code, listing in sorted(held.items())
        ),
    )


def _score(names: Iterable[str]) -> float:
    return round(min(MAX_SCORE, max(MIN_SCORE, BASE_SCORE + sum(WEIGHTS[name] for name in names))), 2)
