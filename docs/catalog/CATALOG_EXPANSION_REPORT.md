# Extension du catalogue, Phase 03

> Rapport conservé dans son état du 28 décembre 2026. Suite et chiffres actuels :
> [PHASE_05_CATALOG_EXPANSION.md](PHASE_05_CATALOG_EXPANSION.md).

Audit de couverture des sources, références ajoutées, règles d'identification et comparaison entre sources. Chiffres
mesurés le 28 décembre 2026 sur la base réelle. Preuves : [reports/phase_03](../../reports/phase_03/README.md).

## Résultat

| Mesure | Phase 02 | Phase 03 |
|---|---|---|
| Références vérifiées | 53 | **219** |
| Marques vérifiées | 5 | 7 |
| Références vérifiées ayant un prix | 7 | **161** |
| Références vérifiées vues dans deux sources | 0 | 9 |
| Références candidates, non validées | 0 | 627 |

Citizen et Certina entrent au catalogue vérifié. **Casio et Timex n'y entrent pas** : leurs sites refusent la lecture
automatique, et une référence sans page officielle lue reste candidate.

## Couverture des sources

| | Galerie des Montres | MyWatchPrices | MostExpensiveWatches |
|---|---|---|---|
| Nature | Prix affiché, neuf | Prix conseillé, neuf | Résultat d'enchère ou de vente |
| Lignes du fichier | 9 801 | 740 | 305 |
| Montres retenues | 9 652 | 740 | 305 |
| Marques | 30 | 12 | 22 |
| Références distinctes | 9 652 | 740 | 148 |
| Avec prix en euros | 9 652 | 576 | 305 |

Au total : 61 marques et 10 524 références distinctes. **Seize références seulement figurent dans deux sources**, toutes
entre Galerie des Montres et MyWatchPrices. Aucune ne relie ces deux fichiers aux enchères.

### Marques les plus présentes

| Galerie des Montres | MyWatchPrices | MostExpensiveWatches |
|---|---|---|
| Michael Kors 1 878 | Timex 120 | Patek Philippe 93 |
| Guess 1 385 | MaisonDuTemps 108 | F.P. Journe 87 |
| Tommy Hilfiger 958 | Casio 97 | Rolex 28 |
| Fossil 885 | Citizen 85 | Cartier 19 |
| Marc Jacobs 728 | Laco 74 | A. Lange & Söhne 11 |

Le premier fichier est un assortiment de montres de mode, le deuxième un choix de montres abordables, le troisième les
adjudications d'au moins 250 000 dollars. **Aucun ne représente le marché.**

### Taux de remplissage

| Champ | Galerie des Montres | MyWatchPrices | MostExpensiveWatches |
|---|---|---|---|
| Référence du fabricant | 100 % | 100 % | 57,7 % |
| Collection | 0,1 % | 98,5 % | Absent |
| Code GTIN | 87,0 % | 18,9 % | Absent |
| Diamètre | 99,3 % | 97,6 % | Absent |
| Mouvement (fichier) | 98,7 % | 100 % | Absent |
| Étanchéité (fichier) | 97,9 % | 97,0 % | Absent |
| Catégorie | Absent | 100 % | Absent |
| Pays de vente | Absent | Absent | 100 % |
| État de la montre | Absent | Absent | Absent |

Le mouvement et l'étanchéité sont mesurés dans les fichiers d'origine ; CADRAN ne les stocke pas par annonce. Aucune
source n'indique l'état, l'année, la boîte ou les papiers : ces champs existent dans la base et attendent un partenaire.

### Doublons et incohérences

| Constat | Nombre | Traitement |
|---|---|---|
| Références répétées dans le fichier Galerie des Montres | 130 | 113 lignes identiques fusionnées, les lignes contradictoires rejetées |
| Lignes rejetées, Galerie des Montres | 35 | Signalées dans le rapport d'exécution |
| Codes GTIN portés par plusieurs références | 194 | Le GTIN sert d'indice, jamais d'identité |
| Références portées par plusieurs marques | 0 | Aucun |
| Montres MyWatchPrices relevées à deux dates | 390 | Édition du 16 décembre, puis du 28 |
| Pièce détachée présente parmi les montres | 1 | Classée `part`, exclue des statistiques |

Exemples d'écritures divergentes : `U0987L1W0987L1` chez Guess, qui colle deux références ; `SRPD55K1` chez Seiko pour la
montre `SRPD55` ; `A158WEA-9` et `A158WEA-9EF` chez Casio.

## Deux niveaux

| | Vérifié | Candidat |
|---|---|---|
| Fichier | `data/catalog/watches.json` | `data/catalog/candidates.json` |
| Preuve | Page du fabricant lue, référence affichée | Présence dans un fichier ouvert |
| Sert à identifier une annonce | Oui | **Non** |
| Compté comme référence du catalogue | Oui | Non |
| Confiance | 1 | 0,05 à 0,95, toujours expliquée |

L'identifiant est le même aux deux niveaux (`marque-référence`, par exemple `citizen-nj015081e`) : il ne change pas le jour
où une référence est vérifiée, ni si la source change.

### Références vérifiées

| Marque | Avant | Ajoutées | Total | Avec prix |
|---|---|---|---|---|
| Rolex | 14 | 0 | 14 | 0 |
| Omega | 10 | 0 | 10 | 0 |
| Tudor | 10 | 0 | 10 | 0 |
| Seiko | 11 | 45 | 56 | 50 |
| Tissot | 8 | 30 | 38 | 32 |
| Certina | 0 | 8 | 8 | 8 |
| Citizen | 0 | 83 | 83 | 71 |

