# Transfert vers PostgreSQL

- Résultat : complet et vérifié
- Source : cadran.db, révision 0003, SHA-256 760adcefbfb4c5f4c82a495bfe682dc846140b3a35652c5f7c567de34be302e0
- Sauvegarde de la source : cadran-20261228T183505Z.sqlite
- Destination : postgresql, révision 0003
- Annonces écartées faute de droits : 0 (aucune source)
- Suppressions rejouées : 0, observations expirées : 0
- Références orphelines dans la destination : 0
- Totaux de prix : identiques

| Table | Source | Destination | Insérées | Modifiées | Supprimées | Contenu |
|---|---|---|---|---|---|---|
| pipeline_runs | 11 | 11 | 11 | 0 | 0 | identique |
| providers | 8 | 8 | 8 | 0 | 0 | identique |
| publications | 3 | 3 | 3 | 0 | 0 | identique |
| watches | 219 | 219 | 219 | 0 | 0 | identique |
| sources | 9 | 9 | 9 | 0 | 0 | identique |
| exchange_rates | 8117 | 8117 | 8117 | 0 | 0 | identique |
| listings | 10698 | 10698 | 10698 | 0 | 0 | identique |
| price_statistics | 188 | 188 | 188 | 0 | 0 | identique |
| source_contracts | 15 | 15 | 15 | 0 | 0 | identique |
| listing_events | 11003 | 11003 | 11003 | 0 | 0 | identique |
| listing_observations | 11088 | 11088 | 11088 | 0 | 0 | identique |
| quality_issues | 878 | 878 | 878 | 0 | 0 | identique |

| Source | Nature de prix | Observations | Somme de contrôle, toutes devises | Somme en euros |
|---|---|---|---|---|
| galerie_des_montres | retail_offer | 9653 | 1335509.40 | 1335509.40 |
| mostexpensivewatches | auction_result | 73 | 62546200.00 | 64800075.39 |
| mostexpensivewatches | hammer_with_fees | 228 | 727462700.00 | 296923508.06 |
| mostexpensivewatches | sold | 4 | 37300000.00 | 43480795.01 |
| mywatchprices | retail_list | 1130 | 266697.10 | 266697.10 |
