# Preuves de la Phase 03

Relevé du 28 décembre 2026, conservé pour vérifier le [rapport](../PHASE_03_FINAL_REPORT.md). **Ces fichiers ne sont pas mis
à jour.** Pour des données récentes : `uv run cadran run`, puis `uv run cadran export`.

## Mesures (`evidence/`)

| Fichier | Contenu | Commande |
|---|---|---|
| `coverage.json` | Marques, références et taux de remplissage par source, recoupements | `cadran coverage --json` |
| `official_pages.jsonl` | 178 pages de fabricants lues : référence affichée ou non, date | `scripts/verify_catalog.py` |
| `matching_independent.json` | Rapprochement sur le fichier Euromontres, jamais utilisé auparavant | `scripts/evaluate_independent_titles.py` |
| `matching_mywatchprices.json`, `matching_galerie_des_montres.json` | Même mesure sur les fichiers déjà connus | `cadran evaluate --product-sheets` |
| `transfer_first.md`, `transfer_second.md` | Transfert de SQLite vers PostgreSQL 16.2 en local, puis relance | `cadran db transfer` |

## Exports publics (`exports/`)

Copie de `data/exports/public/` : huit fichiers JSON et deux CSV, au schéma `2.0`. Forme :
[ANALYTICS_ENGINE.md](../../docs/architecture/ANALYTICS_ENGINE.md#exports). Lecture :
[ANALYTICS_V2.md](../../docs/analytics/ANALYTICS_V2.md).

Prix de montres neuves (`retail_list`, `retail_offer`) et résultats de ventes d'au moins 250 000 dollars
(`hammer_with_fees`, `auction_result`, `sold`). **Aucun n'est un prix d'occasion courant.**

- Source : MyWatchPrices, https://mywatchprices.com/presse/ (CC BY 4.0)
- Source : Galerie des Montres, galerie-des-montres.fr (Licence Ouverte 2.0)
- Source : MostExpensiveWatches.net, Watch auction results 2026 (CC BY 4.0)
- Source : Euromontres, https://euromontres.com/referentiel-dimensions-montres/ (Licence Ouverte 2.0)
- Source : Banque centrale européenne

Les statistiques et les mesures sont calculées par CADRAN : elles modifient et résument les données d'origine.
