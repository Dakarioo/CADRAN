# Mise en service

| Niveau | Ce qu'il apporte | État |
|---|---|---|
| 1. Poste local, SQLite | Historique privé, commandes, exports | En service |
| 2. Poste local, PostgreSQL | Même chose dans un serveur | Prêt, vérifié avec l'historique réel |
| 3. GitHub Actions sans base distante | Exécution quotidienne, état relayé 30 jours | Voir [DAILY_AUTOMATION.md](DAILY_AUTOMATION.md) |
| 4. GitHub Actions avec PostgreSQL distant | **Historique durable et automatique** | **En attente** : un compte d'hébergement à ouvrir |
| 5. Site statique | Consultation publique des exports | Publié par le workflow « Publication du site » |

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

Le site est dans `web/`. Activation, étapes du workflow, contrôle après mise en ligne, retrait d'une source et domaine
personnalisé : [GITHUB_PAGES_DEPLOYMENT.md](../web/GITHUB_PAGES_DEPLOYMENT.md). Cette section garde les règles que le moteur
et le site partagent.

### Principe

Le site ne lit que les fichiers de `data/exports/public/` et le catalogue vérifié. Il ne connaît ni la base, ni les
sources, ni un secret. Le navigateur du visiteur ne s'adresse qu'à GitHub Pages.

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

### En cas d'échec

Si un contrôle échoue, l'étape de publication ne s'exécute pas et le site précédent reste en ligne avec sa date. Retrait :
Settings, Pages, « Unpublish site ». Un visiteur peut avoir gardé une copie.

### Limites à connaître

- Les fichiers publiés sont publics, téléchargeables et indexables, même sans lien vers eux.
- Sans base distante, les exports viennent du relais temporaire : l'historique affiché peut repartir de zéro.
- Volume actuel : 0,4 Mo d'exports, 8 Mo pour le site entier.

## Avant chaque mise en service

- [ ] `uv run pytest`, `uv run ruff check .`, `uv run mypy`
- [ ] `uv run cadran sources` : seules les sources prévues sont ouvertes
- [ ] Sauvegarde récente et vérifiée
- [ ] Aucun secret dans `git diff --staged`
- [ ] Première exécution lancée à la main, rapport lu
