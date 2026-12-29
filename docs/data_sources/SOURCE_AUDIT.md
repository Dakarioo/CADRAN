# Audit des sources de données

Audit réalisé le 28 décembre 2026. Les conditions d'accès changent : relire la source officielle avant toute activation.
Ce document décrit des conditions contractuelles, il ne constitue pas un avis juridique.

> **Mise à jour, Phase 02.** Cet audit est conservé dans son état d'origine. Sa première conclusion est inexacte : deux
> jeux de données ouverts donnent des prix de montres neuves par référence. Voir
> [PHASE_02_SOURCE_RESEARCH.md](PHASE_02_SOURCE_RESEARCH.md). Les droits s'expriment désormais dans des contrats, qui
> remplacent les manifestes de partenaires : voir [DATA_LICENSE_POLICY.md](DATA_LICENSE_POLICY.md).

> **Mise à jour, Phase 03.** Une troisième source ouverte est en service :
> [MostExpensiveWatches](https://mostexpensivewatches.net/terms), 305 résultats d'enchères et de ventes d'au moins
> 250 000 dollars, CC BY 4.0 [V]. Contrôle : 16 lots tirés au hasard, 16 montants identiques aux pages des maisons de vente.
> ALT/FNDATA affiche des jeux gratuits par marque, mais leur contrat ne se lit qu'avec un compte AWS : statut inchangé.
> Euromontres (Licence Ouverte 2.0) sert à la validation du rapprochement, pas aux prix. Voies étudiées :
> [SECOND_HAND_DATA_STRATEGY.md](../partnerships/SECOND_HAND_DATA_STRATEGY.md).

> **Mise à jour, Phase 05.** Une source ouverte donne des médianes de prix demandés d'occasion pour Rolex :
> [PHASE_05_SECOND_HAND_RESEARCH.md](PHASE_05_SECOND_HAND_RESEARCH.md).

## Lecture

Chaque affirmation importante porte son niveau de preuve.

| Repère | Signification |
|---|---|
| [V] | Lu directement sur une page ou un fichier officiel pendant l'audit |
| [I] | Lu dans les extraits qu'un moteur de recherche donne d'une page officielle, faute d'accès direct |
| [T] | Rapporté par un tiers (forum, presse, annuaire) |
| [H] | Hypothèse de travail, à confirmer |

| Statut | Signification |
|---|---|
| VALIDÉ | Accès testé, réutilisation autorisée |
| CONDITIONNEL | Utilisable après une démarche précise (compte, paiement, accord écrit) |
| BLOQUÉ | Aucun accès autorisé à ce jour |
| REJETÉ | Incompatible avec le projet |

## Conclusion

1. Aucune source gratuite et libre de droits ne fournit aujourd'hui des prix de montres par référence.
2. Les taux de change (BCE), les métadonnées de marques (Wikidata) et un indice de prix sectoriel (Eurostat) sont
   ouverts et testés.
3. eBay est techniquement accessible, mais sa licence interdit de modéliser des prix à partir de ses contenus et
   soumet les prix moyens à un accord écrit. **Une clé API ne suffit donc pas pour alimenter CADRAN.**
4. La voie la plus réaliste est un accord direct avec un ou plusieurs vendeurs professionnels, qui fourniraient un
   export de leurs propres annonces. Le connecteur correspondant existe et est testé.

## Synthèse

| Source | Données | Coût | Prix par référence | Publication | Statut |
|---|---|---|---|---|---|
| BCE, taux de référence | Taux de change | Gratuit | Non | Oui, source citée | VALIDÉ |
| Wikidata | Marques, lignes de modèles | Gratuit | Non | Oui, CC0 | VALIDÉ |
| Eurostat, IPCH | Indice de prix « bijoux et montres » | Gratuit | Non, indice sectoriel | Oui, source citée | VALIDÉ |
| Flux de vendeur partenaire | Annonces du vendeur | À négocier | Oui, prix demandés | Selon l'accord | CONDITIONNEL |
| eBay Browse API | Annonces en cours | Gratuit | Oui, prix demandés | Non sans accord | CONDITIONNEL |
| WatchCharts API | Estimations, historique | Payant | Oui, estimations | Licence de distribution | CONDITIONNEL |
| The Watch API | Références, historique annoncé | 0 à 119 $/mois | Oui, selon l'éditeur | Usage non commercial | CONDITIONNEL |
| ALT/FNDATA (AWS Marketplace) | Résultats d'enchères | Payant | À confirmer | Contrat de l'éditeur | CONDITIONNEL |
| eBay Marketplace Insights | Ventes conclues | Accès restreint | Oui | Non | BLOQUÉ |
| Chrono24 | Annonces | Aucun accès officiel trouvé | Oui | Non | BLOQUÉ |
| Leboncoin, Vinted | Annonces | Aucun accès autorisé | Oui | Non | BLOQUÉ |
| Reddit (r/Watchexchange) | Annonces de particuliers | Sur approbation | Texte libre | Non | BLOQUÉ |
| WatchBase | Fiches techniques | Payant | Non | Non | REJETÉ |
| Jeux Kaggle issus de Chrono24 | Annonces extraites | Gratuit | Oui | Droits douteux | REJETÉ |

## A. eBay Developer API

### Browse API

| Critère | Constat |
|---|---|
| URL officielle | https://developer.ebay.com/api-docs/buy/browse/overview.html |
| Nature des données | Annonces actives : titre, prix, devise, état, options d'achat, pays, dates |
| Recherche | Mot-clé `q`, catégorie `category_ids` (31387 pour les montres-bracelets [T]), référence passée dans `q` |
| Identification | `itemId`, stable pendant la vie de l'annonce [H] |
| Pagination | `limit` et `offset`, 200 résultats par page et 10 000 au plus par requête [T] |
| Authentification | OAuth 2.0, jeton d'application (`client_credentials`) |
| Quotas | 5 000 appels par jour par défaut [T] ; valeur propre à chaque clé, consultable par l'API Developer Analytics [I] |
| Coût | Gratuit |
| Complexité technique | Moyenne |
| Fiabilité | Élevée pour l'annonce ; un prix demandé n'est pas un prix de vente |
| Actualisation | Quotidienne envisageable |
| Statut | **CONDITIONNEL** |

**Accès en production.** La page officielle indique que les Buy APIs sont réservées en production aux partenaires, sur
candidature, et sans garantie d'acceptation [V] :
https://developer.ebay.com/api-docs/buy/static/buy-requirements.html. Des développeurs signalent utiliser la Browse API
sans cette candidature [T] ; seule la réponse d'eBay fait foi. Le bac à sable est ouvert à tout compte développeur [V].

**Licence.** La page de la version en vigueur, mise à jour le 24 juin 2025 [I], refuse les clients automatisés. Les
clauses ci-dessous ont été lues dans la version officielle du 13 juin 2018 [V], et celles signalées [I] retrouvées dans
des extraits de la page actuelle.

| Clause | Portée pour CADRAN |
|---|---|
| Interdiction d'utiliser les contenus eBay, seuls ou combinés à d'autres, pour suggérer ou modéliser le prix d'objets mis en vente sur eBay (9.6) [V] [I] | Exclut les fourchettes de prix calculées à partir d'eBay |
| Accord écrit préalable pour tout usage permettant de déduire un prix de vente moyen par catégorie [V] [I] | Vise directement les médianes publiées |
| Annonce affichée vieille de 6 heures au plus, autres contenus de 24 heures au plus [V] [I] | Une actualisation quotidienne ne suffit pas pour afficher les annonces |
| Suppression d'un contenu dès qu'il n'est plus public sur eBay [V] | Interdit l'historique d'une annonce terminée |
| Copies intermédiaires supprimées dès qu'elles ne servent plus à l'usage autorisé [V] [I] | Conservation limitée à un jour dans CADRAN |

**Suivi d'une annonce dans le temps.** Techniquement possible grâce à `itemId`. Contractuellement, la conservation d'un
historique demande un accord.

**Données des vendeurs.** L'API expose un pseudonyme et une note. CADRAN n'en a pas besoin et les élimine à la lecture.

**Suppression de comptes.** eBay impose aux applications de production de s'abonner aux notifications de suppression de
compte, ou de déclarer qu'elles ne conservent aucune donnée eBay [I]. Un cas voisin de CADRAN (annonces publiques
conservées localement) n'a pas reçu de réponse claire sur le forum officiel [T]. Point à poser à eBay.

