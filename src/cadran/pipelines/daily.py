"""Daily pipeline: acquire, validate, normalise, match, store, control, report.

Each step is isolated. A failing source is recorded and the others go on; nothing is ever
replaced by invented data. ``--retry-failed`` runs again only the steps that failed.
"""

import json
import logging
import time
import uuid
from collections import Counter
from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from datetime import time as clock_time
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import Engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from cadran.analytics.coverage import coverage_snapshot
from cadran.analytics.engine import refresh_statistics
from cadran.catalog.models import Catalog, load_catalog
from cadran.collectors.auction_results.collector import AuctionResultsCollector
from cadran.collectors.base import (
    CollectorError,
    HttpFetcher,
    NotDueError,
    PermissionMissingError,
    SourceNotConfiguredError,
    SuspiciousBatchError,
)
from cadran.collectors.ebay.collector import EbayCollector
from cadran.collectors.ecb.collector import EcbCollector
from cadran.collectors.partner_feed.collector import PartnerFeedCollector
from cadran.collectors.product_sheets.galerie_des_montres import GalerieDesMontresCollector
from cadran.collectors.product_sheets.mywatchprices import MyWatchPricesCollector
from cadran.collectors.published_medians.collector import BRAND, WORLD, Edition, PublishedMediansCollector
from cadran.collectors.wikidata.collector import WikidataCollector
from cadran.config.settings import Settings
from cadran.contracts.models import Archive, SourceContract, SourceKind
from cadran.contracts.policy import Use, refusal
from cadran.contracts.registry import PARTNER_PREFIX, load_contracts
from cadran.matching.matcher import CatalogMatcher
from cadran.models import CollectedListings, DataOrigin, ItemKind, MatchStatus, RejectedRecord
from cadran.normalization.fx import RateTable
from cadran.normalization.price import PriceStatus
from cadran.normalization.reference import reference_key
from cadran.pipelines.results import RunReport, RunStatus, StepResult, StepStatus
from cadran.pipelines.transform import normalize, restrict
from cadran.quality.checks import Issue, Severity, check_batch, check_columns, check_listing, is_usable, price_change
from cadran.quality.freshness import measure_freshness
from cadran.storage.database import ensure_origin
from cadran.storage.locks import exclusive_run
from cadran.storage.medians import last_reading, save_edition, stored_editions, worldwide
from cadran.storage.repository import (
    NormalizedListing,
    StoredListing,
    apply_retention,
    earliest_rate_date,
    forget_old_issues,
    last_collection,
    last_success,
    load_rates,
    save_batch,
    save_rates,
    source_row,
    sync_catalog,
    sync_sources,
)
from cadran.storage.schema import PipelineRunRow, QualityIssueRow
from cadran.utils.clock import Clock, utc_now

logger = logging.getLogger(__name__)

PARTNER_STEP = "listings:partner_feed"
MAINTENANCE_STEPS = ("retention", "analytics")
STEPS = (
    "fx:ecb",
    "enrich:wikidata",
    "listings:mywatchprices",
    "listings:galerie_des_montres",
    "listings:mostexpensivewatches",
    "aggregates:timepiecehunter",
    "listings:ebay",
    PARTNER_STEP,
    *MAINTENANCE_STEPS,
)
ARCHIVE_TIME = clock_time(12, 0)
# Sales are analysed over one year: the rates of their day must be stored.
RATES_DEPTH = timedelta(days=400)
MIN_COMPARABLE = 20
"""Under this number of prices already known, a share of price jumps means nothing."""

Action = Callable[[Session], dict[str, Any]]


class UnknownStepError(Exception):
    pass


