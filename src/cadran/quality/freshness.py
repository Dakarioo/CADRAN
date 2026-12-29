"""How old the stored data is, independently of the last run being successful."""

from datetime import datetime, timedelta

from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cadran.contracts.registry import ContractRegistry
from cadran.storage.repository import latest_rate_date
from cadran.storage.schema import ListingRow, PublishedMedianRow, SourceRow

EDITION_MAX_AGE = timedelta(days=45)
"""Published medians come once a month, a few days after their snapshot: older than this, an edition is missing."""


class Freshness(BaseModel):
    model_config = ConfigDict(frozen=True)

    subject: str
    last_value: str | None
    is_fresh: bool


def measure_freshness(
    session: Session, contracts: ContractRegistry, now: datetime, *, fx_max_age_days: int, listings_max_age_hours: int
) -> list[Freshness]:
    """Sources under contract that never supplied anything are listed as not fresh, with no date.

    A source read every thirty days is not late on the second day: its own interval is added.
    """
    rate_date = latest_rate_date(session)
    results = [
        Freshness(
            subject="exchange_rates",
            last_value=rate_date.isoformat() if rate_date else None,
            is_fresh=rate_date is not None and (now.date() - rate_date).days <= fx_max_age_days,
        )
    ]
    rows = session.execute(
        select(SourceRow.code, func.max(ListingRow.last_seen_at))
        .outerjoin(ListingRow, ListingRow.source_id == SourceRow.id)
        .where(SourceRow.kind == "listings")
        .group_by(SourceRow.code)
        .order_by(SourceRow.code)
    )
    for code, last_seen in rows:
        if code not in contracts:
            continue
        limit = timedelta(days=contracts[code].refresh_interval_days - 1, hours=listings_max_age_hours)
        results.append(
            Freshness(
                subject=f"listings:{code}",
                last_value=last_seen.isoformat() if last_seen else None,
                is_fresh=last_seen is not None and now - last_seen <= limit,
            )
        )
    editions = session.execute(
        select(SourceRow.code, func.max(PublishedMedianRow.snapshot_on))
        .outerjoin(PublishedMedianRow, PublishedMedianRow.source_id == SourceRow.id)
        .where(SourceRow.kind == "aggregates")
        .group_by(SourceRow.code)
        .order_by(SourceRow.code)
    )
    results += [
        Freshness(
            subject=f"aggregates:{code}",
            last_value=snapshot.isoformat() if snapshot else None,
            is_fresh=snapshot is not None and now.date() - snapshot <= EDITION_MAX_AGE,
        )
        for code, snapshot in editions
        if code in contracts
    ]
    return results
