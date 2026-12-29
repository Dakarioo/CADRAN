import json
import os
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cadran.cli import main
from cadran.config.settings import Settings
from cadran.models import DataOrigin
from cadran.pipelines.daily import UnknownStepError
from cadran.pipelines.fixtures import FixtureError, load_manifest
from cadran.pipelines.report import to_markdown, write_report
from cadran.pipelines.results import RunReport, RunStatus, StepStatus
from cadran.storage.schema import ExchangeRateRow, ListingObservationRow, ListingRow, PipelineRunRow, QualityIssueRow
from tests.conftest import NOW
from tests.integration.conftest import Harness


def step(report: RunReport, name: str):
    return next(step for step in report.steps if step.name == name)


def test_end_to_end(harness: Harness) -> None:
    report = harness.run()
    assert report.status is RunStatus.SUCCESS
    # Counted by hand from tests/fixtures: 16 eBay items and 5 partner rows, one invalid in each, then
    # 8 public prices (one without reference, one without price) and 6 retail prices (one repeated
    # row, one reference published with two prices), then 3 auction lots, one of them without a reference.
    assert report.listings == {
        "fetched": 38,
        "rejected": 5,
        "duplicates": 1,
        "priced": 29,
        "new_listings": 32,
        "new_observations": 32,
        "complete_watches": 25,
        "identified": 23,
        "reliable_matches": 12,
        "usable": 20,
        "excluded": 17,
    }
    assert report.price_types == {
        "asking": 8,
        "auction_result": 1,
        "hammer_with_fees": 1,
        "retail_list": 6,
        "retail_offer": 3,
        "sold": 1,
    }
    assert report.issues == {
        "currency_ambiguous": 1,
        "possible_duplicate": 2,
        "price_format_assumed": 1,
        "price_missing": 1,
        "price_not_positive": 1,
        "record_rejected": 5,
    }
    assert {item.subject: item.is_fresh for item in report.freshness} == {
        "aggregates:timepiecehunter": True,
        "exchange_rates": True,
        "listings:ebay": True,
        "listings:galerie_des_montres": True,
        "listings:mostexpensivewatches": True,
        "listings:mywatchprices": True,
        "listings:partner-synthetic": True,
        "listings:watchcharts": False,
    }

    with Session(harness.engine) as session:
        dollars = session.scalars(
            select(ListingObservationRow).where(
                ListingObservationRow.price_currency == "USD", ListingObservationRow.price_type == "asking"
            )
        ).one()
        assert (dollars.price_amount, dollars.fx_rate) == (Decimal("1250.00"), Decimal("1.250000"))
        assert dollars.price_eur == Decimal("1000.00")
        assert dollars.fx_rate_date is not None
        bracelet = session.scalars(select(ListingRow).where(ListingRow.raw_title.startswith("Bracelet"))).one()
        assert (bracelet.item_kind, bracelet.watch_id) == ("strap", None)
        assert bracelet.match_candidates == ["omega-31030425001001"]
        assert "synthetic_seller" not in json.dumps([row.raw_title for row in session.scalars(select(ListingRow))])


def test_running_twice_changes_nothing(harness: Harness) -> None:
    harness.run()
    report = harness.run()
    assert (report.listings["new_listings"], report.listings["new_observations"]) == (0, 0)
    assert step(report, "fx:ecb").metrics["added"] == 0
    with Session(harness.engine) as session:
        assert len(session.scalars(select(ListingRow)).all()) == 32
        assert len(session.scalars(select(ListingObservationRow)).all()) == 32
        assert len(session.scalars(select(PipelineRunRow)).all()) == 2


@pytest.mark.postgres
def test_the_same_pipeline_on_postgresql(settings: Settings, fixture_dir: Path) -> None:
    """The target database: an empty one, given by TEST_POSTGRES_URL."""
    url = os.environ["TEST_POSTGRES_URL"]
    harness = Harness(settings.model_copy(update={"database_url": url}), fixture_dir)
    first, second = harness.run(), harness.run()
    assert (first.status, first.listings["usable"]) == (RunStatus.SUCCESS, 20)
    assert (second.listings["new_listings"], second.listings["new_observations"]) == (0, 0)
    harness.now = NOW + timedelta(days=1, hours=1)
    assert step(harness.run(), "retention").metrics == {"deleted_observations": {"ebay": 15}}
    with Session(harness.engine) as session:
        # The listing in dollars was seen again the next day: only that observation is left.
        dollars = session.scalars(
            select(ListingObservationRow).where(
                ListingObservationRow.price_currency == "USD", ListingObservationRow.price_type == "asking"
            )
        ).one()
        assert dollars.observed_at == harness.now
        assert dollars.observed_on == harness.now.date()
        assert (dollars.price_amount, dollars.price_eur) == (Decimal("1250.00"), Decimal("1000.00"))
        rates = session.scalars(select(ExchangeRateRow.rate).where(ExchangeRateRow.currency == "USD")).all()
        assert set(rates) == {Decimal("1.250000"), Decimal("1.000000")}
    harness.engine.dispose()


