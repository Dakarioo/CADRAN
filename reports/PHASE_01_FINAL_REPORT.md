# CADRAN, rapport final de la Phase 01

Acquisition des données, audit des sources et fondations. État au 28 décembre 2026.
Auteur : Antonin CAVORY--DUPUIS.

## 1. Résumé exécutif

La Phase 01 livre un pipeline complet, testé et relançable, un catalogue de 53 références et un audit des sources.
Elle ne livre **aucun prix de montre réel** : aucune source étudiée n'en autorise la collecte sans accord ou abonnement.

| Question | Réponse |
|---|---|
| Le pipeline fonctionne-t-il ? | Oui, de bout en bout sur données synthétiques, et sur données réelles pour deux sources ouvertes |
| Une collecte réelle est-elle validée ? | Oui pour les taux de change et les métadonnées de marques. Non pour les prix |
| La publication de résultats est-elle autorisée ? | Oui pour la BCE et Wikidata. Non pour les annonces eBay |

CADRAN n'est donc pas opérationnel en production comme observatoire de prix. Le principal obstacle est juridique : la
licence d'eBay interdit de modéliser des prix avec ses contenus et soumet les prix moyens à un accord écrit. La priorité
de la Phase 02 est d'obtenir une première source de prix autorisée.

## 2. Objectifs

| Objectif | Résultat |
|---|---|
| Auditer les sources et leurs conditions | Atteint, avec des points à confirmer par écrit |
| Constituer un catalogue d'environ 50 références réelles | Atteint : 53 |
| Développer les connecteurs prioritaires | Atteint : BCE, Wikidata, eBay, flux partenaire |
| Construire un pipeline idempotent, normalisé et contrôlé | Atteint |
| Rapprocher les annonces du catalogue | Atteint sur cas synthétiques, non mesuré sur annonces réelles |
| Acquérir des prix réels | **Non atteint** : aucun accès autorisé |
| Préparer l'actualisation quotidienne | Atteint, planification laissée inactive |

## 3. Sources étudiées

Taux et contexte : Banque centrale européenne, Eurostat. Métadonnées : Wikidata, Wikipédia, WatchBase, sites de Rolex,
Omega, Tudor, Seiko et Tissot. Prix : eBay (Browse et Marketplace Insights), WatchCharts, Chrono24, The Watch API,
ALT/FNDATA, flux de vendeurs partenaires, Leboncoin, Vinted, Reddit, Catawiki, StockX, Etsy, Watchfinder,
Bob's Watches, Collector Square, Phillips, Christie's, Sotheby's, jeux de données Kaggle.

Le détail, les adresses et le niveau de preuve de chaque constat figurent dans
[SOURCE_AUDIT.md](../docs/data_sources/SOURCE_AUDIT.md) et
[SCRAPING_FEASIBILITY.md](../docs/data_sources/SCRAPING_FEASIBILITY.md).

## 4. Tableau comparatif des sources

| Source | Prix | Coût | Stockage | Publication | Accès testé | Statut |
|---|---|---|---|---|---|---|
| BCE | Non | Gratuit | Oui | Oui, source citée | Oui, réel | VALIDÉ |
| Wikidata | Non | Gratuit | Oui | Oui, CC0 | Oui, réel | VALIDÉ |
| Eurostat | Indice sectoriel | Gratuit | Oui | Oui, source citée | Requêtes manuelles | VALIDÉ |
| Flux partenaire | Demandés | À négocier | Selon l'accord | Selon l'accord | Simulé | CONDITIONNEL |
| eBay Browse | Demandés | Gratuit | Très limité | Non sans accord | Simulé | CONDITIONNEL |
| WatchCharts | Estimations | Dès 99 $/mois | Pendant la licence | Licence majorée | Non | CONDITIONNEL |
| The Watch API | Historique annoncé | 0 à 119 $/mois | À confirmer | Non commercial | Non | CONDITIONNEL |
| ALT/FNDATA | Enchères conclues | Payant | À confirmer | À confirmer | Non | CONDITIONNEL |
| eBay Insights | Ventes conclues | Accès restreint | Non | Non | Non | BLOQUÉ |
| Chrono24 | Demandés | Sans objet | Non | Non | Refus 403 | BLOQUÉ |
| Leboncoin, Vinted, Reddit | Demandés | Sans objet | Non | Non | `robots.txt` seulement | BLOQUÉ |
| WatchBase | Non | Payant | Non | Non | Conditions lues | REJETÉ |
| Kaggle (extraits de Chrono24) | Demandés | Gratuit | Droits douteux | Droits douteux | Non | REJETÉ |

