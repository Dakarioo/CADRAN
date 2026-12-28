from argparse import Namespace
from collections import Counter
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from cadran import commands
from cadran.matching import evaluation
from cadran.matching.matcher import CatalogMatcher
from cadran.models import DataOrigin
from cadran.pipelines.report import price_statement
from tests.integration.conftest import Harness


def test_product_titles_are_read_without_the_columns(harness: Harness, matcher: CatalogMatcher) -> None:
    harness.run()
    with Session(harness.engine) as session:
        rows = evaluation.product_sheet_titles(session, "mywatchprices")
        assert len(rows) == 7
        catalogue = evaluation.evaluate(evaluation.against_catalog(rows), matcher).overall
        assert (catalogue.expected_matches, catalogue.true_positives, catalogue.false_positives) == (1, 1, 0)
        titles, half = evaluation.against_half_of_the_file(rows, seed=1)
        assert sum(title.expected_watch_id is not None for title in titles) == 3
        scores = evaluation.evaluate(titles, half).overall
        assert (scores.titles, scores.false_positives) == (7, 0)
        # Same seed, same split: a measure can be reproduced.
        assert evaluation.against_half_of_the_file(rows, seed=1)[0] == titles


def test_the_sample_to_annotate_hides_the_answer(harness: Harness) -> None:
    harness.run()
    with Session(harness.engine) as session:
        sample = evaluation.draw_sample(session, 10, seed=1)
        assert sample == evaluation.draw_sample(session, 10, seed=1)
        everything = evaluation.draw_sample(session, 1000, seed=1)
    assert {row["source"] for row in everything} == {"ebay", "partner-synthetic"}  # product files are left out
    assert (len(sample), len(everything)) == (10, 19)
    assert all(row["expected_kind"] == row["expected_watch_id"] == "" for row in everything)
    assert set(sample[0]) == set(evaluation.SAMPLE_COLUMNS)


def test_every_listing_has_the_same_chance_to_be_drawn(harness: Harness) -> None:
    harness.run()
    with Session(harness.engine) as session:
        drawn = Counter(
            row["external_id"] for seed in range(400) for row in evaluation.draw_sample(session, 5, seed=seed)
        )
    # 400 draws of 5 among 19: 105 expected each, standard deviation 8.8.
    assert len(drawn) == 19
    assert all(65 < count < 145 for count in drawn.values())


def test_commands_on_a_filled_database(harness: Harness, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    harness.run()
    assert commands.stats(harness.settings, Namespace()) == 0
    printed = capsys.readouterr().out
    assert "mywatchprices, prix public conseillé par la marque, montre neuve, au 2026-01-15" in printed
    assert "insufficient_data" in printed
    output = tmp_path / "sample.csv"
    assert commands.sample(harness.settings, Namespace(output=output, size=5, seed=1)) == 0
    assert len(output.read_text(encoding="utf-8-sig").splitlines()) == 6
    assert "Attention" not in capsys.readouterr().out
    assert commands.sample(harness.settings, Namespace(output=output, size=300, seed=1)) == 0
    assert "Attention : 300 annonces demandées" in capsys.readouterr().out
    arguments = Namespace(annotations=None, product_sheets="mywatchprices", seed=1, json=None)
    assert commands.evaluate(harness.settings, arguments) == 0
    assert "half_of_the_file" in capsys.readouterr().out
    assert commands.forget(harness.settings, Namespace(source="ebay", external_id="v1|SYNTHETIC001|0")) == 0
    assert commands.purge(harness.settings, Namespace(source="mywatchprices", yes=True)) == 0
    assert "7 annonces effacées" in capsys.readouterr().out


def test_a_real_report_names_the_nature_of_the_prices(harness: Harness) -> None:
    report = harness.run().model_copy(update={"data_origin": DataOrigin.REAL})
    assert price_statement(report) == (
        "Prix réels acquis pendant cette exécution : 8 × prix demandé par un vendeur ; "
        "1 × résultat d'enchère, frais non précisés par la source ; 1 × prix adjugé, frais compris ; "
        "6 × prix public conseillé par la marque, montre neuve ; "
        "3 × prix affiché par un commerçant, montre neuve ; 1 × prix de vente confirmé par la source."
    )
