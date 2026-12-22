# Conventions Blender → Three.js

Le viewer (`src/three/`) ne « devine » rien : il cherche des **noms**. Respecter ces règles = tout marche
automatiquement (étages, matériaux, meubles, visite à pied). `npm run validate:glb` vérifie le fichier.

## Repère et unités
- Mètres, échelle appliquée (`Ctrl+A > Scale`), origine de la maison au centre du rez-de-chaussée.
- Blender : **X droite, Y vers le fond, Z haut**. La **façade** est du côté **-Y** (c'est ce que montre la vue Face, pavé num. 1).
  À l'export glTF (Y-up) : Y Blender → -Z Three.js.
- **UV en mètres** (1 unité UV = 1 m) : `plan_to_house.py` le fait seul ; à la main, *UV > Cube Projection, Cube Size = 1*.

## Hiérarchie
```
level_0            (Empty, parent de tout ce qui est au RDC)
 ├─ floor_slab_0, wall_ext_0, wall_int_salon, window_cuisine/…, door_entree/…, stairs_main, furniture_sofa_01 …
level_1            (Empty — étage)
 ├─ floor_slab_1, wall_*, roof_front, roof_back, wall_gable_a …   ← le toit appartient au DERNIER niveau
terrain_pad        (socle, ignoré pour le cadrage et la physique de plafond)
spawn_start        (Empty : point de départ de la visite ; sa rotation Z = direction du regard, 0° = vers le fond)
```
> Note : l'énoncé initial citait `floor_0` pour un étage. Un étage s'appelle **`level_0`, `level_1`…** ; le préfixe `floor_` désigne un **sol**.

## Préfixes (nom de l'objet, ou d'un de ses parents)
| Préfixe | Rôle dans le viewer |
|---|---|
| `wall_*` | matériau **murs intérieurs** remplacé par le choix de l'utilisateur ; collision en visite à pied. Les faces dont le matériau s'appelle `facade*` reçoivent le matériau **Façade** (choix séparé) |
| `roof_chimney_*`, `roof_consoles_*` | cheminée, consoles de l’auvent : ils se lèvent et se cachent avec le toit |
| `wall_dormer_*` | joues de lucarne (façade) |
| `floor_*` | matériau **sols** remplacé ; sol marchable |
| `ceiling_*` | masqués en vue extérieure (pour voir l'intérieur d'en haut), visibles en visite |
| `roof_*` | matériau **toiture** remplacé ; bouton « Toit / Sans toit » ; masqué quand on choisit un niveau (barre des niveaux) |
| `roof_canopy_*` | auvent / marquise (traité comme toiture) |
| `door_*` | porte battante : nœud racine à la charnière (prop. `openDeg`), enfant `door_*_leaf` ; clic ou touche E pour ouvrir / fermer, le vantail bloque le passage ; `door_garage_*` porte sectionnelle |
| `window_*` | cadre + vitre (la vitre bloque, transparente) |
| `stairs_*` | marchable (le viewer suit la hauteur des marches) |
| `railing_*` | garde-corps, bloque |
| `furniture_<id>` | meuble **cliquable**, masqué par le bouton « Vide/Meublée » |
| `terrain_*` | sol extérieur marchable |
| `spawn_*` | point de départ |

Pour garder le matériau Blender d'un objet `wall_/floor_/roof_` : propriété personnalisée **`keepMaterial = 1`**.

## Niveaux et sous-sol
`level_0` = rez-de-chaussée, `level_-1` = sous-sol (fiche : `"groundLevel": 1` si le premier niveau listé est enterré),
`level_1` = étage. La barre des niveaux du viewer affiche « niveau N et en dessous » et masque toit/étages au-dessus ;
pour un niveau enterré le terrain est masqué aussi. URL : `#/bien/<id>?niveau=0&toit=0&meubles=0`.

## Meubles
- Nom : `furniture_<id>` où `<id>` est un id de `public/data/furniture.json`. Les copies (`.001` → `001` après export) sont acceptées.
- Propriété personnalisée recommandée : **`furnitureId`** = l'id exact (ex. `sofa_01`) — prioritaire sur le nom.
- Origine de l'objet **au sol, au centre**. Face avant = **-Y**, tête de lit/dossier = +Y.
- Les matériaux dont le nom commence par **`tint`** (ex. `tint_body`) sont recolorés par la variante choisie.
- Les plantes (`category: "plant"` dans le catalogue) se masquent avec le switch « Plantes ».
- Affiliation : `affiliateUrl`, `price`, `brand`… sont dans le catalogue, jamais dans le .glb.

## Matériaux
- Export glTF = Principled BSDF. Noms utiles : `glass` (transparent), `tint_*` (meubles recolorables).
- Pas de texture dans le .glb pour l'architecture : les textures viennent de `public/textures/` via `materials.json`.

## Budget
< 5 Mo, < 150 000 triangles, Draco activé. Pas d'éclairage ni de caméra dans le .glb (le viewer gère).
