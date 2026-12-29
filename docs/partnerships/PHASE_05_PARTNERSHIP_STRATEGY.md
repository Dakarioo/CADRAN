# Partenariats : stratégie de la Phase 05

Qui solliciter, pourquoi, avec quel dossier, et ce que l'auteur du projet doit faire lui-même. Messages prêts à relire :
[PHASE_05_CONTACT_READY.md](PHASE_05_CONTACT_READY.md). Étude détaillée des vendeurs :
[SECOND_HAND_DATA_STRATEGY.md](SECOND_HAND_DATA_STRATEGY.md).

**Aucun message n'a été envoyé, aucun accord n'existe.**

## Ce qui a changé depuis la Phase 03

| Avant | Maintenant | Effet sur la demande |
|---|---|---|
| Aucun prix d'occasion | Médianes de prix demandés pour les Rolex | La demande peut porter en priorité sur les autres marques |
| Pas de site | [Site public](https://dakarioo.github.io/CADRAN/) consultable | Le vendeur voit ce que devient une donnée avant de répondre |
| Retrait décrit | Retrait **essayé** sur chacune des sources, du contrat au site | L'engagement de retrait repose sur un essai, pas sur une promesse |
| 219 références vérifiées | Catalogue étendu : voir [PHASE_05_CATALOG_EXPANSION.md](../catalog/PHASE_05_CATALOG_EXPANSION.md) | Davantage de montres du vendeur peuvent être reconnues |

## Informations professionnelles relues le 29 décembre 2026

| | Kronos 360 | Collector Square | Cresus |
|---|---|---|---|
| Éditeur | KRONOS 360 SA | Collector Square, SAS | MATY, pour l'enseigne Cresus |
| Canal | [Formulaire](https://www.kronos360.com/fr/nous-contacter) | contact@collectorsquare.com ou [formulaire](https://www.collectorsquare.com/service-client) | [Formulaire](https://www.cresus.fr/contact.html), pièce jointe acceptée |
| Téléphone | 01 82 83 36 92 | +33 (0)1 46 34 35 30 | 04 72 32 20 00 |
| Adresse | 65 rue du Faubourg Saint-Honoré, 75008 Paris | 34-36 boulevard Raspail, 75007 Paris | 29 rue Gasparin, 69002 Lyon |
| Relecture | **Refusée aux clients automatiques** ce jour (403). Coordonnées lues le 28 décembre | Confirmée | Confirmée |
| Fiches | Prix, référence, année, boîte et papiers | Prix, référence, période, état détaillé | Prix, référence ; mention « vendu » conservée |
| Flux, API ou programme de données annoncés | Non lu | Aucun trouvé | Aucun trouvé |

Les noms et coordonnées de personnes physiques ont été écartés. Les coordonnées de Kronos 360 sont à vérifier dans un
navigateur avant l'envoi.

## Ordre conseillé

1. **Collector Square.** Une adresse électronique publique, un état décrit pour chaque montre, une offre au-delà de Rolex.
   C'est la réponse la plus probable et la donnée la plus utile : elle permettrait de comparer des montres semblables.
2. **Kronos 360.** Le seul à dire travailler sur des prix de transaction. Il publie son propre indice et peut voir CADRAN
   comme un concurrent.
3. **Cresus.** Des montres plus abordables, donc plus proches du catalogue, et un statut « vendu » visible. Un groupe
   édite le site : le circuit sera plus long.

L'ordre diffère de la Phase 03, qui plaçait Kronos 360 en tête. Maintenant qu'une médiane Rolex existe, l'état et la
diversité des marques valent plus qu'un prix de transaction limité au haut de gamme.

En parallèle, une question courte à **Mazalgo** : elle ne demande qu'une confirmation écrite et n'engage à rien.

## Dossier à présenter

[PARTNER_PILOT_PROPOSAL.md](PARTNER_PILOT_PROPOSAL.md) reste la pièce jointe. Il contient :

| Point attendu par un vendeur | Où |
|---|---|
| Objectif et statut étudiant | Le projet en bref |
| Site public et données déjà présentes | Le projet en bref |
| Données recherchées, et données refusées | Ce qui vous est demandé |
| Confidentialité, sécurité | Protection |
| Droits accordés, usage par usage | Ce que vous autorisez |
| Fréquence souhaitée | Un fichier, puis un envoi par semaine pendant trois mois |
| Retrait à tout moment | Arrêter |
| Ce que le vendeur reçoit | Rapport de qualité et statistiques sur ses montres |

Technologies, si la question est posée : Python, SQLAlchemy, SQLite ou PostgreSQL chiffré, site statique sans traceur ni
compte. Le fichier d'un partenaire ne transite pas par GitHub.

## Ce qui rend la demande crédible

- Le contrat d'un partenaire est un fichier que le programme relit avant chaque collecte, calcul et publication.
- Un essai complet existe avec un [fournisseur fictif](example/README.md).
- Le retrait d'une source efface la base, puis le site, sans attendre une nouvelle collecte.
- Une statistique publique réunit au moins cinq montres.

## Limites à dire franchement

- Une médiane tirée d'un seul vendeur révèle sa politique de prix, même sans son nom.
- Le projet n'offre ni rémunération, ni visibilité, ni trafic.
- Il est porté par une seule personne, sans garantie de durée.

## Actions qui reviennent à l'auteur du projet

| Action | Durée estimée | Résultat attendu |
|---|---|---|
| Relire les quatre messages et compléter les crochets | 20 minutes | Messages prêts |
| Convertir le dossier en PDF | 5 minutes | Pièce jointe |
| Définir `CADRAN_BACKUP_PASSPHRASE` | 5 minutes | Engagement de chiffrement tenu |
| Envoyer, puis noter la date dans [PARTNER_PROSPECTS.md](../data_sources/PARTNER_PROSPECTS.md) | 15 minutes | Trace |
| Relancer une fois, deux semaines plus tard | 10 minutes | Réponse ou abandon |

## Décider après la réponse

| Réponse | Suite |
|---|---|
| Accord écrit avec publication d'agrégats | Contrat `partner-<nom>.json`, essai, rapport de qualité, puis publication à partir de cinq montres |
| Accord pour un usage privé | Évaluation du rapprochement sur 300 annonces ; rien n'est publié |
| Accord oral | Demander un écrit |
| Aucune réponse | La source reste fermée |
| Refus | Le noter, ne pas insister |
