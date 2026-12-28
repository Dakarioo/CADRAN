"""Public exports for a static site: aggregates, open list prices, freshness and pipeline status.

Every file has the same envelope: when it was generated, how old the data is, what it covers, where
it comes from, what the prices mean. A file with nothing to publish says so; it is never filled in.
Contracts are read again here: a permission withdrawn after the collection is respected.
"""

import csv
import hashlib
import io
from collections.abc import Iterable, Sequence
from datetime import date, datetime, timedelta
from decimal import Decimal
from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cadran.analytics.statistics import ScopeType, StatisticStatus
from cadran.catalog.models import Catalog
from cadran.contracts.models import SourceContract, SourceKind
from cadran.contracts.policy import Use, is_allowed
from cadran.contracts.registry import ContractRegistry
from cadran.labels import PRICE_TYPES
from cadran.models import UNUSABLE_TYPES, DataOrigin, ListingState, PriceType
from cadran.monitoring.health import HealthReport
from cadran.storage.database import ensure_origin
from cadran.storage.schema import (
    ExchangeRateRow,
    ListingObservationRow,
    ListingRow,
    PriceStatisticRow,
    PublicationRow,
    SourceRow,
)

SCHEMA_VERSION = "1"
_ANALYSIS_WARNING = (
    "Statistiques descriptives calculées source par source et par nature de prix, sans mélange. "
    "Elles décrivent les montres relevées, pas l'ensemble du marché, et ne sont pas une estimation de valeur."
)
_REFERENCE_WARNING = (
    "Prix de montres neuves relevés par la source citée. Ce ne sont ni des prix de vente conclue, ni des cotes "
    "d'occasion. Une référence sans prix autorisé est indiquée comme indisponible."
)
_TECHNICAL_WARNING = "Information technique : une exécution réussie ne signifie pas qu'un prix a été collecté."


class Availability(StrEnum):
    AVAILABLE = "available"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"


class PublicSource(BaseModel):
    model_config = ConfigDict(frozen=True)

    source_id: str
    provider: str
    license: str
    attribution: str
    terms_url: str


class Envelope(BaseModel):
    model_config = ConfigDict(frozen=True)

    schema_version: str = SCHEMA_VERSION
    name: str
    data_origin: DataOrigin
    generated_at: datetime
    data_as_of: date | None
    status: Availability
    perimeter: str
    price_nature: dict[str, str]
    observations: int
    sources: tuple[PublicSource, ...]
    warning: str
    data: Any


def build_exports(
    session: Session,
    contracts: ContractRegistry,
    catalog: Catalog,
    health: HealthReport,
    now: datetime,
    *,
    origin: DataOrigin,
    max_age_days: int,
) -> dict[str, Envelope]:
    ensure_origin(session, origin)
    common = {"data_origin": origin, "generated_at": now.replace(microsecond=0)}
    statistics = _publishable_statistics(session, contracts, now.date(), max_age_days)
    overall = [item for item in statistics if item["scope_type"] == ScopeType.ALL]
    detail = [item for item in statistics if item["scope_type"] in (ScopeType.BRAND, ScopeType.MODEL)]
    references = _reference_prices(session, contracts, catalog, statistics, now.date(), max_age_days)
    prices = [price for reference in references for price in reference["prices"]]
    priced = sum(bool(reference["prices"]) for reference in references)

    return {
        "market_overview": Envelope(
            name="market_overview",
            perimeter="Montres complètes dont la marque et la référence sont connues, une ligne par source et par "
            "nature de prix",
            warning=_ANALYSIS_WARNING,
            **common,
            **_provenance(contracts, overall, sum(item["observations"] for item in overall)),
            data=[_without(item, "scope_type", "scope_key") for item in overall],
        ),
        "brands_summary": Envelope(
            name="brands_summary",
            perimeter="Mêmes montres, par marque puis par collection lorsque la source la donne",
            warning=_ANALYSIS_WARNING,
            **common,
            **_provenance(contracts, detail, sum(item["observations"] for item in overall)),
            data={
                "brands": [_named(item) for item in detail if item["scope_type"] == ScopeType.BRAND],
                "models": [
                    _named(item)
                    for item in detail
                    if item["scope_type"] == ScopeType.MODEL and item["status"] == StatisticStatus.OK
                ],
            },
        ),
        "reference_prices": Envelope(
            name="reference_prices",
            perimeter=f"Les {len(references)} références du catalogue pilote CADRAN, dont {priced} avec un prix",
            warning=_REFERENCE_WARNING,
            **common,
            **{
                **_provenance(contracts, prices, len(prices)),
                "status": _availability(priced, len(references)),
            },
            data=references,
        ),
        "data_freshness": _freshness(session, contracts, common),
        "pipeline_status": Envelope(
            name="pipeline_status",
            perimeter="Toutes les sources connues, y compris celles qui restent fermées",
            warning=_TECHNICAL_WARNING,
            **common,
            data_as_of=health.last_run_at.date() if health.last_run_at else None,
            status=Availability.AVAILABLE if health.last_run_at else Availability.UNAVAILABLE,
            price_nature={},
            observations=sum(source.observations for source in health.sources),
            sources=(),
            data=health.public(),
        ),
    }


