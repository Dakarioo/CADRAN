# Tests du site

| Niveau | Outil | Nombre | Objet |
|---|---|---|---|
| Unitaire | Vitest | 147 | Formats, recherche, filtres, tri, comparaison, historique, validation, contrats, choix du relevé, échec de collecte, jetons |
| Intégration | Vitest, React Testing Library | 58 | Application entière à une adresse, avec les fichiers réels de l'instantané |
| Scénarios | Playwright, axe-core | 40 | Site construit, dans un navigateur |
| Workflows | pytest | 17 | Permissions, ordre des étapes, exigence d'une collecte réussie |

## Données de test

Les tests unitaires et d'intégration lisent l'instantané réel `reports/phase_05/exports`, qui ne change pas d'un jour à
l'autre. Les montres et les séries inventées portent la mention « Essai » ou un commentaire et ne quittent pas le dossier
`tests`. Les exemples synthétiques de `schemas/` servent à prouver que le site les refuse.

Un test vérifie que chaque page annonce tous les fichiers qu'elle lit : un oubli casse la page au premier affichage, sans
erreur dans les autres suites.

Les scénarios lisent le catalogue du site testé. Aucun prix n'y est écrit : ils restent valables avec le relevé du jour, en
local comme en ligne.

## Scénarios demandés

| N° | Scénario | Fichier |
|---|---|---|
| 1 à 8 | Ouvrir, catalogue, recherche, fiche, comparaison, prix, sources, rechargement | `parcours.spec.ts` |
| 9 | Menu mobile | `mobile.spec.ts` |
| 10 | Données indisponibles | `parcours.spec.ts` |

S'y ajoutent : statut 404, bouton retour, lecture sans JavaScript, liens internes, visite pendant une mise en ligne,
accessibilité. Chaque scénario échoue
aussi sur une erreur de console ou une requête vers un autre site.

## Lancer

```bash
npm test
npm run build && npm run test:e2e
CADRAN_BROWSERS=tous npm run test:e2e                                  # avec Firefox et WebKit
CADRAN_LIVE_URL=https://dakarioo.github.io/CADRAN/ npm run test:e2e    # sur le site en ligne
```

Sous PowerShell : `$env:CADRAN_BROWSERS = "tous"; npm run test:e2e`.

| Navigateur, le 29 décembre 2026 | Résultat |
|---|---|
| Chromium, ordinateur et téléphone | 40 sur 40 |
| Firefox | 37 sur 37 |
| WebKit, ordinateur et iPhone simulé | 39 sur 40 : dans Safari, Tab ignore les liens par défaut |

La vérification GitHub utilise Chromium.

## Performance

Mesures Lighthouse 13.9.1 du site public : [29 décembre 2026](../../reports/phase_05/lighthouse/en-ligne.json) et
[28 décembre 2026](../../reports/phase_04b/lighthouse/en-ligne.json) ; [construction servie en
local](../../reports/phase_04b/lighthouse/local.json). Les scores varient d'un essai à l'autre, surtout avec un
processeur occupé : le fichier donne l'indice de vitesse de la machine à chaque mesure.

## Contrôle visuel

Captures de référence dans [reports/phase_04b/captures](../../reports/phase_04b/captures). La comparaison avec le prototype est
faite à l'œil et par relevé des styles calculés. Il n'y a pas de comparaison automatique d'images : les chiffres changent
chaque jour.