## 5. Sources retenues et rejetées

**Retenues et actives** : BCE pour la conversion, Wikidata pour l'enrichissement.

**Retenues, en attente d'un accord** : eBay Browse API et flux de vendeurs partenaires. Les connecteurs sont prêts.

**À recontacter** : WatchCharts, The Watch API, ALT/FNDATA, maisons de vente.

**Rejetées** : WatchBase, dont les conditions excluent l'extraction systématique, et les jeux de données extraits de
Chrono24, dont l'éditeur ne détient pas les droits. Tout scraping de place de marché est exclu.

## 6. Conditions légales et techniques

- **eBay.** Accès de production soumis à candidature. Annonce affichée vieille de 6 heures au plus. Contenu supprimé
  dès qu'il n'est plus public. Modélisation de prix interdite, prix moyen soumis à accord écrit.
- **BCE.** Réutilisation libre avec mention de la source.
- **Wikidata.** CC0, client identifié, 60 secondes par requête.
- **Chrono24, WatchCharts, Rolex, Tudor.** Refus HTTP 403 des clients automatisés, respecté sans contournement.

Réserve : la page de la licence eBay en vigueur (24 juin 2025) n'a pas pu être lue en entier. Les clauses citées
viennent de la version officielle de 2018, lue directement, et d'extraits de la version actuelle. Elles doivent être
relues dans un navigateur avant toute démarche. Ce rapport n'est pas un avis juridique.

## 7. Architecture implémentée

Python 3.12, paquet `src/cadran`, environ 3 200 lignes de code et 1 200 lignes de tests. Dépendances : httpx, pydantic,
SQLAlchemy, tzdata ; psycopg en option.

Chaîne de traitement : acquisition, validation, normalisation, rapprochement, stockage, contrôle, rapport. Les règles
d'usage de chaque source sont dans le code et appliquées à chaque passage. Voir
[ARCHITECTURE.md](../docs/architecture/ARCHITECTURE.md).

## 8. Catalogue horloger initial

| Marque | Références | Lecture directe de la page officielle | Extraits de moteur de recherche |
|---|---|---|---|
| Rolex | 14 | 0 | 14 |
| Seiko | 11 | 9 | 2 |
| Omega | 10 | 0 | 10 |
| Tudor | 10 | 0 | 10 |
| Tissot | 8 | 8 | 0 |
| **Total** | **53** | **17** | **36** |

| Champ | Renseigné |
|---|---|
| Marque, collection, modèle, référence, source, date de vérification | 53 sur 53 |
| Diamètre | 52 sur 53 |
| Matériau, étanchéité | 50 sur 53 |
| Mouvement | 49 sur 53 |
| Année de lancement | 3 sur 53 |
| Année d'arrêt | 0 sur 53 |

Une valeur non lue reste vide. La référence Tudor 79030B a été écartée : les extraits obtenus se contredisaient. Les
36 références vérifiées par extraits doivent être relues dans un navigateur.

## 9. Connecteurs développés

| Connecteur | Mécanisme | État |
|---|---|---|
| BCE | Fichier XML officiel de 90 jours | Collecte réelle validée |
| Wikidata | SPARQL, cinq marques et leurs lignes de modèles | Collecte réelle validée |
| eBay Browse | OAuth, recherche par référence, pagination, données des vendeurs éliminées | Testé sur réponses simulées, jamais sur l'API réelle |
| Flux partenaire | CSV ou JSON, avec manifeste de droits obligatoire | Testé sur fichiers synthétiques, aucun partenaire |

Le client commun limite la cadence et le nombre d'appels, réessaie les pannes temporaires et s'arrête sur un refus.

## 10. Pipeline ETL

Cinq étapes : `fx:ecb`, `enrich:wikidata`, `listings:ebay`, `listings:partner_feed`, `retention`. Chacune a sa
transaction : un échec est annulé, classé et rapporté sans arrêter les autres. `--retry-failed` ne relance que les
échecs. Une seconde exécution le même jour ne crée aucun doublon.

```bash
uv run cadran run
uv run cadran run --only fx:ecb
uv run cadran run --retry-failed
uv run cadran run --fixtures
uv run cadran freshness
```

## 11. Normalisation et matching

