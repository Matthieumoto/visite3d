# Projet : visite 3D de maisons (Vite + React + TS + Three.js, pipeline Blender)

**Avant toute question ou tout code : lire `docs/TRAME.md`** (décisions prises, corrections faites, erreurs retenues,
questions déjà tranchées). Ne pas reposer une question qui y a sa réponse. Après chaque correction ou décision, y ajouter une ligne.

Lire ensuite : `docs/ARCHITECTURE.md`, `docs/CONVENTIONS.md`, `docs/NOUVELLE_MAISON.md`, `docs/ROADMAP.md`. Langue du projet : français.

## Commandes
- `npm run dev` / `npm run build` (tsc + vite) / `npm run typecheck`
- `npm run house -- blender/plans/<id>.json` : plan JSON → Blender → GLB Draco → validation (`public/models/<id>.glb`)
- `npm run optimize:glb -- f.glb` · `npm run validate:glb -- f.glb`
- `npm run build && npm run smoke [-- <id>]` : test navigateur sans GPU (desktop + mobile 375 px : collisions des 3 styles, actions sur les meubles, captures dans `blender/exports/smoke/`)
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
