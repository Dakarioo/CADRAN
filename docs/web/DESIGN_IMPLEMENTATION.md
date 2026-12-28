# Mise en œuvre de L'Observatoire

Direction retenue : la deuxième de la Phase 04A. Référence : `identite/directions/02`, `identite/design-system` et
`identite/prototypes`, laissés intacts. Le site reprend le système ; il ne le redessine pas.

## Ce qui est repris

| Élément | Valeur | Contrôle |
|---|---|---|
| Couleurs | Onze couleurs du prototype, dans `src/styles/tokens.css` | `tests/unit/tokens.test.ts` les compare au fichier du prototype |
| Titres | Source Serif 4, graisse 690, 840 pour le nom | Styles calculés comparés |
| Texte | IBM Plex Sans ; IBM Plex Mono pour les références et les axes | Styles calculés comparés |
| Structure | Titre centré, filets, colonnes séparées par un trait, bas de page à double filet | Captures côte à côte |
| Catalogue | Une ligne par montre : marque, modèle, référence, nature du prix, montant | Captures côte à côte |
| Graphiques | Bande bleue, point bordeaux, valeur à droite, axe à quatre intervalles | Captures côte à côte |
| Schéma de diamètre | Tracé de la Phase 04A, avec la mention « hors échelle » | Repris tel quel |
| Mouvement | Soulignement 280 ms, bandes 380 ms, flèche 220 ms | Désactivé si le visiteur le demande |

Contrôle mesuré à 1440 px : 20 éléments, 9 propriétés chacun (police, corps, graisse, interlettrage, interligne, couleur,
fond, filet). 164 valeurs identiques sur 180. Les écarts sont 12 listes de polices de secours, un interligne de montant et
le corps d'un titre, réduit de 36,7 à 33,1 px pour que « MostExpensiveWatches » tienne sur une ligne.

Comparaisons avec le prototype : [accueil](../../reports/phase_04b/captures/comparaison-accueil.png),
[catalogue](../../reports/phase_04b/captures/comparaison-explorer.png),
[fiche](../../reports/phase_04b/captures/comparaison-fiche.png),
[marché](../../reports/phase_04b/captures/comparaison-marche.png),
[méthode](../../reports/phase_04b/captures/comparaison-methode.png). Prototype à gauche, site à droite.

## Ce qui est nouveau

Le prototype n'avait ni comparateur, ni recherche générale, ni page 404, ni menu mobile. Ces éléments utilisent les mêmes
jetons, filets et boutons.

| Différence voulue | Raison |
|---|---|
| Accueil ouvert par « Observer les montres. Comprendre les prix. » | Demandé par le cahier des charges ; la question du prototype devient le titre de la figure 01 |
| Flèche horizontale dans le site, diagonale vers l'extérieur | Le prototype utilisait la diagonale partout |
| Menu replié sous 780 px | Cinq entrées au lieu de quatre |
| Prix sous le modèle sur téléphone | Place prise par le bouton « Comparer » |
| Phrase « Non renseigné : … » sur la fiche | Remplace trois lignes « Donnée indisponible » |

## Règles

- Aucune photographie de montre : aucun droit n'est établi. Le schéma montre une cote, jamais l'apparence du produit.
- Le bordeaux signale une position, un choix ou une action. Il ne signifie ni hausse ni baisse.
- Une information n'est jamais portée par la seule couleur : forme, texte ou motif l'accompagnent.
- Un chiffre est toujours suivi de sa nature, de sa source et de sa date.
- Une donnée absente est nommée. Elle n'est ni remplacée par zéro, ni estimée.

## Logo et image de partage

`public/favicon.svg` est le monogramme simplifié prévu par la charte sous 32 px. `scripts/brand-images.mjs` dessine l'icône
mobile et l'image de partage, qui ne contient aucun chiffre pour ne pas vieillir.
