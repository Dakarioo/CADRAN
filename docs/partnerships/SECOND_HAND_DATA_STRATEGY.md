# Obtenir des prix d'occasion

> Étude de la Phase 03. Suite : [enquête](../data_sources/PHASE_05_SECOND_HAND_RESEARCH.md),
> [stratégie](PHASE_05_PARTNERSHIP_STRATEGY.md) et [messages prêts](PHASE_05_CONTACT_READY.md) de la Phase 05.

Voies étudiées, comparaison des vendeurs prioritaires et ordre d'action. Coordonnées et messages :
[PARTNER_CONTACTS_PHASE_03.md](PARTNER_CONTACTS_PHASE_03.md). Dossier à joindre :
[PARTNER_PILOT_PROPOSAL.md](PARTNER_PILOT_PROPOSAL.md).

## Où en est CADRAN

| Question | Réponse au 28 décembre 2026 |
|---|---|
| Des prix d'occasion courants sont-ils disponibles ? | **Non** |
| Un vendeur a-t-il donné son accord ? | **Non.** Aucun n'a été contacté |
| Des prix de ventes réelles sont-ils disponibles ? | Oui : 305 résultats d'enchères et de ventes, d'au moins 250 000 dollars, sous licence CC BY 4.0 |
| Le programme est-il prêt à recevoir un flux ? | Oui, vérifié sur un fournisseur fictif |

Les 305 résultats viennent de MostExpensiveWatches. Ce sont de vraies transactions, mais le fichier ne retient que les
plus chères et ne contient **aucune des 219 références vérifiées** du catalogue. Ils prouvent que la chaîne sait traiter
une vente. Ils ne disent rien du prix d'une montre d'occasion ordinaire.

## Pourquoi un vendeur

| Voie | Prix obtenus | Obstacle | Avis |
|---|---|---|---|
| Vendeur partenaire | Demandés, et peut-être vendus | Accord écrit | **À suivre** |
| Résultats d'enchères ouverts | Adjugés | Très haut de gamme seulement | En service |
| eBay | Demandés | La licence interdit la modélisation de prix et les moyennes sans accord écrit (articles 9.2 et 9.6) | Demande à faire en parallèle |
| WatchCharts | Estimés | Payant ; agrégats publics interdits ; anciennes versions à effacer | Écarté pour un site public |
| Alt / FNDATA, sur AWS Marketplace | Adjugés, par marque | Gratuit, mais demande un compte AWS et l'acceptation d'un contrat non consultable avant | À lire par l'auteur, à la main |
| Bernard Watch (États-Unis) | Demandés, fichier produit quotidien | Aucune licence de réutilisation ; pages refusées aux clients automatiques | Prospect à interroger |
| Chrono24, places de marché | Demandés | Aucun accès officiel | Écarté |
| Jeux publiés sur Kaggle ou Zenodo | Variés | Origine extraite sans droit établi | Écarté |
| Ventes publiques françaises (Drouot, Interencheres, Crédit municipal) | Adjugés | Ni données ouvertes ni accès programmé | Écarté |

