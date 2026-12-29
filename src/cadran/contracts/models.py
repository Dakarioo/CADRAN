"""Machine-readable usage contract of a source.

A contract states what a provider allows, with the evidence that supports it. Being able to read
an endpoint proves nothing: whatever is not explicitly granted counts as refused.
"""

import hashlib
import json
from datetime import date
from enum import StrEnum
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from cadran.models import PriceType


class Permission(StrEnum):
    GRANTED = "granted"
    DENIED = "denied"
    UNKNOWN = "unknown"

    @property
    def allows(self) -> bool:
        return self is Permission.GRANTED


class PermissionStatus(StrEnum):
    GRANTED = "granted"
    PENDING = "pending"
    """Asked for, no written answer yet."""
    NOT_REQUESTED = "not_requested"
    DENIED = "denied"


class SourceKind(StrEnum):
    LISTINGS = "listings"
    AGGREGATES = "aggregates"
    """Medians computed and published by a third party: CADRAN never sees the listings behind them."""
    METADATA = "metadata"
    EXCHANGE_RATES = "exchange_rates"


class AccessMethod(StrEnum):
    OPEN_FILE = "open_file"
    PUBLIC_API = "public_api"
    AUTHENTICATED_API = "authenticated_api"
    PARTNER_FEED = "partner_feed"
    NONE = "none"


class AuditStatus(StrEnum):
    VALIDATED = "VALIDÉ"
    CONDITIONAL = "CONDITIONNEL"
    BLOCKED = "BLOQUÉ"
    REJECTED = "REJETÉ"


class Evidence(BaseModel):
    """Where a permission, or a refusal, was read."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    statement: str = Field(min_length=1)
    location: str = Field(min_length=1)
    read_on: date
    method: str = Field(pattern=r"^(direct|search_index|written_agreement|synthetic)$")


class Archive(BaseModel):
    """A dated earlier edition published by the provider under the same licence."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    published_on: date
    url: str


class SourceContract(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    source_id: str = Field(pattern=r"^[a-z0-9]+(?:[_-][a-z0-9]+)*$", max_length=40)
    provider_name: str = Field(min_length=1, max_length=160)
    provider_country: str | None = None
    provider_url: str
    kind: SourceKind
    audit_status: AuditStatus
    access_method: AccessMethod
    access_url: str
    archives: tuple[Archive, ...] = ()

    permission_status: PermissionStatus = PermissionStatus.NOT_REQUESTED
    permission_evidence: tuple[Evidence, ...] = ()
    license: str = Field(min_length=1, max_length=160)
    terms_url: str

    allowed_fields: tuple[str, ...] = ()
    price_types: tuple[PriceType, ...] = ()
    coverage_limits: str | None = None
    """What the source leaves out by construction. Every statistic drawn from it repeats this sentence."""
    storage_allowed: Permission = Permission.UNKNOWN
    retention_days: int | None = Field(ge=0)
    """Days an observation may be kept. ``null`` states that the provider sets no limit."""
    historical_analysis_allowed: Permission = Permission.UNKNOWN
    price_modeling_allowed: Permission = Permission.UNKNOWN
    public_aggregation_allowed: Permission = Permission.UNKNOWN
    public_display_allowed: Permission = Permission.UNKNOWN
    redistribution_allowed: Permission = Permission.UNKNOWN
    commercial_use_allowed: Permission = Permission.UNKNOWN
    attribution_required: bool = True
    attribution: str = Field(min_length=1, max_length=200)

    refresh_interval_days: int = Field(default=1, ge=1)
    last_verified_at: date
    expires_at: date | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def _supported_by_evidence(self) -> Self:
        if self.permission_status is PermissionStatus.GRANTED and not self.permission_evidence:
            raise ValueError(f"{self.source_id}: a granted permission needs evidence")
        if self.permission_status is not PermissionStatus.GRANTED and self.storage_allowed.allows:
            raise ValueError(f"{self.source_id}: storage cannot be allowed before the permission is granted")
        if self.redistribution_allowed.allows and not self.public_display_allowed.allows:
            raise ValueError(f"{self.source_id}: redistribution implies public display")
        return self

    @property
    def content_hash(self) -> str:
        """Changes whenever a term changes: this is what versions the contract in the database."""
        return hashlib.sha256(json.dumps(self.terms(), sort_keys=True).encode()).hexdigest()

    def terms(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