class DailyPipeline:
    def __init__(
        self,
        settings: Settings,
        engine: Engine,
        client: httpx.Client,
        *,
        origin: DataOrigin = DataOrigin.REAL,
        clock: Clock = utc_now,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._settings = settings
        self._contracts = load_contracts(settings.contracts_dir)
        self._engine = engine
        self._client = client
        self._origin = origin
        self._clock = clock
        self._sleep = sleep
        self._issues: list[Issue] = []
        self._totals: Counter[str] = Counter()
        self._price_types: Counter[str] = Counter()

    def run(self, only: tuple[str, ...] | None = None) -> RunReport:
        """Run every enabled step, or only those named. A named source is read even if it is not due."""
        names = self._select(only)
        return self._execute(
            lambda run_id, catalog: [
                (name, self._action(name, run_id, catalog, forced=only is not None)) for name in names
            ]
        )

    def backfill(self, source: str) -> RunReport:
        """Read the earlier editions that the provider still publishes, then refresh the statistics."""
        contract = self._contracts.get(source)
        if contract is None or not contract.archives:
            raise UnknownStepError(f"{source}: no published archive in its contract")
        return self._execute(
            lambda run_id, catalog: [
                *(
                    (f"archive:{source}:{archive.published_on}", self._archive_action(source, archive, run_id, catalog))
                    for archive in contract.archives
                ),
                *((name, self._action(name, run_id, catalog, forced=True)) for name in MAINTENANCE_STEPS),
            ]
        )

    def _execute(self, plan: Callable[[int, Catalog], list[tuple[str, Action]]]) -> RunReport:
        with exclusive_run(self._engine, self._clock, minutes=self._settings.run_lock_minutes):
            return self._run_steps(plan)

    def _run_steps(self, plan: Callable[[int, Catalog], list[tuple[str, Action]]]) -> RunReport:
        catalog = load_catalog(self._settings.catalog_path)
        started_at, timer = self._clock(), time.monotonic()
        self._issues, self._totals, self._price_types = [], Counter(), Counter()

        with Session(self._engine) as session:
            ensure_origin(session, self._origin)
            sync_sources(session, self._contracts.values(), started_at)
            sync_catalog(session, catalog.watches)
            run = PipelineRunRow(
                run_uid=str(uuid.uuid4()),
                data_origin=self._origin.value,
                mode=self._settings.mode.value,
                trigger=self._settings.trigger,
                status="running",
                started_at=started_at,
            )
            session.add(run)
            session.commit()

            steps: list[StepResult] = []
            for name, action in plan(run.id, catalog):
                steps.append(self._step(session, name, action))
                # Written step by step: a run killed halfway can be resumed where it stopped.
                run.steps = [step.model_dump(mode="json") for step in steps]
                session.commit()
            now = self._clock()
            freshness = measure_freshness(
                session,
                self._contracts,
                now,
                fx_max_age_days=self._settings.fx_max_age_days,
                listings_max_age_hours=self._settings.listings_max_age_hours,
            )
            report = RunReport(
                run_uid=run.run_uid,
                data_origin=self._origin,
                mode=self._settings.mode.value,
                trigger=self._settings.trigger,
                status=_run_status(steps),
                started_at=started_at,
                finished_at=now,
                duration_s=round(time.monotonic() - timer, 3),
                catalog_size=len(catalog.watches),
                steps=tuple(steps),
                listings=dict(sorted(self._totals.items())),
                price_types=dict(sorted(self._price_types.items())),
                issues=dict(sorted(Counter(issue.rule for issue in self._issues).items())),
                coverage=coverage_snapshot(session),
                freshness=tuple(freshness),
            )
            run.status, run.finished_at = report.status.value, now
            run.metrics = report.model_dump(
                mode="json", include={"listings", "price_types", "issues", "coverage", "freshness", "duration_s"}
            )
            session.add_all(
                QualityIssueRow(run_id=run.id, created_at=now, **issue.model_dump(mode="json"))
                for issue in self._issues
            )
            session.commit()
        logger.info("run_finished", extra={"status": report.status.value, "duration_s": report.duration_s})
        return report

    def failed_steps(self) -> tuple[str, ...]:
        """Steps to run again: those that failed in the latest run, and those it never reached."""
        with Session(self._engine) as session:
            run = session.scalar(select(PipelineRunRow).order_by(PipelineRunRow.id.desc()).limit(1))
            steps = {step["name"]: step["status"] for step in run.steps} if run else {}
            was_killed = run is not None and run.status in ("running", RunStatus.ABORTED.value)
        failed = [name for name, status in steps.items() if status == StepStatus.FAILED.value]
        unreached = [name for name in self._select(None) if name not in steps] if was_killed else []
        return (*failed, *unreached)

    @property
    def steps(self) -> tuple[str, ...]:
        """Every step, with one per partner that has a contract."""
        partners = tuple(f"listings:{code}" for code in self._contracts if code.startswith(PARTNER_PREFIX))
        position = STEPS.index(PARTNER_STEP)
        return (*STEPS[:position], *(partners or (PARTNER_STEP,)), *STEPS[position + 1 :])

    def _select(self, only: tuple[str, ...] | None) -> list[str]:
        if only is not None:
            unknown = sorted(set(only) - set(STEPS) - set(self.steps))
            if unknown:
                raise UnknownStepError(f"unknown steps: {', '.join(unknown)}")
        selected = []
        for name in self.steps:
            source = name.partition(":")[2]
            connector = "partner_feed" if source.startswith(PARTNER_PREFIX) else source
            is_asked = only is None or name in only or (connector == "partner_feed" and PARTNER_STEP in only)
            if is_asked and (not source or connector in self._settings.sources):
                selected.append(name)
        return selected

    def _action(self, name: str, run_id: int, catalog: Catalog, *, forced: bool) -> Action:
        if name == "retention":
            return self._apply_retention
        if name == "analytics":
            return lambda session: refresh_statistics(
                session,
                self._contracts,
                self._clock(),
                run_id=run_id,
                min_listings=self._settings.stats_min_listings,
                window_days=self._settings.stats_window_days,
                transaction_window_days=self._settings.stats_transaction_window_days,
            )
        source = name.partition(":")[2]

        def action(session: Session) -> dict[str, Any]:
            contract = self._authorised(source)
            if name == "fx:ecb":
                return self._update_rates(session)
            if name == "enrich:wikidata":
                return self._enrich(contract)
            if not forced:
                self._require_due(session, contract)
            if contract.kind is SourceKind.AGGREGATES:
                return self._update_medians(session, contract, run_id, catalog)
            batch = self._fetch_listings(contract, catalog)
            return self._store_listings(session, contract, batch, run_id, catalog)

        return action

    def _apply_retention(self, session: Session) -> dict[str, Any]:
        now = self._clock()
        metrics: dict[str, Any] = {"deleted_observations": apply_retention(session, self._contracts, now)}
        if issues := forget_old_issues(session, now - timedelta(days=self._settings.issues_retention_days)):
            metrics["deleted_issues"] = issues
        return metrics

    def _authorised(self, source: str) -> SourceContract:
        """The contract of a source that may be read today. Checked before any request."""
        if source == "partner_feed":
            raise SourceNotConfiguredError(f"no contract named {PARTNER_PREFIX}<name>: no partner has granted access")
        contract = self._contracts.get(source)
        reason = "no contract" if contract is None else refusal(contract, Use.COLLECT, self._clock().date())
        if contract is None or reason is not None:
            raise PermissionMissingError(f"{source}: {reason}")
        is_synthetic = any(evidence.method == "synthetic" for evidence in contract.permission_evidence)
        if is_synthetic and self._origin is DataOrigin.REAL:
            raise PermissionMissingError(f"{source}: a synthetic contract does not authorise real data")
        return contract

    def _require_due(self, session: Session, contract: SourceContract) -> None:
        if contract.refresh_interval_days <= 1:
            return
        if contract.kind is SourceKind.AGGREGATES:
            read_at = last_reading(session, contract.source_id)
            last = None if read_at is None else (read_at, True)
        else:
            last = last_collection(session, contract.source_id)
        # Identities computed with older rules would sit next to new ones for weeks: the file is read again once.
        if last is not None and last[1]:
            due = last[0].date() + timedelta(days=contract.refresh_interval_days)
            if self._clock().date() < due:
                raise NotDueError(f"{contract.source_id}: next collection on {due.isoformat()}")

    def _step(self, session: Session, name: str, action: Action) -> StepResult:
        """Run one step in its own transaction and turn expected failures into a result."""
        timer = time.monotonic()
        before = list(self._issues), Counter(self._totals), Counter(self._price_types)
        status, code, detail, metrics = StepStatus.SUCCESS, None, None, {}
        try:
            metrics = action(session)
            session.commit()
        except (CollectorError, SQLAlchemyError, OSError) as error:
            session.rollback()
            self._issues, self._totals, self._price_types = before
            code = error.code if isinstance(error, CollectorError) else "storage_error"
            # Database messages may quote stored values: only the type is reported.
            detail = str(error) if isinstance(error, CollectorError) else type(error).__name__
            status = StepStatus.SKIPPED if isinstance(error, SourceNotConfiguredError) else StepStatus.FAILED
        level = logging.ERROR if status is StepStatus.FAILED else logging.INFO
        logger.log(level, "step", extra={"step": name, "status": status.value, "code": code, "detail": detail})
        return StepResult(
            name=name,
            status=status,
            duration_s=round(time.monotonic() - timer, 3),
            error_code=code,
            detail=detail,
            metrics=metrics,
        )

    def _http(self, max_calls: int | None = None) -> HttpFetcher:
        return HttpFetcher(
            self._client,
            max_retries=self._settings.http_max_retries,
            min_interval_s=self._settings.http_min_interval_s,
            max_calls=max_calls,
            sleep=self._sleep,
        )

    def _update_rates(self, session: Session) -> dict[str, Any]:
        collector, source, now = EcbCollector(self._http()), source_row(session, "ecb"), self._clock()
        rates = collector.fetch()
        added = save_rates(session, source, rates, now)
        history: dict[str, Any] = {}
        earliest = earliest_rate_date(session)
        since = now.date() - RATES_DEPTH
        # The file starts on a working day: a few days are allowed before it is read again.
        if earliest is None or earliest > since + timedelta(days=7):
            try:
                history = {"history_added": save_rates(session, source, collector.fetch_history(since), now)}
            except CollectorError as error:  # the rates of the day are there: the past can wait for tomorrow
                history = {"history_error": error.code}
        return {
            "received": len(rates),
            "added": added,
            **history,
            "currencies": len({rate.currency for rate in rates}),
            "latest_date": max(rate.rate_date for rate in rates).isoformat(),
        }

    def _update_medians(
        self, session: Session, contract: SourceContract, run_id: int, catalog: Catalog
    ) -> dict[str, Any]:
        """Read every edition not stored yet, and the latest one again: its publisher may have corrected it."""
        collector, source = (
            PublishedMediansCollector(self._http(), contract.access_url),
            source_row(session, contract.source_id),
        )
        rates = RateTable(load_rates(session), max_age_days=self._settings.fx_max_age_days)
        names = collector.editions()
        stored = stored_editions(session, source)
        known = {f"{day:%Y-%m}" for day in stored}
        former_step = last_success(session, f"aggregates:{contract.source_id}") or {}
        former_day = stored[-1] if stored else None
        counts: Counter[str] = Counter()
        editions = [collector.fetch(name) for name in names if name not in known or name == names[-1]]
        for edition in editions:
            if former_day is not None and edition.snapshot_on > former_day:
                self._refuse_impossible_medians(worldwide(session, source, former_day), edition)
            saved = save_edition(session, source, run_id, edition, rates, self._clock())
            counts.update(saved.model_dump())
            self._issues += [
                Issue(
                    rule="record_rejected",
                    severity=Severity.ERROR,
                    message=f"{record.external_id or 'sans identifiant'} : {record.reason}",
                    source_code=contract.source_id,
                )
                for record in edition.rejected
            ]
            former_day = max(edition.snapshot_on, former_day) if former_day else edition.snapshot_on
        latest = editions[-1]
        self._issues += check_columns(former_step.get("columns"), latest.columns, source_code=contract.source_id)
        verified = {watch.reference_key for watch in catalog.watches if watch.brand == BRAND}
        return {
            "fetched": sum(edition.received for edition in editions),
            "rejected": sum(len(edition.rejected) for edition in editions),
            "usable": sum(len(edition.medians) for edition in editions),
            "new_observations": counts["added"],
            "corrected": counts["corrected"],
            "withdrawn": counts["withdrawn"],
            "editions": [edition.name for edition in editions],
            "latest_edition": latest.snapshot_on.isoformat(),
            "references": len(latest.references),
            "catalog_references": len({reference_key(BRAND, name) for name in latest.references} & verified),
            "unchanged_file": latest.content_hash == former_step.get("content_hash"),
            "content_hash": latest.content_hash,
            "columns": list(latest.columns),
        }

    def _refuse_impossible_medians(self, former: Mapping[str, Decimal], edition: Edition) -> None:
        """The medians of a hundred references do not jump together in a month."""
        current = {reference_key(BRAND, item.reference): item.amount for item in edition.medians if item.area == WORLD}
        common = former.keys() & current.keys()
        jumps = sum(abs(current[key] / former[key] - 1) > self._settings.price_jump_ratio for key in common)
        if len(common) >= MIN_COMPARABLE and jumps / len(common) > self._settings.max_price_jump_share:
            raise SuspiciousBatchError(
                f"{jumps} medians out of {len(common)} changed by more than "
                f"{self._settings.price_jump_ratio:.0%} between two editions"
            )

    def _enrich(self, contract: SourceContract) -> dict[str, Any]:
        """Write the open metadata next to the catalogue, never inside it."""
        collector = WikidataCollector(self._http())
        brands, models = collector.fetch_brands(), collector.fetch_models()
        document = {
            "source": "Wikidata",
            "license": contract.license,
            "data_origin": self._origin.value,
            "retrieved_at": self._clock().isoformat(timespec="seconds"),
            "brands": [brand.model_dump(mode="json") for brand in brands],
            "models": [model.model_dump(mode="json") for model in models],
        }
        path: Path = self._settings.enrichment_dir / "wikidata.json"
        # The file is tracked by Git: a new date alone is not a change worth writing.
        changed = _without_date(path) != {key: value for key, value in document.items() if key != "retrieved_at"}
        if changed:
            path.parent.mkdir(parents=True, exist_ok=True)
            text = json.dumps(document, ensure_ascii=False, indent=2) + "\n"
            path.write_text(text, encoding="utf-8", newline="\n")
        return {"brands": len(brands), "models": len(models), "changed": changed}

    def _fetch_listings(self, contract: SourceContract, catalog: Catalog) -> CollectedListings:
        settings, source = self._settings, contract.source_id
        if source.startswith(PARTNER_PREFIX):
            return PartnerFeedCollector(settings.inbox_dir, source, clock=self._clock).fetch()
        if source == "mywatchprices":
            return MyWatchPricesCollector(self._http(), contract.access_url).fetch(self._clock())
        if source == "galerie_des_montres":
            return GalerieDesMontresCollector(self._http(), contract.access_url).fetch(self._clock())
        if source == "mostexpensivewatches":
            return AuctionResultsCollector(self._http(), contract.access_url).fetch(self._clock())
        collector = EbayCollector(
            self._http(settings.ebay_max_calls),
            client_id=settings.ebay_client_id,
            client_secret=settings.ebay_client_secret,
            usage_approved=settings.ebay_usage_approved,
            environment=settings.ebay_environment,
            marketplace=settings.ebay_marketplace,
            max_pages=settings.ebay_max_pages,
            clock=self._clock,
        )
        return collector.fetch(f"{watch.brand} {watch.reference_number}" for watch in catalog.watches)

    def _archive_action(self, source: str, archive: Archive, run_id: int, catalog: Catalog) -> Action:
        """An earlier edition is stored on the day it was published, by the run that read it."""

        def action(session: Session) -> dict[str, Any]:
            contract = self._authorised(source)
            if source != "mywatchprices":
                raise SourceNotConfiguredError(f"{source}: this connector does not read archives")
            published_at = datetime.combine(archive.published_on, ARCHIVE_TIME, tzinfo=UTC)
            collector = MyWatchPricesCollector(self._http(), contract.access_url)
            batch = collector.fetch(published_at, url=archive.url)
            return self._store_listings(session, contract, batch, run_id, catalog)

        return action

    def _store_listings(
        self, session: Session, contract: SourceContract, batch: CollectedListings, run_id: int, catalog: Catalog
    ) -> dict[str, Any]:
        source = contract.source_id
        former = last_success(session, f"listings:{source}") or {}
        matcher = CatalogMatcher(catalog.watches)
        rates = RateTable(load_rates(session), max_age_days=self._settings.fx_max_age_days)
        covered = [raw for raw in batch.listings if raw.price_type in contract.price_types]
        rejected = batch.rejected + tuple(
            RejectedRecord(
                external_id=raw.external_id, reason=f"price type not covered by the contract: {raw.price_type}"
            )
            for raw in batch.listings
            if raw.price_type not in contract.price_types
        )
        listings = [normalize(restrict(raw, contract), matcher, rates, batch.fetched_at.date()) for raw in covered]
        stored = save_batch(
            session,
            source_row(session, source),
            run_id,
            listings,
            batch.fetched_at,
            complete=not batch.truncated and all(record.external_id for record in rejected),
            unreadable={record.external_id for record in rejected if record.external_id},
            min_batch_ratio=self._settings.min_batch_ratio,
        )

        self._refuse_impossible_prices(listings, stored.listings)
        for listing, saved in zip(listings, stored.listings, strict=True):
            self._issues += check_listing(
                listing,
                saved,
                source_code=source,
                now=batch.fetched_at,
                price_jump_ratio=self._settings.price_jump_ratio,
            )
        self._issues += check_batch(
            listings,
            stored,
            rejected,
            source_code=source,
            max_unmatched_ratio=self._settings.max_unmatched_ratio,
            max_batch_ratio=self._settings.max_batch_ratio,
            truncated=batch.truncated,
        )
        self._issues += check_columns(former.get("columns"), batch.columns, source_code=source)

        kinds = Counter(listing.classification.kind for listing in listings)
        statuses = Counter(listing.match.status for listing in listings)
        usable = [listing for listing in listings if is_usable(listing)]
        metrics = {
            "fetched": len(listings) + len(rejected) + batch.duplicates,
            "rejected": len(rejected),
            "duplicates": batch.duplicates,
            "priced": sum(listing.price.status is PriceStatus.OK for listing in listings),
            "new_listings": sum(saved.is_new for saved in stored.listings),
            "new_observations": sum(saved.new_observation for saved in stored.listings),
            "usable": len(usable),
            "excluded": len(listings) - len(usable) + len(rejected),
            "complete_watches": kinds[ItemKind.WATCH],
            "identified": sum(listing.has_reference for listing in listings),
            "reliable_matches": statuses[MatchStatus.MATCHED],
        }
        self._totals.update(metrics)
        self._price_types.update(listing.raw.price_type.value for listing in usable)
        return {
            **metrics,
            "by_kind": _counts(kinds),
            "by_match_status": _counts(statuses),
            "events": stored.events,
            "unchanged_file": batch.content_hash is not None and batch.content_hash == former.get("content_hash"),
            "content_hash": batch.content_hash,
            "columns": list(batch.columns),
        }

    def _refuse_impossible_prices(self, listings: list[NormalizedListing], stored: tuple[StoredListing, ...]) -> None:
        """Many prices do not jump on one day: a column moved, or euros became cents. The step is cancelled."""
        ratio = self._settings.price_jump_ratio
        changes = [
            change
            for listing, saved in zip(listings, stored, strict=True)
            if (change := price_change(listing, saved)) is not None
        ]
        known = sum(saved.previous_price is not None for saved in stored)
        jumps = sum(change > ratio for change in changes)
        if known >= MIN_COMPARABLE and jumps / known > self._settings.max_price_jump_share:
            raise SuspiciousBatchError(f"{jumps} prices out of {known} changed by more than {ratio:.0%} at once")


def _counts(counter: Counter[Any]) -> dict[str, int]:
    return {str(key): count for key, count in sorted(counter.items())}


def _run_status(steps: list[StepResult]) -> RunStatus:
    """A step skipped for lack of access is normal; the report states it."""
    failed = sum(step.status is StepStatus.FAILED for step in steps)
    succeeded = sum(step.status is StepStatus.SUCCESS for step in steps if step.name not in MAINTENANCE_STEPS)
    if not failed:
        return RunStatus.SUCCESS
    return RunStatus.PARTIAL if succeeded else RunStatus.FAILED


def _without_date(path: Path) -> dict[str, Any] | None:
    """The enrichment already written, without its retrieval date. ``None`` when it cannot be read."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
        return {key: value for key, value in document.items() if key != "retrieved_at"}
    except (OSError, ValueError, AttributeError):
        return None
