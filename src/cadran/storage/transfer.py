"""Move the history of a SQLite database to PostgreSQL, without ever writing to the source.

    source ── backup, kept ── working copy ── rights checked ── target

The working copy is migrated to the current schema. What was erased since, what has expired and what a
contract no longer allows to keep are removed from it. Rows then go to the target by batches, each one
committed: an interrupted transfer is resumed by running it again, and a complete one changes nothing.
"""

import hashlib
import json
import tempfile
from collections.abc import Iterator, Mapping, Sequence
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict
from sqlalchemy import Engine, String, Table, delete, func, insert, select, text, update
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from cadran.contracts.policy import Use, refusal
from cadran.contracts.registry import ContractRegistry
from cadran.models import DataOrigin
from cadran.storage.backup import create_backup, restore_backup, verify_backup
from cadran.storage.database import current_revision, ensure_origin, open_database
from cadran.storage.inspection import dangling_references
from cadran.storage.locks import exclusive_run
from cadran.storage.repository import purge_source, sources_with_data
from cadran.storage.schema import (
    Base,
    ListingObservationRow,
    ListingRow,
    PipelineRunRow,
    RunLockRow,
    SourceRow,
)
from cadran.utils.clock import Clock

Row = Mapping[str, Any]
Key = int | str
BATCH = 1000
TABLES: tuple[Table, ...] = tuple(table for table in Base.metadata.sorted_tables if table is not RunLockRow.__table__)
"""Parents before children. The lock belongs to each database: it is not part of the history."""


class TransferError(Exception):
    """Nothing is lost: the source is untouched, and what the target already holds is stated in the report."""


class TableTransfer(BaseModel):
    model_config = ConfigDict(frozen=True)

    table: str
    source_rows: int
    target_rows: int
    inserted: int
    updated: int
    deleted: int
    checksum: str
    """SHA-256 of every row in primary key order. The same on both sides when ``is_identical``."""
    is_identical: bool


class PriceTotal(BaseModel):
    """What a wrong type or a lost digit would change first."""

    model_config = ConfigDict(frozen=True)

    source_id: str
    price_type: str
    observations: int
    amount: Decimal
    price_eur: Decimal


class TransferReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    started_at: datetime
    finished_at: datetime
    source: str
    source_revision: str | None
    source_sha256: str
    backup: str
    target_backend: str
    target_revision: str | None
    excluded_sources: dict[str, str]
    """Sources whose rights do not allow storage today, with the reason."""
    excluded_listings: int
    replayed_deletions: int
    expired_observations: int
    tables: tuple[TableTransfer, ...]
    totals: tuple[PriceTotal, ...]
    totals_are_identical: bool
    dangling_references: int

    @property
    def is_complete(self) -> bool:
        return (
            self.totals_are_identical
            and not self.dangling_references
            and all(table.is_identical for table in self.tables)
        )


def transfer(
    source_url: str,
    target_url: str,
    contracts: ContractRegistry,
    clock: Clock,
    *,
    backups_dir: Path,
    journal: Path,
    keep_days: int,
    batch: int = BATCH,
) -> TransferReport:
    source, target, now = make_url(source_url), make_url(target_url), clock()
    if source.get_backend_name() != "sqlite":
        raise TransferError("the source must be a SQLite database: between two servers, use a backup")
    if source == target:
        raise TransferError("the source and the target are the same database")
    if current_revision(source_url) is None:
        raise TransferError("the source database does not exist or is empty")

    source_path = Path(source.database or "")
    source_hash, revision = _file_hash(source_path), current_revision(source_url)
    manifest = create_backup(source_url, backups_dir, contracts, now, keep_days=keep_days)
    verify_backup(backups_dir / manifest.file)
    with tempfile.TemporaryDirectory(prefix="cadran-transfer-") as folder:
        copy_url = f"sqlite:///{(Path(folder) / 'copy.db').as_posix()}"
        restored = restore_backup(backups_dir / manifest.file, copy_url, contracts, now, journal=journal)
        copy, destination = open_database(copy_url), open_database(target_url)
        try:
            excluded, removed = _keep_what_rights_allow(copy, contracts, now)
            _check_target(copy, destination, now)
            with exclusive_run(destination, clock, minutes=60):
                changes = _copy_rows(copy, destination, batch)
                _restart_sequences(destination)
            tables = tuple(_table_result(copy, destination, table, *changes[table.name]) for table in TABLES)
            totals = _price_totals(copy)
            return TransferReport(
                started_at=now,
                finished_at=clock(),
                source=source_path.name,
                source_revision=revision,
                source_sha256=source_hash,
                backup=manifest.file,
                target_backend=target.get_backend_name(),
                target_revision=current_revision(target_url),
                excluded_sources=excluded,
                excluded_listings=removed,
                replayed_deletions=restored.replayed_deletions,
                expired_observations=restored.expired_observations,
                tables=tables,
                totals=totals,
                totals_are_identical=totals == _price_totals(destination),
                dangling_references=dangling_references(destination),
            )
        finally:
            copy.dispose()
            destination.dispose()


