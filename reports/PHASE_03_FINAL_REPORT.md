# CADRAN, rapport final de la Phase 03

Couverture du marché, persistance et fiabilité des données. État au 28 décembre 2026.
Auteur : Antonin CAVORY--DUPUIS.

| Terme | Sens dans ce rapport |
|---|---|
| Testé | Vérifié par des tests automatiques, sur données inventées |
| Vérifié | Exécuté sur les données réelles |
| Local | Sur le poste de l'auteur, sans hébergeur |
| Externe | Dépend d'un compte ou d'un accord que le programme ne peut pas obtenir seul |

## 1. Résumé exécutif

| Dimension | Évaluation | Preuve |
|---|---|---|
| Réussite technique | **Atteinte** | Six chantiers livrés, tests réussis, chaîne exécutée sur données réelles |
| Réussite de l'acquisition | **Partielle** | 305 résultats de ventes sous licence ouverte ; **aucun prix d'occasion courant** |
| Fiabilité des données | **Bonne sur le périmètre lu, inconnue ailleurs** | 0 faux positif sur 911 titres jamais vus ; aucune annonce de particulier disponible |
| Persistance opérationnelle | **Locale seulement** | PostgreSQL vérifié en local ; aucune base distante n'existe |
| Préparation à la publication | **Prête côté données** | Huit fichiers au schéma versionné ; aucun site déployé |

Les trois objectifs de la phase, évalués séparément :

| Objectif | Résultat |
|---|---|
| Métier : une première source autorisée de prix d'occasion | **Non atteint.** Les 305 ventes ouvertes portent sur des montres d'au moins 250 000 dollars et aucune référence du catalogue. Trois demandes à des vendeurs sont rédigées, **aucune n'est envoyée** |
| Infrastructure : persistance sur une base distante réellement disponible | **Non atteint.** Transfert, sauvegarde et restauration sont vérifiés sur un serveur local. Il manque un compte chez un hébergeur |
| Produit : une base analytique réutilisable pour un site | **Atteint.** Exports versionnés, schémas, exemples et procédure de publication |

Les deux objectifs non atteints ne dépendent plus du code. Ils attendent deux actions de l'auteur du projet : envoyer les
messages et ouvrir un compte.

## 2. État de départ

| Élément | Constat avant intervention |
|---|---|
| Dépôt | Branche `main`, commit `b06dfbd`, identique à `origin/main`, vérification GitHub réussie |
| Tests | 368 hors ligne, 13 PostgreSQL, 4 réseau, tous réussis |
| Base du poste | 10 393 annonces, 10 783 observations, révision `0002` |
| Catalogue | 53 références, 5 marques, 7 avec un prix |
| Exécution planifiée | Jamais observée : workflow publié le jour même |
| Occasion | Aucune donnée, 20 vendeurs recensés, aucun contacté |

Une sauvegarde a été faite avant toute migration. Les deux premiers rapports n'ont pas été modifiés.

## 3. Objectifs

| Chantier | Livré |
|---|---|
| A. Couverture | Audit, 219 références vérifiées, 627 candidates, comparaison entre sources |
| B. Persistance | Transfert vers PostgreSQL, vérification, sauvegardes chiffrées, étude de huit hébergeurs |
| C. Fiabilité | Reprise, verrou, refus de lots invraisemblables, indicateurs et alertes |
| D. Occasion | Source d'enchères, stratégie, dossier d'essai, trois demandes, connecteur configurable |
| E. Analyse | Méthode version 2, cinq états, comparaison, indice conditionnel |
| F. Production | Exports au schéma 2.0, schémas JSON, exemples, procédure GitHub Pages |

## 4. Audit du catalogue

| | Galerie des Montres | MyWatchPrices |
|---|---|---|
| Lignes, montres retenues | 9 801, 9 652 | 740, 740 |
| Marques | 30 | 12 |
| Avec prix | 9 652 | 576 |
| GTIN, diamètre renseignés | 87,0 %, 99,3 % | 18,9 %, 97,6 % |
| Collection renseignée | 0,1 % | 98,5 % |
| Première marque | Michael Kors, 1 878 | Timex, 120 |

