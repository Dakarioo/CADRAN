"""Measure the classifier and the matcher against what is known to be true.

Two references exist. An annotation file, filled in by a person on a sample of authorised listings:
see ``docs/methodology/PRICE_STATISTICS.md`` for the protocol. And the product files, where brand and
reference are columns of their own: the matcher then reads the title alone, without those columns.
Synthetic titles are never used here.
"""

import csv
import random
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from cadran.catalog.models import PublishedNames, Watch
from cadran.matching.matcher import CatalogMatcher
from cadran.models import ItemKind, MatchStatus
from cadran.normalization.classify import category_kind, classify, with_category
from cadran.spreadsheet import original
from cadran.storage.schema import ListingRow, SourceRow

SAMPLE_COLUMNS = (
    "source",
    "external_id",
    "title",
    "category",
    "url",
    "expected_kind",
    "reference_identifiable",
    "expected_watch_id",
    "comment",
)
NOT_IN_CATALOG = "none"
_ANSWERS = {"yes": True, "no": False}


class EvaluationError(Exception):
    pass


class LabelledTitle(BaseModel):
    model_config = ConfigDict(frozen=True)

    title: str
    category: str | None = None
    brand: str | None = None
    expected_kind: ItemKind
    expected_watch_id: str | None
    """``None`` when the watch is not in the catalogue."""
    reference_identifiable: bool | None = None
    """Whether a careful reader could name the reference from the title alone."""


class Scores(BaseModel):
    """A decision is positive when the matcher announces a reliable match."""

    model_config = ConfigDict(frozen=True)

    titles: int
    expected_matches: int
    true_positives: int
    false_positives: int
    false_negatives: int
    precision: float | None
    recall: float | None
    f1: float | None
    false_positive_rate: float | None
    """Among the titles that should not match, share of those that did."""
    ambiguity_rate: float


class Evaluation(BaseModel):
    model_config = ConfigDict(frozen=True)

    overall: Scores
    kind_accuracy: float
    kind_confusion: dict[str, dict[str, int]]
    """Expected kind, then kind found, then number of titles."""
    match_confusion: dict[str, dict[str, int]]
    by_brand: dict[str, Scores]
    by_category: dict[str, Scores]
    by_reference: dict[str, Scores] = {}
    """Titles whose reference a reader can name, and the others: a program cannot be asked to find the latter."""


class _Outcome(BaseModel):
    model_config = ConfigDict(frozen=True)

    truth: LabelledTitle
    kind: ItemKind
    status: MatchStatus
    watch_id: str | None

    @property
    def is_match(self) -> bool:
        return self.status is MatchStatus.MATCHED

    @property
    def is_correct_match(self) -> bool:
        return self.is_match and self.watch_id == self.truth.expected_watch_id


def evaluate(titles: Sequence[LabelledTitle], matcher: CatalogMatcher) -> Evaluation:
    if not titles:
        raise EvaluationError("nothing to evaluate")
    outcomes = [_decide(title, matcher) for title in titles]
    kinds: dict[str, Counter[str]] = defaultdict(Counter)
    matches: dict[str, Counter[str]] = defaultdict(Counter)
    for outcome in outcomes:
        kinds[outcome.truth.expected_kind.value][outcome.kind.value] += 1
        expected = "in_catalog" if outcome.truth.expected_watch_id else "not_in_catalog"
        found = "wrong_match" if outcome.is_match and not outcome.is_correct_match else outcome.status.value
        matches[expected][found] += 1
    return Evaluation(
        overall=_score(outcomes),
        kind_accuracy=_ratio(sum(o.kind is o.truth.expected_kind for o in outcomes), len(outcomes)) or 0.0,
        kind_confusion={kind: dict(sorted(found.items())) for kind, found in sorted(kinds.items())},
        match_confusion={kind: dict(sorted(found.items())) for kind, found in sorted(matches.items())},
        by_brand=_grouped(outcomes, lambda truth: truth.brand),
        by_category=_grouped(outcomes, lambda truth: truth.category),
        by_reference=_grouped(outcomes, _readability),
    )


def _decide(truth: LabelledTitle, matcher: CatalogMatcher) -> _Outcome:
    evidence = matcher.read(truth.title)
    kind = with_category(
        classify(truth.title, has_reference=bool(evidence.found), brands=matcher.brands),
        category_kind(truth.category) if truth.category else None,
    ).kind
    result = matcher.decide(truth.title, kind, evidence)
    return _Outcome(truth=truth, kind=kind, status=result.status, watch_id=result.watch_id)


def _score(outcomes: Sequence[_Outcome]) -> Scores:
    expected = sum(outcome.truth.expected_watch_id is not None for outcome in outcomes)
    correct = sum(outcome.is_correct_match for outcome in outcomes)
    announced = sum(outcome.is_match for outcome in outcomes)
    wrong_on_negatives = sum(outcome.is_match for outcome in outcomes if outcome.truth.expected_watch_id is None)
    precision, recall = _ratio(correct, announced), _ratio(correct, expected)
    return Scores(
        titles=len(outcomes),
        expected_matches=expected,
        true_positives=correct,
        false_positives=announced - correct,
        false_negatives=expected - correct,
        precision=precision,
        recall=recall,
        f1=_ratio(2 * correct, announced + expected),
        false_positive_rate=_ratio(wrong_on_negatives, len(outcomes) - expected),
        ambiguity_rate=_ratio(sum(o.status is MatchStatus.AMBIGUOUS for o in outcomes), len(outcomes)) or 0.0,
    )