def _keep_what_rights_allow(copy: Engine, contracts: ContractRegistry, now: datetime) -> tuple[dict[str, str], int]:
    excluded, removed = {}, 0
    with Session(copy) as session:
        for code in sources_with_data(session):
            contract = contracts.get(code)
            reason = "no contract" if contract is None else refusal(contract, Use.COLLECT, now.date())
            if reason is not None:
                excluded[code] = reason
                removed += purge_source(session, code)
        session.commit()
    return excluded, removed


def _check_target(copy: Engine, destination: Engine, now: datetime) -> None:
    """The target must be empty, or hold a previous transfer of the same history."""
    with Session(copy) as ours, Session(destination) as theirs:
        if ours.scalar(select(RunLockRow.name).where(RunLockRow.expires_at > now)) is not None:
            raise TransferError("a run is in progress on the source: wait for its end")
        origin = ours.scalar(select(PipelineRunRow.data_origin).limit(1))
        ensure_origin(theirs, DataOrigin(origin) if origin else DataOrigin.REAL)
        known = set(ours.scalars(select(PipelineRunRow.run_uid)))
        foreign = set(theirs.scalars(select(PipelineRunRow.run_uid))) - known
        if foreign:
            raise TransferError(f"the target holds {len(foreign)} runs of its own: they would be erased")
        too_long = _too_long_values(ours)
        if too_long:
            raise TransferError(f"values longer than PostgreSQL accepts: {', '.join(too_long)}")


def _too_long_values(session: Session) -> list[str]:
    """SQLite does not enforce the length of a text column. PostgreSQL does, in the middle of a transfer."""
    return [
        f"{table.name}.{column.name}"
        for table in TABLES
        for column in table.columns
        if isinstance(column.type, String)
        and column.type.length is not None
        and (session.scalar(select(func.max(func.length(column)))) or 0) > column.type.length
    ]


def _copy_rows(copy: Engine, destination: Engine, batch: int) -> dict[str, tuple[int, int, int]]:
    deleted = {}
    # Children first: a parent still referenced could not be deleted.
    for table in reversed(TABLES):
        extra = sorted(_keys(destination, table) - _keys(copy, table))
        key = _key(table)
        for start in range(0, len(extra), batch):
            with destination.begin() as connection:
                connection.execute(delete(table).where(key.in_(extra[start : start + batch])))
        deleted[table.name] = len(extra)
    changes = {}
    for table in TABLES:
        inserted = updated = 0
        key = _key(table)
        for rows in _batches(copy, table, batch):
            with destination.begin() as connection:
                keys = [row[key.name] for row in rows]
                present = {
                    row[key.name]: dict(row)
                    for row in connection.execute(select(table).where(key.in_(keys))).mappings()
                }
                missing = [row for row in rows if row[key.name] not in present]
                if missing:
                    connection.execute(insert(table), missing)
                different = [
                    row
                    for row in rows
                    if row[key.name] in present and _canonical(row) != _canonical(present[row[key.name]])
                ]
                for row in different:
                    connection.execute(update(table).where(key == row[key.name]).values(row))
            inserted, updated = inserted + len(missing), updated + len(different)
        changes[table.name] = (inserted, updated, deleted[table.name])
    return changes


def _batches(engine: Engine, table: Table, size: int) -> Iterator[list[dict[str, Any]]]:
    key, last = _key(table), None
    while True:
        statement = select(table).order_by(key).limit(size)
        if last is not None:
            statement = statement.where(key > last)
        with engine.connect() as connection:
            rows = [dict(row) for row in connection.execute(statement).mappings()]
        if not rows:
            return
        yield rows
        last = rows[-1][key.name]


