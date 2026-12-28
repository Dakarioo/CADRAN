# CADRAN : proposition d'essai à un vendeur de montres d'occasion

Document à joindre à une demande. Il ne vaut ni contrat ni engagement.

## Le projet en bref

CADRAN est un projet étudiant et indépendant, mené par une seule personne, Antonin CAVORY--DUPUIS. Il cherche à décrire
honnêtement les prix des montres : par référence, par état et dans le temps, sans mélanger un prix conseillé, un prix
demandé et un prix de vente. Le code est public : <https://github.com/Dakarioo/CADRAN>. Le projet n'a ni revenus, ni
clients, ni activité d'achat ou de vente de montres.

Il traite aujourd'hui environ 10 200 prix de montres neuves, tirés de sources ouvertes, et 305 résultats d'enchères. Il lui
manque des prix d'occasion ordinaires. CADRAN ne recopie pas les sites des vendeurs : il demande l'autorisation.

## Ce qui vous est demandé

**Un essai limité : un fichier de 200 à 500 montres, une seule fois.** Si le résultat vous convient, un envoi par semaine
pendant trois mois.

| Donnée | Pour quoi faire |
|---|---|
| Identifiant de l'annonce, titre, prix, devise | Suivre une même montre d'un envoi à l'autre |
| Marque et référence | Comparer des montres identiques |
| Prix demandé ou prix de vente | Ne jamais les confondre |
| État, année, boîte, papiers | Expliquer les écarts de prix |
| Date de mise en vente, date de vente si vous l'acceptez | Mesurer un délai de vente |

Un export CSV, JSON ou XML de votre boutique convient tel quel : CADRAN s'adapte à vos noms de colonnes.

**Ne sont pas demandés** : données sur vos clients, fournisseurs, marges, prix d'achat, stocks futurs ou photographies. Si
le fichier en contient, ces colonnes sont ignorées à la lecture et ne sont pas enregistrées.

## Ce que vous autorisez, point par point

Chaque usage se décide séparément : entourer une réponse par ligne. Une ligne sans réponse vaut refus.

| Usage | Votre choix |
|---|---|
| Conserver le fichier dans une base privée, pendant [365] jours | Oui / Non / Autre durée : |
| Suivre l'évolution d'un prix d'un envoi à l'autre | Oui / Non |
| Calculer des statistiques | Oui / Non |
| Publier des statistiques qui réunissent au moins cinq montres | Oui / Non / Après relecture |
| Citer votre nom comme source | Oui / Non |
| Publier une annonce ou un prix isolé | Non / Oui |
| Transmettre le fichier à un tiers | Non, dans tous les cas |

## Données individuelles et statistiques

Vos **données individuelles** (une montre, son prix) restent privées. Seules des **statistiques** peuvent être publiées, si
vous l'acceptez : « médiane de huit montres de référence X, prix demandés ». Sous cinq montres, rien n'est affiché.

Une statistique tirée d'un seul vendeur peut révéler sa politique de prix, même sans le nommer. Vous pouvez donc demander à
relire chaque publication, ou limiter l'usage à l'étude privée.

## Protection

- Vos fichiers ne sont jamais placés dans le dépôt public. Le programme les exclut, et refuse de déposer en ligne une base
  qui contient une source privée.
- Base privée, accessible à une seule personne. Sauvegardes chiffrées, supprimées au plus tard à la fin de la durée fixée.
- Les droits accordés sont inscrits dans un fichier que le programme relit avant chaque collecte, calcul et publication.
- Connexion chiffrée obligatoire si la base est un jour hébergée.

## Arrêter

Vous pouvez mettre fin à l'essai à tout moment, par un simple message et sans motif. Vos données sont alors effacées de la
base et des sauvegardes, et une confirmation écrite vous est envoyée. Les statistiques déjà publiées sont retirées si vous
le demandez.

## Ce que vous recevez

- Un rapport de qualité sur votre fichier : références illisibles, doublons, champs manquants, prix atypiques à vérifier.
- Les statistiques calculées sur vos propres montres.

## Ce qui n'est pas promis

Ni rémunération, ni visibilité, ni clients, ni avantage commercial. CADRAN n'annonce pas d'estimation de prix et ne
conseille aucun achat. Un éventuel usage commercial demanderait un nouvel accord.

## Étapes

| Étape | Votre part |
|---|---|
| 1. Réponse de principe | Un message |
| 2. Choix des usages | Le tableau ci-dessus, complété et daté |
| 3. Échantillon | Un fichier |
| 4. Rapport remis | Lecture |
| 5. Décision | Continuer, modifier ou arrêter |

Contact : [adresse électronique de l'auteur du projet]

## Annexe technique

Un exemple complet de contrat et de fichier, pour un fournisseur fictif, est dans [example/](example/README.md).
