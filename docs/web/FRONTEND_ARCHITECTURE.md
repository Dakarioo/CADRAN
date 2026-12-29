# Architecture du site

## Vue d'ensemble

```mermaid
flowchart LR
    E[exports 2.1<br/>JSON et CSV] --> P[prepare-data<br/>schémas, contrats, provenance]
    K[catalogue vérifié] --> P
    P --> D[public/data<br/>manifeste, catalogue, 219 fiches]
    D --> V[Vite<br/>code du navigateur]
    V --> R[prerender<br/>une page HTML par adresse]
    R --> S[dist<br/>GitHub Pages]
```

Le site est un ensemble de fichiers. Le navigateur n'appelle que l'hôte du site.

## Choix

| Choix | Raison |
|---|---|
| React, TypeScript strict, Vite | Même base que le prototype de la Phase 04A |
| React Router avec de vraies adresses | `/montres/<id>` se partage et s'indexe, ce qu'une adresse en `#` ne permet pas |
| Prérendu de chaque page | Voir ci-dessous |
| Graphiques écrits en HTML et SVG | Voir ci-dessous |
| Pas de bibliothèque d'état ni de composants | Un magasin de données de 140 lignes suffit ; le système visuel existe déjà |
| CSS sans préprocesseur, sept fichiers | Les jetons sont des variables CSS |

### Prérendu

GitHub Pages ne sait pas renvoyer toutes les adresses vers une seule page. Sans précaution, recharger
`/CADRAN/montres/rolex-126610ln` répond 404. Le contournement courant, une page 404 qui redirige, laisse ce statut aux
moteurs de recherche.

`scripts/prerender.mjs` écrit donc un fichier par adresse, `explorer.html` ou `montres/rolex-126610ln.html`, que
GitHub Pages sert sans l'extension avec un statut 200. Chaque fichier porte son texte, ses chiffres, son titre, sa
description et son adresse canonique. Le même code React produit la page sur le poste de construction et dans le navigateur.

Conséquences :

- la page se lit avant l'exécution du JavaScript, et sans lui ;
- le navigateur relit ensuite les données et les valide. Si un fichier manque ou n'est pas lisible, la page affiche
  l'erreur à la place des chiffres prérendus. S'il vient d'une autre publication, la page est redessinée avec ce qui a été lu ;
- la construction échoue si une page contient `undefined`, `NaN`, un état de chargement ou aucun titre.

### Graphiques

ECharts était proposé, « ou une solution équivalente justifiée ». Les graphiques de L'Observatoire (bande entre quartiles,
point de la médiane, valeur alignée à droite) sont repris de la Phase 04A en HTML et SVG :

| Critère | Solution retenue |
|---|---|
| Fidélité | Même dessin que le prototype, sans thème à contourner |
| Accessibilité | Chaque figure a un tableau de mêmes valeurs ; les étiquettes sont du texte |
| Poids | 15 ko de code source pour cinq graphiques, aucune dépendance ajoutée |
| Limite | Un nouveau type de graphique demande d'écrire un composant |

| Composant | Usage |
|---|---|
| `Intervals` | Quartiles et médiane par marque, catégorie ou lieu de vente |
| `Histogram` | Répartition des prix du catalogue vérifié |
| `Pairs` | Prix conseillé et prix affiché d'une même montre |
| `Shares` | Part des références avec un prix |
| `TimeSeries` | Médiane, indice ou prix dans le temps, interrompu quand des relevés manquent |

## Routes

| Adresse | Page | Fichiers lus en plus du manifeste |
|---|---|---|
| `/` | Accueil | catalogue, `market_overview`, `brands_summary` |
| `/explorer` | Catalogue | catalogue |
| `/montres/:id` | Fiche | `montres/<id>` |
| `/marche` | Analyses | catalogue et six exports |
| `/comparer` | Comparateur | catalogue |
| `/methodologie` | Méthode et sources | catalogue et quatre exports |
| `/mentions-legales` | Éditeur, hébergeur, données personnelles | aucun |
| toute autre | 404 | aucun |

`src/app/pages.ts` décrit les pages une seule fois, pour le routage, le chargement et le prérendu. Le code de chaque page est
un fichier à part, chargé quand on vise le lien.

## État

| Donnée | Emplacement |
|---|---|
| Filtres, tri, page du catalogue, périmètre d'analyse | Adresse de la page |
| Montres comparées | Adresse, et `sessionStorage` pour passer d'une page à l'autre |
| Raccourci `/` désactivé | `localStorage` |
| Fichiers lus | Mémoire, une seule lecture par fichier |

Aucune de ces valeurs n'est envoyée.

## Sécurité

- Politique de contenu écrite dans chaque page : scripts, styles, polices, images et données du même hôte seulement.
- Aucun HTML injecté : React échappe tout ce qui vient des fichiers.
- Les adresses des sources sont refusées à la construction si elles ne commencent pas par `https://`.
- GitHub Pages ne permet pas d'ajouter d'en-têtes : `frame-ancestors` et `X-Content-Type-Options` ne peuvent pas être fixés.
