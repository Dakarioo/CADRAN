"""Statistics of each source, computed only where its contract allows it, and stored by day."""

from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from cadran.analytics.statistics import METHOD_VERSION, PricePoint, StatisticStatus, compute
from cadran.contracts.models import SourceKind
from cadran.contracts.policy import Use, refusal
from cadran.contracts.registry import ContractRegistry
from cadran.models import TRANSACTION_TYPES, UNUSABLE_TYPES, ItemKind, ListingState, PriceType
from cadran.storage.schema import ListingObservationRow, ListingRow, PriceStatisticRow, SourceRow

LONGEST_CHANGE_DAYS = 35


def refresh_statistics(
    session: Session,
    contracts: ContractRegistry,
    now: datetime,
    *,
    run_id: int | None,
    min_listings: int,
    window_days: int,
    transaction_window_days: int,
) -> dict[str, Any]:
    """Recompute the statistics of the day. Those of a source that may no longer be analysed go."""
    as_of = now.date()
    metrics: dict[str, Any] = {"computed": 0, "insufficient_data": 0, "price_points": 0}
    refused: dict[str, str] = {}
    for source in session.scalars(select(SourceRow).where(SourceRow.kind == SourceKind.LISTINGS.value)).all():
        contract = contracts.get(source.code)
        reason = "no contract" if contract is None else refusal(contract, Use.ANALYSE, as_of)
        statement = delete(PriceStatisticRow).where(PriceStatisticRow.source_id == source.id)
        if reason is not None:
            session.execute(statement)
            if session.scalar(select(ListingRow.id).where(ListingRow.source_id == source.id).limit(1)) is not None:
                refused[source.code] = reason
            continue
        session.execute(statement.where(PriceStatisticRow.as_of == as_of))
        for price_type in price_types(session, source.id):
            is_transaction = price_type in TRANSACTION_TYPES
            window = transaction_window_days if is_transaction else window_days
            points = price_points(session, source.id, price_type, as_of, max(window, LONGEST_CHANGE_DAYS))
            statistics = compute(
                points,
                as_of=as_of,
                window_days=window,
                min_listings=min_listings,
                with_changes=not is_transaction,  # each sale happens once: there is nothing to compare
            )
            session.add_all(
                PriceStatisticRow(
                    run_id=run_id,
                    source_id=source.id,
                    as_of=as_of,
                    computed_at=now,
                    method_version=METHOD_VERSION,
                    price_type=price_type.value,
                    **statistic.model_dump(mode="python"),
                )
                for statistic in statistics
            )
            metrics["price_points"] += len(points)
            metrics["computed"] += sum(item.status is StatisticStatus.OK for item in statistics)
            metrics["insufficient_data"] += sum(item.status is not StatisticStatus.OK for item in statistics)
    session.flush()
    return {**metrics, "refused": refused} if refused else metrics


def price_types(session: Session, source_id: int) -> list[PriceType]:
    found = session.scalars(
        select(ListingObservationRow.price_type)
        .join(ListingRow, ListingRow.id == ListingObservationRow.listing_id)
        .where(ListingRow.source_id == source_id)
        .distinct()
    )
    return sorted({PriceType(value) for value in found} - UNUSABLE_TYPES)


def price_points(
    session: Session, source_id: int, price_type: PriceType, as_of: date, depth_days: int
) -> list[PricePoint]:
    """Complete watches of a known brand, with a price in euros. A withdrawn listing is left out.

    Every offer kept here has a reference as well; a sale may lack one.
    """
    observed = ListingObservationRow.observed_on
    # A sale is dated by the sale, not by the day CADRAN read it.
    day = func.coalesce(ListingObservationRow.price_dated_on, observed) if price_type in TRANSACTION_TYPES else observed
    rows = session.execute(
        select(
            ListingRow.id,
            ListingRow.brand,
            ListingRow.collection,
            ListingRow.reference_key,
            ListingRow.category,
            ListingRow.country,
            ListingRow.condition_grade,
            ListingObservationRow.observed_on,
            ListingObservationRow.price_dated_on,
            ListingObservationRow.price_eur,
            ListingObservationRow.price_amount,
            ListingObservationRow.price_currency,
        )
        .join(ListingObservationRow, ListingObservationRow.listing_id == ListingRow.id)
        .where(
            ListingRow.source_id == source_id,
            ListingRow.item_kind == ItemKind.WATCH.value,
            ListingRow.state != ListingState.REMOVED.value,
            ListingRow.brand.is_not(None),
            ListingObservationRow.price_type == price_type.value,
            ListingObservationRow.price_eur.is_not(None),
            day > as_of - timedelta(days=depth_days),
            day <= as_of,
        )
    )
    is_transaction = price_type in TRANSACTION_TYPES
    return [
        PricePoint(
            listing_id=row.id,
            brand=row.brand,
            collection=row.collection,
            reference_key=row.reference_key,
            category=row.category,
            country=row.country,
            condition=row.condition_grade,
            day=(row.price_dated_on or row.observed_on) if is_transaction else row.observed_on,
            price_eur=row.price_eur,
            amount=row.price_amount,
            currency=row.price_currency,
        )
        for row in rows
    ]