def write_exports(session: Session, exports: dict[str, Envelope], directory: Path, now: datetime) -> dict[str, str]:
    """Write each file whole or not at all, and keep the checksum of what was published."""
    directory.mkdir(parents=True, exist_ok=True)
    contents = {f"{name}.json": envelope.model_dump_json(indent=2) + "\n" for name, envelope in exports.items()}
    contents["brands_summary.csv"] = _csv(_flat_statistics(exports["brands_summary"]))
    contents["reference_prices.csv"] = _csv(_flat_references(exports["reference_prices"]))
    checksums = {}
    for name, content in contents.items():
        payload = content.encode("utf-8")
        temporary = directory / f"{name}.tmp"
        temporary.write_bytes(payload)
        temporary.replace(directory / name)
        checksums[name] = hashlib.sha256(payload).hexdigest()
    session.add(PublicationRow(published_at=now, data_as_of=exports["market_overview"].data_as_of, files=checksums))
    session.commit()
    return checksums


def _publishable_statistics(
    session: Session, contracts: ContractRegistry, today: date, max_age_days: int
) -> list[dict[str, Any]]:
    """Latest statistics of each source whose contract allows publishing aggregates."""
    latest = (
        select(PriceStatisticRow.source_id, func.max(PriceStatisticRow.as_of).label("as_of"))
        .where(PriceStatisticRow.as_of > today - timedelta(days=max_age_days), PriceStatisticRow.as_of <= today)
        .group_by(PriceStatisticRow.source_id)
        .subquery()
    )
    rows = session.execute(
        select(SourceRow.code, PriceStatisticRow)
        .join(SourceRow, SourceRow.id == PriceStatisticRow.source_id)
        .join(latest, (latest.c.source_id == PriceStatisticRow.source_id) & (latest.c.as_of == PriceStatisticRow.as_of))
        .order_by(
            SourceRow.code, PriceStatisticRow.price_type, PriceStatisticRow.scope_type, PriceStatisticRow.scope_key
        )
    ).all()
    return [
        {
            "source_id": code,
            "price_type": row.price_type,
            "scope_type": row.scope_type,
            "scope_key": row.scope_key,
            "status": row.status,
            "as_of": row.as_of,
            "computed_at": row.computed_at,
            "last_observed_on": row.last_observed_on,
            "window_days": row.window_days,
            "method_version": row.method_version,
            "listings": row.listings,
            "references": row.references,
            "observations": row.observations,
            **{
                name: _number(getattr(row, name))
                for name in ("min_eur", "q1_eur", "median_eur", "q3_eur", "max_eur", "iqr_eur")
            },
            "change_7d": _number(row.change_7d),
            "change_7d_listings": row.change_7d_listings,
            "change_30d": _number(row.change_30d),
            "change_30d_listings": row.change_30d_listings,
        }
        for code, row in rows
        if _may(contracts, code, Use.PUBLISH_AGGREGATES, today)
    ]


