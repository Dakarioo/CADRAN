# Catalogue horloger

| Fichier | Contenu | Nature |
|---|---|---|
| `watches.json` | 565 références de douze marques | **Vérifiées** une par une sur la page du fabricant |
| `candidates.json` | 546 références de six marques | **Candidates**, extraites de fichiers ouverts, non validées |
| `enrichment/wikidata.json` | Marques et lignes de modèles | Enrichissement automatique (CC0), jamais utilisé pour valider une référence |

Règles de `watches.json` :

- une caractéristique qui n'a pas été lue reste `null` ;
- `as_published` conserve l'écriture de la source (« Oystersteel », « m126610ln-0001 ») à côté de la valeur normalisée ;
- `watch_id` se compose de la marque et de la référence normalisée, et ne change jamais ;
- `verification_method` indique si la page du fabricant a été lue directement (`official_page`) ou à travers les
  extraits d'un moteur de recherche (`search_index`), car certains fabricants refusent les clients automatisés.

Règles de `candidates.json` :

- le fichier est produit par `uv run cadran catalog --write-candidates` et ne se modifie pas à la main ;
- une candidate n'identifie aucune annonce ;
- `confidence` est la somme de raisons nommées, de 0,05 à 0,95. Ce n'est pas une probabilité ;
- les attributions des sources figurent dans le fichier.

Audit, méthode de vérification et passage d'un niveau à l'autre :
[PHASE_05_CATALOG_EXPANSION.md](../../docs/catalog/PHASE_05_CATALOG_EXPANSION.md).

`uv run cadran catalog` valide le fichier et mesure sa complétude. Les noms de marques et de modèles appartiennent à
leurs propriétaires ; ils servent ici à identifier des produits.
