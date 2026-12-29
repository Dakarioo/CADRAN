# Modèle de données

Schéma défini dans `src/cadran/storage/schema.py`, créé et modifié par les migrations. Sens des champs :
[DATA_DICTIONARY.md](../data_sources/DATA_DICTIONARY.md). Installation, migrations et historique :
[PERSISTENT_STORAGE.md](PERSISTENT_STORAGE.md).

```mermaid
erDiagram
    providers ||--o{ sources : fournit
    sources ||--o{ source_contracts : "régie par"
    sources ||--o{ price_statistics : "résumée par"
    listings ||--o{ listing_events : "a connu"
    pipeline_runs ||--o{ listing_events : constate
    pipeline_runs |o--o{ price_statistics : calcule
    sources ||--o{ listings : publie
    sources ||--o{ exchange_rates : publie
    sources ||--o{ published_medians : publie
    pipeline_runs ||--o{ published_medians : enregistre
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
    providers {
        int id PK
        text name UK
    }
    source_contracts {
        int id PK
        int source_id FK
        text content_hash
        json terms
        datetime effective_from
        datetime effective_to
    }
    listings {
        int id PK
        int source_id FK
        text external_id
        text state
        text brand
        text reference_key
        text watch_id FK
        text item_kind
        text match_status
        text gtin
        text condition_grade
    }
    run_locks {
        text name PK
        text holder
        datetime expires_at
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
    listing_events {
        int id PK
        int listing_id FK
        text event_type
        datetime occurred_at
        numeric old_price
        numeric new_price
    }
    price_statistics {
        int id PK
        int source_id FK
        date as_of
        text price_type
        text scope_type
        text scope_key
        text status
        numeric median_eur
    }
    publications {
        int id PK
        datetime published_at
        json files
    }
    published_medians {
        int id PK
        int source_id FK
        date snapshot_on
        text brand
        text reference_key
        text area
        text price_type
        numeric amount
        numeric amount_eur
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
        text trigger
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
| `published_medians` | `source_id`, `snapshot_on`, `brand`, `reference_key`, `area` | Une édition relue ne crée aucun doublon ; une valeur différente est signalée, pas écrasée |
| `price_statistics` | `as_of`, `source_id`, `price_type`, `scope_type`, `scope_key` | Un calcul refait le même jour remplace le précédent |

Le jour d'observation est le jour UTC. `run_locks` contient au plus une ligne, le temps d'une exécution : ce n'est pas une
donnée d'historique et elle n'est pas transférée.

## Contraintes

- Prix, montant en euros et taux strictement positifs. Un prix nul ou négatif n'est pas stocké comme montant : le texte
  d'origine et le statut `not_positive` sont conservés.
- Identifiant externe non vide, confiance entre 0 et 1, dernière observation postérieure ou égale à la première.
- Clés étrangères actives, y compris sous SQLite, où elles doivent être activées à chaque connexion.
- Horodatages sans fuseau refusés avant l'écriture.
- Aucune médiane sur une statistique `insufficient_data`.

## Index

`listings` : référence, marque et clé de référence, GTIN, nature, statut, état, empreinte, dernière observation.
`listing_events` : annonce et date, type. `price_statistics` : périmètre. `source_contracts` : source et date de fin. `listing_observations` : jour, exécution.
`quality_issues` : exécution et contrôle, annonce. `watches` : clé de référence. `pipeline_runs` : début.

## Historique, conservation et suppression

- L'historique d'une annonce est la suite de ses observations. `listing_events` en retient les changements.
- `source_contracts` garde chaque version des droits appliqués ; la version en vigueur n'a pas de date de fin.
- `sources.retention_days`, recopié du contrat, fixe la durée ; nul si la licence n'en impose aucune. L'étape `retention`
  supprime les observations trop anciennes, leurs événements et statistiques, puis les annonces sans observation.
- `cadran forget <source> <identifiant>` efface une annonce, ses observations et ses anomalies.
- Une référence du catalogue n'est jamais supprimée automatiquement.

## De SQLite à PostgreSQL

Le schéma n'emploie que des types portables, et les écritures n'utilisent aucune syntaxe propre à un moteur. Sous
SQLite, les décimaux sont stockés en flottants puis arrondis à l'échelle déclarée ; PostgreSQL utilise `NUMERIC`.

Le workflow de vérification exécute le pipeline, les migrations, le transfert et les sauvegardes sur PostgreSQL 17.
Changer de moteur : [DATABASE_MIGRATION.md](../infrastructure/DATABASE_MIGRATION.md).
