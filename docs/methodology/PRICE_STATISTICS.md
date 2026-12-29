# Méthode statistique et évaluation de l'appariement

Formules et mesures. Dimensions, états et indice : [ANALYTICS_V2.md](../analytics/ANALYTICS_V2.md). Méthode en version 2.
Les chiffres cités datent du 28 décembre 2026.

## Ce qu'un prix signifie

| Nature | Code | Origine actuelle |
|---|---|---|
| Prix public conseillé par la marque, montre neuve | `retail_list` | MyWatchPrices |
| Prix affiché par un commerçant, montre neuve | `retail_offer` | Galerie des Montres |
| Prix demandé par un vendeur | `asking` | Aucune annonce ; médianes déjà calculées par Timepiece Hunter, tenues à part |
| Prix marteau, frais non compris | `hammer` | Aucune |
| Prix adjugé, frais compris | `hammer_with_fees` | MostExpensiveWatches |
| Résultat d'enchère, frais non précisés | `auction_result` | MostExpensiveWatches |
| Vente confirmée | `sold` | MostExpensiveWatches |
| Estimation d'un fournisseur ou d'une maison de vente | `provider_estimate`, `auction_estimate` | Aucune |

Ces natures ne sont **jamais réunies** dans un calcul. Enchères en cours et mises à prix sont exclues des statistiques.
CADRAN ne produit aucune estimation : un tel résultat aurait son propre code.

**Aujourd'hui, les statistiques décrivent des montres neuves, et des ventes d'au moins 250 000 dollars.** Elles ne disent
rien du marché courant de l'occasion.

## Unité et sélection

L'unité est la montre, ou l'annonce, jamais l'observation. Une montre vue trente jours compte une fois, avec son dernier
prix de la fenêtre ; `observations` indique combien de relevés existent.

Un prix entre dans le calcul si l'objet est une montre complète, si sa marque et sa référence sont connues, si son montant
en euros est établi, si l'annonce n'est pas retirée et si le prix a moins de 45 jours (365 pour une vente conclue). Une
vente documentée dont la référence manque compte pour sa marque seulement.

## Formules

Prix triés x₁ ≤ … ≤ xₙ. Le quantile d'ordre p est l'interpolation linéaire à la position 1 + p(n − 1), bornes comprises :
c'est la définition par défaut de NumPy et de R (type 7).

- Q1, médiane et Q3 : p = 0,25, 0,50 et 0,75. IQR = Q3 − Q1. Dispersion = IQR / médiane.
- Minimum et maximum : valeurs observées, donc sensibles à une erreur de la source.
- **Aucune moyenne n'est publiée** : quelques montres très chères la déplaceraient.

Exemple : 100, 200, 300, 400 et 1 000 euros donnent Q1 = 200, médiane 300, Q3 = 400. La moyenne vaudrait 400.

### Seuil

Moins de cinq montres : `insufficient_data`, sans aucune valeur. Cinq est un minimum de prudence, pas une garantie de
précision : avec cinq prix, un quartile repose sur une ou deux valeurs. Lire toujours le nombre de montres.

### Variations à 7 et 30 jours

La variation est la médiane des variations individuelles, calculée sur les **mêmes** annonces aux deux dates et dans leur
devise d'origine. L'arrivée d'une montre chère ou un mouvement de change ne crée donc pas une fausse hausse.

L'observation ancienne peut précéder la date visée de 2 jours (variation à 7 jours) ou de 5 jours (à 30 jours). Sans cela,
ou avec moins de cinq annonces comparables, la variation est absente. Elle l'est partout aujourd'hui : l'historique ne
contient que les relevés du 16 et du 28 décembre 2026.

## Lire les résultats actuels

| Source | Montres | Q1 | Médiane | Q3 | Portée |
|---|---|---|---|---|---|
| MyWatchPrices | 576 | 199,00 € | 285,00 € | 390,00 € | Montres « abordables » choisies par l'éditeur, 990 € au plus |
| Galerie des Montres | 9 652 | 87,60 € | 111,30 € | 143,40 € | Catalogue d'un seul commerçant |

