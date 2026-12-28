"""How the collections behave over time, deduced from the runs stored in the database.

A run asked for by hand never counts as a scheduled one, and an HTTP answer never counts as a valid
collection: only the steps that stored something are successes.
"""

from collections import Counter
from collections.abc import Iterable
from datetime import date, datetime, timedelta
from enum import StrEnum
from statistics import fmean, median
from typing import Any

from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from cadran.config.settings import Mode, Settings
from cadran.contracts.registry import ContractRegistry
from cadran.pipelines.results import StepStatus
from cadran.storage.database import is_remote
from cadran.storage.schema import ListingObservationRow, PipelineRunRow

SCHEDULED = "schedule"
NOT_AN_ATTEMPT = frozenset({"not_configured", "permission_missing", "not_due"})
"""The source was not asked for anything: neither a success nor a failure."""


class PersistenceKind(StrEnum):
    TEMPORARY_RELAY = "temporary_relay"
    LOCAL_FILE = "local_file"
    LOCAL_SERVER = "local_server"
    REMOTE_SERVER = "remote_server"


_GUARANTEES = {
    PersistenceKind.TEMPORARY_RELAY: "Relais par artefact GitHub, effacé après trente jours : aucune garantie de "
    "conservation à long terme.",
    PersistenceKind.LOCAL_FILE: "Fichier sur un poste : conservé tant que le poste et ses sauvegardes le sont.",
    PersistenceKind.LOCAL_SERVER: "Serveur PostgreSQL local : conservé tant que la machine et ses sauvegardes le sont.",
    PersistenceKind.REMOTE_SERVER: "Serveur PostgreSQL distant : à compléter par des sauvegardes indépendantes de "
    "l'hébergeur.",
}


class Persistence(BaseModel):
    """Where the history lives, and what its presence in the database proves."""

    model_config = ConfigDict(frozen=True)

    kind: PersistenceKind
    is_long_term: bool
    """True only for a remote server on which runs of several days were found."""
    guarantee: str
    run_days: int
    observation_days: int
    first_day: date | None
    last_day: date | None


class SourceReliability(BaseModel):
    model_config = ConfigDict(frozen=True)

    source_id: str
    attempts: int
    successes: int
    success_rate: float | None
    failure_rate: float | None
    errors: dict[str, int]
    mean_duration_s: float | None
    fetched: int
    rejected: int
    rejection_rate: float | None
    new_listings: int
    new_observations: int
    last_volume: int | None
    usual_volume: float | None
    """Median volume of the earlier successes of the period."""
    last_success_at: datetime | None
    unchanged_since: date | None
    """Day since which the source has been publishing exactly the same file."""


class CoverageDay(BaseModel):
    model_config = ConfigDict(frozen=True)

    day: date
    counts: dict[str, int]


class ReliabilityReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    generated_at: datetime
    period_days: int
    runs: int
    runs_by_trigger: dict[str, dict[str, int]]
    """Number of runs of each status, for each trigger."""
    first_scheduled_run_at: datetime | None
    scheduled_days: int
    missing_scheduled_days: tuple[date, ...]
    """Days without any scheduled run, between the first one and yesterday."""
    mean_duration_s: float | None
    persistence: Persistence
    sources: tuple[SourceReliability, ...]
    coverage: tuple[CoverageDay, ...]
    alerts: tuple[str, ...]


