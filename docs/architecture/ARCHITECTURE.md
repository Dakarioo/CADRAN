# Architecture

## Vue d'ensemble

```mermaid
flowchart LR
    K[contracts<br/>droits de chaque source] --> C
    ECB[BCE] --> C
    WD[Wikidata] --> C
    MWP[MyWatchPrices] --> C
    GDM[Galerie des Montres] --> C
    EB[eBay, fermé] -.-> C
    PF[Flux partenaire] -.-> C
    C[collectors<br/>acquisition et validation] --> N[normalization<br/>prix, devise, nature]
    N --> M[matching<br/>référence du catalogue]
    CAT[(catalog<br/>watches.json)] --> M
    M --> S[(storage<br/>SQLite ou PostgreSQL)]
    S --> Q[quality<br/>contrôles et fraîcheur]
    Q --> R[rapport JSON et Markdown]
    S --> A[analytics<br/>statistiques]
    A --> X[exports<br/>JSON et CSV publics]
    K --> A
    K --> X
    S --> H[monitoring<br/>état des sources]
```

Traits pointillés : connecteurs développés et testés sur données simulées, sans accès réel à ce jour.

## Modules

| Module | Rôle |
|---|---|
| `config/settings.py` | Configuration par variables d'environnement ou fichier `.env` |
| `contracts/` | Contrat de chaque source, lecture de `data/contracts/`, décision par usage |
| `collectors/base.py` | Client HTTP commun : réessais, cadence, budget d'appels, erreurs explicites |
| `collectors/{ecb,wikidata,product_sheets,ebay,partner_feed}` | Un connecteur par source, qui valide la structure reçue |
| `catalog/models.py` | Lecture et validation du catalogue |
| `normalization/` | Texte, prix, devises, conversion, nature de l'objet, clés de référence |
| `matching/matcher.py` | Rapprochement déterministe avec le catalogue, avec explication |
| `matching/evaluation.py` | Mesure du rapprochement, tirage d'un échantillon à annoter |
| `storage/` | Schéma, migrations, historique, conservation, sauvegardes |
| `analytics/` | Statistiques descriptives : voir [ANALYTICS_ENGINE.md](ANALYTICS_ENGINE.md) |
| `exports/public.py` | Fichiers JSON et CSV publiables |
| `monitoring/health.py` | État de chaque source : voir [MONITORING.md](../operations/MONITORING.md) |
| `quality/` | Contrôles par annonce, par lot, et fraîcheur |
| `pipelines/daily.py` | Enchaînement des étapes et métriques |
| `pipelines/transform.py` | Transformation d'une annonce, sans entrée ni sortie |
| `pipelines/fixtures.py` | Mode hors ligne sur données synthétiques |
| `cli.py`, `commands.py` | Commande `cadran` : lecture des arguments, puis une fonction par commande |

## Décisions

### Les règles d'usage sont du code

Chaque source a un contrat dans `data/contracts/`. Collecte, statistiques et exports le consultent à chaque passage, au
lieu de compter sur la mémoire du développeur. Une permission inconnue est refusée :
[DATA_LICENSE_POLICY.md](../data_sources/DATA_LICENSE_POLICY.md).

### Une étape en échec n'arrête pas les autres

Chaque étape a sa transaction. Une erreur annule les écritures de
l'étape, est classée (`quota_exhausted`, `timeout`, `malformed_response`...) et figure au rapport. L'absence d'accès
donne une étape « non exécutée », pas une erreur.

### L'incertitude reste visible

Une devise ambiguë, un taux trop ancien ou une référence incomplète produisent un
statut explicite et une valeur nulle.

### La prudence prime dans la classification

Une annonce de cadran cite souvent la référence complète de la montre. Les
règles vont du libellé le plus explicite à l'indice le plus faible, et un nom d'accessoire inexpliqué suffit à classer
l'annonce en `ambiguous`. Perdre une bonne annonce coûte moins cher que fausser une médiane.

### Un rapprochement fiable exige la référence

Le nom du modèle seul donne au mieux `probable`. Une référence absente
du catalogue n'est jamais remplacée par une voisine : `79030B` ne devient pas `79030N`.

### Une nature de prix ne se mélange pas à une autre

Prix conseillé, affiché, demandé, adjugé et estimé ont chacun leur code. Les statistiques sont calculées par source et par
nature. Aucune moyenne générale n'est produite.

### Une disparition n'est pas une vente

L'absence d'une annonce donne l'état `missing`. Seule la source peut confirmer une vente. Une collecte incomplète ou
anormalement petite ne fait disparaître personne.

### Une fiche produit n'est pas une annonce

MyWatchPrices et Galerie des Montres donnent marque et référence dans des colonnes : l'identité vient de la source. Pour
une annonce de place de marché, elle doit être déduite du titre et confirmée par le catalogue.

### Le réel et le synthétique ne se mélangent pas

Le mode `--fixtures` écrit dans `data/exports/synthetic/`. Une base
qui contient une origine refuse l'autre.

### Quatre-vingt-dix jours de taux à chaque passage

Le fichier est léger et comble seul les jours manqués.

## Écarts avec la structure proposée au départ, Phase 01

| Écart | Raison |
|---|---|
| Ni Pandas ni Polars | Les quantiles tiennent en quelques lignes, en décimal exact ; 10 000 prix se calculent en 0,3 s |
| `collectors/partner_feed` ajouté | Seule voie d'acquisition de prix sans dépendre d'une plateforme |
| `data/samples` et `scripts` absents | Les données synthétiques vivent dans `tests/fixtures`, les commandes dans `cadran` |

## Sécurité

- Secrets lus dans l'environnement, masqués dans les journaux (`SecretStr`), absents des messages d'erreur.
- Données des vendeurs éliminées dès la lecture des réponses eBay.
- XML refusé s'il déclare un type de document ou une entité.
- Actions GitHub épinglées par empreinte, permissions limitées à la lecture.
- Base déposée en artefact public seulement si toutes les licences présentes permettent la redistribution.
- Mot de passe PostgreSQL transmis à `pg_dump` par l'environnement, jamais sur la ligne de commande.
