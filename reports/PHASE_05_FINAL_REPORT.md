# CADRAN, rapport de la Phase 05

Extension des données, marché de l'occasion et fiabilité en service. 29 décembre 2026.

## 1. Résumé exécutif

| Question | Réponse |
|---|---|
| CADRAN a-t-il des prix d'occasion ? | **En partie.** Une source ouverte donne des médianes de prix **demandés** pour 169 références Rolex. Aucune vente, aucun état de montre, aucune autre marque |
| Le catalogue a-t-il grandi ? | Oui : 219 à 565 références vérifiées, 7 à 12 marques. 291 lues sur la page du fabricant, 55 Rolex sur une preuve plus faible |
| L'historique est-il durable ? | **Non.** PostgreSQL est prêt et essayé avec les données réelles, mais aucune base distante n'existe : il faut un compte personnel |
| L'actualisation tourne-t-elle seule ? | **Pas démontré.** Le premier départ planifié, le 29 décembre à 06 h 15, n'a pas eu lieu. Les exécutions manuelles réussissent. Un départ de rattrapage est ajouté |
| Le site est-il à jour et contrôlé ? | Sections 27 et 32 |
| Une évolution ou un indice est-il publié ? | Non. Aucune série ne remplit les conditions, et aucun seuil n'a été abaissé |

État par chantier. « Actif » signifie en service sur GitHub ou sur le site public.

| Chantier | Implémenté | Testé | Validé sur données réelles | Actif | Bloqué ou non commencé |
|---|---|---|---|---|---|
| A. Occasion, source ouverte | Oui | Oui | Oui, 2 021 médianes | Section 32 | Occasion hors Rolex : accord écrit nécessaire |
| A. Partenariats | Messages et dossier prêts | Sans objet | Non | **Non** | Envoi par l'auteur |
| B. PostgreSQL | Oui | Oui, 25 tests | Oui, sur un serveur **local** | **Non** | Compte d'hébergeur |
| B. Sauvegardes | Oui | Oui | Oui | À la main seulement | Planification et copie hors du poste : non commencées |
| C. Catalogue | Oui | Oui | Oui | Section 32 | 460 Casio à lire à la main |
| D. Publication atomique, retrait | Oui | Oui | Oui, sur copies | Section 32 | |
| D. Départ planifié | Oui | Fichier validé | **Non** | **Non démontré** | Dépend de GitHub |
| D. Bilan et alertes | Oui | Oui | Oui, depuis le poste | Section 17 | |
| E. Séparation des prix, seuils | Oui | Oui | Oui | Oui | |
| E. Évaluation sur l'occasion | Protocole prêt | Sans objet | **Non** | **Non** | Aucune annonce d'occasion autorisée |
| F. Site | Oui | Oui | Oui | Section 32 | Lecteur d'écran réel : non commencé |
| G. Sécurité | Oui | Oui | Oui | Oui | Alertes Dependabot : une commande |

## 2. État de départ

Dépôt sur `main`, commit `2c0748a`, sans changement local ni distant. Phases 01 à 04B conservées.

| Élément | Constat |
|---|---|
| Données en ligne | Relevé du 28 décembre 2026, trois sources de prix, aucune occasion |
| Catalogue | 219 références vérifiées, 627 candidates |
| Tests | 512 Python hors ligne, 170 du site, 37 scénarios |
| Départs planifiés observés | 0 |
| Base distante | Aucune |

## 3. Skills utilisés

| Skill | Usage |
|---|---|
| `web-security-compliance-guardian` | Analyse statique, secrets, workflows, dépendances : section 24 |
| `dataviz` | Section « L'occasion » de la page Marché, tableaux joints aux figures |

Aucun autre skill n'a été chargé. Le catalogue, PostgreSQL et l'automatisation prolongent le code existant.

## 4. Objectifs

| Objectif | Résultat |
|---|---|
| Trouver des prix d'occasion utilisables | Partiel : Rolex, prix demandés |
| Étendre le catalogue sans inventer | Atteint |
| Base distante | Préparée, bloquée |
| Automatisation quotidienne prouvée | **Non atteint** |
| Publication qui ne mélange pas deux relevés | Atteint |
| Qualité et natures de prix | Atteint |
| Site amélioré, identité inchangée | Atteint |
| Audit de sécurité | Atteint |

