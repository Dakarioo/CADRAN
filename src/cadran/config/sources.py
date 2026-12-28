"""Usage policy of each source.

These rules are applied by the code (activation, retention, export). They summarise
``docs/data_sources/SOURCE_AUDIT.md``: change the audit first, then this file.
"""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class SourceStatus(StrEnum):
    VALIDATED = "VALIDÉ"
    CONDITIONAL = "CONDITIONNEL"
    BLOCKED = "BLOQUÉ"
    REJECTED = "REJETÉ"


class SourceKind(StrEnum):
    LISTINGS = "listings"
    METADATA = "metadata"
    EXCHANGE_RATES = "exchange_rates"


class SourcePolicy(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    code: str
    name: str
    kind: SourceKind
    status: SourceStatus
    base_url: str
    terms_url: str
    license: str
    attribution: str
    redistribution_allowed: bool
    price_modeling_allowed: bool
    retention_days: int | None
    """Days an observation may be kept; ``None`` means no limit is imposed by the source."""


POLICIES: dict[str, SourcePolicy] = {
    policy.code: policy
    for policy in (
        SourcePolicy(
            code="ecb",
            name="Banque centrale européenne, taux de change de référence",
            kind=SourceKind.EXCHANGE_RATES,
            status=SourceStatus.VALIDATED,
            base_url="https://www.ecb.europa.eu/stats/eurofxref/",
            terms_url="https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html",
            license="Réutilisation gratuite avec mention de la source",
            attribution="Source : Banque centrale européenne",
            redistribution_allowed=True,
            price_modeling_allowed=True,
            retention_days=None,
        ),
        SourcePolicy(
            code="wikidata",
            name="Wikidata",
            kind=SourceKind.METADATA,
            status=SourceStatus.VALIDATED,
            base_url="https://query.wikidata.org/",
            terms_url="https://www.wikidata.org/wiki/Wikidata:Licensing",
            license="CC0 1.0",
            attribution="Source : Wikidata (CC0)",
            redistribution_allowed=True,
            price_modeling_allowed=True,
            retention_days=None,
        ),
        SourcePolicy(
            code="ebay",
            name="eBay Browse API",
            kind=SourceKind.LISTINGS,
            status=SourceStatus.CONDITIONAL,
            base_url="https://api.ebay.com/buy/browse/v1/",
            terms_url="https://developer.ebay.com/join/api-license-agreement",
            license="eBay API License Agreement",
            attribution="Source : eBay",
            redistribution_allowed=False,
            price_modeling_allowed=False,
            retention_days=1,
        ),
        SourcePolicy(
            code="partner_feed",
            name="Flux partenaire autorisé (CSV ou JSON)",
            kind=SourceKind.LISTINGS,
            status=SourceStatus.CONDITIONAL,
            base_url="file://data/inbox",
            terms_url="docs/data_sources/SOURCE_AUDIT.md",
            license="Définie par le manifeste de chaque flux",
            attribution="Définie par le manifeste de chaque flux",
            redistribution_allowed=False,
            price_modeling_allowed=False,
            retention_days=365,
        ),
    )
}
