"""Run report in JSON (machines) and Markdown (people)."""

from pathlib import Path

from cadran.labels import PRICE_TYPES
from cadran.models import DataOrigin, PriceType
from cadran.pipelines.results import RunReport, StepStatus

_STATUS = {
    "success": "réussite",
    "partial": "réussite partielle",
    "failed": "échec",
    "skipped": "non exécutée",
    "aborted": "interrompue",
}
_HIDDEN = frozenset({"columns", "content_hash"})
_LISTINGS = {
    "fetched": "Annonces récupérées",
    "duplicates": "dont doublons exacts",
    "priced": "Prix lisibles",
    "usable": "Prix exploitables",
    "excluded": "Annonces exclues",
    "rejected": "dont enregistrements non conformes",
    "complete_watches": "Montres complètes",
    "identified": "Marque et référence connues",
    "reliable_matches": "Correspondances fiables avec le catalogue",
    "new_listings": "Nouvelles annonces",
    "new_observations": "Nouvelles observations",
}


def price_statement(report: RunReport) -> str:
    """Say plainly whether real prices were acquired."""
    if report.data_origin is DataOrigin.SYNTHETIC:
        return "Données synthétiques de test : aucun prix de ce rapport n'est réel."
    if not report.price_types:
        return "Aucun prix réel n'a été acquis pendant cette exécution."
    detail = " ; ".join(f"{count} × {PRICE_TYPES[PriceType(kind)]}" for kind, count in report.price_types.items())
    return f"Prix réels acquis pendant cette exécution : {detail}."


def to_markdown(report: RunReport) -> str:
    lines = [
        "# Rapport d'exécution CADRAN",
        "",
        f"**{price_statement(report)}**",
        "",
        f"- Statut : {_STATUS[report.status.value]}",
        f"- Début : {report.started_at.isoformat(timespec='seconds')}",
        f"- Durée : {report.duration_s} s",
        f"- Mode : {report.mode}, déclenchement : {report.trigger}, origine des données : {report.data_origin.value}",
        f"- Références au catalogue : {report.catalog_size}",
        "",
        "## Étapes",
        "",
        "| Étape | Résultat | Durée (s) | Détail |",
        "|---|---|---|---|",
    ]
    for step in report.steps:
        shown = step.detail or ", ".join(
            f"{name} : {value}" for name, value in step.metrics.items() if name not in _HIDDEN
        )
        lines.append(f"| {step.name} | {_STATUS[step.status.value]} | {step.duration_s} | {shown or '-'} |")
    lines += ["", "## Annonces", ""]
    if report.listings:
        lines += ["| Mesure | Nombre |", "|---|---|"]
        lines += [f"| {label} | {report.listings.get(key, 0)} |" for key, label in _LISTINGS.items()]
    else:
        lines.append("Aucune annonce traitée.")
    lines += ["", "## Anomalies", ""]
    if report.issues:
        lines += ["| Contrôle | Nombre |", "|---|---|"]
        lines += [f"| {rule} | {count} |" for rule, count in report.issues.items()]
    else:
        lines.append("Aucune anomalie relevée.")
    lines += ["", "## Fraîcheur", "", "| Donnée | Dernière valeur | À jour |", "|---|---|---|"]
    lines += [
        f"| {item.subject} | {item.last_value or 'aucune'} | {'oui' if item.is_fresh else 'non'} |"
        for item in report.freshness
    ]
    missing = [step for step in report.unavailable_sources if step.status is StepStatus.FAILED]
    if missing:
        lines += ["", "Relancer seulement les étapes en échec : `cadran run --retry-failed`"]
    return "\n".join(lines) + "\n"


def write_report(report: RunReport, directory: Path) -> tuple[Path, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    name = f"{report.started_at:%Y%m%dT%H%M%SZ}-{report.run_uid[:8]}"
    json_path, markdown_path = directory / f"{name}.json", directory / f"{name}.md"
    json_path.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8", newline="\n")
    markdown_path.write_text(to_markdown(report), encoding="utf-8", newline="\n")
    return json_path, markdown_path
