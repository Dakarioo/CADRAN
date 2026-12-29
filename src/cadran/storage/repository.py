"""Reads and writes. Every write is idempotent and portable (no dialect-specific upsert)."""

import hashlib
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Sequence
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict
from sqlalchemy import CursorResult, Delete, and_, delete, exists, func, select, update
from sqlalchemy.orm import Session

from cadran.catalog.models import Watch
from cadran.contracts.models import SourceContract
from cadran.contracts.registry import ContractRegistry
from cadran.matching.matcher import MATCHER_VERSION, MatchResult
from cadran.models import (
    TRANSACTION_TYPES,
    Conversion,
    EventType,
    ExchangeRate,
    ListingState,
    RawListing,
)
from cadran.normalization.attributes import ConditionGrade, WatchCategory
from cadran.normalization.classify import Classification
from cadran.normalization.price import ParsedPrice, PriceStatus
from cadran.normalization.text import words
from cadran.storage.schema import (
    ExchangeRateRow,
    ListingEventRow,
    ListingObservationRow,
    ListingRow,
    PipelineRunRow,
    PriceStatisticRow,
    ProviderRow,
    PublishedMedianRow,
    QualityIssueRow,
    SourceContractRow,
    SourceRow,
    WatchRow,
)


class ProductIdentity(BaseModel):
    """Which product a listing is about, and who says so."""

    model_config = ConfigDict(frozen=True)

    brand: str
    reference_key: str | None
    """``None`` for a sale whose source names the brand only: enough for a statistic by brand."""
    reference_display: str | None
    collection: str | None
    origin: Literal["catalog", "source"]


class NormalizedListing(BaseModel):
    """A raw listing with everything the pipeline deduced from it."""

    model_config = ConfigDict(frozen=True)

    raw: RawListing
    price: ParsedPrice
    conversion: Conversion
    classification: Classification
    match: MatchResult
    explanation: tuple[str, ...] = ()
    identity: ProductIdentity | None = None
    condition: ConditionGrade | None = None
    category: WatchCategory | None = None

    @property
    def has_reference(self) -> bool:
        return self.identity is not None and self.identity.reference_key is not None

    @property
    def fingerprint(self) -> str:
        """Equal for listings that say the same thing under different identifiers."""
        parts = (
            words(self.raw.title),
            str(self.price.amount),
            str(self.price.currency),
            str(self.raw.country),
        )
        return hashlib.sha256("|".join(parts).encode()).hexdigest()


class StoredListing(BaseModel):
    model_config = ConfigDict(frozen=True)

    listing_id: int
    is_new: bool
    new_observation: bool
    previous_price: Decimal | None
    previous_currency: str | None


class StoredBatch(BaseModel):
    """What one collection changed."""

    model_config = ConfigDict(frozen=True)

    listings: tuple[StoredListing, ...]
    events: dict[str, int]
    expected: int
    """Listings believed to be online before this collection."""
    shrunk: bool
    """Far fewer listings than before: disappearances were not recorded."""


def sync_sources(session: Session, contracts: Iterable[SourceContract], now: datetime) -> dict[str, SourceRow]:
    """Apply the contracts to the database and keep every version that was in force."""
    rows = {row.code: row for row in session.scalars(select(SourceRow))}
    providers = {row.name: row for row in session.scalars(select(ProviderRow))}
    current = {
        row.source_id: row
        for row in session.scalars(select(SourceContractRow).where(SourceContractRow.effective_to.is_(None)))
    }
    for contract in contracts:
        provider = providers.get(contract.provider_name)
        if provider is None:
            provider = providers[contract.provider_name] = ProviderRow(name=contract.provider_name)
        provider.country, provider.url = contract.provider_country, contract.provider_url
        session.add(provider)
        session.flush()

        row = rows.setdefault(contract.source_id, SourceRow(code=contract.source_id))
        row.provider_id, row.name = provider.id, contract.provider_name
        row.kind, row.status = contract.kind.value, contract.audit_status.value
        row.license, row.attribution, row.terms_url = contract.license, contract.attribution, contract.terms_url
        row.redistribution_allowed = contract.redistribution_allowed.allows
        row.price_modeling_allowed = contract.price_modeling_allowed.allows
        row.retention_days = contract.retention_days
        session.add(row)
        session.flush()

        version = current.get(row.id)
        if version is not None and version.content_hash == contract.content_hash:
            continue
        if version is not None:
            version.effective_to = now
        session.add(
            SourceContractRow(
                source_id=row.id,
                content_hash=contract.content_hash,
                permission_status=contract.permission_status.value,
                terms=contract.terms(),
                last_verified_at=contract.last_verified_at,
                expires_at=contract.expires_at,
                effective_from=now,
            )
        )
    session.flush()
    return rows


