# Exemple de flux partenaire

Fournisseur **fictif** : montres, prix et accord sont inventés. Ces fichiers montrent un format, ils n'autorisent rien et ne
sont jamais lus par le pipeline.

| Fichier | Rôle | Emplacement réel, ignoré par Git |
|---|---|---|
| `contracts/partner-exemple.json` | Droits accordés. Ici `pending` : la source reste fermée | `data/contracts/partner-<nom>.json` |
| `inbox/partner-exemple.feed.json` | Correspondance entre les colonnes du vendeur et celles de CADRAN | `data/inbox/partner-<nom>.feed.json` |
| `inbox/partner-exemple.xml` | Données du vendeur | `data/inbox/partner-<nom>.csv`, `.json` ou `.xml` |

Champs de la description et formats acceptés : [data/inbox/README.md](../../../data/inbox/README.md). Mise en service :

1. Remplir le contrat à partir de l'accord écrit, avec une preuve `written_agreement`.
2. `uv run cadran sources` : la source doit apparaître comme accordée, avec les seuls usages prévus.
3. `uv run cadran run --only listings:partner-<nom>`, puis lire le rapport : lignes reçues, rejetées, références lues.
4. En cas de retrait : `uv run cadran purge-source partner-<nom> --yes`, puis `uv run cadran backup run`.
