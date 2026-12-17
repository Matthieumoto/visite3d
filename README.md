# Visite 3D de maisons — MVP

Application web pour **visiter des maisons en 3D** dans le navigateur (agents immobiliers et acheteurs) : maquette orbitable,
vue éclatée par étages, plan, **visite à la première personne**, maison vide ou meublée, ambiances prédéfinies, changement de
couleurs/matériaux, fiche meuble avec **lien d'affiliation**. Les maisons sont modélisées dans **Blender** à partir des plans d'annonces,
exportées en `.glb` et affichées avec **Three.js**.

Stack : Vite · React 19 · TypeScript · three. Style « verre dépoli » façon Apple.

## Installation
```bash
git clone <url-du-depot> && cd visite3d
npm install
npm run dev          # http://localhost:5173
```
Prérequis : Node ≥ 20. Pour fabriquer des maisons : Blender ≥ 4.2 (voir `blender/README.md`).

## Parcourir l'appli
- `#/` accueil (présentation, hero 3D) · `#/biens` biens classés **par agent** · `#/bien/maison-temoin` la visite.
- En visite : *Maquette / Visite* (ZQSD ou WASD + souris, Maj pour courir, Échap pour revenir), *Normale / Éclatée / Plan*,
  *Meublée / Vide*, panneau **Ambiance** (styles), **Murs / Sols / Toiture**, **Niveaux**. Clic sur un meuble = fiche + variantes + lien affilié.
- Après une visite, le panneau « Autres biens » propose les biens du même agent / secteur (`properties.json`).

## Organisation
```
src/            code (pages/, ui/, three/ = viewer, types.ts, data.ts, config.ts = nom de marque)
public/data/    materials.json · furniture.json · presets.json · properties.json   (éditables sans recompiler)
public/models/  .glb des maisons          public/textures/  banque PBR (voir son README)
blender/        plan_to_house.py (plan JSON → maison), export_manual.py, plans/ (fiches plan)
scripts/        make-house, optimize-glb, validate-glb
docs/           ARCHITECTURE · CONVENTIONS (nommage Blender) · NOUVELLE_MAISON (recette) · ROADMAP
```

## Workflow Blender → web (résumé)
1. `blender/plans/<id>.json` d'après le plan de l'annonce (modèle : `maison-temoin.json`).
2. `npm run house -- blender/plans/<id>.json` → `public/models/<id>.glb` (compressé, validé).
3. Ajouter le bien à `public/data/properties.json` → `npm run dev`.
Détails : `docs/NOUVELLE_MAISON.md`. **Convention de nommage** (`level_0`, `wall_*`, `floor_*`, `roof_*`, `furniture_<id>`…) : `docs/CONVENTIONS.md`.

## Données évolutives
- `materials.json` : banque de matériaux (couleur, rugosité, textures PBR optionnelles) + palettes de murs.
- `furniture.json` : catalogue (id, nom, catégorie, `file`, dimensions, variantes de couleur, **`affiliateUrl`**, prix, marque).
- `presets.json` : styles (Moderne, Sobre, Chaleureux, Végétalisé, Bleu nuit…) = matériaux + variantes de meubles + plantes + lumière.
- `properties.json` : agents et biens (étages, pièces, surfaces/volumes, modèle 3D).

## Déploiement (sous-domaine ou sous-dossier)
```bash
npm run build        # -> dist/ (~2,5 Mo, base relative './')
```
Copier le contenu de `dist/` dans le dossier voulu du serveur (ex. `/var/www/site/visite3d/`). Aucune réécriture d'URL nécessaire (routage par `#`).
Les `.glb` et `public/data/*.json` peuvent être remplacés à chaud sans rebuild. Poids : viser < 5 Mo par maison.

## Mettre le dépôt sur GitHub et inviter Titox
```bash
cd ~/Downloads/visite3d
gh auth login                                   # une fois
gh repo create visite3d --private --source=. --push
gh api -X PUT repos/<ton-pseudo>/visite3d/collaborators/<pseudo-de-titox> -f permission=push
```
Sans `gh` : créer le dépôt vide sur github.com, puis `git remote add origin https://github.com/<ton-pseudo>/visite3d.git && git push -u origin main`,
et inviter Titox dans Settings → Collaborators.

## Collaboration Git
Branche `main` protégée à la main : travailler par branches (`feat/...`), pull requests, relecture par l'autre.
Ne pas committer : `node_modules/`, `dist/`, `*.blend`, `blender/exports/`.

## Licence des assets
Textures/modèles externes : privilégier **CC0** (Poly Haven, ambientCG, Kenney, Quaternius) et noter la source dans `docs/CREDITS.md` si ajoutés.
Les liens d'affiliation du catalogue sont des **exemples** (`example.com`).
