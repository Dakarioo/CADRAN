"""What CADRAN remembers of a listing, and what it refuses to deduce."""

from collections.abc import Iterator
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cadran.catalog.models import Catalog
from cadran.contracts.models import SourceContract
from cadran.contracts.registry import ContractRegistry
from cadran.matching.matcher import CatalogMatcher
from cadran.models import ListingState, PriceType, RawListing
from cadran.normalization.fx import RateTable
from cadran.pipelines.transform import normalize
from cadran.storage import repository
from cadran.storage.database import open_database
from cadran.storage.schema import (
    ListingEventRow,
    ListingObservationRow,
    ListingRow,
    PipelineRunRow,
    PriceStatisticRow,
    SourceContractRow,
)
from tests.conftest import NOW

SOURCE = "partner-synthetic"
DAY = timedelta(days=1)


class History:
    def __init__(self, session: Session, matcher: CatalogMatcher) -> None:
        self.session = session
        self._matcher = matcher

    def collect(
        self, at: datetime, prices: dict[str, str | None], *, complete: bool = True, **options: object
    ) -> repository.StoredBatch:
        fields = {name: options.pop(name) for name in ("price_type", "status_hint") if name in options}
        listings = [
            normalize(
                RawListing(external_id=name, title="Montre Rolex 124060", price_text=price, **fields),
                self._matcher,
                RateTable([], max_age_days=5),
                at.date(),
            )
            for name, price in prices.items()
        ]
        source = repository.source_row(self.session, SOURCE)
        return repository.save_batch(self.session, source, 1, listings, at, complete=complete, **options)

    def row(self, name: str) -> ListingRow:
        return self.session.scalars(select(ListingRow).where(ListingRow.external_id == name)).one()

    def events(self, name: str) -> list[tuple[str, int, Decimal | None, Decimal | None]]:
        """Type, day counted from NOW, former and new price."""
        rows = self.session.scalars(
            select(ListingEventRow)
            .where(ListingEventRow.listing_id == self.row(name).id)
            .order_by(ListingEventRow.occurred_at, ListingEventRow.id)
        )
        return [(row.event_type, (row.occurred_at - NOW).days, row.old_price, row.new_price) for row in rows]


@pytest.fixture
def history(
    catalog: Catalog, contracts: ContractRegistry, matcher: CatalogMatcher, tmp_path: Path
) -> Iterator[History]:
    engine = open_database(f"sqlite:///{(tmp_path / 'history.db').as_posix()}")
    with Session(engine) as session:
        repository.sync_sources(session, contracts.values(), NOW)
        repository.sync_catalog(session, catalog.watches)
        session.add(
            PipelineRunRow(run_uid="r", data_origin="synthetic", mode="local", status="running", started_at=NOW)
        )
        session.commit()
        yield History(session, matcher)
    engine.dispose()


def test_a_price_change_is_recorded_once(history: History) -> None:
    history.collect(NOW, {"A": "100 EUR"})
    history.collect(NOW + DAY, {"A": "90 EUR"})
    history.collect(NOW + DAY + timedelta(hours=3), {"A": "80 EUR"})  # same day, second run: it replaces the first
    history.collect(NOW + 2 * DAY, {"A": "80 EUR"})
    assert history.events("A") == [
        ("first_seen", 0, None, None),
        ("price_changed", 1, Decimal("100.00"), Decimal("80.00")),
    ]


def test_a_corrected_run_erases_a_wrong_change(history: History) -> None:
    history.collect(NOW, {"A": "100 EUR"})
    history.collect(NOW + DAY, {"A": "1 EUR"})
    history.collect(NOW + DAY, {"A": "100 EUR"})
    assert [event[0] for event in history.events("A")] == ["first_seen"]


def test_prices_that_cannot_be_compared_give_no_change(history: History) -> None:
    history.collect(NOW, {"A": "100 EUR", "B": "100 EUR", "C": "100 EUR"})
    history.collect(NOW + DAY, {"A": "100 CHF", "C": None})
    history.collect(NOW + DAY, {"B": "150 EUR"}, complete=False, price_type=PriceType.RETAIL_LIST)
    for name in "ABC":
        assert "price_changed" not in [event[0] for event in history.events(name)]


def test_a_disappearance_is_not_a_sale(history: History) -> None:
    history.collect(NOW, {"A": "100 EUR", "B": "200 EUR"})
    batch = history.collect(NOW + DAY, {"A": "100 EUR"})
    assert (batch.expected, batch.events) == (2, {"disappeared": 1})
    assert history.row("B").state == ListingState.MISSING.value
    assert history.row("B").last_seen_at == NOW
    history.collect(NOW + 2 * DAY, {"A": "100 EUR", "B": "200 EUR"})
    assert history.row("B").state == ListingState.ACTIVE.value
    assert [event[0] for event in history.events("B")] == ["first_seen", "disappeared", "reappeared"]
    sold = select(func.count()).select_from(ListingEventRow).where(ListingEventRow.event_type == "sale_confirmed")
    assert history.session.scalar(sold) == 0


def test_an_incomplete_collection_proves_no_disappearance(history: History) -> None:
    history.collect(NOW, {"A": "100 EUR", "B": "200 EUR"})
    assert history.collect(NOW + DAY, {"A": "100 EUR"}, complete=False).events == {}
    assert history.collect(NOW + DAY, {"A": "100 EUR"}, unreadable={"B"}).events == {}
    assert history.row("B").state == ListingState.ACTIVE.value