- **Prix.** Formats français, anglais, suisse et allemand. Un « $ » seul donne une devise ambiguë, sans montant en euros.
- **Conversion.** Dernier taux publié au plus tard le jour de l'observation, vieux de 5 jours au plus.
- **Nature de l'objet.** Montre, bracelet, boîtier, boîte, pièce, réparation, autre, ambigu.
- **Rapprochement.** Seule une référence lue dans l'annonce donne `matched`. Le nom du modèle seul donne `probable`.
  Une référence absente du catalogue n'est pas remplacée par une voisine.

La confiance enregistrée est un rang, pas une probabilité. Sa validité n'a pas été mesurée sur annonces réelles.

## 12. Schéma de stockage

Sept tables : `watches`, `sources`, `pipeline_runs`, `exchange_rates`, `listings`, `listing_observations`,
`quality_issues`. Clés uniques sur la source et l'identifiant externe, une observation par annonce et par jour,
contraintes sur les prix et les taux. Conservation : 1 jour pour eBay, 365 jours pour un flux partenaire. SQLite par
défaut, PostgreSQL en option. Voir [DATA_MODEL.md](../docs/architecture/DATA_MODEL.md).

## 13. Contrôles qualité

Seize contrôles couvrent prix absents, illisibles ou non positifs, devises inconnues ou ambiguës, taux absents ou
périmés, dates futures, références contradictoires, variations brutales, doublons possibles, enregistrements rejetés,
collectes vides ou tronquées et taux élevé de montres non rapprochées. Chaque anomalie est stockée avec l'exécution et
l'annonce concernées. La liste figure dans le [dictionnaire](../docs/data_sources/DATA_DICTIONARY.md).

## 14. Tests exécutés

Exécutions locales du 28 décembre 2026, sous Windows 11.

| Commande | Résultat |
|---|---|
| `uv run pytest --cov=cadran` | 201 réussis, 3 désélectionnés (réseau et PostgreSQL), couverture de 99 % |
| `uv run pytest -m network` | 2 réussis, sur les services réels de la BCE et de Wikidata |
| `uv run ruff check .` et `ruff format --check .` | Aucune anomalie |
| `uv run mypy` (mode strict) | Aucune erreur, 42 fichiers |
| `uv run cadran catalog` | 53 références valides |
| Régressions introduites volontairement dans une copie du code | 12 sur 12 détectées par les tests |
| `uv run pytest -m postgres` | Non exécuté en local, faute de serveur ; réussi sur GitHub, voir ci-dessous |

Le workflow de vérification rejoue sous Linux le lint, les types et les tests hors ligne, puis le pipeline sur PostgreSQL 17.