Constats principaux : 130 références répétées dans le premier fichier, 194 codes GTIN portés par plusieurs références, aucune
référence portée par deux marques. Les deux fichiers n'ont que 16 références communes. Détail :
[CATALOG_EXPANSION_REPORT.md](../docs/catalog/CATALOG_EXPANSION_REPORT.md).

## 5. Références ajoutées

| Marque | Avant | Après | Avec prix |
|---|---|---|---|
| Rolex, Omega, Tudor | 34 | 34 | 0 |
| Seiko | 11 | 56 | 50 |
| Tissot | 8 | 38 | 32 |
| Certina | 0 | 8 | 8 |
| Citizen | 0 | 83 | 71 |
| **Total vérifié** | **53** | **219** | **161** |

178 pages de fabricants ont été lues : 171 affichent la référence, dont 5 déjà au catalogue, d'où 166 ajouts. **Casio et
Timex refusent la lecture automatique** : leurs 580 références restent candidates, ce refus n'a pas été contourné. Les 627
candidates portent un score expliqué et n'identifient aucune annonce.

## 6. Couverture des sources

| Source | Nature | Montres avec prix | Marques | Licence |
|---|---|---|---|---|
| Galerie des Montres | Affiché, neuf | 9 652 | 30 | Licence Ouverte 2.0 |
| MyWatchPrices | Conseillé, neuf | 576 | 12 | CC BY 4.0 |
| MostExpensiveWatches | Enchère ou vente | 305 | 22 | CC BY 4.0 |

Ensemble : 61 marques, 10 524 références, 16 dans plusieurs sources, 173 des 219 références vérifiées observées. Le contrôle
de MostExpensiveWatches a porté sur 16 lots tirés au hasard : les 16 montants sont identiques aux pages des maisons de
vente. Aucune source ne décrit le marché dans son ensemble.

## 7. Matching intersources

Une montre est reconnue dans deux sources par sa marque et sa référence normalisée, jamais par son nom commercial. Codes
GTIN et diamètres servent à contredire, pas à rapprocher.

| Résultat sur les 16 références communes | Nombre |
|---|---|
| Comparables | 11 |
| Diamètres divergents | 3 |
| GTIN divergents | 1 |
| Un seul prix | 1 |

L'écart médian entre prix affiché et prix conseillé est de −25,2 %, dû surtout à sept Citizen Tsuyosa. C'est l'écart entre
deux prix de montres neuves chez un commerçant, **pas une décote d'occasion**.

## 8. Architecture PostgreSQL

Le même schéma sert SQLite et PostgreSQL. La révision `0003` ajoute le déclenchement et le verrou des exécutions, les
attributs de produit et d'occasion, et la dispersion. Elle ne réécrit aucune ligne.

| Vérification sur PostgreSQL 16.2 local | Résultat |
|---|---|
| Historique réel transféré | 42 237 lignes |
| Deux exécutions successives du pipeline | 11, 12 puis 13 exécutions ; annonces et observations inchangées |
| Références orphelines | 0 |
| Taille | 24 Mo |

Vers un serveur distant, la connexion chiffrée est imposée. Ce comportement est testé sur les adresses, pas sur un vrai
serveur distant. Guide : [POSTGRESQL_DEPLOYMENT.md](../docs/infrastructure/POSTGRESQL_DEPLOYMENT.md).

## 9. Migration SQLite vers PostgreSQL

`cadran db transfer` sauvegarde la source, travaille sur une copie, écarte ce que les droits n'autorisent plus, copie par
lots et compare chaque table par empreinte.

| | Premier transfert | Relance |
|---|---|---|
| Lignes insérées | 42 237 | 0 |
| Tables identiques | 12 sur 12 | 12 sur 12 |
| Sommes de prix | Identiques | Identiques |
| Durée | 7 s | 5 s |

