# Fiabilité quotidienne, Phase 05

Constats de la Phase 03 et seuils : [DAILY_RELIABILITY_REPORT.md](DAILY_RELIABILITY_REPORT.md). Déroulement du workflow :
[DAILY_AUTOMATION.md](DAILY_AUTOMATION.md).

## Ce qui est prouvé, ce qui ne l'est pas

| Étape | Manuel, sur GitHub | Planifié |
|---|---|---|
| Départ | Constaté | **Aucun à ce jour** : celui du 29 décembre 2026 à 06 h 15 n'a pas eu lieu |
| Collecte | Réussie | Inconnu |
| Exports | Réussis | Inconnu |
| Publication | Réussie | Inconnu |
| Contrôle du site public | Réussi | Inconnu |

Une exécution manuelle prouve que la chaîne fonctionne, pas que GitHub la déclenche.

### Le premier départ planifié n'a pas eu lieu

Constat fait le 29 décembre 2026 à 10 h 11, heure de Paris : quatre heures après l'horaire, GitHub ne liste aucune exécution
planifiée dans ce dépôt.

| Piste | Vérification | Conclusion |
|---|---|---|
| Workflow désactivé ou suspendu | État `active`, aucune variable `CADRAN_SCHEDULE` | Écartée |
| Fichier absent de la branche par défaut | Présent sur `main` depuis la veille, 16 h 17 | Écartée |
| Horaire ou fuseau mal écrit | Champ `timezone` décrit par la [documentation](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule), fichier validé par `actionlint` | Peu probable |
| Incident chez GitHub | Aucun incident annoncé | Rien de connu |
| Départ retardé ou abandonné | La même documentation prévoit les deux cas en période de charge | **La plus probable, non prouvée** |

**Correction.** Un second départ quotidien est ajouté, à 10 h 47 UTC, sans champ de fuseau : il ne dépend donc pas de la même
hypothèse. La collecte est idempotente, un départ de trop ne crée aucun doublon. « Bilan et surveillance » alerte après
26 heures sans départ planifié.

**Le fonctionnement automatique n'est donc pas démontré.** Le vérifier :

```bash
gh run list --workflow daily.yml --event schedule --limit 5
```

Si rien ne part pendant plusieurs jours, un déclenchement extérieur reste possible, par exemple une tâche planifiée du poste
qui exécute `gh workflow run daily.yml`. Elle dépendrait d'un ordinateur allumé.

### Exécutions depuis la Phase 04B

| Exécution | Départ (UTC) | Déclenchement | Résultat |
|---|---|---|---|
| 52389336211, actualisation | 28 décembre, 21 h 28 | Manuel | Réussite, 1 min 04 |
| 52389510208, publication | 28 décembre, 21 h 29 | Après l'actualisation | **Annulée** à 15 minutes : téléchargement du navigateur de test bloqué. Corrigé par trois essais de 90 secondes |
| 52392486601, actualisation | 28 décembre, 21 h 47 | Manuel | Réussite, 1 min 13 |
| 52392688914, publication | 28 décembre, 21 h 48 | Après l'actualisation | Réussite, 1 min 45 |

Les exécutions propres à la Phase 05 figurent dans le [rapport final](../../reports/PHASE_05_FINAL_REPORT.md).

## Publication atomique

**Problème constaté.** L'hébergeur garde chaque fichier dix minutes en cache. Après une publication, une page pouvait
réunir des fichiers de deux relevés.

**Solution.** Chaque publication a son dossier, nommé par son moment de construction :

```text
data/releases/20261229T051903120Z/     manifeste, catalogue, fiches et exports d'un seul calcul
data/manifest.json, data/exports/...    adresses stables, dernière publication
releases.json                           publication en cours, publication précédente, liste des fichiers
```

| Règle | Où elle est appliquée |
|---|---|
| Les fichiers d'un relevé portent la même date de calcul, sinon refus | `prepare-data.mjs` |
| Une page ne lit que le dossier nommé dans son code | `src/data/store.ts` |
| La publication précédente reste servie, pour les pages encore en cache | `keep-previous.mjs` |
| Une seule publication précédente est gardée, et seulement si tous ses contrats restent valides | `keep-previous.mjs` |
| Le site public est relu fichier par fichier, avec les empreintes du manifeste | `verify-live.mjs` |

Les exports annoncent leur version de schéma. Le site accepte la 2.0 et la 2.1 : un changement de format ne casse pas la
publication encore en ligne.

## Quand un relevé est refusé

| Situation | Décision |
|---|---|
| Une source de prix quotidienne ou la BCE est en échec | Rien n'est publié. Le site garde le relevé précédent, avec sa vraie date |
| Wikidata ou Timepiece Hunter est en échec | Publication normale : ces données ne changent aucun prix du jour |
| Moins de la moitié des montres avec prix d'un autre relevé valide | Refus : base repartie de zéro ou fichier tronqué |
| Plus de 10 % des observations d'une source ont disparu depuis la publication en ligne | Refus : historique perdu |
| Contrat absent, expiré, retiré, ou licence modifiée | Refus de tout relevé qui contient encore la source |
| Relevé plus ancien que celui en ligne | Jamais choisi |
| Instantané du dépôt, même plus récent | Dernier recours : il suit l'historique d'un poste, pas celui de GitHub |

Accepter volontairement un historique plus court : « Publication du site », « Run workflow », case prévue.

## Retirer une source

Le retrait ne dépend plus d'une nouvelle collecte.

