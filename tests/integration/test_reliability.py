"""Behaviour over several days: indicators, interruptions, and answers that succeed without being valid."""

from datetime import timedelta

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cadran.catalog.models import Catalog
from cadran.config.settings import Mode
from cadran.contracts.registry import ContractRegistry
from cadran.monitoring.reliability import (
    PersistenceKind,
    ReliabilityReport,
    SourceReliability,
    measure_persistence,
    measure_reliability,
    to_markdown,
)
from cadran.pipelines.results import RunStatus, StepStatus
from cadran.storage.locks import RunInProgressError, exclusive_run
from cadran.storage.schema import ExchangeRateRow, ListingObservationRow, PipelineRunRow, RunLockRow
from tests.conftest import NOW
from tests.integration.conftest import Handler, Harness

PRICES = "listings:mywatchprices"


def reliability(harness: Harness, contracts: ContractRegistry, days: int = 30, **changes: object) -> ReliabilityReport:
    with Session(harness.engine) as session:
        settings = harness.settings.model_copy(update=changes)
        return measure_reliability(session, contracts, settings, harness.now, days=days)


def of(report: ReliabilityReport, source: str) -> SourceReliability:
    return next(item for item in report.sources if item.source_id == source)


def answering(name: str, response: httpx.Response) -> Handler:
    return lambda request: response if name in str(request.url) else None


def edited(harness: Harness, old: str, new: str) -> Handler:
    text = (harness.fixtures / "mywatchprices.csv").read_text(encoding="utf-8")
    assert old in text
    return answering("mywatchprices", httpx.Response(200, text=text.replace(old, new)))


# --- Indicators


def test_rates_volumes_and_durations(harness: Harness, contracts: ContractRegistry, catalog: Catalog) -> None:
    for day in range(5):
        harness.now = NOW + timedelta(days=day)
        broken = answering("mywatchprices", httpx.Response(500)) if day in (1, 2) else None
        harness.run(broken, trigger="schedule" if day != 3 else "workflow_dispatch")
    report = reliability(harness, contracts)
    prices = of(report, "mywatchprices")
    assert (prices.attempts, prices.successes, prices.success_rate, prices.failure_rate) == (5, 3, 0.6, 0.4)
    assert (prices.errors, prices.fetched, prices.rejected) == ({"source_unavailable": 2}, 24, 3)
    assert (prices.new_listings, prices.new_observations) == (7, 21)
    assert prices.unchanged_since == NOW.date()
    # Read every thirty days: the other days are not attempts.
    assert of(report, "galerie_des_montres").attempts == 1
    assert of(report, "watchcharts").attempts == 0
    assert report.runs_by_trigger == {"schedule": {"partial": 2, "success": 2}, "workflow_dispatch": {"success": 1}}
    assert (report.scheduled_days, report.missing_scheduled_days) == (4, ((NOW + timedelta(days=3)).date(),))
    assert "mywatchprices : 60% de réussite sur 5 tentatives" in report.alerts
    assert any("mywatchprices : 12.5% de lignes rejetées" in alert for alert in report.alerts)
    assert [item.counts["catalog_references"] for item in report.coverage] == [len(catalog.watches)] * 5
    assert "| mywatchprices | 5 | 60.0% |" in to_markdown(report)


def test_a_manual_success_is_not_a_scheduled_one(harness: Harness, contracts: ContractRegistry) -> None:
    harness.run(trigger="workflow_dispatch")
    report = reliability(harness, contracts)
    assert (report.first_scheduled_run_at, report.scheduled_days) == (None, 0)
    assert "aucune exécution planifiée constatée" in to_markdown(report)


def test_a_file_that_no_longer_changes_is_reported(harness: Harness, contracts: ContractRegistry) -> None:
    for day in (0, 35):
        harness.now = NOW + timedelta(days=day)
        harness.run(only=(PRICES,))
    assert "mywatchprices : fichier identique depuis 35 jours" in reliability(harness, contracts, days=60).alerts
    assert reliability(harness, contracts, days=60, alert_unchanged_days=90).alerts == (
        "mywatchprices : 12.5% de lignes rejetées",
    )


@pytest.mark.parametrize(
    ("url", "mode", "kind"),
    [
        ("sqlite:///x.db", Mode.LOCAL, PersistenceKind.LOCAL_FILE),
        ("sqlite:///x.db", Mode.CI, PersistenceKind.TEMPORARY_RELAY),
        ("postgresql+psycopg://u@localhost/x", Mode.CI, PersistenceKind.LOCAL_SERVER),
        ("postgresql+psycopg://u@db.example.invalid/x", Mode.CI, PersistenceKind.REMOTE_SERVER),
    ],
)
def test_long_term_persistence_needs_a_remote_server_and_several_days(
    harness: Harness, url: str, mode: Mode, kind: PersistenceKind
) -> None:
    settings = harness.settings.model_copy(update={"database_url": url, "mode": mode})
    harness.run()
    with Session(harness.engine) as session:
        first = measure_persistence(session, settings)
    assert (first.kind, first.is_long_term, first.run_days) == (kind, False, 1)
    harness.now = NOW + timedelta(days=1)
    harness.run()
    with Session(harness.engine) as session:
        assert measure_persistence(session, settings).is_long_term is (kind is PersistenceKind.REMOTE_SERVER)


