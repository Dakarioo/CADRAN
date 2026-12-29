"""Medians published by a third party, from their file to the public export."""

import json
from datetime import timedelta

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cadran.catalog.models import Catalog
from cadran.contracts.models import SourceContract
from cadran.contracts.registry import ContractRegistry
from cadran.exports.models import Availability, SecondHandMarket
from cadran.exports.public import build_exports
from cadran.models import DataOrigin
from cadran.pipelines.results import RunStatus, StepStatus
from cadran.storage.repository import apply_retention, purge_source, sources_with_data
from cadran.storage.schema import ListingObservationRow, ListingRow, PublishedMedianRow, SourceRow
from tests.integration.conftest import Harness

STEP = "aggregates:timepiecehunter"
ONLY = ("fx:ecb", STEP)


def market(harness: Harness, contracts: ContractRegistry, catalog: Catalog) -> SecondHandMarket:
    with Session(harness.engine) as session:
        exports = build_exports(session, contracts, catalog, harness.settings, harness.now, origin=DataOrigin.SYNTHETIC)
    found = exports["second_hand_market"]
    assert isinstance(found, SecondHandMarket)
    return found


def altered(contracts: ContractRegistry, **changes: object) -> ContractRegistry:
    return contracts.including(SourceContract.model_validate(contracts["timepiecehunter"].model_dump() | changes))


def medians(harness: Harness) -> int:
    with Session(harness.engine) as session:
        return session.scalar(select(func.count(PublishedMedianRow.id))) or 0


def test_every_edition_is_read_once_and_the_latest_again(harness: Harness) -> None:
    requested: list[str] = []

    def watch(request: httpx.Request) -> None:
        if request.url.host == "huggingface.co":
            requested.append(request.url.path.rsplit("/", 2)[-2])

    first = {step.name: step for step in harness.run(watch, only=ONLY).steps}[STEP]
    assert first.status is StepStatus.SUCCESS
    assert first.metrics["editions"] == ["2025-12", "2026-01"]
    assert (first.metrics["fetched"], first.metrics["new_observations"], first.metrics["rejected"]) == (18, 24, 0)
    assert (first.metrics["references"], first.metrics["catalog_references"]) == (3, 2)
    assert requested == ["tree", "2025-12", "2026-01"]

    requested.clear()
    second = {step.name: step for step in harness.run(watch, only=ONLY).steps}[STEP]
    assert requested == ["tree", "2026-01"]
    assert (second.metrics["new_observations"], second.metrics["unchanged_file"]) == (0, True)
    assert medians(harness) == 24


def test_the_medians_never_enter_the_listings(harness: Harness) -> None:
    harness.run(only=(*ONLY, "analytics"))
    with Session(harness.engine) as session:
        source = select(SourceRow.id).where(SourceRow.code == "timepiecehunter").scalar_subquery()
        assert session.scalar(select(func.count(ListingRow.id)).where(ListingRow.source_id == source)) == 0
        assert session.scalar(select(func.count(ListingObservationRow.id))) == 0
        assert sources_with_data(session) == ("ecb", "timepiecehunter")


def test_the_source_is_read_again_only_when_due(harness: Harness) -> None:
    harness.run()
    harness.now += timedelta(days=1)
    step = {step.name: step for step in harness.run().steps}[STEP]
    assert (step.status, step.error_code) == (StepStatus.SKIPPED, "not_due")
    harness.now += timedelta(days=6)
    assert {step.name: step for step in harness.run().steps}[STEP].status is StepStatus.SUCCESS


def test_a_correction_of_the_publisher_replaces_the_stored_value(harness: Harness) -> None:
    harness.run(only=ONLY)
    path = harness.fixtures / "medians/2026-01/reference_country_prices.csv"
    lines = path.read_text(encoding="utf-8").splitlines()
    kept = [line.replace("11200,10400,7.7", "11300,10400,8.7") for line in lines if not line.startswith("124060")]
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")
    metrics = {step.name: step for step in harness.run(only=ONLY).steps}[STEP].metrics
    assert (metrics["new_observations"], metrics["corrected"], metrics["withdrawn"]) == (0, 1, 4)
    assert medians(harness) == 20


