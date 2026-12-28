# Architecture

## Vue d'ensemble

```mermaid
flowchart LR
    ECB[BCE] --> C
    WD[Wikidata] --> C
    EB[eBay, fermé] -.-> C
    PF[Flux partenaire] -.-> C
    C[collectors<br/>acquisition et validation] --> N[normalization<br/>prix, devise, nature]
    N --> M[matching<br/>référence du catalogue]
    CAT[(catalog<br/>watches.json)] --> M
    M --> S[(storage<br/>SQLite ou PostgreSQL)]
    S --> Q[quality<br/>contrôles et fraîcheur]
    Q --> R[rapport JSON et Markdown]
```

Traits pointillés : connecteurs développés et testés sur données simulées, sans accès réel à ce jour.

## Modules

| Module | Rôle |
|---|---|
| `config/settings.py` | Configuration par variables d'environnement ou fichier `.env` |
| `config/sources.py` | Règles d'usage de chaque source : statut, conservation, redistribution |
| `collectors/base.py` | Client HTTP commun : réessais, cadence, budget d'appels, erreurs explicites |
| `collectors/{ecb,wikidata,ebay,partner_feed}` | Un connecteur par source, qui valide la structure reçue |
| `catalog/models.py` | Lecture et validation du catalogue |
| `normalization/` | Texte, prix, devises, conversion, nature de l'objet, clés de référence |
| `matching/matcher.py` | Rapprochement déterministe avec le catalogue |
| `storage/` | Schéma relationnel, accès aux données, conservation |
| `quality/` | Contrôles par annonce, par lot, et fraîcheur |
| `pipelines/daily.py` | Enchaînement des étapes et métriques |
| `pipelines/transform.py` | Transformation d'une annonce, sans entrée ni sortie |
| `pipelines/fixtures.py` | Mode hors ligne sur données synthétiques |
| `cli.py` | Commande `cadran` |

## Décisions

### Les règles d'usage sont du code

Chaque source porte sa durée de conservation et ses droits dans
`config/sources.py`. Le pipeline les applique à chaque exécution, au lieu de compter sur la mémoire du développeur.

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

### Le réel et le synthétique ne se mélangent pas

Le mode `--fixtures` écrit dans `data/exports/synthetic/`. Une base
qui contient une origine refuse l'autre.

### Quatre-vingt-dix jours de taux à chaque passage

Le fichier est léger et comble seul les jours manqués.

## Écarts avec la structure proposée au départ

| Écart | Raison |
|---|---|
| Ni Pandas ni Polars | Aucun calcul tabulaire en Phase 01 ; utile pour les statistiques de la Phase 02 |
| Pas de migrations Alembic | Schéma créé d'un bloc tant qu'aucune base ne contient de données à préserver |
| `collectors/partner_feed` ajouté | Seule voie d'acquisition de prix sans dépendre d'une plateforme |
| `data/samples` et `scripts` absents | Les données synthétiques vivent dans `tests/fixtures`, les commandes dans `cadran` |

## Sécurité

- Secrets lus dans l'environnement, masqués dans les journaux (`SecretStr`), absents des messages d'erreur.
- Données des vendeurs éliminées dès la lecture des réponses eBay.
- XML refusé s'il déclare un type de document ou une entité.
- Actions GitHub épinglées par empreinte, permissions limitées à la lecture.
- Aucune base déposée en artefact : le dépôt est public.
