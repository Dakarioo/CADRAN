# Publication sur GitHub Pages

## Chaîne

```mermaid
flowchart TD
    A[Actualisation quotidienne] -->|prix et taux lus| B
    C[Changement du site ou du catalogue sur main] --> B
    R[Changement d'un contrat sur main] -->|effacement, sans collecte| B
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
| Après l'actualisation | Artefact de cette exécution, site en ligne, instantané | L'artefact doit être valide, sans échec sur un prix du jour ou un taux |
| Après un changement de contrat | Les mêmes | L'artefact doit être valide. Une source en panne n'empêche pas le retrait |
| Après un changement du site | Dernière actualisation réussie, site en ligne, instantané | Le plus récent valide |

L'instantané du dépôt ne sert qu'à défaut des autres, **même s'il est plus récent**. Il vient de la base d'un poste, dont
l'historique diffère de celui de GitHub. Publié pour sa date, il mettrait en ligne des jours que l'actualisation n'a pas, et
les relevés suivants seraient refusés pour historique plus court.

Une actualisation en échec dépose aussi ses exports. Ils sont publiés si
seules Wikidata ou Timepiece Hunter ont échoué. La première donne le pays et l'année de fondation des marques, que le site
n'affiche pas ; la seconde ne change qu'une fois par mois. L'exécution quotidienne reste signalée en échec.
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

Modifier son contrat dans `data/contracts` et envoyer le changement suffit : la base est nettoyée, puis le site reconstruit,
sans attendre une nouvelle collecte. Détail, essais et délai :
[PHASE_05_DAILY_RELIABILITY.md](../operations/PHASE_05_DAILY_RELIABILITY.md#retirer-une-source). En urgence : Settings, Pages,
« Unpublish site ».

## Revenir en arrière

`git revert` du commit en cause, puis envoi : le site est reconstruit avec le relevé le plus récent.

## Domaine personnalisé

1. Définir `CADRAN_SITE_URL`, par exemple `https://exemple.fr/`, dans les étapes de construction et de contrôle.
2. Déclarer le domaine dans Settings, Pages.

Chemins, adresses canoniques, plan du site et image de partage suivent cette variable. Le fichier `robots.txt` ne compte
pour les moteurs qu'à la racine d'un domaine ; sous `/CADRAN/`, il est présent mais sans effet.

## Limites de l'hébergement

- Pas d'en-têtes HTTP personnalisés.
- Cache de dix minutes, qui ignore le paramètre de version dans l'adresse. Chaque publication a donc son propre dossier de
  données, et la précédente reste servie : une page en cache retrouve son code et ses données, jamais un mélange. Le contrôle
  final répète chaque vérification pendant douze minutes au plus.
- GitHub suspend les départs planifiés d'un dépôt public après 60 jours sans activité. Le bandeau « Relevé ancien » prévient
  alors le visiteur.
- Les fichiers publiés sont publics et peuvent être copiés.
