# Prix d'occasion : enquête de la Phase 05

Quelles sources donnent un prix d'occasion que CADRAN peut réellement lire, conserver et publier. Lectures faites les 28
et 29 décembre 2026. Enquêtes précédentes : [PHASE_02_SOURCE_RESEARCH.md](PHASE_02_SOURCE_RESEARCH.md),
[SOURCE_AUDIT.md](SOURCE_AUDIT.md).

## Résultat

| Question | Réponse |
|---|---|
| Une source ouverte de prix d'occasion a-t-elle été trouvée ? | **Oui, une** : Timepiece Hunter, sous CC BY 4.0 |
| Que donne-t-elle ? | Des **médianes de prix demandés** par des marchands, par référence et par pays |
| Donne-t-elle des ventes, des annonces, un état de montre ? | **Non** |
| Quelles marques ? | Rolex seulement, 169 références |
| Une source couvre-t-elle l'occasion des autres marques ? | **Non.** Il faut toujours l'accord d'un vendeur ou d'un fournisseur |

Un seul progrès est donc réel, et il est limité : pour les Rolex, le site affiche désormais une médiane de prix demandés.
Ce n'est ni une cote, ni un prix de vente, et rien n'a été étendu aux autres marques.

## Cinq natures de prix, jamais mélangées

| Nature | Code | Ce qu'elle prouve |
|---|---|---|
| Prix affiché ou demandé | `asking`, `retail_offer` | Une offre. Aucune vente n'est attestée |
| Transaction confirmée | `sold` | Une vente conclue à ce prix |
| Prix marteau, sans frais | `hammer` | Une vente publique ; l'acheteur a payé davantage |
| Prix avec frais | `hammer_with_fees` | Le coût réel pour l'acheteur |
| Estimation d'un tiers | `provider_estimate` | Un avis, jamais un prix observé. Aucune source n'en fournit aujourd'hui |

Une annonce qui disparaît n'est jamais comptée comme une vente : elle reçoit l'état « plus vue », rien d'autre.

## Source retenue : Timepiece Hunter

