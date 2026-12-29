# Fiabilité de l'actualisation quotidienne, Phase 03

> Constats de la Phase 03. Suite, alertes et retrait d'une source :
> [PHASE_05_DAILY_RELIABILITY.md](PHASE_05_DAILY_RELIABILITY.md).

Ce que les exécutions prouvent, ce qu'elles ne prouvent pas, et comment un défaut serait repéré. Fonctionnement du
workflow : [DAILY_AUTOMATION.md](DAILY_AUTOMATION.md). États et alertes : [MONITORING.md](MONITORING.md).

## Constat au 28 décembre 2026

> **Aucune exécution planifiée n'a encore eu lieu.** Le workflow a été publié ce jour, après 06 h 15. Le premier départ
> automatique est attendu le 29 décembre 2026 à 06 h 15, heure de Paris. Les réussites ci-dessous sont manuelles : elles
> prouvent que le pipeline fonctionne sur GitHub, pas que la planification se déclenche.

| Point | État |
|---|---|
| Workflow | Actif, visible dans l'onglet Actions |
| Horaire | `15 6 * * *`, fuseau `Europe/Paris` : 05 h 15 UTC en hiver, 04 h 15 en été |
| Déclenchement manuel | Vérifié |
| Déclenchement planifié | **Non constaté** |
| Base distante | Aucune : relais par artefact |

## Exécutions sur GitHub

| | 52324463772 | 52345838535 | 52346037519 | 52361946991 |
|---|---|---|---|---|
| Déclenchement | Manuel | Manuel | Manuel | Manuel |
| Heure UTC | 15 h 19 | 17 h 17 | 17 h 19 | 18 h 49 |
| Version | Phase 01 | Phase 02 | Phase 02 | Phase 03 |
| Résultat | Réussite | Réussite | Réussite | Réussite |
| Durée du workflow | 26 s | 54 s | 34 s | 75 s |
| Durée du pipeline | 2,1 s | 10,4 s | 2,2 s | 6,7 s |
| Taux de change, Wikidata | Reçus | Reçus | Reçus | Reçus |
| MyWatchPrices | Pas encore de source | 740 montres, 576 prix | 740 montres, 0 nouvelle observation | 740 montres, 0 nouvelle observation |
| Galerie des Montres | Pas encore de source | 9 653 prix, 35 rejets | Non échue | Non échue |
| MostExpensiveWatches | Pas encore de source | Pas encore de source | Pas encore de source | 305 ventes ajoutées |
| État précédent relu | Sans objet | Aucun à relire | 33 387 lignes | 33 553 lignes, schéma migré |
| Doublons créés | 0 | 0 | 0 | 0 |

Le troisième passage a relu l'état du deuxième, reconnu les mêmes montres et n'a rien ajouté. Le quatrième a repris le même
état avec une nouvelle version du schéma. C'est la preuve de l'idempotence entre plusieurs machines, pas d'une conservation
durable. L'allongement du quatrième vient des tests, plus nombreux, exécutés avant la collecte.

Un cinquième passage manuel, 52362657396, a suivi un correctif : une source lue chaque mois est relue une fois quand les
règles d'identification changent. Réussite en 72 s, 41 492 lignes relues, aucun doublon, et les mêmes totaux que sur le
poste.

## Exécutions sur le poste

`uv run cadran reliability` lit l'historique enregistré : onze exécutions, toutes manuelles.

| Source | Tentatives | Réussite | Durée moyenne | Lignes rejetées |
|---|---|---|---|---|
| BCE | 8 | 100 % | 0,5 s | 0 % |
| MyWatchPrices | 4 | 100 % | 0,8 s | 0 % |
| Galerie des Montres | 2 | 100 % | 7,0 s | 0,4 % |
| MostExpensiveWatches | 2 | 100 % | 0,9 s | 0 % |
| Wikidata | 8 | 62,5 % | 1,0 s | 0 % |

L'alerte sur Wikidata est réelle : le service a répondu « trop de requêtes » (429) après les nombreux essais de la
journée. Les métadonnées de marques ne servent à aucun prix. Avec si peu d'exécutions, sur un seul jour, ces taux décrivent
une journée de développement et non une fiabilité.

## Ce qui est mesuré

