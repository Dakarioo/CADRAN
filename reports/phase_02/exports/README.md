# Instantané des exports publics

Copie de `data/exports/public/` au 28 décembre 2026, conservée comme preuve de la Phase 02. **Elle n'est pas mise à
jour.** Pour des données récentes : `uv run cadran run`, puis `uv run cadran export`.

| Fichier | Contenu |
|---|---|
| `market_overview.json` | Une ligne par source et nature de prix |
| `brands_summary.json`, `.csv` | Statistiques par marque et par modèle |
| `reference_prices.json`, `.csv` | 53 références du catalogue, dont 7 avec un prix |
| `data_freshness.json` | Couverture et ancienneté des données |
| `pipeline_status.json` | État de chaque source |

Prix de montres neuves : prix public conseillé (`retail_list`) ou prix affiché par un commerçant (`retail_offer`).
Aucun n'est un prix de vente conclue ni une cote d'occasion.

- Source : MyWatchPrices, https://mywatchprices.com/presse/ (CC BY 4.0)
- Source : Galerie des Montres, galerie-des-montres.fr (Licence Ouverte 2.0)
- Source : Banque centrale européenne

Les statistiques sont calculées par CADRAN : elles modifient et résument les données d'origine.
