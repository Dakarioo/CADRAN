# CADRAN

Socle de données pour observer le marché des montres neuves et d'occasion.

[![Vérification](https://github.com/Dakarioo/CADRAN/actions/workflows/ci.yml/badge.svg)](https://github.com/Dakarioo/CADRAN/actions/workflows/ci.yml)

> **État : Phase 02, premières données réelles.** CADRAN collecte 10 229 prix de montres **neuves**, issus de deux
> sources ouvertes, en garde l'historique et en tire des statistiques. **Aucun prix d'occasion ni de vente conclue n'est
> disponible** : aucune source étudiée ne l'autorise sans accord écrit.

## Problématique

Le prix d'une montre varie selon le vendeur, l'état et la devise, et « prix » désigne des choses différentes : tarif
conseillé, offre d'un commerçant, demande d'un particulier, enchère adjugée. Une médiane qui les mélange est fausse.
CADRAN construit la chaîne qui rend un prix comparable : une référence sûre, une nature de prix explicite, une devise
convertie avec un taux daté, et une source dont les droits sont établis.

À terme, le projet doit permettre de rechercher une référence, de suivre ses prix et leur dispersion, de comparer des
modèles et de repérer les annonces atypiques.

## Données disponibles

Relevé du 28 décembre 2026.

| Source | Nature du prix | Montres avec prix | Licence |
|---|---|---|---|
| [MyWatchPrices](https://mywatchprices.com/presse/) | Prix public conseillé par la marque, neuf | 576 | CC BY 4.0 |
| [Galerie des Montres](https://galerie-des-montres.fr/observatoire-montres) | Prix affiché par un commerçant, neuf | 9 653 | Licence Ouverte 2.0 |

S'y ajoutent les taux de change de la Banque centrale européenne et les métadonnées de marques de Wikidata.
Sur les 53 références du catalogue pilote, 7 ont un prix. Un instantané des résultats publiables est disponible dans
[reports/phase_02/exports](reports/phase_02/exports/README.md).

| Source fermée | Raison |
|---|---|
| eBay | Licence contraire à l'usage prévu sans accord écrit ; connecteur prêt, jamais utilisé |
| Vendeurs partenaires | Aucun accord à ce jour ; connecteur prêt |
| WatchCharts, Chrono24 | Licence payante inadaptée ; aucun accès officiel |

Aucun site n'est scrapé. Voir la [recherche de sources](docs/data_sources/PHASE_02_SOURCE_RESEARCH.md) et la
[politique de droits](docs/data_sources/DATA_LICENSE_POLICY.md).

## Fonctionnalités

- Contrat lisible par le programme pour chaque source : ce qui n'est pas accordé est refusé.
- Historique des prix par montre : apparition, changement, disparition, retrait, vente confirmée.
- Statistiques par source, marque, modèle et référence : médiane, quartiles, étendue, variations à 7 et 30 jours.
- Exports JSON et CSV avec provenance, périmètre et avertissement.
- Rapprochement explicable avec un catalogue de 53 références vérifiées.
- SQLite ou PostgreSQL, migrations, sauvegardes contrôlées, durée de conservation par source.
- Exécution quotidienne sur GitHub Actions, état de chaque source, rapport à chaque passage.

Ne sont pas développés : estimation de prix, détection d'annonces atypiques, tableau de bord, interface.

## Installation

Prérequis : [uv](https://docs.astral.sh/uv/), qui installe Python 3.12 si nécessaire.

```bash
git clone https://github.com/Dakarioo/CADRAN.git
cd CADRAN
uv sync
```

## Utilisation

```bash
uv run cadran run                # collecte, statistiques, rapport
uv run cadran stats              # statistiques par marque
uv run cadran status             # état de chaque source
uv run cadran sources            # droits de chaque source
uv run cadran export             # fichiers JSON et CSV publiables
uv run cadran backup create      # sauvegarde contrôlée de la base
uv run cadran run --fixtures     # démonstration hors ligne, sur données inventées
```

`uv run cadran --help` donne la liste complète. Le mode `--fixtures` écrit dans une base séparée : ses prix sont inventés
et ne rejoignent jamais les données réelles.

## Configuration

Aucune configuration n'est nécessaire pour les sources ouvertes. Pour le reste, copier `.env.example` vers `.env`, que
Git ignore. La base est un fichier SQLite par défaut. PostgreSQL s'active avec `CADRAN_DATABASE_URL`, et `compose.yaml`
en démarre un en local.

## Tests

```bash
uv run pytest -n auto            # tests hors ligne
uv run pytest -m network         # requêtes réelles aux quatre sources ouvertes
uv run ruff check . && uv run ruff format --check . && uv run mypy
```

Les tests PostgreSQL (`-m postgres`) demandent un serveur : le workflow de vérification les exécute à chaque envoi. Les
données de `tests/fixtures` sont inventées et déclarées comme telles.

## Organisation

```text
src/cadran/
  contracts/      droits de chaque source et décisions
  collectors/     un connecteur par source, client HTTP commun
  catalog/        lecture et validation du catalogue
  normalization/  texte, prix, devises, nature de l'objet
  matching/       rapprochement avec le catalogue et mesure
  storage/        schéma, migrations, historique, sauvegardes
  analytics/      statistiques descriptives
  exports/        fichiers publiables
  quality/        contrôles et fraîcheur
  monitoring/     état des sources
  pipelines/      enchaînement quotidien, rapport, mode hors ligne
data/catalog/     références vérifiées et enrichissement
data/contracts/   contrats des sources
docs/             architecture, sources, méthode, exploitation
reports/          rapports de phase et preuves
```

| Document | Contenu |
|---|---|
| [Architecture](docs/architecture/ARCHITECTURE.md) | Modules et décisions |
| [Stockage](docs/architecture/PERSISTENT_STORAGE.md), [modèle de données](docs/architecture/DATA_MODEL.md) | Bases, migrations, historique, tables |
| [Dictionnaire](docs/data_sources/DATA_DICTIONARY.md) | Définition des champs et des contrôles |
| [Méthode statistique](docs/methodology/PRICE_STATISTICS.md) | Formules, seuils, limites, évaluation du rapprochement |
| [Moteur statistique](docs/architecture/ANALYTICS_ENGINE.md) | Calcul et exports |
| [Automatisation](docs/operations/DAILY_AUTOMATION.md), [suivi](docs/operations/MONITORING.md) | Exécution quotidienne, états, pannes |
| [Mise en service](docs/operations/DEPLOYMENT_GUIDE.md), [sauvegardes](docs/operations/BACKUP_RESTORE.md) | Installation, restauration |
| [Vendeurs à contacter](docs/data_sources/PARTNER_PROSPECTS.md) | Prospects ; demandes en [français](docs/partnerships/PARTNERSHIP_REQUEST_FR.md) et en [anglais](docs/partnerships/PARTNERSHIP_REQUEST_EN.md) |
| [Rapport de la Phase 02](reports/PHASE_02_FINAL_REPORT.md), [de la Phase 01](reports/PHASE_01_FINAL_REPORT.md) | Résultats, limites, suite |

## Limites

- Toutes les données de prix portent sur des montres neuves. Elles ne disent rien de l'occasion ni des ventes réelles.
- Chaque source décrit un catalogue choisi par son éditeur, pas le marché. Les deux ne se comparent pas.
- Aucune des 34 références Rolex, Omega et Tudor du catalogue n'a de prix.
- L'historique commence en décembre 2026 : les variations à 7 et 30 jours ne sont pas encore calculables.
- Sans base distante, l'état gardé par GitHub Actions est temporaire. L'historique durable est local.
- Le rapprochement est mesuré sur des fiches produit, pas sur des annonces de particuliers.

## Feuille de route

| Phase | Objectif |
|---|---|
| 01 | Audit, catalogue, connecteurs, pipeline |
| 02 | Premiers prix réels, droits, historique, statistiques, automatisation |
| 03 | Premier accord avec un vendeur d'occasion, mesure du rapprochement sur ses annonces, base distante |
| Ensuite | Comparaison, annonces atypiques, estimation avec incertitude, interface |

## Licence et crédits

Code sous [licence MIT](LICENSE). Auteur : Antonin CAVORY--DUPUIS.

La licence couvre le code, pas les données des tiers :

- Source : MyWatchPrices, https://mywatchprices.com/presse/ (CC BY 4.0)
- Source : Galerie des Montres, galerie-des-montres.fr (Licence Ouverte 2.0)
- Source : Banque centrale européenne
- Source : Wikidata (CC0)

Les statistiques sont calculées par CADRAN à partir de ces données. CADRAN est un projet indépendant, sans lien avec les
marques et les fournisseurs cités.
