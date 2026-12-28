"""One run at a time on a database, whichever machine starts it."""

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta

from sqlalchemy import Engine, delete, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from cadran.storage.schema import PipelineRunRow, RunLockRow
from cadran.utils.clock import Clock

PIPELINE = "pipeline"


class RunInProgressError(Exception):
    """Another run holds the database."""


@contextmanager
def exclusive_run(engine: Engine, clock: Clock, *, minutes: int) -> Iterator[None]:
    """Hold the lock during a run. A killed process keeps it until its end time, then loses it.

    The primary key decides between two simultaneous launches, on SQLite as on PostgreSQL.
    """
    holder = str(uuid.uuid4())
    _acquire(engine, holder, clock(), minutes)
    try:
        yield
    finally:
        with Session(engine) as session:
            session.execute(delete(RunLockRow).where(RunLockRow.name == PIPELINE, RunLockRow.holder == holder))
            session.commit()


def _acquire(engine: Engine, holder: str, now: datetime, minutes: int) -> None:
    with Session(engine) as session:
        session.execute(delete(RunLockRow).where(RunLockRow.name == PIPELINE, RunLockRow.expires_at <= now))
        session.add(
            RunLockRow(name=PIPELINE, holder=holder, acquired_at=now, expires_at=now + timedelta(minutes=minutes))
        )
        try:
            session.flush()
        except IntegrityError as error:
            session.rollback()
            raise RunInProgressError("another run is in progress on this database") from error
        # Nobody else can be running: a run still marked as such was interrupted.
        session.execute(update(PipelineRunRow).where(PipelineRunRow.status == "running").values(status="aborted"))
        session.commit()
