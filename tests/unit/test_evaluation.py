import csv
from pathlib import Path

import pytest

from cadran.config.settings import PROJECT_ROOT
from cadran.matching.evaluation import SAMPLE_COLUMNS, EvaluationError, LabelledTitle, evaluate, read_annotations
from cadran.matching.matcher import CatalogMatcher
from cadran.models import ItemKind
from cadran.spreadsheet import inert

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


def test_a_title_cannot_run_in_the_spreadsheet_of_the_annotator(tmp_path: Path, matcher: CatalogMatcher) -> None:
    title = '=HYPERLINK("https://x.invalid";"Omega")'
    assert inert(title) == f"'{title}"
    assert [inert(value) for value in ("Omega", 12, None)] == ["Omega", 12, None]
    path = tmp_path / "annotations.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, SAMPLE_COLUMNS)
        writer.writeheader()
        answers = {"expected_kind": "other", "reference_identifiable": "no", "expected_watch_id": "none"}
        writer.writerow(dict.fromkeys(SAMPLE_COLUMNS, "") | {"title": inert(title)} | answers)
    assert read_annotations(path, matcher)[0].title == title


def test_annotation_files(tmp_path: Path, matcher: CatalogMatcher) -> None:
    path = tmp_path / "annotations.csv"
    # The empty sheet given in the documentation is the one the program reads.
    header = (PROJECT_ROOT / "docs" / "methodology" / "annotation_sheet.csv").read_text(encoding="utf-8-sig")
    assert header.strip().split(",") == list(SAMPLE_COLUMNS)
    rows = f"s,1,Omega,,,watch,yes,{OMEGA},\ns,2,Cadran,,,part,no,none,\n"
    path.write_text(header + rows, encoding="utf-8")
    first, second = read_annotations(path, matcher)
    assert (first.expected_watch_id, first.brand) == (OMEGA, "Omega")
    assert (second.expected_kind, second.expected_watch_id) == (ItemKind.PART, None)
    result = evaluate([first, second], matcher)
    assert {name: scores.titles for name, scores in result.by_reference.items()} == {
        "identifiable": 1,
        "not_identifiable": 1,
    }
    for row in (
        "s,1,Omega,,,watch,yes,,\n",
        "s,1,Omega,,,,yes,none,\n",
        "s,1,Omega,,,watch,yes,omega-unknown,\n",
        "s,1,Omega,,,watch,,none,\n",
    ):
        path.write_text(header + row, encoding="utf-8")
        with pytest.raises(EvaluationError, match="incomplete or invalid"):
            read_annotations(path, matcher)
    with pytest.raises(EvaluationError):
        evaluate([], matcher)
