"""Daily pipeline: acquire, validate, normalise, match, store, control, report.

Each step is isolated. A failing source is recorded and the others go on; nothing is ever
replaced by invented data. ``--retry-failed`` runs again only the steps that failed.
"""

import json
import logging
import time
import uuid
from collections import Counter
from collections.abc import Callable
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Engine, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from cadran.catalog.models import Catalog, load_catalog
from cadran.collectors.base import CollectorError, HttpFetcher, SourceNotConfiguredError
from cadran.collectors.ebay.collector import EbayCollector
from cadran.collectors.ecb.collector import EcbCollector
from cadran.collectors.partner_feed.collector import PartnerFeedCollector
from cadran.collectors.wikidata.collector import WikidataCollector
from cadran.config.settings import Settings
from cadran.config.sources import POLICIES
from cadran.matching.matcher import CatalogMatcher
from cadran.models import CollectedListings, DataOrigin, ItemKind, MatchStatus
from cadran.normalization.fx import RateTable
from cadran.pipelines.transform import normalize
from cadran.quality.checks import Issue, Severity, check_batch, check_listing, is_usable
from cadran.quality.freshness import Freshness, measure_freshness
from cadran.storage.database import ensure_origin
from cadran.storage.repository import (
    apply_retention,
    load_rates,
    save_listing,
    save_rates,
    sync_catalog,
    sync_sources,
)
from cadran.storage.schema import PipelineRunRow, QualityIssueRow
from cadran.utils.clock import Clock, utc_now

logger = logging.getLogger(__name__)

LISTING_SOURCES = ("ebay", "partner_feed")
STEPS = ("fx:ecb", "enrich:wikidata", "listings:ebay", "listings:partner_feed", "retention")


class StepStatus(StrEnum):
    SUCCESS = "success"
    SKIPPED = "skipped"
    FAILED = "failed"


