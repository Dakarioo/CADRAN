# Preuves de la Phase 05

Relevé du 29 décembre 2026, conservé pour vérifier le [rapport](../PHASE_05_FINAL_REPORT.md). **Ces fichiers ne sont pas mis à
jour.** Pour des données récentes : `uv run cadran run`, puis `uv run cadran export`.

| Dossier | Contenu | Commande |
|---|---|---|
| `evidence/official_pages.jsonl` | 374 lectures de pages de fabricants : adresse, date, référence affichée, résultat ou motif de l'échec | `scripts/verify_catalog.py` |
| `evidence/search_index.jsonl` | 55 références Rolex : adresse officielle, nom publié et valeurs lues dans les extraits d'un moteur de recherche | Relevé manuel |
| `lighthouse/en-ligne.json` | Dix mesures du site public, mobile et ordinateur | Lighthouse 13.9.1 |
| `exports/` | Neuf fichiers JSON et deux CSV, au schéma `2.1` | `cadran export` |

Les exports viennent de la base d'un poste, dont l'historique diffère de celui de GitHub. Ils servent aussi de relevé de
secours au site, en dernier recours, et de données aux tests. Forme :
[ANALYTICS_ENGINE.md](../../docs/architecture/ANALYTICS_ENGINE.md#exports).

`second_hand_market.json` contient des médianes de prix **demandés**, calculées par leur éditeur. Aucune n'est une vente.

- Source : MyWatchPrices, https://mywatchprices.com/presse/ (CC BY 4.0)
- Source : Galerie des Montres, galerie-des-montres.fr (Licence Ouverte 2.0)
- Source : MostExpensiveWatches.net, Watch auction results 2026 (CC BY 4.0)
- Source : Timepiece Hunter (timepiecehunter.com), Used Rolex Asking Prices by Country (CC BY 4.0)
- Source : Banque centrale européenne

Les statistiques sont calculées par CADRAN : elles modifient et résument les données d'origine. Les médianes de Timepiece
Hunter sont reprises telles quelles, et converties en euros.
