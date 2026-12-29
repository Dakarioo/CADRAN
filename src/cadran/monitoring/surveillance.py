"""The daily assessment, made from outside the pipeline.

The pipeline reports its own failures. It cannot report a run that never started, a publication that did
not follow, or a site that stopped answering: this module looks at the runs that GitHub lists, at the files
of the site online and at the contracts, and says what a person must know without opening a log.
"""

from collections.abc import Iterable, Mapping
from datetime import date, datetime, timedelta
from enum import StrEnum
from typing import Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, TypeAdapter

from cadran.contracts.models import AuditStatus, SourceContract
from cadran.contracts.policy import expires_soon
from cadran.labels import counted
from cadran.monitoring.health import SUSPECT_RULES, State
from cadran.monitoring.reliability import SCHEDULED, PersistenceKind
from cadran.pipelines.results import RunReport, StepStatus

WITHDRAWAL = "push"
"""A run started by a change of contract collects nothing: it says nothing about the sources."""

SCHEDULE_TOLERANCE = timedelta(hours=26)
"""A day, plus the delay GitHub may add to a scheduled start."""
PUBLICATION_TOLERANCE = timedelta(hours=1)
STALE_AFTER_DAYS = 3
RELAY_LIFETIME = timedelta(days=30)
RELAY_WARNING = timedelta(days=10)
EVIDENCE_MAX_AGE = timedelta(days=180)
"""Beyond this age, the terms of a source must be read again."""
VOLUME_LOSS = frozenset({SUSPECT_RULES["no_record"], SUSPECT_RULES["collection_shrunk"]})


class Level(StrEnum):
    ALERT = "alerte"
    WARNING = "à surveiller"


class Finding(BaseModel):
    model_config = ConfigDict(frozen=True)

    level: Level
    text: str


class Execution(BaseModel):
    """One line of ``gh run list --json databaseId,event,status,conclusion,createdAt,updatedAt,url``."""

    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int = Field(validation_alias=AliasChoices("databaseId", "id"))
    event: str
    status: str
    conclusion: str = ""
    created_at: datetime = Field(validation_alias=AliasChoices("createdAt", "created_at"))
    updated_at: datetime = Field(validation_alias=AliasChoices("updatedAt", "updated_at"))
    url: str = ""

    @property
    def is_over(self) -> bool:
        return self.status == "completed"

    @property
    def is_success(self) -> bool:
        return self.conclusion == "success"


EXECUTIONS = TypeAdapter(tuple[Execution, ...])


class Site(BaseModel):
    """What the published site answered. ``error`` is set when it could not be read."""

    model_config = ConfigDict(frozen=True)

    manifest: dict[str, Any] = {}
    pipeline_status: dict[str, Any] = {}
    data_freshness: list[dict[str, Any]] = []
    error: str | None = None


class Assessment(BaseModel):
    model_config = ConfigDict(frozen=True)

    generated_at: datetime
    measures: tuple[tuple[str, str], ...]
    findings: tuple[Finding, ...]

    @property
    def alerts(self) -> tuple[Finding, ...]:
        return tuple(finding for finding in self.findings if finding.level is Level.ALERT)


def assess(
    *,
    daily: Iterable[Execution],
    publications: Iterable[Execution],
    site: Site,
    contracts: Mapping[str, SourceContract],
    now: datetime,
    scheduled_since: datetime,
    is_suspended: bool = False,
    last_report: RunReport | None = None,
) -> Assessment:
    every_run = sorted(daily, key=lambda r: r.created_at, reverse=True)
    runs = [run for run in every_run if run.event != WITHDRAWAL]
    published = sorted(publications, key=lambda r: r.created_at, reverse=True)
    findings = (
        *_withdrawal(every_run),
        *_collections(runs, now, scheduled_since, is_suspended=is_suspended),
        *_publications(runs, published, site, now),
        *_site(site, runs, now),
        *_contracts(contracts, now.date()),
    )
    return Assessment(
        generated_at=now.replace(microsecond=0),
        measures=_measures(runs, published, site, last_report),
        findings=tuple(sorted(findings, key=lambda finding: finding.level is not Level.ALERT)),
    )


def _alert(text: str) -> Finding:
    return Finding(level=Level.ALERT, text=text)


def _warning(text: str) -> Finding:
    return Finding(level=Level.WARNING, text=text)