| Exécution GitHub | Commit | Résultat |
|---|---|---|
| [Première](https://github.com/Dakarioo/CADRAN/actions/runs/52324163287) | `6d21a35` | Échec du test PostgreSQL ; lint, types et 201 tests réussis |
| [Deuxième](https://github.com/Dakarioo/CADRAN/actions/runs/52324452890) | `7e0e72e` | Réussite complète, PostgreSQL compris |

L'échec venait du test, pas du pipeline. Le test attendait qu'une annonce ait disparu après la purge, alors qu'elle est
observée de nouveau le lendemain. L'attente a été corrigée et complétée par un contrôle des dates et des montants.

## 15. Résultats réels obtenus

| Source | Résultat |
|---|---|
| BCE | 1 827 taux, 29 devises, 63 jours ouvrés, du 30 septembre au 28 décembre 2026 |
| Wikidata | 5 marques et 18 lignes de modèles |
| Prix de montres | **0** |
| Annonces réelles | **0** |

Les passages suivants n'ont ajouté aucun taux, ce qui confirme l'idempotence. Le dernier a duré 1,5 seconde.

Le passage synthétique, compté à la main puis comparé, donne 21 enregistrements lus, 2 rejetés, 12 montres complètes,
11 rapprochements fiables et 8 annonces exploitables. **Ces nombres décrivent des données inventées pour les tests. Ils
ne disent rien du marché ni de la précision du tri sur de vraies annonces.**

## 16. Limites rencontrées

| Problème | Traitement |
|---|---|
| Aucune source de prix autorisée | Connecteurs prêts et fermés, démarches listées |
| Sites de Rolex et Tudor en HTTP 403, Omega sans réponse | Refus respecté, vérification par extraits, méthode enregistrée |
| Licence eBay actuelle illisible par un client automatisé | Version de 2018 lue, réserve inscrite dans l'audit |
| Accessoires classés comme montres (boîte à montres, lunette, cadran avec aiguilles) | Règles renforcées, cas ajoutés aux tests |
| Enchères en cours comptées comme prix exploitables | Seul un prix demandé est exploitable |
| Références Seiko refusées par un format trop strict (SRPB41, SRPB43) | Format corrigé |
| Fichier CSV avec retours à la ligne entre guillemets mal lu | Lecture corrigée, cas ajouté aux tests |
| Modèles Wikidata sans nom | Écartés : 19 lignes au premier passage, 18 ensuite |
| Test PostgreSQL en échec à la première exécution GitHub | Attente du test corrigée, seconde exécution réussie |

## 17. État de l'automatisation quotidienne

| Élément | État |
|---|---|
| Workflow quotidien, 06 h 15, heure de Paris | Écrit, planification inactive tant que `CADRAN_SCHEDULE` n'existe pas |
| Déclenchement manuel | Disponible, exécuté une fois avec succès |
| Taux et métadonnées | Fonctionnent sans identifiant |
| eBay | Conditionné à deux secrets et à un accord écrit |
| Historique entre exécutions GitHub | Conditionné à une base PostgreSQL privée |
| Publication automatique de données | Aucune, par choix |

[L'exécution manuelle](https://github.com/Dakarioo/CADRAN/actions/runs/52324463772) du 28 décembre 2026 a passé les tests, puis collecté 1 827 taux, 5 marques et
18 lignes de modèles. Les deux étapes d'annonces ont été ignorées, faute d'accès. Le déclenchement planifié, la relance
après échec et l'écriture dans une base PostgreSQL distante n'ont pas été observés sur GitHub.

Procédure : [DAILY_UPDATE.md](../docs/operations/DAILY_UPDATE.md).

## 18. État du dépôt GitHub

Dépôt : https://github.com/Dakarioo/CADRAN, branche `main` uniquement. Il était vide avant cette phase.

| Commit | Message |
|---|---|
| `6d21a35` | `feat: establish CADRAN data acquisition foundation` |
| `7e0e72e` | `test: expect the next-day observation after retention on PostgreSQL` |

La mise à jour de ce rapport fait l'objet d'un troisième commit. Chaque publication a été faite sans `--force`, et la
présence du commit sur `origin/main` vérifiée ensuite.

Avant publication : recherche de secrets, contrôle des fichiers suivis et vérification de l'identité Git. La base, les
rapports d'exécution, les flux reçus et `.env` sont ignorés par Git. Les seules données réelles publiées sont des faits
de catalogue et des métadonnées CC0.

## 19. Dette technique

| Sujet | Conséquence | Proposition |
|---|---|---|
| Classification non mesurée sur annonces réelles | Précision inconnue | Échantillon annoté dès la première source autorisée |
| Pas de migrations | Toute évolution du schéma demande une base neuve | Alembic avant la première base à préserver |
| Droits du partenaire lus dans le manifeste, non stockés par fournisseur | Règle de conservation commune à tous les flux | Table des fournisseurs avec durée et droits |
| Catégorie de l'annonce ignorée | Indice utile perdu pour le tri | L'ajouter aux règles |
| Vocabulaire partiel hors français et anglais | Annonces étrangères classées ambiguës | Compléter selon les sources retenues |
| Historique absent côté GitHub | Chaque exécution repart de zéro | Base PostgreSQL privée |

## 20. Recommandations pour la Phase 02

1. **Obtenir une source de prix.** Proposer un pilote à deux ou trois vendeurs professionnels français, avec un accord
   écrit sur le stockage, l'analyse et la publication d'agrégats. En parallèle, poser à eBay les questions de l'audit et
   demander un devis à WatchCharts et ALT/FNDATA.
2. **Mesurer le tri.** Annoter au moins 300 annonces réelles autorisées, publier précision et rappel par catégorie, et
   n'afficher aucune statistique avant ce contrôle.
3. **Héberger une base PostgreSQL privée**, introduire Alembic, puis activer `CADRAN_SCHEDULE`.
4. **Relire les 36 références** vérifiées par extraits et compléter les années de production sur preuve.
5. **Ajouter Eurostat** comme contexte de prix, présenté comme un indice sectoriel.
6. **Statistiques par référence** : médiane, quartiles et effectif, avec un seuil minimal d'annonces.

Aucun travail d'interface ou d'estimation n'est justifié tant que le point 1 n'est pas réglé.
