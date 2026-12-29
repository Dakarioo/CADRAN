# Qualité des données et des analyses, Phase 05

Contrôles faits le 29 décembre 2026 sur la base réelle. Formules : [PRICE_STATISTICS.md](../methodology/PRICE_STATISTICS.md).
Dimensions et états : [ANALYTICS_V2.md](ANALYTICS_V2.md).

## Résultat

| Point | Constat |
|---|---|
| Natures de prix séparées | Oui : cinq avec des statistiques, aucune réunion |
| Variation publiée | **Aucune.** Les conditions ne sont pas réunies |
| Indice publié | **Aucun.** Seuils inchangés |
| Traçabilité des statistiques publiques | Complète dans les neuf exports |
| Évaluation de l'identification sur de l'occasion | **Non faite** : aucune annonce d'occasion n'est lue |

## Natures de prix

| Nature | Code | Effectif | Source |
|---|---|---|---|
| Prix conseillé, neuf | `retail_list` | 576 montres | MyWatchPrices |
| Prix de commerçant, neuf | `retail_offer` | 9 652 montres | Galerie des Montres |
| Prix demandé, occasion | `asking`, **médiane de l'éditeur** | 159 références Rolex | Timepiece Hunter |
| Adjugé, frais compris | `hammer_with_fees` | 228 ventes | MostExpensiveWatches |
| Adjugé, frais non précisés | `auction_result` | 73 ventes | MostExpensiveWatches |
| Transaction confirmée | `sold` | 4 ventes, sous le seuil : aucune statistique | MostExpensiveWatches |
| Prix marteau, sans frais | `hammer` | **Absent** | |
| Estimation d'un tiers | `provider_estimate` | **Absent** | |

Une médiane calculée par un éditeur n'est pas une observation. Elle a sa propre table, `published_medians`, et son propre
export, `second_hand_market`. Elle n'entre dans aucun calcul de CADRAN : ni quartile, ni écart entre sources, ni indice.
Les natures absentes sont nommées comme telles sur la page Méthodologie et n'apparaissent dans aucun filtre.

## Historique

### Ce qui existe

| Série | Dates | Étendue | Affichée comme évolution |
|---|---|---|---|
| Prix conseillés, MyWatchPrices, montre par montre | 16, 28 et 29 décembre 2026 | 13 jours | Non |
| Médianes de MyWatchPrices | 28 et 29 décembre 2026 | 1 jour | Non |
| Prix affichés, Galerie des Montres | 28 décembre 2026 ; le 29 aussi sur GitHub | 1 jour au plus | Non |
| Médianes d'occasion, 140 références | 10 novembre et 13 décembre 2026 | 33 jours | Non : deux dates sur cinq |
| **Séries éligibles** | | | **0** |

L'édition du 16 décembre ne couvre que 390 montres : elle n'entre pas dans les médianes.
Aucun prix conseillé n'a changé entre ces dates. Deux points ne décrivent pas une évolution : la page donne les valeurs
datées dans un tableau, et dit combien de relevés manquent.

### Conditions d'une variation

| Exigence | Application |
|---|---|
| Référence identifiée | Marque et référence identiques ; un titre seulement « probable » est exclu |
| Prix comparables | Même annonce ou même référence, même source, même nature, même devise |
| Observations datées | Date du relevé, et date du prix quand la source la donne |
| Couverture suffisante | Médiane : 5 dates sur 30 jours. Montre : 2 relevés espacés de 30 jours. Variation à 7 et 30 jours : 5 annonces |
| Permission | Contrat relu au calcul et à la publication |
| Contrôles réussis | Lot refusé si plus de 30 % des prix changent brutalement |

La variation d'une marque se calcule sur les mêmes montres aux deux dates. Deux montres différentes ne sont jamais comparées
parce qu'elles portent le même nom de marque.

### Rattrapage sur GitHub

