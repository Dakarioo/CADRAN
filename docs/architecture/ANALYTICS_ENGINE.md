# Moteur statistique

Organisation du code. Dimensions, états et indice : [ANALYTICS_V2.md](../analytics/ANALYTICS_V2.md). Formules :
[PRICE_STATISTICS.md](../methodology/PRICE_STATISTICS.md). Le moteur ne dépend d'aucune interface.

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
| `analytics/coverage.py` | Marques et références par source, taux de remplissage, recoupements | Base |
| `analytics/comparison.py` | Écart entre deux sources pour une même montre neuve | Base |
| `analytics/index.py` | Indice à composition constante, ou la liste des conditions manquantes | Aucune base |
| `exports/models.py` | Forme des fichiers publics, version du schéma | Aucune |
| `exports/public.py` | Remplit ces modèles | Base, contrats, état des sources |
| `exports/writer.py` | Écrit JSON, CSV et schémas | Fichiers |

## Déroulement

1. Pour chaque source d'annonces, le contrat est interrogé. S'il n'autorise plus l'analyse, ses statistiques sont
   supprimées et le motif figure au rapport.
2. Les prix sont lus **par source et par nature**. Aucun calcul ne réunit deux sources ou deux natures.
3. Sept périmètres sont calculés : ensemble, marque, modèle (collection), référence, catégorie, pays, état. Une vente
   documentée sans référence compte pour sa marque, jamais pour une référence.
4. Les statistiques du jour remplacent celles du même jour. Celles des jours précédents restent : elles forment
   l'évolution quotidienne.

L'étape `analytics` s'exécute après les collectes et la conservation. Seule : `uv run cadran run --only analytics`.

## Table `price_statistics`

Unicité : jour, source, nature de prix, type et clé de périmètre. Chaque ligne porte la date de calcul, la fenêtre, la
version de la méthode, la dernière observation utilisée et l'exécution qui l'a produite. Une contrainte interdit une
médiane sur une ligne `insufficient_data`.

`METHOD_VERSION` vaut `2`. Elle change dès qu'une formule ou un périmètre change ; la note de version dit si une série peut
traverser le changement.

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
| `market_overview.json` | Couverture, puis statistiques d'ensemble, par catégorie, pays et état |
| `brands_summary.json`, `.csv` | Marques, puis modèles |
| `reference_prices.json`, `.csv` | Toutes les références vérifiées, avec leurs prix ou `insufficient_data` |
| `price_history.json` | Médianes par jour, prix successifs des références, indices |
| `price_comparison.json` | Écart entre prix conseillé et prix affiché |
| `second_hand_market.json` | Médianes de prix demandés d'occasion, par référence et par pays, reprises de leur éditeur |
| `source_coverage.json` | Ce que couvre chaque source, recoupements, sources fermées et raison |
| `data_freshness.json` | Premier et dernier jour, nombre d'observations par source |
| `pipeline_status.json` | État de chaque source, dernière exécution, nature de la conservation |

Chaque JSON contient la version du schéma, l'origine des données, la date de génération, la date des dernières données, le
périmètre, les sources avec licence et mention, la nature des prix, le nombre d'observations, la méthode, les restrictions,
un avertissement et un état. Un fichier sans rien à publier garde sa structure et dit `insufficient_data`.

### Schéma 2.1

`schemas/exports/2.1/` contient un schéma JSON et un exemple par fichier. Les exemples sont **synthétiques**
(`data_origin: synthetic`) : un site doit refuser de les afficher comme des données réelles. Un champ facultatif de plus
augmente le second chiffre ; un champ retiré, renommé ou changé de type augmente le premier. `uv run cadran export-schemas`
les régénère, et un test échoue si le code et les schémas divergent. La version 2.1 ajoute `second_hand_market`. Le dossier
`2.0` reste dans le dépôt : le site doit pouvoir relire une publication écrite dans l'ancienne version.

Par rapport à la Phase 02 : trois fichiers nouveaux, `unavailable` remplacé par des états plus précis.
Le contrat est relu à l'écriture. Un prix individuel n'apparaît que si `public_display_allowed` est accordé, une
statistique que si `public_aggregation_allowed` l'est. Les données synthétiques sont refusées. Une cellule CSV qui commencerait par
`=`, `+`, `-` ou `@` est neutralisée : un tableur ne l'exécute pas.