Rolex, Omega et Tudor restent sans prix : aucune source ouverte de prix courants ne les couvre.

**Méthode.** Les références de MyWatchPrices ont été cherchées une à une sur le site du fabricant, avec un client
identifié comme automatique, une cadence lente et le respect de `robots.txt`. La page doit afficher la référence.
Le nom de la collection et du modèle vient du fichier ouvert ; diamètre et étanchéité ne sont gardés que si la page affiche
la même valeur.

| Marque | Contrôlées | Confirmées | Échecs |
|---|---|---|---|
| Citizen | 85 | 83 | 2 pages introuvables |
| Seiko | 53 | 48 | 4 pages sans la référence, 1 site injoignable |
| Tissot | 32 | 32 | 0 |
| Certina | 8 | 8 | 0 |
| **Total** | **178** | **171** | **7** |

Cinq des 171 références confirmées figuraient déjà au catalogue, d'où 166 ajouts. Une fiche existante n'est jamais
remplacée. Casio répond par un refus (403) et Timex par une limite (429) : ces refus n'ont pas été contournés.

Complétude des 219 fiches : diamètre 218, étanchéité 216, matériau 50, mouvement 49, année de sortie 3. Les fiches ajoutées
n'ont ni matériau ni mouvement normalisés, faute de lecture sûre sur la page.

### Références candidates

| Marque | Nombre | Pourquoi elles attendent |
|---|---|---|
| Casio | 460 | Site du fabricant fermé aux clients automatiques |
| Timex | 120 | Limite de requêtes dès les premières pages |
| Citizen | 44 | Présentes chez un commerçant, page officielle non recherchée ou introuvable |
| Seiko | 3 | Page officielle sans la référence |

Le score part de 0,4 et additionne des raisons nommées :

| Raison | Poids | Fréquence |
|---|---|---|
| Écriture conforme à une référence | +0,1 | 624 |
| GTIN valide | +0,1 | 410 |
| Présente dans une seconde source | +0,2 | 7 |
| Même GTIN dans deux sources | +0,2 | 1 |
| Diamètres concordants | +0,1 | 4 |
| GTIN partagé avec une autre référence | −0,3 | 23 |
| Diamètres divergents | −0,3 | 3 |
| GTIN divergents entre deux sources | −0,3 | 0 |

Répartition : 378 candidates à 0,6, 221 à 0,5, 23 à 0,3, 1 à 0,4 et 4 à 0,9 ou plus. **Ce score n'est pas une
probabilité** : il classe les vérifications à faire. Les quatre premières à contrôler sont Casio A168WG-9, A158WEA-9,
A168WEM-1 et A700WE-1A.

### Faire passer une candidate au niveau vérifié

1. Ouvrir la page du fabricant dans un navigateur et contrôler la référence.
2. Pour une série, préparer un fichier `brand,reference,url` et lancer
   `uv run python scripts/verify_catalog.py references.csv preuves.jsonl`.
3. `uv run python scripts/add_verified_watches.py --help`, puis `uv run cadran catalog --write-candidates`.

## Règles d'identification

- **Marques.** Une écriture par marque, avec ses variantes (« G-Shock » donne Casio). Des marques sœurs ne sont jamais
  réunies : Grand Seiko n'est pas Seiko.
- **Références.** Majuscules, sans séparateur. Le suffixe de marché est retiré pour Seiko et Casio, après contrôle : les
  370 références Casio de Galerie des Montres restent 370 références distinctes.
- **Variantes.** Une couleur ou un bracelet différent est une autre référence. Deux noms commerciaux proches ne sont
  **jamais** une raison de fusionner.
- **Titres vagues.** Un titre fait de mots communs (« Automatique 60 heures ») n'identifie aucun modèle.
- **Traçabilité.** Chaque rapprochement garde ses indices et la version des règles.

## Comparaison entre sources

Pour les 16 références communes, l'écart entre prix affiché et prix conseillé n'est calculé que si marque et référence
sont identiques, si les codes GTIN ne se contredisent pas, et si les diamètres diffèrent d'un millimètre au plus.

| Résultat | Références |
|---|---|
| Comparables | 11 |
| Diamètres divergents : Casio A158WETG-9A, LA670WEGA-9, LA670WEMY-9 | 3 |
| Codes GTIN divergents : Citizen NJ0153-82X | 1 |
| Sans deux prix | 1 |

| Référence | Prix conseillé | Prix affiché | Écart |
|---|---|---|---|
| Citizen Tsuyosa, 7 références NJ0150 et NJ0151 | 299,00 € | 223,80 € | −25,2 % |
| Casio A158WEA-9 | 39,90 € | 25,80 € | −35,3 % |
| Casio A168WEM-1 | 49,90 € | 29,40 € | −41,1 % |
| Casio A168WG-9 | 59,90 € | 40,80 € | −31,9 % |
| Casio A700WE-1A | 49,90 € | 51,60 € | +3,4 % |

L'écart médian de −25,2 % reflète surtout les sept Citizen au même prix. **C'est l'écart entre deux prix de montres
neuves**, chez un seul commerçant. Ce n'est ni une décote d'occasion, ni un rendement, ni une moyenne du marché.

## Limites

- La vérification porte sur l'existence de la référence chez le fabricant, pas sur chaque caractéristique.
- Les ajouts suivent le choix d'un éditeur : Citizen pèse 38 % du catalogue vérifié pour cette seule raison.
- Les références Rolex, Omega et Tudor n'ont pas été étendues : sans prix, cela n'aurait rien apporté aux analyses.
- Certaines pages officielles disparaîtront ; la date de lecture figure sur chaque fiche.
