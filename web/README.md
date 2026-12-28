# Site de CADRAN

Site public de l'observatoire : React, TypeScript et Vite, publié sur GitHub Pages. Il lit les fichiers que le moteur
Python publie, et rien d'autre : ni base de données, ni secret, ni service tiers dans le navigateur.

Adresse prévue : <https://dakarioo.github.io/CADRAN/>.

## Démarrer

Node.js 26, version vérifiée. Les dépendances acceptent aussi 22.22 et 24.15.

```bash
cd web
npm ci
npm run dev        # prépare les données, puis http://127.0.0.1:5504/CADRAN/
```

Aucune exécution du moteur n'est nécessaire : sans relevé local, le site utilise l'instantané réel de
`reports/phase_03/exports`.

## Commandes

| Commande                            | Effet                                                                         |
| ----------------------------------- | ----------------------------------------------------------------------------- |
| `npm run data`                      | Choisit le relevé valide le plus récent et écrit `public/data`                |
| `npm run types`                     | Régénère les types depuis les schémas JSON ; `-- --check` vérifie sans écrire |
| `npm run lint`, `npm run typecheck` | Oxlint et Prettier ; TypeScript strict                                        |
| `npm test`                          | Tests unitaires et d'intégration (Vitest, React Testing Library)              |
| `npm run build`                     | Construit le site et prérend chaque page dans `dist`                          |
| `npm run preview`                   | Sert `dist` comme GitHub Pages : <http://127.0.0.1:5514/CADRAN/>              |
| `npm run test:e2e`                  | Scénarios dans un navigateur, sur `dist`                                      |
| `npm run check`                     | Tout sauf les scénarios                                                       |

Première utilisation des scénarios : `npx playwright install chromium`.

## Organisation

```text
scripts/     choix et contrôle du relevé, types, prérendu, serveur local, vérification du site en ligne
src/
  app/         routes, titres, structure commune, navigation
  pages/       une page par fichier
  components/  recherche, lignes du catalogue, sélection, états
  charts/      graphiques et leurs tableaux
  features/    règles : filtres, comparaison, historique, fraîcheur, périmètres
  data/        chargement, validation, libellés
  types/       types générés des exports, types des fichiers du site
  styles/      identité L'Observatoire
tests/       unit, integration, e2e
```

`public/data`, `dist` et `.ssr` sont produits par les commandes et ne sont pas versionnés.

## Documents

[Architecture](../docs/web/FRONTEND_ARCHITECTURE.md) ·
[Identité](../docs/web/DESIGN_IMPLEMENTATION.md) ·
[Données](../docs/web/DATA_INTEGRATION.md) ·
[Publication](../docs/web/GITHUB_PAGES_DEPLOYMENT.md) ·
[Accessibilité](../docs/web/ACCESSIBILITY.md) ·
[Tests](../docs/web/TESTING.md)