| Critère | Constat |
|---|---|
| Éditeur | Loopcrunch PLT, Malaisie ([à propos](https://timepiecehunter.com/about)) |
| Fichiers lus | [Used Rolex Asking Prices by Country](https://huggingface.co/datasets/timepiecehunter/used-rolex-prices), sur Hugging Face |
| Nature | Médianes de prix **demandés**, calculées par l'éditeur. Pas une transaction |
| Couverture | 169 références Rolex sur deux éditions, 159 dans la dernière ; 19 pays ou territoires ; environ 110 marchands selon l'éditeur |
| Règle de présence | Une référence n'apparaît que si trois pays ont chacun au moins cinq annonces |
| Fraîcheur | Une édition par mois : 10 novembre et 13 décembre 2026 |
| Historique | Deux éditions |
| Référence | Celle du fabricant, sans suffixe de cadran |
| État, année, boîte, papiers | Absents. Les montres d'une même référence ne sont donc pas comparables entre elles |
| Devise | Dollar ; CADRAN convertit au taux BCE du jour de l'édition et garde le montant d'origine |
| Licence | CC BY 4.0, dans le fichier `LICENSE` du jeu et sur la [page de l'étude](https://timepiecehunter.com/research/where-used-rolex-is-cheapest) |
| Stockage, analyse, agrégats, affichage, redistribution | Autorisés, avec attribution |
| Coût | Aucun |
| Limite contractuelle | Les conditions du site interdisent de copier son catalogue : **CADRAN ne lit aucune page du site**, seulement les fichiers du jeu ouvert |

**Incertitude qui reste.** L'éditeur dit lire des sites publics en respectant leur `robots.txt` ; il ne publie pas les
accords de ces marchands. La licence qu'il accorde porte sur ses propres calculs. Si une interdiction apparaît, la source se
retire en une modification : voir [PHASE_05_DAILY_RELIABILITY.md](../operations/PHASE_05_DAILY_RELIABILITY.md).

### Premier relevé réel

| Mesure | Valeur |
|---|---|
| Lignes lues | 1 712 |
| Lignes rejetées | 0 |
| Médianes enregistrées | 2 021 |
| Annonces situées dans un pays, dernière édition | 10 948 |
| Médianes de pays reposant sur un seul marchand | 161 sur 894 |
| Références vérifiées de CADRAN couvertes | 14 le jour du relevé, 69 après l'extension du catalogue |

Exemple : pour la Submariner 126610LN, 77 annonces dans 8 pays, médiane mondiale de 14 740 $, soit 13 622,92 €.

### Contrôles appliqués

- Format, somme des lignes, référence reconnue, montant dans des bornes plausibles, pays connu, devise attendue.
- Une édition dont le nombre de références s'effondre est refusée en entier.
- Une édition déjà enregistrée n'est pas réécrite : elle est comparée, et toute différence est signalée.
- La médiane d'un pays qui repose sur un seul marchand est affichée comme telle : elle décrit ce marchand, pas ce pays.
- Aucune médiane n'est mêlée aux prix neufs, aux enchères, ni à l'indice.

L'éditeur publie aussi des fichiers sur la durée en stock et le taux d'écoulement. Ils ne sont pas lus : une disparition
d'annonce n'y prouve pas une vente.

## Sources écartées ou en attente

[V] page lue directement. [I] extrait d'un moteur de recherche, le site refusant les clients automatiques.

| Source | Nature | Ce qui bloque | Décision |
|---|---|---|---|
| Mazalgo, [indice d'enchères](https://mazalgo.com/reports/watch-auction-index) | Marteau, trimestriel | CC BY 4.0 annoncée, mais une [page de l'éditeur](https://mazalgo.com/blog/top-10-most-traded-references-2026-q3) nomme Grailzee comme origine. Or ses [conditions](https://grailzee.com/pages/terms-of-use) interdisent extraction et agrégation sans accord écrit [V] | **Conditionnel.** Contrat inscrit, jamais interrogé. Question à poser |
| eBay | Demandé | Modéliser un prix est interdit ; un prix moyen demande un accord écrit ; les données de marché sont des « Restricted APIs » ([accord de juin 2025](https://developer.ebay.com/join/api-license-agreement)) [I] | Fermée, trois verrous |
| WatchCharts | Estimé | 5 000 $ par an au moins ; agrégats publics exclus ([licences](https://watchcharts.com/api/license), 29 avril 2026) [I] | Fermée |
| ALT / FNDATA | Adjugé, vendu | [19 millions de ventes annoncées](https://altfndata.com/) depuis 1988, API et SQL [V]. Ni tarif ni droits de publication sur la page | À interroger par l'auteur |
| Chrono24 | Demandé | Réutilisation interdite sans accord (mentions légales) [I] ; pages refusées (403) | Fermée |
| Bernard Watch | Demandé, fichier quotidien | Aucune licence de réutilisation | Prospect |
| Kronos 360, Collector Square, Cresus | Demandé, parfois vendu | Accord écrit nécessaire | **Prioritaires** : [stratégie](../partnerships/PHASE_05_PARTNERSHIP_STRATEGY.md) |
| WatchPatrol | Demandé | Conditions contraires [V] | Écartée |
| LuxRecord | Adjugé | Ouverture annoncée au 1er février 2027, sous CC BY 4.0 | À relire en Phase 06 |
| LuxuryPriceIndex | Prix neufs | CC BY 4.0, surtout des sacs | Hors sujet |
| encheres-domaine.gouv.fr | Adjugé | Protection contre les robots [V] | Non contournée |
| Subastas BOE (Espagne) | Adjugé | `robots.txt` : `Disallow: /` [V] | Écartée |
| Kronofogden (Suède), zoll-auktion.de (Allemagne) | Adjugé | Aucune condition de réutilisation trouvée | Écartées |
| GSA Auctions (États-Unis) | Adjugé | API ouverte, aucune montre [V] | Sans objet |
| `noxneural/watches_chrono24`, `CollateralAnalytics/sell-designer-watches` | Demandé | Copies de sites sans droit établi | Rejetées |
| Kaggle, Apify | Variés | Extractions sans droit établi | Rejetées |
| Zenodo, data.gouv.fr | — | Rien de nouveau | Sans objet |

## Pourquoi Mazalgo n'est pas publié

La licence affichée suffirait, si l'éditeur détenait les droits qu'il accorde. Sa propre page désigne une autre société comme
source, et les conditions de cette société l'interdisent. Une licence ne peut pas accorder plus que ce que détient celui
qui la donne. CADRAN n'affiche donc aucune valeur de cet indice, et ne les cite pas ici. Une confirmation écrite de
Mazalgo suffirait à rouvrir le dossier : [message prêt](../partnerships/PHASE_05_CONTACT_READY.md).

## Ce qu'il faudrait pour aller plus loin

| Besoin | Voie la plus courte |
|---|---|
| Occasion pour Seiko, Citizen, Tissot, Omega, Tudor | Un vendeur partenaire |
| Distinguer l'état, l'année, la boîte et les papiers | Un vendeur partenaire |
| Ventes conclues sous 250 000 dollars | ALT / FNDATA si la licence convient, ou un vendeur qui transmet ses ventes |
| Une variation de prix d'occasion | Attendre : cinq éditions mensuelles au moins |

## Relire cette enquête

Les licences changent. Le contrat de chaque source porte la date de lecture ; la [surveillance](../operations/PHASE_05_DAILY_RELIABILITY.md)
avertit quand une preuve a plus de 180 jours.
