"""Build the public files: aggregates, open prices, history, coverage, freshness and pipeline status.

A file with nothing to publish says so; it is never filled in. Contracts are read again here: a permission
withdrawn after the collection is respected. A partner is named only once it accepts published aggregates.
"""

from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cadran.analytics.comparison import Comparison, compare_new_watches, summary
from cadran.analytics.coverage import coverage_snapshot, identities_by_source, overlaps, source_coverage
from cadran.analytics.engine import price_points, price_types
from cadran.analytics.index import constant_index
from cadran.analytics.statistics import ScopeType, StatisticStatus
from cadran.catalog.models import Catalog
from cadran.collectors.published_medians.collector import WORLD
from cadran.config.settings import Settings
from cadran.contracts.models import SourceContract, SourceKind
from cadran.contracts.policy import Use, is_allowed, refusal
from cadran.contracts.registry import PARTNER_PREFIX, ContractRegistry
from cadran.exports.models import (
    AreaMedian,
    Availability,
    BrandsSummary,
    BrandsSummaryData,
    BrandStatistic,
    ClosedSource,
    ComparedPrice,
    ComparedReference,
    ComparedSources,
    CoveredSource,
    DataFreshness,
    Envelope,
    FreshSource,
    GroupStatistic,
    IndexValue,
    MarketOverview,
    MarketOverviewData,
    MedianPoint,
    ModelStatistic,
    PipelineStatus,
    PipelineStatusData,
    PriceComparison,
    PriceComparisonData,
    PriceHistory,
    PriceHistoryData,
    PriceSeries,
    PublicIndex,
    PublicPersistence,
    PublicSource,
    PublicSourceState,
    PublicStatistic,
    RecordedPoint,
    RecordedPrice,
    ReferencePrice,
    ReferencePrices,
    ReferenceSeries,
    SecondHandMarket,
    SecondHandMarketData,
    SecondHandReference,
    SeriesPoint,
    SourceCoverage,
    SourceCoverageData,
    SourceOverlap,
    Totals,
)
from cadran.labels import PRICE_TYPES, PUBLISHED_MEDIAN
from cadran.models import TRANSACTION_TYPES, UNUSABLE_TYPES, DataOrigin, ListingState, PriceType
from cadran.monitoring.health import measure_health
from cadran.monitoring.reliability import measure_reliability
from cadran.quality.freshness import measure_freshness
from cadran.storage.database import ensure_origin
from cadran.storage.medians import published_medians
from cadran.storage.schema import (
    ExchangeRateRow,
    ListingObservationRow,
    ListingRow,
    PriceStatisticRow,
    PublishedMedianRow,
    SourceRow,
)

INDEX_DEPTH_DAYS = 400
RELIABILITY_DAYS = 30

_ANALYSIS_WARNING = (
    "Statistiques descriptives calculées source par source et par nature de prix, sans mélange. "
    "Elles décrivent les montres relevées, pas l'ensemble du marché, et ne sont pas une estimation de valeur."
)
_REFERENCE_WARNING = (
    "Prix relevés par la source citée, avec leur nature. Un prix conseillé ou affiché concerne une montre neuve : "
    "ce n'est ni une vente conclue, ni une cote d'occasion. Une référence sans prix autorisé est indiquée comme telle."
)
_HISTORY_WARNING = (
    "Une médiane peut varier parce que l'assortiment de la source change, sans qu'aucun prix ait bougé. "
    "Seul l'indice à composition constante isole les prix, et il n'est publié que si ses conditions sont réunies."
)
_COMPARISON_WARNING = (
    "Écart entre un prix public conseillé et un prix affiché, tous deux pour une montre neuve. "
    "Ce n'est ni une décote d'occasion, ni un rendement, ni une occasion d'achat."
)
_SECOND_HAND_WARNING = (
    "Prix demandés par des marchands, pas des ventes conclues : un vendeur peut accepter moins. La médiane est "
    "calculée par son éditeur sur des montres d'occasion dont l'état, la boîte et les papiers varient. Ce n'est pas "
    "une cote."
)
_TECHNICAL_WARNING = "Information technique : une exécution réussie ne signifie pas qu'un prix a été collecté."

