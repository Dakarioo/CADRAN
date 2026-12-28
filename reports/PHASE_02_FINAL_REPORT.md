# CADRAN, rapport final de la Phase 02

Données réelles, stockage persistant et automatisation quotidienne. État au 28 décembre 2026.
Auteur : Antonin CAVORY--DUPUIS.

Vocabulaire employé dans tout le rapport :

| Terme | Sens |
|---|---|
| Implémenté | Le code existe |
| Testé sur données inventées | Vérifié par des tests automatiques, sans source réelle |
| Testé sur données réelles | Exécuté avec les données d'une source réelle |
| Actif | S'exécute sans intervention |
| Bloqué | Dépend d'un accès absent |

## 1. Résumé exécutif

La Phase 01 n'avait trouvé aucune source de prix autorisée. La Phase 02 en a trouvé et activé deux : **10 229 prix réels de
montres neuves**, dont le stockage, l'analyse et la publication d'agrégats sont permis par des licences ouvertes.

| Question | Réponse |
|---|---|
| Critère prioritaire : une source réelle de prix, stockable, analysable et publiable en agrégats | **Atteint**, pour des montres neuves |
| Prix d'occasion | **Aucun.** Aucune source autorisée |
| Prix de vente conclue | **Aucun.** Aucune source autorisée |
| Historique persistant | Oui en local. Non sur GitHub : relais temporaire de 30 jours |
| Automatisation | Active pour quatre sources ouvertes |

**La phase est complète sur le plan technique et partiellement complète sur les données métier.** Les prix obtenus sont des
tarifs conseillés et des prix de commerçant. Ils ne permettent pas encore d'observer un marché, encore moins celui de
l'occasion, qui motive le projet. Sept références du catalogue pilote sur 53 ont un prix ; aucune Rolex, Omega ou Tudor.

## 2. État de la Phase 01 avant intervention

| Élément | Constat |
|---|---|
| Dépôt | Branche `main`, commit `b57c371`, identique à `origin/main`, vérification GitHub réussie |
| Tests | 201 réussis |
| Base | SQLite, 7 tables, 1 827 taux, 53 références, 0 prix |
| Sources réelles | BCE et Wikidata |
| Workflow quotidien | Exécuté une fois à la main, non planifié, base vide à chaque passage |
| Schéma | Créé d'un bloc, sans migration |

Aucun commit de la Phase 01 n'a été modifié.

## 3. Objectifs de la Phase 02

| Objectif | Résultat |
|---|---|
| A. Obtenir une source réelle de prix | Atteint pour le neuf, non atteint pour l'occasion |
| B. Stockage persistant, migrations, sauvegardes | Atteint en local ; base distante bloquée |
| C. Qualité et mesure du rapprochement | Atteint sur fiches produit réelles ; bloqué sur annonces réelles |
| D. Automatisation quotidienne | Active, deux passages manuels réussis ; premier passage planifié non encore observé |
| E. Statistiques descriptives | Atteint, sur données réelles |
| F. Industrialisation | Atteint : contrats, suivi, exports, intégration continue |

## 4. Sources supplémentaires étudiées

| Famille | Étudié | Conclusion |
|---|---|---|
| Données ouvertes | data.gouv.fr, Zenodo, Euromontres, Wikipédia, Kaggle | Deux sources de prix retenues |
| Ventes publiques | État néerlandais (24 039 lots lus), États-Unis (495 lots actifs) | Droits clairs, aucune montre |
| eBay | Conditions d'accès et licence | Fermé sans accord écrit |
| WatchCharts | Offres, crédits, licence, deux scénarios de coût | Licence contraire à l'historique et aux indicateurs publics |
| Maisons de vente | Phillips, Christie's, Sotheby's, Catawiki, Drouot, Interencheres, Crédit Municipal de Paris | Aucun accès autorisé trouvé |
| Vendeurs professionnels | 20 entreprises, six pays | Prospects, aucun contact |

Preuves et classement : [PHASE_02_SOURCE_RESEARCH.md](../docs/data_sources/PHASE_02_SOURCE_RESEARCH.md). Non vérifiés :
Hugging Face et data.gov, injoignables ; texte complet de la licence eBay en vigueur ; crédits WatchCharts par requête.

## 5. Sources réellement accessibles

