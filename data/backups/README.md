# Sauvegardes

`cadran backup run` écrit ici la copie de la base, chiffrée si une phrase secrète est définie, et son manifeste. `deletions.jsonl` garde l'empreinte de ce qui a
été effacé, pour qu'une restauration ne le fasse pas revenir. Tout le contenu de ce dossier, sauf ce fichier, est ignoré
par Git. Stratégie :
[BACKUP_STRATEGY.md](../../docs/infrastructure/BACKUP_STRATEGY.md).
