"""One function per command. Each one prints for people and returns a process exit code."""

import csv
import os
import sys
from argparse import Namespace
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from functools import partial
from pathlib import Path

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cadran.analytics.statistics import ScopeType
from cadran.catalog.models import load_catalog
from cadran.config.settings import PROJECT_ROOT, Settings
from cadran.contracts.policy import Use, is_allowed, refusal
from cadran.contracts.registry import load_contracts
from cadran.exports.public import build_exports, write_exports
from cadran.labels import PRICE_TYPES
from cadran.matching import evaluation
from cadran.matching.matcher import CatalogMatcher
from cadran.models import DataOrigin, PriceType
from cadran.monitoring.health import State, measure_health, to_markdown
from cadran.pipelines.daily import DailyPipeline
from cadran.pipelines.fixtures import fixture_settings, fixture_transport, load_manifest
from cadran.pipelines.report import price_statement, write_report
from cadran.pipelines.report import to_markdown as run_markdown
from cadran.pipelines.results import RunReport, RunStatus
from cadran.quality.freshness import measure_freshness
from cadran.storage import backup
from cadran.storage.database import current_revision, head_revision, migrate, open_database
from cadran.storage.repository import delete_listing, purge_source, sources_with_data, sync_sources
from cadran.storage.schema import PriceStatisticRow, SourceRow
from cadran.utils.clock import Clock, utc_now

SYNTHETIC_OUTPUT = PROJECT_ROOT / "data" / "exports" / "synthetic"

EXIT_OK, EXIT_FAILED, EXIT_PARTIAL, EXIT_STALE = 0, 1, 2, 3
_EXIT_CODES = {RunStatus.SUCCESS: EXIT_OK, RunStatus.PARTIAL: EXIT_PARTIAL, RunStatus.FAILED: EXIT_FAILED}


# --- Pipeline


@contextmanager
def _pipeline(settings: Settings, fixtures: Path | None = None) -> Iterator[tuple[DailyPipeline, Settings]]:
    origin = DataOrigin.REAL
    clock: Clock = utc_now
    transport: httpx.BaseTransport | None = None
    if fixtures is not None:
        manifest = load_manifest(fixtures)
        origin, transport = DataOrigin.SYNTHETIC, fixture_transport(fixtures)
        settings = fixture_settings(settings, fixtures, SYNTHETIC_OUTPUT)
        clock = partial(getattr, manifest, "clock")
    engine = open_database(settings.database_url)
    try:
        with httpx.Client(
            transport=transport,
            headers={"User-Agent": settings.user_agent},
            timeout=settings.http_timeout_s,
            follow_redirects=False,
        ) as client:
            yield DailyPipeline(settings, engine, client, origin=origin, clock=clock), settings
    finally:
        engine.dispose()


def run(settings: Settings, arguments: Namespace) -> int:
    with _pipeline(settings, arguments.fixtures) as (pipeline, effective):
        only = tuple(arguments.only) if arguments.only else None
        if arguments.retry_failed:
            only = pipeline.failed_steps()
            if not only:
                print("Aucune étape en échec lors du dernier passage.")
                return EXIT_OK
        report = pipeline.run(only)
    return _show_report(report, effective, arguments.summary)


def backfill(settings: Settings, arguments: Namespace) -> int:
    with _pipeline(settings) as (pipeline, effective):
        report = pipeline.backfill(arguments.source)
    return _show_report(report, effective, None)


def _show_report(report: RunReport, settings: Settings, summary: Path | None) -> int:
    _, markdown_path = write_report(report, settings.runs_dir)
    if summary:
        _append(summary, run_markdown(report))
    for step in report.steps:
        print(f"{step.name:<42}{step.status.value:<9}{step.detail or step.metrics}")
    print(price_statement(report))
    print(f"Rapport : {markdown_path}")
    return _EXIT_CODES[report.status]


# --- Reading the state


