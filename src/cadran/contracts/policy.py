"""Decisions taken from a contract. Pipelines, statistics and exports ask here, nowhere else."""

from collections.abc import Iterable
from datetime import date, timedelta
from enum import StrEnum

from cadran.contracts.models import Permission, PermissionStatus, SourceContract, SourceKind

EXPIRY_WARNING = timedelta(days=30)


class Use(StrEnum):
    COLLECT = "collect"
    """Fetch and store."""
    ANALYSE = "analyse"
    """Feed the statistics tables."""
    PUBLISH_AGGREGATES = "publish_aggregates"
    PUBLISH_RECORDS = "publish_records"
    """Show an individual price with its source."""
    REDISTRIBUTE = "redistribute"
    """Hand over the stored records themselves, for example in a public artefact."""


class ForbiddenUseError(Exception):
    """A use was attempted that the contract does not grant."""


def refusal(contract: SourceContract, use: Use, on: date) -> str | None:
    """Why the use is refused, or ``None`` when every needed permission is granted."""
    if contract.permission_status is not PermissionStatus.GRANTED:
        return f"permission {contract.permission_status.value}"
    if contract.expires_at is not None and contract.expires_at < on:
        return f"contract expired on {contract.expires_at.isoformat()}"
    for name, permission in _needed(contract, use).items():
        if not permission.allows:
            return f"{name} is {permission.value}"
    return None


def is_allowed(contract: SourceContract, use: Use, on: date) -> bool:
    return refusal(contract, use, on) is None


def require(contract: SourceContract, use: Use, on: date) -> None:
    reason = refusal(contract, use, on)
    if reason is not None:
        raise ForbiddenUseError(f"{contract.source_id}: {use.value} refused, {reason}")


def permitted(contracts: Iterable[SourceContract], use: Use, on: date) -> tuple[SourceContract, ...]:
    return tuple(contract for contract in contracts if is_allowed(contract, use, on))


def expires_soon(contract: SourceContract, on: date) -> bool:
    return contract.expires_at is not None and on <= contract.expires_at <= on + EXPIRY_WARNING


def _needed(contract: SourceContract, use: Use) -> dict[str, Permission]:
    """Each use includes the previous ones: what may not be stored may not be analysed."""
    needed = {"storage_allowed": contract.storage_allowed}
    if use is Use.COLLECT:
        return needed
    describes_prices = contract.kind in (SourceKind.LISTINGS, SourceKind.AGGREGATES)
    if use in (Use.ANALYSE, Use.PUBLISH_AGGREGATES) and describes_prices:
        needed["historical_analysis_allowed"] = contract.historical_analysis_allowed
        needed["price_modeling_allowed"] = contract.price_modeling_allowed
    if use is Use.PUBLISH_AGGREGATES:
        needed["public_aggregation_allowed"] = contract.public_aggregation_allowed
    if use is Use.PUBLISH_RECORDS:
        needed["public_display_allowed"] = contract.public_display_allowed
    if use is Use.REDISTRIBUTE:
        needed["redistribution_allowed"] = contract.redistribution_allowed
    return needed
