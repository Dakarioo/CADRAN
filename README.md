# CADRAN

Socle de données pour observer le marché des montres neuves et d'occasion.

[![Vérification](https://github.com/Dakarioo/CADRAN/actions/workflows/ci.yml/badge.svg)](https://github.com/Dakarioo/CADRAN/actions/workflows/ci.yml)

> **État : Phase 01, fondations.** Le pipeline fonctionne et collecte réellement les taux de change et des métadonnées
> de marques. **Aucun prix de montre réel n'a encore été acquis** : aucune source étudiée ne l'autorise sans accord ni
> abonnement.

## Problématique

Le prix d'une montre d'occasion varie selon la plateforme, l'état et la devise, et les annonces mêlent montres
complètes, bracelets, cadrans et boîtes vides qui citent tous la même référence. Une médiane calculée sans trier ces
annonces est fausse. CADRAN construit d'abord la chaîne qui rend un prix comparable : une référence sûre, une nature
d'objet identifiée, une devise convertie avec un taux daté, et une origine traçable.

À terme, le projet doit permettre de rechercher une référence, de suivre ses prix et leur dispersion, de comparer des
modèles et de repérer les annonces atypiques.

## Disponible aujourd'hui

- Catalogue de 53 références vérifiées : Rolex, Omega, Tudor, Seiko, Tissot.
- Collecte réelle des taux de la Banque centrale européenne et des métadonnées Wikidata.
- Connecteur eBay complet et connecteur de flux partenaires, testés sur réponses simulées.
- Lecture des prix et des devises, conversion en euros avec taux et date conservés.
- Tri des annonces : montre, bracelet, boîtier, boîte, pièce, réparation, cas ambigu.
- Rapprochement avec le catalogue, avec justification et niveau de confiance.
- Stockage idempotent, historique quotidien, durée de conservation par source.
- Contrôles qualité, mesure de fraîcheur, rapport à chaque exécution.
- Workflow d'actualisation quotidienne, prêt mais non planifié.

Ne sont pas développés : estimation de prix, détection d'anomalies de marché, tableau de bord, interface.

## Sources de données

| Source | Usage | Statut |
|---|---|---|
| Banque centrale européenne | Taux de change | VALIDÉ, collecte réelle |
| Wikidata | Marques et lignes de modèles | VALIDÉ, collecte réelle |
| eBay Browse API | Annonces en cours | CONDITIONNEL, accord écrit nécessaire |
| Flux de vendeur partenaire | Annonces du vendeur | CONDITIONNEL, aucun partenaire à ce jour |

L'[audit des sources](docs/data_sources/SOURCE_AUDIT.md) étudie aussi WatchCharts, Chrono24, Eurostat et d'autres
pistes. Aucun site n'est scrapé : voir l'[étude de faisabilité](docs/data_sources/SCRAPING_FEASIBILITY.md).

## Installation

Prérequis : [uv](https://docs.astral.sh/uv/), qui installe Python 3.12 si nécessaire.

```bash
git clone https://github.com/Dakarioo/CADRAN.git
cd CADRAN
uv sync
```

## Utilisation

```bash
uv run cadran run --fixtures     # pipeline complet, hors ligne, sur données synthétiques
uv run cadran run                # collecte réelle des sources ouvertes
uv run cadran catalog            # validation et complétude du catalogue
uv run cadran sources            # règles d'usage de chaque source
uv run cadran freshness          # âge des données stockées
```

Le mode `--fixtures` écrit dans une base séparée : ses prix sont inventés et ne rejoignent jamais les données réelles.

## Configuration

Aucune configuration n'est nécessaire pour les sources ouvertes. Pour le reste, copier `.env.example` vers `.env`, que
Git ignore. La base est un fichier SQLite par défaut ; PostgreSQL s'active avec `CADRAN_DATABASE_URL`.

## Tests

```bash
uv run pytest                    # tests hors ligne
uv run pytest -m network         # deux requêtes réelles : BCE et Wikidata
uv run ruff check . && uv run ruff format --check . && uv run mypy
```

Les données de `tests/fixtures` sont synthétiques et déclarées comme telles.

## Architecture

```text
src/cadran/
  config/         configuration et règles d'usage des sources
  collectors/     un connecteur par source, client HTTP commun
  catalog/        lecture et validation du catalogue
  normalization/  texte, prix, devises, nature de l'objet
  matching/       rapprochement avec le catalogue
  storage/        schéma relationnel et accès aux données
  quality/        contrôles et fraîcheur
  pipelines/      enchaînement quotidien, rapport, mode hors ligne
data/catalog/     références vérifiées et enrichissement
docs/             architecture, sources, exploitation
reports/          rapport de phase
```

| Document | Contenu |
|---|---|
| [Architecture](docs/architecture/ARCHITECTURE.md) | Modules et décisions |
| [Modèle de données](docs/architecture/DATA_MODEL.md) | Tables, clés, conservation |
| [Dictionnaire](docs/data_sources/DATA_DICTIONARY.md) | Définition des champs et des contrôles |
| [Actualisation quotidienne](docs/operations/DAILY_UPDATE.md) | Automatisation et diagnostic |
| [Rapport de la Phase 01](reports/PHASE_01_FINAL_REPORT.md) | Résultats, limites, suite |

## Limites

- Aucun prix réel, donc aucune statistique de marché.
- Un prix demandé n'est pas un prix de vente. Aucune source accessible ne fournit les ventes conclues.
- Les 34 références Rolex, Omega et Tudor, et 2 références Seiko, ont été vérifiées à travers les extraits d'un moteur
  de recherche, car ces sites ont refusé ou n'ont pas servi un client automatisé.
- Les règles de tri n'ont pas encore été mesurées sur un échantillon d'annonces réelles.
- Vocabulaire couvert : français, anglais, quelques termes allemands.

## Feuille de route

| Phase | Objectif |
|---|---|
| 01 | Audit, catalogue, connecteurs, pipeline, automatisation préparée |
| 02 | Première source de prix autorisée, mesure de la qualité du tri, base PostgreSQL, statistiques par référence |
| Ensuite | Historique, comparaison, annonces atypiques, estimation avec incertitude, interface |

## Licence et crédits

Code sous [licence MIT](LICENSE). Auteur : Antonin CAVORY--DUPUIS.

La licence couvre le code, pas les données des tiers. Taux de change : Banque centrale européenne. Métadonnées de
marques : Wikidata (CC0). CADRAN est un projet indépendant, sans lien avec les marques citées.
