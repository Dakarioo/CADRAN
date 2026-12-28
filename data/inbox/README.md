# Flux partenaires

Déposer ici les exports fournis par un partenaire. Tout le contenu de ce dossier, sauf ce fichier, est ignoré par Git.

Chaque partenaire est une source à part entière, nommée `partner-<nom>` :

| Fichier | Rôle |
|---|---|
| `data/contracts/partner-<nom>.json` | Droits accordés, avec leur preuve. Ignoré par Git |
| `data/inbox/partner-<nom>.csv` ou `.json` | Annonces. Un seul des deux formats |

Sans contrat accordé, le fichier n'est même pas ouvert. Le modèle de contrat est
[partner-synthetic.json](../../tests/fixtures/contracts/partner-synthetic.json) ; remplacer la preuve par
`"method": "written_agreement"` et ne passer à `granted` que les usages écrits dans l'accord. Sens des champs :
[DATA_LICENSE_POLICY.md](../../docs/data_sources/DATA_LICENSE_POLICY.md).

Colonnes reconnues : `external_id` et `title` (obligatoires), `url`, `price_text`, `currency_text`, `price_type`,
`price_dated_on`, `condition_text`, `country`, `category_text`, `brand_hint`, `reference_hint`, `collection_hint`,
`listed_at` (date ISO 8601 avec fuseau), `status_hint` (`active`, `removed` ou `sold`). Les autres colonnes sont ignorées et
ne sont pas stockées. Une colonne reconnue mais absente de `allowed_fields` est effacée.

L'export doit contenir **toutes** les annonces en ligne du vendeur : une annonce absente d'un export complet est notée
comme disparue, jamais comme vendue.
