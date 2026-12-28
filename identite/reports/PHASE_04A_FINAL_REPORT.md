# CADRAN · Rapport final de la Phase 04A

28 décembre 2026 · Antonin CAVORY--DUPUIS · [Mode d’emploi](../README.md) · [Planche de comparaison](comparaison.jpg)

## 1. Objectif

Comparer trois lectures d’un même observatoire horloger avant de choisir son identité. Le livrable est un laboratoire local. La décision appartient à l’auteur.

## 2. État de départ

Branche unique de travail `main`, alignée sur `origin/main` à `f3d9d53`. Lecture des rapports [01](../../reports/PHASE_01_FINAL_REPORT.md), [02](../../reports/PHASE_02_FINAL_REPORT.md), [03](../../reports/PHASE_03_FINAL_REPORT.md), du README, des schémas 2.0, des contrats, des huit exports et des deux workflows. La collecte et la CI existent déjà. Aucune interface préalable. L’instantané est versionné indépendamment des collectes.

## 3. Skills et méthode

Inventaire local avant création. Design Replica a servi au repérage de la pile, à la démarche d’inspiration et aux contrôles de rendu. Dashboard Architect a guidé le choix des populations et des intervalles. Motioncraft a servi à la spécification et à l’inspection du mouvement. Le critère de Web3DArchitect a conduit à conserver des images fixes, suffisantes pour observer une finition. Imagegen a fourni deux études originales. React, TypeScript, Playwright et GitHub CLI ont servi directement pour le développement, les tests et la livraison.

## 4. Benchmark

[Six lectures documentées](../brand/benchmark.md). A. Lange & Söhne et Miyota guident le rapport entre détail et nomenclature. Le Financial Times et The Paris Review inspirent la hiérarchie du bulletin. NASA Science et FRED mettent en évidence l’importance des catégories, des unités et des notes. Aucune mise en page tierce n’est reproduite.

## 5. Directions

| Dossier | Point d’entrée | Organisation |
|---|---|---|
| [01 · Atelier](../directions/01/README.md) | Mouvement gravé | Planche technique, repères, fiches à filets |
| [02 · Observatoire](../directions/02/README.md) | Question sur les tarifs du neuf | Manchette, article et distribution, index en lignes |
| [03 · Manufacture](../directions/03/README.md) | Texture d’un cadran vert | Grille sur graphite, modules jointifs, macro |

## 6. Palettes

Les dossiers précédents détaillent les onze rôles HEX par piste. La galerie **Composants** permet leur contrôle en contexte.

| Piste | Fond | Texte | Primaire | Accent | Contraste minimal testé |
|---|---|---|---|---|---|
| Atelier | #F8F5EC | #25251F | #292A24 | #875626 | 5,20 pour 1 |
| Observatoire | #FCFBF7 | #101E33 | #112847 | #922D45 | 6,22 pour 1 |
| Manufacture | #101514 | #F1F4F0 | #EBF2EE | #93D9B6 | 7,04 pour 1 |

## 7. Typographies

EB Garamond romain et italique pour l’Atelier, Source Serif 4 pour le bulletin, Manrope pour la Manufacture. IBM Plex Sans accompagne les deux premières pistes. IBM Plex Mono est commun aux repères. Polices latines locales sous OFL 1.1. Voir les [notices](../assets/README.md).

## 8. Logotypes et symboles

Trois constructions du C, respectivement gradué, traversé de méridiens et chanfreiné. Chaque dossier livre trois SVG autonomes avec contours vectorisés. Le mot-symbole dans l’interface reste du texte. Le laboratoire montre aussi les versions inversées.

## 9. Systèmes graphiques

Le [système comparé](../design-system/README.md) décrit les grilles, textes et repères. Une barre de contrôle externe aux signatures maintient le même mode de comparaison. Chaque piste possède ses propres proportions, hiérarchie et comportement de grille.

## 10. Composants UI

Navigation, recherche, marque, filtres de prix, compteurs, pagination, fiches, boutons de sélection, tableaux, intervalles, fraîcheur et liens de preuve. Les exemples d’erreur, d’ancienneté ou de refus sont explicitement simulés dans la galerie. Aucun prix fictif.

## 11. Visualisations

Le segment Q1–Q3 et la médiane se lisent sur un axe linéaire en euros. Un losange, un point ou un trait marquent la médiane. Le tableau expose aussi les extrêmes et les petits effectifs. Les comparaisons entre sources n’utilisent que les onze paires retenues par le moteur. Aucune série temporelle publiée. Les conventions futures sont décrites dans le système visuel.

## 12. Prototypes développés

Un projet isolé dans [prototypes](../prototypes/), React, TypeScript, Vite et Lucide. Cinq écrans métier dans chaque univers, trois galeries et un comparateur commun. Les graphiques utilisent HTML et CSS. Les images et polices sont locales. Le build annonce 436,45 ko de JavaScript, soit 95,21 ko gzip, et 23,93 ko de CSS, soit 6,67 ko gzip. Les deux WebP pèsent environ 421 et 399 ko.

## 13. Parcours navigables

Recherche au clavier avec `/`, filtrage cumulatif, absence de résultat, réinitialisation, fiche, retour au catalogue, changements de source et de direction. Les liens de provenance conduisent aux sources externes. Le comparateur rend les écrans locaux en réduction, avec ouverture à taille réelle. Les filtres et la sélection restent en mémoire pendant la session. [Instructions et exemples](../README.md).

