# Améliorations du site, Phase 05

Le site a été parcouru en ligne avant toute modification, sur ordinateur et sur téléphone. Seuls des défauts observables ont
été corrigés. **L'identité L'Observatoire n'a pas changé** : palette, typographies, grille, filets, logotype, icônes et
animations sont ceux de la Phase 04B.

## Défauts constatés et corrections

| Page | Défaut | Correction |
|---|---|---|
| Toutes | Après une publication, une page pouvait réunir des fichiers de deux relevés pendant dix minutes | Un dossier par publication ; une page ne lit que le sien |
| Explorer, téléphone | Les filtres occupaient tout le premier écran, avant la première montre | Filtres repliés derrière un bouton, qui indique combien sont actifs |
| Explorer | Filtre et tri limités aux prix du neuf | Choix « Occasion, prix demandé » ajouté. Le tri reste limité à une nature de prix à la fois |
| Fiche | Un bloc entier pour dire qu'aucune enchère ne concerne la montre | Remplacé par le prix demandé d'occasion ; l'information sur les enchères tient en une ligne |
| Fiche | Raison d'un prix d'occasion absent | Marque non couverte, ou référence absente de la dernière édition : les deux cas sont distingués |
| Marché | Aucune donnée d'occasion | Section « L'occasion », pays par pays, avec l'avertissement « pas des ventes conclues » |
| Marché | Page impossible à construire si MyWatchPrices est retirée | Elle s'appuie sur les sources restantes |
| Accueil | Texte écrit pour trois sources et deux natures | Nombre de sources et nature du graphique calculés |
| Méthodologie | Liste « Omega et Tudor » écrite à la main | Marques sans prix calculées depuis le catalogue |
| Marché | « 1 dates hebdomadaires », « 0 jours » | Accord corrigé dans le moteur |

## Ce qui change pour le visiteur

| Mesure | Phase 04B | Phase 05 |
|---|---|---|
| Fiches | 219 | 565 |
| Pages prérendues | 225 | 571 |
| Marques dans les filtres | 7 | 12 |
| Fiches avec au moins un prix | 161 | 391 |
| Fichiers proposés au téléchargement | 10 | 11 |

La liste s'affiche par lots de 24. Le catalogue complet pèse 14 Ko compressés, contre 6.

## Historique et graphiques

Aucune courbe n'est affichée : aucune série ne remplit les conditions. Des tests nourrissent les composants avec des séries
inventées, qui ne quittent pas les tests, pour vérifier qu'ils réagiront sans refonte :

| Situation | Comportement vérifié |
|---|---|
| Vingt dates hebdomadaires | Courbe, tableau des valeurs, choix de la période |
| Relevés manquants | Ligne interrompue |
| Quatre dates | Aucune courbe, nombre de dates indiqué |
| Indice publié par le moteur | Courbe en base 100 et taille du panier |
| Deux éditions d'occasion espacées de 33 jours | Tableau des deux valeurs, aucune courbe |

## Accessibilité

| Contrôle | Résultat |
|---|---|
| axe-core, règles A, AA et bonnes pratiques, 9 pages, ordinateur et téléphone | Aucune violation |
| Redistribution de 320 à 1 440 px, texte espacé, cibles de 24 px | Conforme |
| Parcours au clavier, dont les nouveaux filtres repliés | Conforme |
| Lecteur d'écran réel | **Non vérifié** |

## Dépôt GitHub

Description et adresse du site renseignées sur la page du dépôt :

- Observatoire indépendant des prix et des références horlogères. Data Engineering, analyse statistique et visualisation de
  données.
- https://dakarioo.github.io/CADRAN/

## Laissé en l'état

- **Marques sans page propre.** L'adresse `/explorer?marque=Timex` suffit ; des pages de marque n'apporteraient aucune
  donnée nouvelle.
- **Images des montres.** Aucune source n'accorde de droit sur des photographies. Le schéma à l'échelle reste la seule
  illustration.
- **Fiches peu remplies.** Une fiche Orient peut n'avoir qu'un diamètre et aucun prix. Elle est utile pour la recherche et
  l'identification, pas pour l'analyse. Elle le dit.
