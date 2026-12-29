"""Moving a SQLite history: nothing lost, nothing forbidden, nothing written twice."""

import hashlib
import os
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import delete, select, text, update
from sqlalchemy.orm import Session

from cadran.config.settings import Settings
from cadran.contracts.models import SourceContract
from cadran.contracts.registry import ContractRegistry
from cadran.storage import backup, transfer
from cadran.storage.database import (
    DatabaseAddressError,
    MixedOriginError,
    connection_url,
    is_remote,
    migrate,
    open_database,
)
from cadran.storage.inspection import inspect_database
from cadran.storage.schema import ListingObservationRow, ListingRow, PipelineRunRow, RunLockRow
from cadran.storage.transfer import TransferError, TransferReport, to_markdown
from tests.conftest import NOW
from tests.integration.conftest import Harness

LATER = NOW + timedelta(hours=1)


class Move:
    def __init__(self, harness: Harness, contracts: ContractRegistry, target: str, directory: Path) -> None:
        self.harness = harness
        self.contracts = contracts
        self.target = target
        self.directory = directory
        self.now = LATER

    @property
    def source_file(self) -> Path:
        return Path(self.harness.engine.url.database or "")

    def __call__(self, contracts: ContractRegistry | None = None, batch: int = 7) -> TransferReport:
        self.now += timedelta(seconds=1)  # one backup per second at most
        return transfer.transfer(
            self.harness.settings.database_url,
            self.target,
            contracts or self.contracts,
            lambda: self.now,
            backups_dir=self.directory,
            journal=self.directory / backup.JOURNAL,
            keep_days=30,
            batch=batch,
        )


@pytest.fixture(params=["sqlite", pytest.param("postgresql", marks=pytest.mark.postgres)])
def move(
    request: pytest.FixtureRequest, harness: Harness, contracts: ContractRegistry, tmp_path: Path
) -> Iterator[Move]:
    """Offline, the target is another SQLite file: every step runs except what only PostgreSQL has."""
    target = f"sqlite:///{(tmp_path / 'target.db').as_posix()}"
    if request.param == "postgresql":
        target = os.environ["TEST_POSTGRES_URL"]
        migrate(target, "base")
    harness.run()
    yield Move(harness, contracts, target, tmp_path / "backups")
    if request.param == "postgresql":
        migrate(target, "base")


def changes(report: TransferReport) -> tuple[int, int, int]:
    return (
        sum(table.inserted for table in report.tables),
        sum(table.updated for table in report.tables),
        sum(table.deleted for table in report.tables),
    )


def test_a_complete_history_is_moved_and_the_source_left_alone(move: Move) -> None:
    before = hashlib.sha256(move.source_file.read_bytes()).hexdigest()
    report = move()
    assert report.is_complete
    assert report.excluded_sources == {}
    assert {table.table: table.target_rows for table in report.tables}["listing_observations"] == 32
    assert hashlib.sha256(move.source_file.read_bytes()).hexdigest() == before == report.source_sha256
    assert (move.directory / report.backup).exists()
    totals = {(total.source_id, total.price_type): total for total in report.totals}
    assert float(totals["mywatchprices", "retail_list"].price_eur) == 1799.9
    assert "complet et vérifié" in to_markdown(report)
    # Identifiers are preserved, and the next one does not collide.
    engine = open_database(move.target)
    with Session(engine) as session, Session(move.harness.engine) as original:
        assert session.scalars(select(ListingRow.id).order_by(ListingRow.id)).all() == (
            original.scalars(select(ListingRow.id).order_by(ListingRow.id)).all()
        )
        run = PipelineRunRow(run_uid="next", data_origin="synthetic", mode="local", status="success", started_at=LATER)
        session.add(run)
        session.flush()
        assert run.id == 2
    engine.dispose()


def test_running_it_again_changes_nothing(move: Move) -> None:
    move()
    again = move()
    assert again.is_complete
    assert changes(again) == (0, 0, 0)


