# Stockage persistant

Tables et champs : [DATA_MODEL.md](DATA_MODEL.md) et [DATA_DICTIONARY.md](../data_sources/DATA_DICTIONARY.md).
Sauvegardes : [BACKUP_RESTORE.md](../operations/BACKUP_RESTORE.md).

## Où vivent les données

| Emplacement | Usage | Durable ? | État au 28 décembre 2026 |
|---|---|---|---|
| `data/cadran.db` (SQLite) | Par défaut, sur le poste | Oui, tant que le fichier et ses sauvegardes existent | En service, données réelles |
| PostgreSQL local (`compose.yaml`) | Base privée sur le poste | Oui, dans un volume Docker | Testé en intégration continue, non utilisé au quotidien |
| PostgreSQL distant | Base commune au poste et à GitHub Actions | Oui | **Non disponible** : aucun hébergement |
| Artefact `etat-temporaire` (GitHub) | Relais d'une exécution à l'autre | **Non** : 30 jours, remplacé à chaque passage | Voir [DAILY_AUTOMATION.md](../operations/DAILY_AUTOMATION.md) |

Un seul réglage choisit la base : `CADRAN_DATABASE_URL`. Vide, elle désigne SQLite.

## PostgreSQL local

Prérequis : Docker, et `pg_dump` 17 ou plus récent pour les sauvegardes.

```bash
# Dans .env : CADRAN_PG_PASSWORD=<mot de passe choisi>
docker compose up --detach --wait
uv sync --extra postgres
# Dans .env : CADRAN_DATABASE_URL=postgresql+psycopg://cadran:<mot de passe>@127.0.0.1:5432/cadran
uv run cadran db upgrade
uv run cadran run
```

Le service n'écoute que sur `127.0.0.1` et refuse de démarrer sans mot de passe. `docker compose down` garde les
données ; `docker compose down --volumes` les efface. Base distante : [DEPLOYMENT_GUIDE.md](../operations/DEPLOYMENT_GUIDE.md).

SQLite et PostgreSQL ont le même schéma. **Il n'existe pas d'outil de transfert de l'un à l'autre** : une sauvegarde ne se
restaure que dans le même moteur. Pour changer de moteur, relancer la collecte puis `cadran backfill mywatchprices`.

## Migrations

Alembic, dans `src/cadran/storage/migrations/`. Les fichiers sont inclus dans le paquet.

| Révision | Contenu |
|---|---|
| `0001` | Schéma de la Phase 01, à l'identique |
| `0002` | Fournisseurs, contrats versionnés, état et événements des annonces, statistiques, publications ; colonnes d'identité, de catégorie et d'explication |

```bash
uv run cadran db current              # révision de la base
uv run cadran db upgrade              # mise à niveau ; sans effet si elle est à jour
uv run cadran db downgrade 0001 --yes # retour arrière : perd les tables et colonnes ajoutées
```

- Une base créée en Phase 01 ne portait pas de numéro de révision. Elle est reconnue, marquée `0001`, puis mise à niveau.
- Une migration réussit en entier ou ne change rien, sous SQLite comme sous PostgreSQL.
- Sous SQLite, modifier une table la reconstruit. Avec les clés étrangères actives, cette opération effacerait les
  observations en cascade : elles sont suspendues pendant la migration, puis vérifiées avant validation.
- Toute commande qui ouvre la base la met à niveau. **Sauvegarder d'abord** quand elle contient des données à garder.

Vérifié sur copie : base de la Phase 01, base neuve, seconde exécution sans effet, retour arrière, échec provoqué. Un test
compare le schéma obtenu par migration à celui du code.

## Historique

Une annonce a une ligne dans `listings`, et une observation par jour dans `listing_observations`. Relancer la collecte le
même jour met à jour l'observation sans en créer une seconde.

| État | Condition | Événement |
|---|---|---|
| `active` | Présente dans la dernière collecte complète | `first_seen` la première fois, `reappeared` après une absence |
| `missing` | Absente d'une collecte complète | `disappeared` |
| `removed` | La source dit que l'annonce est retirée | `removed` |
| `sold` | La source confirme la vente | `sale_confirmed` |
| `unknown` | Rien ne permet de conclure | Aucun |

**Une disparition ne prouve pas une vente.** L'annonce a pu être retirée, expirer ou changer d'identifiant.

Aucune disparition n'est déduite :

- d'une collecte interrompue, par quota ou pagination ;
- d'une collecte contenant moins de la moitié des annonces attendues (`CADRAN_MIN_BATCH_RATIO`), signalée par
  `collection_shrunk` ;
- d'un enregistrement présent mais illisible.

`price_changed` compare deux prix consécutifs de même nature et de même devise. Une édition ancienne, lue avec
`cadran backfill`, complète le passé sans modifier l'état actuel.

## Conservation

La durée vient du contrat de la source et s'applique aussi à l'historique privé. L'étape `retention`, à chaque
exécution, efface les observations trop anciennes, les événements et les statistiques qui en dépendent, puis les annonces
devenues vides. Aujourd'hui, les licences des deux sources de prix ne fixent aucune limite.

| Demande | Commande | Effet |
|---|---|---|
| Effacer une annonce | `cadran forget <source> <identifiant>` | Annonce, observations, événements ; empreinte au journal des effacements |
| Effacer une source | `cadran purge-source <source> --yes` | Tout ce qu'elle a fourni, statistiques comprises ; l'historique du contrat reste |

## Volume

Après la première collecte réelle : 10 393 annonces, 10 783 observations, 13 Mo sous SQLite, sauvegarde PostgreSQL de
1 Mo. MyWatchPrices ajoute environ 740 observations par jour, Galerie des Montres 9 653 par lecture mensuelle.
