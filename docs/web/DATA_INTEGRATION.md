# Données du site

## Du moteur à la page

1. `cadran export` écrit neuf JSON et deux CSV au schéma 2.1.
2. `scripts/prepare-data.mjs` lit un ou plusieurs relevés, refuse ceux qui ne sont pas publiables, et garde le plus récent.
   L'instantané du dépôt ne sert qu'à défaut d'un autre relevé.
3. Il écrit `public/data` :

| Fichier | Contenu |
|---|---|
| `manifest.json` | Dates, origine du relevé, sources, licences, empreintes SHA-256 |
| `catalogue.json` | Les 565 références vérifiées, avec leurs prix, leur médiane d'occasion et leurs caractéristiques |
| `montres/<id>.json` | Une fiche : historique, écart entre sources, page de la marque |
| `exports/*` | Copie exacte des fichiers du moteur, proposée au téléchargement |

La construction ajoute `data/releases/<publication>/`, copie de ces fichiers propre à une publication. Une page ne lit que le
dossier inscrit dans son code ; les adresses ci-dessus restent stables pour les téléchargements. `releases.json` nomme la
publication en cours et la précédente, gardée pour les pages encore en cache.

Le site ne recalcule aucune statistique publiée. Il calcule seulement la répartition des prix du catalogue vérifié, avec la
formule de quantile du moteur, et l'écart entre les montres choisies dans le comparateur.

## Ce qui est refusé avant publication

| Contrôle | Refus |
|---|---|
| Provenance | `data_origin` différent de `real` : exemples et données synthétiques |
| Version | Schéma dont le premier chiffre n'est pas 2 |
| Structure | Tout écart au schéma JSON |
| Cohérence | Fichiers issus de deux calculs différents |
| Droits | Contrat absent, permission non accordée, contrat expiré ou licence modifiée, relus dans `data/contracts` |
| Adresses | Lien qui n'est pas en `https://` |
| Collecte | Relevé du jour dont une source de prix ou de taux a échoué |
| Volume | Moins de la moitié des montres avec prix d'un autre relevé valide |
| Recul | Un relevé plus ancien ne remplace jamais un relevé plus récent |
| Historique | Plus de 10 % des observations d'une source ont disparu depuis la publication en ligne ; levée manuelle possible |

## Ce qui est vérifié dans le navigateur

Chaque fichier est relu, puis contrôlé : provenance, version, structure utile. Sinon la page affiche l'état correspondant.

| État | Affichage |
|---|---|
| Chargement | Page prérendue, ou « Lecture du relevé » |
| Disponible | Valeur, nature, source et date |
| Partiel | Valeur connue, et ce qui manque est nommé |
| Insuffisant | Seuil manquant ; aucune courbe |
| Périmé | Bandeau dès que le relevé a plus de trois jours au moment de la visite |
| Non autorisé | « Prix indisponible » ; la méthode nomme les sources fermées |
| Erreur | Message, bouton « Réessayer », aucun chiffre |

## Seuils d'affichage

| Élément | Seuil | Origine |
|---|---|---|
| Statistique d'un groupe | 5 montres | Moteur |
| Médiane dans le temps, occasion comprise | 5 dates sur 30 jours | Site |
| Prix d'une montre dans le temps | 2 relevés espacés de 30 jours | Site |
| Interruption de la ligne | Plus de 10 jours sans relevé | Site |
| Répartition des prix | 20 prix | Site |
| Indice à composition constante | 5 semaines, 90 jours, panel suffisant | Moteur ; le site ne l'affiche que s'il est publié |

## Trois dates distinctes

| Date | Champ | Sens |
|---|---|---|
| Relevé | `data_as_of` | Jour de la dernière observation |
| Calcul | `generated_at` | Moment où le moteur a produit les fichiers |
| Publication | `published_at` | Moment où le site a été construit |

Publier de nouveau le site ne rajeunit pas les données. Chaque prix garde sa propre date.

## Changer un format

Les types viennent des schémas : `npm run types`. La vérification échoue si le fichier généré ne correspond plus. Un
changement incompatible demande de relever `EXPORT_SCHEMA_MAJOR` dans `src/types/site.ts` et `SCHEMA_MAJOR` dans
`scripts/lib/exports.mjs`.
