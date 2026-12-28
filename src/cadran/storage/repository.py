"""Reads and writes. Every write is idempotent and portable (no dialect-specific upsert)."""

import hashlib
from collections.abc import Iterable, Sequence
from datetime import date, datetime, timedelta
from decimal import Decimal

from pydantic import BaseModel, ConfigDict
from sqlalchemy import CursorResult, delete, exists, func, select
from sqlalchemy.orm import Session

from cadran.catalog.models import Watch
from cadran.config.sources import SourcePolicy
from cadran.matching.matcher import MatchResult
from cadran.models import Conversion, ExchangeRate, RawListing
from cadran.normalization.classify import Classification
from cadran.normalization.price import ParsedPrice, PriceStatus
from cadran.normalization.text import words
from cadran.storage.schema import (
    ExchangeRateRow,
    ListingObservationRow,
    ListingRow,
    SourceRow,
    WatchRow,
)


class NormalizedListing(BaseModel):
    """A raw listing with everything the pipeline deduced from it."""

    model_config = ConfigDict(frozen=True)

    raw: RawListing
    price: ParsedPrice
    conversion: Conversion
    classification: Classification
    match: MatchResult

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


def sync_sources(session: Session, policies: Iterable[SourcePolicy]) -> dict[str, SourceRow]:
    rows = {row.code: row for row in session.scalars(select(SourceRow))}
    for policy in policies:
        row = rows.setdefault(policy.code, SourceRow(code=policy.code))
        for field in (
            "name",
            "license",
            "attribution",
            "terms_url",
            "redistribution_allowed",
            "price_modeling_allowed",
            "retention_days",
        ):
            setattr(row, field, getattr(policy, field))
        row.kind, row.status = policy.kind.value, policy.status.value
        session.add(row)
    session.flush()
    return rows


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


def save_listing(
    session: Session, source: SourceRow, run_id: int, listing: NormalizedListing, observed_at: datetime
) -> StoredListing:
    """Create or refresh the listing, then write its single observation of the day."""
    raw, match = listing.raw, listing.match
    row = session.scalar(
        select(ListingRow).where(ListingRow.source_id == source.id, ListingRow.external_id == raw.external_id)
    )
    is_new = row is None
    if row is None:
        row = ListingRow(source_id=source.id, external_id=raw.external_id, first_seen_at=observed_at)
        session.add(row)
    row.last_seen_at = observed_at if is_new else max(row.last_seen_at, observed_at)
    row.url, row.raw_title, row.country, row.listed_at = raw.url, raw.title, raw.country, raw.listed_at
    row.fingerprint = listing.fingerprint
    row.item_kind, row.item_kind_rule = listing.classification.kind.value, listing.classification.rule
    row.watch_id, row.match_status, row.match_method = match.watch_id, match.status.value, match.method.value
    row.match_confidence, row.match_reason = match.confidence, match.reason
    row.match_candidates = list(match.candidates)
    session.flush()

    observed_on = observed_at.date()
    previous = session.scalar(
        select(ListingObservationRow)
        .where(ListingObservationRow.listing_id == row.id, ListingObservationRow.observed_on < observed_on)
        .order_by(ListingObservationRow.observed_on.desc())
        .limit(1)
    )
    observation = session.scalar(
        select(ListingObservationRow).where(
            ListingObservationRow.listing_id == row.id, ListingObservationRow.observed_on == observed_on
        )
    )
    new_observation = observation is None
    if observation is None:
        observation = ListingObservationRow(listing_id=row.id, observed_on=observed_on)
        session.add(observation)
    usable = listing.price.status is not PriceStatus.NOT_POSITIVE
    observation.run_id, observation.observed_at = run_id, observed_at
    observation.raw_price, observation.raw_currency = raw.price_text, raw.currency_text
    observation.raw_condition, observation.price_type = raw.condition_text, raw.price_type.value
    observation.price_status = listing.price.status.value
    observation.price_amount = listing.price.amount if usable else None
    observation.price_currency = listing.price.currency
    observation.price_eur = listing.conversion.amount_eur
    observation.conversion_status = listing.conversion.status.value
    observation.fx_rate, observation.fx_rate_date = listing.conversion.rate, listing.conversion.rate_date
    session.flush()
    return StoredListing(
        listing_id=row.id,
        is_new=is_new,
        new_observation=new_observation,
        previous_price=previous.price_amount if previous else None,
        previous_currency=previous.price_currency if previous else None,
    )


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


def apply_retention(session: Session, now: datetime) -> dict[str, int]:
    """Delete what each source no longer allows to keep; return deleted observations per source."""
    deleted: dict[str, int] = {}
    for source in session.scalars(select(SourceRow).where(SourceRow.retention_days.is_not(None))):
        assert source.retention_days is not None  # noqa: S101 - guaranteed by the query
        limit = now - timedelta(days=source.retention_days)
        own = select(ListingRow.id).where(ListingRow.source_id == source.id)
        result = session.execute(
            delete(ListingObservationRow).where(
                ListingObservationRow.listing_id.in_(own), ListingObservationRow.observed_at < limit
            )
        )
        session.execute(
            delete(ListingRow).where(
                ListingRow.source_id == source.id,
                ListingRow.last_seen_at < limit,
                ~exists().where(ListingObservationRow.listing_id == ListingRow.id),
            )
        )
        if isinstance(result, CursorResult) and result.rowcount:
            deleted[source.code] = result.rowcount
    session.expire_all()
    return deleted