| Source | Donnée | Accès | État |
|---|---|---|---|
| MyWatchPrices | Prix publics conseillés, neuf | Fichier ouvert | Actif, testé sur données réelles |
| Galerie des Montres | Prix d'un commerçant, neuf | Fichier ouvert | Actif, testé sur données réelles |
| BCE | Taux de change | Fichier ouvert | Actif, testé sur données réelles |
| Wikidata | Marques et modèles | API publique | Actif, testé sur données réelles |
| eBay | Annonces | API avec accord | Bloqué ; testé sur données inventées |
| Vendeur partenaire | Annonces | Fichier fourni | Bloqué ; testé sur données inventées |

## 6. Prix réels acquis

| | MyWatchPrices | Galerie des Montres |
|---|---|---|
| Date de collecte | 28 décembre 2026 | 28 décembre 2026 |
| Enregistrements reçus | 740 | 9 801 |
| Doublons exacts | 0 | 113 |
| Rejets | 0 | 35, références publiées avec plusieurs prix |
| **Prix valides** | **576** | **9 653** |
| Sans prix | 164 | 0 |
| Marque et référence connues | 740 | 9 653 |
| Correspondance avec le catalogue pilote | 7 | 0 |
| Devise | Euro | Euro |
| Nature | Prix public conseillé, neuf | Prix affiché par un commerçant, neuf |
| Licence | CC BY 4.0 | Licence Ouverte 2.0 |

L'édition de MyWatchPrices du 16 décembre 2026, archivée sur Zenodo, ajoute 390 observations dont 250 avec un prix.

Références du catalogue pilote avec un prix : Seiko SRPB41 (430 €), SRPB43 (420 €), SRPD55 (320 €), SRPE93 (450 €),
SRPK29 (360 €) ; Tissot T120.407.17.041.00 (845 €), T127.410.11.041.00 (475 €).

Aucune donnée de démonstration n'entre dans ces chiffres : une base qui contient des données réelles refuse les données
inventées, et réciproquement.

## 7. Autorisations et restrictions

| Source | Stocker | Analyser | Publier un agrégat | Publier un prix | Redistribuer | Condition |
|---|---|---|---|---|---|---|
| MyWatchPrices | Oui | Oui | Oui | Oui | Oui | Mention et lien |
| Galerie des Montres | Oui | Oui | Oui | Oui | Oui | Mention |
| BCE | Oui | Oui | Oui | Oui | Oui | Mention |
| Wikidata | Oui | Oui | Oui | Oui | Oui | Aucune |
| eBay, WatchCharts, Chrono24 | Non | Non | Non | Non | Non | Accord écrit absent |

Les licences ont été lues sur le site de chaque éditeur et recoupées sur data.gouv.fr. MyWatchPrices relève les prix sur
les sites des marques : CADRAN se fie à la licence de l'éditeur et n'a pas audité cette collecte. Son relevé de prix de
marchands est exclu, faute de droits établis.

## 8. Partenaires potentiels

[Vingt prospects](../docs/data_sources/PARTNER_PROSPECTS.md) : 4 en France, 10 en Allemagne ou en Suisse, 4 aux Pays-Bas,
1 en Espagne, 1 au Royaume-Uni. Coordonnées lues sur leurs sites. À contacter d'abord : Kronos 360, Cresus et Collector
Square.

Quatre demandes sont rédigées : vendeur en [français](../docs/partnerships/PARTNERSHIP_REQUEST_FR.md) et en
[anglais](../docs/partnerships/PARTNERSHIP_REQUEST_EN.md), puis
[WatchCharts et eBay](../docs/partnerships/DATA_PROVIDER_REQUESTS_EN.md). **Aucune n'a été envoyée** : cette décision
appartient à l'auteur du projet.

## 9. Modèle de permissions

Un contrat JSON par source, 17 champs demandés, plus l'adresse d'accès, les natures de prix et la fréquence. Trois
valeurs possibles, `granted`, `denied` et `unknown` ; seule la première autorise. Un contrat accordé sans preuve est
refusé à la lecture.

Le contrat est consulté avant la requête, à la réception des champs, avant les statistiques, avant l'export, puis à
chaque passage pour la conservation. Un accord retiré efface les données et bloque la publication suivante. Détail :
[DATA_LICENSE_POLICY.md](../docs/data_sources/DATA_LICENSE_POLICY.md).

