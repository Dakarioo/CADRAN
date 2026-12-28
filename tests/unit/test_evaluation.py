from pathlib import Path

import pytest

from cadran.matching.evaluation import EvaluationError, LabelledTitle, evaluate, read_annotations
from cadran.matching.matcher import CatalogMatcher
from cadran.models import ItemKind

OMEGA = "omega-31030425001001"


def label(title: str, expected: str | None, kind: ItemKind = ItemKind.WATCH, **fields: str) -> LabelledTitle:
    return LabelledTitle(title=title, expected_kind=kind, expected_watch_id=expected, **fields)


def test_measures(matcher: CatalogMatcher) -> None:
    """Invented titles: they check the arithmetic, they say nothing about the quality of the matcher."""
    result = evaluate(
        [
            label("Montre Omega Speedmaster 310.30.42.50.01.001", OMEGA, brand="Omega"),
            label("Montre Omega Speedmaster", OMEGA, brand="Omega"),  # missed: no reference
            label("Montre Rolex 124060", "rolex-126610ln", brand="Rolex"),  # another watch is announced
            label("Montre Tudor 79030N", None, brand="Tudor"),  # should not have matched
            label("Montre Seiko SNK809", None, brand="Seiko"),
            label("Cadran Rolex 124060", None, ItemKind.PART),
            label("Rolex 124060 mod", None),
        ],
        matcher,
    )
    scores = result.overall
    assert (scores.titles, scores.expected_matches) == (7, 3)
    assert (scores.true_positives, scores.false_positives, scores.false_negatives) == (1, 2, 2)
    assert (scores.precision, scores.recall, scores.f1) == (0.3333, 0.3333, 0.3333)
    assert scores.false_positive_rate == 0.25
    assert result.match_confusion["in_catalog"]["wrong_match"] == 1
    assert result.kind_confusion["part"] == {"part": 1}
    assert result.by_brand["Omega"].recall == 0.5
    assert result.by_brand["Seiko"].precision is None  # nothing announced: no precision, rather than zero


def test_the_category_is_used_and_measured(matcher: CatalogMatcher) -> None:
    result = evaluate([label("Omega Speedmaster 310.30.42.50.01.001", OMEGA, category="Bracelets de montre")], matcher)
    assert result.by_category["Bracelets de montre"].recall == 0.0


def test_annotation_files(tmp_path: Path, matcher: CatalogMatcher) -> None:
    path = tmp_path / "annotations.csv"
    header = "source,external_id,title,category,url,expected_kind,expected_watch_id,comment\n"
    path.write_text(header + f"s,1,Omega,,,watch,{OMEGA},\ns,2,Cadran,,,part,none,\n", encoding="utf-8")
    first, second = read_annotations(path, matcher)
    assert (first.expected_watch_id, first.brand) == (OMEGA, "Omega")
    assert (second.expected_kind, second.expected_watch_id) == (ItemKind.PART, None)
    for row in ("s,1,Omega,,,watch,,\n", "s,1,Omega,,,,none,\n", "s,1,Omega,,,watch,omega-unknown,\n"):
        path.write_text(header + row, encoding="utf-8")
        with pytest.raises(EvaluationError, match="incomplete or invalid"):
            read_annotations(path, matcher)
    with pytest.raises(EvaluationError):
        evaluate([], matcher)