def source_row(session: Session, code: str) -> SourceRow:
    return session.scalars(select(SourceRow).where(SourceRow.code == code)).one()


def sources_with_data(session: Session) -> tuple[str, ...]:
    """Sources whose records are stored, exchange rates and published medians included."""
    has_listings = exists().where(ListingRow.source_id == SourceRow.id)
    has_rates = exists().where(ExchangeRateRow.source_id == SourceRow.id)
    has_medians = exists().where(PublishedMedianRow.source_id == SourceRow.id)
    held = has_listings | has_rates | has_medians
    return tuple(session.scalars(select(SourceRow.code).where(held).order_by(SourceRow.code)))


def last_collection(session: Session, code: str) -> tuple[datetime, bool] | None:
    """Latest day a source supplied something, and whether it was read with the current matching rules."""
    latest = session.execute(
        select(ListingRow.last_seen_at, ListingRow.matcher_version)
        .join(SourceRow, SourceRow.id == ListingRow.source_id)
        .where(SourceRow.code == code)
        .order_by(ListingRow.last_seen_at.desc())
        .limit(1)
    ).first()
    return None if latest is None else (latest.last_seen_at, latest.matcher_version == MATCHER_VERSION)


def sync_catalog(session: Session, watches: Sequence[Watch]) -> int:
    """Insert or update the references. A reference is never deleted: listings may point to it."""
    for watch in watches:
        session.merge(
            WatchRow(
                watch_id=watch.watch_id,
                brand=watch.brand,
                collection=watch.collection,
                model=watch.model,
                reference_number=watch.reference_number,
                reference_key=watch.reference_key,
                display_name=watch.display_name,
                movement_type=watch.movement_type,
                case_material=watch.case_material,
                case_diameter_mm=None if watch.case_diameter_mm is None else Decimal(str(watch.case_diameter_mm)),
                water_resistance_m=watch.water_resistance_m,
                release_year=watch.release_year,
                discontinued_year=watch.discontinued_year,
                source_url=str(watch.source_url),
                source_verified_at=watch.source_verified_at,
                verification_method=watch.verification_method,
            )
        )
    session.flush()
    return len(watches)


def save_rates(session: Session, source: SourceRow, rates: Sequence[ExchangeRate], now: datetime) -> int:
    """Store the rates and return how many were new. A corrected rate replaces the former one."""
    known = {
        (row.currency, row.rate_date): row
        for row in session.scalars(select(ExchangeRateRow).where(ExchangeRateRow.source_id == source.id))
    }
    added = 0
    for rate in rates:
        row = known.get((rate.currency, rate.rate_date))
        if row is None:
            session.add(
                ExchangeRateRow(
                    source_id=source.id,
                    currency=rate.currency,
                    rate_date=rate.rate_date,
                    rate=rate.rate,
                    retrieved_at=now,
                )
            )
            added += 1
        elif row.rate != rate.rate:
            row.rate, row.retrieved_at = rate.rate, now
    session.flush()
    return added


def load_rates(session: Session) -> list[ExchangeRate]:
    return [
        ExchangeRate(currency=row.currency, rate_date=row.rate_date, rate=row.rate)
        for row in session.scalars(select(ExchangeRateRow))
    ]


def latest_rate_date(session: Session) -> date | None:
    return session.scalar(select(func.max(ExchangeRateRow.rate_date)))


def earliest_rate_date(session: Session) -> date | None:
    return session.scalar(select(func.min(ExchangeRateRow.rate_date)))


def last_success(session: Session, step: str, *, depth: int = 60) -> dict[str, Any] | None:
    """Metrics of the latest successful execution of a step, among the recent runs."""
    for steps in session.scalars(select(PipelineRunRow.steps).order_by(PipelineRunRow.id.desc()).limit(depth)):
        for item in steps:
            if item["name"] == step and item["status"] == "success":
                metrics: dict[str, Any] = item["metrics"]
                return metrics
    return None


