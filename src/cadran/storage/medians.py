"""Medians published by a third party. They never touch the listings, nor the statistics CADRAN computes."""

from collections.abc import Collection, Mapping
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cadran.collectors.published_medians.collector import BRAND, CURRENCY, WORLD, Edition
from cadran.models import PriceType
from cadran.normalization.fx import RateTable
from cadran.normalization.reference import reference_key
from cadran.storage.schema import PublishedMedianRow, SourceRow


class StoredEdition(BaseModel):
    model_config = ConfigDict(frozen=True)

    added: int
    corrected: int
    """Values the publisher changed in an edition already stored."""
    withdrawn: int
    """Values that were in the stored edition and are no longer published."""


def stored_editions(session: Session, source: SourceRow) -> tuple[date, ...]:
    row = PublishedMedianRow
    return tuple(
        session.scalars(select(row.snapshot_on).where(row.source_id == source.id).distinct().order_by(row.snapshot_on))
    )


def last_reading(session: Session, code: str) -> datetime | None:
    """Latest day the source answered, whether or not it had published anything new."""
    return session.scalar(
        select(func.max(PublishedMedianRow.retrieved_at))
        .join(SourceRow, SourceRow.id == PublishedMedianRow.source_id)
        .where(SourceRow.code == code)
    )


def worldwide(session: Session, source: SourceRow, day: date) -> Mapping[str, Decimal]:
    row = PublishedMedianRow
    found = session.execute(
        select(row.reference_key, row.amount).where(
            row.source_id == source.id, row.snapshot_on == day, row.area == WORLD
        )
    )
    return {key: amount for key, amount in found}


def save_edition(
    session: Session, source: SourceRow, run_id: int, edition: Edition, rates: RateTable, now: datetime
) -> StoredEdition:
    """Store an edition, or bring the stored one in line with what is published today."""
    known = {
        (row.reference_key, row.area): row
        for row in session.scalars(
            select(PublishedMedianRow).where(
                PublishedMedianRow.source_id == source.id, PublishedMedianRow.snapshot_on == edition.snapshot_on
            )
        )
    }
    added = corrected = 0
    for median in edition.medians:
        key = reference_key(BRAND, median.reference)
        row = known.pop((key, median.area), None)
        if row is None:
            row = PublishedMedianRow(
                source_id=source.id,
                snapshot_on=edition.snapshot_on,
                brand=BRAND,
                reference_key=key,
                area=median.area,
                price_type=PriceType.ASKING.value,
                currency=CURRENCY,
            )
            session.add(row)
            added += 1
        elif (row.amount, row.listings, row.sellers) != (median.amount, median.listings, median.sellers):
            corrected += 1
        # The publisher converted to dollars on the day of the snapshot: that day gives the rate to euros.
        conversion = rates.convert(median.amount, CURRENCY, edition.snapshot_on)
        row.run_id, row.retrieved_at = run_id, now
        row.reference_display, row.model = median.reference, median.model
        row.listings, row.sellers, row.amount = median.listings, median.sellers, median.amount
        row.amount_eur, row.fx_rate, row.fx_rate_date = conversion.amount_eur, conversion.rate, conversion.rate_date
    for row in known.values():
        session.delete(row)
    session.flush()
    return StoredEdition(added=added, corrected=corrected, withdrawn=len(known))


def published_medians(session: Session, sources: Collection[str]) -> list[tuple[str, PublishedMedianRow]]:
    """Every stored value of these sources, oldest snapshot first."""
    row = PublishedMedianRow
    found = session.execute(
        select(SourceRow.code, row)
        .join(row, row.source_id == SourceRow.id)
        .where(SourceRow.code.in_(sorted(sources)))
        .order_by(SourceRow.code, row.brand, row.reference_key, row.snapshot_on, row.area)
    )
    return [(code, median) for code, median in found]