État : implémenté, appliqué aux sources réelles, retraits et refus testés sur données inventées.

## 10. Évolutions du schéma PostgreSQL

| Table | Apport |
|---|---|
| `providers` | Fournisseur de chaque source |
| `source_contracts` | Chaque version des permissions, avec ses dates d'effet |
| `listing_events` | Apparition, prix modifié, disparition, retour, retrait, vente confirmée |
| `price_statistics` | Statistiques datées, par source, nature de prix et périmètre |
| `publications` | Exports écrits et empreinte des fichiers |

`listings` reçoit l'état, la catégorie, l'identité retenue et l'explication du rapprochement ;
`listing_observations`, la date de validité du prix. Le schéma compte 12 tables, contre 7 auparavant, identiques sous SQLite et PostgreSQL.
Aucune table ni donnée n'a été supprimée.

La collecte réelle a été rejouée sur un serveur PostgreSQL 16 local : **statistiques identiques à celles de SQLite**.

## 11. Migrations Alembic

`0001` reproduit le schéma de la Phase 01, `0002` ajoute les évolutions.

| Cas | Vérification | Résultat |
|---|---|---|
| Base existante | Copie de la base réelle, puis base réelle après sauvegarde | 1 827 taux et 53 références conservés |
| Base neuve | Tests, SQLite et PostgreSQL | Conforme |
| Seconde exécution | Tests | Aucun changement |
| Retour arrière | Tests | Schéma de la Phase 01 retrouvé, données communes conservées |
| Échec provoqué | Tests | Base inchangée |
| Schéma migré comparé au code | Tests | Identique |

## 12. Historisation et rétention

Chaque collecte crée une observation par montre et par jour, et enregistre ce qui a changé. Une disparition donne l'état
`missing`, jamais `sold`. Une collecte incomplète, ou réduite de plus de moitié, ne fait disparaître personne.

| En base locale | Nombre |
|---|---|
| Montres suivies | 10 393 |
| Observations | 10 783 |
| Événements | 10 393, tous « première apparition » |

Aucun changement de prix n'a été observé : entre les deux éditions de MyWatchPrices, les 61 différences sont des prix
absents puis renseignés. Changements, disparitions, retours et ventes confirmées sont donc **testés sur données inventées
seulement**.

La conservation suit le contrat et s'applique aux événements, aux statistiques et aux sauvegardes. Les licences des deux
sources de prix n'imposent aucune limite. Une sauvegarde expire après 30 jours, ou plus tôt si une source l'exige, et une
restauration rejoue les effacements décidés depuis.

## 13. Matching

Ajouts : catégorie de l'annonce, accessoires, variantes et modèles voisins, vocabulaire élargi au néerlandais, à
l'italien et à l'espagnol, explication en clair, références avec barre oblique.

Mesure sur titres **réels**, sans les colonnes de marque et de référence :

| Test 2, moitié du fichier comme catalogue | MyWatchPrices | Galerie des Montres |
|---|---|---|
| Titres | 740 | 9 653 |
| Précision | 1,000 | 1,000 |
| Rappel | 0,995 | 0,983 |
| F1 | 0,997 | 0,992 |
| Taux de faux positifs | 0 % | 0 % |
| Taux d'ambiguïté | 29,3 % | 0,2 % |

Avec le catalogue pilote : 7 références sur 7 retrouvées, aucun faux positif sur 10 386 titres hors catalogue.

Trois réserves :