def test_a_collapse_of_the_volume_proves_no_disappearance(history: History) -> None:
    history.collect(NOW, {str(number): "100 EUR" for number in range(10)})
    batch = history.collect(NOW + DAY, {"0": "100 EUR"}, min_batch_ratio=0.5)
    assert (batch.shrunk, batch.events) == (True, {})
    assert history.collect(NOW + DAY, {}, min_batch_ratio=0.5).shrunk
    batch = history.collect(NOW + 2 * DAY, {str(number): "100 EUR" for number in range(5)}, min_batch_ratio=0.5)
    assert (batch.shrunk, batch.events) == (False, {"disappeared": 5})


def test_a_sale_or_a_withdrawal_must_be_stated_by_the_source(history: History) -> None:
    history.collect(NOW, {"A": "100 EUR", "B": "100 EUR"})
    history.collect(NOW + DAY, {"A": "100 EUR"}, complete=False, status_hint=ListingState.REMOVED)
    history.collect(NOW + DAY, {"B": "90 EUR"}, complete=False, price_type=PriceType.SOLD)
    assert (history.row("A").state, history.row("B").state) == ("removed", "sold")
    assert history.events("A")[-1][0] == "removed"
    # An asking price followed by a sale price is not a price change: they do not mean the same thing.
    assert [event[0] for event in history.events("B")] == ["first_seen", "sale_confirmed"]


def test_an_earlier_edition_completes_the_history(history: History) -> None:
    history.collect(NOW, {"A": "100 EUR", "B": "100 EUR"})
    history.collect(NOW + 4 * DAY, {"A": "120 EUR", "B": "100 EUR"})
    history.collect(NOW - 9 * DAY, {"A": "90 EUR", "GONE": "50 EUR"})
    history.collect(NOW + 2 * DAY, {"A": "110 EUR"})
    assert history.events("A") == [
        ("first_seen", -9, None, None),
        ("price_changed", 0, Decimal("90.00"), Decimal("100.00")),
        ("price_changed", 2, Decimal("100.00"), Decimal("110.00")),
        ("price_changed", 4, Decimal("110.00"), Decimal("120.00")),
    ]
    assert (history.row("A").first_seen_at, history.row("A").last_seen_at) == (NOW - 9 * DAY, NOW + 4 * DAY)
    # Known only from the past: CADRAN never looked for it since, so it says nothing about it.
    assert history.row("GONE").state == ListingState.UNKNOWN.value
    assert history.row("B").state == ListingState.ACTIVE.value


def test_retention_also_covers_events_and_statistics(history: History, contracts: ContractRegistry) -> None:
    history.collect(NOW - 400 * DAY, {"A": "100 EUR"})
    history.collect(NOW - 390 * DAY, {"A": "90 EUR"})
    history.collect(NOW, {"A": "80 EUR"})
    source = repository.source_row(history.session, SOURCE)
    for age in (400, 1):
        history.session.add(statistic(source.id, NOW - age * DAY))
    assert repository.apply_retention(history.session, contracts, NOW) == {SOURCE: 2}
    assert [event[0] for event in history.events("A")] == ["price_changed"]
    assert len(history.session.scalars(select(PriceStatisticRow)).all()) == 1


def statistic(source_id: int, at: datetime) -> PriceStatisticRow:
    return PriceStatisticRow(
        source_id=source_id,
        as_of=at.date(),
        computed_at=at,
        method_version="1",
        price_type="asking",
        scope_type="all",
        scope_key="*",
        status="insufficient_data",
        listings=1,
        references=1,
        observations=1,
        window_days=45,
        change_7d_listings=0,
        change_30d_listings=0,
    )


def withdrawn(contract: SourceContract) -> SourceContract:
    return SourceContract.model_validate(
        contract.model_dump() | {"permission_status": "denied", "storage_allowed": "denied"}
    )


def test_a_withdrawn_permission_erases_everything_and_keeps_its_trace(
    history: History, contracts: ContractRegistry
) -> None:
    history.collect(NOW, {"A": "100 EUR", "B": "100 EUR"})
    changed = contracts.including(withdrawn(contracts[SOURCE]))
    repository.sync_sources(history.session, changed.values(), NOW + DAY)
    assert repository.apply_retention(history.session, changed, NOW + DAY) == {SOURCE: 2}
    for table in (ListingRow, ListingObservationRow, ListingEventRow):
        assert history.session.scalar(select(func.count()).select_from(table)) == 0
    versions = history.session.scalars(
        select(SourceContractRow)
        .where(SourceContractRow.source_id == repository.source_row(history.session, SOURCE).id)
        .order_by(SourceContractRow.id)
    ).all()
    assert [(row.permission_status, row.effective_to) for row in versions] == [("granted", NOW + DAY), ("denied", None)]


def test_a_source_can_be_purged(history: History) -> None:
    history.collect(NOW, {"A": "100 EUR"})
    history.session.add(statistic(repository.source_row(history.session, SOURCE).id, NOW))
    assert repository.purge_source(history.session, SOURCE) == 1
    assert repository.purge_source(history.session, "unknown") == 0
    assert history.session.scalar(select(func.count()).select_from(PriceStatisticRow)) == 0
