# Sauvegardes

`cadran backup create` écrit ici la copie de la base et son manifeste. `deletions.jsonl` garde l'empreinte de ce qui a
été effacé, pour qu'une restauration ne le fasse pas revenir. Tout le contenu de ce dossier, sauf ce fichier, est ignoré
par Git. Procédure : [BACKUP_RESTORE.md](../../docs/operations/BACKUP_RESTORE.md).
