"""Backups of the database: creation, verification, restoration and expiry.

A backup never lets data outlive what its provider allows: it expires with the shortest retention
it contains, and a restoration applies again the deletions and the retention rules decided since.
"""

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import tempfile
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

from pydantic import AwareDatetime, BaseModel, ConfigDict, ValidationError
from sqlalchemy import Connection, Engine, func, inspect, select, text
from sqlalchemy.orm import Session

from cadran.contracts.registry import ContractRegistry
from cadran.storage import encryption
from cadran.storage.database import connection_url, create_database_engine, current_revision, open_database, parse_url
from cadran.storage.repository import apply_retention, delete_listing, purge_source
from cadran.storage.schema import Base, ListingRow, PublishedMedianRow, SourceRow

MANIFEST_SUFFIX = ".manifest.json"
ENCRYPTED_SUFFIX = ".enc"
JOURNAL = "deletions.jsonl"
_LIBPQ_OPTIONS = {"sslmode": "PGSSLMODE", "sslrootcert": "PGSSLROOTCERT", "channel_binding": "PGCHANNELBINDING"}


class BackupError(Exception):
    """The backup is missing, altered or cannot be restored."""


class BackupManifest(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    file: str
    backend: str
    created_at: AwareDatetime
    expires_on: date
    revision: str | None
    size_bytes: int
    sha256: str
    rows: dict[str, int]
    sources: dict[str, int]
    """Listings held for each source: tells which backups a withdrawal concerns."""
    is_encrypted: bool = False


class Deletion(BaseModel):
    """A deletion to apply again on any older backup. Identifiers are hashed, never readable."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source_id: str
    listing: str | None
    """Hash of the external identifier, or ``None`` when everything the source supplied was erased."""
    deleted_at: AwareDatetime


class RestoreReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    rows: dict[str, int]
    replayed_deletions: int
    expired_observations: int


def create_backup(
    url: str,
    directory: Path,
    contracts: ContractRegistry,
    now: datetime,
    *,
    keep_days: int,
    pg_bin: Path | None = None,
    passphrase: str | None = None,
) -> BackupManifest:
    revision = current_revision(url)
    if revision is None:
        raise BackupError("the database is empty: nothing to back up")
    directory.mkdir(parents=True, exist_ok=True)
    backend = parse_url(url).get_backend_name()
    suffix = (".sqlite" if backend == "sqlite" else ".dump") + (ENCRYPTED_SUFFIX if passphrase else "")
    path = directory / f"cadran-{now:%Y%m%dT%H%M%SZ}{suffix}"
    if path.exists():
        raise BackupError(f"{path.name} already exists")
    temporary = path.with_name(f"{path.name}.partial")
    engine = create_database_engine(url)
    try:
        if backend == "sqlite":
            _copy_sqlite(parse_url(url).database or "", temporary)
            with _sqlite_engine(temporary) as copy, copy.connect() as connection:
                rows, sources = _count(connection), _sources(connection)
        else:
            rows, sources = _dump_postgresql(engine, url, temporary, pg_bin)
        if passphrase:
            # Loaded whole in memory: suited to databases of a few hundred megabytes.
            temporary.write_bytes(_sealed(encryption.encrypt, temporary.read_bytes(), passphrase))
        temporary.replace(path)
    finally:
        engine.dispose()
        temporary.unlink(missing_ok=True)

    limits = [keep_days]
    for code in sources:
        contract = contracts.get(code)
        if contract is not None and contract.retention_days is not None:
            limits.append(contract.retention_days)
    manifest = BackupManifest(
        file=path.name,
        backend=backend,
        created_at=now,
        expires_on=now.date() + timedelta(days=min(limits)),
        revision=revision,
        size_bytes=path.stat().st_size,
        sha256=_checksum(path),
        rows=rows,
        sources=sources,
        is_encrypted=passphrase is not None,
    )
    _manifest_path(path).write_text(manifest.model_dump_json(indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest


def verify_backup(path: Path, *, pg_bin: Path | None = None, passphrase: str | None = None) -> BackupManifest:
    """Check the file against its manifest, then that the database inside is readable."""
    with _opened(path, passphrase) as (manifest, readable):
        _check_content(readable, manifest, pg_bin)
    return manifest


@contextmanager
def _opened(path: Path, passphrase: str | None) -> Iterator[tuple[BackupManifest, Path]]:
    """The manifest and a readable file: the backup itself, or a deciphered copy that does not outlive the check."""
    manifest = read_manifest(path)
    if not path.exists():
        raise BackupError(f"{path.name}: missing file")
    if _checksum(path) != manifest.sha256:
        raise BackupError(f"{path.name}: checksum differs from the manifest")
    if not manifest.is_encrypted:
        yield manifest, path
        return
    if not passphrase:
        raise BackupError(f"{path.name} is encrypted: set CADRAN_BACKUP_PASSPHRASE")
    with tempfile.TemporaryDirectory(prefix="cadran-backup-") as folder:
        readable = Path(folder) / path.name.removesuffix(ENCRYPTED_SUFFIX)
        readable.write_bytes(_sealed(encryption.decrypt, path.read_bytes(), passphrase))
        yield manifest, readable


def _sealed(operation: Callable[[bytes, str], bytes], content: bytes, passphrase: str) -> bytes:
    try:
        return operation(content, passphrase)
    except encryption.EncryptionError as error:
        raise BackupError(str(error)) from error


def _check_content(path: Path, manifest: BackupManifest, pg_bin: Path | None) -> None:
    if manifest.backend == "sqlite":
        with _sqlite_engine(path) as engine, engine.connect() as connection:
            if connection.scalar(text("PRAGMA integrity_check")) != "ok":
                raise BackupError(f"{path.name}: SQLite reports a corrupted database")
            if connection.execute(text("PRAGMA foreign_key_check")).first() is not None:
                raise BackupError(f"{path.name}: dangling references")
            if _count(connection) != manifest.rows:
                raise BackupError(f"{path.name}: row counts differ from the manifest")
    else:
        listing = _run(pg_bin, "pg_restore", "--list", str(path), environment={})
        missing = [table for table in manifest.rows if f" TABLE DATA public {table} " not in listing]
        if missing:
            raise BackupError(f"{path.name}: missing tables: {', '.join(missing)}")


def restore_backup(
    path: Path,
    target_url: str,
    contracts: ContractRegistry,
    now: datetime,
    *,
    journal: Path,
    pg_bin: Path | None = None,
    passphrase: str | None = None,
) -> RestoreReport:
    """Restore into an empty database, migrate it, then apply what was deleted since the backup."""
    manifest = verify_backup(path, pg_bin=pg_bin, passphrase=passphrase)
    backend = parse_url(target_url).get_backend_name()
    if backend != manifest.backend:
        raise BackupError(f"a {manifest.backend} backup cannot be restored into {backend}")
    if current_revision(target_url) is not None:
        raise BackupError("the target database is not empty: restore into a new one, then switch")
    if manifest.expires_on < now.date():
        raise BackupError(f"{path.name} expired on {manifest.expires_on}: its data may no longer be kept")
    if backend == "sqlite":
        target = Path(parse_url(target_url).database or "")
        target.parent.mkdir(parents=True, exist_ok=True)
        with _opened(path, passphrase) as (_, readable):
            shutil.copyfile(readable, target)
    else:
        arguments = ("--exit-on-error", "--no-owner", "--no-privileges", "--single-transaction")
        environment = _libpq_environment(target_url)
        with _opened(path, passphrase) as (_, readable):
            options = (*arguments, "--dbname", environment["PGDATABASE"], str(readable))
            _run(pg_bin, "pg_restore", *options, environment=environment)

    engine = open_database(target_url)
    try:
        with engine.connect() as connection:
            rows = {name: count for name, count in _count(connection).items() if name in manifest.rows}
        if rows != manifest.rows:
            raise BackupError("the restored row counts differ from the manifest")
        with Session(engine) as session:
            replayed = _replay_deletions(session, journal, manifest.created_at)
            expired = apply_retention(session, contracts, now)
            session.commit()
    finally:
        engine.dispose()
    return RestoreReport(rows=rows, replayed_deletions=replayed, expired_observations=sum(expired.values()))


def rehearse_restore(
    path: Path, contracts: ContractRegistry, now: datetime, *, journal: Path, passphrase: str | None = None
) -> RestoreReport:
    """Restore a SQLite backup into a temporary database. A backup never restored proves nothing."""
    with tempfile.TemporaryDirectory(prefix="cadran-rehearsal-") as folder:
        target = f"sqlite:///{(Path(folder) / 'rehearsal.db').as_posix()}"
        return restore_backup(path, target, contracts, now, journal=journal, passphrase=passphrase)


def copy_backup(path: Path, directory: Path, *, pg_bin: Path | None = None, passphrase: str | None = None) -> Path:
    """Copy a verified backup to a second place, read it back there, and bring the deletion journal along."""
    if not directory.is_dir():
        # Created here, the folder of an unplugged disk would land on the main one.
        raise BackupError("the second backup folder does not exist: is the disk plugged in?")
    copy = directory / path.name
    for source, target in ((path, copy), (_manifest_path(path), _manifest_path(copy))):
        partial = target.with_name(target.name + ".part")
        shutil.copyfile(source, partial)
        partial.replace(target)
    journal = path.with_name(JOURNAL)
    if journal.exists():
        shutil.copyfile(journal, directory / JOURNAL)
    verify_backup(copy, pg_bin=pg_bin, passphrase=passphrase)
    return copy


def prune_backups(directory: Path, today: date) -> list[str]:
    """Delete expired backups, and those holding erased data once a more recent backup exists."""
    manifests = [
        BackupManifest.model_validate_json(path.read_text(encoding="utf-8"))
        for path in sorted(directory.glob(f"*{MANIFEST_SUFFIX}"))
    ]
    deletions = read_journal(directory / JOURNAL)
    removed = []
    for manifest in manifests:
        erased_since = [
            deletion.deleted_at
            for deletion in deletions
            if deletion.source_id in manifest.sources and deletion.deleted_at >= manifest.created_at
        ]
        superseded = erased_since and any(other.created_at > max(erased_since) for other in manifests)
        if manifest.expires_on < today or superseded:
            (directory / manifest.file).unlink(missing_ok=True)
            _manifest_path(directory / manifest.file).unlink()
            removed.append(manifest.file)
    return removed


def record_deletion(journal: Path, source_id: str, external_id: str | None, now: datetime) -> None:
    journal.parent.mkdir(parents=True, exist_ok=True)
    listing = None if external_id is None else _hashed(source_id, external_id)
    entry = Deletion(source_id=source_id, listing=listing, deleted_at=now)
    with journal.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(entry.model_dump_json() + "\n")


def read_journal(journal: Path) -> list[Deletion]:
    if not journal.exists():
        return []
    try:
        lines = journal.read_text(encoding="utf-8").splitlines()
        return [Deletion.model_validate_json(line) for line in lines if line]
    except ValidationError as error:
        # An unreadable journal could bring erased data back: the restoration stops.
        raise BackupError(f"{journal.name}: unreadable deletion journal") from error


def read_manifest(path: Path) -> BackupManifest:
    try:
        return BackupManifest.model_validate_json(_manifest_path(path).read_text(encoding="utf-8"))
    except (OSError, ValidationError) as error:
        raise BackupError(f"{path.name}: missing or invalid manifest") from error


def _replay_deletions(session: Session, journal: Path, since: datetime) -> int:
    replayed = 0
    for deletion in read_journal(journal):
        if deletion.deleted_at < since:
            continue
        if deletion.listing is None:
            replayed += purge_source(session, deletion.source_id)
            continue
        identifiers = session.scalars(
            select(ListingRow.external_id)
            .join(SourceRow, SourceRow.id == ListingRow.source_id)
            .where(SourceRow.code == deletion.source_id)
        ).all()
        for external_id in identifiers:
            if _hashed(deletion.source_id, external_id) == deletion.listing:
                replayed += delete_listing(session, deletion.source_id, external_id)
    return replayed


def _copy_sqlite(source: str, target: Path) -> None:
    """Online copy: consistent even while the pipeline writes."""
    with (
        closing(sqlite3.connect(f"{Path(source).resolve().as_uri()}?mode=ro", uri=True)) as origin,
        closing(sqlite3.connect(target)) as copy,
    ):
        origin.backup(copy)


@contextmanager
def _sqlite_engine(path: Path) -> Iterator[Engine]:
    engine = create_database_engine(f"sqlite:///{path.as_posix()}")
    try:
        yield engine
    finally:
        engine.dispose()


def _dump_postgresql(
    engine: Engine, url: str, target: Path, pg_bin: Path | None
) -> tuple[dict[str, int], dict[str, int]]:
    """Count and dump the same snapshot, so that the manifest describes exactly the file."""
    with engine.connect().execution_options(isolation_level="REPEATABLE READ") as connection:
        snapshot = connection.scalar(text("SELECT pg_export_snapshot()"))
        rows, sources = _count(connection), _sources(connection)
        arguments = ("--format=custom", "--no-owner", "--no-privileges", f"--snapshot={snapshot}", f"--file={target}")
        _run(pg_bin, "pg_dump", *arguments, environment=_libpq_environment(url))
    return rows, sources


def _libpq_environment(url: str) -> dict[str, str]:
    """Connection settings go through the environment: a command line is visible to every process."""
    parsed = connection_url(url)
    values = {
        "PGHOST": parsed.host,
        "PGPORT": str(parsed.port) if parsed.port else None,
        "PGUSER": parsed.username,
        "PGPASSWORD": str(parsed.password) if parsed.password else None,
        "PGDATABASE": parsed.database or "postgres",
        **{name: str(parsed.query[option]) for option, name in _LIBPQ_OPTIONS.items() if option in parsed.query},
    }
    return {name: value for name, value in values.items() if value}


def _run(pg_bin: Path | None, tool: str, *arguments: str, environment: dict[str, str]) -> str:
    executable = shutil.which(tool, path=str(pg_bin) if pg_bin else None)
    if executable is None:
        raise BackupError(f"{tool} not found: install the PostgreSQL client or set CADRAN_PG_BIN_DIR")
    result = subprocess.run(  # noqa: S603 - fixed tool, arguments built here, no shell
        [executable, *arguments],
        env={**os.environ, **environment},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        # The message of the tool may quote the connection: it is not repeated.
        raise BackupError(f"{tool} failed with exit code {result.returncode}")
    return result.stdout


def _count(connection: Connection) -> dict[str, int]:
    present = set(inspect(connection).get_table_names())
    return {
        table.name: connection.scalar(select(func.count()).select_from(table)) or 0
        for table in Base.metadata.sorted_tables
        if table.name in present
    }


def _sources(connection: Connection) -> dict[str, int]:
    """Records of each source. A backup comes before a migration: a table of the next revision may be missing."""
    present = set(inspect(connection).get_table_names())
    counts: dict[str, int] = {}
    for held in (ListingRow, PublishedMedianRow):
        if held.__tablename__ in present:
            found = connection.execute(
                select(SourceRow.code, func.count(held.id))
                .join(held, held.source_id == SourceRow.id)
                .group_by(SourceRow.code)
            ).all()
            counts |= {code: count for code, count in found}
    return counts


def _hashed(source_id: str, external_id: str) -> str:
    return hashlib.sha256(json.dumps([source_id, external_id]).encode()).hexdigest()


def _checksum(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _manifest_path(path: Path) -> Path:
    return path.with_name(path.name + MANIFEST_SUFFIX)
