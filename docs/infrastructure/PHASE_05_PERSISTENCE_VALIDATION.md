# Validation de la persistance

Ce qui a été essayé le 29 décembre 2026, avec quel résultat, et ce qui ne l'a pas été.

## Conditions

Serveur **PostgreSQL 16.2 local**, sur le poste, dans un dossier temporaire et supprimé ensuite. Données : l'historique réel du
poste, 44 288 lignes, schéma `0004`. Docker n'était pas démarré : l'essai sur PostgreSQL 17 est celui de l'intégration
continue, à chaque envoi de code.

**Aucun essai n'a porté sur un serveur distant.**

## Résultats

| Essai | Résultat | Nature |
|---|---|---|
| Transfert de l'historique réel, SQLite vers PostgreSQL | 13 tables sur 13 identiques, sommes de prix égales, 8 secondes | Données réelles |
| Médianes d'occasion, nouvelle table | 2 021 lignes copiées, contenu identique | Données réelles |
| Deux exécutions successives | 12, puis 13, puis 14 exécutions ; 10 698 annonces et 11 088 observations inchangées | Données réelles |
| Références orphelines | 0 | Données réelles |
| Sauvegarde `pg_dump` chiffrée | 1,2 Mo, relue | Données réelles |
| Restauration dans une seconde base | 44 324 lignes ; empreintes des observations et des médianes identiques | Données réelles |
| Restauration dans une base occupée | Refusée | Données réelles |
| Mauvaise phrase secrète | Refusée | Données réelles |
| Nouveau transfert après deux exécutions sur la destination | Refusé : il les aurait effacées | Données réelles |
| État laissé par GitHub en révision `0003`, relu par le nouveau code | 42 361 lignes restaurées, migration en `0004`, 0 référence orpheline | Artefact réel du 28 décembre |
| Adresse de regroupement, pilote absent, connexion en clair | Refusés avec une explication, sans afficher l'adresse | Tests automatiques |

L'essai de l'artefact est le plus important pour la suite : c'est le chemin que prendra la première exécution GitHub après
la publication de la Phase 05.

## Taille et croissance

| Table | Taille |
|---|---|
| Annonces | 10,2 Mo |
| Observations | 2,0 Mo |
| Événements | 1,5 Mo |
| Taux de change | 1,0 Mo |
| Médianes d'occasion | 0,5 Mo |
| **Base entière** | **23 Mo** |

| Source de croissance | Rythme | Par an |
|---|---|---|
| Observations de MyWatchPrices | 740 par jour | environ 270 000 lignes |
| Observations de Galerie des Montres | 9 652 par mois | environ 116 000 lignes |
| Statistiques | environ 190 par jour | environ 70 000 lignes |
| Détail des anomalies de qualité | environ 200 par jour | **borné à 90 jours** depuis la Phase 05 |

Soit de l'ordre de 100 Mo par an. Avant la Phase 05, les mêmes « prix absents » étaient réécrits chaque jour et gardés sans
limite, soit près de 75 000 lignes par an sans information nouvelle. Leur détail est maintenant oublié après 90 jours
(`CADRAN_ISSUES_RETENTION_DAYS`) ; leur nombre par règle reste dans chaque exécution.

## Ce qui reste à prouver

| Point | Ce qui manque |
|---|---|
| Persistance distante | Un compte d'hébergeur |
| Réveil d'une base endormie | Idem. Le client attend la connexion, et le workflow fait une seconde tentative |
| Exécution planifiée écrite dans une base durable | Le secret, puis le passage du planning |
| Durée d'un transfert à distance | Dépendra du réseau |

La base distante reste donc dans l'état **préparée**, et non opérationnelle.