Fiches Alt / FNDATA : [Tudor](https://aws.amazon.com/marketplace/pp/prodview-6ticmvsytjrcy),
[IWC](https://aws.amazon.com/marketplace/pp/prodview-y7zvvpjt7maj2).

## Trois vendeurs prioritaires

Relevé fait sur une fiche produit et sur les pages légales de chaque site, le 28 décembre 2026. Aucune fiche n'a été
enregistrée dans CADRAN.

| Critère | Kronos 360 | Collector Square | Cresus |
|---|---|---|---|
| Prix visibles | Demandé | Demandé | Demandé ; retiré une fois la montre vendue |
| Prix de vente réels | **Détenus** : son indice repose sur le prix constaté lors des transactions | Résultats d'enchères dans LuxPrice-Index | Non annoncés |
| Vente confirmée | Non affichée sur la fiche lue | Non affichée sur la fiche lue | **Oui** : la fiche reste en ligne avec « Cet article a été vendu » |
| Référence du fabricant | Oui | Oui | Oui |
| Identifiant interne | Oui | Oui | Oui |
| État | Non affiché sur la fiche lue | **Oui**, avec commentaire détaillé | Non affiché sur la fiche lue |
| Année | Oui | Oui | Oui |
| Boîte et papiers | Oui | Oui | Oui |
| Devise | Euro | Euro | Euro |
| Historique | Plus de 10 000 transactions sur dix ans, selon le site | Près de 600 000 résultats de ventes de montres et de sacs, selon le site | Inconnu |
| Fréquence possible | À demander | À demander | À demander |
| Coût | À demander | À demander | À demander |
| Droits de publication | Reproduction soumise à accord écrit | À demander | Reproduction soumise à accord écrit |
| Difficulté technique | Faible : boutique PrestaShop, export de catalogue courant | Inconnue | Inconnue |
| Décision | Société indépendante | Société indépendante | Enseigne éditée par Maty : circuit sans doute plus long |

Pages lues : [indice Kronos](https://www.kronos360.com/fr/content/8-kronos-index-l-indice-du-marche-des-montres),
[mentions légales Kronos 360](https://www.kronos360.com/fr/content/2-mentions-legales),
[LuxPrice-Index](https://www.collectorsquare.com/lux-price-index),
[conditions Collector Square](https://www.collectorsquare.com/conditions-utilisation),
[mentions légales Cresus](https://www.cresus.fr/mentions-legales.html).

### Ordre retenu

1. **Kronos 360.** Seul des trois à dire qu'il travaille sur des prix de vente et non sur des prix affichés. C'est la
   donnée la plus rare. Risque : il publie son propre indice et peut voir CADRAN comme un concurrent.
2. **Collector Square.** La description de l'état est la plus précise, ce qui permettrait enfin de comparer des montres
   comparables. Même risque, avec LuxPrice-Index.
3. **Cresus.** Le statut « vendu » est visible, et l'offre couvre des montres moins chères, donc plus proches du catalogue.

Deux des trois tirent déjà parti de leurs données. Le message doit donc proposer un échange limité et vérifiable, pas
demander « des données ».

### Les 17 autres

Ils restent dans [PARTNER_PROSPECTS.md](../data_sources/PARTNER_PROSPECTS.md). En l'absence de réponse des trois premiers :
Zeitauktion, Watchmaster et Bachmann & Scher, spécialisés dans l'occasion et présents sur Rolex, Omega et Tudor.

## Ce qu'il faut obtenir

| Donnée | Priorité | Sans elle |
|---|---|---|
| Identifiant stable, titre, prix, devise | Indispensable | Rien n'est calculable |
| Marque et référence | Indispensable | L'annonce ne se rattache à aucune montre |
| Nature du prix : demandé ou vendu | Indispensable | Prix refusé : CADRAN ne devine pas |
| État | Forte | Une montre neuve de stock et une montre usée se mélangent |
| Date de mise en vente et de vente | Forte | Pas de délai de vente, pas d'indice |
| Année, boîte, papiers | Utile | Écarts de prix inexpliqués |
| Photographies, clients, marges, fournisseurs | **Non souhaitées** | |

Volume utile : 200 à 500 montres suffisent pour un essai. Cinq annonces d'une même référence permettent une première
médiane ; un indice en demande au moins trente, suivies pendant 90 jours.

## Déroulement

| Étape | Qui | Résultat |
|---|---|---|
| 1. Relire et envoyer les trois messages | Auteur du projet | Date et canal notés dans PARTNER_PROSPECTS.md |
| 2. Relancer une fois après deux semaines | Auteur du projet | Réponse ou abandon |
| 3. Recevoir un échantillon | Vendeur | Fichier dans `data/inbox/`, jamais dans Git |
| 4. Écrire le contrat `partner-<nom>.json` | Auteur du projet | Seuls les usages accordés sont ouverts |
| 5. Lancer l'essai | CADRAN | Rapport de qualité remis au vendeur |
| 6. Annoter 300 annonces | Auteur du projet | Première mesure de précision sur de vraies annonces d'occasion |
| 7. Décider de la suite | Les deux | Accord prolongé, modifié ou données effacées |

## Conditions d'arrêt

- Pas de réponse n'est pas un accord : la source reste fermée.
- Un accord oral ne suffit pas.
- Un accord qui interdit toute publication reste utile : il permet d'évaluer le rapprochement et la méthode en privé.
- Aucun paiement sans décision de l'auteur du projet.
