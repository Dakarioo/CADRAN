# Base distante : choix, mise en service et source de vérité

Ce que la Phase 05 change, l'offre conseillée et la marche à suivre pour ouvrir la base. Détails du serveur local, des
variables et des rôles : [POSTGRESQL_DEPLOYMENT.md](POSTGRESQL_DEPLOYMENT.md).

## État

| Élément | État au 29 décembre 2026 |
|---|---|
| Base distante | **Inexistante.** Aucun compte n'a été ouvert, aucune connexion distante essayée |
| Secret `CADRAN_DATABASE_URL` sur GitHub | Absent |
| Programme, migrations, transfert, sauvegardes | Prêts et essayés sur PostgreSQL 16 en local : [validation](PHASE_05_PERSISTENCE_VALIDATION.md) |
| Stockage en service sur GitHub | Relais temporaire par artefact, 30 jours, sans garantie |

Il manque un compte personnel. Le créer engage son titulaire : cette étape revient à l'auteur du projet.

## Offres gratuites relues le 29 décembre 2026

| Critère | Neon | Supabase | Aiven |
|---|---|---|---|
| Espace | **1 Go par projet** | 500 Mo | 1 Go |
| Calcul | 100 CU-heures par mois et par projet | Processeur partagé, 500 Mo de mémoire | 1 processeur, 1 Go de mémoire |
| Transfert sortant | 5 Go par mois | 5 Go | Non indiqué |
| Connexions directes | 112 au plus petit calcul, 105 utilisables | Non relevé | 20, sans regroupement |
| Veille | Après 5 minutes ; réveil automatique | Projet suspendu après une semaine de faible activité ; reprise manuelle | Arrêt possible sans activité ; reprise manuelle |
| Au-delà des limites | Écritures refusées (espace) ou calcul suspendu jusqu'au mois suivant. Les données restent | Non relevé | Non relevé |
| Sauvegardes comprises | Retour arrière de 6 heures, un instantané manuel | **Aucune** | Oui, fréquence non précisée |
| Régions européennes | Francfort, Londres | Francfort, Paris, Irlande, Stockholm, Zurich, Londres | Peut être changée par l'hébergeur |
| Restriction par adresse IP | Offre payante | Non relevé | Non relevé |
| Carte bancaire | Non mentionnée pour l'offre gratuite | Non relevé | Non demandée |

