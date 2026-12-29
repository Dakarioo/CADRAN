"""One function per command. Each one prints for people and returns a process exit code."""

import csv
import json
import os
import sys
import tempfile
from argparse import Namespace
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from functools import partial
from pathlib import Path
from typing import Any

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cadran.analytics.coverage import coverage_snapshot, identities_by_source, overlaps, source_coverage
from cadran.analytics.statistics import ScopeType
from cadran.catalog.candidates import extract_candidates, load_candidates
from cadran.catalog.models import load_catalog
from cadran.config.settings import PROJECT_ROOT, Settings
from cadran.contracts.policy import Use, is_allowed, refusal
from cadran.contracts.registry import load_contracts
from cadran.exports.models import EXPORT_NAMES, SCHEMA_VERSION, Envelope
from cadran.exports.public import build_exports
from cadran.exports.writer import json_schemas, write_exports, write_files
from cadran.labels import PRICE_TYPES
from cadran.matching import evaluation
from cadran.matching.matcher import CatalogMatcher
from cadran.models import DataOrigin, PriceType
from cadran.monitoring.health import State, measure_health, to_markdown
from cadran.monitoring.reliability import measure_reliability
from cadran.monitoring.reliability import to_markdown as reliability_markdown
from cadran.monitoring.surveillance import EXECUTIONS, Site, assess
from cadran.monitoring.surveillance import to_markdown as surveillance_markdown
from cadran.pipelines.daily import DailyPipeline
from cadran.pipelines.fixtures import fixture_settings, fixture_transport, load_manifest
from cadran.pipelines.report import price_statement, write_report
from cadran.pipelines.report import to_markdown as run_markdown
from cadran.pipelines.results import RunReport, RunStatus
from cadran.quality.freshness import measure_freshness
from cadran.spreadsheet import inert
from cadran.storage import backup
from cadran.storage.database import current_revision, head_revision, migrate, open_database
from cadran.storage.inspection import inspect_database
from cadran.storage.repository import delete_listing, purge_source, sources_with_data, sync_sources
from cadran.storage.schema import PriceStatisticRow, SourceRow
from cadran.storage.transfer import to_markdown as transfer_markdown
from cadran.storage.transfer import transfer
from cadran.utils.clock import Clock, utc_now

SYNTHETIC_OUTPUT = PROJECT_ROOT / "data" / "exports" / "synthetic"

EXIT_OK, EXIT_FAILED, EXIT_PARTIAL, EXIT_STALE = 0, 1, 2, 3
_EXIT_CODES = {RunStatus.SUCCESS: EXIT_OK, RunStatus.PARTIAL: EXIT_PARTIAL, RunStatus.FAILED: EXIT_FAILED}


# --- Pipeline


@contextmanager
def _pipeline(
    settings: Settings, fixtures: Path | None = None, output: Path = SYNTHETIC_OUTPUT
) -> Iterator[tuple[DailyPipeline, Settings]]:
    origin = DataOrigin.REAL
    clock: Clock = utc_now
    transport: httpx.BaseTransport | None = None
    if fixtures is not None:
        manifest = load_manifest(fixtures)
        origin, transport = DataOrigin.SYNTHETIC, fixture_transport(fixtures)
        settings = fixture_settings(settings, fixtures, output)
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
    return _show_report(report, effective, arguments.summary)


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


