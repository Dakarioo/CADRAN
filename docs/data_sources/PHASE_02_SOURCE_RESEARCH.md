# Recherche de sources, Phase 02

Recherche menée le 28 décembre 2026. Elle complète l'[audit de la Phase 01](SOURCE_AUDIT.md) et en corrige la première
conclusion : deux sources ouvertes de prix par référence existent. Ce document décrit des conditions d'usage, il ne
constitue pas un avis juridique.

Niveaux de preuve : [V] lu directement sur la source ; [I] lu dans les extraits d'un moteur de recherche ; [T] rapporté
par un tiers ; [H] hypothèse à confirmer.

## Conclusion

1. **Deux sources de prix réels sont utilisables dès maintenant**, sans clé ni paiement, avec stockage, analyse et
   publication autorisés : MyWatchPrices (CC BY 4.0) et Galerie des Montres (Licence Ouverte 2.0).
2. Elles portent sur des **montres neuves** : prix public conseillé par la marque pour la première, prix affiché par un
   seul commerçant pour la seconde. **Aucune source ouverte de prix d'occasion ou de vente conclue n'a été trouvée.**
3. eBay et WatchCharts restent fermés. Leurs licences standard s'opposent aux deux usages centraux de CADRAN :
   conserver un historique et publier des statistiques.
4. Pour l'occasion, la voie la plus réaliste reste un accord écrit avec un vendeur professionnel.
   [Vingt prospects](PARTNER_PROSPECTS.md) sont identifiés, aucun n'a été contacté.

## Classement

Critères, dans l'ordre : droits établis, prix par référence, intérêt pour le marché de l'occasion, coût, délai.

| Rang | Source | Prix obtenu | Droits | Coût | Décision |
|---|---|---|---|---|---|
| 1 | MyWatchPrices | Public conseillé, neuf | Établis, CC BY 4.0 [V] | Gratuit | **Activée** |
| 2 | Galerie des Montres | Affiché par un commerçant, neuf | Établis, Licence Ouverte 2.0 [V] | Gratuit | **Activée** |
| 3 | Vendeur d'occasion partenaire | Demandé, occasion | À obtenir par écrit | À négocier | Demande prête, à envoyer |
| 4 | Maisons de vente | Adjugé, frais compris ou non | À obtenir par écrit | Inconnu | Demande à adapter |
| 5 | eBay Browse API | Demandé, neuf et occasion | Contraires à l'usage prévu | Gratuit | Fermée, accord écrit requis |
| 6 | WatchCharts | Estimation de l'éditeur | Contraires à l'usage prévu | Dès 5 000 $/an [I] | Fermée, devis à demander |
| 7 | Ventes publiques de l'État (Pays-Bas, États-Unis) | Adjugé | Établis [V] | Gratuit | Écartées : aucune montre |

## 1. Sources ouvertes retenues

### MyWatchPrices

