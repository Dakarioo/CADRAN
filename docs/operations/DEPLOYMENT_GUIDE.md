# Mise en service

| Niveau | Ce qu'il apporte | État |
|---|---|---|
| 1. Poste local, SQLite | Historique privé, commandes, exports | En service |
| 2. Poste local, PostgreSQL | Même chose dans un serveur | Prêt, testé en intégration continue |
| 3. GitHub Actions sans base distante | Exécution quotidienne, état relayé 30 jours | Voir [DAILY_AUTOMATION.md](DAILY_AUTOMATION.md) |
| 4. GitHub Actions avec PostgreSQL distant | **Historique durable et automatique** | **Bloqué** : aucun hébergement |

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

Voir [PERSISTENT_STORAGE.md](../architecture/PERSISTENT_STORAGE.md#postgresql-local).

## 4. PostgreSQL distant

Aucun hébergement n'est disponible et aucun n'a été souscrit. Le choix revient à l'auteur du projet.

### Choisir

| Critère | Exigence |
|---|---|
| Version | PostgreSQL 16 ou 17, versions testées |
| Connexion | TLS obligatoire |
| Accès depuis GitHub Actions | Les adresses des exécuteurs changent : une liste d'adresses fixes ne convient pas |
| Espace | 13 Mo après la première collecte ; prévoir 1 Go pour plusieurs années |
| Région | Union européenne, de préférence |
| Sauvegardes | Les siennes, en plus de `cadran backup` |
| Mise en veille | Certaines offres gratuites suspendent une base inactive : vérifier le délai de réveil |

Lire les limites et la durée de l'offre avant de créer un compte. Une offre gratuite peut changer ou disparaître : garder
des sauvegardes ailleurs.

### Installer

1. Créer une base vide et deux rôles : un propriétaire, qui applique les migrations, et un rôle applicatif sans droit
   d'administration du serveur. Un seul rôle propriétaire de la base suffit au départ.
2. Tester depuis le poste, avec l'adresse dans `.env` :

   ```bash
   uv sync --extra postgres
   uv run cadran db upgrade
   uv run cadran run
   uv run cadran status
   ```

   Forme de l'adresse : `postgresql+psycopg://utilisateur:motdepasse@hote:5432/base?sslmode=verify-full`. Un caractère
   spécial du mot de passe doit être encodé.
3. Dans GitHub, Settings, Secrets and variables, Actions : créer le **secret** `CADRAN_DATABASE_URL`. Jamais une variable,
   jamais un fichier du dépôt.
4. Lancer le workflow à la main et vérifier que le résumé ne mentionne plus d'état temporaire.
5. Le lendemain, vérifier que le nombre d'observations a augmenté.

### Reprendre l'historique

Une sauvegarde SQLite ne se restaure pas dans PostgreSQL. Démarrer la base distante par une collecte, puis
`cadran backfill mywatchprices`. L'historique local reste consultable dans son fichier.

### Revenir en arrière

Supprimer le secret : le workflow reprend le relais temporaire. Pour changer de mot de passe, le modifier chez
l'hébergeur, puis dans le secret.

## Publier les exports

Les fichiers de `data/exports/public/` sont prêts pour un site statique, par exemple GitHub Pages. Aucun site n'est
déployé en Phase 02. Afficher les mentions de source et l'avertissement contenus dans chaque fichier.

## Avant chaque mise en service

- [ ] `uv run pytest`, `uv run ruff check .`, `uv run mypy`
- [ ] `uv run cadran sources` : seules les sources prévues sont ouvertes
- [ ] Sauvegarde récente et vérifiée
- [ ] Aucun secret dans `git diff --staged`
- [ ] Première exécution lancée à la main, rapport lu