def catalog(settings: Settings, arguments: Namespace) -> int:
    content = load_catalog(settings.catalog_path)
    path = settings.catalog_path.with_name("candidates.json")
    if arguments.write_candidates:
        with _session(settings) as session:
            extracted = extract_candidates(
                session, load_contracts(settings.contracts_dir), content.watches, utc_now().date()
            )
        path.write_text(extracted.model_dump_json(indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(content.watches)} références vérifiées")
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
    if path.exists():
        candidates = load_candidates(path).candidates
        print(f"{len(candidates)} références candidates, en attente de vérification")
        for brand, count in Counter(candidate.brand for candidate in candidates).items():
            print(f"  {brand:<10}{count}")
    return EXIT_OK


def coverage(settings: Settings, arguments: Namespace) -> int:
    with _session(settings) as session:
        rows, identities = source_coverage(session), identities_by_source(session)
        counts = coverage_snapshot(session)
    shared = overlaps(identities)
    print(f"{'source':<24}{'annonces':>10}{'montres':>9}{'marques':>9}{'références':>12}{'avec prix':>11}")
    for row in rows:
        print(
            f"{row.source_id:<24}{row.listings:>10}{row.watches:>9}{row.brands:>9}{row.references:>12}{row.priced:>11}"
        )
        print("  " + ", ".join(f"{field} {share:.1%}" for field, share in row.filled.items()))
    for pair in shared:
        print(f"{' et '.join(pair.sources)} : {pair.brands} marques et {pair.references} références communes")
    print(", ".join(f"{name} {count}" for name, count in counts.items()))
    if arguments.json:
        document = {
            "counts": counts,
            "sources": [row.model_dump(mode="json") for row in rows],
            "overlaps": [pair.model_dump(mode="json") for pair in shared],
        }
        text = json.dumps(document, ensure_ascii=False, indent=2) + "\n"
        arguments.json.write_text(text, encoding="utf-8", newline="\n")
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


def reliability(settings: Settings, arguments: Namespace) -> int:
    with _session(settings) as session:
        report = measure_reliability(
            session, load_contracts(settings.contracts_dir), settings, utc_now(), days=arguments.days
        )
    settings.runs_dir.mkdir(parents=True, exist_ok=True)
    path = settings.runs_dir / "reliability.json"
    path.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8", newline="\n")
    text = reliability_markdown(report)
    print(text)
    if arguments.summary:
        _append(arguments.summary, text)
    return EXIT_OK


def watch(settings: Settings, arguments: Namespace) -> int:
    """Non-zero when a person must act: a failed workflow is what makes GitHub write to its owner."""
    reports = sorted(arguments.reports.glob("**/2*Z-*.json")) if arguments.reports else []
    with httpx.Client(headers={"User-Agent": settings.user_agent}, timeout=settings.http_timeout_s) as client:
        site = _read_site(client, arguments.site)
    assessment = assess(
        daily=EXECUTIONS.validate_json(arguments.runs.read_bytes()),
        publications=EXECUTIONS.validate_json(arguments.publications.read_bytes()),
        site=site,
        contracts=load_contracts(settings.contracts_dir),
        now=utc_now(),
        scheduled_since=arguments.scheduled_since,
        is_suspended=arguments.suspended,
        last_report=RunReport.model_validate_json(reports[-1].read_bytes()) if reports else None,
    )
    text = surveillance_markdown(assessment)
    print(text)
    if arguments.summary:
        _append(arguments.summary, text)
    return EXIT_FAILED if assessment.alerts else EXIT_OK


def _read_site(client: httpx.Client, address: str) -> Site:
    def read(path: str) -> Any:
        return client.get(f"{address.rstrip('/')}/data/{path}.json").raise_for_status().json()

    try:
        return Site(
            manifest=read("manifest"),
            pipeline_status=read("exports/pipeline_status")["data"],
            data_freshness=read("exports/data_freshness")["data"],
        )
    except (httpx.HTTPError, ValueError, KeyError) as error:
        return Site(error=type(error).__name__)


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
        exports = build_exports(
            session, contracts, load_catalog(settings.catalog_path), settings, now, origin=DataOrigin.REAL
        )
        checksums = write_exports(session, exports, settings.exports_dir, now)
    for name, envelope in exports.items():
        print(f"{name:<20}{envelope.status.value:<19}données au {envelope.data_as_of or 'aucune'}")
    print(f"{len(checksums)} fichiers écrits dans {settings.exports_dir}")
    return EXIT_OK


def export_schemas(settings: Settings, arguments: Namespace) -> int:
    """Schemas always, examples only once for each version: they prove that old files stay readable."""
    directory = PROJECT_ROOT / "schemas" / "exports" / SCHEMA_VERSION
    write_files(json_schemas(), directory)
    missing = [name for name in EXPORT_NAMES if not (directory / f"{name}.example.json").exists()]
    if missing:
        with tempfile.TemporaryDirectory(prefix="cadran-examples-", ignore_cleanup_errors=True) as folder:
            exports = _synthetic_exports(settings, arguments.fixtures, Path(folder))
        write_files(
            {f"{name}.example.json": exports[name].model_dump_json(indent=2) + "\n" for name in missing}, directory
        )
    print(f"Schémas {SCHEMA_VERSION} à jour, {len(missing)} exemples écrits dans {directory}")
    return EXIT_OK


def _synthetic_exports(settings: Settings, fixtures: Path, folder: Path) -> dict[str, Envelope]:
    with _pipeline(settings, fixtures, folder) as (pipeline, effective):
        pipeline.run()
    engine = open_database(effective.database_url)
    try:
        with Session(engine) as session:
            contracts, catalog = load_contracts(effective.contracts_dir), load_catalog(settings.catalog_path)
            now = load_manifest(fixtures).clock
            return build_exports(session, contracts, catalog, effective, now, origin=DataOrigin.SYNTHETIC)
    finally:
        engine.dispose()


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


def db_check(settings: Settings, _arguments: Namespace) -> int:
    found = inspect_database(settings.database_url)
    place = "distante" if found.is_remote else "locale"
    print(f"{found.backend} {found.server_version}, {place}, révision {found.revision or 'absente'}")
    if found.is_encrypted is not None:
        print(f"connexion chiffrée : {'oui' if found.is_encrypted else 'non'}")
    print(", ".join(f"{table} {count}" for table, count in found.rows.items()))
    print(
        f"{found.run_days} jours d'exécution, observations du {found.first_observation} au {found.last_observation}, "
        f"{found.dangling_references} références orphelines"
    )
    for problem in found.problems:
        print(f"À corriger : {problem}", file=sys.stderr)
    return EXIT_FAILED if found.problems else EXIT_OK


def db_transfer(settings: Settings, arguments: Namespace) -> int:
    report = transfer(
        settings.database_url,
        _target(arguments.to),
        load_contracts(settings.contracts_dir),
        utc_now,
        backups_dir=settings.backups_dir,
        journal=settings.backups_dir / backup.JOURNAL,
        keep_days=settings.backup_retention_days,
    )
    settings.runs_dir.mkdir(parents=True, exist_ok=True)
    path = settings.runs_dir / f"transfer-{report.started_at:%Y%m%dT%H%M%SZ}.json"
    path.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8", newline="\n")
    text = transfer_markdown(report)
    path.with_suffix(".md").write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return EXIT_OK if report.is_complete else EXIT_FAILED


def _target(value: str) -> str:
    """The URL, or the variable that holds it: this keeps a password out of the shell history."""
    target = os.environ.get(value[1:], "") if value.startswith("$") else value
    if not target:
        raise backup.BackupError("no target database")
    return target


def _passphrase(settings: Settings) -> str | None:
    return settings.backup_passphrase.get_secret_value() if settings.backup_passphrase else None


def db_downgrade(settings: Settings, arguments: Namespace) -> int:
    if not arguments.yes:
        print("Rien n'a été modifié. Sauvegarder la base, puis ajouter --yes.", file=sys.stderr)
        return EXIT_FAILED
    print(f"base ramenée en révision {migrate(settings.database_url, arguments.revision) or 'vide'}")
    return EXIT_OK


def backup_create(settings: Settings, _arguments: Namespace) -> int:
    _create_backup(settings)
    return EXIT_OK


def _create_backup(settings: Settings) -> Path:
    manifest = backup.create_backup(
        settings.database_url,
        settings.backups_dir,
        load_contracts(settings.contracts_dir),
        utc_now(),
        keep_days=settings.backup_retention_days,
        pg_bin=settings.pg_bin_dir,
        passphrase=_passphrase(settings),
    )
    path = settings.backups_dir / manifest.file
    backup.verify_backup(path, pg_bin=settings.pg_bin_dir, passphrase=_passphrase(settings))
    kind = "chiffrée, vérifiée" if manifest.is_encrypted else "non chiffrée, vérifiée"
    print(f"{manifest.file} : {manifest.size_bytes} octets, {kind}, à supprimer après le {manifest.expires_on}")
    return path


def backup_run(settings: Settings, arguments: Namespace) -> int:
    """The command to schedule. Expired backups go only after a new one was verified."""
    path = _create_backup(settings)
    if ".sqlite" in path.suffixes:
        report = backup.rehearse_restore(
            path,
            load_contracts(settings.contracts_dir),
            utc_now(),
            journal=settings.backups_dir / backup.JOURNAL,
            passphrase=_passphrase(settings),
        )
        print(f"Restauration essayée : {sum(report.rows.values())} lignes relues")
    else:
        print("Restauration à essayer dans une base vide : cadran backup restore")
    second = settings.backup_copy_dir
    if second is None:
        print("Copie unique, sur ce seul disque : CADRAN_BACKUP_COPY_DIR indique un second emplacement")
        return backup_prune(settings, arguments)
    copy = backup.copy_backup(path, second, pg_bin=settings.pg_bin_dir, passphrase=_passphrase(settings))
    print(f"Seconde copie relue : {copy.name}")
    backup.prune_backups(second, utc_now().date())
    return backup_prune(settings, arguments)


def backup_verify(settings: Settings, arguments: Namespace) -> int:
    manifest = backup.verify_backup(arguments.file, pg_bin=settings.pg_bin_dir, passphrase=_passphrase(settings))
    print(f"{manifest.file} : intègre, {sum(manifest.rows.values())} lignes, révision {manifest.revision}")
    return EXIT_OK


def backup_restore(settings: Settings, arguments: Namespace) -> int:
    report = backup.restore_backup(
        arguments.file,
        _target(arguments.to),
        load_contracts(settings.contracts_dir),
        utc_now(),
        journal=settings.backups_dir / backup.JOURNAL,
        pg_bin=settings.pg_bin_dir,
        passphrase=_passphrase(settings),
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
        writer.writerows({column: inert(value) for column, value in row.items()} for row in rows)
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