def test_an_interrupted_transfer_is_resumed(move: Move, monkeypatch: pytest.MonkeyPatch) -> None:
    batches = transfer._batches
    monkeypatch.setattr(transfer, "_batches", lambda *arguments: _cut(batches(*arguments), arguments[1].name))
    with pytest.raises(ConnectionError):
        move()
    monkeypatch.undo()
    report = move()
    assert report.is_complete
    inserted = {table.table: table.inserted for table in report.tables}
    # What had been committed is kept: only the rest is sent.
    assert (inserted["watches"], inserted["listings"]) == (0, 32 - 7)


def _cut(batches: Iterator[list[dict[str, object]]], table: str) -> Iterator[list[dict[str, object]]]:
    for rank, rows in enumerate(batches):
        if table == "listings" and rank == 1:
            raise ConnectionError("network lost")
        yield rows


def test_what_changed_in_the_source_is_brought_up_to_date(move: Move) -> None:
    move()
    with Session(move.harness.engine) as session:
        session.execute(update(ListingRow).values(raw_title="Autre titre").where(ListingRow.id == 1))
        removed = session.scalars(select(ListingRow.id).order_by(ListingRow.id.desc())).first()
        session.execute(delete(ListingRow).where(ListingRow.id == removed))
        session.commit()
    report = move()
    assert report.is_complete
    by_table = {table.table: table for table in report.tables}
    assert (by_table["listings"].updated, by_table["listings"].deleted) == (1, 1)
    assert by_table["listing_observations"].deleted == 1


def test_data_without_rights_never_reaches_the_target(move: Move) -> None:
    ended = SourceContract.model_validate(
        move.contracts["partner-synthetic"].model_dump() | {"expires_at": NOW.date() - timedelta(days=1)}
    )
    report = move(move.contracts.including(ended))
    assert report.is_complete
    assert (report.excluded_listings, list(report.excluded_sources)) == (4, ["partner-synthetic"])
    assert "expired" in report.excluded_sources["partner-synthetic"]
    assert "partner-synthetic" not in {total.source_id for total in report.totals}
    with Session(move.harness.engine) as session:  # the source is not the place to erase
        assert session.scalar(select(ListingRow.id).where(ListingRow.external_id == "P-1")) is not None


def test_expired_observations_and_erased_listings_stay_behind(move: Move) -> None:
    backup.record_deletion(move.directory / backup.JOURNAL, "mywatchprices", "Testora:TB-600", NOW + timedelta(days=2))
    move.now = NOW + timedelta(days=1, hours=2)  # eBay observations may be kept one day
    report = move()
    assert report.is_complete
    assert (report.replayed_deletions, report.expired_observations) == (1, 15)


def test_a_target_with_a_life_of_its_own_is_never_overwritten(move: Move) -> None:
    move()
    engine = open_database(move.target)
    with Session(engine) as session:
        session.add(
            PipelineRunRow(run_uid="other", data_origin="synthetic", mode="ci", status="success", started_at=LATER)
        )
        session.commit()
    engine.dispose()
    with pytest.raises(TransferError, match="1 runs of its own"):
        move()


def test_a_value_too_long_for_postgresql_is_found_before_the_copy(move: Move) -> None:
    with Session(move.harness.engine) as session:
        session.execute(update(ListingRow).values(country="x" * 100).where(ListingRow.id == 1))
        session.commit()
    with pytest.raises(TransferError, match=r"listings\.country"):
        move()


def test_a_run_in_progress_stops_the_transfer(move: Move) -> None:
    with Session(move.harness.engine) as session:
        session.add(RunLockRow(name="pipeline", holder="x", acquired_at=NOW, expires_at=NOW + timedelta(days=1)))
        session.commit()
    with pytest.raises(TransferError, match="in progress"):
        move()


