# Transférer l'historique de SQLite vers PostgreSQL

```bash
uv sync --extra postgres
# CIBLE=postgresql+psycopg://utilisateur:motdepasse@hote/base, dans l'environnement
uv run cadran db transfer --to '$CIBLE'
```

Les apostrophes laissent CADRAN lire la variable : le mot de passe n'entre ni dans l'historique du terminal, ni dans la
liste des processus.

## Déroulement

```mermaid
flowchart LR
    S[(cadran.db<br/>jamais modifiée)] --> B[sauvegarde vérifiée<br/>et conservée]
    B --> W[copie de travail<br/>schéma à jour]
    W --> D[droits et durées<br/>vérifiés]
    D --> T[(PostgreSQL<br/>par lots de 1 000)]
    T --> C[comparaison ligne à ligne<br/>et rapport]
```

1. Empreinte SHA-256 du fichier source, sauvegarde, contrôle de la sauvegarde.
2. Restauration dans une copie de travail. Les effacements demandés depuis sont rejoués, les observations expirées et les
   sources sans droit de stockage sont retirées. **Le fichier d'origine n'est jamais ouvert en écriture ni supprimé.**
3. Contrôle de la destination : même origine de données, aucune exécution qui lui soit propre, aucun texte trop long.
4. Copie, des tables parentes vers les tables filles, un lot par transaction.
5. Comparaison : nombre de lignes, empreinte du contenu de chaque table, sommes des prix, références orphelines.
6. Rapport dans `reports/runs/transfer-<date>.md` et `.json`, sans adresse de connexion.

Le code de sortie vaut 0 seulement si toutes les tables sont identiques.

## Garanties

| Propriété | Mise en œuvre | Test |
|---|---|---|
| La source reste intacte | Travail sur une copie, empreinte avant et après | Oui |
| Relance sans effet | Une ligne identique n'est pas réécrite | Oui |
| Reprise après interruption | Chaque lot est validé ; relancer termine le travail | Oui |
| Mise à jour | Une source plus récente complète une destination déjà transférée | Oui |
| Pas d'écrasement | Refus si la destination contient des exécutions absentes de la source | Oui |
| Droits et durées respectés | Même contrôle qu'à la collecte | Oui |
| Pas de mélange | Données réelles et synthétiques refusées dans une même base | Oui |
| Pas d'écriture concurrente | Verrou sur la destination ; refus si la source est en cours d'exécution | Oui |

## Types convertis

| Donnée | SQLite | PostgreSQL |
|---|---|---|
| Montants, taux | Flottants, arrondis à l'échelle déclarée | `NUMERIC(14,2)`, `NUMERIC(18,6)` |
| Dates et heures | Texte, UTC | `TIMESTAMPTZ` |
| Listes et contrats | JSON en texte | `JSON` |
| Identifiants | `INTEGER` | Séquences, repositionnées après la copie |
| Longueur des textes | Non contrôlée | Contrôlée : vérification préalable |

L'empreinte de chaque table est calculée sur les valeurs relues des deux côtés après conversion. Une décimale perdue la
changerait.

## Résultat sur les données réelles

Le 28 décembre 2026, de la base du poste vers PostgreSQL 16.2 en local :

| Mesure | Premier transfert | Relance |
|---|---|---|
| Lignes comparées | 42 237 | 42 237 |
| Insérées | 42 237 | 0 |
| Modifiées, supprimées | 0 | 0 |
| Tables identiques | 12 sur 12 | 12 sur 12 |
| Références orphelines | 0 | 0 |
| Sommes de prix | Identiques | Identiques |
| Durée | 7 s | 5 s |

Rapports : [premier transfert](../../reports/phase_03/evidence/transfer_first.md),
[relance](../../reports/phase_03/evidence/transfer_second.md). Après deux exécutions du pipeline sur la destination, un
troisième transfert a été refusé, comme prévu : il aurait effacé ces exécutions.

**Aucun transfert vers un serveur distant n'a eu lieu.** La durée dépendra alors du réseau.

## Après le transfert

1. Pointer `CADRAN_DATABASE_URL` vers PostgreSQL.
2. `uv run cadran db check`, puis `uv run cadran run`.
3. Garder `data/cadran.db` et sa sauvegarde tant que la nouvelle base n'a pas elle-même été sauvegardée et restaurée.

Dès la première exécution, l'historique vit dans PostgreSQL : ne plus lancer de collecte sur le fichier SQLite, sous peine
de deux historiques différents.

## Dans l'autre sens

Non pris en charge. Entre deux serveurs PostgreSQL, utiliser une sauvegarde : `cadran backup create`, puis
`cadran backup restore <fichier> --to '$CIBLE'` dans une base vide.

## Messages de refus

| Message | Cause | Action |
|---|---|---|
| `the target holds N runs of its own` | La destination a déjà servi | Choisir une base vide, ou garder la destination |
| `the source and the target are the same database` | Adresse identique | Corriger l'adresse |
| `a run is in progress on the source` | Collecte en cours | Attendre la fin |
| `values longer than PostgreSQL accepts` | Texte hors limite | Corriger la source indiquée |
| `the source database does not exist or is empty` | Aucune collecte locale | Démarrer directement sur PostgreSQL |