L'édition du 16 décembre de MyWatchPrices n'existait que dans la base du poste : l'historique en ligne commençait le
28 décembre. « Actualisation quotidienne » propose maintenant l'étape `archive:mywatchprices`, qui relit cette édition
publiée. Faite le 29 décembre 2026 : 390 observations reprises. À relancer après la perte de l'historique.

## Indice à composition constante

| Source | Dates hebdomadaires | Étendue | Panier | Décision |
|---|---|---|---|---|
| MyWatchPrices | 2 sur 5 | 7 jours sur 90 | 250 sur 30 | `insufficient_data` |
| Galerie des Montres | 1 sur 5 | 0 jour sur 90 | 9 652 sur 30 | `insufficient_data` |

Vérifié dans le code et par les tests : les cinq conditions doivent être réunies ensemble, les raisons du refus sont
publiées avec l'indice, et la liste des points reste vide. Une série synthétique qui remplit les conditions produit un
indice, et le site l'affiche sans autre modification. **Aucun seuil n'a été abaissé.**

Première date possible : fin mars 2027 pour MyWatchPrices, si le relevé quotidien n'est pas interrompu. Un tel indice
décrirait des prix conseillés de montres neuves, pas le marché de l'occasion.

## Identification des montres

| Contrôle | Résultat |
|---|---|
| Règles, version 4 | Hamilton, Laco, LIP et Orient reconnus |
| Montres MyWatchPrices rapprochées | 464 sur 740 ; 276 sans correspondance ; 0 ambiguë |
| Rapprochements faux trouvés à la relecture | 1 LIP « probable » et 2 Orient ambiguës, corrigés |

**Les scores publiés en Phases 02 et 03 portent sur des titres de montres neuves**, écrits par des sites marchands. Ils ne
disent rien des annonces de particuliers, souvent incomplètes ou fautives. Aucune mesure n'existe pour l'occasion.

Le protocole reste celui de [PRICE_STATISTICS.md](../methodology/PRICE_STATISTICS.md) : 300 annonces tirées au hasard,
annotées à la main avant de regarder la réponse du programme, règles figées. Il démarrera dès qu'une source d'annonces sera
autorisée :

```bash
uv run cadran sample annonces.csv --size 300 --seed 2027
uv run cadran evaluate --annotations annonces.csv --json resultats.json
```

La feuille neutralise maintenant les titres qui commencent comme une formule de tableur : ils viennent de vendeurs inconnus.

## Traçabilité

Chaque export porte, dans son enveloppe ou sur chaque ligne :

| Exigence | Champ |
|---|---|
| Source | `sources[].source_id`, `attribution`, repris sur chaque statistique |
| Licence | `sources[].license` |
| Périmètre | `perimeter` |
| Effectif | `observations`, `listings`, `references` |
| Nature du prix | `price_nature`, `price_type` |
| Date | `data_as_of`, `last_observed_on`, `price_dated_on`, `snapshot_on` |
| Méthode | `methodology`, `method_version` |
| État de fiabilité | `status` : `available`, `partial`, `insufficient_data`, `stale`, `not_authorized` |

Le site refuse un fichier dont un de ces champs manque au schéma. Un relevé qui réunit deux calculs différents est aussi
refusé.

## Comparaison entre sources

Inchangée : 16 références communes, 11 comparables, écart médian de −25,2 % entre prix conseillé et prix d'un seul
commerçant, pour des montres neuves. Aucune médiane d'occasion n'est rapprochée d'un prix neuf : pour les Rolex, seule
marque couverte, aucun prix neuf n'est autorisé.

## Limites

- Trois erreurs ne sont pas détectées : une faute de saisie plausible dans la source, un prix périmé que l'éditeur redate,
  un choix de montres orienté.
- MyWatchPrices date ses prix du 26 décembre pour des relevés du 28 et du 29. Deux relevés n'apportent donc pas deux
  informations. Les deux dates sont conservées.
- Les médianes d'occasion mêlent des montres d'état, d'année et d'équipement différents. L'éditeur ne donne aucun détail
  qui permettrait de corriger.
