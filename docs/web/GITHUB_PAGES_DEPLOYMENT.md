# Publication sur GitHub Pages

## Chaîne

```mermaid
flowchart TD
    A[Actualisation quotidienne] -->|prix et taux lus| B
    C[Changement du site, du catalogue<br/>ou d'un contrat sur main] --> B
    B[Données : relevé du jour, site en ligne, instantané] --> T[Contrôles, tests, construction, scénarios]
    T --> D[Mise en ligne]
    D --> V[Contrôle du site public]
    A -->|prix ou taux en échec| X[Rien n'est publié<br/>le site garde sa date]
    T -->|refus| X
```

Le workflow `pages.yml` contient trois travaux :

| Travail | Rôle | Permissions |
|---|---|---|
| `build` | Choisit le relevé, teste, construit | Lecture du dépôt et des artefacts |
| `deploy` | Met en ligne l'artefact, sans exécuter de code du dépôt | `pages: write`, `id-token: write` |
| `verify` | Relit le site public : pages, fichiers, empreintes, statut 404 | Lecture du dépôt |

La publication est en échec si le contrôle du site public échoue. Aucun commit de données n'est créé et aucune branche
`gh-pages` n'existe.

## Relevé utilisé

| Départ | Candidats | Exigence |
|---|---|---|
| Après l'actualisation | Artefact de cette exécution, site en ligne, instantané | L'artefact doit être valide, sans échec sur un prix ou un taux |
| Après un changement du site | Dernière actualisation réussie, site en ligne, instantané | Le plus récent valide |

Une actualisation en échec dépose aussi ses exports. Ils sont publiés dans un seul cas : Wikidata seule a échoué. Cette source
donne le pays et l'année de fondation des marques, que le site n'affiche pas. L'exécution quotidienne reste signalée en échec.
Le cas s'est produit le 28 décembre 2026 : Wikidata a répondu « quota atteint » (HTTP 429) alors que tous les prix étaient lus.

Relire le site en ligne évite qu'une correction de texte republie des données plus anciennes. Si le site en ligne répond
autre chose que 404 et reste illisible, la publication s'arrête.

L'actualisation quotidienne n'est pas modifiée : elle garde son horaire, son relais d'état et ses permissions de lecture.
Aucune base distante n'est en service, donc la conservation de l'historique n'est pas garantie. La page Méthodologie le dit.

## Activation

Une seule fois : Settings, Pages, source « GitHub Actions ». Équivalent en ligne de commande :

```bash
gh api -X POST repos/Dakarioo/CADRAN/pages -f build_type=workflow
```

Publier à la main : onglet Actions, « Publication du site », « Run workflow ».

## Vérifier

```bash
cd web
node scripts/verify-live.mjs
CADRAN_LIVE_URL=https://dakarioo.github.io/CADRAN/ npm run test:e2e
```

## Retirer une source

1. Modifier son contrat dans `data/contracts` et envoyer le changement. La publication s'arrête, car tous les relevés
   disponibles contiennent encore la source.
2. Lancer « Actualisation quotidienne » à la main. Le moteur produit des exports sans la source, et le site suit.

Entre les deux, l'ancien site reste en ligne. En cas d'urgence : Settings, Pages, « Unpublish site ». Même procédure pour un
contrat qui expire pendant une panne de l'actualisation.

## Revenir en arrière

`git revert` du commit en cause, puis envoi : le site est reconstruit avec le relevé le plus récent.

## Domaine personnalisé

1. Définir `CADRAN_SITE_URL`, par exemple `https://exemple.fr/`, dans les étapes de construction et de contrôle.
2. Déclarer le domaine dans Settings, Pages.

Chemins, adresses canoniques, plan du site et image de partage suivent cette variable. Le fichier `robots.txt` ne compte
pour les moteurs qu'à la racine d'un domaine ; sous `/CADRAN/`, il est présent mais sans effet.

## Limites de l'hébergement

- Pas d'en-têtes HTTP personnalisés.
- Cache de dix minutes. L'hébergeur ignore le paramètre de version dans l'adresse : juste après une publication, il peut servir
  des fichiers de deux versions. Le site compare la version de la page et celle des fichiers lus, et redessine la page si elles
  diffèrent. Pendant ces minutes, une page peut réunir deux relevés ; chaque prix garde sa date. Le contrôle final répète chaque
  vérification pendant douze minutes au plus.
- GitHub suspend les départs planifiés d'un dépôt public après 60 jours sans activité. Le bandeau « Relevé ancien » prévient
  alors le visiteur.
- Les fichiers publiés sont publics et peuvent être copiés.