- Ces médianes décrivent deux catalogues, pas un marché. Les comparer entre elles n'a pas de sens : ni les marques, ni la
  nature du prix ne coïncident.
- Chaque référence compte une fois, sans pondération par les ventes.
- Un prix conseillé n'est pas un prix payé.
- Trois sources d'erreur ne sont pas corrigées : saisie de la source, prix périmé, biais de sélection.

## Évaluation de l'appariement

### Mesure de la Phase 02, catalogue de 53 références

Les deux sources donnent marque et référence dans des colonnes séparées. Le programme reçoit **le titre seul**, puis sa
réponse est comparée à ces colonnes.

| Mesure | MyWatchPrices | Galerie des Montres |
|---|---|---|
| Titres réels | 740 | 9 653 |
| **Test 1 : catalogue pilote (53 références)** | | |
| Références présentes dans le catalogue | 7 | 0 |
| Trouvées, manquées, fausses | 7, 0, 0 | 0, 0, 0 |
| Taux de faux positifs | 0 % | 0 % |
| Nature « montre » reconnue | 45,3 % | 99,7 % |
| Taux d'ambiguïté | 54,7 % | 0,25 % |
| **Test 2 : la moitié du fichier sert de catalogue** | | |
| Références à retrouver | 370 | 4 826 |
| Trouvées, manquées, fausses | 368, 2, 0 | 4 746, 80, 0 |
| Précision | 1,000 | 1,000 |
| Rappel | 0,995 | 0,983 |
| F1 | 0,997 | 0,992 |

Le test 2 vérifie deux choses à la fois : retrouver les références connues, et ne pas en inventer pour l'autre moitié.
Matrices de confusion et résultats par marque : [reports/phase_02/matching](../../reports/phase_02/matching/README.md).
Les résultats par catégorie attendent une source qui en fournisse. Les 7 références communes au catalogue pilote ont été
confirmées par une simple comparaison des colonnes, sans passer par le programme.

L'ambiguïté élevée de MyWatchPrices vient de titres comme « Casio F-91W » : sans le mot « montre » et sans référence
connue, le programme refuse de conclure sur la nature de l'objet. En production, la source l'indique elle-même.

Lire les titres réels a révélé un défaut, corrigé : les références contenant une barre oblique (`F20344/2`) n'étaient pas
lues en entier. Avant correction, le rappel du test 2 valait 0,962 et 0,947. **Le programme a donc été corrigé en
regardant ces mêmes titres** : ces chiffres ne sont pas une mesure sur des données inconnues.

### Validation indépendante de la Phase 03

Un troisième fichier ouvert, le référentiel de dimensions
d'[Euromontres](https://euromontres.com/referentiel-dimensions-montres/) (Licence Ouverte 2.0), n'avait jamais servi. Les
règles, en version 3, ont été figées avant sa lecture et **n'ont pas été modifiées après**. Commande :
`scripts/evaluate_independent_titles.py`.

Ce fichier partage 8 048 références avec Galerie des Montres, et 4 895 titres mot pour mot : les deux sites ont probablement
le même exploitant. Seules les références absentes des fichiers déjà lus sont donc une vraie nouveauté.

| Moitié du fichier prise comme catalogue | Références jamais vues | Fichier entier | MyWatchPrices | Galerie des Montres |
|---|---|---|---|---|
| Titres | 911 | 8 657 | 740 | 9 653 |
| Rapprochements attendus | 455 | 4 328 | 370 | 4 826 |
| Trouvés | 451 | 4 265 | 368 | 4 750 |
| Faux positifs | **0** | **1** | 0 | 0 |
| Précision | 1,000 | 0,9998 | 1,000 | 1,000 |
| Rappel | 0,991 | 0,985 | 0,995 | 0,984 |
| F1 | 0,996 | 0,993 | 0,997 | 0,992 |
| Taux de faux positifs | 0 % | 0,02 % | 0 % | 0 % |
| Taux d'ambiguïté | 0 % | 0,3 % | Voir preuves | Voir preuves |
| **Déjà utilisé pour corriger le programme** | Non | En partie | Oui | Oui |

