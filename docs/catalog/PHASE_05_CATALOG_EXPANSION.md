# Extension du catalogue, Phase 05

Chiffres mesurés le 29 décembre 2026 sur la base réelle. État antérieur et règles d'identification :
[CATALOG_EXPANSION_REPORT.md](CATALOG_EXPANSION_REPORT.md).

## Résultat

| Mesure | Phase 04B | Phase 05 |
|---|---|---|
| Références vérifiées | 219 | **565** |
| Marques vérifiées | 7 | **12** |
| Références vérifiées ayant un prix du neuf | 161 | **323** |
| Références vérifiées ayant une médiane d'occasion | 0 | **68**, toutes Rolex |
| Références vérifiées ayant au moins un prix | 161 | **391** |
| Références vérifiées avec un prix neuf dans deux sources | 8 | 8 |
| Références candidates | 627 | 546 |
| Taux de vérification : vérifiées / (vérifiées + candidates) | 25,9 % | **50,9 %** |

Les 346 ajouts ne viennent pas d'une nouvelle collecte de prix : ces montres étaient déjà dans les fichiers lus, mais
n'apparaissaient que dans les agrégats. Leur vérification leur donne une page.

## Par marque

| Marque | Avant | Après | Prix du neuf | Médiane d'occasion | Candidates restantes |
|---|---|---|---|---|---|
| Timex | 0 | 100 | 100 | 0 | 20 |
| Citizen | 83 | 83 | 71 | 0 | 44 |
| Laco | 0 | 74 | 0 | 0 | 0 |
| Rolex | 14 | 69 | 0 | 68 | 0 |
| LIP | 0 | 58 | 58 | 0 | 1 |
| Seiko | 56 | 56 | 50 | 0 | 3 |
| Orient | 0 | 55 | 0 | 0 | 18 |
| Tissot | 38 | 38 | 32 | 0 | 0 |
| Omega | 10 | 10 | 0 | 0 | 0 |
| Tudor | 10 | 10 | 0 | 0 | 0 |
| Certina | 8 | 8 | 8 | 0 | 0 |
| Hamilton | 0 | 4 | 4 | 0 | 0 |
| Casio | 0 | 0 | 0 | 0 | 460 |

Laco et Orient n'ont aucun prix : leur source publie les caractéristiques de ces montres, sans prix vérifié. Omega et Tudor
restent sans prix, faute de source ouverte. **Aucun prix n'a été supposé.**

## Méthode

Le critère n'a pas changé : la page du fabricant doit afficher la référence. Les caractéristiques ne sont gardées que si
la page affiche la même valeur que le fichier ouvert.

1. Liste des références des sources ouvertes, classée par présence d'un prix, puis par marque prioritaire.
2. Lecture de `robots.txt`, puis des pages, avec un client identifié comme automatique et une pause entre deux pages.
3. Arrêt au premier refus du site, sans nouvel essai ni autre moyen d'accès.
4. Ajout des seules références confirmées. Une fiche existante n'est jamais remplacée.
5. Contrôle des doublons par l'identifiant `marque-référence`, unique dans le fichier.

| Marque | Contrôlées | Confirmées | Non confirmées |
|---|---|---|---|
| Timex | 120 | 100 | 20 : le site a répondu par une limite (429), arrêt |
| Laco | 74 | 74 | 0 |
| Orient | 73 | 55 | 18 : 15 pages sans la référence, 3 refusées par `robots.txt` du site américain |
| LIP | 59 | 58 | 1 page introuvable |
| Hamilton | 4 | 4 | 0 |
| Citizen | 44 | 0 | 44 : 15 pages introuvables, 29 sans réponse du site |
| **Total** | **374** | **291** | **83** |

**Rolex.** Le site répond par un refus (403). Les 55 références ajoutées suivent le critère déjà appliqué aux 14
premières : adresse officielle de la montre et référence lues dans les extraits d'un moteur de recherche, indiquées
`search_index` sur la fiche. Cette preuve est plus faible qu'une lecture directe : elle atteste l'existence de la
référence, pas chaque caractéristique. Les 14 fiches d'origine n'ont pas été modifiées.

**Casio.** Le site répond par un refus (403). Les 460 références restent candidates. C'est la plus grosse réserve de
fiches, et elle demande une lecture manuelle : procédure ci-dessous.

**Citizen.** Les 44 candidates viennent d'un commerçant ; leurs pages ont disparu ou ne répondent pas.

**MaisonDuTemps.** 108 montres avec prix restent hors du catalogue : cette marque n'était pas prioritaire et n'a pas été
étudiée.

### Preuves

| Fichier | Contenu |
|---|---|
| [official_pages.jsonl](../../reports/phase_05/evidence/official_pages.jsonl) | 374 lectures : adresse, date, référence affichée, résultat ou motif de l'échec |
| [search_index.jsonl](../../reports/phase_05/evidence/search_index.jsonl) | 55 références Rolex : adresse officielle, date, nom publié et valeurs lues |

Un test refuse toute nouvelle référence sans preuve enregistrée. Les 53 références de la Phase 01, dont la preuve est
seulement l'adresse et la date, sont la seule exception admise.

## Complétude des fiches

| Caractéristique | Avant (219) | Après (565) | Taux |
|---|---|---|---|
| Diamètre | 218 | 547 | 97 % |
| Étanchéité | 216 | 416 | 74 % |
| Matériau du boîtier | 50 | 105 | 19 % |
| Mouvement | 49 | 75 | 13 % |
| Année de lancement | 3 | 3 | 0,5 % |

Le nombre de fiches a plus augmenté que leur richesse. Une caractéristique non lue reste vide, et la page le dit. Une page
officielle qui affiche plus de deux étanchéités ne permet pas de choisir : la valeur n'est pas retenue.

## Couverture des sources

| Mesure | Valeur |
|---|---|
| Références de toutes les sources, marque et référence connues | 10 524 |
| Références vérifiées vues dans une source du neuf ou d'enchères | 464 sur 565, contre 173 sur 219 |
| Références présentes dans deux sources | 16 |
| Montres de MyWatchPrices reliées au catalogue | 464 sur 740 |

Le catalogue vérifié couvre 5,4 % des références vues, parce que Galerie des Montres vend surtout des montres de mode
dont les fabricants n'ont pas été étudiés.

## Règles d'identification

`MATCHER_VERSION` passe à 4. Les formes de référence de Hamilton, Laco, LIP et Orient sont reconnues ; pour Laco et LIP,
faites de six chiffres, la marque doit figurer dans le titre. Deux erreurs ont été trouvées en relisant les résultats, et
corrigées : une montre LIP jugée « probable » pour une autre référence, et deux Orient jugées ambiguës. Elles ne sont plus
rapprochées.

## Sur le site

565 fiches, 571 pages prérendues contre 225. Recherche, filtres, comparateur, liens internes et adresses ont été rejoués
sur le nouveau catalogue. La liste s'affiche par lots de 24.

## Vérifier une candidate Casio

1. Ouvrir la page du produit sur casio.com dans un navigateur et contrôler la référence.
2. Ajouter une ligne à un fichier au format de `official_pages.jsonl`, avec l'adresse et la date de lecture.
3. `uv run python scripts/add_verified_watches.py --help`, puis `uv run cadran catalog --write-candidates`.

Commencer par les 97 Casio de MyWatchPrices, dont 94 ont un prix conseillé.
