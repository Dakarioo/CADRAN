"""The pipeline asks the contract before the network, and stores only what it allows."""

import json
from argparse import Namespace
from pathlib import Path

import httpx
import pytest
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from cadran.commands import db_share_check
from cadran.contracts.registry import ContractError
from cadran.models import DataOrigin
from cadran.pipelines.daily import DailyPipeline, UnknownStepError
from cadran.pipelines.fixtures import fixture_transport
from cadran.pipelines.results import RunReport, StepResult, StepStatus
from cadran.storage.schema import ListingObservationRow, ListingRow, PriceStatisticRow, SourceRow
from tests.conftest import NOW
from tests.integration.conftest import Harness


def change(harness: Harness, source: str, **terms: object) -> None:
    path = harness.fixtures / "contracts" / f"{source}.json"
    content = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps(content | terms), encoding="utf-8")


def step(report: RunReport, name: str) -> StepResult:
    return next(step for step in report.steps if step.name == name)


@pytest.mark.parametrize("step_name", ["fx:ecb", "enrich:wikidata", "listings:mywatchprices", "listings:ebay"])
def test_without_permission_nothing_is_requested(harness: Harness, step_name: str) -> None:
    change(harness, step_name.partition(":")[2], permission_status="pending", storage_allowed="unknown")
    requests: list[httpx.Request] = []
    report = harness.run(lambda request: requests.append(request), only=(step_name,))
    skipped = step(report, step_name)
    assert (skipped.status, skipped.error_code) == (StepStatus.SKIPPED, "permission_missing")
    assert requests == []


def test_a_source_without_contract_is_closed(harness: Harness) -> None:
    (harness.fixtures / "contracts" / "mywatchprices.json").unlink()
    assert step(harness.run(), "listings:mywatchprices").detail == "mywatchprices: no contract"


def test_an_invalid_contract_stops_the_run(harness: Harness) -> None:
    change(harness, "ebay", storage_allowed="maybe")
    with pytest.raises(ContractError, match="storage_allowed"):
        harness.pipeline()


def test_a_synthetic_contract_never_opens_a_real_source(harness: Harness) -> None:
    pipeline = DailyPipeline(
        harness.settings,
        harness.engine,
        httpx.Client(transport=fixture_transport(harness.fixtures)),
        origin=DataOrigin.REAL,
        clock=lambda: NOW,
        sleep=lambda _: None,
    )
    report = pipeline.run()
    assert {result.status for result in report.steps if ":" in result.name} == {StepStatus.SKIPPED}
    assert report.listings == {}


def test_only_the_allowed_fields_are_stored(harness: Harness) -> None:
    change(harness, "partner-synthetic", allowed_fields=["external_id", "title", "price_text"])
    harness.run(only=("listings:partner_feed",))
    with Session(harness.engine) as session:
        listing, observation = session.execute(
            select(ListingRow, ListingObservationRow).join(ListingObservationRow).where(ListingRow.external_id == "P-1")
        ).one()
        assert (listing.url, listing.country, observation.raw_condition) == (None, None, None)
        assert (listing.raw_title[:6], observation.raw_price) == ("Tissot", "1 234,50 €")


def test_a_price_type_outside_the_contract_is_rejected(harness: Harness) -> None:
    change(harness, "ebay", price_types=["asking"])
    report = harness.run(only=("listings:ebay",))
    # The running auction of the fixture is refused, in addition to the invalid item.
    assert (report.listings["rejected"], report.listings["new_listings"]) == (2, 14)


def test_a_source_closed_later_loses_its_data(harness: Harness) -> None:
    harness.run()
    change(harness, "mywatchprices", permission_status="denied", storage_allowed="denied")
    report = harness.run()
    assert step(report, "retention").metrics["deleted_observations"]["mywatchprices"] == 7
    with Session(harness.engine) as session:
        for table in (ListingRow, PriceStatisticRow):
            rows = session.execute(
                select(table).join(SourceRow, SourceRow.id == table.source_id).where(SourceRow.code == "mywatchprices")
            )
            assert rows.all() == []


def test_the_thirty_day_source_is_read_again_only_on_request(harness: Harness) -> None:
    harness.run()
    name = "listings:galerie_des_montres"
    assert step(harness.run(), name).error_code == "not_due"
    assert step(harness.run(only=(name,)), name).status is StepStatus.SUCCESS


def test_new_matching_rules_make_a_source_due_once(harness: Harness) -> None:
    harness.run()
    name = "listings:galerie_des_montres"
    with Session(harness.engine) as session:
        session.execute(update(ListingRow).values(matcher_version="0"))
        session.commit()
    assert step(harness.run(), name).status is StepStatus.SUCCESS
    assert step(harness.run(), name).error_code == "not_due"


def test_a_backfill_adds_the_published_archive(harness: Harness) -> None:
    harness.run()
    report = harness.pipeline().backfill("mywatchprices")
    assert [result.name for result in report.steps] == ["archive:mywatchprices:2026-01-02", "retention", "analytics"]
    metrics = report.steps[0].metrics
    assert (metrics["new_listings"], metrics["new_observations"]) == (1, 3)
    assert metrics["events"] == {"first_seen": 1, "price_changed": 1}
    again = harness.pipeline().backfill("mywatchprices")
    assert again.steps[0].metrics["new_observations"] == 0
    for source in ("galerie_des_montres", "unknown"):
        with pytest.raises(UnknownStepError, match="no published archive"):
            harness.pipeline().backfill(source)


def test_partner_contracts_and_real_data_stay_out_of_git() -> None:
    from cadran.config.settings import PROJECT_ROOT

    rules = Path(PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert {"data/contracts/partner-*", "data/backups/*", "data/exports/*", "data/inbox/*", "*.db", ".env"} <= set(
        rules
    )


def test_the_database_may_be_shared_only_when_every_source_allows_it(harness: Harness, tmp_path: Path) -> None:
    notice = tmp_path / "SOURCES.md"
    harness.run(sources=("ecb", "mywatchprices", "galerie_des_montres"))
    assert db_share_check(harness.settings, Namespace(notice=notice)) == 0
    text = notice.read_text(encoding="utf-8")
    assert all(license_name in text for license_name in ("CC BY 4.0", "Licence Ouverte 2.0", "Banque centrale"))
    notice.unlink()
    harness.run()
    assert db_share_check(harness.settings, Namespace(notice=notice)) == 1
    assert not notice.exists()