**Décision.** Le connecteur est développé et testé sur réponses simulées. Il reste fermé tant que des identifiants
n'existent pas et que `CADRAN_EBAY_USAGE_APPROVED` ne vaut pas `true`. Aucun appel réel n'a été effectué.

**Démarche.** Écrire à eBay Developers Support et à l'eBay Partner Network en posant quatre questions : le calcul de
médianes par référence est-il autorisé ? Pendant combien de temps conserver les observations ? Des statistiques agrégées
peuvent-elles être publiées ? L'exemption de notification s'applique-t-elle ?

### Marketplace Insights API (ventes conclues)

API à diffusion limitée, soumise à l'accord d'une équipe commerciale d'eBay [T]. La documentation renvoie vers une
page de connexion [V], et des demandes de développeurs indépendants ont été refusées [T]. L'ancienne Finding API, qui
exposait des ventes terminées, est retirée [T]. **Statut : BLOQUÉ.** CADRAN ne dispose donc d'aucun prix de vente conclue.

## B. WatchCharts

| Critère | Constat |
|---|---|
| URL officielle | https://watchcharts.com/api |
| Données | Estimation de prix par référence, historique, identifiants propres, caractéristiques |
| Coût | À partir de 99 $/mois facturés à l'année, puis 416,67 et 666,67 $/mois selon le volume [I] |
| Authentification | Clé API, abonnement requis [I] |
| Quotas | 1 requête par seconde ; 1 000 ou 3 000 crédits par jour selon la formule [I] |
| Usage interne | Compris dans chaque formule [I] |
| Affichage public | Licence de distribution, majorée de 50 % avec attribution et de 100 % sans [I] |
| Historique public | Un an au plus [I] |
| Interdits | Agrégation publique telle qu'un indice, service directement concurrent [I] |
| Stockage | Données et dérivés détruits à la fin de la licence [I] |
| Fiabilité | Bonne, mais il s'agit d'estimations de l'éditeur, dont la méthode n'est pas la nôtre |
| Complexité technique | Faible |
| Statut | **CONDITIONNEL** |

