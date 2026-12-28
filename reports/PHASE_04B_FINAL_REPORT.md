# CADRAN, rapport de la Phase 04B

Site public L'Observatoire, données réelles et publication sur GitHub Pages. 28 décembre 2026.

## 1. Résumé exécutif

CADRAN dispose d'un site : accueil, catalogue de 219 références vérifiées, une fiche par montre, analyses, comparateur et
méthode. Il reprend la direction L'Observatoire de la Phase 04A et n'affiche que des données réelles sous licence ouverte.

| Question | Réponse |
|---|---|
| Le site est-il en ligne ? | Publication préparée ; contrôle du site public à faire |
| Se met-il à jour seul ? | Après chaque collecte quotidienne réussie. Enchaînement à prouver sur GitHub. |
| Que montre-t-il ? | 10 533 montres avec un prix, dont 161 du catalogue vérifié, dans trois sources ouvertes |
| Que ne montre-t-il pas ? | Aucun prix d'occasion courant et aucune évolution : ces données n'existent pas encore |
| Est-il accessible ? | Aucune violation détectée par axe-core ; lecture avec un lecteur d'écran non essayée |

Trois points attendent une décision de l'auteur : contacter les vendeurs, ouvrir la base distante, conserver les sauvegardes
hors du poste.

## 2. Objectifs

| Objectif | Résultat |
|---|---|
| Six pages en React, TypeScript et Vite | Atteint ; mentions légales et page 404 en plus |
| Reprise fidèle de L'Observatoire | Atteint, mesuré en section 24 |
| Données réelles, provenance, licences | Atteint |
| Actualisation automatique sans fausse réussite | Développée ; preuve en section 18 |
| Publication sur GitHub Pages | Voir section 29 |
| WCAG 2.2 AA | Contrôles automatiques réussis ; écoute non vérifiée |
| Lighthouse : performance 90, accessibilité 95 au moins | Atteint, section 22 |

## 3. Audit de Phase 04A

| Élément trouvé | Décision |
|---|---|
| Système visuel : couleurs, polices, grille, composants | Repris |
| Six écrans de la direction 02 | Repris, puis complétés |
| Navigation par `#`, données importées dans le code | Remplacées : adresses réelles, données chargées et contrôlées |
| Comparateur du laboratoire | Il compare des identités visuelles, pas des montres : page à écrire |
| Aucun état d'erreur, aucune page 404, aucun menu mobile | À écrire |
| Prototypes et rapports | Conservés. Une seule phrase ajoutée à `identite/README.md` pour dire quelle direction a été retenue |

## 4. Identité L'Observatoire retenue

Bulletin imprimé : fond clair, encre bleu nuit, bordeaux pour le signal, bleu acier pour les données. Titres en Source Serif 4,
texte en IBM Plex Sans, références en IBM Plex Mono. Filets et colonnes structurent la page ; aucune ombre, aucune carte.
Aucune photographie de montre n'est utilisée, car aucun droit n'est établi.

## 5. Architecture React

React 19, React Router, TypeScript strict, Vite. Chaque adresse est écrite en HTML à la construction, puis reprise par React
dans le navigateur. Les adresses directes répondent 200 et la page se lit sans JavaScript.

ECharts n'a pas été retenu. Les graphiques prolongent en HTML et SVG ceux du prototype : dessin identique, tableau de valeurs
pour chacun, aucune dépendance. Contrepartie : un nouveau type de graphique demande d'écrire un composant.

Détail : [FRONTEND_ARCHITECTURE.md](../docs/web/FRONTEND_ARCHITECTURE.md).

## 6. Réutilisation des prototypes

| Repris | Réécrit |
|---|---|
| Couleurs, échelle typographique, grille, filets, boutons | Chargement et validation des données |
| Marque, lignes du catalogue, bandes entre quartiles, schéma de diamètre | Catalogue, recherche, fiche, comparateur, méthode |
| Durées et courbes d'animation | Navigation, focus, états |

Les trois polices et les icônes viennent des mêmes paquets, sous licence libre, et sont servies par le site.

## 7. Design system

