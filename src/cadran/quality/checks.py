"""Automated controls. Each one produces issues; none of them corrects data."""

from collections import Counter
from collections.abc import Iterable, Sequence
from datetime import datetime, timedelta
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from cadran.models import UNUSABLE_TYPES, ConversionStatus, ItemKind, RejectedRecord
from cadran.normalization.price import PriceStatus
from cadran.storage.repository import NormalizedListing, StoredBatch, StoredListing


class Severity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class Issue(BaseModel):
    model_config = ConfigDict(frozen=True)

    rule: str
    severity: Severity
    message: str
    source_code: str | None = None
    listing_id: int | None = None


_PRICE_ISSUES = {
    PriceStatus.MISSING: ("price_missing", Severity.WARNING, "prix absent"),
    PriceStatus.UNREADABLE: ("price_unreadable", Severity.WARNING, "prix illisible"),
    PriceStatus.NOT_POSITIVE: ("price_not_positive", Severity.ERROR, "prix nul ou négatif"),
    PriceStatus.AMBIGUOUS_CURRENCY: ("currency_ambiguous", Severity.WARNING, "devise ambiguë"),
    PriceStatus.UNKNOWN_CURRENCY: ("currency_unknown", Severity.ERROR, "devise inconnue"),
}
_CONVERSION_ISSUES = {
    ConversionStatus.MISSING_RATE: ("fx_rate_missing", "aucun taux disponible à cette date"),
    ConversionStatus.STALE_RATE: ("fx_rate_stale", "taux trop ancien, conversion refusée"),
}


def is_usable(listing: NormalizedListing) -> bool:
    """A complete watch, whose reference is known, with a price in euros that means something.

    A running auction is left out: its current bid says nothing about the final price.
    """
    return (
        listing.classification.kind is ItemKind.WATCH
        and listing.identity is not None
        and listing.raw.price_type not in UNUSABLE_TYPES
        and listing.conversion.amount_eur is not None
    )


def check_listing(
    listing: NormalizedListing,
    stored: StoredListing,
    *,
    source_code: str,
    now: datetime,
    price_jump_ratio: float,
) -> list[Issue]:
    issues: list[Issue] = []

    def report(rule: str, severity: Severity, message: str) -> None:
        issues.append(
            Issue(
                rule=rule,
                severity=severity,
                message=message,
                source_code=source_code,
                listing_id=stored.listing_id,
            )
        )

    if listing.price.status in _PRICE_ISSUES:
        report(*_PRICE_ISSUES[listing.price.status])
    if listing.price.assumed_thousands:
        report("price_format_assumed", Severity.INFO, "séparateur unique lu comme séparateur de milliers")
    if listing.conversion.status in _CONVERSION_ISSUES:
        rule, message = _CONVERSION_ISSUES[listing.conversion.status]
        report(rule, Severity.WARNING, message)
    # A few minutes of clock difference with the source are harmless.
    if listing.raw.listed_at is not None and listing.raw.listed_at > now + timedelta(hours=1):
        report("date_in_future", Severity.ERROR, "date de mise en ligne postérieure à l'observation")
    if listing.match.reason in ("brand_conflict", "several_references", "second_reference_not_in_catalog"):
        report("reference_inconsistent", Severity.WARNING, f"référence incohérente : {listing.match.reason}")

    amount, previous = listing.price.amount, stored.previous_price
    if amount and previous and listing.price.currency == stored.previous_currency:
        change = abs(amount - previous) / previous
        if change > Decimal(str(price_jump_ratio)):
            report("price_jump", Severity.WARNING, f"variation de {change:.0%} depuis la dernière observation")
    return issues


def check_batch(
    listings: Sequence[NormalizedListing],
    stored: StoredBatch,
    rejected: Iterable[RejectedRecord],
    *,
    source_code: str,
    max_unmatched_ratio: float,
    truncated: bool = False,
) -> list[Issue]:
    issues = [
        Issue(
            rule="record_rejected",
            severity=Severity.ERROR,
            message=f"{record.external_id or 'sans identifiant'} : {record.reason}",
            source_code=source_code,
        )
        for record in rejected
    ]
    repeated = {key for key, count in Counter(listing.fingerprint for listing in listings).items() if count > 1}
    issues += [
        Issue(
            rule="possible_duplicate",
            severity=Severity.WARNING,
            message="même titre, même prix et même pays qu'une autre annonce",
            source_code=source_code,
            listing_id=saved.listing_id,
        )
        for listing, saved in zip(listings, stored.listings, strict=True)
        if listing.fingerprint in repeated
    ]
    if not listings:
        issues.append(
            Issue(
                rule="no_record",
                severity=Severity.WARNING,
                message="la source a répondu sans aucune annonce",
                source_code=source_code,
            )
        )
    if truncated:
        issues.append(
            Issue(
                rule="collection_truncated",
                severity=Severity.WARNING,
                message="collecte incomplète : quota atteint ou pages restantes",
                source_code=source_code,
            )
        )
    if stored.shrunk:
        issues.append(
            Issue(
                rule="collection_shrunk",
                severity=Severity.ERROR,
                message=f"{len(listings)} annonces reçues pour {stored.expected} attendues : disparitions ignorées",
                source_code=source_code,
            )
        )
    watches = [listing for listing in listings if listing.classification.kind is ItemKind.WATCH]
    unmatched = sum(listing.identity is None for listing in watches)
    if watches and unmatched / len(watches) > max_unmatched_ratio:
        issues.append(
            Issue(
                rule="too_many_unmatched",
                severity=Severity.WARNING,
                message=f"{unmatched} montres sur {len(watches)} sans référence fiable",
                source_code=source_code,
            )
        )
    return issues