1. Modifier le contrat dans `data/contracts/<source>.json`, puis envoyer le changement sur `main`.
2. « Actualisation quotidienne » démarre seule, **sans rien collecter** : elle efface de la base ce qui n'est plus autorisé
   et recalcule les statistiques.
3. « Publication du site » suit, même si une autre source est en panne. La copie de la publication précédente est retirée.
4. « Bilan et surveillance » alerte si l'étape 2 a échoué.

**Délai mesuré** le 29 décembre 2026, avec un simple changement de contrat : 3 min 28 entre l'envoi et la fin de la
publication, puis jusqu'à dix minutes de cache chez l'hébergeur. En urgence : Settings, Pages,
« Unpublish site ».

**Essai.** Le retrait a été simulé pour chacune des quatre sources de prix, sur une copie de la base réelle :

| Source retirée | Observations effacées | Site reconstruit |
|---|---|---|
| Galerie des Montres | 9 653 | Oui |
| Timepiece Hunter | 2 021 médianes | Oui |
| MyWatchPrices | 1 130 | Oui, après correction |
| MostExpensiveWatches | 305 | Oui |

L'essai a révélé un défaut : sans MyWatchPrices, la page « Marché » ne se construisait plus et la page d'accueil n'avait plus
de premier graphique. Les deux pages utilisent maintenant les prix restants. Le mécanisme n'a pas été joué sur le site
public : il aurait fallu retirer une source autorisée.

**Limite.** Les artefacts GitHub déposés avant le retrait restent téléchargeables 30 jours. Les supprimer :

```bash
gh api "repos/Dakarioo/CADRAN/actions/artifacts?per_page=100" --jq '.artifacts[] | "\(.id) \(.name) \(.created_at)"'
gh api -X DELETE repos/Dakarioo/CADRAN/actions/artifacts/<id>
```

## Bilan quotidien

Workflow `.github/workflows/surveillance.yml`, chaque jour à 09 h 30, heure de Paris. Il regarde la chaîne de l'extérieur :
exécutions listées par GitHub, site public, contrats. Il tient en un tableau de dix-huit lignes dans le résumé de l'exécution :
heure de départ, déclenchement, durée, résultat, étapes réussies et en échec, sources sans autorisation, nouvelles
observations, lignes rejetées, prix valides, médianes d'éditeur comptées à part, historique, relevé en ligne, date de publication, état du site.

En cas d'alerte l'exécution échoue, et GitHub écrit au propriétaire du dépôt. Aucun service extérieur n'est utilisé.

Sur un poste : `uv run cadran watch --help`.

### Alertes

| Situation | Seuil | Niveau |
|---|---|---|
| Échecs consécutifs | 2 exécutions, ou 2 échecs d'une même source | Alerte |
| Absence d'exécution planifiée | 26 heures | Alerte |
| Source périmée | Intervalle propre à la source, dépassé avec sa marge | Alerte |
| Relevé en ligne ancien | Plus de 3 jours | Alerte |
| Forte baisse de volume, réponse vide | Moins de la moitié des annonces attendues | Alerte |
| Données incohérentes | Plus de 30 % de prix modifiés brutalement : le lot est refusé et l'étape échoue | À surveiller, puis alerte au deuxième échec |
| Échec de publication | Dernière publication en échec, ou collecte réussie absente du site après une heure | Alerte |
| Perte de persistance | Relais temporaire à moins de 10 jours de sa disparition | Alerte |
| Permission expirée | Date du contrat dépassée | Alerte ; à surveiller dans les semaines qui précèdent |
| Conditions d'une source lues depuis plus de 180 jours | 180 jours | À surveiller |
| Application d'un changement de contrat en échec | Immédiat | Alerte |
| Vulnérabilité connue dans une dépendance | Base OSV, base npm | Échec du travail « Vulnérabilités connues » |

Chaque règle du bilan a un test. Le workflow a été lancé à la main le 29 décembre 2026 sur les exécutions réelles et le site
public : état normal, aucune alerte. Son départ planifié n'a pas encore été constaté.

## Résilience

| Point audité | Constat | Action |
|---|---|---|
| Concurrence | Verrou en base et groupe GitHub : aucune exécution simultanée | Inchangé |
| Réessais, délais, quotas | 3 essais, 20 secondes, budget d'appels, `Retry-After` respecté | Inchangé |
| Taille d'une réponse | **Aucune limite** | Refus au-delà de 200 Mo décompressés ; le plus gros fichier actuel pèse 2,6 Mo |
| Croissance de la base | Le journal des anomalies grossissait sans fin | Effacé au-delà de 90 jours, réglable |
| Contrat expiré | Bloqué à la collecte, à l'analyse et à la publication | Alerte ajoutée |
| Publication après Wikidata en échec | Déjà acceptée | Étendue au fichier mensuel d'occasion |
| Téléchargement du navigateur de test | Une publication annulée pour cette raison | Trois essais, déjà corrigé |

## Limites

- GitHub peut retarder ou abandonner un départ planifié, et suspend la planification après 60 jours sans activité du dépôt.
  Le bilan est lui aussi planifié : s'il est suspendu en même temps, rien n'alerte. Le bandeau « Relevé ancien » du site
  reste le dernier signal.
- Sans base distante, l'historique de GitHub repose sur un artefact de 30 jours :
  [PHASE_05_DATABASE_DEPLOYMENT.md](../infrastructure/PHASE_05_DATABASE_DEPLOYMENT.md).
- Les seuils sont des choix de prudence, à revoir après quelques semaines de relevés réels.
