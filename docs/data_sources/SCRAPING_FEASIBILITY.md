# Faisabilité du web scraping

État au 28 décembre 2026. Les niveaux de preuve ([V], [I], [T], [H]) sont définis dans
[SOURCE_AUDIT.md](SOURCE_AUDIT.md).

## Conclusion

**Aucun scraping n'est implémenté.** Parmi les sites étudiés, aucun n'autorise à la fois la collecte automatisée, le
stockage et l'affichage de ses annonces. Les sources retenues passent par des fichiers ou des interfaces officielles.

## Méthode

Pour chaque site : lecture de `robots.txt`, recherche d'une interface officielle, lecture des conditions lorsqu'elles
sont accessibles, puis une requête au plus avec un client qui s'identifie. Un refus (401, 403, défi anti-bot) met fin à
l'essai. Un `robots.txt` permissif n'est pas une autorisation : il ne dit rien du stockage ni de la publication.

## Résultats

| Site | `robots.txt` | Accès constaté | Interface officielle | Collecte | Stockage | Affichage | Décision |
|---|---|---|---|---|---|---|---|
| eBay | Interdit l'accès automatisé sans permission expresse [V] | Non testé hors documentation | Browse API | Non | Non | Non | API uniquement |
| Chrono24 | Nombreux robots bloqués [V] | 403, défi anti-bot [V] | Aucune trouvée | Non | Non [I] | Non [I] | Exclu |
| WatchCharts | Illisible, 403 [V] | 403 [V] | API payante | Non | Selon licence [I] | Selon licence [I] | Exclu |
| Leboncoin | Interdit sans autorisation [V] | Non testé | Non recherchée | Non | Non | Non | Exclu |
| Vinted | Interdit aux agents automatisés [V] | Non testé | Non recherchée | Non | Non | Non | Exclu |
| Reddit | Tout interdit [V] | Non testé | API sur approbation [T] | Non | Encadré [T] | Encadré [T] | Exclu |
| Catawiki | Illisible, 403 [V] | 403 [V] | Non recherchée | Non établi | Non établi | Non établi | Exclu |
| StockX | Lisible, partiel [V] | Non testé | Non recherchée | Non établi | Non établi | Non établi | En attente |
| Phillips | Recherche interdite [V] | Non testé | Aucune trouvée | Non établi | Non établi | Non établi | En attente d'accord |
| Christie's | Lisible, partiel [V] | Non testé | Aucune trouvée | Non établi | Non établi | Non établi | En attente d'accord |
| Sotheby's | Délai de 15 s demandé [V] | Non testé | Aucune trouvée | Non établi | Non établi | Non établi | En attente d'accord |
| Bob's Watches | Recherche et tris interdits [V] | Non testé | Aucune trouvée | Non établi | Non établi | Non établi | Vendeur à contacter |
| Collector Square | Résultats d'enchères interdits [V] | Non testé | Aucune trouvée | Non établi | Non établi | Non établi | Vendeur à contacter |
| Etsy | `/api/` interdit [V] | Non testé | API existante, non étudiée | Non établi | Non établi | Non établi | En attente |
| WatchBase | Permissif [V] | 200 [V] | Flux payant | Non, sauf accord [V] | Non [V] | Non [V] | Exclu |

« Non établi » signifie que les conditions n'ont pas été lues ou ne répondent pas à la question. Le doute vaut refus.

Les résultats d'enchères méritent une demande écrite, car ce sont des prix réellement payés. Le terrain est sensible :
Heritage Auctions a poursuivi une filiale de Christie's pour extraction automatisée de son site et a obtenu environ
1,8 million de dollars en arbitrage [T].

## Règles si une collecte est autorisée un jour

`HttpFetcher` (`src/cadran/collectors/base.py`) applique déjà ces règles aux connecteurs existants.

| Règle | Mise en œuvre |
|---|---|
| Client déclaré | User-Agent stable et sincère, sans imiter un navigateur ; `CADRAN_USER_AGENT` permet d'y ajouter un contact |
| Fréquence limitée | Une requête par seconde par défaut |
| Volume limité | Budget d'appels par exécution, puis arrêt |
| Réessais limités | Trois au plus, avec délai croissant, sur pannes temporaires seulement |
| Respect d'un refus | 401 et 403 arrêtent la source, sans nouvel essai |
| Respect d'un quota | `Retry-After` suivi jusqu'à 60 secondes, arrêt au-delà |
| Désactivation | Retirer la source de `CADRAN_SOURCES`, ou fermer son contrat |

Restent interdits dans tous les cas : contournement de CAPTCHA, d'authentification ou de protection anti-bot, rotation
de proxies ou d'identités, usage d'extracteurs tiers.

## Choix techniques

`httpx` couvre les besoins actuels. BeautifulSoup et Playwright ne sont pas installés : aucune source autorisée ne les
demande. Un flux CSV ou JSON fourni par un partenaire reste préférable à toute extraction de pages.
