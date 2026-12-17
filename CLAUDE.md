# Projet : visite 3D de maisons (Vite + React + TS + Three.js, pipeline Blender)

Lire d'abord : `docs/ARCHITECTURE.md`, `docs/CONVENTIONS.md`, `docs/NOUVELLE_MAISON.md`, `docs/ROADMAP.md`. Langue du projet : français.

## Commandes
- `npm run dev` / `npm run build` (tsc + vite) / `npm run typecheck`
- `npm run house -- blender/plans/<id>.json` : plan JSON → Blender → GLB Draco → validation (`public/models/<id>.glb`)
- `npm run optimize:glb -- f.glb` · `npm run validate:glb -- f.glb`

## Règles
- Les **noms d'objets** du .glb sont un contrat (`src/three/conventions.ts` ⇄ `docs/CONVENTIONS.md` ⇄ `scripts/validate-glb.mjs` ⇄ `blender/plan_to_house.py`).
  Si on en change un, on met les quatre à jour.
- Ne jamais lancer `gltf-transform` avec flatten/join/prune : ça détruit la hiérarchie `level_N`.
- Données éditables dans `public/data/*.json` ; types dans `src/types.ts`.
- Test visuel sans GPU : Chrome headless `--use-angle=swiftshader` + puppeteer-core, `window.__viewer` pour piloter le viewer.
  Penser à `npm run build` avant (le preview sert `dist/`).
- Module pip `bpy` (Python 3.13) : `import bpy` AVANT `bmesh`/`mathutils`. Pas de Draco dedans.
- Ne pas versionner `.blend`, `node_modules`, `dist`, `blender/exports/`.