Le fichier SQLite d'origine est intact et toujours en service. Un transfert vers une base ayant ses propres exécutions a été
refusé, comme prévu. Preuves : [premier](phase_03/evidence/transfer_first.md),
[relance](phase_03/evidence/transfer_second.md). Guide :
[DATABASE_MIGRATION.md](../docs/infrastructure/DATABASE_MIGRATION.md).

## 10. Stratégie de sauvegarde

Une commande à planifier, `cadran backup run`, copie, chiffre, contrôle, essaie la restauration et supprime les copies
expirées.

| Essai réel | Résultat |
|---|---|
| SQLite chiffrée, restauration d'essai | 42 238 lignes relues |
| PostgreSQL chiffrée, restaurée dans une base vide | 42 567 lignes |
| Mauvaise phrase secrète, base occupée | Refusées |

Aucune tâche planifiée n'a été créée sur le poste, et aucune copie n'a été placée hors du disque principal. **Tant que l'une
et l'autre manquent, une panne de disque ferait perdre l'historique.** Voir
[BACKUP_STRATEGY.md](../docs/infrastructure/BACKUP_STRATEGY.md).

## 11. Hébergement distant étudié

Pages officielles lues le 28 décembre 2026 : Neon, Supabase, Aiven, Render, Koyeb, Prisma Postgres, Nile et CockroachDB. Xata
n'affiche pas d'offre gratuite.

| | Neon | Supabase | Aiven |
|---|---|---|---|
| Espace gratuit | 1 Go | 500 Mo | 1 Go |
| Inactivité | Veille, réveil automatique | Suspension après environ 7 jours | Arrêt possible |
| Sauvegarde automatique | Non | Non | Copie de secours |

Recommandation : **Neon, région de Francfort**. Le besoin est de 24 Mo et d'une exécution par jour. **Aucun compte n'a été
créé, rien n'a été dépensé et aucune connexion distante n'a été essayée.**

## 12. Actualisation quotidienne

| Ajout | Effet |
|---|---|
| Déclenchement enregistré | Un départ manuel n'est jamais compté comme planifié |
| Étapes enregistrées une à une | Une exécution tuée reprend où elle s'est arrêtée |
| Verrou en base | Deux exécutions ne s'écrivent pas dessus |
| Refus d'un lot où plus de 30 % des prix changent brutalement | Une erreur d'unité ne pollue pas l'historique |
| Détection de colonnes modifiées, de volume en hausse, de fichier inchangé | Alerte au rapport |
| `cadran reliability` | Taux, durées, volumes, jours manqués, nature de la conservation |

Le relais par artefact reste en place, avec la mention « aucune garantie de conservation à long terme » dans chaque
résumé. Constats : [DAILY_RELIABILITY_REPORT.md](../docs/operations/DAILY_RELIABILITY_REPORT.md).

## 13. Résultats des workflows

| Exécution | Déclenchement | Résultat | Durée | Données |
|---|---|---|---|---|
| 52324463772 | Manuel | Réussite | 26 s | Taux et métadonnées |
| 52345838535 | Manuel | Réussite | 54 s | 10 229 prix |
| 52346037519 | Manuel | Réussite | 34 s | État relu, aucun doublon |
| 52361946991 | Manuel | Réussite | 75 s | État relu et migré en `0003`, 33 553 lignes ; 305 ventes ajoutées ; aucun doublon |
| **52362657396**, version finale | Manuel | Réussite | 72 s | 41 492 lignes relues ; Galerie des Montres relue avec les règles actuelles ; aucun doublon |

Le dernier passage a exécuté les 507 tests avant de collecter, puis traité les données en 10,2 secondes. Ses totaux sont
identiques à ceux du poste : 61 marques, 10 524 références, 16 dans plusieurs sources.

**Aucune exécution planifiée n'a encore eu lieu.** La première est attendue le 29 décembre 2026 à 06 h 15, heure de Paris.
La réussite de la planification reste donc à constater.