Sources : Neon ([offres](https://neon.com/docs/introduction/plans), [régions](https://neon.com/docs/introduction/regions),
[connexions](https://neon.com/docs/connect/connection-pooling)), Supabase ([tarifs](https://supabase.com/pricing),
[suspension](https://supabase.com/docs/guides/platform/free-project-pausing),
[régions](https://supabase.com/docs/guides/platform/regions)), Aiven
([offre gratuite](https://aiven.io/docs/products/postgresql/concepts/pg-free-tier)). Ces offres peuvent changer : les relire
avant d'ouvrir un compte.

### Recommandation : Neon, région de Francfort

- Une base endormie se réveille seule. Une exécution par jour suffit donc, sans intervention.
- L'espace couvre plusieurs années : la base occupe 23 Mo, et grandit d'environ 100 Mo par an au rythme actuel.
- Le calcul prévu avoisine une CU-heure par mois sur 100 : quelques minutes par jour au plus petit calcul.
- En cas de dépassement, les données ne sont pas effacées.

Deux réserves. Le retour arrière ne dépasse pas 6 heures : les [sauvegardes](PHASE_05_BACKUP_PLAN.md) restent indispensables.
Les adresses de GitHub changent sans cesse et le filtrage par IP est payant : la protection repose sur le mot de passe et le
chiffrement.

Supabase est le second choix, à cause de la suspension et de l'absence de sauvegarde. Aiven est écarté tant que la région peut
changer sans accord.

## Une seule source de vérité

| Période | Référence | Les autres copies |
|---|---|---|
| Aujourd'hui | `data/cadran.db`, sur le poste | L'artefact GitHub est une copie de travail avec son propre historique |
| Après la mise en service | **La base distante** | `data/cadran.db` devient une archive en lecture. L'artefact n'est plus écrit |

Le poste et GitHub écrivent alors au même endroit. Un verrou en base empêche deux exécutions simultanées, et le workflow
cesse de lui-même de déposer l'artefact dès que le secret existe.

**Ce qui n'est pas repris.** L'historique propre à GitHub depuis le 28 décembre n'est pas fusionné avec celui du poste : les
mêmes montres y seraient comptées deux fois. Le poste a l'historique le plus long, c'est lui qui est transféré. Les jours
relevés entre-temps par GitHub restent dans les exports publiés et dans l'artefact pendant 30 jours. Pour en perdre le moins
possible, relancer `cadran run` sur le poste juste avant le transfert.

## Mise en service, pas à pas

Durée : une demi-heure environ. Rien n'est payant.

| | Étape | Contrôle |
|---|---|---|
| 1 | Ouvrir un compte sur <https://neon.com>, créer un projet nommé `cadran`, région **Francfort** | Aucune carte demandée |
| 2 | Copier l'adresse de connexion **directe** : désactiver l'option de regroupement (« pooling ») | L'hôte ne contient pas `-pooler` |
| 3 | Dans `.env`, sur le poste, ajouter `CIBLE=<adresse copiée>`. Ne rien modifier d'autre | `.env` est ignoré par Git |
| 4 | `uv sync --extra postgres --extra encryption` | |
| 5 | `uv run cadran run` : mettre l'historique local à jour | État `success` |
| 6 | `uv run cadran backup run` : copie du fichier actuel | « vérifiée », « restauration essayée » |
| 7 | `uv run cadran db transfer --to '$CIBLE'` : création du schéma, copie, comparaison ligne à ligne | « Tables identiques », code de sortie 0 |
| 8 | Dans `.env`, renommer `CIBLE` en `CADRAN_DATABASE_URL`, puis `uv run cadran db check` | « distante », « connexion chiffrée : oui », 0 référence orpheline |
| 9 | Donner l'adresse à GitHub sans l'afficher : `gh secret set CADRAN_DATABASE_URL`, puis coller à l'invite | `gh secret list` montre le nom, jamais la valeur |
| 10 | Actions, « Actualisation quotidienne », lancer deux fois à la main | Le résumé ne parle plus d'état temporaire |
| 11 | `uv run cadran db check` | Deux exécutions de plus, même nombre d'annonces |
| 12 | `uv run cadran backup run` depuis la base distante, puis restauration d'essai dans une seconde base | Nombres de lignes égaux |

L'adresse se colle telle que l'hébergeur la donne : `postgresql://` et `postgres://` sont acceptés. Une adresse de regroupement
est **refusée** avec une explication, car elle casse les migrations et `pg_dump`. Une connexion distante non chiffrée est
impossible.

L'adresse contient le mot de passe. Elle ne doit entrer ni dans un message, ni dans une capture d'écran, ni dans un fichier
suivi par Git. En cas de doute, changer le mot de passe chez l'hébergeur, puis refaire les étapes 8 et 9.

### Revenir en arrière

`uv run cadran backup run`, puis `gh secret delete CADRAN_DATABASE_URL` : l'exécution suivante reprend le relais temporaire.
Vider `CADRAN_DATABASE_URL` dans `.env` ramène le poste à `data/cadran.db`, resté intact.

## Quand pourra-t-on dire que l'historique est durable ?

Quand ces quatre points auront été constatés, et pas avant :

- [ ] connexion distante chiffrée, vérifiée par `cadran db check` ;
- [ ] deux exécutions GitHub successives conservées ;
- [ ] une exécution **planifiée** écrite dans la base ;
- [ ] une sauvegarde de la base distante restaurée ailleurs.