def save_batch(
    session: Session,
    source: SourceRow,
    run_id: int,
    listings: Sequence[NormalizedListing],
    observed_at: datetime,
    *,
    complete: bool,
    unreadable: Collection[str] = (),
    min_batch_ratio: float = 0.0,
) -> StoredBatch:
    """Store one collection: listings, their single observation of the day, and what changed.

    ``complete`` tells that the source was read to the end: only then can an absence mean anything.
    ``unreadable`` names listings that were present but invalid. A batch older than what is stored
    completes the history without touching the current state.
    """
    day = observed_at.date()
    known = {
        row.external_id: row for row in session.scalars(select(ListingRow).where(ListingRow.source_id == source.id))
    }
    today = _observations(session, source.id, ListingObservationRow.observed_on == day)
    before = _nearest_observations(session, source.id, day, earlier=True)
    after = _nearest_observations(session, source.id, day, earlier=False)
    recorded = _price_events(session, source.id, {day} | {row.observed_on for row in after.values()})
    is_latest = all(observed_at >= row.last_seen_at for row in known.values())
    # A listing stored before states existed is ``unknown``: it is expected here as well.
    expected = {
        row.external_id
        for row in known.values()
        if row.state in (ListingState.ACTIVE.value, ListingState.UNKNOWN.value)
    }
    events: list[ListingEventRow] = []

    def record(row: ListingRow, event: EventType, at: datetime, **prices: Decimal | str | None) -> None:
        events.append(
            ListingEventRow(listing_id=row.id, run_id=run_id, event_type=event.value, occurred_at=at, **prices)
        )

    entries: list[tuple[ListingRow, NormalizedListing, bool]] = []
    for listing in listings:
        row = known.get(listing.raw.external_id)
        is_new = row is None
        if row is None:
            row = ListingRow(
                source_id=source.id,
                external_id=listing.raw.external_id,
                first_seen_at=observed_at,
                last_seen_at=observed_at,
                state=ListingState.UNKNOWN.value,
            )
            known[listing.raw.external_id] = row
        if is_new or observed_at >= row.last_seen_at:
            _describe(row, listing)
            row.last_seen_at = observed_at
        session.add(row)
        entries.append((row, listing, is_new))
    session.flush()

    stored = []
    for row, listing, is_new in entries:
        if is_new:
            record(row, EventType.FIRST_SEEN, observed_at)
        elif observed_at < row.first_seen_at:
            _move_first_seen(session, row, observed_at)
        if observed_at >= row.last_seen_at and (is_latest or not is_new):
            _change_state(row, _state_of(listing), observed_at, record)

        observation = today.get(row.id)
        is_new_observation = observation is None
        if observation is None:
            observation = ListingObservationRow(listing_id=row.id, observed_on=day)
            session.add(observation)
        _fill_observation(observation, listing, run_id, observed_at)

        previous, following = before.get(row.id), after.get(row.id)
        for earlier, later in ((previous, observation), (observation, following)):
            if later is None:
                continue
            if (former := recorded.pop((row.id, later.observed_on), None)) is not None:
                session.delete(former)
            if earlier is not None and _price_differs(earlier, later):
                record(
                    row,
                    EventType.PRICE_CHANGED,
                    later.observed_at,
                    old_price=earlier.price_amount,
                    new_price=later.price_amount,
                    currency=later.price_currency,
                )
        stored.append(
            StoredListing(
                listing_id=row.id,
                is_new=is_new,
                new_observation=is_new_observation,
                previous_price=previous.price_amount if previous else None,
                previous_currency=previous.price_currency if previous else None,
            )
        )

    shrunk = is_latest and len(listings) < min_batch_ratio * len(expected)
    if complete and is_latest and not shrunk:
        present = {listing.raw.external_id for listing in listings}
        for external_id in sorted(expected - present - set(unreadable)):
            _change_state(known[external_id], ListingState.MISSING, observed_at, record)
    session.add_all(events)
    session.flush()
    counts = Counter(event.event_type for event in events)
    return StoredBatch(
        listings=tuple(stored),
        events=dict(sorted(counts.items())),
        expected=len(expected),
        shrunk=shrunk,
    )