| Références jamais vues : 911 titres | Rapproché | Probable | Non reconnu | Écarté, pièce |
|---|---|---|---|---|
| Présente dans le catalogue (455) | 451 | 2 | 1 | 1 |
| Absente du catalogue (456) | 0 | 0 | 455 | 1 |

Face au catalogue vérifié de 219 références, les 23 montres présentes dans le fichier ont été retrouvées, sans erreur. Avec
0 faux positif sur 456, le vrai taux peut encore atteindre 0,8 % (borne haute à 95 %). Résultats complets :
[reports/phase_03/evidence](../../reports/phase_03/README.md).

### Ce que ces mesures ne prouvent pas

Ce sont des **fiches produit**, propres et rédigées par des professionnels. Il n'y a ni bracelet seul, ni contrefaçon, ni
titre fautif. Le comportement sur des annonces de particuliers reste inconnu : aucune source autorisée n'en fournit. Le
tri entre montres et accessoires n'est vérifié que par des tests unitaires sur titres inventés, qui ne donnent lieu à
aucun taux.

### Protocole d'annotation

À appliquer dès qu'une source autorisée fournit de vraies annonces. **Il n'a pas encore été appliqué** : aucune annonce
d'occasion n'est disponible, et aucune n'a été inventée pour remplir la feuille. Feuille vide, prête à l'emploi :
[annotation_sheet.csv](annotation_sheet.csv).

1. **Tirage.** Au moins 300 annonces : `uv run cadran sample annotations.csv --size 300 --seed 2027`. Le tirage est
   aléatoire simple : chaque annonce a la même chance, donc les taux mesurés valent pour toute la base. La graine permet
   de le reproduire. Vérifier ensuite que chaque marque du catalogue est présente, et augmenter la taille sinon.
2. **Annotation.** Une personne lit titre, catégorie et lien, sans voir la réponse du programme. Elle remplit trois
   colonnes :

   | Colonne | Valeurs |
   |---|---|
   | `expected_kind` | `watch` (montre complète), `strap` (bracelet), `case` (boîtier), `box` (boîte), `part` (pièce détachée), `repair` (réparation), `other`, `ambiguous` (annonce ambiguë) |
   | `reference_identifiable` | `yes` si le titre suffit à écrire la référence, `no` sinon |
   | `expected_watch_id` | Identifiant du catalogue, ou `none` si la montre n'y figure pas |

3. **Doute.** Noter `ambiguous` lorsqu'un acheteur attentif hésiterait, et expliquer dans `comment`.
4. **Relecture.** Annoter une seconde fois 60 annonces, au moins deux jours plus tard ou par une autre personne, sans
   regarder la première version. Sous 90 % d'accord, préciser les règles et reprendre.
5. **Mesure.** `uv run cadran evaluate --annotations annotations.csv --json resultat.json`.
6. **Séparation.** Corriger le programme sur un échantillon, mesurer sur un autre. Un échantillon qui a servi à corriger
   ne sert plus à mesurer.

| Mesure | Définition |
|---|---|
| Précision | Rapprochements annoncés qui sont justes |
| Rappel | Rapprochements attendus qui sont trouvés |
| F1 | Moyenne harmonique des deux |
| Taux de faux positifs | Annonces hors catalogue rapprochées à tort |
| Taux d'ambiguïté | Annonces pour lesquelles le programme refuse de conclure |

Un rapprochement `probable` ne compte pas comme positif. Avec 300 annonces, une proportion proche de 90 % est connue à
plus ou moins 3,4 points (95 %), et bien moins précisément pour une marque isolée. Le fichier annoté reste hors du dépôt
si le contrat de la source n'autorise pas la redistribution.
