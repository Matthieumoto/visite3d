# Suite possible

Ce qui est fait et décidé est dans [TRAME.md](TRAME.md). Ici, seulement ce qui reste, par ordre d'utilité.

## Pour la maison vm3562

1. Confirmer sur place ce que le plan ne dit pas (TRAME, partie 6) : sens des portes, volets, mur de l'évier, placards, terrain.
2. Essayer sur de vrais téléphones, pas seulement en émulation.

## Pour vendre le service

1. Une adresse de contact dans `src/config.ts` : le bouton « Nous écrire » apparaît alors sur l'accueil.
2. Une deuxième maison réelle, pour mesurer le temps de fabrication.
3. Une page par agent, avec ses biens et son secteur.
4. Une mesure d'audience respectueuse : pièces visitées, meubles choisis.

## Pour fabriquer plus vite

1. Lire les murs d'une image de plan automatiquement. Aujourd'hui la fiche s'écrit à la main et `plan:check` la superpose au plan.
2. Lancer les tests à chaque pull request, avant de publier.

## Limites connues

- Les surfaces par pièce viennent de la fiche plan, pas d'une mesure sur le modèle.
- Le mobilier et le jardin sont une proposition : la maison est vide sur les photos.
- La lumière intérieure est calculée maison vide : un grand meuble n'assombrit pas la pièce autour de lui.
