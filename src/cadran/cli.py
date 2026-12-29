"""Command line interface: arguments, configuration and error handling. The work is in ``commands``."""

import argparse
import contextlib
import sys
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from cadran import __version__, commands
from cadran.catalog.models import CatalogError
from cadran.commands import EXIT_FAILED
from cadran.config.settings import PROJECT_ROOT, Mode, Settings
from cadran.contracts.policy import ForbiddenUseError
from cadran.contracts.registry import ContractError
from cadran.matching.evaluation import EvaluationError
from cadran.pipelines.daily import STEPS, UnknownStepError
from cadran.pipelines.fixtures import FixtureError
from cadran.storage.backup import BackupError
from cadran.storage.database import DatabaseAddressError, MigrationError, MixedOriginError
from cadran.storage.locks import RunInProgressError
from cadran.storage.transfer import TransferError
from cadran.utils.logging import configure_logging

if TYPE_CHECKING:
    Group = argparse._SubParsersAction[argparse.ArgumentParser]

DEFAULT_FIXTURES = PROJECT_ROOT / "tests" / "fixtures"
EXPECTED_ERRORS = (
    BackupError,
    CatalogError,
    ContractError,
    DatabaseAddressError,
    EvaluationError,
    FixtureError,
    ForbiddenUseError,
    MigrationError,
    MixedOriginError,
    RunInProgressError,
    TransferError,
    UnknownStepError,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cadran", description="CADRAN, données du marché horloger")
    parser.add_argument("--version", action="version", version=__version__)
    top = parser.add_subparsers(dest="command", required=True)

    def command(group: "Group", name: str, action: str, text: str) -> argparse.ArgumentParser:
        added = group.add_parser(name, help=text)
        added.set_defaults(action=getattr(commands, action))
        return added

    run = command(top, "run", "run", "exécuter le pipeline")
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
    backfill = command(top, "backfill", "backfill", "lire les éditions antérieures publiées par une source")
    backfill.add_argument("source")
    backfill.add_argument("--summary", type=Path, help="ajouter le rapport Markdown à ce fichier")

    command(top, "sources", "sources", "afficher les sources, leurs permissions et leurs usages autorisés")
    entries = command(top, "catalog", "catalog", "vérifier le catalogue et mesurer sa complétude")
    entries.add_argument("--write-candidates", action="store_true", help="extraire les références à vérifier")
    covered = command(top, "coverage", "coverage", "ce que couvre chaque source et ce qu'elles ont en commun")
    covered.add_argument("--json", type=Path, help="écrire la mesure complète dans ce fichier")
    command(top, "freshness", "freshness", "contrôler la fraîcheur des données stockées")
    status = command(top, "status", "status", "état de chaque source et de la dernière exécution")
    status.add_argument("--summary", type=Path, help="ajouter l'état en Markdown à ce fichier")
    reliable = command(top, "reliability", "reliability", "indicateurs de fiabilité calculés sur l'historique")
    reliable.add_argument("--days", type=int, default=30, help="période étudiée")
    reliable.add_argument("--summary", type=Path, help="ajouter les indicateurs en Markdown à ce fichier")
    watch = command(top, "watch", "watch", "bilan quotidien : exécutions, publication, site et contrats")
    watch.add_argument("--runs", type=Path, required=True, help="collectes listées par gh run list")
    watch.add_argument("--publications", type=Path, required=True, help="publications listées par gh run list")
    watch.add_argument("--site", required=True, help="adresse du site publié")
    watch.add_argument(
        "--scheduled-since", type=datetime.fromisoformat, required=True, help="date de création de la planification"
    )
    watch.add_argument("--suspended", action="store_true", help="la planification est suspendue")
    watch.add_argument("--reports", type=Path, help="dossier des rapports de la dernière collecte")
    watch.add_argument("--summary", type=Path, help="ajouter le bilan Markdown à ce fichier")
    command(top, "stats", "stats", "afficher les dernières statistiques calculées")
    command(top, "export", "export", "écrire les exports JSON et CSV publiables")
    schemas = command(top, "export-schemas", "export_schemas", "écrire les schémas JSON des exports et leurs exemples")
    schemas.add_argument("--fixtures", type=Path, default=DEFAULT_FIXTURES, help="données synthétiques des exemples")

    forget = command(top, "forget", "forget", "effacer une annonce et son historique")
    forget.add_argument("source")
    forget.add_argument("external_id")
    purge = command(top, "purge-source", "purge", "effacer tout ce qu'une source a fourni")
    purge.add_argument("source")
    purge.add_argument("--yes", action="store_true", help="confirmer : l'opération est irréversible")

    database = top.add_parser("db", help="schéma de la base").add_subparsers(dest="subcommand", required=True)
    command(database, "current", "db_current", "révision de la base et révision attendue")
    command(database, "upgrade", "db_upgrade", "appliquer les migrations manquantes")
    share = command(database, "share-check", "db_share_check", "vérifier que toute la base peut être redistribuée")
    share.add_argument("--notice", type=Path, help="écrire les mentions de source dans ce fichier")
    command(database, "check", "db_check", "contrôler schéma, liens, chiffrement et ancienneté de la base")
    move = command(database, "transfer", "db_transfer", "copier l'historique SQLite vers PostgreSQL")
    move.add_argument("--to", required=True, metavar="URL", help="base de destination, ou $VARIABLE qui la contient")
    downgrade = command(database, "downgrade", "db_downgrade", "revenir à une révision antérieure")
    downgrade.add_argument("revision")
    downgrade.add_argument("--yes", action="store_true", help="confirmer : les colonnes ajoutées depuis sont perdues")

    backup = top.add_parser("backup", help="sauvegardes").add_subparsers(dest="subcommand", required=True)
    command(backup, "create", "backup_create", "sauvegarder la base et vérifier la copie")
    command(backup, "run", "backup_run", "sauvegarder, vérifier, essayer la restauration et supprimer les expirées")
    verify = command(backup, "verify", "backup_verify", "contrôler l'intégrité d'une sauvegarde")
    verify.add_argument("file", type=Path)
    restore = command(backup, "restore", "backup_restore", "restaurer dans une base vide")
    restore.add_argument("file", type=Path)
    restore.add_argument("--to", required=True, metavar="URL", help="base de destination, ou $VARIABLE qui la contient")
    command(backup, "prune", "backup_prune", "supprimer les sauvegardes expirées")

    sample = command(top, "sample", "sample", "tirer un échantillon d'annonces à annoter")
    sample.add_argument("output", type=Path)
    sample.add_argument("--size", type=int, default=300)
    sample.add_argument("--seed", type=int, default=1)
    evaluate = command(top, "evaluate", "evaluate", "mesurer la classification et le rapprochement")
    truth = evaluate.add_mutually_exclusive_group(required=True)
    truth.add_argument("--annotations", type=Path, help="fichier annoté par une personne")
    truth.add_argument("--product-sheets", metavar="SOURCE", help="titres d'un fichier produit déjà collecté")
    evaluate.add_argument("--seed", type=int, default=1)
    evaluate.add_argument("--json", type=Path, help="écrire le résultat complet dans ce fichier")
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
        code: int = arguments.action(settings, arguments)
        return code
    except EXPECTED_ERRORS as error:
        print(f"Erreur : {error}", file=sys.stderr)
    except SQLAlchemyError as error:
        # The message may hold the connection string.
        print(f"Erreur de base de données : {type(error).__name__}", file=sys.stderr)
    return EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
