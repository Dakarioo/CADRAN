# Actualisation quotidienne

## État

| Élément | État |
|---|---|
| Workflow `.github/workflows/daily.yml` | Exécuté manuellement avec succès le 28 décembre 2026 |
| Déclenchement manuel | Disponible : onglet Actions, « Actualisation quotidienne » |
| Déclenchement à 06 h 15, heure de Paris | Écrit, **inactif** tant que la variable `CADRAN_SCHEDULE` n'existe pas |
| Taux BCE et métadonnées Wikidata | Opérationnels, sans identifiant |
| eBay | Conditionné à deux secrets et à un accord écrit |
| Flux partenaire | Local uniquement ; transport vers GitHub Actions à définir avec le premier partenaire |
| Historique conservé entre deux exécutions GitHub | Conditionné au secret `CADRAN_DATABASE_URL` |

**Sans base externe, chaque exécution GitHub repart d'une base vide.** Le passage vérifie les sources mais n'accumule
rien. L'historique existe aujourd'hui en local, dans `data/cadran.db`. Déposer la base dans un artefact ou dans le cache
GitHub est exclu : le dépôt est public, et ces espaces ne sont pas privés.

## Activer

Dans Settings, Secrets and variables, Actions :

| Nom | Type | Rôle |
|---|---|---|
| `CADRAN_SCHEDULE` | variable | `true` active la planification |
| `CADRAN_DATABASE_URL` | secret | Base PostgreSQL privée |
| `CADRAN_EBAY_CLIENT_ID`, `CADRAN_EBAY_CLIENT_SECRET` | secrets | Identifiants eBay de production |
| `CADRAN_EBAY_USAGE_APPROVED` | variable | `true` seulement après accord écrit d'eBay |

GitHub interprète l'horaire dans le fuseau `Europe/Paris`, été comme hiver, et peut différer un départ en période de
charge.

## Déroulement

1. Installation à partir du fichier de verrouillage, puis tests. Un test en échec empêche toute collecte.
2. Pipeline : taux, métadonnées, annonces des sources ouvertes, conservation.
3. En cas d'échec, attente de deux minutes, puis relance des seules étapes en échec.
4. Contrôle de fraîcheur des taux.
5. Résumé dans la page de l'exécution, rapports conservés 30 jours. Ils ne contiennent que des mesures agrégées.

Deux exécutions ne se chevauchent pas. Le workflow ne publie aucune donnée et n'écrit pas dans le dépôt.

## Commandes locales

```bash
uv run cadran run                          # toutes les étapes
uv run cadran run --only fx:ecb            # une étape
uv run cadran run --retry-failed           # étapes en échec du dernier passage
uv run cadran freshness                    # âge des données stockées
```

Étapes : `fx:ecb`, `enrich:wikidata`, `listings:ebay`, `listings:partner_feed`, `retention`.

| Code de sortie | Sens |
|---|---|
| 0 | Réussite ; une source sans accès est signalée comme non exécutée |
| 1 | Échec, ou configuration invalide |
| 2 | Réussite partielle : au moins une source en échec |
| 3 | Taux de change périmés (`cadran freshness`) |

## Diagnostic

| Code d'erreur | Cause | Action |
|---|---|---|
| `not_configured` | Identifiants, accord ou manifeste manquants | Lire le détail de l'étape |
| `quota_exhausted` | Quota de la source ou budget local atteint | Attendre ; ne pas multiplier les clés |
| `access_denied` | HTTP 401 ou 403 | Vérifier identifiants et droits ; ne pas insister |
| `timeout`, `source_unavailable` | Panne temporaire, après trois réessais | `--retry-failed` |
| `malformed_response` | Le format de la source a changé | Adapter le connecteur et ses tests |
| `http_error` | Réponse inattendue | Vérifier l'adresse et la documentation de la source |
| `storage_error` | Base inaccessible ou contrainte violée | Consulter les journaux ; l'étape a été annulée |
