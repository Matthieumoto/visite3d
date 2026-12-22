# Architecture

```
Annonce (plan coté) ─► blender/plans/<id>.json ─► plan_to_house.py ─► public/models/<id>.glb
                                │                                          │
                                └─► export-plan.mjs ─► data/plans/<id>.json ─► bake-light.mjs ─► data/light/<id>.bin
blender/furniture/pieces/*.py ─► build.py ─► models/furniture/*.glb + data/furniture.json ─► bake-shades.mjs (ombres au sol)
Lien partagé ─► save-layout.mjs ─► data/layouts/<id>.json
                                             ▼
             src/pages/Visit.tsx  ─►  src/three/HouseViewer.ts  ◄─  src/layout/ (règles, état, partage)
```

Vite, React 19, TypeScript, three. Le viewer est une classe sans React : l'interface lui parle par des méthodes et des événements.

## Les trois couches

| Dossier | Rôle | Dépend de |
|---|---|---|
| `src/layout/` | Aménagement : état, historique, règles de pose, partage. Fonctions pures, coordonnées du plan en mètres. | rien |
| `src/three/` | Affichage : maison, meubles, marche, lumière. | `layout` |
| `src/ui/`, `src/pages/` | Interface. | les deux |

### `src/layout/`
- `state.ts` : l'aménagement en cours (`LayoutState` : ambiance, meubles déplacés, ajoutés, couleurs). Tout est immuable ;
  `history.ts` en garde les versions, `storage.ts` les enregistre dans le navigateur.
- `share.ts` : état ⇄ lien (compressé). `sanitize.ts` : tout ce qui vient d'un lien ou du navigateur passe par là.
- `level.ts` : murs, portes et pièces d'un étage, d'après `data/plans/<id>.json`.
- `placement.ts` : ce qui gêne un meuble. `snap.ts` : aimantation. `suggest.ts` : où proposer un nouveau meuble. `drag.ts` : glisser.
- `bodies.ts` : la boîte de chaque meuble ; `feet` = pieds d'un parasol ou d'un arbre, bras d'un canapé d'angle.

### `src/three/`
- `conventions.ts` : le seul endroit qui connaît les noms d'objets du `.glb` (miroir de [CONVENTIONS.md](CONVENTIONS.md)).
- `HouseViewer.ts` : assemble le tout. `house/` : surfaces et matières de la maison. `furniture/` et `FurnitureManager.ts` : meubles.
- `walk/` : marche. Les collisions se calculent sur les triangles de la maison découpés en tranches ; `doors.ts` ouvre et referme.
- `render/` : lumière intérieure précalculée (`lightVolume.ts`), lampes par pièce, soleil, ciel, miroirs, ombres de contact.

## Repères

| | X | Y | Z | Rotation |
|---|---|---|---|---|
| Plan, aménagement | droite | vers le jardin | haut | degrés, sens trigonométrique, 0 = face vers la rue |
| Three.js | x | -z | y | `rotation.y` en radians |

## Données (`public/data/`)

| Fichier | Contenu |
|---|---|
| `properties.json` | Agents et biens, matières de départ de chaque maison |
| `furniture.json` | Catalogue : dimensions, façon de tenir (`mount`), plateaux, variantes. **Écrit par `npm run furniture`** |
| `materials.json` | Matières et peintures proposées |
| `presets.json` | Ambiances et styles de meubles |
| `layouts/<id>.json` | Meubles de la maison, chacun avec sa raison (`why`). `fixed` = reste quand on vide la maison |
| `plans/`, `light/`, `shades.json` | Produits par les scripts, ne pas modifier |

## Déboguer

- `window.__viewer` dans la console, par exemple `__viewer.setView('exploded')`.
- Adresse : `?piece=sejour`, `?niveau=1`, `?toit=0`, `?meubles=0`, `?fps`.
