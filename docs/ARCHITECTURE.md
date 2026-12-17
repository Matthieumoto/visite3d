# Architecture

```
Annonce (plan) ──► blender/plans/<id>.json ──► blender/plan_to_house.py ──► .glb ──► gltf-transform (Draco) ──► public/models/
                                                                                                                     │
public/data/*.json  (matériaux, meubles, styles, biens) ───────────────────────────────────────────────────────────────┤
                                                                                                                     ▼
                                                              src/three/HouseViewer.ts  ◄──  src/pages/Visit.tsx (UI React)
```

- **Vite + React 19 + TypeScript + three** (sans r3f : le viewer est une classe indépendante de React, plus simple à tester).
- `src/three/conventions.ts` : le *seul* endroit qui connaît les préfixes de noms (miroir de `docs/CONVENTIONS.md`).
- `src/three/HouseViewer.ts` : chargement GLB/Draco, indexation par noms, matériaux globaux (3 matériaux partagés wall/floor/roof),
  niveaux (masquage, vue éclatée animée, vue plan), orbite (OrbitControls) et visite à pied (clavier/souris/joystick, collisions par lancers de rayons,
  hauteur du sol par rayon vers le bas → marche les escaliers), sélection de meubles, presets.
- `src/three/demoHouse.ts` : maison procédurale de secours (accueil + dev sans Blender). Même structure que les .glb.
- `src/three/procedural.ts` : textures canvas (parquet, carrelage, crépi, tuiles, granit, béton, zinc) tant qu'il n'y a pas de textures PBR.
- Données : **tout ce qui change souvent est en JSON** (`public/data/`), rechargé sans recompiler.
- Routage par hash (`#/`, `#/biens`, `#/bien/<id>`) : aucune config serveur, marche dans un sous-dossier (`base: './'`).
- Style : `src/styles.css` (verre dépoli, variables CSS en tête de fichier).

Débogage : en page visite, `window.__viewer` expose le viewer (ex. `__viewer.setView('exploded')`).