def _describe(row: ListingRow, listing: NormalizedListing) -> None:
    raw, match, identity = listing.raw, listing.match, listing.identity
    row.url, row.raw_title, row.country, row.listed_at = raw.url, raw.title, raw.country, raw.listed_at
    row.category_text, row.fingerprint = raw.category_text, listing.fingerprint
    row.item_kind, row.item_kind_rule = listing.classification.kind.value, listing.classification.rule
    row.watch_id, row.match_status, row.match_method = match.watch_id, match.status.value, match.method.value
    row.match_confidence, row.match_reason = match.confidence, match.reason
    row.match_candidates, row.match_explanation = list(match.candidates), list(listing.explanation)
    row.matcher_version = MATCHER_VERSION
    row.brand = identity.brand if identity else None
    row.collection = identity.collection if identity else None
    row.reference_key = identity.reference_key if identity else None
    row.reference_display = identity.reference_display if identity else None
    row.identity_origin = identity.origin if identity else None
    row.gtin, row.case_diameter_mm, row.category = raw.gtin, raw.case_diameter_mm, listing.category
    row.condition_grade, row.production_year = listing.condition, raw.production_year
    row.has_box, row.has_papers = raw.has_box, raw.has_papers


def _fill_observation(
    observation: ListingObservationRow, listing: NormalizedListing, run_id: int, observed_at: datetime
) -> None:
    raw, price, conversion = listing.raw, listing.price, listing.conversion
    observation.run_id, observation.observed_at = run_id, observed_at
    observation.raw_price, observation.raw_currency = raw.price_text, raw.currency_text
    observation.raw_condition, observation.price_type = raw.condition_text, raw.price_type.value
    observation.price_status = price.status.value
    observation.price_amount = None if price.status is PriceStatus.NOT_POSITIVE else price.amount
    observation.price_currency = price.currency
    observation.price_eur, observation.conversion_status = conversion.amount_eur, conversion.status.value
    observation.fx_rate, observation.fx_rate_date = conversion.rate, conversion.rate_date
    observation.price_dated_on = raw.price_dated_on


def _state_of(listing: NormalizedListing) -> ListingState:
    if listing.raw.status_hint is not None:
        return listing.raw.status_hint
    return ListingState.SOLD if listing.raw.price_type in TRANSACTION_TYPES else ListingState.ACTIVE


_STATE_EVENTS = {
    ListingState.MISSING: EventType.DISAPPEARED,
    ListingState.REMOVED: EventType.REMOVED,
    ListingState.SOLD: EventType.SALE_CONFIRMED,
}


def _change_state(row: ListingRow, state: ListingState, at: datetime, record: Callable[..., None]) -> None:
    if row.state == state.value:
        return
    former = row.state
    row.state, row.state_changed_at = state.value, at
    if state in _STATE_EVENTS:
        record(row, _STATE_EVENTS[state], at)
    elif state is ListingState.ACTIVE and former != ListingState.UNKNOWN.value:
        record(row, EventType.REAPPEARED, at)


def _price_differs(earlier: ListingObservationRow, later: ListingObservationRow) -> bool:
    """Two prices are only compared when they mean the same thing in the same currency."""
    return (
        earlier.price_amount is not None
        and later.price_amount is not None
        and earlier.price_type == later.price_type
        and earlier.price_currency == later.price_currency
        and earlier.price_amount != later.price_amount
    )


def _move_first_seen(session: Session, row: ListingRow, at: datetime) -> None:
    row.first_seen_at = at
    session.execute(
        update(ListingEventRow)
        .where(ListingEventRow.listing_id == row.id, ListingEventRow.event_type == EventType.FIRST_SEEN.value)
        .values(occurred_at=at)
    )


def _observations(session: Session, source_id: int, *conditions: Any) -> dict[int, ListingObservationRow]:
    rows = session.scalars(
        select(ListingObservationRow)
        .join(ListingRow, ListingRow.id == ListingObservationRow.listing_id)
        .where(ListingRow.source_id == source_id, *conditions)
    )
    return {row.listing_id: row for row in rows}


def _nearest_observations(
    session: Session, source_id: int, day: date, *, earlier: bool
) -> dict[int, ListingObservationRow]:
    """The observation of each listing that comes just before, or just after, the given day."""
    column = ListingObservationRow.observed_on
    nearest = (
        select(ListingObservationRow.listing_id, (func.max if earlier else func.min)(column).label("day"))
        .join(ListingRow, ListingRow.id == ListingObservationRow.listing_id)
        .where(ListingRow.source_id == source_id, column < day if earlier else column > day)
        .group_by(ListingObservationRow.listing_id)
        .subquery()
    )
    rows = session.scalars(
        select(ListingObservationRow).join(
            nearest, and_(nearest.c.listing_id == ListingObservationRow.listing_id, nearest.c.day == column)
        )
    )
    return {row.listing_id: row for row in rows}