def sources(settings: Settings, _arguments: Namespace) -> int:
    today = utc_now().date()
    print(f"{'source':<22}{'audit':<14}{'permission':<15}{'conservation':<14}usages autorisés")
    for contract in load_contracts(settings.contracts_dir).values():
        retention = "sans limite" if contract.retention_days is None else f"{contract.retention_days} j"
        uses = ", ".join(use.value for use in Use if is_allowed(contract, use, today)) or "aucun"
        permission = contract.permission_status.value
        print(f"{contract.source_id:<22}{contract.audit_status.value:<14}{permission:<15}{retention:<14}{uses}")
    return EXIT_OK


def catalog(settings: Settings, _arguments: Namespace) -> int:
    content = load_catalog(settings.catalog_path)
    print(f"{len(content.watches)} références valides")
    for brand, count in Counter(watch.brand for watch in content.watches).items():
        print(f"  {brand:<10}{count}")
    print("Champs renseignés :")
    for field in (
        "movement_type",
        "case_material",
        "case_diameter_mm",
        "water_resistance_m",
        "release_year",
        "discontinued_year",
    ):
        known = sum(getattr(watch, field) is not None for watch in content.watches)
        print(f"  {field:<20}{known}/{len(content.watches)}")
    return EXIT_OK


def freshness(settings: Settings, _arguments: Namespace) -> int:
    contracts, now = load_contracts(settings.contracts_dir), utc_now()
    with _session(settings) as session:
        sync_sources(session, contracts.values(), now)
        results = measure_freshness(
            session,
            contracts,
            now,
            fx_max_age_days=settings.fx_max_age_days,
            listings_max_age_hours=settings.listings_max_age_hours,
        )
    for item in results:
        print(f"{item.subject:<32}{item.last_value or 'aucune donnée':<34}{'à jour' if item.is_fresh else 'périmé'}")
    # Prices depend on accesses that may not exist: only exchange rates decide the exit code.
    return EXIT_OK if all(item.is_fresh for item in results if item.subject == "exchange_rates") else EXIT_STALE


def status(settings: Settings, arguments: Namespace) -> int:
    """Non-zero when a source has failed for good: the scheduler then raises its own alert."""
    with _session(settings) as session:
        health = measure_health(session, load_contracts(settings.contracts_dir), settings, utc_now())
    settings.runs_dir.mkdir(parents=True, exist_ok=True)
    path = settings.runs_dir / "status.json"
    path.write_text(health.model_dump_json(indent=2) + "\n", encoding="utf-8", newline="\n")
    text = to_markdown(health)
    print(text)
    if arguments.summary:
        _append(arguments.summary, text)
    return EXIT_FAILED if health.state is State.FAILED else EXIT_OK


def stats(settings: Settings, _arguments: Namespace) -> int:
    latest = select(func.max(PriceStatisticRow.as_of)).scalar_subquery()
    with _session(settings) as session:
        rows = session.execute(
            select(SourceRow.code, PriceStatisticRow)
            .join(SourceRow, SourceRow.id == PriceStatisticRow.source_id)
            .where(
                PriceStatisticRow.as_of == latest,
                PriceStatisticRow.scope_type.in_([ScopeType.ALL.value, ScopeType.BRAND.value]),
            )
            .order_by(
                SourceRow.code, PriceStatisticRow.price_type, PriceStatisticRow.scope_type, PriceStatisticRow.scope_key
            )
        ).all()
    if not rows:
        print("Aucune statistique : lancer d'abord « cadran run ».")
        return EXIT_OK
    heading = None
    for code, row in rows:
        title = f"{code}, {PRICE_TYPES[PriceType(row.price_type)]}, au {row.as_of}, fenêtre de {row.window_days} jours"
        if title != heading:
            heading = title
            print(
                f"\n{title}\n{'périmètre':<22}{'montres':>8}{'min':>10}{'Q1':>10}{'médiane':>10}{'Q3':>10}{'max':>10}"
            )
        name = "ensemble" if row.scope_type == ScopeType.ALL.value else row.scope_key
        values = [row.min_eur, row.q1_eur, row.median_eur, row.q3_eur, row.max_eur]
        cells = "".join(f"{value:>10}" for value in values) if row.median_eur is not None else f"  {row.status}"
        print(f"{name:<22}{row.listings:>8}{cells}")
    return EXIT_OK


