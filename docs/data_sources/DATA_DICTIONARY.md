# Dictionnaire des données

Définitions des champs stockés. Structure, clés et contraintes : [DATA_MODEL.md](../architecture/DATA_MODEL.md).
Tous les horodatages sont en UTC.

## Catalogue (`watches`)

| Champ | Type | Définition |
|---|---|---|
| `watch_id` | texte | Identifiant stable, par exemple `omega-31030425001001` |
| `brand`, `collection`, `model` | texte | Marque, famille et modèle |
| `reference_number` | texte | Référence commerciale, sans préfixe de site ni numéro de configuration |
| `reference_key` | texte | Forme de comparaison : majuscules, sans séparateur |
| `display_name` | texte | Nom affiché |
| `movement_type` | liste | `automatic`, `manual`, `quartz`, `solar` ; nul si non lu |
| `case_material` | liste | `steel`, `titanium`, `titanium_steel`, `steel_white_gold`, `steel_ceramic` ; nul si non lu |
| `case_diameter_mm` | décimal | Diamètre ou largeur publiée, en millimètres |
| `water_resistance_m` | entier | Étanchéité annoncée, en mètres |
| `release_year`, `discontinued_year` | entier | Nul sauf preuve officielle ; aucune année d'arrêt n'est renseignée |
| `source_url`, `source_verified_at` | texte, date | Page du fabricant et date de vérification |
| `verification_method` | liste | `official_page` ou `search_index` |

`data/catalog/watches.json` contient en plus `as_published` (écriture d'origine) et `notes`.

## Annonces (`listings`)

| Champ | Type | Définition |
|---|---|---|
| `external_id` | texte | Identifiant donné par la source ; préfixé par le fournisseur pour un flux partenaire |
| `raw_title` | texte | Titre d'origine, jamais modifié |
| `url`, `country`, `listed_at` | texte, texte, date | Valeurs de la source, si présentes |
| `first_seen_at`, `last_seen_at` | date | Première et dernière observation par CADRAN |
| `fingerprint` | texte | Empreinte du titre, du prix, de la devise et du pays, pour repérer les doublons |
| `item_kind` | liste | Nature de l'objet, voir ci-dessous |
| `item_kind_rule` | texte | Règle qui a décidé |
| `watch_id` | texte | Référence du catalogue ; rempli pour `matched` et `probable` seulement |
| `match_status`, `match_method`, `match_reason` | liste, liste, texte | Résultat du rapprochement et justification |
| `match_confidence` | décimal | Rang de confiance de 0 à 1. Ce n'est pas une probabilité |
| `match_candidates` | liste | Références possibles ou simplement mentionnées |

| `item_kind` | Sens |
|---|---|
| `watch` | Montre complète |
| `strap`, `case`, `box`, `part` | Bracelet, boîtier, boîte vide, pièce détachée |
| `repair` | Montre à réparer ou prestation de réparation |
| `other` | Notice, publicité, outil, remontoir |
| `ambiguous` | Indices insuffisants, contradictoires, ou montre modifiée |

| `match_status` | Sens |
|---|---|
| `matched` | Référence lue dans l'annonce, marque cohérente |
| `probable` | Marque et modèle reconnus, référence absente |
| `ambiguous` | Plusieurs candidats, référence incomplète ou contradiction |
| `unmatched` | Rien de reconnu, ou référence absente du catalogue |
| `excluded` | L'objet n'est pas une montre complète |

## Observations (`listing_observations`)

| Champ | Type | Définition |
|---|---|---|
| `observed_on`, `observed_at` | date | Jour et instant de l'observation |
| `raw_price`, `raw_currency`, `raw_condition` | texte | Valeurs d'origine |
| `price_type` | liste | `asking` (prix demandé) ou `current_bid` (enchère en cours). **Jamais un prix de vente** |
| `price_status` | liste | `ok`, `missing`, `unreadable`, `not_positive`, `ambiguous_currency`, `unknown_currency` |
| `price_amount`, `price_currency` | décimal, texte | Montant et devise d'origine après lecture |
| `price_eur` | décimal | Montant converti ; nul si la conversion n'est pas fiable |
| `conversion_status` | liste | `identity`, `converted`, `missing_rate`, `stale_rate`, `unknown_currency`, `no_price` |
| `fx_rate`, `fx_rate_date` | décimal, date | Taux utilisé (unités de devise pour un euro) et date de publication |

## Annonce exploitable

Une annonce est dite exploitable si l'objet est une montre complète, si le rapprochement est `matched`, si le prix est
un prix demandé et si un montant en euros a pu être établi.

## Taux de change (`exchange_rates`)

| Champ | Type | Définition |
|---|---|---|
| `currency` | texte | Code ISO 4217 |
| `rate_date` | date | Date de publication par la BCE |
| `rate` | décimal | Unités de devise pour un euro |
| `retrieved_at` | date | Date de récupération |

## Contrôles qualité (`quality_issues`)

| Contrôle | Gravité | Déclenchement |
|---|---|---|
| `record_rejected` | erreur | Enregistrement non conforme : identifiant ou titre absent, type invalide |
| `price_not_positive` | erreur | Prix nul ou négatif |
| `currency_unknown` | erreur | Devise absente ou hors de la liste de la BCE |
| `date_in_future` | erreur | Mise en ligne postérieure à l'observation de plus d'une heure |
| `price_missing`, `price_unreadable` | alerte | Prix absent ou illisible |
| `currency_ambiguous` | alerte | « $ », « ¥ » ou « kr » sans précision |
| `fx_rate_missing`, `fx_rate_stale` | alerte | Taux absent, ou plus vieux que la limite (5 jours par défaut) |
| `reference_inconsistent` | alerte | Marque et référence contradictoires, ou plusieurs références |
| `price_jump` | alerte | Variation supérieure à 40 % depuis la dernière observation |
| `possible_duplicate` | alerte | Même titre, même prix, même pays sous des identifiants différents |
| `too_many_unmatched` | alerte | Plus de 50 % des montres sans référence fiable |
| `no_record`, `collection_truncated` | alerte | Source vide, ou collecte arrêtée avant la fin |
| `price_format_assumed` | information | « 1.234 » lu comme 1234 |
