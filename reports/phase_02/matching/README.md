# Mesure de l'appariement

Résultats de `cadran evaluate --product-sheets <source> --json <fichier>` sur les titres réels relevés le 28 décembre
2026. Ce sont des fiches produit, pas des annonces de place de marché. Méthode et limites :
[PRICE_STATISTICS.md](../../../docs/methodology/PRICE_STATISTICS.md#évaluation-de-lappariement).

| Fichier | Titres | Source |
|---|---|---|
| `mywatchprices.json` | 740 | MyWatchPrices (CC BY 4.0) |
| `galerie_des_montres.json` | 9 653 | Galerie des Montres (Licence Ouverte 2.0) |

| Clé | Sens |
|---|---|
| `pilot_catalog` | Titres confrontés aux 53 références de CADRAN |
| `half_of_the_file` | Titres confrontés à un catalogue fait de la moitié du fichier, tirée au hasard (graine fixe) |
| `overall`, `by_brand` | Effectifs, précision, rappel, F1, faux positifs, ambiguïté |
| `kind_confusion` | Nature attendue, nature trouvée, nombre de titres |
| `match_confusion` | Présence au catalogue, réponse du programme, nombre de titres |

`by_category` est vide : ces sources ne donnent pas de catégorie d'annonce. Une mesure vaut `null` quand son dénominateur
est nul.