| Critère | Constat |
|---|---|
| Contenu | Fiches de montres neuves abordables : marque, modèle, collection, référence, prix public, date de vérification [V] |
| Fichier lu | https://mywatchprices.com/donnees/caracteristiques-montres.csv |
| Licence | CC BY 4.0, affichée sur https://mywatchprices.com/presse/ et sur [data.gouv.fr](https://www.data.gouv.fr/datasets/caracteristiques-et-prix-publics-des-montres-abordables-vendues-en-france) [V] |
| Éditions antérieures | Archive Zenodo du 16 décembre 2026, [10.5281/zenodo.25306754](https://doi.org/10.5281/zenodo.25306754) [V] |
| Volume lu | 740 montres, 12 marques, 576 prix en euros |
| Fréquence | Fichier annoncé comme mis à jour chaque jour [V] ; lecture quotidienne |
| Nature du prix | Prix public conseillé par la marque, montre neuve |

Limites : l'éditeur n'est pas identifié nommément, se déclare non professionnel et perçoit des revenus d'affiliation. Les
prix sont relevés par lui sur les sites des marques, CADRAN ne les revérifie pas. Son « baromètre » des prix de marchands
n'est **pas** collecté : il provient d'un flux d'affiliation dont les droits de réutilisation ne sont pas établis.

### Galerie des Montres

| Critère | Constat |
|---|---|
| Contenu | Catalogue d'un commerçant : référence, marque, titre, prix public, prix remisé, genre [V] |
| Fichier lu | https://galerie-des-montres.fr/datasets/montres-marques-france-caracteristiques-prix-2026.csv |
| Licence | Licence Ouverte 2.0, affichée sur https://galerie-des-montres.fr/observatoire-montres et sur [data.gouv.fr](https://www.data.gouv.fr/datasets/observatoire-des-montres-de-marque-en-france) [V] |
| Volume lu | 9 801 lignes, 30 marques, 9 653 montres avec un prix cohérent |
| Fréquence | Jeu de données daté de 2026, sans rythme annoncé ; lecture tous les 30 jours |
| Nature du prix | Prix affiché par un commerçant, montre neuve ; le prix remisé est retenu s'il existe |

Limites : un seul vendeur, des marques surtout de mode, aucune référence commune avec le catalogue pilote. Les mentions
légales interdisent de reproduire le reste du site : seul le fichier du jeu de données est lu.

### Euromontres, référentiel de dimensions

Diamètre, épaisseur et largeur de bracelet d'environ 9 000 montres, 46 marques, Licence Ouverte 2.0,
[data.gouv.fr](https://www.data.gouv.fr/datasets/referentiel-des-dimensions-des-montres-diametre-epaisseur-largeur-de-bracelet-euromontres)
[V]. Aucun prix. Utile plus tard pour enrichir le catalogue, non intégré.

## 2. eBay

| Point | Constat |
|---|---|
| Accès en production aux Buy APIs | Réservé aux partenaires, sur candidature, sans garantie [V] : https://developer.ebay.com/api-docs/buy/static/buy-requirements.html |
| Suggérer ou modéliser le prix d'objets vendus sur eBay | Interdit : clause 9.6 de la [version d'octobre 2018](https://developer.ebay.com/cms/files/api_license_2018-10-26.pdf) [V], maintenue dans la version de 2025 [I] |
| Prix de vente moyen | Accord écrit préalable (lu en Phase 01 dans la version de juin 2018 [V]) |
| Fraîcheur et suppression | Annonce de 6 heures au plus, contenu supprimé dès qu'il n'est plus public (même version [V]) |
| Version en vigueur | Mise à jour en 2025 ; API restreintes et interdiction d'alimenter une IA tierce ajoutées [I]. Texte complet non lu : la page refuse les clients automatisés |

**Décision : fermée.** Trois verrous indépendants : le contrat `ebay.json`, la variable `CADRAN_EBAY_USAGE_APPROVED` et
les identifiants. Aucun appel réel n'a été effectué. Une demande écrite est prête :
[DATA_PROVIDER_REQUESTS_EN.md](../partnerships/DATA_PROVIDER_REQUESTS_EN.md).

## 3. WatchCharts

Le site refuse les clients automatisés : tout ce qui suit est lu par extraits [I], sur `watchcharts.com/api` et
`watchcharts.com/api/license` (page mise à jour le 29 avril 2026).

| Point | Niveau 1 | Niveau 2 |
|---|---|---|
| Contenu | Recherche de montre, prix de marché, historique limité | En plus : prix publics, évaluations, annonces passées |
| Prix annoncé, avec l'abonnement Professional | 600 $/mois ou 5 000 $/an | 1 000 $/mois ou 8 000 $/an |
| Crédits | 1 000 par jour | 3 000 par jour |
| Débit | 1 requête par seconde | 1 requête par seconde |

Un lot unique de 2 500 crédits à 200 $ est aussi annoncé pour le niveau 1. **Le nombre de crédits consommés par type de
requête n'a pas été trouvé** : c'est la première question à poser, car il détermine combien de références peuvent être
suivies.

Clauses décisives de la licence :

- utiliser la dernière version des données, à 24 heures près, et **effacer les précédentes** ;
- détruire les données et les résultats dérivés à la fin du contrat ;
- **ne pas construire d'agrégat public**, tel qu'un indice ; ne pas modifier les données hors marque blanche ;
- ne pas créer un service directement concurrent, l'appréciation revenant à WatchCharts.

| | Scénario 1 : usage privé, rien n'est publié | Scénario 2 : analyses et indicateurs publiés |
|---|---|---|
| Licence | Interne, comprise dans l'abonnement | Distribution : majoration de 50 % avec attribution, 100 % en marque blanche |
| Coût annuel estimé, niveau 1 | 5 000 $ (7 200 $ en paiement mensuel) | 7 500 $ ou 10 000 $ |
| Coût annuel estimé, niveau 2 | 8 000 $ (12 000 $ en paiement mensuel) | 12 000 $ ou 16 000 $ |
| Historique conservé par CADRAN | Non, versions antérieures à effacer | Non |
| Indicateurs publics | Sans objet | **Interdits par la licence standard**, accord particulier nécessaire |
| Verdict | Consultation possible, historique non | Inadapté sans dérogation écrite |

Le calcul applique la majoration au prix entier : hypothèse à confirmer [H]. Dans les deux cas, il s'agit d'estimations
de l'éditeur, à ne jamais confondre avec des prix observés. **Décision : fermée**, aucun abonnement souscrit, demande
commerciale prête dans [DATA_PROVIDER_REQUESTS_EN.md](../partnerships/DATA_PROVIDER_REQUESTS_EN.md).

## 4. Ventes aux enchères

Un résultat d'enchère n'a de sens qu'avec sa nature. Le modèle de données les sépare déjà :

| Notion | Code | Emploi |
|---|---|---|
| Estimation avant vente | `auction_estimate` | Avis de la maison, jamais un prix payé |
| Mise à prix | `starting_price` | Départ des enchères |
| Enchère en cours | `current_bid` | Exclue des statistiques |
| Prix marteau, sans frais | `hammer` | Vente conclue, inférieure au coût pour l'acheteur |
| Prix avec frais | `hammer_with_fees` | Vente conclue, coût pour l'acheteur |
| Prix demandé hors enchères | `asking` | Offre d'un vendeur, pas une vente |
| Lot invendu | aucun prix | À exclure des ventes, à compter à part |

| Source | Accès et droits | Décision |
|---|---|---|
| Phillips | `robots.txt` interdit la recherche [V] ; conditions en vigueur et API non trouvées | Demande écrite |
| Christie's | `robots.txt` partiel [V] ; conditions en vigueur et API non trouvées | Demande écrite |
| Sotheby's | Délai de 15 s demandé [V] ; conditions en vigueur et API non trouvées | Demande écrite |
| Catawiki | Refus HTTP 403 [V] | Exclu sans accord |
| Drouot, Interencheres | Aucune API officielle trouvée | Demande écrite |
| Crédit Municipal de Paris | Prix marteau affichés lot par lot ; conditions de réutilisation non vérifiées | À étudier |
| ALT/FNDATA (AWS Marketplace) | Payant, contrat de l'éditeur [I] | Devis si un budget existe |
| DRZ, ventes de l'État néerlandais | CC0 sur data.overheid.nl [V] | Écarté : 134 catalogues de 2016 à 2023 lus, 24 039 lots, aucune montre |
| GSA Auctions, ventes fédérales des États-Unis | API ouverte [V] | Écarté : 495 lots actifs, aucune montre |

Le terrain est sensible : Heritage Auctions a obtenu environ 1,8 million de dollars en arbitrage contre une filiale de
Christie's pour extraction automatisée [T]. CADRAN n'extrait donc aucun résultat de ces sites.

## 5. Vendeurs professionnels

Un vendeur possède ses propres annonces et peut en autoriser l'usage : c'est la seule voie réaliste vers des prix
d'occasion datés, avec un historique. Vingt entreprises françaises et européennes sont décrites dans
[PARTNER_PROSPECTS.md](PARTNER_PROSPECTS.md). Les demandes sont prêtes en [français](../partnerships/PARTNERSHIP_REQUEST_FR.md)
et en [anglais](../partnerships/PARTNERSHIP_REQUEST_EN.md).

## 6. Autres pistes vérifiées

| Piste | Constat |
|---|---|
| data.gouv.fr | Trois jeux horlogers : les deux sources retenues et le référentiel Euromontres [V] |
| Wikipédia, montres les plus chères | CC BY-SA ; quelques records d'enchères, sans valeur statistique |
| Kaggle | Rien de nouveau dont l'origine soit établie |
| Hugging Face, data.gov | Injoignables depuis le poste utilisé : **non vérifiés** |

## Ce qui débloquerait des prix d'occasion

| Accès | Action | Qui décide |
|---|---|---|
| Un vendeur partenaire | Envoyer la demande à deux ou trois prospects | L'auteur du projet |
| eBay | Envoyer les quatre questions, puis candidater | L'auteur du projet, puis eBay |
| Résultats d'enchères | Écrire à une maison de vente | L'auteur du projet |
