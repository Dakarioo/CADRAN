# Accessibilité

Objectif : WCAG 2.2, niveau AA. Les contrôles ci-dessous ont été exécutés ; ils ne valent pas une certification.

## Contrôles exécutés

| Contrôle | Portée | Résultat |
|---|---|---|
| axe-core, règles A, AA et bonnes pratiques | 9 pages en 1440 et 360 px, recherche ouverte, page 404, erreur de données | Aucune violation |
| Lighthouse, accessibilité | 5 pages, mobile et ordinateur | 100 |
| Contraste des textes | 8 couleurs sur les 2 fonds | 4,5:1 au moins |
| Contraste des graphiques | Bande sur fond clair | 3:1 au moins |
| Redistribution (1.4.10) | 320 px de large, 9 pages | Aucun défilement horizontal de la page |
| Espacement du texte (1.4.12) | 9 pages à 390 px | Rien ne dépasse |
| Clavier | Lien d'évitement, ordre, repère visible, dialogue, menu, liste de suggestions | Conforme aux scénarios |
| Élément visé non masqué (2.4.11) | Barre du comparateur sur téléphone | Jamais caché |
| Taille des cibles (2.5.8) | Boutons, champs, navigation | 24 px au moins ; 44 px pour les actions principales |
| Mouvement réduit | Accueil et changement de page | Aucune animation |

## Choix

- Une seule zone principale et un seul titre de niveau 1 par page. Après un changement de page, le focus va au contenu ; après
  un lien vers une section, à cette section.
- Chaque graphique est accompagné d'un tableau des mêmes valeurs. Le dessin est ignoré par les lecteurs d'écran.
- La recherche suit le modèle « combobox » : le focus reste dans le champ, les flèches parcourent les propositions, le nombre
  de résultats est annoncé.
- Le raccourci `/` se désactive dans la fenêtre de recherche (2.1.4).
- Le tableau du comparateur devient une suite de blocs sur téléphone et garde ses rôles de tableau.
- Les liens vers l'extérieur portent une flèche et la mention « site externe » pour les lecteurs d'écran.

## Non vérifié

- Lecture complète avec NVDA, JAWS ou VoiceOver. Les noms et les rôles sont contrôlés, pas l'écoute.
- Appareils réels : les largeurs de téléphone sont simulées.
- Essais avec des personnes handicapées.
- Dans Safari, la touche Tab ne s'arrête sur les liens que si l'utilisateur l'a demandé dans ses réglages.

Pour signaler un obstacle : [ouvrir un ticket](https://github.com/Dakarioo/CADRAN/issues).