_STATISTICS_METHOD = (
    "Unité : l'annonce, représentée par sa dernière observation de la fenêtre. Quartiles par interpolation linéaire, "
    "bornes incluses. Dispersion : écart interquartile divisé par la médiane. Aucune valeur sous le seuil de "
    "{threshold} annonces."
)


class _Builder:
    """What every file needs: the contracts as they stand today and the age of each source."""

    def __init__(
        self,
        session: Session,
        contracts: ContractRegistry,
        catalog: Catalog,
        settings: Settings,
        now: datetime,
        origin: DataOrigin,
    ) -> None:
        self.session = session
        self.contracts = contracts
        self.catalog = catalog
        self.settings = settings
        self.now = now
        self.today = now.date()
        self.origin = origin
        self.stale = {
            "ecb" if item.subject == "exchange_rates" else item.subject.partition(":")[2]
            for item in measure_freshness(
                session,
                contracts,
                now,
                fx_max_age_days=settings.fx_max_age_days,
                listings_max_age_hours=settings.listings_max_age_hours,
            )
            if not item.is_fresh
        }
        self.aggregated = self._allowed(Use.PUBLISH_AGGREGATES)
        self.displayed = self._allowed(Use.PUBLISH_RECORDS)
        self.published = self._allowed(Use.PUBLISH_AGGREGATES, SourceKind.AGGREGATES)
        self.statistics = self._statistics()

    def _allowed(self, use: Use, kind: SourceKind = SourceKind.LISTINGS) -> frozenset[str]:
        return frozenset(
            contract.source_id
            for contract in self.contracts.values()
            if contract.kind is kind and is_allowed(contract, use, self.today)
        )

    def state(self, code: str, *, has_value: bool = True) -> Availability:
        if not has_value:
            return Availability.INSUFFICIENT_DATA
        if code in self.stale:
            return Availability.STALE
        return Availability.PARTIAL if self.contracts[code].coverage_limits else Availability.AVAILABLE

    def envelope(
        self, *, codes: Iterable[str], price_kinds: Iterable[str], days: Iterable[date | None], **changes: Any
    ) -> dict[str, Any]:
        used = sorted(set(codes))
        limits = [(code, self.contracts[code].coverage_limits) for code in used]
        return {
            "data_origin": self.origin,
            "generated_at": self.now.replace(microsecond=0),
            "data_as_of": max((day for day in days if day), default=None),
            "price_nature": {kind: PRICE_TYPES[PriceType(kind)] for kind in sorted(set(price_kinds))},
            "sources": tuple(_public_source(self.contracts[code]) for code in used),
            "restrictions": tuple(f"{code} : {text}" for code, text in limits if text),
            **changes,
        }

    # --- Statistics

    def _statistics(self) -> list[tuple[str, PriceStatisticRow]]:
        """Latest statistics of each source whose contract allows publishing aggregates."""
        row = PriceStatisticRow
        oldest = self.today - timedelta(days=self.settings.stats_window_days)
        latest = (
            select(row.source_id, func.max(row.as_of).label("as_of"))
            .where(row.as_of > oldest, row.as_of <= self.today)
            .group_by(row.source_id)
            .subquery()
        )
        found = self.session.execute(
            select(SourceRow.code, row)
            .join(SourceRow, SourceRow.id == row.source_id)
            .join(latest, (latest.c.source_id == row.source_id) & (latest.c.as_of == row.as_of))
            .where(SourceRow.code.in_(sorted(self.aggregated)))
            .order_by(SourceRow.code, row.price_type, row.scope_type, row.scope_key)
        )
        return [(code, statistic) for code, statistic in found]

    def scope(self, scope: ScopeType, *, with_value: bool = False) -> list[tuple[str, PriceStatisticRow]]:
        return [
            (code, row)
            for code, row in self.statistics
            if row.scope_type == scope.value and (not with_value or row.status == StatisticStatus.OK.value)
        ]

    def statistic(self, code: str, row: PriceStatisticRow) -> dict[str, Any]:
        return {
            "source_id": code,
            "price_type": row.price_type,
            "status": self.state(code, has_value=row.status == StatisticStatus.OK.value),
            "as_of": row.as_of,
            "last_observed_on": row.last_observed_on,
            "window_days": row.window_days,
            "method_version": row.method_version,
            "listings": row.listings,
            "references": row.references,
            "observations": row.observations,
            **{f"{name}_eur": _number(getattr(row, f"{name}_eur")) for name in _VALUES},
            "dispersion": _number(row.dispersion),
            "change_7d": _number(row.change_7d),
            "change_7d_listings": row.change_7d_listings,
            "change_30d": _number(row.change_30d),
            "change_30d_listings": row.change_30d_listings,
        }

    def statistics_envelope(self, rows: Sequence[tuple[str, PriceStatisticRow]], observations: int) -> dict[str, Any]:
        return self.envelope(
            codes=(code for code, _ in rows),
            price_kinds=(row.price_type for _, row in rows),
            days=(row.last_observed_on for _, row in rows),
            status=_combined([self.statistic(code, row)["status"] for code, row in rows]),
            observations=observations,
            methodology=_STATISTICS_METHOD.format(threshold=self.settings.stats_min_listings),
            warning=_ANALYSIS_WARNING,
        )

    def market_overview(self) -> MarketOverview:
        overall = self.scope(ScopeType.ALL)

        def groups(scope: ScopeType) -> tuple[GroupStatistic, ...]:
            return tuple(
                GroupStatistic(group=row.scope_key, **self.statistic(code, row)) for code, row in self.scope(scope)
            )

        counts = coverage_snapshot(self.session, self.aggregated)
        priced = sum(item.priced for item in source_coverage(self.session) if item.source_id in self.aggregated)
        return MarketOverview(
            **self.statistics_envelope(overall, sum(row.observations for _, row in overall)),
            perimeter="Montres complètes de marque et de référence connues, une ligne par source et par nature de "
            "prix. Une vente documentée peut n'avoir que sa marque",
            data=MarketOverviewData(
                totals=Totals(**counts, priced_watches=priced),
                statistics=tuple(PublicStatistic(**self.statistic(code, row)) for code, row in overall),
                categories=groups(ScopeType.CATEGORY),
                countries=groups(ScopeType.COUNTRY),
                conditions=groups(ScopeType.CONDITION),
            ),
        )

    def brands_summary(self) -> BrandsSummary:
        brands, models = self.scope(ScopeType.BRAND), self.scope(ScopeType.MODEL, with_value=True)
        return BrandsSummary(
            **self.statistics_envelope([*brands, *models], sum(row.observations for _, row in brands)),
            perimeter="Mêmes montres, par marque puis par collection lorsque la source la donne",
            data=BrandsSummaryData(
                brands=tuple(BrandStatistic(brand=row.scope_key, **self.statistic(code, row)) for code, row in brands),
                models=tuple(
                    ModelStatistic(
                        brand=row.scope_key.partition("|")[0],
                        collection=row.scope_key.partition("|")[2],
                        **self.statistic(code, row),
                    )
                    for code, row in models
                ),
            ),
        )

    # --- Individual prices

    def recorded(self) -> dict[str, list[tuple[str, ListingRow, ListingObservationRow]]]:
        """Every displayable observation of the references of the verified catalogue, oldest first."""
        rows = self.session.execute(
            select(SourceRow.code, ListingRow, ListingObservationRow)
            .join(ListingRow, ListingRow.source_id == SourceRow.id)
            .join(ListingObservationRow, ListingObservationRow.listing_id == ListingRow.id)
            .where(
                SourceRow.code.in_(sorted(self.displayed)),
                ListingRow.watch_id.is_not(None),
                ListingRow.identity_origin == "catalog",
                ListingRow.state != ListingState.REMOVED.value,
                ListingObservationRow.price_eur.is_not(None),
                ListingObservationRow.price_type.not_in(sorted(UNUSABLE_TYPES)),
            )
            .order_by(ListingObservationRow.observed_on, ListingRow.id)
        )
        found: dict[str, list[tuple[str, ListingRow, ListingObservationRow]]] = defaultdict(list)
        for code, listing, observation in rows:
            found[listing.watch_id or ""].append((code, listing, observation))
        return found

    def reference_prices(
        self, recorded: Mapping[str, list[tuple[str, ListingRow, ListingObservationRow]]]
    ) -> ReferencePrices:
        summaries: dict[str, list[PublicStatistic]] = defaultdict(list)
        for code, row in self.scope(ScopeType.REFERENCE):
            summaries[row.scope_key].append(PublicStatistic(**self.statistic(code, row)))
        oldest = self.today - timedelta(days=self.settings.stats_window_days)
        references = []
        for watch in self.catalog.watches:
            latest = {
                listing.id: _recorded_price(code, listing, observation)
                for code, listing, observation in recorded.get(watch.watch_id, ())
                if observation.observed_on > oldest and listing.state == ListingState.ACTIVE.value
            }
            statistics = tuple(summaries.get(f"{watch.brand}|{watch.reference_key}", ()))
            references.append(
                ReferencePrice(
                    watch_id=watch.watch_id,
                    brand=watch.brand,
                    collection=watch.collection,
                    model=watch.model,
                    reference=watch.reference_number,
                    status=Availability.AVAILABLE if latest or statistics else Availability.INSUFFICIENT_DATA,
                    prices=tuple(latest.values()),
                    statistics=statistics,
                )
            )
        prices = [price for reference in references for price in reference.prices]
        priced = sum(reference.status is Availability.AVAILABLE for reference in references)
        return ReferencePrices(
            **self.envelope(
                codes=[
                    *(price.source_id for price in prices),
                    *(item.source_id for reference in references for item in reference.statistics),
                ],
                price_kinds=(price.price_type for price in prices),
                days=(price.observed_on for price in prices),
            ),
            status=_combined([reference.status for reference in references]),
            perimeter=f"Les {len(references)} références du catalogue vérifié, dont {priced} avec un prix",
            observations=len(prices),
            methodology="Dernière observation de chaque annonce de la référence, dans sa devise et en euros au taux de "
            "la Banque centrale européenne du jour. Statistiques seulement au-dessus du seuil d'annonces.",
            warning=_REFERENCE_WARNING,
            data=tuple(references),
        )

    # --- History

    def price_history(
        self, recorded: Mapping[str, list[tuple[str, ListingRow, ListingObservationRow]]]
    ) -> PriceHistory:
        series, references, indexes = self._series(), _reference_series(recorded), self._indexes()
        states = [item.status for item in series]
        return PriceHistory(
            **self.envelope(
                codes=[
                    *(item.source_id for item in series),
                    *(item.source_id for item in references),
                    *(item.source_id for item in indexes),
                ],
                price_kinds=[*(item.price_type for item in series), *(item.price_type for item in references)],
                days=[
                    *(item.points[-1].day for item in series),
                    *(item.points[-1].observed_on for item in references),
                ],
            ),
            status=_combined(states),
            perimeter="Médianes par source et par marque, prix successifs des références vérifiées, indices à "
            "composition constante",
            observations=sum(len(item.points) for item in series) + sum(len(item.points) for item in references),
            methodology="Un point par jour de relevé, puis un par semaine au-delà de trente-cinq jours. Une série d'un "
            "seul point est insuffisante. Indice : moyenne géométrique non pondérée des rapports de prix des mêmes "
            "références, base 100.",
            warning=_HISTORY_WARNING,
            data=PriceHistoryData(series=series, references=references, constant_indexes=indexes),
        )

    def _series(self) -> tuple[PriceSeries, ...]:
        row = PriceStatisticRow
        found = self.session.execute(
            select(SourceRow.code, row)
            .join(SourceRow, SourceRow.id == row.source_id)
            .where(
                SourceRow.code.in_(sorted(self.aggregated)),
                row.scope_type.in_([ScopeType.ALL.value, ScopeType.BRAND.value]),
                row.status == StatisticStatus.OK.value,
                row.as_of <= self.today,
            )
            .order_by(row.as_of)
        )
        days: dict[tuple[str, str, str], dict[date, PriceStatisticRow]] = defaultdict(dict)
        for code, statistic in found:
            # A file read once a month gives the same value every day in between: one point is enough.
            day = statistic.last_observed_on or statistic.as_of
            days[code, statistic.price_type, statistic.scope_key][day] = statistic
        series = []
        for (code, price_type, scope_key), values in sorted(days.items()):
            kept = _thinned(sorted(values), self.today)
            series.append(
                PriceSeries(
                    source_id=code,
                    price_type=price_type,
                    brand=None if scope_key == "*" else scope_key,
                    status=self.state(code, has_value=len(kept) > 1),
                    points=tuple(
                        SeriesPoint(
                            day=day,
                            listings=values[day].listings,
                            q1_eur=_number(values[day].q1_eur),
                            median_eur=_number(values[day].median_eur),
                            q3_eur=_number(values[day].q3_eur),
                        )
                        for day in kept
                    ),
                )
            )
        return tuple(series)

    def _indexes(self) -> tuple[PublicIndex, ...]:
        """One index for each source whose prices are observed again and again: sales are left out."""
        indexes = []
        for source in self.session.scalars(
            select(SourceRow).where(SourceRow.code.in_(sorted(self.aggregated))).order_by(SourceRow.code)
        ):
            for price_type in price_types(self.session, source.id):
                if price_type in TRANSACTION_TYPES:
                    continue
                points = price_points(self.session, source.id, price_type, self.today, INDEX_DEPTH_DAYS)
                index = constant_index(points)
                indexes.append(
                    PublicIndex(
                        source_id=source.code,
                        price_type=price_type.value,
                        status=self.state(source.code, has_value=index.status is StatisticStatus.OK),
                        points=tuple(IndexValue(day=point.day, value=point.value) for point in index.points),
                        **index.model_dump(exclude={"status", "points"}),
                    )
                )
        return tuple(indexes)

    # --- Medians published by a third party

    def second_hand_market(self) -> SecondHandMarket:
        verified = {(watch.brand, watch.reference_key): watch for watch in self.catalog.watches}
        held: dict[tuple[str, str, str], list[PublishedMedianRow]] = defaultdict(list)
        editions: dict[str, set[date]] = defaultdict(set)
        for code, row in published_medians(self.session, self.published):
            held[code, row.brand, row.reference_key].append(row)
            editions[code].add(row.snapshot_on)
        references = []
        for (code, brand, key), rows in sorted(held.items()):
            latest = max(editions[code])
            world = [row for row in rows if row.area == WORLD]
            # A reference left out of the latest edition is no longer followed: an old median is not shown as current.
            if not world or world[-1].snapshot_on != latest:
                continue
            current, watch = world[-1], verified.get((brand, key))
            areas = [row for row in rows if row.snapshot_on == latest and row.area != WORLD]
            references.append(
                SecondHandReference(
                    source_id=code,
                    price_type=current.price_type,
                    price_label=PUBLISHED_MEDIAN,
                    watch_id=watch.watch_id if watch else None,
                    brand=brand,
                    model=current.model,
                    reference=watch.reference_number if watch else current.reference_display,
                    status=self.state(code),
                    snapshot_on=current.snapshot_on,
                    currency=current.currency,
                    amount=float(current.amount),
                    amount_eur=_number(current.amount_eur),
                    fx_rate_date=current.fx_rate_date,
                    listings_located=sum(row.listings or 0 for row in areas),
                    areas=tuple(
                        AreaMedian(
                            area=row.area,
                            listings=row.listings or 0,
                            sellers=row.sellers or 0,
                            amount=float(row.amount),
                            amount_eur=_number(row.amount_eur),
                            gap_ratio=round(float(row.amount / current.amount) - 1, 4),
                        )
                        for row in sorted(areas, key=lambda row: (-(row.listings or 0), row.area))
                    ),
                    history=tuple(
                        MedianPoint(
                            snapshot_on=row.snapshot_on, amount=float(row.amount), amount_eur=_number(row.amount_eur)
                        )
                        for row in world
                    ),
                )
            )
        days = sorted({day for known in editions.values() for day in known})
        return SecondHandMarket(
            **self.envelope(
                codes=editions,
                price_kinds=(item.price_type for item in references),
                days=(item.snapshot_on for item in references),
            ),
            status=_combined([item.status for item in references]),
            perimeter=f"{len(references)} références d'occasion de la dernière édition, dont "
            f"{sum(item.watch_id is not None for item in references)} du catalogue vérifié",
            observations=sum(item.listings_located for item in references),
            methodology="Médianes calculées et publiées par la source, reprises sans modification. Montant en dollars "
            "de l'éditeur, converti en euros au taux de la Banque centrale européenne disponible le jour du relevé. "
            "Rapprochement avec le catalogue : même marque et même référence. Ces médianes n'entrent dans aucune "
            "statistique calculée par CADRAN.",
            warning=_SECOND_HAND_WARNING,
            data=SecondHandMarketData(editions=tuple(days), references=tuple(references)),
        )

    # --- Sources

    def price_comparison(self) -> PriceComparison:
        both = self.displayed & self.aggregated
        compared = compare_new_watches(self.session, both, self.today, self.settings.stats_window_days)
        gaps = summary(compared, self.settings.stats_min_listings)
        pairs = tuple(
            ComparedSources(
                sources=pair,
                status=_combined([self.state(code, has_value="median_gap_ratio" in values) for code in pair]),
                references=int(values["references"]),
                median_gap_ratio=_number(values.get("median_gap_ratio")),
            )
            for pair, values in sorted(gaps.items())
        )
        prices = [price for item in compared for price in item.prices]
        return PriceComparison(
            **self.envelope(
                codes=(price.source_id for price in prices),
                price_kinds=(price.price_type.value for price in prices),
                days=(price.observed_on for price in prices),
            ),
            status=_combined([pair.status for pair in pairs]),
            perimeter="Montres neuves de même marque et de même référence dans deux sources",
            observations=len(prices),
            methodology="Même marque et même référence normalisée. L'écart n'est calculé que si les codes GTIN valides "
            "ne se contredisent pas et si les diamètres diffèrent d'un millimètre au plus. Prix le plus bas de la "
            "référence dans chaque source. Écart : second prix moins prix conseillé, rapporté au prix conseillé.",
            warning=_COMPARISON_WARNING,
            data=PriceComparisonData(pairs=pairs, references=tuple(_compared(item) for item in compared)),
        )

    def source_coverage(self) -> SourceCoverage:
        identities = identities_by_source(self.session, self.aggregated)
        verified = {(watch.brand, watch.reference_key) for watch in self.catalog.watches}
        covered = tuple(
            CoveredSource(
                status=self.state(item.source_id),
                catalog_references=len(identities.get(item.source_id, set()) & verified),
                **item.model_dump(),
            )
            for item in source_coverage(self.session)
            if item.source_id in self.aggregated
        )
        closed = tuple(
            ClosedSource(source_id=contract.source_id, provider=contract.provider_name, reason=reason)
            for contract in self.contracts.values()
            if contract.kind in (SourceKind.LISTINGS, SourceKind.AGGREGATES)
            and not contract.source_id.startswith(PARTNER_PREFIX)
            and (reason := refusal(contract, Use.PUBLISH_AGGREGATES, self.today)) is not None
        )
        return SourceCoverage(
            **self.envelope(
                codes=(item.source_id for item in covered), price_kinds=(), days=(item.last_day for item in covered)
            ),
            status=_combined([item.status for item in covered]),
            perimeter="Sources de prix : ce qu'elles couvrent, ce qu'elles partagent, et celles qui restent fermées",
            observations=sum(item.listings for item in covered),
            methodology="Références comptées sur les montres complètes dont la marque et la référence sont connues. "
            "Taux de remplissage rapportés à toutes les annonces de la source.",
            warning="La couverture décrit les sources lues. Elle ne mesure pas la part du marché observée.",
            data=SourceCoverageData(
                sources=covered,
                overlaps=tuple(SourceOverlap(**item.model_dump()) for item in overlaps(identities)),
                closed=closed,
            ),
        )

    def data_freshness(self) -> DataFreshness:
        observation = ListingObservationRow
        rows = self.session.execute(
            select(
                SourceRow.code,
                func.min(observation.observed_on),
                func.max(observation.observed_on),
                func.count(observation.id),
            )
            .join(ListingRow, ListingRow.source_id == SourceRow.id)
            .join(observation, observation.listing_id == ListingRow.id)
            .where(SourceRow.code.in_(sorted(self.aggregated)))
            .group_by(SourceRow.code)
        )
        ranges = {code: (first, last, count) for code, first, last, count in rows}
        median = PublishedMedianRow
        for code, first, last, count in self.session.execute(
            select(SourceRow.code, func.min(median.snapshot_on), func.max(median.snapshot_on), func.count(median.id))
            .join(median, median.source_id == SourceRow.id)
            .where(SourceRow.code.in_(sorted(self.published)))
            .group_by(SourceRow.code)
        ):
            ranges[code] = (first, last, count)
        rates = self.session.execute(
            select(
                func.min(ExchangeRateRow.rate_date), func.max(ExchangeRateRow.rate_date), func.count(ExchangeRateRow.id)
            )
        ).one()
        if rates[1] is not None and "ecb" in self.contracts:
            ranges["ecb"] = (rates[0], rates[1], rates[2])
        data = tuple(
            FreshSource(
                source_id=code,
                kind=self.contracts[code].kind,
                status=Availability.STALE if code in self.stale else Availability.AVAILABLE,
                first_day=first,
                last_day=last,
                age_days=(self.today - last).days,
                observations=count,
            )
            for code, (first, last, count) in sorted(ranges.items())
        )
        return DataFreshness(
            **self.envelope(codes=ranges, price_kinds=(), days=(item.last_day for item in data)),
            status=_combined([item.status for item in data]),
            perimeter="Sources qui ont fourni des données et dont le contrat autorise la publication de mesures "
            "agrégées",
            observations=sum(item.observations for item in data),
            methodology="Âge : jours écoulés depuis la dernière donnée. Une source est périmée au-delà de son propre "
            "intervalle de lecture, augmenté d'une marge.",
            warning=_TECHNICAL_WARNING,
            data=data,
        )

    def pipeline_status(self) -> PipelineStatus:
        health = measure_health(self.session, self.contracts, self.settings, self.now)
        reliability = measure_reliability(self.session, self.contracts, self.settings, self.now, days=RELIABILITY_DAYS)
        rates = {item.source_id: item for item in reliability.sources}
        shown = [
            source
            for source in health.sources
            if not source.source_id.startswith(PARTNER_PREFIX) or source.source_id in self.aggregated
        ]
        same = PublicSourceState.model_fields.keys() - {"success_rate", "attempts"}
        return PipelineStatus(
            **self.envelope(codes=(), price_kinds=(), days=[health.last_run_at.date() if health.last_run_at else None]),
            status=Availability.AVAILABLE if health.last_run_at else Availability.INSUFFICIENT_DATA,
            perimeter="Toutes les sources connues, y compris celles qui restent fermées",
            observations=sum(source.observations for source in shown),
            methodology=f"Taux de réussite sur {RELIABILITY_DAYS} jours, tentatives réelles seulement. Une exécution "
            "manuelle n'est jamais comptée comme planifiée.",
            warning=_TECHNICAL_WARNING,
            data=PipelineStatusData(
                state=health.state.value,
                last_run_at=health.last_run_at,
                last_run_status=health.last_run_status,
                last_run_trigger=health.last_run_trigger,
                last_successful_run_at=health.last_successful_run_at,
                first_scheduled_run_at=reliability.first_scheduled_run_at,
                issues_of_last_run=health.issues_of_last_run,
                persistence=PublicPersistence(
                    **reliability.persistence.model_dump(mode="json", include=set(PublicPersistence.model_fields))
                ),
                sources=tuple(
                    PublicSourceState(
                        **source.model_dump(mode="json", include=set(same)),
                        success_rate=rates[source.source_id].success_rate,
                        attempts=rates[source.source_id].attempts,
                    )
                    for source in shown
                ),
            ),
        )