def measure_reliability(
    session: Session, contracts: ContractRegistry, settings: Settings, now: datetime, *, days: int
) -> ReliabilityReport:
    since = now - timedelta(days=days)
    runs = list(
        session.scalars(
            select(PipelineRunRow).where(PipelineRunRow.started_at > since).order_by(PipelineRunRow.started_at)
        )
    )
    by_trigger: dict[str, Counter[str]] = {}
    for run in runs:
        by_trigger.setdefault(run.trigger, Counter())[run.status] += 1
    scheduled = sorted({run.started_at.date() for run in runs if run.trigger == SCHEDULED})
    first = session.scalar(select(func.min(PipelineRunRow.started_at)).where(PipelineRunRow.trigger == SCHEDULED))
    durations = [run.metrics["duration_s"] for run in runs if "duration_s" in run.metrics]
    sources = tuple(_source(code, runs) for code in contracts)
    return ReliabilityReport(
        generated_at=now.replace(microsecond=0),
        period_days=days,
        runs=len(runs),
        runs_by_trigger={trigger: dict(sorted(counts.items())) for trigger, counts in sorted(by_trigger.items())},
        first_scheduled_run_at=first,
        scheduled_days=len(scheduled),
        missing_scheduled_days=_missing(scheduled, now.date()),
        mean_duration_s=_mean(durations),
        persistence=measure_persistence(session, settings),
        sources=sources,
        coverage=_coverage(runs),
        alerts=tuple(alert for source in sources for alert in _alerts(source, contracts, settings, now)),
    )


def measure_persistence(session: Session, settings: Settings) -> Persistence:
    if make_url(settings.database_url).get_backend_name() == "sqlite":
        kind = PersistenceKind.TEMPORARY_RELAY if settings.mode is Mode.CI else PersistenceKind.LOCAL_FILE
    else:
        kind = PersistenceKind.REMOTE_SERVER if is_remote(settings.database_url) else PersistenceKind.LOCAL_SERVER
    run_days = {started.date() for started in session.scalars(select(PipelineRunRow.started_at))}
    observed = session.execute(
        select(
            func.count(ListingObservationRow.observed_on.distinct()),
            func.min(ListingObservationRow.observed_on),
            func.max(ListingObservationRow.observed_on),
        )
    ).one()
    return Persistence(
        kind=kind,
        is_long_term=kind is PersistenceKind.REMOTE_SERVER and len(run_days) > 1,
        guarantee=_GUARANTEES[kind],
        run_days=len(run_days),
        observation_days=observed[0],
        first_day=observed[1],
        last_day=observed[2],
    )


def _source(code: str, runs: Iterable[PipelineRunRow]) -> SourceReliability:
    steps = [
        (run, step)
        for run in runs
        for step in run.steps
        if step["name"].partition(":")[2] == code and step["error_code"] not in NOT_AN_ATTEMPT
    ]
    successes = [(run, step["metrics"]) for run, step in steps if step["status"] == StepStatus.SUCCESS.value]
    volumes = [_volume(metrics) for _, metrics in successes]
    fetched = sum(volumes)
    rejected = sum(metrics.get("rejected", 0) for _, metrics in successes)
    return SourceReliability(
        source_id=code,
        attempts=len(steps),
        successes=len(successes),
        success_rate=_share(len(successes), len(steps)),
        failure_rate=_share(len(steps) - len(successes), len(steps)),
        errors=dict(sorted(Counter(step["error_code"] for _, step in steps if step["error_code"]).items())),
        mean_duration_s=_mean([step["duration_s"] for _, step in steps]),
        fetched=fetched,
        rejected=rejected,
        rejection_rate=_share(rejected, fetched),
        new_listings=sum(metrics.get("new_listings", 0) for _, metrics in successes),
        new_observations=sum(metrics.get("new_observations", 0) for _, metrics in successes),
        last_volume=volumes[-1] if volumes else None,
        usual_volume=median(volumes[:-1]) if len(volumes) > 1 else None,
        last_success_at=successes[-1][0].started_at if successes else None,
        unchanged_since=_unchanged_since(successes),
    )


def _volume(metrics: dict[str, Any]) -> int:
    return int(metrics.get("fetched", metrics.get("received", metrics.get("models", 0))))


def _unchanged_since(successes: list[tuple[PipelineRunRow, dict[str, Any]]]) -> date | None:
    """First day of the current content, when it was read more than once."""
    current = successes[-1][1].get("content_hash") if successes else None
    if current is None:
        return None
    since = successes[-1][0]
    for run, metrics in reversed(successes):
        if metrics.get("content_hash") != current:
            break
        since = run
    return None if since is successes[-1][0] else since.started_at.date()


