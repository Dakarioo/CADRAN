# Mise en service

| Niveau | Ce qu'il apporte | État |
|---|---|---|
| 1. Poste local, SQLite | Historique privé, commandes, exports | En service |
| 2. Poste local, PostgreSQL | Même chose dans un serveur | Prêt, vérifié avec l'historique réel |
| 3. GitHub Actions sans base distante | Exécution quotidienne, état relayé 30 jours | Voir [DAILY_AUTOMATION.md](DAILY_AUTOMATION.md) |
| 4. GitHub Actions avec PostgreSQL distant | **Historique durable et automatique** | **En attente** : un compte d'hébergement à ouvrir |
| 5. Site statique | Consultation publique des exports | Préparé, non déployé |

## 1. Poste local

```bash
git clone https://github.com/Dakarioo/CADRAN.git
cd CADRAN
uv sync
uv run cadran sources
uv run cadran run
uv run cadran status
```

La base est créée à la première exécution. Mise à jour du code : `uv run cadran backup create`, `git pull`, `uv sync`,
puis `uv run cadran db upgrade`.

## 2. PostgreSQL local

Voir [POSTGRESQL_DEPLOYMENT.md](../infrastructure/POSTGRESQL_DEPLOYMENT.md#serveur-local).

## 4. PostgreSQL distant

Aucun hébergement n'a été ouvert : ce choix, qui demande un compte personnel, revient à l'auteur du projet. Offres
comparées, recommandation, étapes et preuve de persistance :
[POSTGRESQL_DEPLOYMENT.md](../infrastructure/POSTGRESQL_DEPLOYMENT.md#hébergements-étudiés). Reprise de l'historique du
poste : [DATABASE_MIGRATION.md](../infrastructure/DATABASE_MIGRATION.md).

## 5. Publier les exports sur GitHub Pages

**Rien n'est publié à ce jour.** Aucune interface n'existe, et le dépôt n'a pas de site. Cette section fixe les règles et la
procédure de la phase suivante.

### Principe

Le site ne lit que les fichiers de `data/exports/public/`. Il ne connaît ni la base, ni les sources, ni un secret. Le
navigateur du visiteur ne s'adresse qu'à GitHub Pages.

```mermaid
flowchart LR
    D[(base privée)] --> E[cadran export<br/>contrats relus]
    E --> C{contrôles}
    C -->|réussis| P[artefact Pages]
    P --> S[site statique]
    C -->|échec| A[ancien site conservé]
```

### Ce qui peut être publié

| Contenu | Publiable |
|---|---|
| Statistique d'au moins cinq montres | Si `public_aggregation_allowed` est accordé |
| Prix d'une fiche isolée | Si `public_display_allowed` est accordé |
| Nom d'un partenaire | Seulement s'il a accepté la publication d'agrégats |
| Données synthétiques (`data_origin: synthetic`) | **Jamais** |
| Base, sauvegarde, rapport interne, contrat partenaire | **Jamais** |

### Avant d'activer

- [ ] Accord explicite de l'auteur du projet : un site public ne se reprend pas complètement.
- [ ] Une interface qui affiche, à côté de chaque valeur, la nature du prix, la date, la source et l'avertissement du
      fichier.
- [ ] Un traitement prévu pour `partial`, `insufficient_data`, `stale` et `not_authorized` : dire l'absence, ne pas la combler.
- [ ] Une version de schéma vérifiée au chargement : le site refuse un premier chiffre inconnu.
- [ ] Mentions légales du site et page des sources avec leurs licences.

### Procédure prévue

1. Settings, Pages, source « GitHub Actions ».
2. Créer un workflow séparé, déclenché après la réussite de « Actualisation quotidienne » sur `main`. Il est le seul à
   recevoir `pages: write` et `id-token: write` ; l'actualisation quotidienne reste en lecture seule.
3. Il télécharge l'artefact `rapport-*`, ne garde que les fichiers JSON et CSV de `data/exports/public/`, les valide contre
   `schemas/exports/2.0/` et refuse tout fichier dont `data_origin` n'est pas `real`.
4. Il assemble le site et le publie avec `actions/upload-pages-artifact` et `actions/deploy-pages`, épinglés par empreinte.
5. Première publication lancée à la main, puis relecture page par page.

En cas d'échec d'un contrôle, l'étape de publication ne s'exécute pas et le site précédent reste en ligne avec sa date.
Retrait : Settings, Pages, « Unpublish site ». Un visiteur peut avoir gardé une copie.

### Limites à connaître

- Les fichiers publiés sont publics, téléchargeables et indexables, même sans lien vers eux.
- Sans base distante, les exports viennent du relais temporaire : l'historique affiché peut repartir de zéro.
- Volume actuel : 0,4 Mo par publication.

## Avant chaque mise en service

- [ ] `uv run pytest`, `uv run ruff check .`, `uv run mypy`
- [ ] `uv run cadran sources` : seules les sources prévues sont ouvertes
- [ ] Sauvegarde récente et vérifiée
- [ ] Aucun secret dans `git diff --staged`
- [ ] Première exécution lancée à la main, rapport lu