def _grouped(outcomes: Iterable[_Outcome], key: Callable[[LabelledTitle], str | None]) -> dict[str, Scores]:
    groups: dict[str, list[_Outcome]] = defaultdict(list)
    for outcome in outcomes:
        if name := key(outcome.truth):
            groups[name].append(outcome)
    return {name: _score(group) for name, group in sorted(groups.items())}


def _readability(truth: LabelledTitle) -> str | None:
    if truth.reference_identifiable is None:
        return None
    return "identifiable" if truth.reference_identifiable else "not_identifiable"


def _ratio(part: int, whole: int) -> float | None:
    return round(part / whole, 4) if whole else None


def read_annotations(path: Path, matcher: CatalogMatcher) -> list[LabelledTitle]:
    """Rows completed by the annotator. An unfinished row stops the reading: it would bias the result."""
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        titles = [
            LabelledTitle(
                title=original(row["title"]),
                category=row["category"] or None,
                expected_kind=ItemKind(row["expected_kind"].strip()),
                expected_watch_id=_expected_watch(row["expected_watch_id"].strip(), matcher),
                # Optional column: a sheet written before it existed is still read, without that breakdown.
                reference_identifiable=_ANSWERS[row["reference_identifiable"].strip()]
                if "reference_identifiable" in row
                else None,
            )
            for row in rows
        ]
    except (OSError, KeyError, ValueError, ValidationError) as error:
        raise EvaluationError(f"{path.name}: incomplete or invalid annotation file ({error})") from error
    return [
        title.model_copy(update={"brand": matcher.watch(title.expected_watch_id).brand})
        if title.expected_watch_id
        else title
        for title in titles
    ]


def _expected_watch(value: str, matcher: CatalogMatcher) -> str | None:
    if value == NOT_IN_CATALOG:
        return None
    if not value or not matcher.knows(value):
        raise ValueError(f"expected_watch_id: {value or 'empty'}")
    return value


def draw_sample(session: Session, size: int, seed: int) -> list[dict[str, str]]:
    """Simple random draw of listings to annotate: every listing has the same chance.

    Balancing the draw on the answers of the matcher would favour the rare ones and bias every rate
    measured on the sample. That answer is also left out of the file, so that it does not influence
    the annotator. Product files are excluded: they are not marketplace listings.
    """
    rows = session.execute(
        select(SourceRow.code, ListingRow)
        .join(ListingRow, ListingRow.source_id == SourceRow.id)
        .where(ListingRow.item_kind_rule != "source_scope")
        .order_by(ListingRow.id)
    ).all()
    drawn = random.Random(seed).sample(rows, min(size, len(rows)))  # noqa: S311 - reproducible draw
    return [
        dict.fromkeys(SAMPLE_COLUMNS, "")
        | {
            "source": code,
            "external_id": listing.external_id,
            "title": listing.raw_title,
            "category": listing.category_text or "",
            "url": listing.url or "",
        }
        for code, listing in drawn
    ]


def product_sheet_titles(session: Session, source_code: str) -> list[ListingRow]:
    return list(
        session.scalars(
            select(ListingRow)
            .join(SourceRow, SourceRow.id == ListingRow.source_id)
            .where(SourceRow.code == source_code, ListingRow.item_kind_rule == "source_scope")
            .order_by(ListingRow.external_id)
        )
    )


def against_catalog(rows: Iterable[ListingRow]) -> list[LabelledTitle]:
    """Real titles, with the match given by the columns of the product file."""
    return [_labelled(row, row.watch_id if row.match_status == MatchStatus.MATCHED.value else None) for row in rows]


def against_half_of_the_file(rows: Sequence[ListingRow], seed: int) -> tuple[list[LabelledTitle], CatalogMatcher]:
    """Catalogue made of half the products: the other half must not match.

    The pilot catalogue shares few references with the open files. This split measures how the matcher
    reads references in real titles, with close neighbours left out of the catalogue on purpose.
    """
    known = [row for row in rows if row.brand and row.reference_key and row.reference_display]
    drawn = random.Random(seed).sample(known, len(known) // 2)  # noqa: S311 - reproducible draw
    watches = {row.id: _as_watch(row) for row in drawn}
    titles = [_labelled(row, watches[row.id].watch_id if row.id in watches else None) for row in known]
    return titles, CatalogMatcher(watches.values())


def _labelled(row: ListingRow, watch_id: str | None) -> LabelledTitle:
    return LabelledTitle(title=row.raw_title, brand=row.brand, expected_kind=ItemKind.WATCH, expected_watch_id=watch_id)


def _as_watch(row: ListingRow) -> Watch:
    """Only what the matcher reads, without validation: this object never reaches the catalogue."""
    reference = row.reference_display or ""
    fields: dict[str, Any] = {
        "watch_id": f"{row.brand}-{row.reference_key}".lower(),
        "brand": row.brand,
        "collection": row.collection,
        "model": row.raw_title,
        "reference_number": reference,
        "case_diameter_mm": None,
        "as_published": PublishedNames(reference=reference, name=row.raw_title),
    }
    return Watch.model_construct(**fields)
