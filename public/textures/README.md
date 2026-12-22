# Images des matières

| Dossier | Contenu |
|---|---|
| `walls/`, `floors/`, `roofs/`, `stone/` | Murs et façades, sols, toits, pierre. Déclarés dans `public/data/materials.json`. |
| `lib/` | Matières des meubles. Déclarées dans `public/data/lib-materials.json`. |
| `thumbs/` | Échantillons affichés dans les menus (`blender/surface_thumbs.py`). |

- Format **webp**, 1024 px, moins de 250 Ko par image.
- Presque tout est fabriqué par le projet, à la vraie taille : `/usr/bin/python3 blender/surface_textures.py [nom…]`.
- Quelques sols viennent de Poly Haven (CC0), cités dans l'écran « Crédits » : liste dans `assets/sources.json`.
- `tileSizeM` = taille réelle, en mètres, d'une répétition. Les UV des maisons sont en mètres : l'échelle est juste seule.
