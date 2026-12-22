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
  `history.ts` en garde les versions, `storage.ts` les enregistre dans le navigateur, `session.ts` réunit les trois : une maison
  reçue par un lien y reste « à l'essai » (`draft`) tant que le visiteur ne l'a pas gardée.
- `share.ts` : état ⇄ lien (compressé). `sanitize.ts` : tout ce qui vient d'un lien ou du navigateur passe par là.
- `level.ts` : murs, portes et pièces d'un étage, d'après `data/plans/<id>.json`.
- `placement.ts` : ce qui gêne un meuble. `snap.ts` : aimantation. `drag.ts` : glisser.
- `spot.ts` : où va un meuble qu'on ajoute, et lequel il remplacerait faute de place ; `suggest.ts` cherche dans une pièce,
  `outside.ts` au jardin. Barrer une porte ne se propose jamais ; là où le visiteur le montre lui-même, c'est permis.
  `stance.ts` : à pied, où reculer pour voir en entier le grand meuble qu'on vient de poser.
- `refit.ts` : retrouver une place à chacun après un changement de style ou une maison remeublée. `publish.ts` : ce qui s'écrit dans `layouts/`.
- `catalog.ts` : recherche et familles. `words.ts` compare les mots (pluriels, féminins, une faute), `synonyms.ts` tient les listes :
  mots de tous les jours, couleurs, pluriels irréguliers. `aisles.ts` : les rayons d'une famille (« Assises » → canapés, fauteuils, chaises…),
  d'après l'emplacement (`slot`) et les mots-clés (`tags`) du meuble ; ce qui ne va nulle part se montre dans « Autres ».
- `bodies.ts` : la boîte de chaque meuble ; `feet` = pieds d'un parasol ou d'un arbre, bras d'un canapé d'angle.

### `src/three/`
- `conventions.ts` : le seul endroit qui connaît les noms d'objets du `.glb` (miroir de [CONVENTIONS.md](CONVENTIONS.md)).
- `HouseViewer.ts` : assemble le tout. `house/` : surfaces et matières de la maison. `furniture/` et `FurnitureManager.ts` : meubles.
- Ouverture : la maison et ses images (`house/files.ts`), puis les meubles, du plus en vue au moins en vue (`furniture/arrival.ts`,
  `queue.ts`), montrés par paquets (`display.ts`). La maison se montre dès que les grands objets en vue sont là (`useHouse.ts`).
- `walk/` : marche. Les collisions se calculent sur les triangles de la maison découpés en tranches ; `doors.ts` ouvre et referme ;
  `sidestep.ts` contourne les petits meubles.
- `onScreen.ts` : montrer un meuble qu'on vient d'ajouter, en tournant la tête à pied, en allant devant lui vu d'en haut.
- `render/` : lumière intérieure précalculée (`lightVolume.ts`), lampes par pièce, soleil, ciel, miroirs, ombres de contact ;
  le nombre de lumières et d'ombres ne change jamais : three.js referait tous ses programmes, image figée.

### `src/ui/visit/` et `src/pages/Visit.tsx`
- La scène occupe tout l'écran. Par-dessus, `.dessus` est une grille à zones nommées (`visit.css`) : ajouter un élément, c'est lui
  donner une zone, jamais une position libre. À droite (ou en bas) : `Rail.tsx`, ses onglets et son volet.
- Un message qui passe : `say()` (`Message.tsx`). Une question ou un problème qui dure : `LayoutNotice.tsx`.
- `placing.ts` et `wording.ts` : l'ajout d'un meuble et ce qu'on en dit. `leftOut.ts` : ce qui n'a pas retrouvé de place.
  `walkBack.ts` : où l'on revient avec « À pied ». `moment.ts` : l'heure, la saison et les lampes, dans l'adresse.
- Clavier : `useShortcuts.ts` d'en haut, `three/WalkKeys.ts` à pied. `focus.ts` dit où va le clavier quand un élément disparaît.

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
- Adresse : `?piece=sejour`, `?niveau=1`, `?toit=0`, `?meubles=0`, `?h=2-2230` (saison, heure et lampes, voir `moment.ts`), `?fps`.
