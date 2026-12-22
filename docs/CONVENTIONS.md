# Conventions Blender → Three.js

Le site ne devine rien : il cherche des **noms**. Ce contrat tient en quatre fichiers, à changer ensemble :
`src/three/conventions.ts`, `docs/CONVENTIONS.md`, `scripts/validate-glb.mjs`, `blender/plan_to_house.py`.
`npm run validate:glb` vérifie une maison ; `npm run house` le lance tout seul.

## Repère et unités
- Mètres, échelle appliquée, origine au centre du rez-de-chaussée.
- Blender : **X droite, Y vers le fond, Z haut** ; la rue est du côté **-Y**. À l'export glTF, Y devient -Z.
- **UV en mètres** (1 unité = 1 m) : les textures gardent leur vraie taille. `plan_to_house.py` le fait seul ;
  à la main : *UV > Cube Projection, Cube Size = 1*.

## Hiérarchie
```
level_0                    rez-de-chaussée (level_1 = étage, level_-1 = sous-sol)
 ├─ floor_slab_0           dalle
 ├─ floor_room_sejour      sol d'une pièce
 ├─ wall_ext_0, wall_int_… murs, extérieurs et cloisons
 ├─ door_ch1               porte : nœud à la charnière
 │   ├─ door_ch1_leaf      battant
 │   ├─ door_ch1_glass     vitrage (facultatif)
 │   └─ door_ch1_handle    poignées
 ├─ window_sejour_rue      fenêtre
 │   └─ …_frame, …_glass, …_handle, …_appui, …_volets
 ├─ stairs_main, railing_main_escalier
 ├─ terrain_pelouse, terrain_terrasse…
 └─ spawn_start            départ de la visite ; sa rotation Z donne le regard (0° = vers le fond)
level_1
 └─ …, roof_main_front, roof_chimney_0…   le toit appartient au dernier niveau
```

## Noms d'objets
| Nom | Rôle |
|---|---|
| `level_N` | Niveau. Tout objet est rangé dedans. |
| `wall_*` | Mur : arrête le visiteur, porte les meubles muraux. |
| `wall_chambranle_<porte>`, `wall_plinth_N`, `wall_interrupteurs_N` | Encadrements, plinthes, interrupteurs. |
| `wall_gable_*`, `wall_soubassement`, `wall_dormer_*` | Pignons, bas de façade, lucarnes. |
| `floor_*` | Sol sur lequel on marche. `floor_room_<pièce>` se choisit pièce par pièce. |
| `ceiling_*` | Caché vu d'en haut, visible à pied. |
| `roof_*` | Tout ce qui se lève avec le toit : pans, gouttières, cheminée, auvent, consoles. |
| `door_<nom>` | Porte. Propriété `openDeg` : angle ouvert, le signe donne le sens. Double porte : `door_<nom>` et `door_<nom>_2`. |
| `door_garage_<nom>` + `_panel` | Porte de garage : le panneau monte. |
| `window_<nom>` + `_glass` | Fenêtre. La vitre arrête le visiteur, pas le soleil. |
| `stairs_*`, `railing_*` | Escalier (hauteur suivie marche par marche), garde-corps. |
| `terrain_*` | Sol extérieur. |
| `spawn_*` | Point de départ. |

Aucun meuble dans le fichier de la maison : `furniture_*` est refusé. Les meubles vivent dans
`public/data/layouts/<id>.json`, sinon le visiteur ne pourrait ni les déplacer ni les changer.

## Noms de matières
| Matière | Rôle |
|---|---|
| `wall_default@<pièce>`, `floor_default@<pièce>` | Mur ou sol d'une pièce : se peint seul. Sans `@` : partie qu'aucune pièce ne montre. |
| `facade_default` | Face extérieure des murs. Les ambiances n'y touchent pas. |
| `roof_default` | Couverture. |
| `door_wood`, `plinth_wood` | Portes intérieures, plinthes et encadrements. |
| `front_door_wood`, `garage_door`, `shutter_wood`, `frame_alu`, `stairs_wood` | Porte d'entrée, garage, volets, cadres de fenêtre, escalier. |
| `glass` | Vitre. |
| `lib_<nom>` | Matière commune, décrite dans `public/data/lib-materials.json`. |
| `tint_<nom>` | Meubles seulement : même matière, dont la couleur suit le coloris choisi. |

- Les pièces sont celles de `rooms` dans la fiche plan.
- Propriété `keepMaterial = 1` : l'objet garde sa matière, quoi que choisisse le visiteur.
- Aucune image dans le fichier de la maison : elles viennent de `public/textures/`.

## Meubles
Un modèle = `public/models/furniture/<id>.glb` et une entrée dans `public/data/furniture.json`.
Origine **au sol, au centre** ; face avant vers **-Y**. Règles complètes : `blender/furniture/README.md`.

## Budget
Maison : moins de 5 Mo et de 150 000 triangles, Draco activé, ni lumière ni caméra.
Meuble : 1 000 à 6 000 triangles (arbres jusqu'à 9 000).

Ne jamais lancer `gltf-transform` avec flatten, join ou prune sur une maison : la hiérarchie `level_N` disparaît.
