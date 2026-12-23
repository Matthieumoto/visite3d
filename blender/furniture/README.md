# Meubles maison

Formes générées dans Blender, sans fichier tiers : aucune licence à créditer, un poids de 10 à 200 Ko par meuble.

```bash
npm run furniture                          # tout refaire
npm run furniture -- lit_* evier_140       # seulement ceux-là
npm run furniture -- lit_140 --size=720    # grande vignette dans blender/exports/furniture/<id>.png
npm run furniture -- --sheet               # planche de contrôle : blender/exports/furniture/planche.png
python3 blender/furniture/textures.py      # refaire les textures communes
```

## Ajouter un meuble

1. Une fonction `@piece(...)` dans `pieces/<famille>.py`. Elle reçoit `k` (voir `kit.py`) et pose des formes.
2. `npm run furniture -- <id> --size=720`, puis **regarder** la vignette.
3. La fiche arrive toute seule dans `public/data/furniture.json` (cotes et triangles mesurés).

Un fichier par famille, moins de 800 lignes : au-delà, on coupe (`cuisine.py` et `cuisine_objets.py`, `rangements.py` et `ambiance.py`,
`textiles.py` et `rideaux.py`). Deux fabrications du même code ne donnent pas toujours le même fichier : Blender range les arêtes adoucies
dans un ordre variable. Ne livrer que les meubles vraiment changés.

| Réglage | Sens |
|---|---|
| `mount` | `floor` (gêne le passage), `rug`, `wall`, `ceiling`, `surface` (posé sur un meuble) |
| `mount_height` | hauteur du bas pour un objet mural |
| `legroom` | îlot qui déborde côté dos : profondeur où un tabouret s'avance |
| `slot` | famille d'objets interchangeables (`FurnitureSlot` dans `src/types.ts`) |
| `variants` | coloris ; ils recolorent les matériaux `tint_*` (les deux vont ensemble) |
| `k.surface(z)` | plateau où l'on peut poser des objets |
| `k.light(at)` | point lumineux d'une lampe |

## Règles

- Mètres, sol à z = 0, face avant vers -Y, dos vers +Y. Cotes réelles.
- `tags` en français : ils servent à la recherche et rangent le meuble dans son rayon (`src/layout/aisles.ts`, vérifié par `npm test`).
- Matériaux de `public/data/lib-materials.json` uniquement : `lib_<nom>` ou `tint_<nom>`. Le site les partage entre tous les meubles.
- Aucune arête vive : `r` ≥ 2 mm. Jeux de 2 à 3 mm entre portes et tiroirs, poignées, pieds, plinthes : ce sont ces détails qui font vrai.
- Budget : 1 000 à 6 000 triangles, 12 000 pour un lit ou un canapé.
- Pas de marque ni de logo.
