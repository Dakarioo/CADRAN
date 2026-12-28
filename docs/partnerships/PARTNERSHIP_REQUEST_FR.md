# Demande de partenariat à un vendeur (français)

Modèle à adapter et à envoyer par l'auteur du projet. **Aucun envoi n'a été effectué.** Remplacer les crochets, supprimer
les phrases qui ne s'appliquent pas. Version anglaise : [PARTNERSHIP_REQUEST_EN.md](PARTNERSHIP_REQUEST_EN.md).

## Message

**Objet : demande d'autorisation d'analyser vos annonces de montres, projet étudiant**

Bonjour,

Je m'appelle Antonin CAVORY--DUPUIS et j'étudie la Data Science. Je développe seul CADRAN, un projet indépendant
d'analyse de données sur le marché des montres. Son code est public : https://github.com/Dakarioo/CADRAN.

Je souhaite étudier des prix d'occasion réels, sans extraire d'informations d'un site sans autorisation. Je vous demande
donc si vous accepteriez de me fournir un export de vos annonces de montres, une fois ou à intervalle régulier.

**Informations utiles** : identifiant de l'annonce, titre, marque, référence, prix demandé, devise, état, date de mise en
ligne, et si possible le retrait ou la vente de l'annonce. Un fichier CSV ou JSON suffit. Je n'ai besoin d'aucune donnée
sur vos clients, vos marges ou vos fournisseurs, ni de vos photographies.

**Ce que j'en ferais, si vous l'acceptez :**

| Usage | Détail | Votre choix |
|---|---|---|
| Stockage | Base privée, accessible à moi seul | Oui / Non |
| Historisation | Conserver les prix successifs d'une annonce pendant [365] jours | Oui / Non / Autre durée |
| Analyse | Médianes et dispersion par référence, à partir de 5 annonces au moins | Oui / Non |
| Publication d'agrégats | Statistiques sans annonce identifiable, avec ou sans votre nom | Oui / Non |
| Publication d'une annonce ou d'un prix individuel | Non prévue | Non, sauf demande de votre part |
| Transmission du fichier à un tiers | Exclue | Non |

Vous pourriez retirer votre accord à tout moment : vos données seraient alors effacées, sauvegardes comprises.

Il s'agit d'un projet d'étude. Je ne peux donc vous promettre ni rémunération, ni visibilité, ni avantage commercial. Je
peux en revanche vous transmettre les analyses faites sur vos propres annonces.

Si le principe vous convient, une réponse écrite précisant les usages acceptés me suffit pour commencer. Un petit
échantillon permettrait de vérifier le format avant toute décision. Je reste disponible pour un échange.

Cordialement,

Antonin CAVORY--DUPUIS
[adresse électronique] | [téléphone, facultatif]

## Avant l'envoi

- Vérifier l'adresse sur le site du vendeur et nommer une page ou un service précis.
- Dire en une phrase pourquoi ce vendeur, par exemple son offre de montres d'occasion françaises.
- Noter la date et le canal dans [PARTNER_PROSPECTS.md](../data_sources/PARTNER_PROSPECTS.md).

## Après un accord

1. Conserver la réponse écrite hors du dépôt.
2. Créer `data/contracts/partner-<nom>.json` avec les seuls usages acceptés, une preuve `written_agreement`, et la date
   de fin s'il y en a une. Ce fichier est ignoré par Git.
3. Déposer l'export dans `data/inbox/`, puis lancer `uv run cadran run --only listings:partner-<nom>`.

Un point non traité dans la réponse reste `unknown`, donc refusé.