def _reference_prices(
    session: Session,
    contracts: ContractRegistry,
    catalog: Catalog,
    statistics: Iterable[dict[str, Any]],
    today: date,
    max_age_days: int,
) -> list[dict[str, Any]]:
    rows = session.execute(
        select(SourceRow.code, ListingRow, ListingObservationRow)
        .join(ListingRow, ListingRow.source_id == SourceRow.id)
        .join(ListingObservationRow, ListingObservationRow.listing_id == ListingRow.id)
        .where(
            ListingRow.identity_origin == "catalog",
            ListingRow.state == ListingState.ACTIVE.value,
            ListingObservationRow.price_eur.is_not(None),
            ListingObservationRow.price_type.not_in(sorted(UNUSABLE_TYPES)),
            ListingObservationRow.observed_on > today - timedelta(days=max_age_days),
        )
        .order_by(ListingObservationRow.observed_on)
    )
    individual: dict[str, dict[int, dict[str, Any]]] = {}
    for code, listing, observation in rows:
        if not _may(contracts, code, Use.PUBLISH_RECORDS, today):
            continue
        individual.setdefault(f"{listing.brand}|{listing.reference_key}", {})[listing.id] = {
            "source_id": code,
            "price_type": observation.price_type,
            "price_label": PRICE_TYPES[PriceType(observation.price_type)],
            "amount": _number(observation.price_amount),
            "currency": observation.price_currency,
            "price_eur": _number(observation.price_eur),
            "price_dated_on": observation.price_dated_on,
            "observed_on": observation.observed_on,
            "url": listing.url,
        }
    aggregated: dict[str, list[dict[str, Any]]] = {}
    for item in statistics:
        if item["scope_type"] == ScopeType.REFERENCE:
            aggregated.setdefault(item["scope_key"], []).append(_without(item, "scope_type", "scope_key"))
    references = []
    for watch in catalog.watches:
        key = f"{watch.brand}|{watch.reference_key}"
        prices, summary = list(individual.get(key, {}).values()), aggregated.get(key, [])
        references.append(
            {
                "watch_id": watch.watch_id,
                "brand": watch.brand,
                "collection": watch.collection,
                "model": watch.model,
                "reference": watch.reference_number,
                "status": Availability.AVAILABLE if prices or summary else Availability.UNAVAILABLE,
                "prices": prices,
                "statistics": summary,
            }
        )
    return references


def _freshness(session: Session, contracts: ContractRegistry, common: dict[str, Any]) -> Envelope:
    today = common["generated_at"].date()
    rows = session.execute(
        select(
            SourceRow.code,
            func.min(ListingObservationRow.observed_on),
            func.max(ListingObservationRow.observed_on),
            func.count(ListingObservationRow.id),
        )
        .join(ListingRow, ListingRow.source_id == SourceRow.id)
        .join(ListingObservationRow, ListingObservationRow.listing_id == ListingRow.id)
        .group_by(SourceRow.code)
    )
    series = {code: (first, last, count) for code, first, last, count in rows}
    rate_range = session.execute(
        select(func.min(ExchangeRateRow.rate_date), func.max(ExchangeRateRow.rate_date), func.count(ExchangeRateRow.id))
    ).one()
    if rate_range[1] is not None and "ecb" in contracts:
        series["ecb"] = (rate_range[0], rate_range[1], rate_range[2])
    data = [
        {
            "source_id": code,
            "kind": contracts[code].kind,
            "first_day": first,
            "last_day": last,
            "age_days": (today - last).days,
            "observations": count,
        }
        for code, (first, last, count) in sorted(series.items())
        if _may(contracts, code, Use.PUBLISH_AGGREGATES, today)
    ]
    return Envelope(
        name="data_freshness",
        perimeter="Sources qui ont fourni des données et dont le contrat autorise la publication de mesures agrégées",
        warning=_TECHNICAL_WARNING,
        **common,
        data_as_of=max((item["last_day"] for item in data), default=None),
        status=Availability.AVAILABLE if data else Availability.UNAVAILABLE,
        price_nature={},
        observations=sum(item["observations"] for item in data),
        sources=_public_sources(contracts, (item["source_id"] for item in data)),
        data=data,
    )