## 5. Sources étudiées

Plus de vingt sources lues ou relues les 28 et 29 décembre 2026.
[Enquête complète](../docs/data_sources/PHASE_05_SECOND_HAND_RESEARCH.md).

| Décision | Sources |
|---|---|
| Retenue | Timepiece Hunter |
| Conditionnelle, jamais interrogée | Mazalgo |
| Prospects | Collector Square, Kronos 360, Cresus, Bernard Watch, ALT / FNDATA |
| Fermées par leurs conditions | eBay, WatchCharts, Chrono24, WatchPatrol |
| Rejetées, droit non établi | Copies de sites sur Hugging Face, Kaggle, Apify |
| Écartées | Ventes publiques française, espagnole, suédoise, allemande et américaine : protection contre les robots, interdiction, conditions absentes ou aucune montre |

Aucune protection n'a été contournée. Un site qui a refusé un client automatique n'a pas été relancé.

## 6. Données d'occasion trouvées

| Mesure | Valeur |
|---|---|
| Source | [Timepiece Hunter](https://huggingface.co/datasets/timepiecehunter/used-rolex-prices), médianes calculées par l'éditeur |
| Nature | Prix **demandés** par des marchands |
| Médianes enregistrées | 2 021, sur deux éditions : 10 novembre et 13 décembre 2026 |
| Références | 169, dont 159 dans la dernière édition ; toutes Rolex |
| Annonces situées dans un pays, dernière édition | 10 948 |
| Lignes rejetées | 0 sur 1 712 |

Ce que ces données ne disent pas : prix de vente, état, année, boîte, papiers. 161 médianes de pays sur 894 reposent sur un
seul marchand ; le site le signale.

Elles sont rangées dans leur propre table et leur propre export. Elles n'entrent dans aucune statistique, aucun écart entre
sources, aucun indice.

## 7. Conditions de licence

| Source | Licence | Preuve |
|---|---|---|
| Timepiece Hunter | CC BY 4.0 | Fichier `LICENSE` du jeu et page de l'étude, lus le 29 décembre 2026 |
| Mazalgo | CC BY 4.0 **annoncée** | Une page de l'éditeur nomme une autre société comme origine, et les conditions de celle-ci interdisent la reprise. Aucune valeur publiée |
| Sources des phases précédentes | Inchangées | `data/contracts` |

**Incertitude.** Timepiece Hunter ne publie pas les accords de ses marchands. La licence porte sur ses propres calculs. Si une
interdiction apparaît, le retrait demande une seule modification.

## 8. Partenariats

Quatre messages prêts, **aucun envoyé** : Collector Square, Kronos 360, Cresus, et une question à Mazalgo. L'ordre a changé depuis
la Phase 03 : Collector Square passe en tête, car il décrit l'état de chaque montre.

[Stratégie](../docs/partnerships/PHASE_05_PARTNERSHIP_STRATEGY.md),
[messages](../docs/partnerships/PHASE_05_CONTACT_READY.md).

## 9. Catalogue avant et après

| Mesure | Avant | Après |
|---|---|---|
| Références vérifiées | 219 | 565 |
| Marques vérifiées | 7 | 12 |
| Candidates | 627 | 546 |
| Taux de vérification | 25,9 % | 50,9 % |
| Fiches avec un diamètre | 218 | 547 |
| Fiches avec un matériau | 50 | 105 |
| Fiches avec un mouvement | 49 | 75 |

Le nombre de fiches a plus augmenté que leur richesse : 19 % ont un matériau, contre 23 % avant.

## 10. Nouvelles références vérifiées

| Marque | Ajouts | Preuve |
|---|---|---|
| Timex | 100 | Page du fabricant |
| Laco | 74 | Page du fabricant |
| LIP | 58 | Page du fabricant |
| Orient | 55 | Page du fabricant |
| Rolex | 55 | Adresse officielle lue dans un moteur de recherche, `search_index` sur la fiche |
| Hamilton | 4 | Page du fabricant |
| **Total** | **346** | |

374 pages contrôlées, 291 confirmées, 83 rejetées. Preuves : [phase_05/evidence](phase_05/README.md). Un test refuse toute nouvelle
référence sans preuve.

Rolex, Casio et une partie de Citizen refusent ou n'acceptent pas la lecture automatique. Les 460 Casio restent candidates.
[Méthode et détail](../docs/catalog/PHASE_05_CATALOG_EXPANSION.md).

## 11. Couverture des prix

| Références vérifiées | Avant | Après |
|---|---|---|
| Avec un prix du neuf | 161 | 323 |
| Avec une médiane d'occasion | 0 | 68, toutes Rolex |
| Avec au moins un prix | 161 | 391 |
| Avec un prix neuf dans deux sources | 8 | 8 |
| Sans aucun prix | 58 | 174 |

Les prix du neuf ajoutés étaient déjà lus : la vérification leur donne une fiche, elle ne crée aucun prix. Le nombre de montres avec
prix, toutes références confondues, reste de 10 533.

Laco, Omega, Orient et Tudor n'ont aucun prix. Le site le dit.

## 12. Architecture PostgreSQL

Le code des phases précédentes est conservé : même schéma, SQLite sur le poste, PostgreSQL à distance, migrations Alembic.

| Ajout | Effet |
|---|---|
| Table `published_medians`, migration `0004` | Médianes d'éditeur séparées des observations |
| Lecture de l'adresse telle que l'hébergeur la donne | `postgres://` et `postgresql://` acceptés |
| Refus d'une adresse de regroupement | Elle casse migrations et sauvegardes |
| Journal des anomalies limité à 90 jours | Croissance bornée |

La révision `0004` a une marche arrière essayée.

## 13. État de la base distante

**Préparée, non opérationnelle.** Aucun compte, aucun secret GitHub, aucune connexion distante essayée.

Recommandation : Neon, région de Francfort, offre gratuite. La base occupe 23 Mo pour 1 Go offert et se réveille seule. Mise en
service en douze étapes, une demi-heure environ :
[PHASE_05_DATABASE_DEPLOYMENT.md](../docs/infrastructure/PHASE_05_DATABASE_DEPLOYMENT.md#mise-en-service-pas-à-pas).

En attendant, l'historique de GitHub passe d'une exécution à l'autre par un artefact de 30 jours, sans garantie.

## 14. Migration des données

Essai avec l'historique réel du poste, vers un PostgreSQL 16.2 local.

| Contrôle | Résultat |
|---|---|
| Tables identiques | 13 sur 13 |
| Lignes | 44 288, en 8 secondes |
| Sommes de prix | Égales |
| Références orphelines | 0 |
| Deux exécutions ensuite | Aucun doublon |
| État laissé par GitHub en révision `0003`, relu et migré | 42 361 lignes |
| Nouveau transfert vers une base déjà utilisée | Refusé |

La base SQLite d'origine n'a été ni modifiée ni supprimée. [Validation](../docs/infrastructure/PHASE_05_PERSISTENCE_VALIDATION.md).

## 15. Sauvegardes

| Élément | État |
|---|---|
| Copie, empreinte, chiffrement, restauration | Fonctionnels, essayés avec les données réelles |
| Restauration PostgreSQL dans une autre base | 44 324 lignes, contenu identique |
| Seconde copie sur un autre disque | Fonctionnelle, **non configurée** |
| Tâche planifiée | **Aucune** |
| Copie hors du poste | **Aucune** |

Une panne du disque ferait aujourd'hui perdre l'historique du poste.
[Plan](../docs/infrastructure/PHASE_05_BACKUP_PLAN.md).

## 16. Automatisation quotidienne

| Règle | Fonctionnement |
|---|---|
| Départs | 06 h 15 à Paris, puis rattrapage à 10 h 47 UTC |
| Échec d'une source de prix quotidienne ou de la BCE | Rien n'est publié, le site garde sa date |
| Échec de Wikidata ou de Timepiece Hunter | Publication normale |
| Contrat modifié | Effacement, calcul et publication sans collecte |
| Publication | Un dossier par relevé ; une page ne lit que le sien |
| Historique plus court que celui du site | Refusé, sauf accord manuel |
| Relevé joint au dépôt | Dernier recours |

Le retrait a été simulé pour chacune des quatre sources de prix, sur une copie de la base réelle. Le site s'est reconstruit dans les
quatre cas, après une correction de la page Marché. [Détail](../docs/operations/PHASE_05_DAILY_RELIABILITY.md).

## 17. Résultats des exécutions

**Avant la publication de cette phase**, quatre exécutions réelles, toutes lancées à la main ou par enchaînement :

| Exécution | Résultat |
|---|---|
| [52389336211](https://github.com/Dakarioo/CADRAN/actions/runs/52389336211), actualisation | Réussie |
| [52389510208](https://github.com/Dakarioo/CADRAN/actions/runs/52389510208), publication | Annulée à 15 minutes : téléchargement du navigateur de test bloqué |
| [52392486601](https://github.com/Dakarioo/CADRAN/actions/runs/52392486601), actualisation | Réussie |
| [52392688914](https://github.com/Dakarioo/CADRAN/actions/runs/52392688914), publication | Réussie |

**Départ planifié.** Attendu le 29 décembre à 06 h 15. À 10 h 11, GitHub n'en listait aucun. Workflow actif, fichier présent sur `main`,
aucun incident annoncé. Un départ abandonné par GitHub, cas prévu par sa documentation, est l'explication la plus probable. Elle n'est
pas prouvée.

Les exécutions de cette phase sont ajoutées après l'envoi.

## 18. Monitoring et alertes

« Bilan et surveillance » lit chaque jour à 09 h 30 les exécutions de GitHub, les contrats et le site public. Une alerte met
l'exécution en échec, et GitHub écrit au propriétaire du dépôt. Aucun service extérieur, aucun coût.

Alertes : échecs répétés, absence de départ planifié depuis 26 heures, source périmée, relevé ancien, chute de volume, échec de
publication, permission expirée, artefact proche de sa disparition, dépendance vulnérable.

**Limite.** Ce bilan est lui aussi planifié par GitHub. S'il ne part pas, rien n'alerte, sauf le bandeau « Relevé ancien » du site.

## 19. Améliorations statistiques

| Point | Changement |
|---|---|
| Natures de prix | Cinq avec des statistiques, jamais réunies ; deux absentes, nommées comme telles |
| Médianes d'éditeur | Affichées comme calculées par l'éditeur |
| Seuils | **Inchangés** |
| Règles d'identification, version 4 | Hamilton, Laco, LIP et Orient ; trois rapprochements faux corrigés |
| Traçabilité | Source, licence, périmètre, effectif, nature, date, méthode et état dans les neuf exports |

L'identification n'a **pas** été évaluée sur des annonces d'occasion : les scores publiés concernent des titres de montres neuves.
[Qualité](../docs/analytics/PHASE_05_DATA_QUALITY.md).

## 20. Historique des prix

| Série | Dates | Étendue | Publiée comme évolution |
|---|---|---|---|
| MyWatchPrices | 16, 28 et 29 décembre 2026 | 13 jours | Non : 5 dates et 30 jours exigés |
| Galerie des Montres | 28 décembre 2026 | 0 jour | Non |
| Occasion, 140 références | 10 novembre et 13 décembre 2026 | 33 jours | Non : 2 dates |

Aucun prix conseillé n'a changé entre ces dates. Indice : 2 dates hebdomadaires sur 5 et 7 jours sur 90 pour la source la plus avancée.
Première date possible : fin mars 2027, si le relevé quotidien se maintient.

## 21. Améliorations du site

Le site public a été parcouru avant toute modification. Identité L'Observatoire inchangée.

| Page | Amélioration |
|---|---|
| Fiche | Prix demandé d'occasion, par pays, avec le nombre d'annonces et de marchands |
| Marché | Section « L'occasion » ; page constructible si une source est retirée |
| Explorer | Filtres repliés sur téléphone ; choix « Occasion, prix demandé » |
| Méthodologie | Marques sans prix calculées depuis le catalogue |
| Toutes | Une page ne mélange plus deux relevés |

571 pages prérendues contre 225. [Détail](../docs/web/PHASE_05_PRODUCT_IMPROVEMENTS.md).

## 22. Accessibilité

axe-core, règles A, AA et bonnes pratiques : aucune violation sur 9 pages, ordinateur et téléphone, dans Chromium, Firefox et WebKit.
Clavier, redistribution, espacement du texte et taille des cibles conformes aux scénarios.

Non vérifié : lecteur d'écran réel, téléphones réels. Dans Safari, Tab ignore les liens tant que l'utilisateur ne l'a pas demandé.

## 23. Performances

| Mesure | Avant | Après |
|---|---|---|
| Catalogue chargé par « Explorer », compressé | 6 Ko | 14 Ko |
| Site construit | | 23 Mo, 571 pages |

Mesures Lighthouse du site public : ajoutées après l'envoi.

## 24. Sécurité

| Gravité | Constats | État |
|---|---|---|
| Critique, élevée | 0 | |
| Moyenne | 1 : réponse d'une source sans limite de taille | Corrigé |
| Faible | 3 : formule de tableur, journal sans fin, alertes Dependabot | 2 corrigés, 1 au choix de l'auteur |

Aucun secret dans l'historique Git complet. Aucune vulnérabilité connue dans les dépendances Python et Node. Ce n'est pas un test
d'intrusion. [Audit](../docs/security/PHASE_05_SECURITY_AUDIT.md).

## 25. Tests Python

| Suite | Nombre | Résultat |
|---|---|---|
| Hors ligne, unitaires et intégration | 591 | Réussis |
| PostgreSQL 17 | 25 | Exécutés par l'intégration continue : section 31 |
| Réseau, sources réelles | 7 | 6 réussis. Wikidata a refusé ce poste (HTTP 429). Les médianes ont demandé un second essai après une coupure |
| ruff, mypy, actionlint | | Réussis |

512 avant la phase. Aucun test n'a été retiré pour masquer une anomalie.

## 26. Tests frontend

| Suite | Résultat |
|---|---|
| Unitaires et intégration | 205 réussis |
| Scénarios Chromium, ordinateur et téléphone | 40 sur 40 |
| Scénarios Firefox | 37 sur 37 |
| Scénarios WebKit et iPhone simulé | 39 sur 40 : la touche Tab de Safari, déjà connu |
| Types, style, schémas, construction | Réussis |

Ces tests n'utilisent des données inventées que pour les courbes et l'indice, qui n'existent pas encore. Elles ne quittent pas les
tests.

## 27. Tests de déploiement

Avant l'envoi, avec le site public et l'artefact GitHub réels :

| Essai | Résultat |
|---|---|
| Première publication après l'envoi : relevé retenu, construction, scénarios | Relevé GitHub du 28 décembre retenu, 39 scénarios réussis, 1 ignoré faute de données d'occasion dans ce relevé |
| État GitHub relu et migré par le nouveau code | Réussi |
| Retrait de chacune des quatre sources de prix | Site reconstruit |

Résultats en ligne : ajoutés après l'envoi.

## 28. Problèmes rencontrés

| Problème | Cause | Correction |
|---|---|---|
| Premier départ planifié absent | Probablement abandonné par GitHub | Second départ, alerte après 26 heures |
| 11 scénarios sur 40 en échec, d'abord annoncés à tort comme réussis | La page Méthodologie lisait le catalogue sans l'annoncer | Fichier annoncé, test qui couvre toutes les pages |
| Relevé du dépôt préféré à celui de GitHub parce que plus récent | Deux bases aux historiques différents : les relevés suivants auraient été refusés | Relevé du dépôt en dernier recours, test ajouté |
| Page Marché impossible à construire sans MyWatchPrices | Page écrite autour d'une source | Elle s'appuie sur les sources restantes |
| Publication annulée à 15 minutes | Téléchargement du navigateur de test | Trois essais de 90 secondes |
| Fabricants illisibles : Rolex, Casio | Refus des clients automatiques | Preuve plus faible, indiquée, ou montre laissée candidate |

## 29. Dette technique

| Point | Effet |
|---|---|
| Deux historiques : poste et GitHub | Prend fin avec la base distante |
| Relais par artefact de 30 jours | Perte possible après 30 jours sans exécution |
| Fiches pauvres en caractéristiques | 19 % de matériaux, 13 % de mouvements |
| Écart entre sources : un seul commerçant | Ne décrit pas un marché |
| Sites de fabricants illisibles par programme | Vérification manuelle pour Casio |
| Contrôle visuel fait à l'œil | Aucune comparaison automatique d'images |

## 30. Résultats avant et après

| Mesure | Phase 04B | Phase 05 | Nature du changement |
|---|---|---|---|
| Références vérifiées | 219 | 565 | Qualité : chacune a une preuve |
| Références vérifiées avec un prix | 161 | 391 | Couverture |
| Marques vérifiées | 7 | 12 | Couverture |
| Sources de prix | 3 | 4 | Une nouvelle nature : occasion demandée |
| Montres avec un prix valide | 10 533 | 10 533 | Aucun |
| Médianes d'occasion publiées | 0 | 2 021 | Volume, calculé par un tiers |
| Observations de prix, base du poste | | 11 828 | Volume : mêmes montres relues un autre jour |
| Dates de prix conseillés, base du poste | | 3 | Historique |
| Séries éligibles à une évolution | 0 | 0 | Aucun |
| Fraîcheur des prix du neuf | 28 décembre | 29 décembre | |
| Lignes rejetées, Galerie des Montres | 35 sur 9 801 | 35 sur 9 801 | Aucun |
| Lignes rejetées, autres sources de prix | 0 | 0 | Aucun |
| Pages du site | 225 | 571 | Conséquence du catalogue |
| Tests Python, tests du site, scénarios | 512, 170, 37 | 591, 205, 40 | |

L'augmentation du volume ne prouve pas une meilleure qualité. Ce qui a gagné en qualité : une preuve par référence, trois
rapprochements faux retirés, deux relevés qui ne se mélangent plus.

## 31. État GitHub

| Élément | Valeur |
|---|---|
| Dépôt | <https://github.com/Dakarioo/CADRAN>, branche `main` seule |
| Description et adresse du site | Renseignées le 29 décembre 2026 |
| Version | 0.5.0 |

Commit, intégration continue et publication : ajoutés après l'envoi.

## 32. URL publique vérifiée

<https://dakarioo.github.io/CADRAN/>. Résultat du contrôle : ajouté après l'envoi.

## 33. Actions nécessitant l'auteur

| Priorité | Action | Durée estimée |
|---|---|---|
| 1 | Vérifier demain que le départ planifié a eu lieu : `gh run list --workflow daily.yml --event schedule` | 1 minute |
| 2 | Ouvrir la base distante : [douze étapes](../docs/infrastructure/PHASE_05_DATABASE_DEPLOYMENT.md#mise-en-service-pas-à-pas) | 30 minutes |
| 3 | Relire et envoyer les [quatre messages](../docs/partnerships/PHASE_05_CONTACT_READY.md) | 40 minutes |
| 4 | Définir la phrase de chiffrement et la [seconde copie](../docs/infrastructure/PHASE_05_BACKUP_PLAN.md#à-faire-une-fois) | 15 minutes |
| 5 | Activer les alertes : `gh api -X PUT repos/Dakarioo/CADRAN/vulnerability-alerts` | 1 minute |
| 6 | Vérifier la double authentification du compte GitHub | 2 minutes |
| 7 | Contrôler les Casio à la main, en commençant par les 97 de MyWatchPrices | Quelques minutes par montre |

## 34. Recommandations pour la Phase 06

1. Mettre en service la base distante avant toute nouvelle source : chaque jour perdu l'est pour de bon.
2. Constater sept départs planifiés de suite. Sinon, choisir un déclencheur extérieur à GitHub.
3. Dès le premier accord d'un vendeur : 300 annonces annotées à la main, avant de publier un prix.
4. Relire LuxRecord, qui annonce une ouverture sous CC BY 4.0 le 1er février 2027.
5. Compléter matériaux et mouvements avant d'ajouter d'autres références.
6. Écouter le site avec un lecteur d'écran.
7. Attendre fin mars 2027 pour un premier indice, sans abaisser les seuils.