# --- Two launches, a killed process


def test_two_runs_never_share_a_database(harness: Harness) -> None:
    with exclusive_run(harness.engine, lambda: NOW, minutes=60):
        with pytest.raises(RunInProgressError):
            harness.run()
        harness.now = NOW + timedelta(minutes=61)
        assert harness.run().status is RunStatus.SUCCESS  # the holder was killed: its lock has expired
    with Session(harness.engine) as session:
        assert session.scalar(select(func.count()).select_from(RunLockRow)) == 0


def test_a_failure_gives_the_lock_back(harness: Harness) -> None:
    with pytest.raises(ZeroDivisionError), exclusive_run(harness.engine, lambda: NOW, minutes=60):
        raise ZeroDivisionError
    assert harness.run().status is RunStatus.SUCCESS


def test_a_killed_run_is_resumed_where_it_stopped(harness: Harness) -> None:
    def killed(request: httpx.Request) -> httpx.Response | None:
        if "galerie" in str(request.url):
            raise KeyboardInterrupt
        return None

    with pytest.raises(KeyboardInterrupt):
        harness.run(killed)
    remaining = harness.pipeline().failed_steps()
    assert remaining == (
        "listings:galerie_des_montres",
        "listings:mostexpensivewatches",
        "aggregates:timepiecehunter",
        "listings:ebay",
        "listings:partner-synthetic",
        "retention",
        "analytics",
    )
    assert harness.run(only=remaining).status is RunStatus.SUCCESS
    with Session(harness.engine) as session:
        assert session.scalars(select(PipelineRunRow.status).order_by(PipelineRunRow.id)).all() == [
            "aborted",
            "success",
        ]
        assert session.scalar(select(func.count()).select_from(ListingObservationRow)) == 32


# --- An answer that succeeds is not always valid


def test_prices_that_all_jump_are_refused_and_nothing_is_stored(harness: Harness) -> None:
    rows = "\n".join(
        f"Testora;Gamma {rank};Gamma;TG-{rank};;men;dress;{100 + rank};2026-01-14;2026-01-14;https://example.invalid/;x"
        for rank in range(30)
    )
    header = (harness.fixtures / "mywatchprices.csv").read_text(encoding="utf-8").splitlines()[0]
    regular = answering("mywatchprices", httpx.Response(200, text=f"{header}\n{rows}\n"))
    harness.run(regular, only=(PRICES,))
    harness.now = NOW + timedelta(days=1)
    cents = rows
    for rank in range(30):
        cents = cents.replace(f"dress;{100 + rank};", f"dress;{100 + rank}00;")
    report = harness.run(answering("mywatchprices", httpx.Response(200, text=f"{header}\n{cents}\n")), only=(PRICES,))
    assert (report.steps[0].status, report.steps[0].error_code) == (StepStatus.FAILED, "suspicious_batch")
    with Session(harness.engine) as session:
        assert session.scalar(select(func.max(ListingObservationRow.price_amount))) == 129
        assert session.scalar(select(func.count(ListingObservationRow.observed_on.distinct()))) == 1


def test_changed_columns_and_unusual_growth_are_reported(harness: Harness, contracts: ContractRegistry) -> None:
    harness.run(only=(PRICES,))
    harness.now = NOW + timedelta(days=1)
    assert (
        harness.run(edited(harness, "fiche;source", "fiche;origine"), only=(PRICES,)).issues["source_schema_changed"]
        == 1
    )
    harness.now = NOW + timedelta(days=2)
    text = (harness.fixtures / "mywatchprices.csv").read_text(encoding="utf-8")
    text += "".join(
        f"Testora;N {n};N;TN-{n};;men;dress;100;2026-01-14;2026-01-14;https://example.invalid/;x\n" for n in range(9)
    )
    assert (
        harness.run(answering("mywatchprices", httpx.Response(200, text=text)), only=(PRICES,)).issues[
            "collection_grew"
        ]
        == 1
    )


def test_a_missing_column_stops_the_collection(harness: Harness) -> None:
    report = harness.run(edited(harness, "prix_public_eur", "prix"), only=(PRICES,))
    assert (report.steps[0].status, report.steps[0].error_code) == (StepStatus.FAILED, "malformed_response")


# --- Exchange rates of past sales


def test_a_sale_is_converted_at_the_rate_of_its_own_day(harness: Harness) -> None:
    harness.run()
    with Session(harness.engine) as session:
        assert session.scalar(select(func.min(ExchangeRateRow.rate_date))).isoformat() == "2025-06-10"  # type: ignore[union-attr]
        sale = session.scalars(
            select(ListingObservationRow).where(ListingObservationRow.price_type == "auction_result")
        )
        (francs,) = sale.all()
        assert (float(francs.price_amount or 0), float(francs.price_eur or 0)) == (2000, 4000)
        assert francs.fx_rate_date is not None
        assert francs.fx_rate_date.isoformat() == "2025-06-10"


def test_the_day_goes_on_without_the_rates_of_the_past(harness: Harness) -> None:
    report = harness.run(answering("eurofxref-hist.xml", httpx.Response(500)))
    rates = report.steps[0]
    assert (rates.status, rates.metrics["history_error"]) == (StepStatus.SUCCESS, "source_unavailable")
    assert report.issues["fx_rate_missing"] == 2  # the two sales of June 2025 stay without a price in euros