def _price_events(session: Session, source_id: int, days: Iterable[date]) -> dict[tuple[int, date], ListingEventRow]:
    """Price changes already recorded on these days: a second run replaces them."""
    events = {}
    for day in days:
        start = datetime.combine(day, time.min, tzinfo=UTC)
        rows = session.scalars(
            select(ListingEventRow)
            .join(ListingRow, ListingRow.id == ListingEventRow.listing_id)
            .where(
                ListingRow.source_id == source_id,
                ListingEventRow.event_type == EventType.PRICE_CHANGED.value,
                ListingEventRow.occurred_at >= start,
                ListingEventRow.occurred_at < start + timedelta(days=1),
            )
        )
        events.update({(row.listing_id, day): row for row in rows})
    return events


def delete_listing(session: Session, source_code: str, external_id: str) -> bool:
    """Erase a listing and its history, for example when its source asks for it."""
    row = session.scalar(
        select(ListingRow)
        .join(SourceRow, SourceRow.id == ListingRow.source_id)
        .where(SourceRow.code == source_code, ListingRow.external_id == external_id)
    )
    if row is None:
        return False
    session.delete(row)
    session.flush()
    return True


def purge_source(session: Session, source_code: str) -> int:
    """Erase everything a source supplied, statistics included. Its contracts stay as a record."""
    source = session.scalar(select(SourceRow).where(SourceRow.code == source_code))
    if source is None:
        return 0
    session.execute(delete(PriceStatisticRow).where(PriceStatisticRow.source_id == source.id))
    session.execute(delete(ExchangeRateRow).where(ExchangeRateRow.source_id == source.id))
    count = _deleted(session, delete(ListingRow).where(ListingRow.source_id == source.id))
    count += _deleted(session, delete(PublishedMedianRow).where(PublishedMedianRow.source_id == source.id))
    session.expire_all()
    return count


def apply_retention(session: Session, contracts: ContractRegistry, now: datetime) -> dict[str, int]:
    """Delete what each contract no longer allows to keep; return deleted observations per source.

    The limit also applies to what derives from the records: price events and statistics. When a
    contract stops allowing storage, everything the source supplied goes.
    """
    deleted: dict[str, int] = {}
    for source in session.scalars(select(SourceRow)).all():
        contract = contracts.get(source.code)
        own = select(ListingRow.id).where(ListingRow.source_id == source.id)
        if contract is not None and not contract.storage_allowed.allows:
            count = session.scalar(
                select(func.count()).select_from(ListingObservationRow).where(ListingObservationRow.listing_id.in_(own))
            )
            medians = select(func.count()).where(PublishedMedianRow.source_id == source.id)
            count = (count or 0) + (session.scalar(medians) or 0)
            purge_source(session, source.code)
        elif source.retention_days is not None:
            limit = now - timedelta(days=source.retention_days)
            count = _deleted(
                session,
                delete(ListingObservationRow).where(
                    ListingObservationRow.listing_id.in_(own), ListingObservationRow.observed_at < limit
                ),
            )
            count += _deleted(
                session,
                delete(PublishedMedianRow).where(
                    PublishedMedianRow.source_id == source.id, PublishedMedianRow.snapshot_on < limit.date()
                ),
            )
            session.execute(
                delete(ListingEventRow).where(ListingEventRow.listing_id.in_(own), ListingEventRow.occurred_at < limit)
            )
            session.execute(
                delete(PriceStatisticRow).where(
                    PriceStatisticRow.source_id == source.id, PriceStatisticRow.as_of < limit.date()
                )
            )
            session.execute(
                delete(ListingRow).where(
                    ListingRow.source_id == source.id,
                    ListingRow.last_seen_at < limit,
                    ~exists().where(ListingObservationRow.listing_id == ListingRow.id),
                )
            )
        else:
            continue
        if count:
            deleted[source.code] = count
    session.expire_all()
    return deleted


def forget_old_issues(session: Session, limit: datetime) -> int:
    """Delete the detail of old quality issues. The metrics of each run keep their number by rule."""
    return _deleted(session, delete(QualityIssueRow).where(QualityIssueRow.created_at < limit))


def _deleted(session: Session, statement: Delete) -> int:
    result = session.execute(statement)
    return result.rowcount if isinstance(result, CursorResult) else 0
