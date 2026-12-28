# Flux partenaires

Déposer ici les exports fournis par un partenaire. Tout le contenu de ce dossier, sauf ce fichier, est ignoré par Git.

Un flux est un couple de fichiers :

- `<nom>.csv` ou `<nom>.json` : les annonces ;
- `<nom>.manifest.json` : les droits accordés.

Sans manifeste valide, ou si le stockage et l'analyse de prix ne sont pas autorisés, le flux est refusé.

```json
{
  "provider": "nom-du-partenaire",
  "license": "Accord écrit du 12/01/2027",
  "granted_by": "Nom et fonction du signataire",
  "granted_on": "2027-01-12",
  "storage_allowed": true,
  "price_modeling_allowed": true,
  "redistribution_allowed": false
}
```

Colonnes reconnues : `external_id` et `title` (obligatoires), `url`, `price_text`, `currency_text`, `price_type`
(`asking` ou `current_bid`), `condition_text`, `country`, `brand_hint`, `reference_hint`, `listed_at` (date ISO 8601
avec fuseau). Les autres colonnes sont ignorées et ne sont pas stockées.
