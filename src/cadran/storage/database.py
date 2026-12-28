"""Engine creation and the guard that keeps real and synthetic data apart."""

from pathlib import Path

from sqlalchemy import Engine, create_engine, event, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from cadran.models import DataOrigin
from cadran.storage.schema import Base, PipelineRunRow


class MixedOriginError(Exception):
    """The database already holds data of another origin."""


def open_database(url: str) -> Engine:
    """Create the engine and any missing table."""
    parsed = make_url(url)
    is_sqlite = parsed.get_backend_name() == "sqlite"
    if is_sqlite and parsed.database and parsed.database != ":memory:":
        Path(parsed.database).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(url)
    if is_sqlite:
        # SQLite ignores foreign keys unless each connection asks for them.
        @event.listens_for(engine, "connect")
        def _enable_foreign_keys(connection, _record):  # type: ignore[no-untyped-def]
            connection.execute("PRAGMA foreign_keys = ON")

    Base.metadata.create_all(engine)
    return engine


def ensure_origin(session: Session, origin: DataOrigin) -> None:
    other = session.scalar(
        select(PipelineRunRow.data_origin).where(PipelineRunRow.data_origin != origin.value).limit(1)
    )
    if other is not None:
        raise MixedOriginError(f"this database holds {other} data: {origin.value} data must go elsewhere")