Onze couleurs, sept feuilles de style, composants communs : figure, ligne de montre, prix avec sa nature, sélection, états,
dialogue. Un test compare les couleurs à celles du prototype et vérifie les contrastes.
[DESIGN_IMPLEMENTATION.md](../docs/web/DESIGN_IMPLEMENTATION.md).

## 8. Pages développées

| Page | Adresse | Contenu |
|---|---|---|
| Accueil | `/` | Chiffres du relevé, distribution par marque, montres, méthode en bref |
| Explorer | `/explorer` | Recherche, quatre filtres, tri, pagination |
| Fiche | `/montres/<id>`, 219 pages | Caractéristiques, prix, écart entre sources, historique, exports |
| Marché | `/marche` | Marques, catégories, pays, répartition, écarts, couverture, ventes |
| Comparer | `/comparer` | Deux à quatre montres |
| Méthodologie | `/methodologie` | Calculs, sources, droits, dates, ce que CADRAN ne mesure pas encore |
| Mentions légales | `/mentions-legales` | Éditeur, hébergeur, données personnelles, licences |
| 404 | toute autre adresse | Recherche et liens utiles |

## 9. Fonctionnalités réellement disponibles

« Données réelles » signifie : vérifié avec l'instantané du 28 décembre 2026.

| Fonctionnalité | Développée | Testée localement | Données réelles | Déployée |
|---|---|---|---|---|
| Accueil, catalogue, filtres, tri | Oui | Oui | Oui | À contrôler |
| Recherche par marque, modèle, référence | Oui | Oui | Oui | À contrôler |
| Fiche montre et exports | Oui | Oui | Oui | À contrôler |
| Comparateur | Oui | Oui | Oui | À contrôler |
| Analyses par marque, catégorie, pays | Oui | Oui | Oui | À contrôler |
| Bandeau « Relevé ancien » | Oui | Oui, date simulée | Sans objet aujourd'hui | À contrôler |
| Évolution d'un prix ou d'une médiane | Oui | Oui, séries d'essai | **Non disponible** : historique insuffisant | État vide |
| Indice à composition constante | Oui | Oui, séries d'essai | **Non disponible** : même raison | État vide |
| Prix d'occasion courant | Non | Non | **Non disponible** : aucun accord de vendeur | État vide |
| Estimation, annonces atypiques, comptes, alertes | Non | Non | Non | Non |

## 10. Navigation

Cinq entrées, menu replié sur téléphone, recherche générale par bouton ou touche `/`, fil d'Ariane, bouton retour du navigateur,
page 404 avec un vrai statut 404. Le titre, le défilement et le focus suivent chaque changement de page.

## 11. Catalogue

219 références vérifiées, 161 avec un prix. Recherche par marque, modèle ou référence, puis quatre filtres :
marque, prix disponible, mouvement et diamètre. Aucun filtre par catégorie : le catalogue vérifié n'a pas ce champ. Les choix
sont dans l'adresse, donc partageables. Trier par prix impose une nature de prix : un tarif conseillé
et une offre de commerçant ne se classent pas ensemble. Les 627 références candidates sont comptées, jamais présentées comme vérifiées.

## 12. Fiches montres

Chaque prix porte sa nature, sa source, sa date et un lien. Un champ absent est nommé. L'écart entre prix conseillé et prix
affiché apparaît pour 11 montres. L'évolution demande deux relevés espacés de 30 jours ; d'ici là la fiche écrit
« Historique insuffisant pour présenter une évolution fiable. »

## 13. Comparateur

Deux à quatre montres, choisies depuis le catalogue, une fiche ou la page elle-même. L'écart de prix n'est calculé qu'entre
prix de même nature et de même source. Sinon la page dit pourquoi il ne l'est pas. Aucun classement ni conseil d'achat.

## 14. Analyses de marché

Chaque source reste séparée. Un groupe de moins de cinq montres n'a pas de statistique. Cinq figures : distribution par
marque, catégorie ou pays, répartition des prix des références vérifiées, évolution, écarts entre sources, couverture. L'évolution
attend l'historique.

## 15. Méthodologie

La page explique les natures de prix, la médiane et les quartiles, le rapprochement, les seuils et la conversion en euros. Elle
donne pour chaque source la licence, le lien, la date et la couverture, puis les sources fermées et leur raison. La section « Ce
que CADRAN ne mesure pas encore » liste les manques.