def test_the_next_day_adds_observations_and_applies_retention(harness: Harness) -> None:
    harness.run()
    harness.now = NOW + timedelta(days=1, hours=1)
    report = harness.run()
    # The retail file is read every thirty days, the auction results every seven: they are not due.
    assert step(report, "listings:galerie_des_montres").error_code == "not_due"
    assert (report.listings["new_listings"], report.listings["new_observations"]) == (0, 32 - 3 - 3)
    # eBay observations are kept one day; the others stay.
    assert step(report, "retention").metrics == {"deleted_observations": {"ebay": 15}}


def test_the_detail_of_old_issues_is_forgotten_and_their_number_kept(harness: Harness) -> None:
    first = harness.run()
    count = select(func.count()).select_from(QualityIssueRow).join(PipelineRunRow)
    harness.now = NOW + timedelta(days=89)
    harness.run(only=("retention",))
    with Session(harness.engine) as session:
        # The issues of the eBay listings left with them, the day their contract stops allowing storage.
        left = session.scalar(count)
        assert 0 < (left or 0) < sum(first.issues.values())
    harness.now = NOW + timedelta(days=91)
    assert step(harness.run(only=("retention",)), "retention").metrics["deleted_issues"] == left
    with Session(harness.engine) as session:
        assert session.scalar(count) == 0
        run = session.scalars(select(PipelineRunRow).order_by(PipelineRunRow.id)).first()
        assert run is not None
        assert run.metrics["issues"] == first.issues


def test_a_large_price_change_is_reported(harness: Harness) -> None:
    harness.run(only=("listings:partner_feed",))
    feed = harness.fixtures / "inbox" / "partner-synthetic.csv"
    feed.write_text(feed.read_text(encoding="utf-8").replace("1 234,50", "234,50"), encoding="utf-8")
    harness.now = NOW + timedelta(days=1)
    assert harness.run(only=("listings:partner_feed",)).issues["price_jump"] == 1


@pytest.mark.parametrize(
    ("answer", "code"),
    [
        (httpx.Response(500), "source_unavailable"),
        (httpx.Response(429), "quota_exhausted"),
        (httpx.Response(403), "access_denied"),
        (httpx.Response(200, text="oops"), "malformed_response"),
        (httpx.Response(200, json={"itemSummaries": "oops"}), "malformed_response"),
    ],
)
def test_a_failing_source_does_not_stop_the_others(harness: Harness, answer: httpx.Response, code: str) -> None:
    report = harness.run(lambda request: answer if "item_summary" in request.url.path else None)
    assert report.status is RunStatus.PARTIAL
    failed = step(report, "listings:ebay")
    assert (failed.status, failed.error_code) == (StepStatus.FAILED, code)
    assert step(report, "listings:partner-synthetic").status is StepStatus.SUCCESS
    assert report.listings["fetched"] == 38 - 16  # nothing was invented to replace eBay


def test_only_the_failed_steps_are_run_again(harness: Harness) -> None:
    harness.run(lambda request: httpx.Response(500) if request.url.path.endswith(".xml") else None)
    pipeline = harness.pipeline()
    assert pipeline.failed_steps() == ("fx:ecb",)
    report = pipeline.run(pipeline.failed_steps())
    assert [(result.name, result.status) for result in report.steps] == [("fx:ecb", StepStatus.SUCCESS)]
    assert pipeline.failed_steps() == ()


def test_missing_credentials_skip_the_source_and_say_why(harness: Harness) -> None:
    report = harness.run(ebay_client_id=None)
    skipped = step(report, "listings:ebay")
    assert (skipped.status, skipped.error_code) == (StepStatus.SKIPPED, "not_configured")
    assert "CADRAN_EBAY_CLIENT_ID" in (skipped.detail or "")
    assert report.status is RunStatus.SUCCESS


def test_a_database_error_rolls_back_the_step(harness: Harness, monkeypatch: pytest.MonkeyPatch) -> None:
    from sqlalchemy.exc import OperationalError

    from cadran.pipelines import daily

    original = daily.save_batch

    def failing(*arguments, **options):
        original(*arguments, **options)  # the rows are written, then the transaction breaks
        raise OperationalError("INSERT", {"title": "private value"}, Exception("disk full"))

    monkeypatch.setattr(daily, "save_batch", failing)
    report = harness.run(only=("listings:ebay",))
    assert report.status is RunStatus.FAILED
    assert step(report, "listings:ebay").error_code == "storage_error"
    assert "private value" not in report.model_dump_json()
    with Session(harness.engine) as session:
        assert session.scalars(select(ListingRow)).all() == []
        assert session.scalars(select(PipelineRunRow)).one().status == "failed"