def _withdrawal(every_run: list[Execution]) -> Iterable[Finding]:
    """A change of contract that failed may leave online what is no longer allowed."""
    latest = next((run for run in every_run if run.is_over), None)
    if latest is not None and latest.event == WITHDRAWAL and not latest.is_success:
        yield _alert(f"Contrats : l'application du changement du {_moment(latest.created_at)} a échoué.")


def _collections(runs: list[Execution], now: datetime, since: datetime, *, is_suspended: bool) -> Iterable[Finding]:
    over = [run for run in runs if run.is_over]
    failures = next((rank for rank, run in enumerate(over) if run.is_success), len(over))
    if failures > 1:
        yield _alert(
            f"Collecte : {failures} exécutions de suite en échec, la dernière le {_moment(over[0].created_at)}."
        )
    elif failures == 1:
        yield _warning(f"Collecte : la dernière exécution, le {_moment(over[0].created_at)}, a échoué.")
    if is_suspended:
        yield _warning("Planification suspendue par la variable CADRAN_SCHEDULE.")
        return
    latest = next((run for run in runs if run.event == SCHEDULED), None)
    if now - (latest.created_at if latest else since) > SCHEDULE_TOLERANCE:
        last = f"la dernière date du {_moment(latest.created_at)}" if latest else "aucune n'a encore eu lieu"
        yield _alert(f"Planification : aucune exécution depuis plus de 26 heures, {last}.")


def _publications(runs: list[Execution], published: list[Execution], site: Site, now: datetime) -> Iterable[Finding]:
    latest = next((run for run in published if run.is_over and run.conclusion != "skipped"), None)
    if latest is not None and not latest.is_success:
        yield _alert(f"Publication : la dernière, le {_moment(latest.created_at)}, a échoué. Le site n'a pas changé.")
    collected = next((run for run in runs if run.is_over and run.is_success), None)
    generated = _read_moment(site.manifest.get("generated_at"))
    if collected is None or generated is None:
        return
    if generated < collected.created_at and now - collected.updated_at > PUBLICATION_TOLERANCE:
        yield _alert(
            f"Publication : la collecte réussie du {_moment(collected.created_at)} n'est pas en ligne, "
            f"le site montre le calcul du {_moment(generated)}."
        )


def _site(site: Site, runs: list[Execution], now: datetime) -> Iterable[Finding]:
    if site.error is not None:
        yield _alert(f"Site : illisible, {site.error}.")
        return
    day = date.fromisoformat(site.manifest["data_as_of"])
    if (now.date() - day).days > STALE_AFTER_DAYS:
        yield _alert(f"Relevé en ligne du {day}, vieux de {(now.date() - day).days} jours.")
    for source in site.data_freshness:
        if source["status"] == "stale":
            yield _alert(f"{source['source_id']} : donnée périmée, la dernière date du {source['last_day']}.")
    for source in site.pipeline_status.get("sources", ()):
        reasons = ", ".join(source["reasons"]) or "sans précision"
        if source["consecutive_failures"] > 1:
            yield _alert(f"{source['source_id']} : {source['consecutive_failures']} échecs de suite ({reasons}).")
        elif VOLUME_LOSS.intersection(source["reasons"]):
            yield _alert(f"{source['source_id']} : {reasons}, aucune disparition n'est déduite.")
        elif source["state"] in (State.DEGRADED, State.FAILED):
            yield _warning(f"{source['source_id']} : {reasons}.")
    persistence = site.pipeline_status.get("persistence", {})
    if persistence.get("kind") == PersistenceKind.TEMPORARY_RELAY:
        yield from _relay(runs, now)


def _relay(runs: list[Execution], now: datetime) -> Iterable[Finding]:
    """Each run leaves the state to the next one: without any run, the history disappears after a month."""
    latest = next((run for run in runs if run.is_over), None)
    if latest is None:
        return
    left = latest.updated_at + RELAY_LIFETIME - now
    if left <= timedelta():
        yield _alert("Historique : le relais temporaire a expiré, la prochaine collecte repartirait de zéro.")
    elif left < RELAY_WARNING:
        yield _alert(f"Historique : le relais temporaire disparaît dans {left.days} jours sans nouvelle collecte.")


def _contracts(contracts: Mapping[str, SourceContract], today: date) -> Iterable[Finding]:
    for contract in contracts.values():
        if contract.audit_status is not AuditStatus.VALIDATED:
            continue
        code = contract.source_id
        if contract.expires_at is not None and contract.expires_at < today:
            yield _alert(f"{code} : autorisation expirée le {contract.expires_at}.")
        elif expires_soon(contract, today):
            yield _warning(f"{code} : autorisation valable jusqu'au {contract.expires_at}.")
        read_on = max((evidence.read_on for evidence in contract.permission_evidence), default=None)
        if read_on is not None and today - read_on > EVIDENCE_MAX_AGE:
            yield _warning(f"{code} : conditions lues le {read_on}, à relire.")