def _alerts(source: SourceReliability, contracts: ContractRegistry, settings: Settings, now: datetime) -> Iterable[str]:
    code = source.source_id
    if (
        source.success_rate is not None
        and source.attempts >= settings.alert_min_attempts
        and source.success_rate < settings.alert_success_rate
    ):
        yield f"{code} : {source.success_rate:.0%} de réussite sur {source.attempts} tentatives"
    if source.rejection_rate is not None and source.rejection_rate > settings.alert_rejection_rate:
        yield f"{code} : {source.rejection_rate:.1%} de lignes rejetées"
    if source.usual_volume and source.last_volume is not None:
        ratio = source.last_volume / source.usual_volume
        if not settings.min_batch_ratio <= ratio <= settings.max_batch_ratio:
            yield f"{code} : {source.last_volume} lignes reçues, {source.usual_volume:.0f} d'habitude"
    if source.unchanged_since is not None:
        age = (now.date() - source.unchanged_since).days
        if age > settings.alert_unchanged_days + contracts[code].refresh_interval_days:
            yield f"{code} : fichier identique depuis {age} jours"


def _missing(scheduled: list[date], today: date) -> tuple[date, ...]:
    if not scheduled:
        return ()
    days = (scheduled[0] + timedelta(days=rank) for rank in range((today - scheduled[0]).days))
    return tuple(day for day in days if day not in scheduled)


def _coverage(runs: Iterable[PipelineRunRow]) -> tuple[CoverageDay, ...]:
    """Last measure of each day."""
    days = {run.started_at.date(): run.metrics["coverage"] for run in runs if run.metrics.get("coverage")}
    return tuple(CoverageDay(day=day, counts=counts) for day, counts in sorted(days.items()))


def _share(part: int, whole: int) -> float | None:
    return round(part / whole, 4) if whole else None


def _mean(values: list[float]) -> float | None:
    return round(fmean(values), 3) if values else None


def to_markdown(report: ReliabilityReport) -> str:
    def rate(value: float | None) -> str:
        return "-" if value is None else f"{value:.1%}"

    triggers = "; ".join(
        f"{trigger} : " + ", ".join(f"{count} {status}" for status, count in counts.items())
        for trigger, counts in report.runs_by_trigger.items()
    )
    scheduled = (
        "aucune exécution planifiée constatée : une réussite manuelle n'en est pas la preuve"
        if report.first_scheduled_run_at is None
        else f"première le {report.first_scheduled_run_at:%Y-%m-%d}, {report.scheduled_days} jours sur la période, "
        f"{len(report.missing_scheduled_days)} jours manqués"
    )
    lines = [
        "# Fiabilité des collectes",
        "",
        f"- Période : {report.period_days} jours, {report.runs} exécutions ({triggers or 'aucune'})",
        f"- Planification : {scheduled}",
        f"- Conservation : {report.persistence.guarantee}",
        f"- Historique en base : {report.persistence.run_days} jours d'exécution, "
        f"{report.persistence.observation_days} jours d'observation",
        "",
        "| Source | Tentatives | Réussite | Durée moyenne (s) | Lignes reçues | Rejets | Nouvelles annonces "
        "| Observations ajoutées | Dernière réussite |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    lines += [
        f"| {item.source_id} | {item.attempts} | {rate(item.success_rate)} | {item.mean_duration_s} | {item.fetched} "
        f"| {rate(item.rejection_rate)} | {item.new_listings} | {item.new_observations} | {item.last_success_at} |"
        for item in report.sources
        if item.attempts
    ]
    if report.coverage:
        latest = report.coverage[-1]
        lines += ["", f"Couverture au {latest.day} : {', '.join(f'{k} {v}' for k, v in latest.counts.items())}"]
    if report.alerts:
        lines += ["", "## Alertes", "", *(f"- {alert}" for alert in report.alerts)]
    return "\n".join(lines) + "\n"
