# Déployer CADRAN sur PostgreSQL

Où vivent les données, comment installer un serveur local, quel hébergement distant choisir et comment prouver qu'il
conserve réellement l'historique. Transfert depuis SQLite : [DATABASE_MIGRATION.md](DATABASE_MIGRATION.md). Sauvegardes :
[BACKUP_STRATEGY.md](BACKUP_STRATEGY.md).

## État au 28 décembre 2026

| Élément | État |
|---|---|
| SQLite sur le poste | **En service**, données réelles, 14,9 Mo |
| PostgreSQL local | **Opérationnel et vérifié** : historique réel transféré, deux exécutions successives, sauvegarde restaurée |
| PostgreSQL en intégration continue | Version 17 sous Docker, à chaque envoi de code |
| Relais GitHub par artefact | **En service, temporaire** : 30 jours, sans garantie de conservation |
| PostgreSQL distant | **Inexistant.** Aucun compte n'a été créé et aucune connexion distante n'a été essayée |

Tout le nécessaire à un serveur distant est écrit et testé en local. Il manque un compte, que seul l'auteur du projet peut
ouvrir : voir [Mettre en service](#mettre-en-service-une-base-distante).

## Audit du stockage existant

| Emplacement | Contenu | Risque relevé | Réponse |
|---|---|---|---|
| `data/cadran.db` | Seul exemplaire complet de l'historique | Perte du disque | `cadran backup run` planifié, copie sur un autre support |
| Artefact `etat-temporaire` | Copie de travail de GitHub Actions | Perdu après 30 jours sans exécution. Historique distinct de celui du poste | Indicateur « aucune garantie de conservation » dans chaque résumé |
| `data/backups/` | Sauvegardes, 30 jours | Même disque que la base ; fichiers en clair | Chiffrement, copie hors du poste |
| `source_contracts` | Chaque version des droits appliqués | Aucun : conservée même après l'effacement d'une source | |
| `deletions.jsonl` | Empreintes des effacements demandés | S'il est perdu, un effacement ne peut plus être rejoué | À conserver avec les sauvegardes |
| Données expirées | Aucune aujourd'hui : les licences actuelles ne fixent pas de durée | Une source future peut en imposer une | Étape `retention`, appliquée aussi aux sauvegardes et au transfert |

Deux historiques coexistent, celui du poste et celui de GitHub. Ils ne sont pas fusionnés : une même montre serait comptée
deux fois. La base distante supprime ce doublon, puisque le poste et GitHub écrivent alors au même endroit. Un verrou
(`run_locks`) empêche deux exécutions simultanées.

## Serveur local

### Avec Docker

```bash
# Dans .env : CADRAN_PG_PASSWORD=<mot de passe choisi>
docker compose up --detach --wait
uv sync --extra postgres
# Dans .env : CADRAN_DATABASE_URL=postgresql+psycopg://cadran:<mot de passe>@127.0.0.1:5432/cadran
uv run cadran db upgrade
uv run cadran db check
```

Le service n'écoute que sur `127.0.0.1` et refuse de démarrer sans mot de passe. `docker compose down` garde les
données ; `docker compose down --volumes` les efface.

### Sans Docker

1. Installer PostgreSQL 16 ou 17 depuis <https://www.postgresql.org/download/>, avec les outils clients.
2. Créer un rôle et une base :

   ```bash
   createuser --host 127.0.0.1 --username postgres --pwprompt cadran
   createdb --host 127.0.0.1 --username postgres --owner cadran cadran
   ```

3. Renseigner `CADRAN_DATABASE_URL`, puis `CADRAN_PG_BIN_DIR` si `pg_dump` n'est pas dans le PATH.
4. `uv sync --extra postgres`, `uv run cadran db upgrade`, `uv run cadran db check`.

Les vérifications de la Phase 03 ont été faites ainsi, sur PostgreSQL 16.2 et sans Docker.

## Variables

| Variable | Rôle |
|---|---|
| `CADRAN_DATABASE_URL` | Adresse de la base. Vide : SQLite. **Secret** |
| `CADRAN_PG_PASSWORD`, `CADRAN_PG_PORT` | Service Docker local seulement |
| `CADRAN_PG_BIN_DIR` | Dossier de `pg_dump` et `pg_restore` |
| `CADRAN_BACKUPS_DIR` | Dossier des sauvegardes, par exemple un disque externe |
| `CADRAN_BACKUP_PASSPHRASE` | Chiffre les sauvegardes. **Secret** |
| `CADRAN_RUN_LOCK_MINUTES` | Durée après laquelle le verrou d'une exécution tuée est repris |

Vers un serveur distant, une connexion non chiffrée est impossible : sans consigne, ou avec `disable`, `allow` ou
`prefer`, l'adresse est ramenée à `sslmode=require`. Pour vérifier aussi l'identité du serveur, écrire
`?sslmode=verify-full&sslrootcert=system`.

## Hébergements étudiés

Offres gratuites, lues sur les pages officielles le 28 décembre 2026. **Elles peuvent changer ou disparaître** : les relire
avant d'ouvrir un compte.

| Critère | Neon | Supabase | Aiven |
|---|---|---|---|
| Espace | 1 Go par projet | 500 Mo | 1 Go |
| Calcul | 100 CU-heures par mois | Processeur partagé | 1 Go de mémoire |
| Transfert sortant | 5 Go par mois | 5 Go | Non relevé |
| Connexions | Regroupement de connexions inclus | Adresse directe en IPv6 seulement ; « session pooler » en IPv4 | 20 au plus, sans regroupement |
| Mise en veille | Après 5 minutes ; réveil automatique | Projet **suspendu** après environ 7 jours de faible activité ; reprise manuelle, possible pendant un an | Service éteint en cas d'inactivité |
| Sauvegardes incluses | Retour arrière de 6 heures, un instantané manuel | Aucune automatique | Une copie de secours |
| Choix de la région | Oui, dont Francfort et Londres | Non relevé | Non |
| Liste d'adresses autorisées | Non | Non relevé | Non relevé |
| Garantie de service | Aucune | Aucune | Aucune |
| Premier palier payant | 0,106 $ par CU-heure et 0,35 $ par Go et par mois, sans minimum | Offre Pro, avec 7 jours de sauvegardes | 5 $ par mois, toujours allumé |
| Dépassement | Écritures refusées au-delà de 1 Go | Non relevé | Non relevé |
| Sources | [offres](https://neon.com/docs/introduction/plans), [régions](https://neon.com/docs/introduction/regions) | [tarifs](https://supabase.com/pricing), [suspension](https://supabase.com/docs/guides/platform/free-project-pausing) | [offre gratuite](https://aiven.io/docs/products/postgresql/concepts/pg-free-tier), [tarifs](https://aiven.io/pricing) |

Écartés :

| Offre | Raison |
|---|---|
| Render | La base gratuite expire 30 jours après sa création |
| Koyeb | 5 heures de calcul par mois |
| CockroachDB | Essai de 30 jours ; compatibilité PostgreSQL partielle |
| Xata | Aucune offre gratuite trouvée |
| Prisma Postgres, Nile | Possibles, sans avantage sur les trois premières pour ce besoin |

### Besoin de CADRAN

| Mesure | Valeur |
|---|---|
| Base après transfert et deux exécutions | 24 Mo, dont 11 Mo pour les annonces |
| Statistiques et contrôles ajoutés chaque jour | Environ 350 lignes, soit près de 45 Ko avant index |
| Observations ajoutées chaque jour | Une par montre relue, sauf fichier inchangé |
| Durée d'une exécution | 1 à 10 secondes de base ; une minute de workflow |
| Connexions simultanées | Une ou deux |

À ce rythme, 500 Mo suffisent pour plusieurs années, tant qu'aucun flux partenaire volumineux ne s'ajoute.

### Recommandation

**Neon, région de Francfort**, dans l'offre gratuite. Une base inactive se réveille seule, ce qui convient à une
exécution par jour, et la consommation prévue est voisine d'une CU-heure par mois sur les 100 offertes. L'absence de
sauvegarde automatique impose de garder `cadran backup run` sur le poste.

Supabase est un second choix : l'exécution quotidienne devrait éviter la suspension, sans que ce soit garanti.

Aucune de ces offres ne promet de disponibilité. Pour un historique qui compte, prévoir l'offre payante ou des sauvegardes
hebdomadaires hors de l'hébergeur.

## Mettre en service une base distante

Ces étapes demandent un compte personnel : elles n'ont pas été exécutées. Version détaillée et comparaison des offres relue
le 29 décembre 2026 : [PHASE_05_DATABASE_DEPLOYMENT.md](PHASE_05_DATABASE_DEPLOYMENT.md).

1. Relire l'offre, créer le compte et un projet dans l'Union européenne.
2. Copier l'adresse de connexion **directe** (Neon) ou « session pooler », port 5432 (Supabase, car les machines de GitHub
   n'ont pas d'IPv6). Éviter le mode « transaction », incompatible avec les requêtes préparées.
3. Placer l'adresse telle quelle dans `.env`, sous un autre nom que `CADRAN_DATABASE_URL`, par exemple `CIBLE`. Une adresse
   « transaction » est refusée avec une explication.
4. Transférer l'historique du poste : [DATABASE_MIGRATION.md](DATABASE_MIGRATION.md).
5. Mettre l'adresse dans `CADRAN_DATABASE_URL`, puis lancer `uv run cadran db check` : la réponse doit indiquer « distante »
   et « connexion chiffrée : oui ».
6. Dans GitHub, Settings, Secrets and variables, Actions : créer le **secret** `CADRAN_DATABASE_URL`. Jamais une variable,
   jamais un fichier du dépôt.
7. Lancer le workflow à la main. Le résumé ne doit plus parler d'état temporaire.

### Moindre privilège

Un rôle propriétaire de la seule base `cadran` suffit : les migrations créent des tables. Ne pas utiliser le rôle
d'administration du serveur. Pour une séparation complète, appliquer les migrations avec un rôle propriétaire et donner à
GitHub un rôle limité à `SELECT`, `INSERT`, `UPDATE` et `DELETE` ; `cadran db upgrade` n'a alors rien à faire dans le
workflow tant que le schéma est à jour.

### Preuve de persistance

La base distante ne sera dite opérationnelle qu'une fois ces quatre points constatés :

- [ ] `cadran db check` : serveur distant, connexion chiffrée, aucune référence orpheline.
- [ ] Deux exécutions GitHub successives : le nombre d'exécutions augmente, celui des annonces ne double pas.
- [ ] Une exécution **planifiée** a écrit dans la base.
- [ ] `cadran reliability` affiche plusieurs jours d'exécution pour un serveur distant.

En local, le même contrôle a donné, pour deux exécutions successives sur PostgreSQL 16.2 : 11, 12 puis 13 exécutions
enregistrées, avec 10 698 annonces et 11 088 observations inchangées.

### Revenir en arrière

Supprimer le secret : le workflow reprend le relais temporaire. Avant cela, `cadran backup run` sur la base distante. Pour
changer de mot de passe, le modifier chez l'hébergeur, puis dans le secret.
