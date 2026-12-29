# Politique de droits sur les données

Pouvoir lire une source ne donne aucun droit sur ses données. Chaque source a donc un contrat lisible par le programme,
et **ce qui n'est pas explicitement accordé est refusé**.

## Le contrat

Un fichier JSON par source, dans `data/contracts/`. Modèle : `src/cadran/contracts/models.py`.

| Champ | Sens |
|---|---|
| `source_id`, `provider_name`, `provider_url` | Identité de la source et du fournisseur |
| `access_method`, `access_url` | Fichier ouvert, API publique, API avec identifiants, flux partenaire, aucun |
| `permission_status` | `granted`, `pending`, `not_requested`, `denied` |
| `permission_evidence` | Ce qui est affirmé, où, lu quand, et comment (`direct`, `search_index`, `written_agreement`) |
| `allowed_fields`, `price_types` | Champs et natures de prix que CADRAN peut enregistrer |
| `storage_allowed`, `retention_days` | Conservation et durée maximale en jours ; `null` si la licence n'en fixe pas |
| `historical_analysis_allowed`, `price_modeling_allowed` | Analyse dans le temps, statistiques de prix |
| `public_aggregation_allowed`, `public_display_allowed`, `redistribution_allowed` | Publication d'agrégats, d'un prix individuel, des enregistrements |
| `commercial_use_allowed`, `attribution_required`, `attribution` | Usage commercial, mention à afficher |
| `coverage_limits` | Ce que la source ne couvre pas, repris dans chaque export |
| `last_verified_at`, `expires_at` | Date de relecture, fin de l'autorisation |

Une permission vaut `granted`, `denied` ou `unknown`. Une inconnue bloque autant qu'un refus. Un contrat accordé sans
preuve, ou qui autorise le stockage avant l'accord, est refusé à la lecture.

## Ce que chaque usage exige

| Usage | Permissions nécessaires |
|---|---|
| Collecter et stocker | Accord en cours de validité, stockage |
| Calculer des statistiques | Précédentes, analyse historique, modélisation de prix |
| Publier un agrégat | Précédentes, agrégation publique |
| Publier un prix individuel | Accord, stockage, affichage public |
| Déposer la base dans un espace public | Accord, stockage, redistribution, pour **toutes** les sources présentes |

Le contrôle a lieu à chaque étape, pas seulement à la collecte :

1. avant la requête : une source fermée n'est jamais appelée (`permission_missing`) ;
2. à la réception : les champs hors contrat sont effacés, une nature de prix non prévue est rejetée ;
3. avant les statistiques : celles d'une source devenue interdite sont supprimées ;
4. avant chaque export : le contrat est relu, une permission retirée la veille est respectée ;
5. à l'étape `retention` : au-delà de `retention_days`, l'observation est effacée. Si le stockage n'est plus autorisé,
   tout ce que la source a fourni disparaît.

La base garde chaque version d'un contrat avec ses dates d'effet (`source_contracts`).

## État des sources

| Source | Statut | Stocker | Analyser | Publier un agrégat | Publier un prix | Redistribuer | Licence |
|---|---|---|---|---|---|---|---|
| `ecb` | Accordé | Oui | Oui | Oui | Oui | Oui | Réutilisation avec mention |
| `wikidata` | Accordé | Oui | Oui | Oui | Oui | Oui | CC0 1.0 |
| `mywatchprices` | Accordé | Oui | Oui | Oui | Oui | Oui | CC BY 4.0 |
| `galerie_des_montres` | Accordé | Oui | Oui | Oui | Oui | Oui | Licence Ouverte 2.0 |
| `mostexpensivewatches` | Accordé | Oui | Oui | Oui | Oui | Oui | CC BY 4.0 |
| `timepiecehunter` | Accordé | Oui | Oui | Oui | Oui | Oui | CC BY 4.0 |
| `mazalgo` | Non demandé | Non | Non | Non | Non | Non | CC BY 4.0 annoncée, droits à confirmer |
| `ebay` | Non demandé | Inconnu | Non | Non | Inconnu | Non | Contrat eBay |
| `watchcharts` | Non demandé | Inconnu | Inconnu | Non | Non | Non | Contrat commercial |
| `chrono24` | Non demandé | Non | Non | Non | Non | Non | Aucune |

`uv run cadran sources` affiche cet état à partir des fichiers.

## Mentions obligatoires

- Source : MyWatchPrices, https://mywatchprices.com/presse/ (CC BY 4.0)
- Source : Galerie des Montres, galerie-des-montres.fr (Licence Ouverte 2.0)
- Source : MostExpensiveWatches.net, Watch auction results 2026 (CC BY 4.0)
- Source : Timepiece Hunter (timepiecehunter.com), Used Rolex Asking Prices by Country (CC BY 4.0)
- Source : Banque centrale européenne

Elles accompagnent chaque export JSON et chaque ligne CSV. Les statistiques sont des transformations faites par CADRAN,
pas des données publiées par ces fournisseurs.

## Règles pour l'auteur du projet

- Relire la licence à la source avant d'ajouter ou de modifier un contrat, et noter l'adresse et la date.
- Ne jamais passer une permission à `granted` sur la foi d'un résumé, d'un forum ou d'un jeu republié par un tiers.
- Garder l'accord d'un partenaire hors du dépôt : les contrats `partner-*` sont ignorés par Git.
- Une demande d'effacement se traite avec `cadran forget` ou `cadran purge-source`, sauvegardes comprises : voir
  [BACKUP_RESTORE.md](../operations/BACKUP_RESTORE.md).
