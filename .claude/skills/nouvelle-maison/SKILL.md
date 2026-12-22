---
name: nouvelle-maison
description: Produit la visite 3D d'un bien immobilier depuis son annonce (URL), ses photos et son plan, avec le pipeline du dépôt (fiche JSON, Blender, viewer). À utiliser pour « modélise cette maison », « ajoute ce bien », « recale le plan », ou toute nouvelle annonce.
---

# Nouvelle maison : annonce → visite 3D (procédure rapide)

Objectif : une maison **vide d'abord**, fidèle aux volumes, en ~30 min de travail Claude. Tout passe par une fiche
`blender/plans/<id>.json` (schéma : `blender/plans/plan.schema.json`) ; Blender n'est jamais manipulé à la main.

## 1. Récupérer l'annonce (automatique)
```bash
npm run listing -- <url> --add        # -> blender/listings/<ref>/{listing.json, rooms.json, photos/}
```
Si l'hôte est bloqué ou la page protégée : demander la page enregistrée (.html) ou les photos, et lancer `npm run listing -- page.html --url=<url>`.
Lire `listing.json` (surface, niveaux, année) et **regarder les photos** (`Read` sur `photos/*.jpg`) :
façade (rue = -Y), nombre de niveaux réels, type de toit (2 pans / croupe / pignon en façade), cheminée, garage,
porche, matériaux (crépi, brique, tuiles), sol intérieur. ⚠ Les tableaux d'annonce mettent souvent tout au « RDC » : se fier aux photos.

## 2. Écrire la fiche plan
- Avec un **plan coté** (image) : le mettre dans `blender/plans/<id>/`, mesurer une cote connue en pixels, renseigner
  `underlay` (`pxPerMeter`, `originPx`) pour le superposer dans l'aperçu.
- **Sans plan** : reconstituer à partir de `rooms.json` (surfaces) + photos ; marquer `"source": {"confidence": "approx"}`
  et `modelConfidence: "approx"` dans `properties.json`.
- Partir de l'exemple le plus proche : `vm3562.json` (maison en L, pignon avant, garage intégré, auvent),
  `demo-formes.json` (courbes, croupe, lucarnes, annexe à toit plat, escalier hélicoïdal), `maison-temoin.json` (simple).
- Règles : contour **anti-horaire**, murs extérieurs = arêtes (`edges["i"]`, `at` = distance du début de l'arête au centre),
  cloisons `walls` avec `from/to` aux nus intérieurs, `rooms` avec `expectedArea` = surface de l'annonce, `look.colors` pour la vignette.
- Formes : `edgeArcs` (bow-window), `arc` (mur courbe), `shape: arch|round`, `roof` en liste avec `rect` par volume
  (pignon en façade = 2ᵉ gable `ridgeAxis: "y"`), `dormers`, `chimneys`, `annexes`, `canopies`, `stairs.type: spiral`,
  `groundLevel: 1` + `levels[0]` = sous-sol.

## 3. Vérifier la fiche (boucle courte, sans Blender)
```bash
npm run plan:check -- blender/plans/<id>.json   # erreurs + écarts de surface + blender/exports/<id>.plan.png
```
Ouvrir le PNG (`Read`) : murs/ouvertures/pièces alignés sur le plan (ou cohérents avec les photos), numéros d'arêtes,
écarts < 15 % avec l'annonce. Corriger et relancer jusqu'à « ✔ Fiche cohérente ».

## 4. Générer
```bash
npm run house -- blender/plans/<id>.json   # Blender -> GLB Draco -> validation -> vignette -> surfaces dans properties.json
```
Regarder `blender/exports/<id>.png` et comparer à la photo de façade (proportions, toit, ouvertures). Itérer sur la fiche.
Sans Blender installé : `pip install bpy` (Python 3.13).

## 5. Publier dans le site
`public/data/properties.json` : `model: "<id>.glb"`, `status: "ready"`, `agentId`, `sector`, `look` (ids de `materials.json` :
façade, toit, sol, murs actuels). Puis `npm run build` et contrôle visuel (Chrome headless + puppeteer-core, voir CLAUDE.md) :
`#/bien/<id>`, `#/bien/<id>?niveau=0` (maison de poupée), mode Visite.

## 6. Meubler
La maison sort vide de Blender. Meubler sur le site, « Partager », puis `npm run layout -- "<lien>"` écrit
`public/data/layouts/<id>.json`. Équipement vu sur les photos : `"fixed": true`. Une raison (`why`) par meuble.
Règles de place : jamais devant une porte ni dans un passage, 80 à 90 cm de circulation. `npm test` les vérifie.
Nouveau modèle : `blender/furniture/README.md`, puis `npm run furniture -- <id>` et `npm run shades`.

## Pièges connus
- `gltf-transform` : jamais flatten/join/prune sur la maison (hiérarchie `level_N`).
- Façade vs intérieur : les faces extérieures des murs ont le matériau `facade_default` ; ne pas le renommer.
- Les ambiances du viewer ne changent que l'intérieur ; l'aspect réel du bien vient de `look`.
