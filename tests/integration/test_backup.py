import json
import os
import shutil
import sqlite3
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from cadran.cli import main
from cadran.config.settings import Settings
from cadran.contracts.registry import ContractRegistry
from cadran.storage import backup, encryption
from cadran.storage.backup import BackupError, BackupManifest
from cadran.storage.database import current_revision, head_revision, migrate, open_database
from cadran.storage.repository import delete_listing, purge_source
from cadran.storage.schema import ListingRow, PublishedMedianRow, SourceRow
from cadran.utils.clock import utc_now
from tests.conftest import NOW
from tests.integration.conftest import Harness

PARTNER = "partner-synthetic"


class Vault:
    """A filled database, a directory for its backups, and an empty database to restore into."""

    def __init__(self, harness: Harness, contracts: ContractRegistry, directory: Path, target: str) -> None:
        self.harness = harness
        self.url = harness.settings.database_url
        self.contracts = contracts
        self.directory = directory
        self.target = target
        self.journal = directory / backup.JOURNAL
        self.pg_bin = Path(value) if (value := os.environ.get("TEST_PG_BIN_DIR")) else None

    def create(self, after: timedelta = timedelta(0), keep_days: int = 30) -> tuple[Path, BackupManifest]:
        manifest = backup.create_backup(
            self.url, self.directory, self.contracts, NOW + after, keep_days=keep_days, pg_bin=self.pg_bin
        )
        return self.directory / manifest.file, manifest

    def verify(self, path: Path) -> BackupManifest:
        return backup.verify_backup(path, pg_bin=self.pg_bin)

    def restore(self, path: Path, after: timedelta = timedelta(0)) -> backup.RestoreReport:
        return backup.restore_backup(
            path, self.target, self.contracts, NOW + after, journal=self.journal, pg_bin=self.pg_bin
        )

    def restored(self) -> dict[str, int]:
        engine = open_database(self.target)
        with Session(engine) as session:
            rows = session.execute(
                select(SourceRow.code, func.count(ListingRow.id))
                .join(ListingRow, ListingRow.source_id == SourceRow.id)
                .group_by(SourceRow.code)
            ).all()
            medians = session.execute(
                select(SourceRow.code, func.count(PublishedMedianRow.id))
                .join(PublishedMedianRow, PublishedMedianRow.source_id == SourceRow.id)
                .group_by(SourceRow.code)
            ).all()
        engine.dispose()
        return {code: count for code, count in (*rows, *medians)}


@pytest.fixture(params=["sqlite", pytest.param("postgresql", marks=pytest.mark.postgres)])
def vault(
    request: pytest.FixtureRequest,
    settings: Settings,
    fixture_dir: Path,
    contracts: ContractRegistry,
    tmp_path: Path,
) -> Iterator[Vault]:
    target = f"sqlite:///{(tmp_path / 'restored.db').as_posix()}"
    if request.param == "postgresql":
        url = os.environ["TEST_POSTGRES_URL"]
        migrate(url, "base")
        settings = settings.model_copy(update={"database_url": url})
        target = make_url(url).set(database="cadran_restored").render_as_string(hide_password=False)
        _recreate(url, "cadran_restored")
    harness = Harness(settings, fixture_dir)
    harness.run()
    yield Vault(harness, contracts, tmp_path / "backups", target)
    harness.engine.dispose()
    if request.param == "postgresql":
        migrate(settings.database_url, "base")


def _recreate(url: str, name: str) -> None:
    engine = create_engine(url, isolation_level="AUTOCOMMIT")
    with engine.connect() as connection:
        connection.execute(text(f"DROP DATABASE IF EXISTS {name}"))
        connection.execute(text(f"CREATE DATABASE {name}"))
    engine.dispose()


