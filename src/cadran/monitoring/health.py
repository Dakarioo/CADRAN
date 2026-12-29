"""State of each source, deduced from the runs stored in the database and from the contracts.

A source is ``healthy`` only after it really answered. A closed connector is never healthy, however
well the pipeline itself runs.
"""

from collections import Counter
from datetime import date, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cadran.config.settings import CONNECTORS, Settings
from cadran.contracts.models import SourceContract, SourceKind
from cadran.contracts.policy import Use, expires_soon, refusal
from cadran.contracts.registry import PARTNER_PREFIX, ContractRegistry
from cadran.pipelines.results import StepStatus
from cadran.quality.freshness import Freshness, measure_freshness
from cadran.storage.schema import (
    ExchangeRateRow,
    ListingObservationRow,
    ListingRow,
    PipelineRunRow,
    PublicationRow,
    PublishedMedianRow,
    QualityIssueRow,
    SourceRow,
)

HISTORY = 60
SUSPECT_RULES = {
    "no_record": "réponse vide",
    "collection_shrunk": "volume anormalement bas",
    "collection_truncated": "collecte incomplète",
    "collection_grew": "volume anormalement élevé",
    "source_schema_changed": "colonnes modifiées par la source",
}
_PREFIXES = {
    SourceKind.EXCHANGE_RATES: "fx",
    SourceKind.METADATA: "enrich",
    SourceKind.LISTINGS: "listings",
    SourceKind.AGGREGATES: "aggregates",
}