## 16. Intégration des données

Les exports 2.0 du moteur sont validés contre leurs schémas, contrôlés, puis copiés sans modification. Le navigateur valide de
nouveau chaque fichier. Trois dates sont distinguées : relevé, calcul, publication. Aucun prix ni volume n'est écrit dans le code.
[DATA_INTEGRATION.md](../docs/web/DATA_INTEGRATION.md).

## 17. Gestion des licences

| Contrôle | Effet |
|---|---|
| Contrat de chaque source relu avant publication | Une source non accordée, expirée ou à la licence modifiée arrête la publication |
| Attribution | Bas de page, méthode, mentions légales et exports |
| Données synthétiques | Refusées par la préparation et par le navigateur |
| Bibliothèques et polices | Licences réunies dans `LICENCES.txt` |

Les contrats de `data/contracts` n'ont pas été modifiés.

## 18. Automatisation

Le workflow « Publication du site » part après une actualisation quotidienne réussie, après un changement du site, ou à la main.
Il choisit le relevé valide le plus récent, teste, construit, publie, puis relit le site public. Une collecte en échec ne publie rien
et l'ancien site garde sa date.

À contrôler après la première publication.

L'historique n'est pas durable en ligne : aucune base distante n'est en service. Le site le dit.

## 19. GitHub Pages

Source « GitHub Actions », sans branche `gh-pages`, sans commit de données. Seul le travail de mise en ligne reçoit
`pages: write` et `id-token: write` ; il n'exécute aucun code du dépôt. Actions épinglées par empreinte.
[GITHUB_PAGES_DEPLOYMENT.md](../docs/web/GITHUB_PAGES_DEPLOYMENT.md).

## 20. Responsive

Contrôlé à 320, 360, 390, 768, 1024 et 1440 px : aucune page ne défile horizontalement. Sur téléphone, le menu et les filtres se
replient, le comparateur devient une suite de blocs. Largeurs simulées ; aucun appareil réel n'a été utilisé.

## 21. Accessibilité

| Contrôle | Résultat |
|---|---|
| axe-core, 9 pages en deux largeurs, recherche ouverte, 404, erreur | Aucune violation |
| Clavier, focus, cibles, espacement du texte, mouvement réduit | Scénarios réussis |
| Contrastes | 4,5:1 au moins pour le texte |
| Lecteur d'écran écouté par une personne | **Non vérifié** |

Ces contrôles ne valent pas une déclaration de conformité. [ACCESSIBILITY.md](../docs/web/ACCESSIBILITY.md).

## 22. Performance

Lighthouse 13.9.1, un essai par page. Profil mobile : 150 ms d'aller-retour, 1,6 Mbit/s, processeur ralenti quatre fois.

**Construction de production servie en local**

| Page | Mobile | Ordinateur | LCP mobile | Blocage mobile | Poids |
|---|---|---|---|---|---|
| Accueil | 100 | 100 | 0,76 s | 62 ms | 244 Kio |
| Explorer | 98 | 100 | 0,75 s | 160 ms | 231 Kio |
| Fiche | 100 | 100 | 0,75 s | 40 ms | 235 Kio |
| Marché | 100 | 100 | 0,75 s | 88 ms | 259 Kio |
| Méthodologie | 100 | 100 | 0,75 s | 53 ms | 238 Kio |

Accessibilité, bonnes pratiques et référencement : 100 sur les dix mesures. Décalage de mise en page : 0.
[Mesures](phase_04b/lighthouse/local.json).

**Site en ligne** : à mesurer après la première publication.

## 23. Tests

| Suite | Résultat |
|---|---|
| Unitaires et intégration du site | 165 réussis |
| Scénarios Chromium, ordinateur et téléphone | 36 réussis sur 36 |
| Scénarios Firefox | 34 sur 34 |
| Scénarios WebKit et iPhone simulé | 35 sur 36 : dans Safari, Tab ignore les liens par défaut |
| Python hors ligne | 510 réussis, dont 3 nouveaux sur la publication |
| Types, style, schémas, construction | Réussis |
| Dépendances du site | Aucune vulnérabilité connue (`npm audit`) |

