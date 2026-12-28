# Flux partenaires

Déposer ici les exports fournis par un partenaire. Tout le contenu de ce dossier, sauf ce fichier, est ignoré par Git.

Chaque partenaire est une source à part entière, nommée `partner-<nom>` :

| Fichier | Rôle |
|---|---|
| `data/contracts/partner-<nom>.json` | Droits accordés, avec leur preuve. Ignoré par Git |
| `data/inbox/partner-<nom>.csv`, `.json` ou `.xml` | Annonces. Un seul format à la fois |
| `data/inbox/partner-<nom>.feed.json` | Facultatif : description du fichier du partenaire |

Sans contrat accordé, le fichier n'est même pas ouvert. Exemple complet, pour un fournisseur fictif :
[docs/partnerships/example](../../docs/partnerships/example/README.md). Dans le contrat, indiquer la preuve
`"method": "written_agreement"` et ne passer à `granted` que les usages écrits dans l'accord. Sens des champs :
[DATA_LICENSE_POLICY.md](../../docs/data_sources/DATA_LICENSE_POLICY.md).

Colonnes reconnues : `external_id` et `title` (obligatoires), `url`, `price_text`, `currency_text`, `price_type`,
`price_dated_on`, `condition_text`, `country`, `category_text`, `brand_hint`, `reference_hint`, `collection_hint`,
`listed_at` (date ISO 8601 avec fuseau), `status_hint` (`active`, `removed` ou `sold`). Les autres colonnes sont ignorées et
ne sont pas stockées. Une colonne reconnue mais absente de `allowed_fields` est effacée.

S'ajoutent `production_year`, `has_box` et `has_papers`.

## Description du fichier

Sans description, le fichier doit employer les noms ci-dessus. Avec elle, le partenaire garde les siens :

| Clé | Rôle |
|---|---|
| `format`, `encoding`, `delimiter` | `csv`, `json` ou `xml` ; encodage ; séparateur |
| `records` | Chemin des enregistrements, par exemple `stock/montre` |
| `fields` | Champ CADRAN, puis colonne ou chemin ; `@id` lit un attribut XML |
| `constants` | Valeur commune à toutes les lignes, comme la devise. Avec une description, `price_type` se déclare ici : un fichier par nature de prix |
| `conditions` | Échelle d'état du partenaire : `new`, `unworn`, `very_good`, `good`, `fair`, `for_parts` |
| `true_values`, `false_values` | Mots signifiant oui et non |
| `max_age_days` | Âge au-delà duquel le fichier est refusé, 7 jours par défaut |

Un fichier XML qui déclare un type de document est refusé, comme tout fichier de plus de 200 Mo.

## Contenu attendu

L'export doit contenir **toutes** les annonces en ligne du vendeur : une annonce absente d'un export complet est notée
comme disparue, jamais comme vendue.
