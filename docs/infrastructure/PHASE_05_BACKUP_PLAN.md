# Plan de sauvegarde

Principes et chiffrement : [BACKUP_STRATEGY.md](BACKUP_STRATEGY.md). Commandes et restauration :
[BACKUP_RESTORE.md](../operations/BACKUP_RESTORE.md). Ce document fixe le plan et ce que la Phase 05 y ajoute.

## État réel

| Élément | État au 29 décembre 2026 |
|---|---|
| Sauvegarde, contrôle, chiffrement, essai de restauration | Fonctionnels, essayés sur les données réelles |
| Seconde copie sur un autre disque | **Fonctionnelle** depuis la Phase 05, non configurée |
| Tâche planifiée sur le poste | **Aucune.** À décider par l'auteur du projet |
| Copie hors du poste | **Aucune.** Le poste n'a qu'un disque |

Tant que les deux dernières lignes ne changent pas, une panne de disque ferait perdre l'historique du poste. Il resterait
l'artefact GitHub, 30 jours, et les exports publiés, sans le détail des observations.

## Plan

| | Fréquence | Emplacement | Conservation |
|---|---|---|---|
| Copie principale | Chaque semaine | `data/backups` ou `CADRAN_BACKUPS_DIR` | 30 jours |
| Seconde copie | En même temps | `CADRAN_BACKUP_COPY_DIR` : disque externe ou dossier synchronisé privé | 30 jours |
| Avant une migration ou un transfert | À chaque fois | Copie principale | 30 jours |
| Base distante, une fois ouverte | Chaque semaine, depuis le poste | Les deux | 30 jours |

Dès qu'un partenaire fournit des données, passer à une copie par jour. La durée est réduite d'elle-même à la plus courte
qu'autorise une source présente.

## Une commande

```bash
uv run cadran backup run
```

1. Copie cohérente et manifeste avec empreinte.
2. Chiffrement AES-256-GCM si `CADRAN_BACKUP_PASSPHRASE` est défini.
3. Relecture complète.
4. Essai de restauration dans une base jetable, pour SQLite.
5. **Nouveau.** Seconde copie, relue sur place, avec le journal des effacements.
6. Suppression des copies expirées, aux deux endroits.

Un échec arrête la commande avec le code 1 **avant** toute suppression. Si le disque externe n'est pas branché, elle le dit et
n'écrit pas ailleurs à la place.

## À faire une fois

1. Choisir une phrase d'au moins 16 caractères, la ranger dans un gestionnaire de mots de passe, puis l'écrire dans `.env` :
   `CADRAN_BACKUP_PASSPHRASE=…`. Perdue, elle rend les copies illisibles.
2. Brancher un disque externe et écrire `CADRAN_BACKUP_COPY_DIR=E:/CADRAN` avec un dossier **déjà créé**.
3. `uv sync --extra encryption`, puis `uv run cadran backup run` : la réponse doit contenir « chiffrée » et « Seconde copie
   relue ».
4. Planifier, avec le script de [BACKUP_STRATEGY.md](BACKUP_STRATEGY.md#windows).

Un dossier synchronisé (OneDrive, Drive) convient pour la seconde copie **si elle est chiffrée**.

## Droits des sources

| Source | Copie privée | Copie publique |
|---|---|---|
| MyWatchPrices, Galerie des Montres, MostExpensiveWatches, Timepiece Hunter | Oui | Oui, la licence autorise la redistribution |
| Partenaire | Oui, chiffrée, pendant la durée accordée | **Jamais** |

Une sauvegarde n'entre jamais dans Git : `data/backups/` est ignoré. L'artefact GitHub n'est déposé que si chaque source
présente autorise la redistribution.

## Contrôle périodique

| Fréquence | Contrôle |
|---|---|
| Chaque semaine | Code de sortie 0 de la tâche planifiée |
| Chaque mois | `uv run cadran backup restore <fichier> --to sqlite:///essai.db`, puis `cadran db check` sur cette base |
| À chaque changement de disque ou de phrase | Une restauration depuis la seconde copie |

## Essais de la Phase 05

| Essai | Résultat |
|---|---|
| PostgreSQL 16.2, données réelles, chiffrée, restaurée ailleurs | Contenu identique |
| État GitHub en révision `0003`, restauré puis migré | 42 361 lignes, 0 référence orpheline |
| Seconde copie : disque absent | Refus, rien n'est supprimé (test automatique) |
| Seconde copie : dossier présent | Copie relue, journal joint (test automatique) |
| Seconde copie sur un vrai disque externe | **Non essayé** : aucun n'était branché |