def export(settings: Settings, _arguments: Namespace) -> int:
    contracts, now = load_contracts(settings.contracts_dir), utc_now()
    with _session(settings) as session:
        health = measure_health(session, contracts, settings, now)
        exports = build_exports(
            session,
            contracts,
            load_catalog(settings.catalog_path),
            health,
            now,
            origin=DataOrigin.REAL,
            max_age_days=settings.stats_window_days,
        )
        checksums = write_exports(session, exports, settings.exports_dir, now)
    for name, envelope in exports.items():
        print(f"{name:<18}{envelope.status.value:<13}données au {envelope.data_as_of or 'aucune'}")
    print(f"{len(checksums)} fichiers écrits dans {settings.exports_dir}")
    return EXIT_OK


# --- Erasing


def forget(settings: Settings, arguments: Namespace) -> int:
    with _session(settings) as session:
        found = delete_listing(session, arguments.source, arguments.external_id)
        if found:
            _journal(settings, arguments.source, arguments.external_id)
        session.commit()
    print("Annonce effacée." if found else "Annonce introuvable.")
    return EXIT_OK if found else EXIT_FAILED


def purge(settings: Settings, arguments: Namespace) -> int:
    if not arguments.yes:
        print("Rien n'a été effacé. Ajouter --yes pour confirmer.", file=sys.stderr)
        return EXIT_FAILED
    with _session(settings) as session:
        stored = session.scalar(select(SourceRow.id).where(SourceRow.code == arguments.source))
        if stored is None and arguments.source not in load_contracts(settings.contracts_dir):
            print("Source inconnue.", file=sys.stderr)
            return EXIT_FAILED
        count = purge_source(session, arguments.source)
        _journal(settings, arguments.source, None)
        session.commit()
    print(f"{count} annonces effacées. Les statistiques de la source sont effacées aussi.")
    return EXIT_OK


def _journal(settings: Settings, source: str, external_id: str | None) -> None:
    """Written before the commit: an erased listing must never come back from a backup."""
    backup.record_deletion(settings.backups_dir / backup.JOURNAL, source, external_id, utc_now())


# --- Database and backups


def db_current(settings: Settings, _arguments: Namespace) -> int:
    current, head = current_revision(settings.database_url), head_revision()
    print(f"base : {current or 'vide'}, attendue : {head}")
    return EXIT_OK if current == head else EXIT_STALE


def db_upgrade(settings: Settings, _arguments: Namespace) -> int:
    print(f"base migrée en révision {migrate(settings.database_url)}")
    return EXIT_OK


def db_share_check(settings: Settings, arguments: Namespace) -> int:
    """Refuse as soon as one source holding data does not allow its records to be handed over."""
    contracts, today = load_contracts(settings.contracts_dir), utc_now().date()
    with _session(settings) as session:
        held = sources_with_data(session)
    blocking = [code for code in held if code not in contracts or refusal(contracts[code], Use.REDISTRIBUTE, today)]
    if blocking:
        print(f"Base non partageable : {', '.join(blocking)}", file=sys.stderr)
        return EXIT_FAILED
    lines = [f"- {contracts[code].attribution}. Licence : {contracts[code].license}." for code in held]
    print("\n".join(["Base partageable, avec ces mentions :", *lines]))
    if arguments.notice:
        text = "# Sources des données\n\nÉtat temporaire de CADRAN, sans valeur d'archive.\n\n" + "\n".join(lines)
        arguments.notice.write_text(text + "\n", encoding="utf-8", newline="\n")
    return EXIT_OK


def db_downgrade(settings: Settings, arguments: Namespace) -> int:
    if not arguments.yes:
        print("Rien n'a été modifié. Sauvegarder la base, puis ajouter --yes.", file=sys.stderr)
        return EXIT_FAILED
    print(f"base ramenée en révision {migrate(settings.database_url, arguments.revision) or 'vide'}")
    return EXIT_OK