class RunStatus(StrEnum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"


class StepResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    status: StepStatus
    duration_s: float
    error_code: str | None = None
    detail: str | None = None
    metrics: dict[str, Any] = {}


class RunReport(BaseModel):
    """Aggregated metrics only: a report never contains a listing, a price or a title."""

    model_config = ConfigDict(frozen=True)

    run_uid: str
    data_origin: DataOrigin
    mode: str
    status: RunStatus
    started_at: datetime
    finished_at: datetime
    duration_s: float
    catalog_size: int
    steps: tuple[StepResult, ...]
    listings: dict[str, int]
    issues: dict[str, int]
    freshness: tuple[Freshness, ...]

    @property
    def unavailable_sources(self) -> tuple[StepResult, ...]:
        return tuple(step for step in self.steps if step.status is not StepStatus.SUCCESS)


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
        self._engine = engine
        self._client = client
        self._origin = origin
        self._clock = clock
        self._sleep = sleep
        self._issues: list[Issue] = []
        self._totals: Counter[str] = Counter()

    def run(self, only: tuple[str, ...] | None = None) -> RunReport:
        unknown = sorted(set(only or ()) - set(STEPS))
        if unknown:
            raise UnknownStepError(f"unknown steps: {', '.join(unknown)}")
        catalog = load_catalog(self._settings.catalog_path)
        started_at, timer = self._clock(), time.monotonic()
        self._issues, self._totals = [], Counter()

        with Session(self._engine) as session:
            ensure_origin(session, self._origin)
            sync_sources(session, POLICIES.values())
            sync_catalog(session, catalog.watches)
            run = PipelineRunRow(
                run_uid=str(uuid.uuid4()),
                data_origin=self._origin.value,
                mode=self._settings.mode.value,
                status="running",
                started_at=started_at,
            )
            session.add(run)
            session.commit()

            steps = [
                self._step(session, name, self._action(name, run.id, catalog))
                for name in STEPS
                if self._is_selected(name, only)
            ]
            now = self._clock()
            freshness = measure_freshness(
                session,
                now,
                fx_max_age_days=self._settings.fx_max_age_days,
                listings_max_age_hours=self._settings.listings_max_age_hours,
            )
            report = RunReport(
                run_uid=run.run_uid,
                data_origin=self._origin,
                mode=self._settings.mode.value,
                status=_run_status(steps),
                started_at=started_at,
                finished_at=now,
                duration_s=round(time.monotonic() - timer, 3),
                catalog_size=len(catalog.watches),
                steps=tuple(steps),
                listings=dict(sorted(self._totals.items())),
                issues=dict(sorted(Counter(issue.rule for issue in self._issues).items())),
                freshness=tuple(freshness),
            )
            run.status, run.finished_at = report.status.value, now
            run.steps = [step.model_dump(mode="json") for step in steps]
            run.metrics = report.model_dump(mode="json", include={"listings", "issues", "freshness", "duration_s"})
            session.add_all(
                QualityIssueRow(run_id=run.id, created_at=now, **issue.model_dump(mode="json"))
                for issue in self._issues
            )
            session.commit()
        logger.info("run_finished", extra={"status": report.status.value, "duration_s": report.duration_s})
        return report

    def failed_steps(self) -> tuple[str, ...]:
        """Steps that failed in the latest run of this database."""
        with Session(self._engine) as session:
            run = session.scalar(select(PipelineRunRow).order_by(PipelineRunRow.id.desc()).limit(1))
            steps = run.steps if run else []
        return tuple(step["name"] for step in steps if step["status"] == StepStatus.FAILED.value)

    def _is_selected(self, name: str, only: tuple[str, ...] | None) -> bool:
        if only is not None and name not in only:
            return False
        _, _, source = name.partition(":")
        return not source or source in self._settings.sources

    def _action(self, name: str, run_id: int, catalog: Catalog) -> Callable[[Session], dict[str, Any]]:
        if name == "fx:ecb":
            return self._update_rates
        if name == "enrich:wikidata":
            return self._enrich
        if name == "retention":
            return lambda session: {"deleted_observations": apply_retention(session, self._clock())}
        source = name.partition(":")[2]
        return lambda session: self._collect_listings(session, source, run_id, catalog)

    def _step(self, session: Session, name: str, action: Callable[[Session], dict[str, Any]]) -> StepResult:
        """Run one step in its own transaction and turn expected failures into a result."""
        timer = time.monotonic()
        issues, totals = list(self._issues), Counter(self._totals)
        status, code, detail, metrics = StepStatus.SUCCESS, None, None, {}
        try:
            metrics = action(session)
            session.commit()
        except (CollectorError, SQLAlchemyError, OSError) as error:
            session.rollback()
            self._issues, self._totals = issues, totals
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
        rates = EcbCollector(self._http()).fetch()
        source = sync_sources(session, [POLICIES["ecb"]])["ecb"]
        added = save_rates(session, source, rates, self._clock())
        return {
            "received": len(rates),
            "added": added,
            "currencies": len({rate.currency for rate in rates}),
            "latest_date": max(rate.rate_date for rate in rates).isoformat(),
        }

    def _enrich(self, _session: Session) -> dict[str, Any]:
        """Write the open metadata next to the catalogue, never inside it."""
        collector = WikidataCollector(self._http())
        brands, models = collector.fetch_brands(), collector.fetch_models()
        document = {
            "source": "Wikidata",
            "license": POLICIES["wikidata"].license,
            "data_origin": self._origin.value,
            "retrieved_at": self._clock().isoformat(timespec="seconds"),
            "brands": [brand.model_dump(mode="json") for brand in brands],
            "models": [model.model_dump(mode="json") for model in models],
        }
        directory: Path = self._settings.enrichment_dir
        directory.mkdir(parents=True, exist_ok=True)
        text = json.dumps(document, ensure_ascii=False, indent=2) + "\n"
        (directory / "wikidata.json").write_text(text, encoding="utf-8", newline="\n")
        return {"brands": len(brands), "models": len(models)}

    def _fetch_listings(self, source: str, catalog: Catalog) -> CollectedListings:
        if source == "partner_feed":
            return PartnerFeedCollector(self._settings.inbox_dir, clock=self._clock).fetch()
        settings = self._settings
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

    def _collect_listings(self, session: Session, source: str, run_id: int, catalog: Catalog) -> dict[str, Any]:
        batch = self._fetch_listings(source, catalog)
        matcher = CatalogMatcher(catalog.watches)
        rates = RateTable(load_rates(session), max_age_days=self._settings.fx_max_age_days)
        row = sync_sources(session, [POLICIES[source]])[source]
        listings = [normalize(raw, matcher, rates, batch.fetched_at.date()) for raw in batch.listings]
        stored = [save_listing(session, row, run_id, listing, batch.fetched_at) for listing in listings]

        for listing, saved in zip(listings, stored, strict=True):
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
            batch.rejected,
            source_code=source,
            max_unmatched_ratio=self._settings.max_unmatched_ratio,
        )
        if batch.truncated:
            self._issues.append(
                Issue(
                    rule="collection_truncated",
                    severity=Severity.WARNING,
                    message="collecte incomplète : quota atteint ou pages restantes",
                    source_code=source,
                )
            )

        kinds = Counter(listing.classification.kind for listing in listings)
        statuses = Counter(listing.match.status for listing in listings)
        usable = sum(is_usable(listing) for listing in listings)
        metrics = {
            "fetched": len(listings) + len(batch.rejected),
            "rejected": len(batch.rejected),
            "new_listings": sum(saved.is_new for saved in stored),
            "new_observations": sum(saved.new_observation for saved in stored),
            "usable": usable,
            "excluded": len(listings) - usable + len(batch.rejected),
            "complete_watches": kinds[ItemKind.WATCH],
            "reliable_matches": statuses[MatchStatus.MATCHED],
        }
        self._totals.update(metrics)
        kind_counts = {kind.value: count for kind, count in sorted(kinds.items())}
        status_counts = {status.value: count for status, count in sorted(statuses.items())}
        return {**metrics, "by_kind": kind_counts, "by_match_status": status_counts}


def _run_status(steps: list[StepResult]) -> RunStatus:
    """A step skipped for lack of access is normal; the report states it."""
    failed = sum(step.status is StepStatus.FAILED for step in steps)
    succeeded = sum(step.status is StepStatus.SUCCESS for step in steps if step.name != "retention")
    if not failed:
        return RunStatus.SUCCESS
    return RunStatus.PARTIAL if succeeded else RunStatus.FAILED
