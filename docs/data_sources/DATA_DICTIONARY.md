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
| `case_material` | liste | `steel`, `titanium`, `titanium_steel`, `steel_white_gold`, `steel_yellow_gold`, `steel_rose_gold`, `steel_platinum`, `steel_ceramic`, `yellow_gold`, `white_gold`, `rose_gold`, `platinum` ; nul si non lu |
| `case_diameter_mm` | décimal | Diamètre ou largeur publiée, en millimètres |
| `water_resistance_m` | entier | Étanchéité annoncée, en mètres |
| `release_year`, `discontinued_year` | entier | Nul sauf preuve officielle ; aucune année d'arrêt n'est renseignée |
| `source_url`, `source_verified_at` | texte, date | Page du fabricant et date de vérification |
| `verification_method` | liste | `official_page` ou `search_index` |

`data/catalog/watches.json` contient en plus `as_published` (écriture d'origine) et `notes`.

## Annonces (`listings`)

| Champ | Type | Définition |
|---|---|---|
| `external_id` | texte | Identifiant donné par la source ; pour une fiche produit, marque et référence |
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
| `match_explanation`, `matcher_version` | liste, texte | Indices retenus, en clair, et version des règles |
| `state`, `state_changed_at` | liste, date | `active`, `missing`, `removed`, `sold`, `unknown`, et date du dernier changement |
| `category_text` | texte | Catégorie donnée par la source |
| `brand`, `collection`, `reference_key`, `reference_display` | texte | Identité retenue ; nulle si elle n'est pas établie |
| `identity_origin` | liste | `catalog` si elle vient du catalogue, `source` si la source est une base de produits |
| `gtin` | texte | Code-barres donné par la source, clé de contrôle vérifiée. Indice seulement : un même code peut couvrir plusieurs références |
| `case_diameter_mm` | décimal | Diamètre donné par la source |
| `category` | liste | Style normalisé, si la source en donne un : `dress`, `casual`, `diver`, `chronograph`, `pilot`, `field`, `sport`, `digital` |
| `condition_grade` | liste | État normalisé (`new`, `unworn`, `very_good`, `good`, `fair`, `for_parts`), selon la correspondance déclarée par le fournisseur ; le texte d'origine reste dans `raw_condition` |
| `production_year` | entier | Année donnée par la source |
| `has_box`, `has_papers` | booléen | Boîte et papiers ; nul si la source ne le dit pas |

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
| `price_type` | liste | Nature du prix : voir [PRICE_STATISTICS.md](../methodology/PRICE_STATISTICS.md) |
| `price_status` | liste | `ok`, `missing`, `unreadable`, `not_positive`, `ambiguous_currency`, `unknown_currency` |
| `price_amount`, `price_currency` | décimal, texte | Montant et devise d'origine après lecture |
| `price_eur` | décimal | Montant converti ; nul si la conversion n'est pas fiable |
| `conversion_status` | liste | `identity`, `converted`, `missing_rate`, `stale_rate`, `unknown_currency`, `no_price` |
| `fx_rate`, `fx_rate_date` | décimal, date | Taux utilisé (unités de devise pour un euro) et date de publication |
| `price_dated_on` | date | Jour de validité du prix selon la source, s'il diffère du jour de lecture |

## Médianes publiées (`published_medians`)

Valeurs calculées par leur éditeur, reprises telles quelles. Ce ne sont pas des observations : elles n'entrent dans aucune
statistique de CADRAN.

| Champ | Type | Définition |
|---|---|---|
| `snapshot_on` | date | Jour de l'édition selon l'éditeur |
| `brand`, `reference_key`, `reference_display`, `model` | texte | Montre concernée, telle que l'éditeur la nomme |
| `area` | texte | Pays des vendeurs, ou `*` pour tous les pays suivis |
| `price_type` | liste | Nature des prix résumés ; `asking` aujourd'hui |
| `listings`, `sellers` | entier | Annonces et marchands ; nuls si l'éditeur ne les donne pas |
| `amount`, `currency` | décimal, texte | Médiane d'origine |
| `amount_eur`, `fx_rate`, `fx_rate_date` | décimal, décimal, date | Conversion au taux de la BCE disponible le jour de l'édition |
| `retrieved_at` | date | Jour de lecture |

## Annonce exploitable

Une annonce est dite exploitable si l'objet est une montre complète, si sa marque et sa référence sont connues, si son
prix n'est ni une enchère en cours ni une mise à prix, et si un montant en euros a pu être établi.

## Événements (`listing_events`)

| `event_type` | Sens |
|---|---|
| `first_seen` | Première observation par CADRAN |
| `price_changed` | Prix différent du précédent, même nature et même devise ; `old_price`, `new_price`, `currency` |
| `disappeared` | Absente d'une collecte complète. **Ne signifie pas vendue** |
| `reappeared` | De nouveau présente |
| `removed` | Retirée, selon la source |
| `sale_confirmed` | Vendue, selon la source |

## Statistiques (`price_statistics`)

| Champ | Type | Définition |
|---|---|---|
| `as_of`, `computed_at`, `method_version` | date, date, texte | Jour décrit, instant du calcul, version de la méthode |
| `price_type` | liste | Une seule nature de prix par ligne |
| `scope_type`, `scope_key` | liste, texte | `all`, `brand`, `model`, `reference`, `category`, `country` ou `condition`, et sa valeur |
| `status` | liste | `ok` ou `insufficient_data` |
| `listings`, `references`, `observations` | entier | Montres comptées une fois, références distinctes, relevés dans la fenêtre |
| `window_days`, `last_observed_on` | entier, date | Fenêtre appliquée, dernier relevé utilisé |
| `min_eur`, `q1_eur`, `median_eur`, `q3_eur`, `max_eur`, `iqr_eur` | décimal | Valeurs en euros ; nulles sous le seuil |
| `dispersion` | décimal | Écart interquartile divisé par la médiane |
| `change_7d`, `change_30d` | décimal | Médiane des variations, 0,05 pour +5 % ; nulle si le recul manque |
| `change_7d_listings`, `change_30d_listings` | entier | Montres comparées aux deux dates |

## Fournisseurs, contrats et publications

| Table | Contenu |
|---|---|
| `providers` | Nom, pays et site de chaque fournisseur |
| `source_contracts` | Chaque version appliquée d'un contrat : termes complets, empreinte, dates d'effet |
| `publications` | Chaque jeu d'exports : date, date des données, empreinte des fichiers |

## Exécutions (`pipeline_runs`)

| Champ | Type | Définition |
|---|---|---|
| `run_uid`, `started_at`, `finished_at` | texte, date, date | Identité et durée |
| `trigger` | liste | `schedule`, `workflow_dispatch`, `local` ; `unknown` avant la Phase 03 |
| `status` | liste | `running`, `success`, `partial`, `failed`, `aborted` |
| `data_origin` | liste | `real` ou `synthetic` : une base ne contient qu'une origine |
| `steps`, `metrics` | JSON | Résultat de chaque étape, volumes, couverture |

## Taux de change (`exchange_rates`)

| Champ | Type | Définition |
|---|---|---|
| `currency` | texte | Code ISO 4217 |
| `rate_date` | date | Date de publication par la BCE |
| `rate` | décimal | Unités de devise pour un euro |
| `retrieved_at` | date | Date de récupération |

## Contrôles qualité (`quality_issues`)

Conservés 90 jours (`CADRAN_ISSUES_RETENTION_DAYS`).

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
| `too_many_unmatched` | alerte | Plus de 50 % des montres sans identité établie |
| `source_schema_changed` | alerte | Colonnes ajoutées ou retirées par la source |
| `collection_grew` | alerte | Plus de 1,5 fois le volume habituel |
| `no_record`, `collection_truncated` | alerte | Source vide, ou collecte arrêtée avant la fin |
| `collection_shrunk` | erreur | Moins de la moitié des annonces attendues ; aucune disparition n'est déduite |
| `price_format_assumed` | information | « 1.234 » lu comme 1234 |
