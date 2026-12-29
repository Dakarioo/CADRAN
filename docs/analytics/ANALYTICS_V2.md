# Moteur analytique, version 2

Dimensions, indicateurs, états, comparaison entre sources et indice. Formules des quantiles et des variations :
[PRICE_STATISTICS.md](../methodology/PRICE_STATISTICS.md). Organisation du code :
[ANALYTICS_ENGINE.md](../architecture/ANALYTICS_ENGINE.md). Chiffres du 28 décembre 2026, avant la Phase 05 ; contrôles et
chiffres suivants : [PHASE_05_DATA_QUALITY.md](PHASE_05_DATA_QUALITY.md).

## Ce qui change

| Version 1 | Version 2 |
|---|---|
| Ensemble, marque, modèle, référence | Plus catégorie, pays de vente et état |
| Quartiles, étendue, écart interquartile | Plus la dispersion relative |
| `available`, `partial`, `unavailable` | Cinq états, dont `stale` et `not_authorized` |
| Prix de montres neuves | Plus des résultats de ventes |
| Aucune comparaison entre sources | Écart entre prix conseillé et prix affiché d'une même montre |
| Aucun indice | Indice à composition constante, publié seulement si l'historique le permet |

Les valeurs calculées par la version 1 se calculent de la même façon en version 2 : une série peut traverser les deux.

## Dimensions

| Dimension | Origine | Disponible aujourd'hui |
|---|---|---|
| Source et nature de prix | Contrat | Oui. **Jamais réunies** |
| Marque, modèle, référence | Source ou catalogue | Oui |
| Catégorie | Style donné par la source | MyWatchPrices seulement |
| Pays | Ville de la vente | MostExpensiveWatches seulement |
| État de la montre | Fournisseur, par correspondance déclarée | **Aucune source** |
| Période | Date du relevé ou de la vente | Oui |

Une dimension absente donne une liste vide, jamais une valeur supposée.

## Indicateurs

| Indicateur | Définition |
|---|---|
| Nombre de montres, de références, de relevés | Une montre vue trente jours compte une fois |
| Q1, médiane, Q3, minimum, maximum | Euros, à partir de cinq montres |
| Dispersion | (Q3 − Q1) / médiane. Comparable d'une marque chère à une marque bon marché |
| Variations à 7 et 30 jours | Médiane des variations des mêmes montres |
| Écart entre deux sources | (prix affiché − prix conseillé) / prix conseillé |
| Indice à composition constante | Moyenne géométrique des rapports de prix d'un même panier |
| Couverture | Références du catalogue vues, et avec prix |

Aucune moyenne arithmétique n'est publiée : quelques prix très élevés la déplaceraient.

## États

| État | Sens | Exemple actuel |
|---|---|---|
| `available` | Valeur calculée sur toutes les données attendues | Prix d'une référence relevé aujourd'hui |
| `partial` | Valeur exacte pour une source dont le périmètre est limité | Toute statistique d'ensemble : aucune source ne couvre le marché |
| `insufficient_data` | Moins de cinq montres, ou historique trop court | Marque présente deux fois ; indice |
| `stale` | Dernier relevé trop ancien pour la source | Aucun |
| `not_authorized` | Le contrat interdit la publication | Aucun parmi les données en base |

`insufficient_data` et `not_authorized` ne portent aucune valeur ; `stale` garde la dernière valeur connue, avec sa date.
**Une absence n'est jamais remplacée par une estimation.**

## Résultats

| Source | Nature | Montres | Q1 | Médiane | Q3 | Dispersion |
|---|---|---|---|---|---|---|
| Galerie des Montres | Prix affiché, neuf | 9 652 | 87,60 € | 111,30 € | 143,40 € | 0,50 |
| MyWatchPrices | Prix conseillé, neuf | 576 | 199,00 € | 285,00 € | 390,00 € | 0,67 |
| MostExpensiveWatches | Adjugé, frais compris | 228 | 331 173 € | 515 961 € | 1 389 041 € | 2,05 |
| MostExpensiveWatches | Adjugé, frais non précisés | 73 | 363 160 € | 658 771 € | 1 257 093 € | 1,36 |
| MostExpensiveWatches | Vente confirmée | 4 | `insufficient_data` | | | |