def test_refused_requests(harness: Harness, contracts: ContractRegistry, tmp_path: Path) -> None:
    source = harness.settings.database_url
    options = {"backups_dir": tmp_path, "journal": tmp_path / "j", "keep_days": 30}
    for origin, target, message in (
        (source, source, "same database"),
        (f"sqlite:///{(tmp_path / 'absent.db').as_posix()}", source, "does not exist"),
        ("postgresql+psycopg://a@localhost/a", source, "must be a SQLite"),
    ):
        with pytest.raises(TransferError, match=message):
            transfer.transfer(origin, target, contracts, lambda: LATER, **options)  # type: ignore[arg-type]


def test_real_and_synthetic_histories_never_meet(harness: Harness, contracts: ContractRegistry, tmp_path: Path) -> None:
    harness.run()
    target = f"sqlite:///{(tmp_path / 'real.db').as_posix()}"
    engine = open_database(target)
    with Session(engine) as session:
        session.add(PipelineRunRow(run_uid="r", data_origin="real", mode="ci", status="success", started_at=NOW))
        session.commit()
    engine.dispose()
    with pytest.raises(MixedOriginError):
        Move(harness, contracts, target, tmp_path / "b")()


# --- What can be verified on a database


def test_the_state_of_a_database_is_read_in_it(harness: Harness) -> None:
    harness.run()
    harness.now = NOW + timedelta(days=1)
    harness.run()
    found = inspect_database(harness.settings.database_url)
    assert (found.backend, found.is_remote, found.is_encrypted, found.problems) == ("sqlite", False, None, ())
    assert (found.run_days, found.first_observation, found.last_observation) == (
        2,
        NOW.date(),
        (NOW + timedelta(days=1)).date(),
    )
    with harness.engine.connect() as connection:
        connection.execute(text("PRAGMA foreign_keys = OFF"))
        connection.execute(update(ListingObservationRow).values(listing_id=9999).where(ListingObservationRow.id == 1))
        connection.commit()
    broken = inspect_database(harness.settings.database_url)
    assert broken.problems == ("1 références orphelines",)
    outdated = found.model_copy(update={"revision": "0001", "is_remote": True, "is_encrypted": False})
    assert len(outdated.problems) == 2


@pytest.mark.postgres
def test_the_state_of_a_postgresql_database(settings: Settings) -> None:
    url = os.environ["TEST_POSTGRES_URL"]
    migrate(url)
    found = inspect_database(url)
    assert (found.backend, found.revision, found.dangling_references) == ("postgresql", found.expected_revision, 0)
    assert found.is_encrypted is False  # a local test server
    migrate(url, "base")


@pytest.mark.parametrize(
    ("url", "remote", "mode"),
    [
        ("sqlite:///data/cadran.db", False, None),
        ("postgresql+psycopg://u:p@localhost/db", False, None),
        ("postgresql+psycopg://u:p@db.example.invalid/db", True, "require"),
        ("postgresql+psycopg://u:p@db.example.invalid/db?sslmode=disable", True, "require"),
        ("postgresql+psycopg://u:p@db.example.invalid/db?sslmode=verify-full", True, "verify-full"),
        ("postgresql://u:p@ep-name.eu-central-1.aws.neon.tech/db?channel_binding=require", True, "require"),
        ("postgres://u:p@aws-0-eu-central-1.pooler.supabase.com:5432/postgres", True, "require"),
    ],
)
def test_a_remote_server_is_only_reached_through_tls(url: str, remote: bool, mode: str | None) -> None:
    assert is_remote(url) is remote
    assert connection_url(url).query.get("sslmode") == mode
    assert connection_url(url).drivername in ("sqlite", "postgresql+psycopg")


@pytest.mark.parametrize(
    "url",
    [
        "postgresql://u:secret@ep-name-pooler.eu-central-1.aws.neon.tech/db",
        "postgresql://u:secret@aws-0-eu-central-1.pooler.supabase.com:6543/postgres",
    ],
)
def test_a_transaction_pooler_is_refused_without_quoting_the_address(url: str) -> None:
    with pytest.raises(DatabaseAddressError, match="direct address") as refusal:
        connection_url(url)
    assert "secret" not in str(refusal.value)
