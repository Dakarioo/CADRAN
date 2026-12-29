# CADRAN

Observatoire des prix et des références horlogères. *Observer les montres. Comprendre les prix.*

[![Vérification](https://github.com/Dakarioo/CADRAN/actions/workflows/ci.yml/badge.svg)](https://github.com/Dakarioo/CADRAN/actions/workflows/ci.yml)
[![Publication du site](https://github.com/Dakarioo/CADRAN/actions/workflows/pages.yml/badge.svg)](https://github.com/Dakarioo/CADRAN/actions/workflows/pages.yml)

**Site : <https://dakarioo.github.io/CADRAN/>**

[![Page d'accueil du site : titre, chiffres du relevé et intervalle des prix par marque](reports/phase_04b/captures/apercu.png)](https://dakarioo.github.io/CADRAN/)

CADRAN collecte chaque jour des prix de montres dans des sources ouvertes, les rapproche de références vérifiées, calcule
des statistiques et les publie sur un site consultable par tous. Chaque prix y garde sa nature, sa source et sa date.

| Partie | Rôle | Technique |
|---|---|---|
| Moteur de données | Collecte, droits, rapprochement, historique, statistiques | Python 3.12, SQLAlchemy, SQLite ou PostgreSQL |
| Site | Catalogue, fiches, analyses, comparateur, méthode | React, TypeScript, Vite |
| Automatisation | Collecte quotidienne, tests, publication | GitHub Actions, GitHub Pages |

> **Ce que les données couvrent.** 10 228 prix de montres **neuves**, 305 résultats de ventes d'au moins 250 000 dollars, et,
> pour l'occasion, des **médianes de prix demandés sur 159 références Rolex**, calculées par leur éditeur. Aucune vente
> d'occasion courante n'est connue, et aucune autre marque n'est couverte : il faut l'accord écrit d'un vendeur, et aucun n'a
> encore été contacté. L'historique durable est local ; aucune base distante n'est en service.

## Problématique

Le prix d'une montre varie selon le vendeur, l'état et la devise, et « prix » désigne des choses différentes : tarif
conseillé, offre d'un commerçant, demande d'un particulier, enchère adjugée. Une médiane qui les mélange est fausse.
CADRAN construit la chaîne qui rend un prix comparable : une référence sûre, une nature de prix explicite, une devise
convertie avec un taux daté, et une source dont les droits sont établis.

Le site permet de rechercher une référence, de lire ses prix par source, de comparer des modèles et de consulter leur
dispersion. Le suivi dans le temps apparaîtra quand l'historique sera suffisant.

## Données disponibles

Relevé du 29 décembre 2026.

| Source | Nature du prix | Effectif | Licence |
|---|---|---|---|
| [MyWatchPrices](https://mywatchprices.com/presse/) | Prix public conseillé par la marque, neuf | 576 montres | CC BY 4.0 |
| [Galerie des Montres](https://galerie-des-montres.fr/observatoire-montres) | Prix affiché par un commerçant, neuf | 9 652 montres | Licence Ouverte 2.0 |
| [MostExpensiveWatches](https://mostexpensivewatches.net/terms) | Résultat d'enchère ou de vente, au moins 250 000 dollars | 305 ventes | CC BY 4.0 |
| [Timepiece Hunter](https://huggingface.co/datasets/timepiecehunter/used-rolex-prices) | Médiane mensuelle de prix **demandés**, occasion, Rolex | 159 références | CC BY 4.0 |

S'y ajoutent les taux de change de la Banque centrale européenne et les métadonnées de marques de Wikidata.

| Catalogue | Références | Usage |
|---|---|---|
| Vérifié | 565, douze marques, dont 323 avec un prix du neuf et 68 avec une médiane d'occasion | Identifie les annonces |
| Candidat | 546, Casio surtout | En attente de vérification, **jamais présenté comme validé** |

Instantané des résultats publiables : [reports/phase_05/exports](reports/phase_05/README.md).

| Source fermée | Raison |
|---|---|
| eBay | Licence contraire à l'usage prévu sans accord écrit ; connecteur prêt, jamais utilisé |
| Vendeurs partenaires | Aucun accord à ce jour ; connecteur prêt, [messages rédigés](docs/partnerships/PHASE_05_CONTACT_READY.md) et non envoyés |
| Mazalgo | Licence ouverte annoncée, mais une page de l'éditeur désigne une origine qui interdit la reprise ; question à poser |
| WatchCharts, Chrono24 | Licence payante inadaptée ; aucun accès officiel |

Aucun site n'est scrapé pour ses prix. Voir l'[enquête sur l'occasion](docs/data_sources/PHASE_05_SECOND_HAND_RESEARCH.md),
la [stratégie de partenariat](docs/partnerships/PHASE_05_PARTNERSHIP_STRATEGY.md) et la
[politique de droits](docs/data_sources/DATA_LICENSE_POLICY.md).

## Fonctionnalités

### Site

- Catalogue de 565 références vérifiées : recherche, filtres, tri, adresse partageable.
- Fiche par montre : caractéristiques, prix par nature et par source, écart entre sources, relevés passés, exports.
- Comparateur de deux à quatre montres ; un écart n'est donné qu'entre prix de même nature et de même source.
- Analyses par marque, catégorie et lieu de vente, chacune avec son tableau de valeurs.
- Prix demandés d'occasion pour Rolex, par pays, séparés de tout le reste et présentés comme des demandes.
- Méthode, droits des sources, limites et état des données.
- Actualisation après chaque collecte quotidienne ; si un prix ou un taux manque, l'ancien relevé reste, avec sa date.
- Chaque publication dans son propre dossier : une page ne mélange jamais deux relevés.

### Moteur

- Contrat lisible par le programme pour chaque source : ce qui n'est pas accordé est refusé.
- Historique des prix par montre : apparition, changement, disparition, retrait, vente confirmée.
- Statistiques par source, marque, modèle, référence, catégorie et pays : médiane, quartiles, dispersion, variations.
- Écart entre prix conseillé et prix affiché d'une même montre neuve ; indice à composition constante, publié seulement
  quand l'historique suffit.
- Exports JSON et CSV au schéma versionné, avec provenance, périmètre et avertissement.
- Rapprochement explicable avec un catalogue à deux niveaux, vérifié et candidat.
- SQLite ou PostgreSQL : migrations, transfert vérifié de l'un à l'autre, sauvegardes chiffrées et essayées.
- Exécution quotidienne sur GitHub Actions, reprise après interruption, indicateurs de fiabilité.
- Bilan quotidien indépendant et alertes par GitHub ; retrait d'une source sans attendre une nouvelle collecte.

Ne sont pas développés : estimation de prix, détection d'annonces atypiques, comptes et alertes.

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
uv run cadran coverage           # ce que couvre chaque source
uv run cadran reliability        # réussites, durées et volumes dans le temps
uv run cadran sources            # droits de chaque source
uv run cadran export             # fichiers JSON et CSV publiables
uv run cadran backup run         # sauvegarde, contrôle, essai de restauration, rotation
uv run cadran run --fixtures     # démonstration hors ligne, sur données inventées
```

Le site se lance avec Node.js 26, sans exécuter le moteur :

```bash
cd web
npm ci
npm run dev                      # http://127.0.0.1:5504/CADRAN/
```

`uv run cadran --help` donne la liste complète. Le mode `--fixtures` écrit dans une base séparée : ses prix sont inventés
et ne rejoignent jamais les données réelles.

## Configuration

Aucune configuration n'est nécessaire pour les sources ouvertes. Pour le reste, copier `.env.example` vers `.env`, que
Git ignore. La base est un fichier SQLite par défaut. PostgreSQL s'active avec `CADRAN_DATABASE_URL` : installation
locale et hébergements étudiés dans [POSTGRESQL_DEPLOYMENT.md](docs/infrastructure/POSTGRESQL_DEPLOYMENT.md).

## Tests

```bash
uv run pytest -n auto            # tests hors ligne
uv run pytest -m network         # requêtes réelles aux six sources ouvertes
uv run ruff check . && uv run ruff format --check . && uv run mypy

cd web
npm run check                    # données, types, style, tests, construction
npm run test:e2e                 # scénarios et accessibilité dans un navigateur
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
  analytics/      statistiques, couverture, comparaison, indice
  exports/        fichiers publiables
  quality/        contrôles et fraîcheur
  monitoring/     état des sources, fiabilité, bilan quotidien
  pipelines/      enchaînement quotidien, rapport, mode hors ligne
web/              site public
identite/         recherche d'identité et prototypes de la Phase 04A
data/catalog/     références vérifiées, candidates, enrichissement
data/contracts/   contrats des sources
schemas/          schémas des exports et exemples synthétiques
scripts/          vérification du catalogue, évaluation indépendante
docs/             architecture, sources, méthode, exploitation
reports/          rapports de phase et preuves
```

| Document | Contenu |
|---|---|
| [Site](web/README.md) : [architecture](docs/web/FRONTEND_ARCHITECTURE.md), [identité](docs/web/DESIGN_IMPLEMENTATION.md), [données](docs/web/DATA_INTEGRATION.md) | Choix techniques, fidélité au prototype, contrôles avant publication |
| [Publication](docs/web/GITHUB_PAGES_DEPLOYMENT.md), [accessibilité](docs/web/ACCESSIBILITY.md), [tests](docs/web/TESTING.md) | GitHub Pages, contrôles WCAG 2.2, scénarios |
| [Architecture du moteur](docs/architecture/ARCHITECTURE.md) | Modules et décisions |
| [Stockage](docs/architecture/PERSISTENT_STORAGE.md), [modèle de données](docs/architecture/DATA_MODEL.md) | Bases, migrations, historique, tables |
| [PostgreSQL](docs/infrastructure/POSTGRESQL_DEPLOYMENT.md), [transfert](docs/infrastructure/DATABASE_MIGRATION.md), [sauvegardes](docs/infrastructure/BACKUP_STRATEGY.md) | Installation, hébergement, migration, copies |
| [PostgreSQL distant](docs/infrastructure/PHASE_05_DATABASE_DEPLOYMENT.md), [persistance](docs/infrastructure/PHASE_05_PERSISTENCE_VALIDATION.md), [plan de sauvegarde](docs/infrastructure/PHASE_05_BACKUP_PLAN.md) | Procédure de mise en service, preuves sur données réelles, copies hors du poste |
| [Extension du catalogue](docs/catalog/PHASE_05_CATALOG_EXPANSION.md), [Phase 03](docs/catalog/CATALOG_EXPANSION_REPORT.md) | Couverture, références ajoutées, comparaison entre sources |
| [Dictionnaire](docs/data_sources/DATA_DICTIONARY.md) | Définition des champs et des contrôles |
| [Méthode statistique](docs/methodology/PRICE_STATISTICS.md) | Formules, seuils, limites, évaluation du rapprochement |
| [Analyse, version 2](docs/analytics/ANALYTICS_V2.md), [moteur](docs/architecture/ANALYTICS_ENGINE.md), [qualité](docs/analytics/PHASE_05_DATA_QUALITY.md) | Dimensions, états, indice ; calcul et exports ; traçabilité |
| [Automatisation](docs/operations/DAILY_AUTOMATION.md), [fiabilité](docs/operations/PHASE_05_DAILY_RELIABILITY.md), [suivi](docs/operations/MONITORING.md) | Exécution quotidienne, constats, alertes, retrait d'une source |
| [Sécurité](docs/security/PHASE_05_SECURITY_AUDIT.md) | Audit, dépendances, secrets, fichiers reçus |
| [Mise en service](docs/operations/DEPLOYMENT_GUIDE.md), [restauration](docs/operations/BACKUP_RESTORE.md) | Installation, publication des exports, restauration |
| [Stratégie pour l'occasion](docs/partnerships/SECOND_HAND_DATA_STRATEGY.md), [proposition d'essai](docs/partnerships/PARTNER_PILOT_PROPOSAL.md), [prospects](docs/data_sources/PARTNER_PROSPECTS.md) | Voies étudiées, dossier pour un vendeur, contacts |
| [Laboratoire d'identité](identite/README.md) | Trois directions comparées ; L'Observatoire a été retenue |
| Rapports de phase : [05](reports/PHASE_05_FINAL_REPORT.md), [04B](reports/PHASE_04B_FINAL_REPORT.md), [04A](identite/reports/PHASE_04A_FINAL_REPORT.md), [03](reports/PHASE_03_FINAL_REPORT.md), [02](reports/PHASE_02_FINAL_REPORT.md), [01](reports/PHASE_01_FINAL_REPORT.md) | Résultats, limites, suite |

## Limites

- Les prix portent sur des montres neuves, ou sur des ventes d'au moins 250 000 dollars. Pour l'occasion, une seule source
  donne des médianes de prix demandés, pour Rolex seulement, sans tenir compte de l'état ni des papiers.
- Chaque source décrit un catalogue choisi par son éditeur, pas le marché. Seules 16 références figurent dans deux sources.
- Aucune référence Omega, Tudor, Laco ou Orient du catalogue n'a de prix, et aucune Rolex n'a de prix neuf.
- Les fiches sont peu remplies : 13 % des 565 ont un mouvement, 19 % un matériau.
- L'historique commence en décembre 2026 : ni les variations à 7 et 30 jours, ni l'indice ne sont encore calculables.
- Sans base distante, l'état gardé par GitHub Actions est temporaire. L'historique durable est local.
- Le rapprochement est mesuré sur des fiches produit, pas sur des annonces de particuliers.

## Feuille de route

| Phase | Objectif |
|---|---|
| 01 | Audit, catalogue, connecteurs, pipeline |
| 02 | Premiers prix réels, droits, historique, statistiques, automatisation |
| 03 | Catalogue étendu, transfert vers PostgreSQL, fiabilité, dossiers de partenariat, exports versionnés |
| 04A | Identité visuelle et trois prototypes interactifs locaux |
| 04B | Site public L'Observatoire, publication automatique |
| 05 | Première source d'occasion ouverte, catalogue étendu, publication atomique, surveillance, sauvegardes hors du poste préparées |
| 06, proposée | Base distante en service, premier flux d'un vendeur, évaluation sur 300 annonces d'occasion |
| Ensuite | Annonces atypiques, puis estimation avec incertitude, si les données le permettent |

## Licence et crédits

Code sous [licence MIT](LICENSE). Auteur : Antonin CAVORY--DUPUIS.

La licence couvre le code, pas les données des tiers :

- Source : MyWatchPrices, https://mywatchprices.com/presse/ (CC BY 4.0)
- Source : Galerie des Montres, galerie-des-montres.fr (Licence Ouverte 2.0)
- Source : MostExpensiveWatches.net, Watch auction results 2026 (CC BY 4.0)
- Source : Timepiece Hunter (timepiecehunter.com), Used Rolex Asking Prices by Country (CC BY 4.0)
- Source : Banque centrale européenne
- Source : Wikidata (CC0)

Les statistiques sont calculées par CADRAN à partir de ces données. CADRAN est un projet indépendant, sans lien avec les
marques et les fournisseurs cités.
