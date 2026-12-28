import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text

from cadran.storage import database
from cadran.storage.database import MigrationError, current_revision, head_revision, migrate, open_database
from cadran.storage.schema import Base

PHASE_01_DATA = [
    "INSERT INTO sources (id, code, name, kind, status, license, attribution, terms_url, redistribution_allowed,"
    " price_modeling_allowed) VALUES (1, 'synthetic', 'Source', 'listings', 'VALIDÉ', 'test', 'test', 'test', true,"
    " true)",
    "INSERT INTO pipeline_runs (id, run_uid, data_origin, mode, status, started_at, steps, metrics)"
    " VALUES (1, 'run', 'synthetic', 'local', 'success', '2026-01-15 05:15:00', '[]', '{}')",
    "INSERT INTO listings (id, source_id, external_id, raw_title, first_seen_at, last_seen_at, fingerprint, item_kind,"
    " item_kind_rule, match_status, match_method, match_confidence, match_reason, match_candidates) VALUES"
    " (1, 1, 'A', 'Montre', '2026-01-15 05:15:00', '2026-01-15 05:15:00', 'f', 'watch', 'r', 'unmatched', 'none', 0,"
    " 'r', '[]')",
    "INSERT INTO listing_observations (id, listing_id, run_id, observed_on, observed_at, price_type, price_status,"
    " price_amount, conversion_status) VALUES (1, 1, 1, '2026-01-15', '2026-01-15 05:15:00', 'asking', 'ok', 100,"
    " 'identity')",
]


@pytest.fixture(params=["sqlite", pytest.param("postgresql", marks=pytest.mark.postgres)])
def url(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[str]:
    if request.param == "sqlite":
        yield f"sqlite:///{(tmp_path / 'migrated.db').as_posix()}"
        return
    url = os.environ["TEST_POSTGRES_URL"]
    migrate(url, "base")
    yield url
    migrate(url, "base")


def counts(url: str) -> dict[str, int]:
    engine = create_engine(url)
    with engine.connect() as connection:
        tables = ("sources", "pipeline_runs", "listings", "listing_observations")
        result = {name: connection.scalar(text(f"SELECT count(*) FROM {name}")) or 0 for name in tables}  # noqa: S608
    engine.dispose()
    return result


def as_left_by_phase_01(url: str) -> None:
    """Phase 01 created its tables without Alembic: no revision is recorded in the database."""
    migrate(url, "0001")
    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE alembic_version"))
        for statement in PHASE_01_DATA:
            connection.execute(text(statement))
    engine.dispose()


def test_a_new_database_has_the_schema_of_the_models(url: str) -> None:
    assert current_revision(url) is None
    engine = open_database(url)
    with engine.connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
    engine.dispose()
    assert current_revision(url) == head_revision() == "0002"


def test_a_phase_01_database_is_recognised_and_loses_nothing(url: str) -> None:
    as_left_by_phase_01(url)
    before = counts(url)
    assert current_revision(url) == "0001"
    assert migrate(url) == "0002"
    assert counts(url) == before == {"sources": 1, "pipeline_runs": 1, "listings": 1, "listing_observations": 1}
    engine = create_engine(url)
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT state FROM listings")) == "unknown"
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
    engine.dispose()


def test_migrating_again_changes_nothing(url: str) -> None:
    as_left_by_phase_01(url)
    migrate(url)
    before = counts(url)
    assert migrate(url) == "0002"
    assert counts(url) == before


def test_going_back_keeps_the_phase_01_data(url: str) -> None:
    as_left_by_phase_01(url)
    before = counts(url)
    migrate(url)
    assert migrate(url, "0001") == "0001"
    assert counts(url) == before
    engine = create_engine(url)
    assert "listing_events" not in inspect(engine).get_table_names()
    engine.dispose()
    assert migrate(url) == "0002"
    assert counts(url) == before


def test_a_failed_migration_is_rolled_back(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    url = f"sqlite:///{(tmp_path / 'broken.db').as_posix()}"
    as_left_by_phase_01(url)
    engine = create_engine(url)
    with engine.begin() as connection:  # an observation without listing, written while the checks were off
        connection.execute(text("UPDATE listing_observations SET listing_id = 999"))
    engine.dispose()
    with pytest.raises(MigrationError, match="dangling"):
        migrate(url)
    assert current_revision(url) == "0001"
    assert counts(url)["listing_observations"] == 1

    def interrupted(*_: object) -> None:
        raise RuntimeError("power cut")

    monkeypatch.setattr(database.command, "upgrade", interrupted)
    with pytest.raises(RuntimeError):
        migrate(url)
    assert current_revision(url) == "0001"
