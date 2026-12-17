# Produire une nouvelle maison (recette rapide, ~15 min)

Objectif : annonce immobilière (photos + plan) → visite 3D en ligne. On modélise **toujours la maison vide d'abord**.

## 1. Collecter
- Le plan de l'annonce (image ou PDF) + le tableau des surfaces par pièce.
- La hauteur sous plafond (2,5 m par défaut) et le nombre de niveaux.
- Les photos (pour reconnaître fenêtres, escalier, style de toit).

## 2. Écrire la fiche plan `blender/plans/<id>.json`
Copier `blender/plans/maison-temoin.json` et adapter (schéma complet dans `blender/README.md`) :
`footprint` (contour extérieur, sens anti-horaire, en mètres), `edges` (ouvertures des murs extérieurs, numérotés dans l'ordre
du contour), `walls` (cloisons), `stairs`, `stairwell` (trémie), `rooms` (polygones pour surfaces/volumes), `furniture`.

> **Astuce IA** : donner à Claude l'image du plan + `blender/plans/maison-temoin.json` + `blender/README.md` et demander :
> « Produis la fiche plan JSON de cette maison. Échelle : <une cote connue> ». Vérifier les cotes principales à la main.

## 3. Générer, compresser, valider (une commande)
```bash
npm run house -- blender/plans/<id>.json      # -> public/models/<id>.glb
```
(Blender installé : fonctionne seul ; sinon `pip install bpy` avec Python 3.13, ou `BLENDER=/chemin/blender`.)
Le script écrit aussi `blender/exports/<id>.levels.json` : surfaces et volumes par pièce, à coller dans `properties.json`.

## 4. Retoucher dans Blender (optionnel, pour un rendu plus harmonieux)
`npm run house -- … ` ne produit pas de `.blend` ; lancer `python blender/plan_to_house.py plan.json out.glb --blend` pour obtenir
`blender/exports/<id>.blend`, l'ouvrir, sculpter (Bevel, Subdivision, Boolean, courbes pour arcs/escaliers tournants),
puis `blender/export_manual.py` (lint + export) et `npm run optimize:glb`.
Ne **jamais** renommer les objets sans respecter `docs/CONVENTIONS.md`.

## 5. Publier
1. Ajouter le bien dans `public/data/properties.json` (`model: "<id>.glb"`, `status: "ready"`, `agentId`, `sector`, `levels`).
2. `npm run dev` → `http://localhost:5173/#/bien/<id>` : vérifier orbite, étages, visite, meubles.
3. `npm run build` puis envoyer `dist/` sur le serveur (voir README, section Déploiement).

## Mobilier
- D'abord reproduire l'existant (photos) avec des meubles du catalogue (`furniture` dans la fiche).
- Nouveaux meubles : voir `docs/ROADMAP.md` (bibliothèque de modèles CC0 à intégrer : Kenney, Quaternius, Poly Haven).
