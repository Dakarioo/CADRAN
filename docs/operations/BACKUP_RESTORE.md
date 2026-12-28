# Sauvegarde et restauration

## Commandes

```bash
uv run cadran backup create                               # copie, contrôle, manifeste
uv run cadran backup verify data/backups/<fichier>        # empreinte, structure, nombre de lignes
uv run cadran backup restore data/backups/<fichier> --to '$CIBLE'
uv run cadran backup prune                                # supprime les sauvegardes expirées
```

| Moteur | Méthode | Prérequis |
|---|---|---|
| SQLite | Copie en ligne, cohérente même pendant une écriture | Aucun |
| PostgreSQL | `pg_dump` au format « custom », sur un instantané unique | `pg_dump` et `pg_restore` au moins aussi récents que le serveur ; sinon `CADRAN_PG_BIN_DIR` |

Une sauvegarde se compose de `cadran-<date UTC>.sqlite` ou `.dump` et de son manifeste : moteur, révision du schéma,
taille, empreinte SHA-256, nombre de lignes par table, annonces par source, date d'expiration.

## Quand sauvegarder

| Moment | Raison |
|---|---|
| Avant une mise à jour du code ou un `db downgrade` | Toute commande qui ouvre la base peut la migrer |
| Chaque semaine, si la base sert d'historique | Les observations passées ne se reconstituent pas |
| Après `forget` ou `purge-source` | La nouvelle copie permet de supprimer les anciennes |

Aucune sauvegarde n'est planifiée automatiquement en local. Sous Windows, le Planificateur de tâches peut lancer
`uv run cadran backup create` puis `uv run cadran backup prune`.

## Restaurer

1. Contrôler le fichier : `uv run cadran backup verify <fichier>`.
2. Restaurer **dans une base neuve**. Une base qui contient déjà un schéma est refusée, ce qui protège la base en service.

   ```bash
   uv run cadran backup restore data/backups/<fichier> --to sqlite:///data/restauration.db
   ```

3. Contrôler le résultat en pointant `CADRAN_DATABASE_URL` sur la nouvelle base : `uv run cadran status`.
4. Remplacer l'ancienne base, ou garder la nouvelle adresse dans `.env`.

Pour PostgreSQL, créer d'abord une base vide, puis passer son adresse par une variable afin que le mot de passe n'entre
pas dans l'historique du terminal :

```bash
export CIBLE='postgresql+psycopg://utilisateur:motdepasse@hote/base_neuve'
uv run cadran backup restore data/backups/<fichier> --to '$CIBLE'
```

La restauration contrôle l'empreinte, met le schéma à niveau, compare le nombre de lignes au manifeste, puis applique les
suppressions décidées depuis la sauvegarde.

## Conservation et effacement

Une sauvegarde n'est pas un moyen de garder ce qu'un fournisseur demande d'effacer.

| Règle | Mise en œuvre |
|---|---|
| Durée | 30 jours (`CADRAN_BACKUP_RETENTION_DAYS`), **ou la plus courte durée** autorisée par une source présente |
| Sauvegarde expirée | Restauration refusée ; fichier supprimé par `prune` |
| Annonce ou source effacée | Inscrite dans `deletions.jsonl`, sous forme d'empreinte |
| Restauration d'une copie antérieure à l'effacement | L'effacement est rejoué |
| Copie contenant encore des données effacées | Supprimée par `prune` dès qu'une copie plus récente existe |
| Journal illisible | Restauration refusée |

Avec eBay, dont la durée serait d'un jour, une sauvegarde expirerait le lendemain. Garder `deletions.jsonl` avec les
sauvegardes : sans lui, un effacement ne peut pas être rejoué.

## Protection

- `data/backups/` est ignoré par Git. Une sauvegarde contient toute la base : la traiter comme la base elle-même.
- Les fichiers ne sont **pas chiffrés**. Pour une copie hors du poste, utiliser un support chiffré.
- L'adresse de connexion et le mot de passe n'apparaissent ni dans le manifeste, ni dans les messages d'erreur, ni sur la
  ligne de commande de `pg_dump`.
- Une copie sur le même disque ne protège pas d'une panne du disque.

## Vérifié le 28 décembre 2026

| Essai | Résultat |
|---|---|
| Base réelle SQLite, avant et après migration | Copies créées et contrôlées |
| Base réelle PostgreSQL 16, sauvegarde puis restauration dans une base vide | 33 918 lignes restaurées, 1 Mo |
| Fichier altéré, manifeste absent, base cible occupée, sauvegarde expirée | Refusés (tests automatiques) |
| Suppression rejouée après restauration | Conforme (tests automatiques, SQLite et PostgreSQL) |