def test_medians_that_all_jump_are_refused(harness: Harness) -> None:
    header = (harness.fixtures / "medians/2026-01/reference_country_prices.csv").read_text("utf-8").splitlines()[0]

    def edition(day: str, amount: int) -> str:
        rows = [f"{100000 + rank},Datejust,DE,Germany,5,2,{amount},{amount},0,{day}" for rank in range(25)]
        return "\n".join([header, *rows]) + "\n"

    for day, amount in (("2025-12-08", 1000), ("2026-01-12", 100000)):  # cents published as dollars
        (harness.fixtures / "medians" / day[:7] / "reference_country_prices.csv").write_text(
            edition(day, amount), encoding="utf-8"
        )
    report = harness.run(only=ONLY)
    step = {step.name: step for step in report.steps}[STEP]
    assert (report.status, step.error_code) == (RunStatus.PARTIAL, "suspicious_batch")
    assert medians(harness) == 0  # the step is cancelled as a whole


def test_the_export_says_what_the_medians_are(harness: Harness, contracts: ContractRegistry, catalog: Catalog) -> None:
    harness.run()
    found = market(harness, contracts, catalog)
    assert (found.status, found.data_as_of) == (Availability.PARTIAL, found.data.editions[-1])
    assert found.price_nature == {"asking": "prix demandé par un vendeur"}
    assert "pas des ventes conclues" in found.warning
    assert [source.source_id for source in found.sources] == ["timepiecehunter"]
    assert found.restrictions[0].startswith("timepiecehunter : Rolex seulement")
    references = {item.reference: item for item in found.data.references}
    assert set(references) == {"126610LN", "124060", "99990"}  # 99991 has left the latest edition
    known, unknown = references["126610LN"], references["99990"]
    assert known.watch_id == next(watch.watch_id for watch in catalog.watches if watch.reference_number == "126610LN")
    assert unknown.watch_id is None
    # No rate is stored for the day of the snapshot, nor for the days before: no amount in euros is made up.
    assert (known.amount, known.currency, known.amount_eur) == (10400, "USD", None)
    assert known.listings_located == 41
    assert [(area.area, area.listings) for area in known.areas] == [("US", 22), ("DE", 12), ("FR", 7)]
    assert known.areas[2].gap_ratio == 0.0769
    assert [point.amount for point in known.history] == [10000, 10400]


def test_a_missing_edition_makes_the_medians_stale(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    harness.run()
    harness.now += timedelta(days=43)  # 46 days after the snapshot
    assert market(harness, contracts, catalog).status is Availability.STALE


def test_a_withdrawn_permission_empties_the_export_without_any_collection(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    harness.run()
    closed = altered(contracts, public_aggregation_allowed="denied")
    found = market(harness, closed, catalog)
    assert (found.status, found.data.references, found.sources) == (Availability.INSUFFICIENT_DATA, (), ())

    refused = altered(contracts, permission_status="denied", storage_allowed="denied")
    with Session(harness.engine) as session:
        assert apply_retention(session, refused, harness.now)["timepiecehunter"] == 24
        session.commit()
    assert medians(harness) == 0


@pytest.mark.parametrize(("days", "left"), [(10, 12), (60, 24)])
def test_a_retention_limit_applies_to_old_editions(
    harness: Harness, contracts: ContractRegistry, days: int, left: int
) -> None:
    path = harness.settings.contracts_dir / "timepiecehunter.json"
    path.write_text(json.dumps(json.loads(path.read_text("utf-8")) | {"retention_days": days}), encoding="utf-8")
    harness.run(only=(*ONLY, "retention"))
    assert medians(harness) == left


def test_purging_the_source_erases_its_medians(harness: Harness) -> None:
    harness.run(only=ONLY)
    with Session(harness.engine) as session:
        assert purge_source(session, "timepiecehunter") == 24
        session.commit()
    assert medians(harness) == 0


def test_dollars_are_converted_at_the_rate_of_the_day_of_the_snapshot(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    rates = harness.fixtures / "eurofxref-hist-90d.xml"
    text = rates.read_text(encoding="utf-8").replace('time="2026-01-13"', 'time="2026-01-09"')
    rates.write_text(text.replace('currency="USD" rate="1.0000"', 'currency="USD" rate="2.0000"'), encoding="utf-8")
    harness.run()
    known = next(item for item in market(harness, contracts, catalog).data.references if item.reference == "126610LN")
    # The snapshot is dated 12 January: the rate of the 9th applies, never the one published on the 14th.
    assert (known.amount_eur, str(known.fx_rate_date)) == (5200, "2026-01-09")
    assert known.history[0].amount_eur is None