## 14. Acquisition de données d'occasion

| Question | Réponse |
|---|---|
| Prix d'occasion courants | **Aucun** |
| Ventes réelles | 305, d'au moins 250 000 dollars : 228 frais compris, 73 frais non précisés, 4 ventes confirmées |
| Références du catalogue concernées | 0 |
| Autres sources ouvertes trouvées | Aucune |

Voies examinées : maisons de vente françaises, jeux Kaggle et Zenodo, AWS Marketplace, marchands publiant un fichier
produit. ALT/FNDATA propose des jeux gratuits par marque, mais leur contrat n'est lisible qu'avec un compte AWS. Bernard
Watch publie un fichier quotidien sans licence de réutilisation. Ni l'un ni l'autre n'a été collecté.

Le connecteur partenaire lit désormais CSV, JSON et XML avec les colonnes du vendeur, son échelle d'état, l'année, la boîte
et les papiers. Il refuse un fichier trop ancien. Il n'a été essayé que sur un fournisseur fictif.

## 15. Prospects et partenariats

Les coordonnées de Kronos 360, Collector Square et Cresus ont été relues sur leurs sites. **Une erreur de la Phase 02 a été
corrigée** : le numéro attribué à Collector Square était celui de son hébergeur.

| Vendeur | Pourquoi lui | État |
|---|---|---|
| Kronos 360 | Son indice repose sur des prix de vente constatés | Message rédigé, **non envoyé** |
| Collector Square | État de chaque montre décrit en détail | Message rédigé, **non envoyé** |
| Cresus, groupe Maty | Statut « vendu » affiché | Message rédigé, **non envoyé** |