_VALUES = ("min", "q1", "median", "q3", "max", "iqr")


def build_exports(
    session: Session,
    contracts: ContractRegistry,
    catalog: Catalog,
    settings: Settings,
    now: datetime,
    *,
    origin: DataOrigin,
) -> dict[str, Envelope]:
    ensure_origin(session, origin)
    builder = _Builder(session, contracts, catalog, settings, now, origin)
    recorded = builder.recorded()
    exports: tuple[Envelope, ...] = (
        builder.market_overview(),
        builder.brands_summary(),
        builder.reference_prices(recorded),
        builder.price_history(recorded),
        builder.price_comparison(),
        builder.second_hand_market(),
        builder.source_coverage(),
        builder.data_freshness(),
        builder.pipeline_status(),
    )
    return {export.name: export for export in exports}


def _combined(states: Collection[Availability]) -> Availability:
    """State of a file: the state of its parts when they agree, ``partial`` when only some have a value."""
    distinct = set(states)
    if not distinct:
        return Availability.INSUFFICIENT_DATA
    return distinct.pop() if len(distinct) == 1 else Availability.PARTIAL


def _public_source(contract: SourceContract) -> PublicSource:
    return PublicSource(
        source_id=contract.source_id,
        provider=contract.provider_name,
        license=contract.license,
        attribution=contract.attribution,
        terms_url=contract.terms_url,
        coverage_limits=contract.coverage_limits,
    )


