"""What can be verified on a database: its schema, its links, its encryption in transit, its age.

A remote database is declared persistent only from what is read in it, never from its address.
"""

from datetime import date

from pydantic import BaseModel, ConfigDict
from sqlalchemy import Engine, func, select, text
from sqlalchemy.engine import make_url

from cadran.storage.database import create_database_engine, current_revision, head_revision, is_remote
from cadran.storage.schema import Base, ListingObservationRow, PipelineRunRow


class DatabaseCheck(BaseModel):
    """No address, no user name: this can be shown in a report."""

    model_config = ConfigDict(frozen=True)

    backend: str
    server_version: str
    is_remote: bool
    is_encrypted: bool | None
    """Encryption of the connection. ``None`` for a local file."""
    revision: str | None
    expected_revision: str
    rows: dict[str, int]
    dangling_references: int
    run_days: int
    first_observation: date | None
    last_observation: date | None

    @property
    def problems(self) -> tuple[str, ...]:
        found = []
        if self.revision != self.expected_revision:
            found.append(f"révision {self.revision or 'absente'}, {self.expected_revision} attendue")
        if self.dangling_references:
            found.append(f"{self.dangling_references} références orphelines")
        if self.is_remote and not self.is_encrypted:
            found.append("connexion distante non chiffrée")
        return tuple(found)


def inspect_database(url: str) -> DatabaseCheck:
    parsed = make_url(url)
    backend = parsed.get_backend_name()
    revision, head = current_revision(url), head_revision()
    engine = create_database_engine(url)
    try:
        with engine.connect() as connection:
            is_postgresql = backend == "postgresql"
            version = connection.scalar(text("SHOW server_version" if is_postgresql else "SELECT sqlite_version()"))
            encrypted = (
                bool(connection.scalar(text("SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()")))
                if is_postgresql
                else None
            )
            is_ready = revision == head
            rows = {
                table.name: connection.scalar(select(func.count()).select_from(table)) or 0
                for table in (Base.metadata.sorted_tables if is_ready else ())
            }
            days = connection.scalars(select(PipelineRunRow.started_at)).all() if is_ready else []
            observed = ListingObservationRow.observed_on
            first, last = (
                connection.execute(select(func.min(observed), func.max(observed))).one() if is_ready else (None, None)
            )
        return DatabaseCheck(
            backend=backend,
            server_version=str(version),
            is_remote=is_remote(url),
            is_encrypted=encrypted,
            revision=revision,
            expected_revision=head,
            rows=rows,
            dangling_references=dangling_references(engine) if is_ready else 0,
            run_days=len({day.date() for day in days}),
            first_observation=first,
            last_observation=last,
        )
    finally:
        engine.dispose()


def dangling_references(engine: Engine) -> int:
    """Rows whose parent does not exist. Counted in SQL, whatever the constraints of the database say."""
    total = 0
    with engine.connect() as connection:
        for table in Base.metadata.sorted_tables:
            for constraint in table.foreign_key_constraints:
                child, parent = next((element.parent, element.column) for element in constraint.elements)
                total += (
                    connection.scalar(
                        select(func.count())
                        .select_from(table)
                        .where(child.is_not(None), ~select(parent).where(parent == child).correlate(table).exists())
                    )
                    or 0
                )
    return total
