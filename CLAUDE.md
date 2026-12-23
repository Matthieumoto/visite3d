# Projet : visite 3D de maisons (Vite + React + TS + Three.js, pipeline Blender)

**Avant toute question ou tout code : lire `docs/TRAME.md`** (décisions prises, corrections faites, erreurs retenues,
questions déjà tranchées). Ne pas reposer une question qui y a sa réponse. Après chaque correction ou décision, y ajouter une ligne.

Lire ensuite : `docs/ARCHITECTURE.md`, `docs/CONVENTIONS.md`, `docs/NOUVELLE_MAISON.md`, `docs/ROADMAP.md`. Langue du projet : français.

## Commandes
- `npm run dev` / `npm run build` (tsc + vite) / `npm run typecheck` / `npm test` (vitest : règles de pose, collisions, partage, aménagement)
- `npm run house -- blender/plans/<id>.json` : plan JSON → Blender → GLB Draco → validation → plan léger → lumière intérieure (`--no-light`, `--no-preview` pour aller vite)
- `npm run light -- <id>` : lumière intérieure seule, quand un mur, une fenêtre ou une porte change
- `npm run layout -- "<lien partagé>"` : l'aménagement du lien devient celui de la maison (`public/data/layouts/<id>.json`)
- `npm run furniture -- <id ou motif>` : fabrique des meubles (`blender/furniture/README.md`), puis `npm run shades` pour leurs ombres au sol
- `npm run photos [-- <groupe>]` : images de l'accueil et vignettes des ambiances. `npm run build` avant et après
- `npm run optimize:glb -- f.glb` · `npm run validate:glb -- f.glb`
- `npm run build && npm run smoke -- --gpu` : visite dans un vrai navigateur, ordinateur et mobile 375 px (sans `--gpu` : rendu logiciel, lent)
- `npm run smoke:walk` : traverse chaque porte dans les deux sens, monte et descend l'escalier
- `npm run smoke:ui -- --gpu [--only souris|tactile|accueil|clavier|liens|visiteur|pannes|lent|moteur]` : 15 tailles d'écran, clavier, liens reçus, gestes d'un visiteur neuf, pannes, réseau lent
- `npm run plan:check -- blender/plans/<id>.json` : vérifie la fiche + aperçu PNG/SVG du plan (`blender/exports/<id>.plan.png`)
- `npm run listing -- <url annonce> [--add]` : récupère annonce, pièces, photos HD → `blender/listings/<ref>/`
- `npm run assets` : télécharge meubles + textures CC0 Poly Haven (`assets/sources.json`), à lancer sur un poste avec Internet
- `npm run houses` : régénère toutes les maisons de `blender/plans/`
- Procédure complète « nouvelle maison » : skill `.claude/skills/nouvelle-maison/SKILL.md`

## Règles
- Les **noms d'objets** du .glb sont un contrat (`src/three/conventions.ts` ⇄ `docs/CONVENTIONS.md` ⇄ `scripts/validate-glb.mjs` ⇄ `blender/plan_to_house.py`).
  Si on en change un, on met les quatre à jour.
- Ne jamais lancer `gltf-transform` avec flatten/join/prune : ça détruit la hiérarchie `level_N`.
- Données éditables dans `public/data/*.json` ; types dans `src/types.ts`.
- Test visuel sans GPU : Chrome headless `--use-angle=swiftshader` + puppeteer-core, `window.__viewer` pour piloter le viewer.
  Penser à `npm run build` avant (le preview sert `dist/`).
- Module pip `bpy` (Python 3.13) : `import bpy` AVANT `bmesh`/`mathutils`. Pas de Draco dedans.
- Ne pas versionner `.blend`, `node_modules`, `dist`, `blender/exports/`, `blender/listings/*/photos/`.
- Façade ≠ murs intérieurs : les faces extérieures des murs portent le matériau `facade_*` (slot 1), le viewer
  ne recolore que l'intérieur avec « Murs intérieurs ». Format de fiche : `blender/plans/plan.schema.json`.
