# Suivi du fonctionnement

## Consulter

```bash
uv run cadran status      # état de chaque source ; code de sortie 1 si une source est en échec
uv run cadran freshness   # âge des données
uv run cadran reliability # historique : réussites, durées, volumes, déclenchements
```

| Sortie | Contenu | Lecteur |
|---|---|---|
| `reports/runs/<date>-<id>.md` et `.json` | Une exécution : étapes, volumes, anomalies, fraîcheur | Humain, programme |
| `reports/runs/status.json` | État complet, avec alertes | Programme |
| `data/exports/public/pipeline_status.json` | Même état, sans les alertes | Futur site |
| `reports/runs/reliability.json` | Indicateurs de fiabilité sur 30 jours | Programme |
| Résumé de l'exécution GitHub | Rapport et état | Humain |

## États d'une source

| État | Condition |
|---|---|
| `healthy` | A réellement répondu, données à jour, aucun signal suspect |
| `degraded` | Dernier essai en échec, volume suspect, données périmées, contrat bientôt expiré, ou jamais exécutée |
| `failed` | Trois échecs consécutifs (`CADRAN_ALERT_AFTER_FAILURES`), ou aucune réussite connue |
| `disabled` | Écartée par la configuration, sans connecteur, ou sans identifiants |
| `waiting_for_permission` | Le contrat n'autorise pas la collecte |

**Une source sans accès réel n'est jamais `healthy`**, même si l'exécution réussit. L'état général est le pire des états
parmi les sources actives.

## Mesures par source

| Mesure | Champ |
|---|---|
| Dernier essai, dernière réussite | `last_attempt_at`, `last_success_at` |
| Échecs consécutifs, dernière erreur | `consecutive_failures`, `last_error_code` |
| Durée du dernier essai | `duration_s` |
| Enregistrements reçus, prix exploitables, rejets | `fetched`, `valid_prices`, `rejected` |
| Part des enregistrements dont marque et référence sont connues | `matching_rate` |
| Observations en base | `observations` |
| Date de la dernière donnée | `last_value` |

S'ajoutent la dernière exécution, la dernière exécution réussie, la dernière publication d'exports et les anomalies du
dernier passage. L'état est déduit des 60 dernières exécutions.

`matching_rate` mesure l'identification, pas le rapprochement avec le catalogue pilote. Pour une source qui fournit
marque et référence, il est élevé par construction.

## Signaux suspects

| Contrôle | Déclenchement | Conséquence |
|---|---|---|
| `no_record` | Réponse vide | `degraded`, aucune disparition déduite |
| `collection_shrunk` | Moins de la moitié des annonces attendues | `degraded`, aucune disparition déduite |
| `collection_truncated` | Quota atteint ou pages restantes | `degraded`, aucune disparition déduite |
| `collection_grew` | Plus de 1,5 fois le volume habituel | `degraded` |
| `source_schema_changed` | Colonnes ajoutées ou retirées | `degraded` |
| `too_many_unmatched` | Plus de la moitié des montres sans identité | Signalé au rapport |
| `price_jump` | Prix modifié de plus de 40 % | Signalé au rapport, valeur conservée |

Une anomalie est signalée, jamais corrigée en silence.

## Fiabilité dans le temps

L'état dit ce qui se passe aujourd'hui, `cadran reliability` ce qui s'est passé depuis 30 jours. Mesures, seuils et
constats : [DAILY_RELIABILITY_REPORT.md](DAILY_RELIABILITY_REPORT.md).

## Alertes

Deux niveaux se complètent. Le premier vient du pipeline : après trois échecs consécutifs d'une source, l'alerte figure dans `cadran status`, dans `status.json` et dans le résumé
GitHub. L'exécution GitHub est alors en échec, ce qui déclenche la notification standard de GitHub. Aucun service externe
n'est utilisé.

Le second vient du bilan quotidien, qui regarde la chaîne de l'extérieur et voit aussi une exécution qui n'est pas partie :
[alertes et seuils](PHASE_05_DAILY_RELIABILITY.md#alertes). Sur un poste : `uv run cadran watch --help`.

## État réel au 28 décembre 2026, base locale, Phase 02

| Source | État | Dernier relevé |
|---|---|---|
| BCE | `healthy` | 1 827 taux |
| MyWatchPrices | `healthy` | 740 montres, 576 prix, 0 rejet |
| Galerie des Montres | `healthy` | 9 801 lignes, 9 653 prix, 35 rejets |
| Wikidata | `failed`, alerte levée | Première lecture réussie, puis trois refus : panne chez Wikidata, limite temporaire d'une requête par minute |
| eBay, WatchCharts, Chrono24 | `waiting_for_permission` | Aucun |