## 14. Données réelles

[Synthèse d’audit](DONNEES.md). 219 références vérifiées de sept marques, 161 avec prix. Les 576 prix conseillés et les 9 652 offres relèvent de catalogues distincts plus larges. Les 305 transactions sélectionnées à partir de 250 000 USD ont leur propre vue, subdivisée par définition des frais et nature de vente. Aucun prix d’occasion courant. Les agrégats, dates et avertissements viennent des exports. Les caractéristiques sont jointes par identifiant de montre. Aucun accès à la base, aucune collecte nouvelle.

## 15. Animations

Transitions CSS sur la navigation, les actions et l’apparition des intervalles. Pas de boucle, de WebGL ou d’animation d’un prix. Inspection Motioncraft de la une éditoriale à 1 440 et 390 px, en mode courant et réduit. Un signal mineur concerne un écouteur de défilement non passif détecté en développement. Aucun gestionnaire de défilement spécifique dans le code applicatif. Aucune mesure de fluidité sur appareil physique.

## 16. Responsive

Contrôles automatisés à 320, 390, 768, 820, 1 024 et 1 440 px. Le comparateur passe de trois colonnes à une. Les grands tableaux restent défilables dans leur région. Les contrôles ont révélé un débordement des aperçus et une graduation coupée. Les corrections ont été revues sur captures.

## 17. Accessibilité

Lien d’évitement, focus visible, éléments natifs, légendes, états pressés, libellés, tableaux sémantiques et réduction des animations. Seize combinaisons de texte et de fond par piste mesurées à un seuil de 4,5 pour 1. Aucun échec axe sur les vues contrôlées avec les règles WCAG 2.0 et 2.1 A/AA sélectionnées. Ces tests automatisés ne constituent pas une certification.

## 18. Tests exécutés

Windows, Node 26.13, Chromium sans interface graphique. Dernière exécution locale après installation propre.

| Vérification | Résultat |
|---|---|
| npm ci et npm audit | Installation réussie, aucune vulnérabilité connue signalée |
| npm test | 12 tests réussis, avec préparation de l’instantané, tsc et build Vite |
| Parcours Playwright | Trois pistes, clavier, filtres, fiches, absences, comparateur et retour. Aucune erreur console ni exception pendant les parcours |
| Formats et mouvement réduit | Sept vues × trois pistes × six largeurs, sans débordement du document ni animation active détectée dans le document principal |
| axe et contrastes | 19 vues contrôlées et 48 paires de couleurs |
| uv run --no-sync pytest -n 6 | 507 tests Python hors ligne réussis |
| Ruff, format et Mypy | Contrôles réussis, 82 fichiers sources vérifiés par Mypy |

## 19. Limites

L’instantané ne se rafraîchit pas. Les images sont des illustrations générées. Les contrôles locaux couvrent Chromium, sans appareil tactile physique, lecteur d’écran ni validation Safari ou Firefox. Le build avertit que la directive « use client » de deux modules Lucide peut être ignorée. L’application s’exécute entièrement côté navigateur. Les tests réseau et PostgreSQL n’ont pas été relancés localement. Les tests du laboratoire restent locaux, la CI existante vise Python.

## 20. Comparaison

| Critère | Atelier | Observatoire | Manufacture |
|---|---|---|---|
| Personnalité | Artisanale | Institutionnelle | Industrielle |
| Lisibilité | Lecture posée | Comparaison dense | Fort contraste |
| Originalité | Gravure et règle | Une construite sur le relevé | Cadrage au niveau de la matière |
| Crédibilité horlogère | Anatomie des pièces | Traçabilité des relevés | Finitions |
| Visualisations | Repères fins | Intervalles larges | Curseurs contrastés |
| Performance | Gravure à charger | Aucune image de couverture | Macro à charger |
| Accessibilité | Surveiller les légendes | Éprouver la densité | Tester en plein soleil |
| Complexité | Direction des gravures | Renouvellement éditorial | Déclinaisons des images |
| Pérennité | Vocabulaire patrimonial | Structure de bulletin stable | Qualité du fonds visuel |

## 21. Recommandations pour 04B

Attendre le choix explicite. Faire ensuite tester la différence entre les deux prix de la Citizen NJ0150-81E, la compréhension d’une fiche sans montant et l’interprétation du seuil des ventes d’exception. Vérifier la lisibilité sur appareil réel et la disponibilité juridique du signe retenu. Revoir les droits et la fraîcheur avant toute nouvelle version des données.

## 22. État GitHub

Dépôt [Dakarioo/CADRAN](https://github.com/Dakarioo/CADRAN), branche `main`. Identité Git existante d’Antonin CAVORY--DUPUIS. Le périmètre de publication se limite au dossier d’identité et au README racine. Les workflows de contrôle et d’actualisation restent inchangés.

Le [commit d’introduction du laboratoire](https://github.com/Dakarioo/CADRAN/commits/main/identite/prototypes/) et la [vérification GitHub Actions de main](https://github.com/Dakarioo/CADRAN/actions/workflows/ci.yml?query=branch%3Amain) permettent de retrouver les résultats postérieurs à l’écriture du rapport. Pour isoler la vérification de cette livraison depuis la racine du dépôt, utiliser les commandes suivantes.

```powershell
$revision = git log -1 --format=%H --diff-filter=A -- identite/reports/PHASE_04A_FINAL_REPORT.md
git ls-remote origin refs/heads/main
gh run list --workflow ci.yml --commit $revision
```