| Mesure | Règle |
|---|---|
| Réussite et échec | Une étape qui n'avait rien à faire (source fermée ou non échue) n'est ni l'un ni l'autre |
| Déclenchement | `schedule`, `workflow_dispatch` ou `local`, enregistré à chaque exécution. `unknown` avant la Phase 03 |
| Jours manqués | Jours sans départ planifié depuis le premier constaté |
| Volume | Dernière collecte comparée à la médiane des précédentes |
| Rejets, nouvelles annonces, nouvelles observations | Par source |
| Fichier inchangé | Même empreinte que la fois précédente, et depuis quand |
| Couverture | Marques et références connues, à chaque exécution |
| Conservation | Relais temporaire, fichier local, serveur local ou serveur distant, avec la garantie correspondante |

**Une réponse HTTP réussie n'est pas une collecte réussie.** Une étape n'est une réussite que si le fichier a la structure
attendue, un volume plausible et des prix lisibles.

## Protection contre les défauts

| Défaut | Réaction | Statut |
|---|---|---|
| Panne temporaire | Trois réessais, délai croissant ; seconde tentative du workflow après deux minutes | Testé |
| Source indisponible | Les autres continuent ; rien n'est écrit pour elle | Testé |
| Colonne disparue ou renommée | Alerte `source_schema_changed` ; collecte refusée si la colonne est nécessaire | Testé |
| Fichier vide ou effondré | Aucune annonce déclarée disparue | Testé |
| Volume en forte hausse | Alerte `collection_grew` | Testé |
| Plus de 30 % de prix modifiés brutalement | **Lot entier refusé** : une erreur d'unité est plus probable qu'un marché | Testé |
| Exécution tuée | Étapes terminées enregistrées, reprise avec `--retry-failed`, verrou libéré après 60 minutes | Testé |
| Deux exécutions simultanées | La seconde est refusée | Testé |
| Fichier partenaire trop ancien | Refusé selon `max_age_days` | Testé |
| Source fermée | Jamais appelée | Testé |

## Seuils

| Variable | Défaut | Alerte quand |
|---|---|---|
| `CADRAN_ALERT_AFTER_FAILURES` | 3 | Échecs consécutifs d'une source |
| `CADRAN_ALERT_MIN_ATTEMPTS` | 5 | Tentatives nécessaires avant de juger un taux |
| `CADRAN_ALERT_SUCCESS_RATE` | 0,8 | Taux de réussite inférieur |
| `CADRAN_ALERT_REJECTION_RATE` | 0,05 | Part de lignes rejetées supérieure |
| `CADRAN_ALERT_UNCHANGED_DAYS` | 30 | Fichier identique depuis plus longtemps que ce délai, ajouté à la fréquence de lecture |
| `CADRAN_MIN_BATCH_RATIO` | 0,5 | Volume inférieur à cette part de l'habitude |
| `CADRAN_MAX_BATCH_RATIO` | 1,5 | Volume supérieur à cette part de l'habitude |
| `CADRAN_MAX_PRICE_JUMP_SHARE` | 0,3 | Part de prix modifiés brutalement |

Ces valeurs sont des choix de prudence. Elles seront à ajuster après quelques semaines de relevés.

## Vérifier l'exécution planifiée

Après le 29 décembre 2026 à 06 h 15 :

```bash
gh run list --workflow daily.yml --event schedule --limit 5
```

ou l'onglet Actions, filtre « Event : schedule ». GitHub peut différer un départ de plusieurs minutes. Puis, dans le résumé
de l'exécution, la section « Fiabilité des collectes » doit indiquer « première le 2026-12-29 ».

Si rien ne s'est déclenché :

1. vérifier que le workflow n'est pas désactivé et que la variable `CADRAN_SCHEDULE` ne vaut pas `false` ;
2. attendre le lendemain : GitHub annonce que des départs peuvent être abandonnés en période de charge ;
3. lancer le workflow à la main pour ne pas perdre le relevé du jour.

## Limites

- Sans base distante, l'indicateur de conservation reste « aucune garantie à long terme ». Trente jours sans exécution
  effacent l'historique de GitHub.
- L'historique de GitHub et celui du poste sont distincts : chacun ne connaît que ses propres exécutions.
- Les sources actuelles ne changent pas toutes chaque jour. Une exécution quotidienne réussie n'apporte pas forcément de
  nouveau prix.
