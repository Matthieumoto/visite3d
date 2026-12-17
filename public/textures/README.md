# Banque de textures PBR

Le viewer fonctionne **sans** texture (couleurs + motifs générés dans le code). Pour passer au réaliste :

1. Télécharger des textures **CC0** (libres, même commercial) : [Poly Haven](https://polyhaven.com/textures), [ambientCG](https://ambientcg.com), [Quixel/Fab gratuit](https://www.fab.com) (vérifier la licence).
2. Résolution **1K** (1024 px) suffit ; formats `.jpg` (couleur) ou `.webp`. Viser < 300 Ko par texture.
3. Ranger par famille : `walls/`, `floors/`, `roofs/`, `metals/`, `stone/` — un sous-dossier par matériau
   (ex. `floors/parquet-chene/color.jpg`, `normal.jpg`, `roughness.jpg`, `ao.jpg`).
4. Déclarer dans `public/data/materials.json` :

```json
{ "id": "floor-parquet-chene", "name": "Parquet chêne", "target": "floor", "family": "Parquets",
  "color": "#cfae82", "roughness": 0.55, "metalness": 0, "tileSizeM": 1.2,
  "maps": { "map": "floors/parquet-chene/color.jpg", "normalMap": "floors/parquet-chene/normal.jpg",
            "roughnessMap": "floors/parquet-chene/roughness.jpg" } }
```

`tileSizeM` = taille réelle (en mètres) couverte par une répétition de la texture.
Les UV des modèles Blender sont en mètres (voir `docs/CONVENTIONS.md`), donc l'échelle est juste automatiquement.
Si `maps.map` est absent, le motif procédural (`procedural`) est utilisé.
