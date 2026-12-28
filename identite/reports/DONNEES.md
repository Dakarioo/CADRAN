# Périmètre du laboratoire

Lecture des trois rapports et du [relevé public du 28 décembre 2026](../../reports/phase_03/README.md). La première phase ne contenait aucun prix, la deuxième portait sur le neuf. Seule la troisième alimente les écrans. Le workflow quotidien ne réécrit pas ces fichiers.

| Export 2.0 | Usage | Précaution |
|---|---|---|
| reference_prices | 219 fiches de 7 marques, 161 tarifées, 169 prix | 58 absences explicites. Les 627 candidates restent hors catalogue. |
| market_overview et brands_summary | Effectifs et quartiles par source et nature | 45 jours pour le neuf, 365 pour les ventes. Les effectifs couvrent un périmètre plus large que le catalogue vérifié. |
| price_comparison | 11 paires validées sur 15 avec deux prix | Les divergences de diamètre ou de GTIN interdisent le calcul. Une seizième référence commune n'a qu'un prix. |
| data_freshness | Dernier jour du relevé par source | Distinct de la date effective du prix. |
| price_history | Contrôle d'insuffisance | Aucun indice, aucune variation à 7 ou 30 jours. |
| pipeline_status et source_coverage | Audit uniquement | Une exécution réussie ne garantit aucun prix. |

Le catalogue vérifié complète les caractéristiques par identifiant stable. Une lecture via index est signalée. Le script local [snapshot.mjs](../prototypes/snapshot.mjs) contrôle la provenance réelle, la version, les droits et les seuils. Il ne consulte aucune base. Les exports décrivent 576 tarifs conseillés, 9 652 prix affichés chez un commerçant, 228 adjudications frais compris, 73 avec frais indéterminés et 4 ventes confirmées. Les 305 transactions proviennent d'une sélection à partir de 250 000 USD. Aucune cote d'occasion courante.

Conserver les [mentions de source](../../reports/phase_03/README.md) et les limites à la lecture. Une donnée sous seuil ou interdite reste vide. Une donnée ancienne devrait porter sa date et un avertissement. L'instantané n'en contient pas. Toute nouvelle édition demande une revue avant intégration.