Le site refuse les clients automatisés (HTTP 403 [V]) ; les conditions ont été lues par extraits. La clause sur les
services concurrents peut viser CADRAN. WatchCharts n'est pas une dépendance du projet. Demander un devis et une
confirmation écrite avant tout abonnement.

## C. Chrono24

| Critère | Constat |
|---|---|
| URL officielle | https://www.chrono24.com |
| Données | Annonces de professionnels et de particuliers, prix demandés |
| API publique | Aucune trouvée |
| Flux partenaires | Import d'annonces **vers** Chrono24 pour les vendeurs [I] ; aucun flux sortant documenté |
| `robots.txt` | Accessible, bloque nommément de nombreux robots, dont Scrapy [V] |
| Accès automatisé | Défi anti-bot, HTTP 403 [V] |
| Conditions | Conditions générales non consultées. Les mentions légales de about.chrono24.com interdisent le stockage en base, la publication et la reproduction sans accord [I] |
| Fiabilité, complexité | Sans objet tant qu'aucun accès n'existe |
| Statut | **BLOQUÉ** |

Les extracteurs vendus par des tiers contournent la protection du site : ils sont exclus. Seule voie possible : une
demande de partenariat ou de licence adressée à Chrono24.

## D. Wikidata

| Critère | Constat |
|---|---|
| URL officielle | https://query.wikidata.org/sparql |
| Données obtenues | Cinq marques sur cinq : pays, année de fondation, siège, site ; 18 lignes de modèles ou produits [V] |
| Références commerciales | Quasi absentes : deux entités de référence précise repérées (Rolex Submariner 14060M, Seiko SKX007) [V] |
| Licence | CC0 pour les données structurées [V] : https://www.wikidata.org/wiki/Wikidata:Licensing |
| Authentification | Aucune ; User-Agent descriptif demandé [V] |
| Quotas | 60 secondes par requête, HTTP 429 au-delà des limites, délai indiqué par `Retry-After` [I] |
| Stockage, publication | Sans restriction |
| Actualisation | Quotidienne possible, mensuelle suffisante |
| Fiabilité | Correcte pour les marques, inégale pour les modèles (éditée par des bénévoles) |
| Complexité technique | Faible |
| Statut | **VALIDÉ** pour l'enrichissement, insuffisant pour bâtir le catalogue |

## E. Banque centrale européenne

| Critère | Constat |
|---|---|
| URL officielle | https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html |
| Fichier utilisé | `eurofxref-hist-90d.xml` |
| Données obtenues | 1 827 taux, 29 devises, 63 jours ouvrés du 30/09/2026 au 28/12/2026 [V] |
| Publication | Vers 16 h, chaque jour ouvré TARGET [V] |
| Conditions | Réutilisation avec exactitude et mention de la source ; information du public en cas de revente [V] |
| Limite d'usage | Taux publiés à titre d'information, déconseillés pour des transactions [V] |
| Authentification, coût | Aucun |
| Quotas | Aucun trouvé ; un appel par exécution |
| Fiabilité, complexité | Très élevée, faible |
| Statut | **VALIDÉ** |

## F. Autres sources

### Eurostat, indice des prix à la consommation harmonisé