def _measures(
    runs: list[Execution], published: list[Execution], site: Site, report: RunReport | None
) -> tuple[tuple[str, str], ...]:
    run = runs[0] if runs else None
    scheduled = next((run for run in runs if run.event == SCHEDULED), None)
    publication = published[0] if published else None
    steps = report.steps if report else ()
    names = {status: [step.name for step in steps if step.status is status] for status in StepStatus}
    sources = site.pipeline_status.get("sources", [])

    def total(metric: str, *, medians: bool | None = None) -> int:
        chosen = [step for step in steps if medians in (None, step.name.startswith("aggregates:"))]
        return sum(int(step.metrics.get(metric, 0)) for step in chosen)

    # A median computed by a publisher is not the price of a watch: the two are never added together.
    medians_of = (site.manifest.get("second_hand") or {}).get("source_id")
    priced = {source["source_id"]: source["valid_prices"] or 0 for source in sources}
    medians = priced.pop(medians_of, 0)
    history = site.pipeline_status.get("persistence", {})
    return (
        ("Dernière collecte", _moment(run.created_at) if run else "aucune"),
        ("Déclenchement", _TRIGGERS.get(run.event, run.event) if run else "-"),
        ("Durée", _duration(run.updated_at - run.created_at) if run and run.is_over else "-"),
        ("Résultat", _RESULTS.get(run.conclusion, run.conclusion or run.status) if run else "-"),
        ("Dernière exécution planifiée", _moment(scheduled.created_at) if scheduled else "aucune à ce jour"),
        ("Étapes réussies", ", ".join(names[StepStatus.SUCCESS]) or "inconnues"),
        ("Étapes en échec", ", ".join(names[StepStatus.FAILED]) or ("aucune" if report else "inconnues")),
        ("Sources sans autorisation", ", ".join(_closed(sources)) or "aucune"),
        ("Nouvelles observations", _count(total("new_observations", medians=False)) if report else "inconnu"),
        ("Nouvelles médianes d'éditeur", _count(total("new_observations", medians=True)) if report else "inconnu"),
        ("Lignes rejetées", _count(total("rejected")) if report else "inconnu"),
        ("Prix valides en ligne", _count(sum(priced.values()))),
        ("Médianes d'éditeur en ligne", _count(medians)),
        (
            "Historique",
            f"exécutions sur {counted(history.get('run_days', 0), 'jour')}, "
            f"observations sur {counted(history.get('observation_days', 0), 'jour')}",
        ),
        ("Relevé en ligne", str(site.manifest.get("data_as_of", "illisible"))),
        ("Site publié", _moment(_read_moment(site.manifest.get("published_at")))),
        ("Dernière publication", _RESULTS.get(publication.conclusion, publication.status) if publication else "aucune"),
        ("État du site", site.error or "accessible"),
    )


_TRIGGERS = {SCHEDULED: "planifié", "workflow_dispatch": "manuel"}
_RESULTS = {"success": "réussite", "failure": "échec", "cancelled": "annulée", "timed_out": "délai dépassé"}


def _closed(sources: list[dict[str, Any]]) -> list[str]:
    return [source["source_id"] for source in sources if source["state"] == State.WAITING_FOR_PERMISSION]


def _read_moment(text: str | None) -> datetime | None:
    return datetime.fromisoformat(text) if text else None


def _moment(moment: datetime | None) -> str:
    return f"{moment:%Y-%m-%d %H:%M} UTC" if moment else "inconnue"


def _duration(length: timedelta) -> str:
    minutes, seconds = divmod(int(length.total_seconds()), 60)
    return f"{minutes} min {seconds:02d} s"


def _count(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def to_markdown(assessment: Assessment) -> str:
    lines = [
        "# Bilan quotidien",
        "",
        f"État : {'alerte' if assessment.alerts else 'normal'}, établi le {_moment(assessment.generated_at)}.",
        "",
        "| Mesure | Valeur |",
        "|---|---|",
        *(f"| {name} | {value} |" for name, value in assessment.measures),
        "",
        "## Alertes et avertissements",
        "",
        *([f"- {finding.level.value} : {finding.text}" for finding in assessment.findings] or ["Aucun."]),
    ]
    return "\n".join(lines) + "\n"