Les scénarios Firefox et WebKit ont été exécutés avant deux corrections mineures du menu et du chargement ; Chromium après.
[TESTING.md](../docs/web/TESTING.md).

## 24. Contrôle visuel

Styles calculés de 20 éléments comparés au prototype à 1440 px : 164 valeurs identiques sur 180. Les écarts viennent des polices
de secours (12), d'un interligne et d'un titre réduit pour tenir sur une ligne.

Captures côte à côte, prototype à gauche : [accueil](phase_04b/captures/comparaison-accueil.png),
[catalogue](phase_04b/captures/comparaison-explorer.png), [fiche](phase_04b/captures/comparaison-fiche.png),
[marché](phase_04b/captures/comparaison-marche.png), [méthode](phase_04b/captures/comparaison-methode.png).
Le [dossier](phase_04b/captures) contient aussi six pages en 1440 et 390 px.

## 25. Limites

- Les prix portent sur du neuf, ou sur des ventes d'au moins 250 000 dollars.
- Aucune des 34 références Rolex, Omega et Tudor n'a de prix.
- Les variations, l'indice et les courbes attendent plusieurs semaines de relevés.
- Un contrat qui expirerait pendant une panne de la collecte resterait affiché jusqu'à la publication suivante. Aucun contrat n'a
  de date d'expiration aujourd'hui.
- GitHub Pages n'accepte pas d'en-têtes de sécurité. La politique de contenu est dans la page ; l'affichage dans un cadre tiers ne
  peut pas être interdit.
- Le téléphone de l'hébergeur manque aux mentions légales : les pages officielles de GitHub consultées n'en donnent pas. Le lien de
  contact est donné à la place. À faire valider si le site devient professionnel.

## 26. Problèmes corrigés

| Problème | Correction |
|---|---|
| Une fiche affichait « Référence introuvable » malgré une adresse valide | L'identifiant vient de la route reconnue ; la construction refuse une page vide |
| Page bloquée sur « Chargement » selon l'ordre d'arrivée des fichiers | L'état affiché décide du rendu ; un test échoue avec l'ancien code |
| −25,1 % affiché au lieu de −25,2 % | Arrondi décimal unique, comme le moteur |
| Lien vers une section d'une autre page sans effet | Défilement et focus une fois la page prête |
| Menu mobile non fermé par Échap dans Safari | Écoute au niveau de la fenêtre |
| Références coupées, comparateur illisible à trois montres sur téléphone | Mise en page propre aux petits écrans |
| Données préchargées deux fois dans WebKit | Préchargement retiré |

## 27. Dette technique

| Point | Effet | Suite |
|---|---|---|
| Le site publie le catalogue vérifié seulement | Les 10 372 autres montres avec prix ne figurent que dans les agrégats | Vérifier les candidates |
| Pas de comparaison automatique d'images | Une régression visuelle demande un regard | À étudier avec des données figées |
| Fichier principal de 294 ko, 94 ko compressé | React et le routeur | Sans gêne mesurée |
| Relevés transmis par artefact | Durée de 30 jours | Base distante |
| 7,5 Mo de pages prérendues | Croît avec le catalogue | Sans effet avant plusieurs milliers de fiches |

## 28. Statut GitHub

À contrôler après la première publication.

## 29. URL publique vérifiée

Adresse prévue : <https://dakarioo.github.io/CADRAN/>. À contrôler après la première publication.

## 30. Recommandations pour la Phase 05

1. **Obtenir un premier flux d'occasion.** Trois messages sont prêts depuis la Phase 03 et n'ont pas été envoyés. C'est ce qui
   manque le plus au site.
2. **Ouvrir la base distante** pour un historique durable, puis vérifier deux exécutions de suite.
3. **Vérifier les références candidates**, Casio et Timex d'abord : elles ont déjà un prix.
4. **Relire les courbes** avec de vraies séries quand les seuils seront atteints : mi-janvier 2027 au plus tôt pour une montre, fin
   janvier pour une médiane, si les relevés se suivent. Elles s'afficheront seules.
5. **Faire essayer le site** : une personne qui utilise un lecteur d'écran, et un téléphone réel.

Ni estimation, ni annonces atypiques avant d'avoir de l'occasion : les données actuelles ne le permettent pas.
