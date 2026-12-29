# Stockage persistant

Tables et champs : [DATA_MODEL.md](DATA_MODEL.md) et [DATA_DICTIONARY.md](../data_sources/DATA_DICTIONARY.md).
Sauvegardes : [BACKUP_STRATEGY.md](../infrastructure/BACKUP_STRATEGY.md).

## Où vivent les données

| Emplacement | Usage | Durable ? | État au 28 décembre 2026 |
|---|---|---|---|
| `data/cadran.db` (SQLite) | Par défaut, sur le poste | Oui, tant que le fichier et ses sauvegardes existent | En service, données réelles |
| PostgreSQL local | Base privée sur le poste, avec ou sans Docker | Oui, tant que la machine et ses sauvegardes existent | Vérifié avec l'historique réel, non utilisé au quotidien |
| PostgreSQL distant | Base commune au poste et à GitHub Actions | Oui | **Non disponible** : aucun hébergement |
| Artefact `etat-temporaire` (GitHub) | Relais d'une exécution à l'autre | **Non** : 30 jours, remplacé à chaque passage | Voir [DAILY_AUTOMATION.md](../operations/DAILY_AUTOMATION.md) |

Un seul réglage choisit la base : `CADRAN_DATABASE_URL`. Vide, elle désigne SQLite.

## PostgreSQL local

Installation avec ou sans Docker, et choix d'un hébergement :
[POSTGRESQL_DEPLOYMENT.md](../infrastructure/POSTGRESQL_DEPLOYMENT.md). SQLite et PostgreSQL ont le même schéma.
`cadran db transfer` déplace l'historique du premier vers le second :
[DATABASE_MIGRATION.md](../infrastructure/DATABASE_MIGRATION.md). Une sauvegarde ne se restaure que dans le même moteur.

`uv run cadran db check` lit l'état d'une base : moteur, révision, chiffrement de la connexion, nombre de lignes, jours
d'observation, références orphelines.

## Migrations

Alembic, dans `src/cadran/storage/migrations/`. Les fichiers sont inclus dans le paquet.

| Révision | Contenu |
|---|---|
| `0001` | Schéma de la Phase 01, à l'identique |
| `0002` | Fournisseurs, contrats versionnés, état et événements des annonces, statistiques, publications ; colonnes d'identité, de catégorie et d'explication |
| `0003` | Déclenchement et verrou des exécutions ; GTIN, diamètre, catégorie, état, année, boîte et papiers ; dispersion |
| `0004` | Médianes calculées par un éditeur (`published_medians`) |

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

## Exécutions simultanées et interrompues

Une exécution prend un verrou dans la base. Une seconde, lancée ailleurs sur la même base, est refusée. Le verrou d'une
exécution tuée est repris après 60 minutes (`CADRAN_RUN_LOCK_MINUTES`). Chaque étape terminée est enregistrée aussitôt :
`cadran run --retry-failed` reprend une exécution interrompue sans refaire ce qui a réussi.

## Conservation

La durée vient du contrat de la source et s'applique aussi à l'historique privé. L'étape `retention`, à chaque
exécution, efface les observations trop anciennes, les événements et les statistiques qui en dépendent, puis les annonces
devenues vides. Aujourd'hui, les licences des deux sources de prix ne fixent aucune limite.

| Demande | Commande | Effet |
|---|---|---|
| Effacer une annonce | `cadran forget <source> <identifiant>` | Annonce, observations, événements ; empreinte au journal des effacements |
| Effacer une source | `cadran purge-source <source> --yes` | Tout ce qu'elle a fourni, statistiques comprises ; l'historique du contrat reste |

## Volume

Au 28 décembre 2026 : 10 698 annonces, 11 088 observations, 14,9 Mo sous SQLite, 24 Mo sous PostgreSQL, sauvegarde
PostgreSQL de 1,2 Mo. MyWatchPrices ajoute environ 740 observations par jour, Galerie des Montres 9 653 par lecture mensuelle.
