# Moteur statistique

Définitions, formules et interprétation : [PRICE_STATISTICS.md](../methodology/PRICE_STATISTICS.md). Ce document décrit
l'organisation du code. Le moteur ne dépend d'aucune interface.

```mermaid
flowchart LR
    O[(observations)] --> E[analytics/engine.py<br/>lecture par source et nature de prix]
    K[contrats] --> E
    E --> S[analytics/statistics.py<br/>calcul pur]
    S --> T[(price_statistics)]
    T --> X[exports/public.py]
    K --> X
    X --> F[JSON et CSV]
```

| Module | Rôle | Dépendances |
|---|---|---|
| `analytics/statistics.py` | Quantiles, seuil, variations. Fonctions pures | Aucune base, aucune horloge |
| `analytics/engine.py` | Lit les observations, vérifie le contrat, enregistre les résultats du jour | Base, contrats |
| `exports/public.py` | Écrit les fichiers publiables | Base, contrats, état des sources |

## Déroulement

1. Pour chaque source d'annonces, le contrat est interrogé. S'il n'autorise plus l'analyse, ses statistiques sont
   supprimées et le motif figure au rapport.
2. Les prix sont lus **par source et par nature**. Aucun calcul ne réunit deux sources ou deux natures.
3. Quatre périmètres sont calculés : ensemble, marque, modèle (collection), référence.
4. Les statistiques du jour remplacent celles du même jour. Celles des jours précédents restent : elles forment
   l'évolution quotidienne.

L'étape `analytics` s'exécute après les collectes et la conservation. Seule : `uv run cadran run --only analytics`.

## Table `price_statistics`

Unicité : jour, source, nature de prix, type et clé de périmètre. Chaque ligne porte la date de calcul, la fenêtre, la
version de la méthode, la dernière observation utilisée et l'exécution qui l'a produite. Une contrainte interdit une
médiane sur une ligne `insufficient_data`.

`METHOD_VERSION` change dès qu'une formule change : deux versions ne se comparent pas.

## Réglages

| Variable | Défaut | Effet |
|---|---|---|
| `CADRAN_STATS_MIN_LISTINGS` | 5 | Montres nécessaires pour publier une valeur |
| `CADRAN_STATS_WINDOW_DAYS` | 45 | Ancienneté maximale d'un prix demandé ou affiché |
| `CADRAN_STATS_TRANSACTION_WINDOW_DAYS` | 365 | Même limite pour une vente conclue |

## Exports

`uv run cadran export` écrit dans `data/exports/public/` :

| Fichier | Contenu |
|---|---|
| `market_overview.json` | Ensemble des montres, par source et nature de prix |
| `brands_summary.json`, `.csv` | Marques, puis modèles |
| `reference_prices.json`, `.csv` | Les 53 références du catalogue, avec leur prix ou `unavailable` |
| `data_freshness.json` | Premier et dernier jour, nombre d'observations par source |
| `pipeline_status.json` | État de chaque source et de la dernière exécution |

Chaque JSON contient la date de génération, la date des dernières données, le périmètre, les sources avec licence et
mention, la nature des prix, le nombre d'observations, un avertissement et un statut : `available`, `partial` ou
`unavailable`. Un fichier sans rien à publier garde sa structure et dit `unavailable`.

Le contrat est relu à l'écriture. Un prix individuel n'apparaît que si `public_display_allowed` est accordé, une
statistique que si `public_aggregation_allowed` l'est. Les données synthétiques sont refusées.