1. Ce sont des fiches produit, plus propres que des annonces de particuliers.
2. Un défaut de lecture a été trouvé puis corrigé sur ces mêmes titres : la mesure n'est pas indépendante.
3. **L'échantillon annoté de 300 annonces n'existe pas** : aucune annonce réelle n'est autorisée. Le protocole et les
   commandes sont prêts : [PRICE_STATISTICS.md](../docs/methodology/PRICE_STATISTICS.md#protocole-dannotation).

## 14. Moteur statistique

Effectifs, minimum, quartiles, médiane, maximum, IQR, variations à 7 et 30 jours, par source, nature de prix, marque,
modèle et référence. Une montre compte une fois. Moins de cinq montres : `insufficient_data`. Aucune moyenne n'est
publiée.

| Source | Montres | Minimum | Q1 | Médiane | Q3 | Maximum |
|---|---|---|---|---|---|---|
| MyWatchPrices | 576 | 39,90 € | 199,00 € | 285,00 € | 390,00 € | 990,00 € |
| Galerie des Montres | 9 653 | 14,40 € | 87,60 € | 111,00 € | 143,40 € | 4 492,80 € |

71 périmètres ont une valeur, 33 sont sous le seuil. Aucune variation n'est disponible : l'historique ne contient que deux
dates, écartées de 12 jours. Ces médianes décrivent deux catalogues, pas le marché.

## 15. Exports JSON et CSV

| Fichier | Statut réel |
|---|---|
| `market_overview.json` | `available`, 2 lignes |
| `brands_summary.json`, `.csv` | `partial`, 36 marques sur 40 et 33 modèles avec valeurs |
| `reference_prices.json`, `.csv` | `partial`, 7 références sur 53 |
| `data_freshness.json` | `available` |
| `pipeline_status.json` | `available` |

Une « marque » s'entend ici par source : Casio, Citizen et Festina figurent dans les deux. Instantané versionné :
[reports/phase_02/exports](phase_02/exports/README.md). Aucun site n'est déployé.

## 16. Automatisation quotidienne

Chaque jour à 06 h 15, heure de Paris : tests, contrôle des contrats, migration, collecte, statistiques, exports, état des
sources, rapport. Une seconde tentative ne reprend que les étapes en échec. Arrêt sans toucher au code :
`CADRAN_SCHEDULE` = `false`.

Sans base distante, l'état passe d'une exécution à l'autre par un artefact public de 30 jours. Cette solution n'est
possible que parce que les licences présentes permettent la redistribution, et le workflow le vérifie à chaque passage.
**Ce relais n'est pas un historique durable.** Le workflow ne crée aucun commit. Détail :
[DAILY_AUTOMATION.md](../docs/operations/DAILY_AUTOMATION.md).

## 17. Monitoring

Cinq états : `healthy`, `degraded`, `failed`, `disabled`, `waiting_for_permission`. Une source sans accès réel n'est jamais
`healthy`.

État réel de la base locale : BCE, MyWatchPrices et Galerie des Montres `healthy` ; eBay, WatchCharts et Chrono24
`waiting_for_permission` ; Wikidata `failed`. Ce dernier état est authentique : après une première lecture réussie,
Wikidata a refusé trois passages à cause d'une panne et d'une limite temporaire d'une requête par minute. L'alerte s'est
déclenchée, les autres sources ont continué. Les deux passages GitHub qui ont suivi ont lu Wikidata sans erreur.

## 18. Tests exécutés

| Contrôle | Résultat |
|---|---|
| Tests hors ligne | 368 réussis, couverture de 99 % |
| Tests PostgreSQL 16, serveur local | 13 réussis : pipeline, migrations, sauvegarde et restauration |
| Tests réseau | 4 réussis : BCE, Wikidata, MyWatchPrices, Galerie des Montres |
| Erreurs volontairement introduites dans 26 règles critiques | 26 détectées par les tests |
| Ruff, Mypy strict | Aucune erreur, 64 fichiers typés |
| Workflows, `actionlint` | Aucune erreur |
| Paquet construit | Contient les migrations |
| Tests PostgreSQL 17, Docker Compose, intégration continue | 13 réussis. Docker n'était pas démarré sur le poste local |

Des tests de la Phase 01 ont été adaptés là où la conception a changé : manifestes remplacés par des contrats, totaux
élargis aux nouvelles sources. Aucun n'a été retiré ou affaibli pour masquer une anomalie.

## 19. Résultats réels

| Capacité | Implémenté | Testé sur données inventées | Testé sur données réelles | Actif | Bloqué |
|---|---|---|---|---|---|
| Collecte de prix neufs, deux sources | Oui | Oui | Oui | Oui | |
| Taux de change | Oui | Oui | Oui | Oui | |
| Contrats et refus automatiques | Oui | Oui | Oui | Oui | |
| Historique, première apparition | Oui | Oui | Oui | Oui | |
| Changement de prix, disparition, vente | Oui | Oui | Non, aucun cas | Oui | |
| Statistiques et exports | Oui | Oui | Oui | Oui | |
| Variations à 7 et 30 jours | Oui | Oui | Non, recul insuffisant | Oui | |
| PostgreSQL local | Oui | Oui | Oui | Non, SQLite utilisé | |
| PostgreSQL distant | Oui | | | | Hébergement |
| Sauvegarde et restauration | Oui | Oui | Oui | À la demande | |
| Rapprochement sur annonces | Oui | Oui | Fiches produit seulement | | Annonces autorisées |
| eBay | Oui | Oui | Non | | Accord écrit |
| Vendeur partenaire | Oui | Oui | Non | | Accord écrit |

## 20. Problèmes rencontrés

| Problème | Traitement |
|---|---|
| Aucune source d'occasion autorisée | Non résolu ; demandes prêtes |
| Références avec barre oblique mal lues | Trouvé sur titres réels, corrigé, testé |
| Modifier une table SQLite pouvait effacer les observations en cascade | Clés étrangères suspendues pendant la migration, puis vérifiées |
| Même référence publiée avec plusieurs prix (35 cas) | Rejetée et signalée : aucun prix n'est choisi au hasard |
| Échantillon à annoter tiré de façon déséquilibrée, ce qui aurait biaisé les taux | Remplacé par un tirage aléatoire simple |
| Le client envoyait le nom du projet et l'adresse du dépôt à chaque source | Remplacé par un client générique, réglable avec `CADRAN_USER_AGENT` |
| Fichier Wikidata versionné réécrit à chaque passage | Réécrit seulement si le contenu change |
| Panne de Wikidata pendant la phase | Respectée, signalée, sans contournement |

## 21. Dette technique

- Pas de transfert de SQLite vers PostgreSQL : l'historique local ne suivra pas automatiquement une base distante.
- Sauvegardes non chiffrées et non planifiées en local.
- Deux sources tenues par de petits éditeurs : un changement de format ou de licence les arrêterait. Relire leurs licences
  chaque trimestre.
- Un connecteur par source de fiches produit : un troisième justifierait une description par configuration.
- Catalogue pilote éloigné des sources disponibles : Rolex, Omega et Tudor n'ont aucun prix.
- Contrats des partenaires hors du dépôt : prévoir leur transmission au workflow au premier accord.
- Seuil de cinq montres choisi par prudence, à réviser avec des données d'occasion.

## 22. État GitHub

| Élément | État |
|---|---|
| Dépôt | https://github.com/Dakarioo/CADRAN, branche `main` |
| Commit principal | `98e14d2`, envoyé sans réécriture d'historique et vérifié sur `origin/main` |
| Vérification automatique | [Réussie](https://github.com/Dakarioo/CADRAN/actions/runs/52345644866) : 368 tests, puis 13 tests sur PostgreSQL 17 démarré par Docker Compose |
| Premier passage quotidien, lancé à la main | [Réussi](https://github.com/Dakarioo/CADRAN/actions/runs/52345838535) : 10 229 prix réels, quatre sources `healthy` |
| Second passage, lancé à la main | [Réussi](https://github.com/Dakarioo/CADRAN/actions/runs/52346037519) : 33 387 lignes relues, aucune montre ajoutée en double |
| Premier passage planifié | Prévu le 29 décembre 2026 à 06 h 15, **non observé** à la date de ce rapport |
| Secrets et variables | Aucun |

La planification est donc active, mais seul le lancement manuel est démontré. Après le premier passage planifié, contrôler
l'onglet Actions.

## 23. Recommandations pour la Phase 03

1. **Obtenir un premier vendeur d'occasion.** Envoyer deux ou trois demandes personnalisées. C'est le seul vrai verrou du
   projet, et il ne se lève pas avec du code.
2. **Annoter 300 annonces** de ce vendeur, puis mesurer le rapprochement selon le protocole.
3. **Choisir une base PostgreSQL distante**, pour un historique durable et automatique.
4. **Envoyer les questions à eBay**, sans attendre la réponse pour avancer.
5. **Étendre le catalogue** à Casio, Citizen, Timex et Certina, qui ont déjà des prix, pour comparer plusieurs natures de
   prix sur une même référence.
6. **Reporter l'interface** jusqu'à disposer d'un mois d'historique et d'une source d'occasion. Une page statique fondée
   sur les exports actuels est possible, si elle dit clairement qu'elle montre des prix de montres neuves.

Ne pas commencer d'estimation ni de détection d'anomalies avant d'avoir des ventes conclues ou des annonces d'occasion
suivies dans le temps.
