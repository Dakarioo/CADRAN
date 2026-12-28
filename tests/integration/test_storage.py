from collections.abc import Iterator
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import create_mock_engine, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from cadran.catalog.models import Catalog
from cadran.contracts.registry import ContractRegistry
from cadran.matching.matcher import CatalogMatcher
from cadran.models import DataOrigin, ExchangeRate, RawListing
from cadran.normalization.fx import RateTable
from cadran.pipelines.transform import normalize
from cadran.storage import repository
from cadran.storage.database import MixedOriginError, ensure_origin, open_database
from cadran.storage.schema import (
    Base,
    ExchangeRateRow,
    ListingObservationRow,
    ListingRow,
    PipelineRunRow,
    SourceContractRow,
    WatchRow,
)
from tests.conftest import NOW

PARTNER = "partner-synthetic"


@pytest.fixture
def session(catalog: Catalog, contracts: ContractRegistry, tmp_path: Path) -> Iterator[Session]:
    engine = open_database(f"sqlite:///{(tmp_path / 'storage.db').as_posix()}")
    with Session(engine) as session:
        repository.sync_sources(session, contracts.values(), NOW)
        repository.sync_catalog(session, catalog.watches)
        session.add(
            PipelineRunRow(run_uid="run", data_origin="synthetic", mode="local", status="running", started_at=NOW)
        )
        session.commit()
        yield session
    engine.dispose()


def store(
    session: Session, matcher: CatalogMatcher, at: datetime, price: str = "1000 EUR", identifier: str = "A"
) -> repository.StoredListing:
    raw = RawListing(external_id=identifier, title="Montre Rolex 124060", price_text=price)
    listing = normalize(raw, matcher, RateTable([], max_age_days=5), at.date())
    source = repository.source_row(session, PARTNER)
    return repository.save_batch(session, source, 1, [listing], at, complete=False).listings[0]


def count(session: Session, table: type[Base]) -> int:
    return session.scalar(select(func.count()).select_from(table)) or 0


def test_a_listing_seen_on_several_days_is_stored_once(session: Session, matcher: CatalogMatcher) -> None:
    first = store(session, matcher, NOW)
    second = store(session, matcher, NOW + timedelta(days=1), "900 EUR")
    assert (first.is_new, second.is_new) == (True, False)
    assert (second.previous_price, second.previous_currency) == (Decimal("1000.00"), "EUR")
    assert (count(session, ListingRow), count(session, ListingObservationRow)) == (1, 2)
    row = session.scalars(select(ListingRow)).one()
    assert (row.first_seen_at, row.last_seen_at) == (NOW, NOW + timedelta(days=1))
    assert row.watch_id == "rolex-124060"


def test_a_second_run_on_the_same_day_updates_the_observation(session: Session, matcher: CatalogMatcher) -> None:
    store(session, matcher, NOW)
    again = store(session, matcher, NOW + timedelta(hours=2), "950 EUR")
    assert not again.new_observation
    assert again.previous_price is None  # not a variation between two days
    observation = session.scalars(select(ListingObservationRow)).one()
    assert observation.price_amount == Decimal("950.00")


def test_rates_are_idempotent_and_corrections_replace_them(session: Session) -> None:
    source = repository.source_row(session, "ecb")
    rate = ExchangeRate(currency="USD", rate_date=NOW.date(), rate=Decimal("1.0695"))
    assert repository.save_rates(session, source, [rate], NOW) == 1
    assert repository.save_rates(session, source, [rate], NOW) == 0
    corrected = rate.model_copy(update={"rate": Decimal("1.0700")})
    assert repository.save_rates(session, source, [corrected], NOW) == 0
    assert [stored.rate for stored in repository.load_rates(session)] == [Decimal("1.070000")]
    assert count(session, ExchangeRateRow) == 1


def test_catalogue_and_sources_can_be_synchronised_again(
    session: Session, catalog: Catalog, contracts: ContractRegistry
) -> None:
    repository.sync_catalog(session, catalog.watches)
    repository.sync_sources(session, contracts.values(), NOW + timedelta(days=1))
    assert count(session, WatchRow) == len(catalog.watches)
    assert count(session, SourceContractRow) == len(contracts)  # nothing changed: no new version
    pilot = session.get(WatchRow, "omega-33210415101002")
    assert pilot is not None
    assert pilot.case_diameter_mm == Decimal("40.85")


def test_retention_follows_each_source(session: Session, matcher: CatalogMatcher, contracts: ContractRegistry) -> None:
    store(session, matcher, NOW - timedelta(days=400), identifier="old")
    store(session, matcher, NOW - timedelta(days=400), identifier="followed")
    store(session, matcher, NOW, identifier="followed")
    session.commit()
    assert repository.apply_retention(session, contracts, NOW) == {PARTNER: 2}
    assert [row.external_id for row in session.scalars(select(ListingRow))] == ["followed"]
    assert count(session, ListingObservationRow) == 1


def test_a_listing_can_be_erased_with_its_history(session: Session, matcher: CatalogMatcher) -> None:
    store(session, matcher, NOW)
    assert repository.delete_listing(session, PARTNER, "A")
    assert not repository.delete_listing(session, PARTNER, "A")
    assert count(session, ListingObservationRow) == 0


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE listing_observations SET price_amount = 0",
        "UPDATE listing_observations SET listing_id = 999",
        "UPDATE listings SET external_id = ''",
        "UPDATE listings SET watch_id = 'unknown'",
        "UPDATE listings SET match_confidence = 2",
        "INSERT INTO listing_observations (listing_id, run_id, observed_on, observed_at, price_type, price_status,"
        " conversion_status) SELECT listing_id, run_id, observed_on, observed_at, price_type, price_status,"
        " conversion_status FROM listing_observations",
    ],
)
def test_the_database_enforces_its_constraints(session: Session, matcher: CatalogMatcher, statement: str) -> None:
    store(session, matcher, NOW)
    with pytest.raises(IntegrityError):
        session.execute(text(statement))


def test_naive_datetimes_are_refused(session: Session) -> None:
    session.add(
        PipelineRunRow(
            run_uid="naive",
            data_origin="real",
            mode="local",
            status="running",
            started_at=NOW.replace(tzinfo=None),
        )
    )
    with pytest.raises(Exception, match="naive datetime"):
        session.flush()


def test_real_and_synthetic_data_cannot_share_a_database(session: Session) -> None:
    ensure_origin(session, DataOrigin.SYNTHETIC)
    with pytest.raises(MixedOriginError):
        ensure_origin(session, DataOrigin.REAL)


def test_the_schema_compiles_for_postgresql() -> None:
    statements: list[str] = []
    engine = create_mock_engine(
        "postgresql+psycopg://",
        lambda sql, *_, **__: statements.append(str(sql.compile(dialect=engine.dialect))),
    )
    Base.metadata.create_all(engine, checkfirst=False)
    ddl = "\n".join(statements)
    assert ddl.count("CREATE TABLE") == len(Base.metadata.tables) == 13
    assert "NUMERIC(14, 2)" in ddl
    assert "TIMESTAMP WITH TIME ZONE" in ddl
