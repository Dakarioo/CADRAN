"""How old the stored data is, independently of the last run being successful."""

from datetime import datetime, timedelta

from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cadran.storage.repository import latest_rate_date
from cadran.storage.schema import ListingRow, SourceRow


class Freshness(BaseModel):
    model_config = ConfigDict(frozen=True)

    subject: str
    last_value: str | None
    is_fresh: bool


def measure_freshness(
    session: Session, now: datetime, *, fx_max_age_days: int, listings_max_age_hours: int
) -> list[Freshness]:
    """Sources that never supplied anything are listed as not fresh, with no date."""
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
        results.append(
            Freshness(
                subject=f"listings:{code}",
                last_value=last_seen.isoformat() if last_seen else None,
                is_fresh=last_seen is not None and now - last_seen <= timedelta(hours=listings_max_age_hours),
            )
        )
    return results
