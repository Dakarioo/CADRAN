# Stratégie de sauvegarde

Quoi copier, où, quand et combien de temps. Commandes et restauration pas à pas :
[BACKUP_RESTORE.md](../operations/BACKUP_RESTORE.md).

## Principe

Une observation passée ne se reconstitue pas : les sources ne republient pas leurs prix d'hier. L'historique est donc la
seule donnée irremplaçable du projet. Le code, le catalogue et les contrats publics sont déjà dans Git.

| Donnée | Copie | Fréquence conseillée | Conservation |
|---|---|---|---|
| Base (SQLite ou PostgreSQL) | `cadran backup run` | Chaque semaine ; chaque jour dès qu'un partenaire fournit des données | 30 jours, ou moins si un contrat l'exige |
| `data/backups/deletions.jsonl` | Avec les sauvegardes | À chaque effacement | Sans limite : il ne contient que des empreintes |
| `data/contracts/partner-*.json` et accords signés | Support privé, chiffré | À chaque changement | Durée de l'accord |
| Phrase secrète des sauvegardes | Gestionnaire de mots de passe | Une fois | Aussi longtemps que les sauvegardes |

## Une seule commande à planifier

`uv run cadran backup run` enchaîne :

1. copie cohérente de la base, même pendant une écriture ;
2. manifeste : empreinte, nombre de lignes par table, date d'expiration ;
3. chiffrement, si `CADRAN_BACKUP_PASSPHRASE` est défini ;
4. relecture et contrôle du fichier écrit ;
5. **essai de restauration** dans une base jetable, pour SQLite ;
6. suppression des sauvegardes expirées, seulement si tout ce qui précède a réussi.

Au premier échec, elle s'arrête avec le code 1 et ne supprime rien. Pour PostgreSQL, l'essai demande une base vide : le
faire à la main une fois par mois.

### Windows

Planificateur de tâches, une fois par semaine. À adapter au dossier du projet et à lancer dans PowerShell :

```powershell
$action = New-ScheduledTaskAction -Execute "uv" -Argument "run --no-sync cadran backup run" `
  -WorkingDirectory "C:\chemin\vers\CADRAN"
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 19:00
Register-ScheduledTask -TaskName "CADRAN sauvegarde" -Action $action -Trigger $trigger `
  -Settings (New-ScheduledTaskSettingsSet -StartWhenAvailable)
```

### Linux et macOS

```text
0 19 * * 0  cd /chemin/vers/CADRAN && uv run --no-sync cadran backup run >> reports/runs/backup.log 2>&1
```

**Aucune tâche n'a été créée** sur le poste : c'est à l'auteur du projet d'en décider.

## Chiffrement

AES-256-GCM, avec une clé dérivée de la phrase secrète par scrypt. Un fichier altéré ou une phrase erronée sont refusés
avant toute écriture.

```bash
uv sync --extra encryption
# Dans .env : CADRAN_BACKUP_PASSPHRASE=<au moins 16 caractères>
```

La phrase n'est écrite nulle part ailleurs. **Perdue, elle rend les sauvegardes illisibles.** Le manifeste reste en clair :
il contient des nombres de lignes et des noms de sources, aucun prix.

## Où garder les copies

| Emplacement | Autorisé | Condition |
|---|---|---|
| Même disque que la base | Oui, insuffisant seul | Ne protège pas d'une panne |
| Disque externe ou espace privé | **Conseillé** | Chiffrement ; `CADRAN_BACKUP_COPY_DIR` y dépose une seconde copie, relue après écriture : [PHASE_05_BACKUP_PLAN.md](PHASE_05_BACKUP_PLAN.md) |
| Autre serveur PostgreSQL | Oui | Base vide, connexion chiffrée |
| Artefact GitHub de ce dépôt public | **Non** pour une base privée | Téléchargeable par tout utilisateur connecté, même chiffrée |
| Dépôt Git | **Jamais** | `data/backups/` est ignoré par Git |

L'artefact `etat-temporaire` n'est pas une sauvegarde. C'est un relais de travail, déposé seulement si la licence de
chaque source présente autorise la redistribution. Dès qu'un partenaire privé entre dans la base, il n'est plus déposé.

## Rotation

- Durée : 30 jours (`CADRAN_BACKUP_RETENTION_DAYS`), réduite à la plus courte durée autorisée par une source présente.
- Une sauvegarde expirée ne peut plus être restaurée.
- Une copie contenant des données effacées depuis est supprimée dès qu'une copie plus récente existe.
- Avec une copie par semaine, quatre ou cinq versions sont disponibles à tout moment.

Un fournisseur qui demande l'effacement de ses données doit aussi disparaître des copies : `cadran purge-source`, puis
`cadran backup run`. Les copies déplacées à la main sur un autre support sont à supprimer à la main.

## En cas de perte

| Situation | Action | Perte maximale |
|---|---|---|
| Base illisible | Restaurer la dernière copie, relancer `cadran run` | Observations depuis la copie |
| Disque perdu | Même chose, depuis la copie externe | Une semaine au rythme conseillé |
| Hébergeur distant fermé | Restaurer dans une autre base PostgreSQL | Observations depuis la copie |
| Erreur de manipulation | Restaurer à côté, comparer, puis basculer | Aucune si la copie est antérieure |

Les taux de change se rechargent seuls et MyWatchPrices publie des éditions anciennes (`cadran backfill`). Les relevés de
Galerie des Montres ne se rattrapent pas.

## Essais du 28 décembre 2026

| Essai | Résultat |
|---|---|
| SQLite réelle, chiffrée, restauration d'essai | 42 238 lignes relues |
| PostgreSQL 16.2 réelle, `pg_dump` chiffré | 1,2 Mo ; 42 567 lignes restaurées dans une base vide |
| Mauvaise phrase secrète | Refusée, code 1 |
| Restauration dans une base occupée | Refusée, code 1 |
| Fichier altéré, manifeste absent, sauvegarde expirée | Refusés (tests automatiques) |
| Rotation après une sauvegarde en échec | Aucune suppression (test automatique) |

Aucun essai n'a été fait depuis un serveur distant.