def test_a_backup_can_be_verified_and_restored(vault: Vault) -> None:
    path, manifest = vault.create()
    assert manifest.rows["listings"] == 32
    assert manifest.sources == {
        "ebay": 15,
        "galerie_des_montres": 3,
        "mostexpensivewatches": 3,
        "mywatchprices": 7,
        "timepiecehunter": 24,
        PARTNER: 4,
    }
    assert vault.verify(path) == manifest
    report = vault.restore(path)
    assert report.rows == manifest.rows
    assert (report.replayed_deletions, report.expired_observations) == (0, 0)
    assert vault.restored() == manifest.sources


def test_a_backup_never_outlives_the_shortest_retention(vault: Vault) -> None:
    path, manifest = vault.create()
    # eBay observations may be kept one day: so may a backup that holds them.
    assert manifest.expires_on == (NOW + timedelta(days=1)).date()
    with pytest.raises(BackupError, match="expired"):
        vault.restore(path, after=timedelta(days=2))


def test_a_restoration_applies_the_deletions_decided_since(vault: Vault) -> None:
    path, _ = vault.create()
    with Session(vault.harness.engine) as session:
        assert delete_listing(session, PARTNER, "P-1")
        backup.record_deletion(vault.journal, PARTNER, "P-1", NOW + timedelta(minutes=1))
        assert purge_source(session, "ebay") == 15
        backup.record_deletion(vault.journal, "ebay", None, NOW + timedelta(minutes=2))
        session.commit()
    assert "P-1" not in vault.journal.read_text(encoding="utf-8")  # only a hash is kept
    assert vault.restore(path, after=timedelta(hours=1)).replayed_deletions == 16
    assert vault.restored() == {
        "galerie_des_montres": 3,
        "mostexpensivewatches": 3,
        "mywatchprices": 7,
        PARTNER: 3,
        "timepiecehunter": 24,
    }


def test_a_deletion_older_than_the_backup_is_not_applied(vault: Vault) -> None:
    backup.record_deletion(vault.journal, PARTNER, None, NOW - timedelta(days=1))
    path, _ = vault.create()
    assert vault.restore(path).replayed_deletions == 0