def _provenance(contracts: ContractRegistry, items: Sequence[dict[str, Any]], observations: int) -> dict[str, Any]:
    days = [item.get("last_observed_on") or item.get("observed_on") for item in items]
    usable = sum(item.get("status", StatisticStatus.OK) == StatisticStatus.OK for item in items)
    return {
        "data_as_of": max((day for day in days if day), default=None),
        "status": _availability(usable, len(items)),
        "price_nature": {
            kind: PRICE_TYPES[PriceType(kind)] for kind in sorted({str(item["price_type"]) for item in items})
        },
        "observations": observations,
        "sources": _public_sources(contracts, (item["source_id"] for item in items)),
    }


def _availability(usable: int, total: int) -> Availability:
    if not usable:
        return Availability.UNAVAILABLE
    return Availability.AVAILABLE if usable == total else Availability.PARTIAL


def _public_sources(contracts: ContractRegistry, codes: Iterable[str]) -> tuple[PublicSource, ...]:
    def described(contract: SourceContract) -> PublicSource:
        return PublicSource(
            source_id=contract.source_id,
            provider=contract.provider_name,
            license=contract.license,
            attribution=contract.attribution,
            terms_url=contract.terms_url,
        )

    return tuple(described(contracts[code]) for code in sorted(set(codes)))


def _may(contracts: ContractRegistry, code: str, use: Use, today: date) -> bool:
    contract = contracts.get(code)
    return contract is not None and is_allowed(contract, use, today)


def _named(item: dict[str, Any]) -> dict[str, Any]:
    brand, _, collection = str(item["scope_key"]).partition("|")
    name = {"brand": brand, "collection": collection} if item["scope_type"] == ScopeType.MODEL else {"brand": brand}
    return {**name, **_without(item, "scope_type", "scope_key")}


def _flat_statistics(envelope: Envelope) -> list[dict[str, Any]]:
    attributions = {source.source_id: source.attribution for source in envelope.sources}
    return [
        {"level": level, "brand": row["brand"], "collection": row.get("collection"), **row}
        | {"attribution": attributions[row["source_id"]]}
        for level, rows in (("brand", envelope.data["brands"]), ("model", envelope.data["models"]))
        for row in rows
    ]


def _flat_references(envelope: Envelope) -> list[dict[str, Any]]:
    attributions = {source.source_id: source.attribution for source in envelope.sources}
    rows = []
    for reference in envelope.data:
        identity = _without(reference, "prices", "statistics")
        rows += [
            {**identity, **price, "attribution": attributions[price["source_id"]]} for price in reference["prices"]
        ] or [identity]
    return sorted(rows, key=lambda row: "price_eur" not in row)  # priced rows first: they carry every column


def _csv(rows: list[dict[str, Any]]) -> str:
    stream = io.StringIO(newline="")
    columns = list(dict.fromkeys(column for row in rows for column in row))
    writer = csv.DictWriter(stream, columns or ["status"], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def _without(item: dict[str, Any], *names: str) -> dict[str, Any]:
    return {key: value for key, value in item.items() if key not in names}


def _number(value: Decimal | None) -> float | None:
    return None if value is None else float(value)


def aggregates_allowed(contracts: Iterable[SourceContract], today: date) -> tuple[str, ...]:
    """Price sources whose statistics may be published."""
    return tuple(
        contract.source_id
        for contract in contracts
        if contract.kind is SourceKind.LISTINGS and is_allowed(contract, Use.PUBLISH_AGGREGATES, today)
    )
