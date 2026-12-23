# Produire une nouvelle maison (recette rapide, ~15 min)

Objectif : annonce immobilière (photos + plan) → visite 3D en ligne. On modélise **toujours la maison vide d'abord**.

> Raccourci : la skill Claude `.claude/skills/nouvelle-maison` enchaîne toutes les étapes ci-dessous.

## 1. Collecter
- `npm run listing -- <url de l'annonce> --add` : prix, surfaces, tableau des pièces, photos HD dans `blender/listings/<ref>/`,
  et le bien ajouté à `properties.json` en statut « bientôt ».
- Le plan de l'annonce (image ou PDF) + le tableau des surfaces par pièce.
- La hauteur sous plafond (2,5 m par défaut) et le nombre de niveaux.
- Les photos (pour reconnaître fenêtres, escalier, style de toit).

## 2. Écrire la fiche plan `blender/plans/<id>.json`
Copier `blender/plans/maison-temoin.json` et adapter (schéma complet dans `blender/README.md`) :
`footprint` (contour extérieur, sens anti-horaire, en mètres), `edges` (ouvertures des murs extérieurs, numérotés dans l'ordre
du contour), `walls` (cloisons), `stairs`, `stairwell` (trémie), `rooms` (polygones pour surfaces/volumes). Les meubles viennent après, sur le site.

> **Astuce IA** : donner à Claude l'image du plan + `blender/plans/maison-temoin.json` + `blender/README.md` et demander :
> « Produis la fiche plan JSON de cette maison. Échelle : <une cote connue> ». Vérifier les cotes principales à la main.

Formes disponibles : murs courbes (`edgeArcs`, `arc` sur une cloison), fenêtres cintrées / œil-de-bœuf, toits `hip`/`gable`/`shed`/`flat`
en plusieurs parties, lucarnes, cheminées, auvents, annexes (garage à toit plat), escalier droit ou hélicoïdal, sous-sol.
Avec une image de plan : `"underlay"` (calage px/m) pour la superposer dans l'aperçu.

Puis : `npm run plan:check -- blender/plans/<id>.json` et ouvrir `blender/exports/<id>.plan.png` (cotes, ouvertures, surfaces vs annonce).

## 3. Générer, compresser, valider (une commande)
```bash
npm run house -- blender/plans/<id>.json      # -> public/models/<id>.glb
```
(Blender installé : fonctionne seul ; sinon `pip install bpy` avec Python 3.13, ou `BLENDER=/chemin/blender`.)
Le script fait aussi un rendu de contrôle (`blender/exports/<id>.preview.png`), une vignette `public/models/thumbs/<id>.jpg`, et recopie surfaces/volumes par pièce dans `properties.json`.

## 4. Retoucher dans Blender (optionnel, pour un rendu plus harmonieux)
`npm run house -- … ` ne produit pas de `.blend` ; lancer `python blender/plan_to_house.py plan.json out.glb --blend` pour obtenir
`blender/exports/<id>.blend`, l'ouvrir, sculpter (Bevel, Subdivision, Boolean, courbes pour arcs/escaliers tournants),
puis `blender/export_manual.py` (lint + export) et `npm run optimize:glb`.
Ne **jamais** renommer les objets sans respecter `docs/CONVENTIONS.md`.

## 5. Publier
1. Ajouter le bien dans `public/data/properties.json` (`model: "<id>.glb"`, `status: "ready"`, `agentId`, `sector`, `levels`).
2. `npm run dev` → `http://localhost:5173/#/bien/<id>` : vérifier orbite, étages, visite, meubles.
3. `npm run build` puis envoyer `dist/` sur le serveur (voir README, section Déploiement).

## 6. Donner la visite à l'agence
Sur le site, page « Les maisons », ouvrir « Mettre la visite dans une annonce ».

- **Le lien** : pour la case « visite virtuelle » de son logiciel ou d'un portail, un mail, un SMS. Marche partout.
- **Le code à coller** : une iframe, pour la page de son propre site. Si le cadre reste vide, son site bloque les cadres
  externes (règle CSP `frame-src`) : il faut y ajouter l'adresse des visites, ou se servir du lien.

Changer le site d'adresse change ces liens : choisir l'adresse définitive avant de les distribuer.

Sur c-claire.fr : ajouter la référence du bien, l'adresse et une image dans `content/visites-3d.json`.

## Mobilier
La maison sort vide de Blender. Les meubles vivent dans `public/data/layouts/<id>.json`.

1. Ouvrir la maison sur le site (`npm run dev`), la meubler avec le catalogue, choisir couleurs et ambiance.
2. Cliquer sur « Partager », copier le lien.
3. `npm run layout -- "<lien>"` : l'aménagement devient celui de la maison, pour tous les visiteurs.
4. Dans le fichier, mettre `"fixed": true` sur l'équipement vu sur les photos (évier, WC, douche, placards) :
   il reste en place quand on vide la maison. Écrire une raison (`why`) par meuble.
5. `npm test` vérifie portes, passages et murs.

Nouveau modèle de meuble : `blender/furniture/README.md`, puis `npm run furniture -- <id>` et `npm run shades`.
