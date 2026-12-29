# Audit de sécurité, Phase 05

Audit mené le 29 décembre 2026 : lecture du code, analyse statique, recherche de secrets dans tout l'historique Git, bases
publiques de vulnérabilités, réglages du dépôt. Ce n'est pas un test d'intrusion, et l'absence de constat ne prouve pas
l'absence de défaut.

## Résultat

| Gravité | Constats | État |
|---|---|---|
| Critique, élevée | 0 | |
| Moyenne | 1 | Corrigé |
| Faible | 3 | 2 corrigés, 1 laissé au choix de l'auteur |

| N° | Gravité | Constat | Correction |
|---|---|---|---|
| 1 | Moyenne | Aucune limite de taille sur les réponses des sources : un petit fichier compressé pouvait remplir la mémoire et arrêter toute la collecte | Lecture par morceaux, refus au-delà de 200 Mo décompressés, sans nouvel essai. Test ajouté |
| 2 | Faible | La feuille d'annotation contient des titres écrits par des vendeurs : une cellule commençant par `=` s'exécuterait dans un tableur | Même neutralisation que les exports CSV, annulée à la relecture. Test ajouté |
| 3 | Faible | Le journal des anomalies grossissait sans fin | Effacement au-delà de 90 jours. Test ajouté |
| 4 | Faible | Alertes Dependabot désactivées | Voir plus bas |

## Secrets et données privées

| Contrôle | Résultat |
|---|---|
| Historique Git complet : clés AWS, GitHub, Google, OpenAI, Slack, clés privées, adresses de base avec mot de passe | Aucun secret. Les adresses trouvées sont des exemples et le mot de passe éphémère du serveur de test de la CI |
| Fichiers suivis : base, sauvegarde, `.env`, clé | Aucun |
| Chemins du poste, adresse de courriel | Aucun |
| Secrets et variables GitHub | Aucun défini. Les noms attendus sont documentés |
| Analyse et blocage à l'envoi par GitHub | Actifs |
| Mot de passe dans un message d'erreur | Absent : trois échecs de connexion provoqués, aucune trace dans la sortie |

L'analyse statique a signalé deux « secrets » : la valeur `synthetic-token` d'un exemple et le mot de passe éphémère de la
CI. Ce sont des faux positifs.

## Workflows GitHub

| Point | Constat |
|---|---|
| Permissions par défaut | Lecture seule, dans le dépôt et dans chaque fichier |
| Écriture | Un seul travail, la mise en ligne : `pages: write` et `id-token: write`. Il n'exécute aucun code du dépôt |
| Actions tierces | Toutes officielles, désignées par une empreinte de commit |
| Jeton conservé après la lecture du dépôt | Non : `persist-credentials: false` partout |
| Demandes venues d'un dépôt dérivé | Tests seulement, sans secret |
| Artefact relu d'une exécution à l'autre | Seulement s'il vient de `main` et de ce dépôt |
| Texte saisi dans un formulaire de lancement | Liste fermée, transmise par variable d'environnement et jamais insérée dans une commande |
| Approbation de demandes par un workflow | Interdite |

## Dépendances

| Écosystème | Outil | Paquets | Vulnérabilités connues |
|---|---|---|---|
| Python | `uv audit --locked`, base OSV | 44 | 0 |
| Node | `npm audit` | Tout le fichier de verrouillage | 0 |

Les versions sont figées par un fichier de verrouillage et des empreintes. `npm outdated` ne signale rien.

**Contrôle continu.** La CI bloque un envoi en cas de vulnérabilité connue. « Bilan et surveillance » refait le contrôle
chaque jour, même sans envoi, et alerte.

**Dependabot.** Il propose deux choses distinctes :

| Fonction | Avis |
|---|---|
| Alertes | Utiles et sans effet sur le code. À activer : `gh api -X PUT repos/Dakarioo/CADRAN/vulnerability-alerts` |
| Demandes de mise à jour automatiques | **Non activées.** La CI les testerait, mais elles ajouteraient des demandes régulières à un projet d'une personne, alors qu'un contrôle quotidien existe déjà |

Mettre à jour volontairement :

```bash
uv lock --upgrade && uv sync && uv run pytest -n auto
cd web && npm update && npm run check && npm run test:e2e
```

## Fichiers reçus

| Risque | Protection |
|---|---|
| XML : entités, références externes | Toute déclaration de type est refusée avant la lecture d'un flux partenaire. Le fichier XML de la BCE est lu par Expat 2.9, sans résolution externe et avec sa protection contre l'expansion |
| CSV : colonnes, encodage | Lecture stricte, colonnes contrôlées, champs hors contrat effacés |
| CSV publiés : formules | Cellules neutralisées |
| Taille | 200 Mo au plus, fichier local ou réponse |
| Adresses | Seuls les liens `https://` sont conservés et publiés |
| Redirections | Refusées pendant la collecte |

## Base de données

| Point | Constat |
|---|---|
| Requêtes | Paramétrées par SQLAlchemy ; aucune chaîne SQL construite avec une valeur |
| Chiffrement vers un serveur distant | Exigé : une adresse qui le désactive est corrigée avant la connexion |
| Adresse passant par un répartiteur de transactions | Refusée : elle casse migrations et sauvegardes |
| Sauvegardes | Chiffrement possible, empreinte vérifiée, essai de restauration avant toute suppression |
| Dépôt de la base dans un artefact public | Seulement si chaque contrat autorise la redistribution |

## Site

| Point | Constat |
|---|---|
| Contenu exécutable | Politique de sécurité du contenu : scripts et connexions du site seulement |
| Ressources tierces | Aucune : polices, icônes et images hébergées avec le site |
| Traceurs, cookies, formulaires, comptes | Aucun. Aucun bandeau n'est donc nécessaire |
| Contenu externe inséré comme HTML | Aucun |
| En-têtes HTTP | Non réglables sur GitHub Pages : la politique est portée par la page. `frame-ancestors` et HSTS dépendent de l'hébergeur |

## Conservation

| Donnée | Durée |
|---|---|
| Observations | Celle du contrat ; sans limite pour les licences ouvertes |
| Journal des anomalies | 90 jours, réglable par `CADRAN_ISSUES_RETENTION_DAYS` |
| Artefacts GitHub | 30 jours |
| Publication précédente du site | Jusqu'à la publication suivante |

## Reste à faire par l'auteur

1. Activer les alertes Dependabot : une commande, ci-dessus.
2. Vérifier la double authentification du compte GitHub. Elle n'est pas visible depuis le dépôt.
3. Le jour où une base distante existe : un utilisateur dédié à CADRAN, et le mot de passe dans un secret GitHub seulement.
