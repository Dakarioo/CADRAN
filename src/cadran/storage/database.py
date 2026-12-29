"""Engine creation, migrations, and the guard that keeps real and synthetic data apart."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import URL, Connection, Engine, create_engine, event, inspect, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from cadran.models import DataOrigin
from cadran.storage.schema import PipelineRunRow

MIGRATIONS = Path(__file__).parent / "migrations"
PHASE_01_REVISION = "0001"
LOCAL_HOSTS = frozenset({"", "localhost", "127.0.0.1", "::1", "postgres", "db"})
"""The last two are the usual service names of Docker Compose and GitHub Actions."""


class MixedOriginError(Exception):
    """The database already holds data of another origin."""


class MigrationError(Exception):
    """The migrated database does not satisfy its own constraints; nothing was committed."""


class DatabaseAddressError(Exception):
    """The address cannot serve CADRAN. The message never quotes it: it holds a password."""


def open_database(url: str) -> Engine:
    """Bring the database to the latest schema, then return an engine on it."""
    if current_revision(url) != head_revision():
        migrate(url)
    return create_database_engine(url)


def parse_url(url: str) -> URL:
    """Hosts give an address without a driver, sometimes in the old ``postgres://`` form."""
    parsed = make_url(url)
    if parsed.drivername in ("postgres", "postgresql"):
        return parsed.set(drivername="postgresql+psycopg")
    return parsed


def is_remote(url: str) -> bool:
    parsed = parse_url(url)
    return parsed.get_backend_name() != "sqlite" and (parsed.host or "") not in LOCAL_HOSTS


def connection_url(url: str) -> URL:
    """A remote server is only reached through an encrypted connection.

    Left to itself, the PostgreSQL client falls back to a clear connection without a word. A stricter mode
    written in the URL is kept.
    """
    parsed = parse_url(url)
    if _is_pooled(parsed):
        raise DatabaseAddressError(
            "this address goes through a transaction pooler, which breaks migrations and backups: "
            "copy the direct address (Neon: without -pooler; Supabase: session pooler, port 5432)"
        )
    if is_remote(url) and parsed.query.get("sslmode") in (None, "disable", "allow", "prefer"):
        return parsed.update_query_dict({"sslmode": "require"})
    return parsed


def _is_pooled(url: URL) -> bool:
    host = url.host or ""
    return "-pooler." in host or (host.endswith(".pooler.supabase.com") and url.port == 6543)


def _engine(url: str) -> Engine:
    try:
        return create_engine(connection_url(url))
    except ModuleNotFoundError as error:
        raise DatabaseAddressError("the PostgreSQL driver is missing: uv sync --extra postgres") from error


def create_database_engine(url: str) -> Engine:
    engine = _engine(url)
    if _is_sqlite(url):
        # SQLite ignores foreign keys unless each connection asks for them.
        @event.listens_for(engine, "connect")
        def _enable_foreign_keys(connection, _record):  # type: ignore[no-untyped-def]
            connection.execute("PRAGMA foreign_keys = ON")

    return engine


def head_revision() -> str:
    revision = ScriptDirectory.from_config(_alembic_config()).get_current_head()
    assert revision is not None  # noqa: S101 - the package always ships at least one migration
    return revision


def current_revision(url: str) -> str | None:
    """Revision of the database, ``0001`` for one created by Phase 01, ``None`` when empty."""
    path = _sqlite_path(url)
    if path is not None and not path.exists():
        return None
    engine = _engine(url)
    try:
        with engine.connect() as connection:
            return _revision(connection)
    finally:
        engine.dispose()


def migrate(url: str, target: str = "head") -> str | None:
    """Upgrade, or downgrade when ``target`` is an earlier revision or ``base``. All or nothing."""
    path = _sqlite_path(url)
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
    engine = _migration_engine(url)
    try:
        with engine.begin() as connection:
            config = _alembic_config(connection)
            stamped = MigrationContext.configure(connection).get_current_revision()
            if stamped is None and _revision(connection) == PHASE_01_REVISION:
                command.stamp(config, PHASE_01_REVISION)
            if _is_earlier(target, _revision(connection)):
                command.downgrade(config, target)
            else:
                command.upgrade(config, target)
            if connection.dialect.name == "sqlite" and connection.execute(text("PRAGMA foreign_key_check")).first():
                raise MigrationError("the migration left dangling references")
            return MigrationContext.configure(connection).get_current_revision()
    finally:
        engine.dispose()


def ensure_origin(session: Session, origin: DataOrigin) -> None:
    other = session.scalar(
        select(PipelineRunRow.data_origin).where(PipelineRunRow.data_origin != origin.value).limit(1)
    )
    if other is not None:
        raise MixedOriginError(f"this database holds {other} data: {origin.value} data must go elsewhere")


def _migration_engine(url: str) -> Engine:
    """Engine for schema changes only.

    To alter a table, SQLite rebuilds it: with foreign keys enforced, dropping the old copy of
    ``listings`` would erase every observation through ``ON DELETE CASCADE``. Foreign keys are
    therefore left off here (the SQLite default) and checked before the commit. The driver must
    also be told to include schema changes in the transaction.
    """
    engine = _engine(url)
    if _is_sqlite(url):

        @event.listens_for(engine, "connect")
        def _manual_transactions(connection, _record):  # type: ignore[no-untyped-def]
            connection.isolation_level = None

        @event.listens_for(engine, "begin")
        def _begin(connection: Connection) -> None:
            connection.exec_driver_sql("BEGIN")

    return engine


def _alembic_config(connection: Connection | None = None) -> Config:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS).replace("%", "%%"))
    config.set_main_option("path_separator", "os")
    config.attributes["connection"] = connection
    return config


def _revision(connection: Connection) -> str | None:
    revision = MigrationContext.configure(connection).get_current_revision()
    if revision is None and inspect(connection).has_table("pipeline_runs"):
        return PHASE_01_REVISION
    return revision


def _is_earlier(target: str, current: str | None) -> bool:
    if target == "base":
        return True
    return target != "head" and current is not None and target < current


def _is_sqlite(url: str) -> bool:
    return parse_url(url).get_backend_name() == "sqlite"


def _sqlite_path(url: str) -> Path | None:
    database = parse_url(url).database
    return Path(database) if _is_sqlite(url) and database and database != ":memory:" else None