Le poste « bijoux et montres » est disponible chaque mois par pays, sans authentification :
`https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/`. Requêtes testées [V] :

- jeu `prc_hicp_midx`, poste `CP1231`, France : 136,43 (octobre 2025), 137,29 (novembre), 138,62 (décembre), base 100
  en 2015. La série s'arrête en 2025 ;
- jeu `prc_hicp_minr`, qui la remplace, avec les postes `CP1321` et `CP13211`.

Réutilisation autorisée, y compris commerciale, avec mention de la source [V] :
https://ec.europa.eu/eurostat/web/main/help/copyright-notice. **Statut : VALIDÉ.** Cet indice mélange bijoux et montres,
et concerne le neuf : il donne un contexte, pas un prix de montre. Connecteur non développé, proposé en Phase 02.

### Flux de vendeurs partenaires

Un professionnel est propriétaire de ses propres annonces et peut en autoriser l'usage. Formats acceptés : CSV et JSON.
Chaque flux doit être accompagné d'un manifeste qui précise les droits accordés. **Statut : CONDITIONNEL** à la
signature d'un accord ; aucun partenaire à ce jour. À prévoir dans l'accord : stockage, durée, analyse des prix,
publication d'agrégats, droit de retrait.

### The Watch API

https://www.thewatchapi.com. Offre gratuite de 25 requêtes par jour et 3 résultats par requête, puis 19 à 119 $/mois ;
« historical prices » annoncé dans les formules affichées [V]. Conditions : usage personnel et non commercial, et une
clause interdisant l'accès automatisé au site, difficile à concilier avec une API [I]. Origine des prix non documentée.
**Statut : CONDITIONNEL.** Demander par écrit l'origine des prix et les droits de publication avant tout essai.

### WatchBase

https://watchbase.com. Flux de données payant, tarif public daté de 2017 [I]. Conditions lues [V] : usage personnel,
usage commercial interdit, extraction répétée et systématique interdite sans accord écrit, droit du producteur de base
de données invoqué. **Statut : REJETÉ** sans accord écrit.

### ALT/FNDATA

Environ 825 000 résultats d'enchères annoncés sur AWS Marketplace, prix avec commission convertis en dollars [I].
Présence des références et tarif non vérifiés. Ce serait la seule source de prix réellement payés de cet audit.
**Statut : CONDITIONNEL.**

### Jeux de données publics (Kaggle, GitHub, Hugging Face)

Plusieurs jeux existent, dont « Rolex on Chrono24 », affiché en CC0, et « Luxury Watch Listings » (284 491 annonces de
juillet 2023) [I]. Leurs auteurs indiquent les avoir extraits de Chrono24. Celui qui publie ne peut pas céder des droits
qu'il ne détient pas : l'étiquette CC0 ne protège pas CADRAN. **Statut : REJETÉ.** Aucun jeu académique sous licence
claire n'a été trouvé.

### Reddit, Leboncoin, Vinted

- Reddit : `robots.txt` interdit tout [V] ; l'API demande une approbation préalable et le stockage est encadré [T].
- Leboncoin : `robots.txt` interdit toute méthode automatique sans autorisation [V].
- Vinted : `robots.txt` interdit les agents automatisés [V].

**Statut : BLOQUÉ.**

### Sites des fabricants

Consultés pour vérifier les références du catalogue, au rythme d'une requête par seconde et avec un client identifié.

| Fabricant | Accès d'un client identifié | Méthode retenue |
|---|---|---|
| Tissot | HTTP 200 [V] | Lecture directe de 8 fiches |
| Seiko | HTTP 200, parfois sans caractéristiques [V] | Lecture directe de 9 fiches, extraits pour 2 |
| Rolex | HTTP 403 [V] | Extraits de moteur de recherche |
| Tudor | HTTP 403 [V] | Extraits de moteur de recherche |
| Omega | Aucune réponse en 40 secondes [V] | Extraits de moteur de recherche |

Seuls des faits techniques ont été relevés, pour 53 références : ni texte commercial, ni image, ni prix. Cette lecture
ponctuelle n'est pas un connecteur et ne doit pas en devenir un sans accord.

## Points à confirmer

| Question | Interlocuteur |
|---|---|
| Autorisation d'usage, durée de conservation, publication d'agrégats | eBay |
| Clause de concurrence, prix d'une licence de distribution | WatchCharts |
| Existence d'un accès partenaire en lecture | Chrono24 |
| Origine des prix, droits de publication | The Watch API |
| Présence des références, tarif | ALT/FNDATA |
| Accord pilote sur un export d'annonces | Vendeurs professionnels français |