def backup_create(settings: Settings, _arguments: Namespace) -> int:
    manifest = backup.create_backup(
        settings.database_url,
        settings.backups_dir,
        load_contracts(settings.contracts_dir),
        utc_now(),
        keep_days=settings.backup_retention_days,
        pg_bin=settings.pg_bin_dir,
    )
    backup.verify_backup(settings.backups_dir / manifest.file, pg_bin=settings.pg_bin_dir)
    print(f"{manifest.file} : {manifest.size_bytes} octets, vérifiée, à supprimer après le {manifest.expires_on}")
    return EXIT_OK


def backup_verify(settings: Settings, arguments: Namespace) -> int:
    manifest = backup.verify_backup(arguments.file, pg_bin=settings.pg_bin_dir)
    print(f"{manifest.file} : intègre, {sum(manifest.rows.values())} lignes, révision {manifest.revision}")
    return EXIT_OK


def backup_restore(settings: Settings, arguments: Namespace) -> int:
    target = arguments.to
    if target.startswith("$"):  # keeps a password out of the shell history
        target = os.environ.get(target[1:], "")
    if not target:
        raise backup.BackupError("no target database")
    report = backup.restore_backup(
        arguments.file,
        target,
        load_contracts(settings.contracts_dir),
        utc_now(),
        journal=settings.backups_dir / backup.JOURNAL,
        pg_bin=settings.pg_bin_dir,
    )
    print(
        f"{sum(report.rows.values())} lignes restaurées, {report.replayed_deletions} annonces effacées de nouveau, "
        f"{report.expired_observations} observations expirées supprimées"
    )
    return EXIT_OK


def backup_prune(settings: Settings, _arguments: Namespace) -> int:
    removed = backup.prune_backups(settings.backups_dir, utc_now().date())
    print(f"{len(removed)} sauvegardes supprimées" + (f" : {', '.join(removed)}" if removed else ""))
    return EXIT_OK


# --- Evaluation


def sample(settings: Settings, arguments: Namespace) -> int:
    with _session(settings) as session:
        rows = evaluation.draw_sample(session, arguments.size, arguments.seed)
    if not rows:
        print("Aucune annonce à annoter : aucune place de marché n'est encore autorisée.")
        return EXIT_FAILED
    with arguments.output.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, evaluation.SAMPLE_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} annonces à annoter dans {arguments.output}")
    if len(rows) < arguments.size:
        print(f"Attention : {arguments.size} annonces demandées, la base n'en contient pas davantage.")
    return EXIT_OK


def evaluate(settings: Settings, arguments: Namespace) -> int:
    matcher = CatalogMatcher(load_catalog(settings.catalog_path).watches)
    results: dict[str, evaluation.Evaluation] = {}
    if arguments.annotations:
        titles = evaluation.read_annotations(arguments.annotations, matcher)
        results["annotations"] = evaluation.evaluate(titles, matcher)
    else:
        with _session(settings) as session:
            rows = evaluation.product_sheet_titles(session, arguments.product_sheets)
            results["pilot_catalog"] = evaluation.evaluate(evaluation.against_catalog(rows), matcher)
            titles, half = evaluation.against_half_of_the_file(rows, arguments.seed)
            results["half_of_the_file"] = evaluation.evaluate(titles, half)
    for name, result in results.items():
        print(f"{name} : {result.overall.model_dump()}")
        print(f"  nature correcte : {result.kind_accuracy:.1%}, confusion : {result.kind_confusion}")
        print(f"  rapprochement : {result.match_confusion}")
    if arguments.json:
        text = "{" + ",".join(f'"{name}": {result.model_dump_json()}' for name, result in results.items()) + "}"
        arguments.json.write_text(text + "\n", encoding="utf-8", newline="\n")
    return EXIT_OK


@contextmanager
def _session(settings: Settings) -> Iterator[Session]:
    engine = open_database(settings.database_url)
    try:
        with Session(engine, expire_on_commit=False) as session:
            yield session
    finally:
        engine.dispose()


def _append(path: Path, text: str) -> None:
    with path.open("a", encoding="utf-8") as stream:
        stream.write(text)