def test_without_a_rate_the_original_price_is_kept_and_not_converted(harness: Harness) -> None:
    report = harness.run(only=("listings:ebay",))
    assert report.issues["fx_rate_missing"] == 2  # one price in dollars, one in Swiss francs
    with Session(harness.engine) as session:
        row = session.scalars(select(ListingObservationRow).where(ListingObservationRow.price_currency == "USD")).one()
        assert (row.price_amount, row.price_eur, row.conversion_status) == (
            Decimal("1250.00"),
            None,
            "missing_rate",
        )
        assert session.scalars(select(QualityIssueRow).where(QualityIssueRow.rule == "fx_rate_missing")).first()


def test_disabled_sources_and_unknown_steps(harness: Harness) -> None:
    report = harness.run(sources=("ecb",))
    assert [result.name for result in report.steps] == ["fx:ecb", "retention", "analytics"]
    with pytest.raises(UnknownStepError):
        harness.run(only=("listings:chrono24",))


def test_the_report_holds_no_listing_content(harness: Harness, tmp_path: Path) -> None:
    report = harness.run()
    json_path, markdown_path = write_report(report, tmp_path / "runs")
    published = json_path.read_text(encoding="utf-8") + markdown_path.read_text(encoding="utf-8")
    assert "Speedmaster" not in published
    assert "1250" not in published
    assert "Données synthétiques de test" in to_markdown(report)


def test_a_real_run_without_listings_states_that_no_price_was_acquired(harness: Harness) -> None:
    report = harness.run(only=("fx:ecb",)).model_copy(update={"data_origin": DataOrigin.REAL})
    assert "Aucun prix réel n'a été acquis" in to_markdown(report)


def test_fixtures_must_declare_themselves_synthetic(fixture_dir: Path) -> None:
    assert load_manifest(fixture_dir).clock == datetime(2026, 1, 15, 5, 15, tzinfo=UTC)
    manifest = fixture_dir / "manifest.json"
    manifest.write_text(manifest.read_text(encoding="utf-8").replace("true", "false"), encoding="utf-8")
    with pytest.raises(FixtureError):
        load_manifest(fixture_dir)


def test_command_line(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr("cadran.commands.SYNTHETIC_OUTPUT", tmp_path / "synthetic")
    monkeypatch.setenv("CADRAN_DATABASE_URL", f"sqlite:///{(tmp_path / 'real.db').as_posix()}")
    summary = tmp_path / "summary.md"
    assert main(["run", "--fixtures", "--summary", str(summary)]) == 0
    assert "aucun prix de ce rapport n'est réel" in capsys.readouterr().out
    assert summary.read_text(encoding="utf-8").startswith("# Rapport d'exécution CADRAN")
    assert not (tmp_path / "real.db").exists()

    assert main(["run", "--fixtures", "--retry-failed"]) == 0
    assert main(["sources"]) == 0
    assert main(["catalog"]) == 0
    assert main(["freshness"]) == 3  # the real database is empty
    assert main(["forget", "ebay", "unknown"]) == 1
    assert main(["run", "--only", "nothing"]) == 1
    assert "unknown steps" in capsys.readouterr().err


def test_an_invalid_configuration_does_not_reveal_values(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("CADRAN_HTTP_TIMEOUT_S", "private-value")
    assert main(["sources"]) == 1
    error = capsys.readouterr().err
    assert "http_timeout_s" in error
    assert "private-value" not in error


def test_unchanged_metadata_leaves_the_tracked_file_alone(harness: Harness) -> None:
    path = harness.settings.enrichment_dir / "wikidata.json"
    assert step(harness.run(only=("enrich:wikidata",)), "enrich:wikidata").metrics["changed"] is True
    first = path.read_text(encoding="utf-8")

    harness.now += timedelta(days=1)
    assert step(harness.run(only=("enrich:wikidata",)), "enrich:wikidata").metrics["changed"] is False
    assert path.read_text(encoding="utf-8") == first

    path.write_text(json.dumps({**json.loads(first), "brands": []}), encoding="utf-8")
    assert step(harness.run(only=("enrich:wikidata",)), "enrich:wikidata").metrics["changed"] is True
    assert json.loads(path.read_text(encoding="utf-8"))["brands"] == json.loads(first)["brands"] != []

    path.write_text("[", encoding="utf-8")
    assert step(harness.run(only=("enrich:wikidata",)), "enrich:wikidata").metrics["changed"] is True
