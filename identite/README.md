# CADRAN · Laboratoire d’identité 04A

Trois propositions ouvertes au choix d’Antonin CAVORY--DUPUIS. L’ordre suit le brief. La piste 02, L’Observatoire, a été retenue ensuite pour le [site public](../web/README.md).

[![Trois accueils et grille de lecture](reports/comparaison.jpg)](reports/comparaison.jpg)

## Parcourir les prototypes

Dans PowerShell, depuis la racine du dépôt, avec Node.js et npm (environnement vérifié sous Node 26.13).

```powershell
Set-Location identite/prototypes
npm ci
npm run dev -- --open
```

[Accueil local](http://127.0.0.1:5404/) · [Comparateur](http://127.0.0.1:5404/#0/comparer). Utiliser l’adresse affichée par Vite si ce port est occupé. Garder le dossier dans le dépôt complet. Les fichiers versionnés de Phase 03 sont lus à la préparation. Aucune base ni clé à configurer.

1. Sélectionner une piste dans la barre du laboratoire. Le changement conserve l’écran, la référence et les filtres durant la session.
2. Appuyer sur `/` et chercher `NJ0150-81E` pour voir un tarif et une offre. Revenir au catalogue et essayer `126900` pour voir une absence de prix.
3. Dans **Analyse**, alterner entre les deux sources de neuf. Examiner les onze paires retenues, puis le groupe des quatre ventes confirmées sous le seuil statistique.
4. Dans **Composants**, regarder les signatures, les palettes, les caractères et les états simulés. Dans **Comparer**, sélectionner un écran puis ouvrir une colonne pour interagir à taille réelle.

## Dossiers

| Piste | Étude | Capture |
|---|---|---|
| 01 | [L’Atelier horloger](directions/01/README.md) | [Gravure](directions/01/accueil.jpg) |
| 02 | [L’Observatoire](directions/02/README.md) | [Bulletin](directions/02/accueil.jpg) |
| 03 | [La Manufacture contemporaine](directions/03/README.md) | [Macro](directions/03/accueil.jpg) |

- [Plateforme de marque et vocabulaire](brand/README.md) · [Benchmark](brand/benchmark.md)
- [Système visuel](design-system/README.md) · [Données](reports/DONNEES.md) · [Crédits](assets/README.md)
- [Rapport final](reports/PHASE_04A_FINAL_REPORT.md)

## Vérification

Depuis `identite/prototypes`, après installation, `npm run build` prépare les données, compile TypeScript et construit le laboratoire. `npm run preview` sert ce build. Pour la suite automatisée, installer Chromium si nécessaire avec `npx playwright install chromium`, puis exécuter `npm test`. La suite reconstruit le projet et lance un serveur de test éphémère au port 5414. Elle ne modifie aucun export.

Le laboratoire est local. Le workflow quotidien et la CI Python restent indépendants de npm. Aucun déploiement n’est prévu en 04A.