def _recorded_price(code: str, listing: ListingRow, observation: ListingObservationRow) -> RecordedPrice:
    return RecordedPrice(
        source_id=code,
        price_type=observation.price_type,
        price_label=PRICE_TYPES[PriceType(observation.price_type)],
        amount=float(observation.price_amount or 0),
        currency=observation.price_currency or "",
        price_eur=float(observation.price_eur or 0),
        price_dated_on=observation.price_dated_on,
        observed_on=observation.observed_on,
        url=_safe_url(listing.url),
    )


def _reference_series(
    recorded: Mapping[str, list[tuple[str, ListingRow, ListingObservationRow]]],
) -> tuple[ReferenceSeries, ...]:
    days: dict[tuple[str, str, str, str], dict[date, ListingObservationRow]] = defaultdict(dict)
    for watch_id, rows in recorded.items():
        for code, _, observation in rows:
            if PriceType(observation.price_type) in TRANSACTION_TYPES:
                continue  # each sale is another watch: they do not form a series
            key = (watch_id, code, observation.price_type, observation.price_currency or "")
            known = days[key].get(observation.observed_on)
            if known is None or (observation.price_amount or 0) < (known.price_amount or 0):
                days[key][observation.observed_on] = observation
    series = []
    for (watch_id, code, price_type, currency), values in sorted(days.items()):
        ordered = [values[day] for day in sorted(values)]
        kept = [
            item
            for rank, item in enumerate(ordered)
            if rank in (0, len(ordered) - 1) or item.price_amount != ordered[rank - 1].price_amount
        ]
        series.append(
            ReferenceSeries(
                watch_id=watch_id,
                source_id=code,
                price_type=price_type,
                currency=currency,
                points=tuple(
                    RecordedPoint(
                        observed_on=item.observed_on,
                        price_dated_on=item.price_dated_on,
                        amount=float(item.price_amount or 0),
                    )
                    for item in kept
                ),
            )
        )
    return tuple(series)


def _compared(item: Comparison) -> ComparedReference:
    first, second = (
        ComparedPrice(
            source_id=price.source_id,
            price_type=price.price_type.value,
            price_label=PRICE_TYPES[price.price_type],
            price_eur=float(price.price_eur),
            price_dated_on=price.price_dated_on,
            observed_on=price.observed_on,
            url=_safe_url(price.url),
        )
        for price in item.prices
    )
    return ComparedReference(
        brand=item.brand,
        reference=item.reference,
        verdict=item.verdict.value,
        prices=(first, second),
        gap_eur=_number(item.gap_eur),
        gap_ratio=_number(item.gap_ratio),
        days_apart=item.days_apart,
    )


def _thinned(days: Sequence[date], today: date) -> list[date]:
    """Every day of the last five weeks, then the last day of each week."""
    recent = today - timedelta(days=35)
    last_of_week = {day.isocalendar()[:2]: day for day in days}
    return [day for day in days if day > recent or last_of_week[day.isocalendar()[:2]] == day]


def _safe_url(url: str | None) -> str | None:
    """A site will turn it into a link: nothing but the web may come out of a source."""
    return url if url is not None and url.startswith("https://") else None


def _number(value: Decimal | int | None) -> float | None:
    return None if value is None else float(value)
