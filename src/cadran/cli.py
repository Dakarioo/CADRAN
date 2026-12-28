"""Command line interface."""

import argparse
import contextlib
import sys
from collections import Counter
from functools import partial
from pathlib import Path

import httpx
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from cadran import __version__
from cadran.catalog.models import CatalogError, load_catalog
from cadran.config.settings import PROJECT_ROOT, Mode, Settings
from cadran.config.sources import POLICIES
from cadran.models import DataOrigin
from cadran.pipelines.daily import STEPS, DailyPipeline, RunStatus, UnknownStepError
from cadran.pipelines.fixtures import FixtureError, fixture_settings, fixture_transport, load_manifest
from cadran.pipelines.report import price_statement, to_markdown, write_report
from cadran.quality.freshness import measure_freshness
from cadran.storage.database import MixedOriginError, open_database
from cadran.storage.repository import delete_listing, sync_sources
from cadran.utils.clock import Clock, utc_now
from cadran.utils.logging import configure_logging

DEFAULT_FIXTURES = PROJECT_ROOT / "tests" / "fixtures"
SYNTHETIC_OUTPUT = PROJECT_ROOT / "data" / "exports" / "synthetic"

EXIT_OK, EXIT_FAILED, EXIT_PARTIAL, EXIT_STALE = 0, 1, 2, 3
_EXIT_CODES = {RunStatus.SUCCESS: EXIT_OK, RunStatus.PARTIAL: EXIT_PARTIAL, RunStatus.FAILED: EXIT_FAILED}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cadran", description="CADRAN, socle de données horlogères")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="exécuter le pipeline")
    choice = run.add_mutually_exclusive_group()
    choice.add_argument("--only", nargs="+", metavar="ÉTAPE", help=f"étapes : {', '.join(STEPS)}")
    choice.add_argument("--retry-failed", action="store_true", help="relancer les étapes en échec du dernier passage")
    run.add_argument(
        "--fixtures",
        nargs="?",
        type=Path,
        const=DEFAULT_FIXTURES,
        metavar="DOSSIER",
        help="mode hors ligne sur données synthétiques, dans une base séparée",
    )
    run.add_argument("--summary", type=Path, help="ajouter le rapport Markdown à ce fichier")

    commands.add_parser("sources", help="afficher les sources et leurs règles d'usage")
    commands.add_parser("catalog", help="vérifier le catalogue et mesurer sa complétude")
    commands.add_parser("freshness", help="contrôler la fraîcheur des données stockées")
    forget = commands.add_parser("forget", help="effacer une annonce et son historique")
    forget.add_argument("source", choices=sorted(code for code, p in POLICIES.items() if p.kind == "listings"))
    forget.add_argument("external_id")
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):  # Windows consoles may default to cp1252
        with contextlib.suppress(AttributeError):
            stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    arguments = build_parser().parse_args(argv)
    try:
        settings = Settings()
    except ValidationError as error:
        # Only field names are shown: the rejected values may be secrets.
        fields = ", ".join(sorted({str(detail["loc"][0]) for detail in error.errors()}))
        print(f"Configuration invalide : {fields}", file=sys.stderr)
        return EXIT_FAILED
    configure_logging(settings.log_level, as_json=settings.mode is Mode.CI)
    try:
        match arguments.command:
            case "run":
                return _run(settings, arguments)
            case "sources":
                return _sources()
            case "catalog":
                return _catalog(settings)
            case "freshness":
                return _freshness(settings)
            case _:
                return _forget(settings, arguments.source, arguments.external_id)
    except (CatalogError, FixtureError, MixedOriginError, UnknownStepError) as error:
        print(f"Erreur : {error}", file=sys.stderr)
    except SQLAlchemyError as error:
        print(f"Erreur de base de données : {type(error).__name__}", file=sys.stderr)
    return EXIT_FAILED


def _run(settings: Settings, arguments: argparse.Namespace) -> int:
    origin = DataOrigin.REAL
    clock: Clock = utc_now
    transport: httpx.BaseTransport | None = None
    if arguments.fixtures is not None:
        manifest = load_manifest(arguments.fixtures)
        origin, transport = DataOrigin.SYNTHETIC, fixture_transport(arguments.fixtures)
        settings = fixture_settings(settings, arguments.fixtures, SYNTHETIC_OUTPUT)
        clock = partial(getattr, manifest, "clock")

    engine = open_database(settings.database_url)
    with httpx.Client(
        transport=transport,
        headers={"User-Agent": settings.user_agent},
        timeout=settings.http_timeout_s,
        follow_redirects=False,
    ) as client:
        pipeline = DailyPipeline(settings, engine, client, origin=origin, clock=clock)
        only = tuple(arguments.only) if arguments.only else None
        if arguments.retry_failed:
            only = pipeline.failed_steps()
            if not only:
                print("Aucune étape en échec lors du dernier passage.")
                return EXIT_OK
        report = pipeline.run(only)
    engine.dispose()

    _, markdown_path = write_report(report, settings.runs_dir)
    if arguments.summary:
        with arguments.summary.open("a", encoding="utf-8") as summary:
            summary.write(to_markdown(report))
    for step in report.steps:
        print(f"{step.name:<24}{step.status.value:<9}{step.detail or step.metrics}")
    print(price_statement(report))
    print(f"Rapport : {markdown_path}")
    return _EXIT_CODES[report.status]


def _sources() -> int:
    for policy in POLICIES.values():
        retention = "sans limite" if policy.retention_days is None else f"{policy.retention_days} j"
        redistribution = "oui" if policy.redistribution_allowed else "non"
        print(
            f"{policy.code:<14}{policy.status.value:<14}redistribution : {redistribution:<5}conservation : {retention}"
        )
    return EXIT_OK


def _catalog(settings: Settings) -> int:
    catalog = load_catalog(settings.catalog_path)
    print(f"{len(catalog.watches)} références valides")
    for brand, count in Counter(watch.brand for watch in catalog.watches).items():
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
        known = sum(getattr(watch, field) is not None for watch in catalog.watches)
        print(f"  {field:<20}{known}/{len(catalog.watches)}")
    return EXIT_OK


def _freshness(settings: Settings) -> int:
    with Session(open_database(settings.database_url)) as session:
        sync_sources(session, POLICIES.values())
        results = measure_freshness(
            session,
            utc_now(),
            fx_max_age_days=settings.fx_max_age_days,
            listings_max_age_hours=settings.listings_max_age_hours,
        )
    for item in results:
        print(f"{item.subject:<26}{item.last_value or 'aucune donnée':<34}{'à jour' if item.is_fresh else 'périmé'}")
    # Listings depend on accesses that may not exist yet: only exchange rates decide the exit code.
    return EXIT_OK if all(item.is_fresh for item in results if item.subject == "exchange_rates") else EXIT_STALE


def _forget(settings: Settings, source: str, external_id: str) -> int:
    with Session(open_database(settings.database_url)) as session:
        found = delete_listing(session, source, external_id)
        session.commit()
    print("Annonce effacée." if found else "Annonce introuvable.")
    return EXIT_OK if found else EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