def _restart_sequences(engine: Engine) -> None:
    """The identifiers were copied: the next one PostgreSQL gives must come after them."""
    if engine.dialect.name != "postgresql":
        return
    with engine.begin() as connection:
        for table in TABLES:
            sequence = connection.scalar(
                text("SELECT pg_get_serial_sequence(:table, :column)"),
                {"table": table.name, "column": _key(table).name},
            )
            highest = connection.scalar(select(func.max(_key(table)))) if sequence else None
            if highest is not None:
                connection.execute(text("SELECT setval(:sequence, :value)"), {"sequence": sequence, "value": highest})


def _table_result(
    copy: Engine, destination: Engine, table: Table, inserted: int, updated: int, deleted: int
) -> TableTransfer:
    (source_rows, checksum), (target_rows, target_checksum) = _digest(copy, table), _digest(destination, table)
    return TableTransfer(
        table=table.name,
        source_rows=source_rows,
        target_rows=target_rows,
        inserted=inserted,
        updated=updated,
        deleted=deleted,
        checksum=checksum,
        is_identical=(source_rows, checksum) == (target_rows, target_checksum),
    )


def _digest(engine: Engine, table: Table) -> tuple[int, str]:
    digest, count = hashlib.sha256(), 0
    for rows in _batches(engine, table, BATCH):
        for row in rows:
            digest.update(_canonical(row).encode() + b"\n")
        count += len(rows)
    return count, digest.hexdigest()


def _canonical(row: Row) -> str:
    """The same text for the same values, whatever the database. Columns are typed by the model."""
    return json.dumps(row, sort_keys=True, default=str, ensure_ascii=False)


def _price_totals(engine: Engine) -> tuple[PriceTotal, ...]:
    """Summed here, not by the database: SQLite adds floating point numbers."""
    totals: dict[tuple[str, str], list[Decimal]] = {}
    with engine.connect() as connection:
        rows = connection.execute(
            select(
                SourceRow.code,
                ListingObservationRow.price_type,
                ListingObservationRow.price_amount,
                ListingObservationRow.price_eur,
            )
            .join(ListingRow, ListingRow.source_id == SourceRow.id)
            .join(ListingObservationRow, ListingObservationRow.listing_id == ListingRow.id)
        )
        for code, price_type, amount, euros in rows:
            total = totals.setdefault((code, price_type), [Decimal(0), Decimal(0), Decimal(0)])
            total[0] += 1
            total[1] += amount or 0
            total[2] += euros or 0
    return tuple(
        PriceTotal(source_id=code, price_type=price_type, observations=int(count), amount=amount, price_eur=euros)
        for (code, price_type), (count, amount, euros) in sorted(totals.items())
    )


def _keys(engine: Engine, table: Table) -> set[Key]:
    with engine.connect() as connection:
        return set(connection.scalars(select(_key(table))))


def _key(table: Table) -> Any:
    return next(iter(table.primary_key.columns))


def _file_hash(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def to_markdown(report: TransferReport) -> str:
    def cells(values: Sequence[object]) -> str:
        return f"| {' | '.join(map(str, values))} |"

    lines = [
        "# Transfert vers PostgreSQL",
        "",
        f"- Résultat : {'complet et vérifié' if report.is_complete else 'INCOMPLET, relancer la commande'}",
        f"- Source : {report.source}, révision {report.source_revision}, SHA-256 {report.source_sha256}",
        f"- Sauvegarde de la source : {report.backup}",
        f"- Destination : {report.target_backend}, révision {report.target_revision}",
        f"- Annonces écartées faute de droits : {report.excluded_listings} "
        f"({', '.join(f'{code} : {reason}' for code, reason in report.excluded_sources.items()) or 'aucune source'})",
        f"- Suppressions rejouées : {report.replayed_deletions}, observations expirées : {report.expired_observations}",
        f"- Références orphelines dans la destination : {report.dangling_references}",
        f"- Totaux de prix : {'identiques' if report.totals_are_identical else 'DIFFÉRENTS'}",
        "",
        "| Table | Source | Destination | Insérées | Modifiées | Supprimées | Contenu |",
        "|---|---|---|---|---|---|---|",
    ]
    lines += [
        cells(
            (
                item.table,
                item.source_rows,
                item.target_rows,
                item.inserted,
                item.updated,
                item.deleted,
                "identique" if item.is_identical else "DIFFÉRENT",
            )
        )
        for item in report.tables
    ]
    lines += [
        "",
        "| Source | Nature de prix | Observations | Somme de contrôle, toutes devises | Somme en euros |",
        "|---|---|---|---|---|",
    ]
    lines += [
        cells((item.source_id, item.price_type, item.observations, item.amount, item.price_eur))
        for item in report.totals
    ]
    return "\n".join(lines) + "\n"
