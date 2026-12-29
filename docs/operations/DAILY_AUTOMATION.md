# Automatisation quotidienne

Workflow : `.github/workflows/daily.yml`. Il remplace la procédure de la Phase 01.

## État

| Élément | État au 29 décembre 2026 |
|---|---|
| Déclenchement quotidien à 06 h 15, heure de Paris | Workflow actif, mais **le premier départ prévu, le 29 décembre, n'a pas eu lieu** : [constat](PHASE_05_DAILY_RELIABILITY.md#le-premier-départ-planifié-na-pas-eu-lieu) |
| Second départ quotidien, 10 h 47 UTC | Ajouté le 29 décembre, en rattrapage |
| Déclenchement manuel | Exécuté avec succès : [PHASE_05_DAILY_RELIABILITY.md](PHASE_05_DAILY_RELIABILITY.md) |
| Déclenchement par un changement de contrat | Actif : applique le nouveau contrat sans rien collecter |
| Taux BCE, métadonnées Wikidata | Actifs, sans identifiant |
| MyWatchPrices, Galerie des Montres | Actifs, sans identifiant : prix de montres neuves sous licence ouverte |
| MostExpensiveWatches | Actif, sans identifiant : résultats de ventes d'au moins 250 000 dollars, sous licence ouverte |
| Timepiece Hunter | Actif, sans identifiant : médianes mensuelles de prix demandés d'occasion, Rolex, sous licence ouverte |
| eBay, vendeurs partenaires | Fermés, faute d'autorisation |
| Bilan et alertes | Workflow distinct, chaque jour à 09 h 30 : [PHASE_05_DAILY_RELIABILITY.md](PHASE_05_DAILY_RELIABILITY.md#bilan-quotidien) |
| Site public | Reconstruit par un workflow distinct quand tous les prix et les taux ont été lus : [GITHUB_PAGES_DEPLOYMENT.md](../web/GITHUB_PAGES_DEPLOYMENT.md) |
| Historique durable | Local seulement ; sur GitHub, relais temporaire |

**Une exécution réussie ne signifie pas qu'un prix a été collecté.** Le résumé de chaque exécution donne le nombre de prix
reçus, par nature. Une exécution limitée aux taux et aux métadonnées l'indique.

## Planification

- Chaque jour à **06 h 15, heure de Paris**. GitHub interprète l'horaire dans le fuseau `Europe/Paris` : le changement
  d'heure ne demande aucune intervention.
- Un second départ, à 10 h 47 UTC, rattrape un premier abandonné par GitHub. S'il a lieu en plus du premier, il met à jour
  les relevés du jour sans créer de doublon.
- GitHub peut retarder ou abandonner un départ en période de charge, et suspend la planification d'un dépôt public resté 60 jours sans
  activité. Dans ce cas, la réactiver depuis l'onglet Actions.
- Lancement manuel : onglet Actions, « Actualisation quotidienne », pour toutes les étapes ou une seule. L'étape
  `archive:mywatchprices` relit les éditions passées encore publiées : à lancer après la perte de l'historique.
- Deux exécutions ne se chevauchent pas : la seconde attend la fin de la première.

### Arrêter ou restreindre

Settings, Secrets and variables, Actions, onglet Variables :

| Variable | Effet |
|---|---|
| `CADRAN_SCHEDULE` = `false` | Suspend la planification. Le lancement manuel reste possible |
| `CADRAN_SOURCES` = `ecb,wikidata` | N'exécute que les sources nommées. Vide : toutes celles qui sont autorisées |
| `CADRAN_USER_AGENT` | Identité envoyée aux sources. Vide : client générique. Wikimedia recommande d'y mettre un contact |

## Déroulement

| N° | Étape | Si elle échoue |
|---|---|---|
| 1 | Installation à partir du fichier de verrouillage | Arrêt |
| 2 | Tests hors ligne | Arrêt : aucune collecte avec un code défectueux |
| 3 | Lecture de la configuration et des contrats | Arrêt |
| 4 | Restauration de l'état précédent, sans base distante | Départ d'une base vide, signalé au résumé |
| 5 | Migration du schéma | Arrêt avant collecte |
| 6 | Pipeline : taux, métadonnées, prix, conservation, statistiques | Seconde tentative |
| 7 | Seconde tentative après deux minutes, limitée aux étapes en échec | Exécution en échec |
| 8 | Exports publiables, état des sources, fiabilité des collectes | Exécution en échec |
| 9 | Copie de l'état, si toutes les licences permettent la redistribution | Historique non relayé |
| 10 | Dépôt des rapports et des exports, conservés 30 jours | Exécution en échec |

Un échec apparaît dans l'onglet Actions et GitHub prévient l'auteur par courriel selon ses préférences de compte.

## Persistance entre deux exécutions

| | Avec `CADRAN_DATABASE_URL` | Sans (situation actuelle) |
|---|---|---|
| Où est l'état | Base PostgreSQL privée | Artefact GitHub `etat-temporaire` |
| Durable | Oui, une fois la [preuve de persistance](../infrastructure/POSTGRESQL_DEPLOYMENT.md#preuve-de-persistance) apportée | **Non** |
| Durée | Celle de la base | 30 jours ; perdu si le workflow s'arrête plus longtemps |
| Accès | Privé | Téléchargeable par tout utilisateur connecté à GitHub |

L'artefact sert de relais pour calculer des variations entre deux jours. **Ce n'est pas un historique persistant** : il
faut une base distante pour cela. Il n'est déposé que si `cadran db share-check` confirme que le contrat de chaque source
présente dans la base autorise la redistribution. Ajouter une source privée arrête donc le relais : c'est voulu.

Seuls les artefacts produits par la branche `main` de ce dépôt sont relus. Le workflow n'écrit rien dans le dépôt et ne
crée aucun commit.

## Fréquence par source

| Source | Fréquence | Raison |
|---|---|---|
| BCE | Chaque jour | Publication vers 16 h les jours ouvrés ; 90 jours relus, ce qui comble les jours manqués. L'historique de 400 jours est lu une fois, pour convertir les ventes passées |
| Wikidata | Chaque jour | Contrôle ; le fichier versionné n'est réécrit que si le contenu change |
| MyWatchPrices | Chaque jour | Fichier mis à jour chaque jour par l'éditeur |
| MostExpensiveWatches | Tous les 7 jours | Fichier annuel complété au fil des ventes |
| Timepiece Hunter | Tous les 7 jours | Une édition par mois ; les éditions déjà lues ne sont pas relues, sauf la dernière |
| Galerie des Montres | Tous les 30 jours | Fichier sans rythme annoncé ; entre-temps l'étape indique `not_due`. Relue une fois si les règles d'identification changent |
| eBay, partenaires | Aucune | Pas d'autorisation |

## Pannes

| Mécanisme | Réglage |
|---|---|
| Réessais | 3 au plus, délai croissant, sur panne temporaire seulement |
| Délai par requête | 20 secondes |
| Cadence | 1 requête par seconde au plus vers une même source |
| Quota | `Retry-After` respecté jusqu'à 60 secondes, arrêt au-delà |
| Refus 401 ou 403 | Aucun nouvel essai |
| Taille d'une réponse | 200 Mo décompressés au plus |
| Durée de l'exécution | 25 minutes au plus |
| Isolement | Une source en échec n'empêche pas les autres et n'écrit rien |
| Collecte vide ou effondrée | Signalée ; aucune annonce n'est déclarée disparue |
| Plus de 30 % de prix modifiés brutalement | Lot refusé en entier, rien n'est écrit |
| Exécution tuée | Étapes terminées conservées, reprise par `--retry-failed`, verrou libéré après 60 minutes |

Journaux au format JSON, sans secret ni adresse de connexion. Après une interruption longue, relancer suffit : les taux
manquants sont relus et les prix reprennent au jour présent. Un prix non relevé un jour donné ne se reconstitue pas, sauf
archive publiée par la source (`cadran backfill`).

## Commandes locales

```bash
uv run cadran run                                 # toutes les étapes
uv run cadran run --only listings:mywatchprices   # une étape
uv run cadran run --retry-failed                  # étapes en échec du dernier passage
uv run cadran backfill mywatchprices              # éditions antérieures publiées par la source
uv run cadran status                              # état de chaque source
uv run cadran freshness                           # âge des données
uv run cadran reliability                         # taux de réussite, durées, volumes, planification
```

| Code de sortie | Sens |
|---|---|
| 0 | Réussite ; une source sans accès est signalée, pas en échec |
| 1 | Échec, ou configuration invalide |
| 2 | Réussite partielle : au moins une source en échec |
| 3 | Taux de change périmés (`cadran freshness`) |

## Codes d'erreur

| Code | Cause | Action |
|---|---|---|
| `permission_missing` | Le contrat n'autorise pas la source | Obtenir l'accord ; ne pas modifier le contrat sans preuve |
| `not_configured` | Identifiants ou fichier absents | Lire le détail de l'étape |
| `not_due` | Lecture suivante plus tard | Aucune |
| `quota_exhausted` | Quota de la source ou budget local atteint | Attendre ; ne pas multiplier les clés |
| `access_denied` | HTTP 401 ou 403 | Vérifier identifiants et droits ; ne pas insister |
| `timeout`, `source_unavailable` | Panne temporaire après trois réessais | `--retry-failed` |
| `malformed_response` | Le format de la source a changé | Adapter le connecteur et ses tests |
| `http_error` | Réponse inattendue | Vérifier l'adresse de la source |
| `suspicious_batch` | Trop de prix ont changé d'un coup | Contrôler le fichier de la source avant de relancer |
| `stale_feed` | Fichier partenaire trop ancien | Demander un export récent |
| `storage_error` | Base inaccessible ou contrainte violée | Consulter les journaux ; l'étape a été annulée |

## Secrets

Aucun n'est nécessaire aujourd'hui.

| Nom | Type | Quand |
|---|---|---|
| `CADRAN_DATABASE_URL` | Secret | Base PostgreSQL distante |
| `CADRAN_EBAY_CLIENT_ID`, `CADRAN_EBAY_CLIENT_SECRET` | Secrets | Après l'accord d'eBay |
| `CADRAN_EBAY_USAGE_APPROVED` | Variable | `true` seulement après accord écrit |
