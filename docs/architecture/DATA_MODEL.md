# Modèle de données

Schéma défini dans `src/cadran/storage/schema.py`. Sens des champs :
[DATA_DICTIONARY.md](../data_sources/DATA_DICTIONARY.md).

```mermaid
erDiagram
    sources ||--o{ listings : publie
    sources ||--o{ exchange_rates : publie
    watches |o--o{ listings : identifie
    listings ||--o{ listing_observations : "observée un jour"
    pipeline_runs ||--o{ listing_observations : produit
    pipeline_runs ||--o{ quality_issues : relève
    listings |o--o{ quality_issues : concerne

    watches {
        text watch_id PK
        text brand
        text reference_key
    }
    sources {
        int id PK
        text code UK
        int retention_days
        bool redistribution_allowed
    }
    listings {
        int id PK
        int source_id FK
        text external_id
        text watch_id FK
        text item_kind
        text match_status
    }
    listing_observations {
        int id PK
        int listing_id FK
        int run_id FK
        date observed_on
        numeric price_amount
        numeric price_eur
        numeric fx_rate
    }
    exchange_rates {
        int id PK
        int source_id FK
        text currency
        date rate_date
        numeric rate
    }
    pipeline_runs {
        int id PK
        text run_uid UK
        text data_origin
        text status
        json steps
        json metrics
    }
    quality_issues {
        int id PK
        int run_id FK
        int listing_id FK
        text rule
        text severity
    }
```

## Unicité et idempotence

| Table | Clé d'unicité | Conséquence |
|---|---|---|
| `watches` | `brand`, `reference_key` | Deux écritures d'une référence désignent la même ligne |
| `listings` | `source_id`, `external_id` | Une annonce revue plusieurs jours reste une seule ligne |
| `listing_observations` | `listing_id`, `observed_on` | Une observation par jour ; une relance le même jour la met à jour |
| `exchange_rates` | `source_id`, `currency`, `rate_date` | Un taux corrigé par la BCE remplace l'ancien |

Le jour d'observation est le jour UTC.

## Contraintes

- Prix, montant en euros et taux strictement positifs. Un prix nul ou négatif n'est pas stocké comme montant : le texte
  d'origine et le statut `not_positive` sont conservés.
- Identifiant externe non vide, confiance entre 0 et 1, dernière observation postérieure ou égale à la première.
- Clés étrangères actives, y compris sous SQLite, où elles doivent être activées à chaque connexion.
- Horodatages sans fuseau refusés avant l'écriture.

## Index

`listings` : référence, nature, statut, empreinte, dernière observation. `listing_observations` : jour, exécution.
`quality_issues` : exécution et contrôle, annonce. `watches` : clé de référence. `pipeline_runs` : début.

## Historique, conservation et suppression

- L'historique d'une annonce est la suite de ses observations.
- `sources.retention_days` fixe la durée : 1 jour pour eBay, 365 jours pour un flux partenaire. L'étape `retention`
  supprime les observations trop anciennes, puis les annonces sans observation.
- `cadran forget <source> <identifiant>` efface une annonce, ses observations et ses anomalies.
- Une référence du catalogue n'est jamais supprimée automatiquement.

## De SQLite à PostgreSQL

Le schéma n'emploie que des types portables, et les écritures n'utilisent aucune syntaxe propre à un moteur. Sous
SQLite, les décimaux sont stockés en flottants puis arrondis à l'échelle déclarée ; PostgreSQL utilise `NUMERIC`.

Pour changer de moteur : `uv sync --extra postgres`, puis
`CADRAN_DATABASE_URL=postgresql+psycopg://utilisateur:motdepasse@hote/base`. Le workflow de vérification exécute le
pipeline complet sur un serveur PostgreSQL 17. Introduire Alembic avant la première base à préserver.
