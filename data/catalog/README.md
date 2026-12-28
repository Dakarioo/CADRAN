# Catalogue horloger

| Fichier | Contenu | Nature |
|---|---|---|
| `watches.json` | 53 références de cinq marques | Faits relevés un par un auprès du fabricant |
| `enrichment/wikidata.json` | Marques et lignes de modèles | Enrichissement automatique (CC0), jamais utilisé pour valider une référence |

Règles de `watches.json` :

- une caractéristique qui n'a pas été lue reste `null` ;
- `as_published` conserve l'écriture de la source (« Oystersteel », « m126610ln-0001 ») à côté de la valeur normalisée ;
- `watch_id` se compose de la marque et de la référence normalisée, et ne change jamais ;
- `verification_method` indique si la page du fabricant a été lue directement (`official_page`) ou à travers les
  extraits d'un moteur de recherche (`search_index`), car certains fabricants refusent les clients automatisés.

`uv run cadran catalog` valide le fichier et mesure sa complétude. Les noms de marques et de modèles appartiennent à
leurs propriétaires ; ils servent ici à identifier des produits.