Ces lignes **ne se comparent pas entre elles** : ni les montres, ni la nature du prix ne coïncident. Le fichier d'enchères
ne retient que les lots d'au moins 250 000 dollars, donc sa médiane décrit ce seuil autant que les marques.

Au total, 100 statistiques calculées et 88 `insufficient_data`. Sur les 219 références vérifiées, 161 ont un prix.
Les variations à 7 et 30 jours restent absentes : il faut plus de recul.

## Comparaison entre sources

Elle porte sur une même montre neuve, prix conseillé d'un côté, prix affiché de l'autre. Conditions : marque et référence
identiques, codes GTIN sans contradiction, diamètres à un millimètre près. Résultat : 15 couples, 11 comparables, écart
médian de −25,2 %, dû surtout à sept Citizen au même prix. Détail :
[CATALOG_EXPANSION_REPORT.md](../catalog/CATALOG_EXPANSION_REPORT.md#comparaison-entre-sources).

**Lecture correcte** : « ce commerçant affiche ces modèles à 25 % sous le prix conseillé, ce jour-là ».
**Lectures fausses** : décote d'occasion, perte de valeur, rendement, bonne affaire. Un prix d'occasion n'entre jamais dans
ce calcul.

## Indice à composition constante

### Pourquoi

La médiane d'un assortiment bouge dès qu'une montre chère y entre, même si aucun prix ne change. L'indice suit un **panier
fixe** : seules les références présentes du début à la fin comptent.

### Méthode

Indice élémentaire de Jevons, base 100 à la première date :

I(t) = 100 × exp( moyenne des ln( p(i, t) / p(i, 0) ) )

- Une date par semaine, comptée depuis la plus récente.
- Prix dans la devise d'origine : un mouvement de change ne crée pas de hausse.
- Un prix vaut pour les dates suivantes pendant 14 jours. Au-delà, la référence sort du panier.
- Aucune pondération : les quantités vendues sont inconnues.
- Un indice par source et par nature de prix, jamais un indice du marché.

### Conditions de publication

| Condition | Seuil | Raison |
|---|---|---|
| Dates hebdomadaires | 5 au moins | Une ligne entre deux points n'est pas une évolution |
| Durée | 90 jours au moins | Dépasser une promotion passagère |
| Panier | 30 références au moins | Limiter le poids d'une seule montre |
| Références de départ encore présentes | 70 % au moins | Un panier réduit n'est plus représentatif |
| Effet du retrait d'une marque | 2 % au plus | Une marque ne doit pas décider seule |

Ces seuils sont des choix de prudence, pas des résultats statistiques.

### Faisabilité actuelle

| Source | Dates | Durée | Panier | Décision |
|---|---|---|---|---|
| Galerie des Montres | 1 sur 5 | 0 jour sur 90 | 9 652 | `insufficient_data` |
| MyWatchPrices | 2 sur 5 | 7 jours sur 90 | 250 | `insufficient_data` |

**Aucun indice n'est publié.** Avec un relevé régulier, MyWatchPrices pourrait remplir la condition de durée vers la fin de
mars 2027. Galerie des Montres n'est lue qu'une fois par mois : cinq dates demandent environ quatre mois, soit fin avril
2027. Un indice de prix conseillés décrirait les tarifs des marques, pas ceux de l'occasion.

### Ce que l'indice ne sera pas

Il ne prévoit rien, ne mesure pas un rendement et ne conseille aucun achat. Les frais, la liquidité et l'état des montres
n'y figurent pas.

## Exports

Neuf fichiers JSON et deux CSV, au schéma 2.1 : [ANALYTICS_ENGINE.md](../architecture/ANALYTICS_ENGINE.md#exports). Chaque
fichier contient la méthode, les restrictions, les mentions de source et l'avertissement à afficher.

## Limites

- La dispersion mélange des modèles différents : dans une marque, elle décrit une gamme, pas une incertitude.
- Les catégories viennent d'un seul éditeur et ne sont pas une nomenclature du métier.
- Le pays est celui de la vente, pas celui de l'acheteur ni de la montre.
- Sans l'état des montres, aucune statistique d'occasion ne serait interprétable. C'est la première demande faite aux
  vendeurs : [SECOND_HAND_DATA_STRATEGY.md](../partnerships/SECOND_HAND_DATA_STRATEGY.md).
