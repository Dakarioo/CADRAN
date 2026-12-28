# Système visuel comparé

La barre du laboratoire reste neutre pour isoler l’expérience testée. Les propriétés CSS sont alimentées par les [valeurs TypeScript](../prototypes/src/model.ts). Chaque colonne du comparateur reçoit sa propre palette. Les signes et les couleurs sont indépendants des données.

## Rôles et contraintes

| Élément | Atelier | Observatoire | Manufacture |
|---|---|---|---|
| Titre | Garamond, romain et italique | Source Serif 4, gras | Manrope, demi-gras |
| Corps | Plex Sans | Plex Sans, chapeau en sérif | Manrope |
| Référence et légende | Mono et légende italique | Mono et légende sans | Mono sur fond graphite |
| Catalogue | Quatre fiches à repères | Index en lignes | Modules jointifs |
| Distribution | Filet et losange | Bande et point | Segment et trait vertical |
| Comparaison | Filets sur papier | En-tête nuit | Chiffres mono sur graphite |
| Temps, si un jour publiable | Points bronze | Courbe encre annotée | Trait vert sur graphite |

Utiliser les chiffres tabulaires et les unités françaises. Les tableaux alignent les prix à droite et les noms à gauche. Les estimations de temps futur sont exclues. Une future série nécessitera des dates sur un axe proportionnel, des interruptions aux lacunes, un relevé accessible en tableau et une série par source et nature. Aucune courbe n’est tracée ici.

Le catalogue passe à trois, deux puis une colonne selon la largeur. L’index éditorial reste linéaire. Les titres sont fluides, le corps mesure 16 px et les références 13 px. Les légendes n’ont pas à porter seules une information indispensable. Le tableau peut défiler dans sa région nommée. La signature conserve au moins un quart de hauteur de dégagement autour du signe lors d’un usage isolé. Pour un support étroit, employer le monogramme dès 32 px et la version simplifiée de l’icône du laboratoire en dessous.

## Interactions

| Élément | Comportement |
|---|---|
| Navigation | État courant souligné et annoncé. Les flèches du navigateur retrouvent les écrans. |
| Recherche et filtres | Saisie normalisée sans accents ni ponctuation, marque et présence des prix cumulables. Compteur annoncé et réinitialisation. |
| Fiche | Même référence lors du changement de piste. Dates et sources voisines des montants. |
| Lecture du marché | Boutons à état pressé. Intervalles par effectif décroissant sur une échelle linéaire partant de zéro, adaptée à chaque population. |
| Donnée manquante | Mention écrite, sans zéro de substitution. Une recherche vide permet de revenir au catalogue. |
| Erreur et ancienneté | Message avec pictogramme, en toutes lettres. Démonstration isolée dans Composants. |
| Fraîcheur | Date du relevé fixe. Les dates de validité éventuellement absentes sont distinctes. |

## Contraste et mouvement

Le test convertit le sRGB en luminance linéaire. Pour les deux fonds, il vérifie les deux textes, primaire, secondaire, accent et les trois états. Seuil de 4,5 pour 1. Les filets de séparation sont décoratifs. Les champs utilisent le texte secondaire pour leur contour. Focus de 3 px décalé de 4 px.

Le soulignement confirme le choix en 280 ms. Le segment entre quartiles se déploie depuis Q1 en 380 ms. Le chiffre de médiane reste fixe. La flèche de l’action avance de 3 px en 220 ms. Ces durées sont déclarées dans la CSS. Les changements rapides interrompent le mouvement. Aucune boucle ni capture du défilement. En réduction de mouvement, chaque élément s’affiche directement dans son état final.