Fichiers : [stratégie](../docs/partnerships/SECOND_HAND_DATA_STRATEGY.md),
[proposition d'essai](../docs/partnerships/PARTNER_PILOT_PROPOSAL.md),
[contacts et messages](../docs/partnerships/PARTNER_CONTACTS_PHASE_03.md).

## 16. Moteur analytique V2

La version 2 ajoute les catégories, les pays, l'état et la dispersion relative. Cinq états remplacent `unavailable`.

| Source et nature | Montres | Q1 | Médiane | Q3 |
|---|---|---|---|---|
| Galerie des Montres, affiché | 9 652 | 87,60 € | 111,30 € | 143,40 € |
| MyWatchPrices, conseillé | 576 | 199,00 € | 285,00 € | 390,00 € |
| MostExpensiveWatches, adjugé frais compris | 228 | 331 173 € | 515 961 € | 1 389 041 € |

Cent statistiques sont calculées et 88 sont `insufficient_data`. Ces lignes ne se comparent pas entre elles. La dimension
« état » est vide, faute de source. Voir [ANALYTICS_V2.md](../docs/analytics/ANALYTICS_V2.md).

## 17. Indices et comparaisons

L'indice à composition constante (Jevons, hebdomadaire) est écrit et testé. **Aucun n'est publié** : MyWatchPrices offre 2
dates sur 5 et 7 jours sur 90, Galerie des Montres une seule date. Il pourrait l'être vers la fin de mars 2027 pour la
première source, si les relevés continuent.

## 18. Exports publics

Huit fichiers JSON et deux CSV, schéma `2.0`, avec état, périmètre, licence, méthode et avertissement. Un schéma JSON et un
exemple synthétique accompagnent chacun. La procédure GitHub Pages est écrite dans
[DEPLOYMENT_GUIDE.md](../docs/operations/DEPLOYMENT_GUIDE.md#5-publier-les-exports-sur-github-pages). **Aucun site ni aucune
interface n'a été créé.** Instantané : [phase_03](phase_03/README.md).

## 19. Contrôles qualité

| Mesure du rapprochement, moitié du fichier prise comme catalogue | Titres | Précision | Rappel | F1 | Faux positifs |
|---|---|---|---|---|---|
| **Références jamais vues (Euromontres)** | 911 | 1,000 | 0,991 | 0,996 | 0 sur 456 |
| Euromontres, fichier entier | 8 657 | 0,9998 | 0,985 | 0,993 | 1 sur 4 329 |
| MyWatchPrices, déjà connu | 740 | 1,000 | 0,995 | 0,997 | 0 |
| Galerie des Montres, déjà connu | 9 652 | 1,000 | 0,984 | 0,992 | 0 |

Les règles ont été figées avant la lecture d'Euromontres et n'ont pas changé ensuite. L'indépendance reste relative : ce
site partage probablement son exploitant avec Galerie des Montres, d'où la première ligne, limitée aux références nouvelles.

**L'annotation de 300 annonces d'occasion n'a pas eu lieu** : aucune annonce autorisée n'existe. La feuille et le protocole
sont prêts, et aucune ligne n'a été inventée. Les résultats ci-dessus valent pour des fiches produit propres et ne disent
rien des annonces de particuliers.

## 20. Tests exécutés

Résultats sur le code publié, Windows 11, Python 3.12.

| Commande | Résultat |
|---|---|
| `uv run pytest -n auto --cov=cadran` | **507 réussis**, couverture 98 % (368 en Phase 02) |
| `uv run pytest -m postgres`, PostgreSQL 16.2 local | **24 réussis** (13 en Phase 02) |
| `uv run pytest -m network` | **6 réussis** (4 en Phase 02) |
| `uv run ruff check .` | Aucune erreur |
| `uv run ruff format --check .` | 164 fichiers conformes |
| `uv run mypy` | Aucune erreur, 82 fichiers |
| `actionlint` | Aucune erreur |
| Paquet construit | Les trois migrations sont présentes |

Les tests des deux premières phases sont conservés. Certains ont été adaptés à des changements réels : nouvelle source,
révision `0003`, taille du catalogue, états des exports. Aucun n'a été retiré ni affaibli pour masquer un défaut.

Sujets ajoutés : niveaux du catalogue, écritures des marques, transfert et reprise, idempotence, intégrité des références,
sauvegarde chiffrée, essai de restauration, échec sans suppression, contrats et formats partenaires, sources
indisponibles, volumes anormaux, fraîcheur, reprise du pipeline, analyse V2, indice, schémas d'export.

## 21. Sécurité

| Contrôle | Résultat |
|---|---|
| Secrets dans les fichiers et dans tout l'historique Git | Aucun. Les adresses trouvées sont des exemples ou le mot de passe jetable de l'intégration continue |
| Adresse électronique ou chemin personnel dans les fichiers | Aucun |
| Permissions des workflows | Lecture seule ; jeton par défaut du dépôt en lecture |
| Actions GitHub | Épinglées par empreinte |
| Dépendances | `pip-audit` 2.10.1 : aucune vulnérabilité connue ; contrôle ajouté à chaque envoi |
| Détection de secrets GitHub | Active, avec blocage à l'envoi |
| Base et sauvegardes | Ignorées par Git ; artefact public déposé seulement si chaque licence le permet |
| Contrats partenaires | Ignorés par Git ; seul l'exemple fictif est versionné |
| Injection | Requêtes paramétrées ; saisie du workflow passée par l'environnement |
| Fichiers externes | Taille limitée, XML avec DOCTYPE refusé, cellules CSV neutralisées |
| Journaux et rapports | Aucune adresse de connexion ; mot de passe absent de la ligne de commande |

Restent à la charge de l'auteur : la phrase secrète des sauvegardes et, si une base distante est ouverte, un rôle limité à
cette base. Les mises à jour de sécurité automatiques de GitHub (Dependabot) sont désactivées sur le dépôt.

## 22. Problèmes rencontrés

| Problème | Solution |
|---|---|
| Casio (403) et Timex (429) refusent la vérification | Références laissées au niveau candidat |
| 129 lots d'enchères sans référence étaient ignorés | Identité limitée à la marque ; ils comptent pour elle seule |
| Titres vagues rapprochés à tort après l'extension | Un titre de mots communs n'identifie plus de modèle ; mesure indépendante sans faux positif |
| Une exécution tuée restait « en cours » et n'était pas reprise | Étapes enregistrées une à une |
| Lecture d'un CSV partenaire gardant des retours chariot | Détecté par un test existant, corrigé |
| Le nouveau format d'annotation rendait illisibles les anciennes feuilles | Détecté par un test existant ; colonne rendue facultative |
| Sur GitHub, une source lue chaque mois gardait les identités calculées avec les anciennes règles : 10 références communes au lieu de 16 | Repéré sur l'exécution 52361946991 ; un changement de règles rend la source échue une fois |
| Wikidata répond « trop de requêtes » depuis le poste | Alerte conservée ; aucune donnée de prix n'en dépend |
| Docker indisponible sur le poste | PostgreSQL 16.2 sans Docker en local, version 17 sous Docker en intégration continue |

## 23. Dette technique

- Deux historiques distincts, poste et GitHub, jusqu'à l'ouverture d'une base distante.
- L'adresse du fichier MostExpensiveWatches contient l'année 2026 : à vérifier en janvier 2027.
- L'anomalie « prix absent » est réenregistrée à chaque passage pour les mêmes 164 montres, environ 60 000 lignes par an.
- Mouvement et matériau manquent sur les trois quarts des fiches vérifiées.
- Avec une description de fichier, un partenaire doit fournir un fichier par nature de prix.
- L'essai de restauration automatique ne couvre que SQLite.
- Les seuils d'alerte et d'indice sont des choix de prudence, à revoir après quelques semaines.

## 24. État GitHub

| Élément | Valeur |
|---|---|
| Dépôt | <https://github.com/Dakarioo/CADRAN>, public, branche `main` |
| Commit de la phase | `eb2f85f`, « feat: expand market coverage and persistent infrastructure » |
| Auteur | Identité Git déjà configurée, sans co-auteur |
| Envoi | Sans réécriture d'historique ; commit distant identique au commit local |
| Vérification de ce commit | [52361702316](https://github.com/Dakarioo/CADRAN/actions/runs/52361702316), réussie |
| Correctif | `b958921`, « fix: read a source again when the matching rules change » |
| Vérification du correctif | [52362625256](https://github.com/Dakarioo/CADRAN/actions/runs/52362625256), réussie |
| dont lint, types et tests | Réussi, 75 s |
| dont PostgreSQL 17, migrations, transfert et sauvegardes | Réussi, 55 s |
| dont vulnérabilités des dépendances | Réussi, 11 s |
| Actualisations manuelles | [52361946991](https://github.com/Dakarioo/CADRAN/actions/runs/52361946991) et [52362657396](https://github.com/Dakarioo/CADRAN/actions/runs/52362657396), réussies |
| Secrets et variables du dépôt | Aucun |

Un dernier commit, limité à la documentation, consigne ces résultats.

## 25. Recommandations pour la Phase 04

1. **Envoyer les trois demandes.** C'est toujours le verrou principal, et le code ne peut plus rien y faire.
2. **Constater l'exécution planifiée** du 29 décembre 2026, puis une semaine de passages.
3. **Ouvrir une base Neon**, transférer l'historique et cocher les quatre points de la
   [preuve de persistance](../docs/infrastructure/POSTGRESQL_DEPLOYMENT.md#preuve-de-persistance).
4. **Planifier `cadran backup run`** vers un support chiffré distinct du disque principal.
5. **Lire à la main** les conditions d'ALT/FNDATA et vérifier en premier les quatre candidates Casio les mieux notées.
6. **Construire une interface de consultation** des exports, si l'auteur accepte de montrer des prix de montres neuves en le
   disant clairement. Elle peut avancer sans attendre l'occasion.
7. **Annoter 300 annonces** dès qu'un vendeur fournit un échantillon.

Ne pas commencer d'estimation, de détection d'opportunités ni de prévision : aucune donnée disponible ne les justifie.