class State(StrEnum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    FAILED = "failed"
    DISABLED = "disabled"
    WAITING_FOR_PERMISSION = "waiting_for_permission"


class SourceHealth(BaseModel):
    model_config = ConfigDict(frozen=True)

    source_id: str
    provider: str
    kind: SourceKind
    state: State
    reasons: tuple[str, ...]
    last_attempt_at: datetime | None = None
    last_success_at: datetime | None = None
    consecutive_failures: int = 0
    last_error_code: str | None = None
    duration_s: float | None = None
    fetched: int | None = None
    valid_prices: int | None = None
    rejected: int | None = None
    matching_rate: float | None = None
    """Share of the records whose brand and reference are known."""
    observations: int = 0
    last_value: str | None = None


class HealthReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    generated_at: datetime
    state: State
    last_run_at: datetime | None
    last_run_status: str | None
    last_run_trigger: str | None
    last_successful_run_at: datetime | None
    last_publication_at: datetime | None
    issues_of_last_run: dict[str, int]
    sources: tuple[SourceHealth, ...]
    alerts: tuple[str, ...]


def measure_health(session: Session, contracts: ContractRegistry, settings: Settings, now: datetime) -> HealthReport:
    runs = list(session.scalars(select(PipelineRunRow).order_by(PipelineRunRow.id.desc()).limit(HISTORY)))
    freshness = {
        item.subject: item
        for item in measure_freshness(
            session,
            contracts,
            now,
            fx_max_age_days=settings.fx_max_age_days,
            listings_max_age_hours=settings.listings_max_age_hours,
        )
    }
    observations = _observations(session)
    sources = tuple(
        _source_health(session, contract, runs, freshness, observations, settings, now)
        for contract in contracts.values()
    )
    latest = runs[0] if runs else None
    issues: Counter[str] = Counter()
    if latest is not None:
        issues.update(session.scalars(select(QualityIssueRow.rule).where(QualityIssueRow.run_id == latest.id)))
    return HealthReport(
        generated_at=now.replace(microsecond=0),
        state=_overall(sources),
        last_run_at=latest.started_at if latest else None,
        last_run_status=latest.status if latest else None,
        last_run_trigger=latest.trigger if latest else None,
        last_successful_run_at=session.scalar(
            select(func.max(PipelineRunRow.started_at)).where(PipelineRunRow.status == "success")
        ),
        last_publication_at=session.scalar(select(func.max(PublicationRow.published_at))),
        issues_of_last_run=dict(sorted(issues.items())),
        sources=sources,
        alerts=tuple(
            f"{source.source_id} : {source.consecutive_failures} échecs consécutifs ({source.last_error_code})"
            for source in sources
            if source.consecutive_failures >= settings.alert_after_failures
        ),
    )


def _source_health(
    session: Session,
    contract: SourceContract,
    runs: list[PipelineRunRow],
    freshness: dict[str, Freshness],
    observations: dict[str, int],
    settings: Settings,
    now: datetime,
) -> SourceHealth:
    code = contract.source_id
    step_name = f"{_PREFIXES[contract.kind]}:{code}"
    history = [(run, step) for run in runs for step in run.steps if step["name"] == step_name]
    attempts = [(run, step) for run, step in history if step["status"] != StepStatus.SKIPPED.value]
    success = next(((run, step) for run, step in attempts if step["status"] == StepStatus.SUCCESS.value), None)
    failures = next(
        (rank for rank, (_, step) in enumerate(attempts) if step["status"] == StepStatus.SUCCESS.value), len(attempts)
    )
    subject = "exchange_rates" if contract.kind is SourceKind.EXCHANGE_RATES else step_name
    fresh = freshness.get(subject)
    metrics: dict[str, Any] = success[1]["metrics"] if success else {}
    fetched = metrics.get("fetched", metrics.get("received", metrics.get("models")))
    state, reasons = _decide(
        contract,
        settings,
        today=now.date(),
        last_step=history[0][1] if history else None,
        failures=failures,
        has_succeeded=success is not None,
        suspicions=_suspicions(session, success[0].id, code) if success else (),
        fresh=fresh,
    )
    return SourceHealth(
        source_id=code,
        provider=contract.provider_name,
        kind=contract.kind,
        state=state,
        reasons=reasons,
        last_attempt_at=attempts[0][0].started_at if attempts else None,
        last_success_at=success[0].started_at if success else None,
        consecutive_failures=failures,
        last_error_code=attempts[0][1]["error_code"] if failures else None,
        duration_s=attempts[0][1]["duration_s"] if attempts else None,
        fetched=fetched,
        valid_prices=metrics.get("usable"),
        rejected=metrics.get("rejected"),
        matching_rate=round(metrics["identified"] / fetched, 4) if fetched and "identified" in metrics else None,
        observations=observations.get(code, 0),
        last_value=fresh.last_value if fresh else None,
    )


def _decide(
    contract: SourceContract,
    settings: Settings,
    *,
    today: date,
    last_step: dict[str, Any] | None,
    failures: int,
    has_succeeded: bool,
    suspicions: tuple[str, ...],
    fresh: Freshness | None,
) -> tuple[State, tuple[str, ...]]:
    reason = refusal(contract, Use.COLLECT, today)
    if reason is not None:
        return State.WAITING_FOR_PERMISSION, (reason,)
    connector = "partner_feed" if contract.source_id.startswith(PARTNER_PREFIX) else contract.source_id
    if connector not in CONNECTORS:
        return State.DISABLED, ("aucun connecteur",)
    if connector not in settings.sources:
        return State.DISABLED, ("désactivée par la configuration",)
    if last_step is not None and last_step["error_code"] == "not_configured":
        return State.DISABLED, ("accès non configuré",)
    if last_step is None or (not has_succeeded and not failures):
        return State.DEGRADED, ("jamais exécutée",)
    if failures and (not has_succeeded or failures >= settings.alert_after_failures):
        return State.FAILED, (f"{failures} échec(s) consécutif(s)",)
    reasons = [f"{failures} échec(s) depuis la dernière réussite"] if failures else []
    reasons += suspicions
    if fresh is not None and not fresh.is_fresh:
        reasons.append("données périmées")
    if expires_soon(contract, today):
        reasons.append(f"le contrat expire le {contract.expires_at}")
    return (State.DEGRADED, tuple(reasons)) if reasons else (State.HEALTHY, ())


def _suspicions(session: Session, run_id: int, code: str) -> tuple[str, ...]:
    rules = session.scalars(
        select(QualityIssueRow.rule)
        .where(
            QualityIssueRow.run_id == run_id,
            QualityIssueRow.source_code == code,
            QualityIssueRow.rule.in_(sorted(SUSPECT_RULES)),
        )
        .distinct()
    )
    return tuple(SUSPECT_RULES[rule] for rule in sorted(rules))


def _observations(session: Session) -> dict[str, int]:
    rows = session.execute(
        select(SourceRow.code, func.count(ListingObservationRow.id))
        .join(ListingRow, ListingRow.source_id == SourceRow.id)
        .join(ListingObservationRow, ListingObservationRow.listing_id == ListingRow.id)
        .group_by(SourceRow.code)
    )
    counts = {code: count for code, count in rows}
    medians = session.execute(
        select(SourceRow.code, func.count(PublishedMedianRow.id))
        .join(PublishedMedianRow, PublishedMedianRow.source_id == SourceRow.id)
        .group_by(SourceRow.code)
    )
    rates = session.scalar(select(func.count(ExchangeRateRow.id)))
    return {**counts, **{code: count for code, count in medians}, "ecb": rates or 0}


def _overall(sources: tuple[SourceHealth, ...]) -> State:
    """The worst state among the sources that are meant to run."""
    states = {source.state for source in sources}
    for state in (State.FAILED, State.DEGRADED, State.HEALTHY):
        if state in states:
            return state
    return State.DISABLED


def to_markdown(report: HealthReport) -> str:
    def shown(value: object) -> str:
        return "-" if value is None else str(value)

    lines = [
        "# État de CADRAN",
        "",
        f"- État général : {report.state.value}",
        f"- Dernière exécution : {shown(report.last_run_at)} ({shown(report.last_run_status)})",
        f"- Dernière exécution réussie : {shown(report.last_successful_run_at)}",
        f"- Dernière publication d'exports : {shown(report.last_publication_at)}",
        "",
        "| Source | État | Motif | Reçus | Prix exploitables | Rejets | Identifiés | Observations | Dernière donnée |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for source in report.sources:
        rate = None if source.matching_rate is None else f"{source.matching_rate:.1%}"
        cells = (
            source.source_id,
            source.state.value,
            "; ".join(source.reasons) or "-",
            shown(source.fetched),
            shown(source.valid_prices),
            shown(source.rejected),
            shown(rate),
            source.observations,
            shown(source.last_value),
        )
        lines.append(f"| {' | '.join(map(str, cells))} |")
    if report.alerts:
        lines += ["", "## Alertes", "", *(f"- {alert}" for alert in report.alerts)]
    return "\n".join(lines) + "\n"