def test_an_altered_backup_is_refused(vault: Vault) -> None:
    path, _ = vault.create()
    content = bytearray(path.read_bytes())
    content[len(content) // 2] ^= 0xFF
    path.write_bytes(content)
    with pytest.raises(BackupError, match="checksum"):
        vault.restore(path)
    path.unlink()
    with pytest.raises(BackupError, match="missing file"):
        vault.verify(path)
    with pytest.raises(BackupError, match="manifest"):
        vault.verify(path.with_name("unknown.sqlite"))


def test_an_existing_database_is_never_overwritten(vault: Vault) -> None:
    path, _ = vault.create()
    vault.restore(path)
    with pytest.raises(BackupError, match="not empty"):
        vault.restore(path)


def test_only_expired_backups_are_deleted(vault: Vault) -> None:
    path, manifest = vault.create()
    assert backup.prune_backups(vault.directory, manifest.expires_on) == []
    assert backup.prune_backups(vault.directory, manifest.expires_on + timedelta(days=1)) == [path.name]
    assert list(vault.directory.iterdir()) == []


def test_a_backup_holding_erased_data_goes_once_replaced(vault: Vault) -> None:
    first, _ = vault.create()
    with Session(vault.harness.engine) as session:
        purge_source(session, "ebay")
        session.commit()
    backup.record_deletion(vault.journal, "ebay", None, NOW + timedelta(minutes=1))
    assert backup.prune_backups(vault.directory, NOW.date()) == []  # still the only backup
    second, manifest = vault.create(after=timedelta(minutes=2))
    assert "ebay" not in manifest.sources
    assert manifest.expires_on == (NOW + timedelta(days=30)).date()
    assert backup.prune_backups(vault.directory, NOW.date()) == [first.name]
    assert second.exists()


# --- Independent of the database engine


@pytest.fixture
def sqlite_vault(harness: Harness, contracts: ContractRegistry, tmp_path: Path) -> Vault:
    harness.run()
    return Vault(harness, contracts, tmp_path / "backups", f"sqlite:///{(tmp_path / 'restored.db').as_posix()}")


def test_an_unreadable_journal_stops_the_restoration(sqlite_vault: Vault) -> None:
    path, _ = sqlite_vault.create()
    sqlite_vault.journal.write_text("not json\n", encoding="utf-8")
    with pytest.raises(BackupError, match="journal"):
        sqlite_vault.restore(path)


def test_the_content_is_checked_and_not_only_the_checksum(sqlite_vault: Vault) -> None:
    path, manifest = sqlite_vault.create()
    connection = sqlite3.connect(path)
    connection.execute("DELETE FROM listing_events")
    connection.commit()
    connection.close()
    forged = json.loads(manifest.model_dump_json()) | {"sha256": backup._checksum(path)}
    path.with_name(path.name + backup.MANIFEST_SUFFIX).write_text(json.dumps(forged), encoding="utf-8")
    with pytest.raises(BackupError, match="row counts"):
        sqlite_vault.verify(path)


def test_an_empty_database_and_a_foreign_backup_are_refused(
    sqlite_vault: Vault, contracts: ContractRegistry, tmp_path: Path
) -> None:
    with pytest.raises(BackupError, match="empty"):
        backup.create_backup("sqlite:///missing.db", tmp_path / "b", contracts, NOW, keep_days=1)
    path, _ = sqlite_vault.create()
    sqlite_vault.target = "postgresql+psycopg://localhost/none"
    with pytest.raises(BackupError, match="cannot be restored into postgresql"):
        sqlite_vault.restore(path)


def test_a_missing_client_tool_is_explained(tmp_path: Path) -> None:
    with pytest.raises(BackupError, match="CADRAN_PG_BIN_DIR"):
        backup._run(tmp_path, "pg_dump", environment={})


def test_the_password_never_reaches_the_command_line(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    def recorded(command: list[str], **options: object):
        calls.append((command, options["env"]))
        raise OSError("stop here")

    monkeypatch.setattr(backup.subprocess, "run", recorded)
    monkeypatch.setattr(shutil, "which", lambda *_, **__: "pg_dump")
    environment = backup._libpq_environment("postgresql+psycopg://user:s%40cret@db.invalid:6543/cadran?sslmode=require")
    with pytest.raises(OSError, match="stop"):
        backup._run(None, "pg_dump", "--format=custom", environment=environment)
    command, received = calls[0]
    assert "s@cret" not in " ".join(command)
    assert (received["PGPASSWORD"], received["PGHOST"], received["PGPORT"]) == ("s@cret", "db.invalid", "6543")
    assert (received["PGDATABASE"], received["PGSSLMODE"]) == ("cadran", "require")


# --- Encryption and scheduled command


def test_an_encrypted_backup_needs_its_passphrase(vault: Vault, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(encryption, "_COST", {"n": 2**4, "r": 8, "p": 1})
    secret = "a synthetic passphrase"
    manifest = backup.create_backup(
        vault.url, vault.directory, vault.contracts, NOW, keep_days=30, pg_bin=vault.pg_bin, passphrase=secret
    )
    path = vault.directory / manifest.file
    assert (manifest.is_encrypted, path.suffix) == (True, ".enc")
    assert b"Montre" not in path.read_bytes()
    assert [item.name for item in vault.directory.iterdir() if "partial" in item.name] == []
    with pytest.raises(BackupError, match="is encrypted"):
        vault.verify(path)
    with pytest.raises(BackupError, match="wrong passphrase"):
        backup.verify_backup(path, pg_bin=vault.pg_bin, passphrase=secret + "x")
    report = backup.restore_backup(
        path, vault.target, vault.contracts, NOW, journal=vault.journal, pg_bin=vault.pg_bin, passphrase=secret
    )
    assert report.rows == manifest.rows
    assert vault.restored() == manifest.sources


def test_the_scheduled_command_proves_the_restoration_and_rotates(
    harness: Harness, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    harness.run()
    monkeypatch.setattr(encryption, "_COST", {"n": 2**4, "r": 8, "p": 1})
    old = backup.create_backup(
        harness.settings.database_url, tmp_path / "vault", ContractRegistry({}), NOW - timedelta(days=60), keep_days=30
    )
    monkeypatch.setenv("CADRAN_DATABASE_URL", harness.settings.database_url)
    monkeypatch.setenv("CADRAN_CONTRACTS_DIR", str(harness.settings.contracts_dir))
    monkeypatch.setenv("CADRAN_BACKUPS_DIR", str(tmp_path / "vault"))
    monkeypatch.setenv("CADRAN_BACKUP_PASSPHRASE", "a synthetic passphrase")
    assert main(["backup", "run"]) == 0
    output = capsys.readouterr().out
    assert "chiffrée, vérifiée" in output
    assert "Restauration essayée" in output
    assert old.file in output
    assert [path.suffix for path in (tmp_path / "vault").glob("cadran-*") if "manifest" not in path.name] == [".enc"]


def test_a_failed_backup_deletes_nothing(harness: Harness, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    harness.run()
    vault = tmp_path / "vault"
    expired = backup.create_backup(
        harness.settings.database_url, vault, ContractRegistry({}), NOW - timedelta(days=60), keep_days=30
    )
    monkeypatch.setenv("CADRAN_DATABASE_URL", harness.settings.database_url)
    monkeypatch.setenv("CADRAN_CONTRACTS_DIR", str(harness.settings.contracts_dir))
    monkeypatch.setenv("CADRAN_BACKUPS_DIR", str(vault))
    monkeypatch.setattr(backup, "verify_backup", _refuse)
    assert main(["backup", "run"]) == 1
    assert (vault / expired.file).exists()


def test_the_scheduled_command_keeps_a_second_copy_on_another_disk(
    harness: Harness, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    harness.run()
    vault, second = tmp_path / "vault", tmp_path / "second"
    expired = backup.create_backup(
        harness.settings.database_url, vault, ContractRegistry({}), NOW - timedelta(days=60), keep_days=30
    )
    backup.record_deletion(vault / backup.JOURNAL, "ebay", "1", NOW)
    monkeypatch.setenv("CADRAN_DATABASE_URL", harness.settings.database_url)
    monkeypatch.setenv("CADRAN_CONTRACTS_DIR", str(harness.settings.contracts_dir))
    monkeypatch.setenv("CADRAN_BACKUPS_DIR", str(vault))
    monkeypatch.setenv("CADRAN_BACKUP_COPY_DIR", str(second))
    # The disk is not plugged in: the command says so and deletes nothing.
    assert main(["backup", "run"]) == 1
    assert "second backup folder" in capsys.readouterr().err
    assert (vault / expired.file).exists()
    assert not second.exists()
    second.mkdir()
    later = utc_now() + timedelta(minutes=1)
    monkeypatch.setattr("cadran.commands.utc_now", lambda: later)
    assert main(["backup", "run"]) == 0
    assert "Seconde copie relue" in capsys.readouterr().out
    (copy,) = second.glob("*.sqlite")
    assert backup.verify_backup(copy).rows == backup.verify_backup(vault / copy.name).rows
    assert (second / backup.JOURNAL).read_bytes() == (vault / backup.JOURNAL).read_bytes()
    assert not list(second.glob("*.part"))


def _refuse(*_arguments: object, **_options: object) -> None:
    raise backup.BackupError("unreadable copy")


def test_a_database_of_the_previous_revision_is_backed_up_before_its_migration(vault: Vault) -> None:
    """The procedure is « back up, then migrate »: the tables of the next revision do not exist yet."""
    vault.harness.engine.dispose()
    migrate(vault.url, "0003")
    path, manifest = vault.create()
    assert (manifest.revision, "published_medians" in manifest.rows) == ("0003", False)
    assert manifest.sources["mywatchprices"] == 7
    assert "timepiecehunter" not in manifest.sources
    assert vault.verify(path) == manifest
    report = vault.restore(path)
    assert report.rows["listings"] == manifest.rows["listings"]
    assert current_revision(vault.target) == head_revision()
