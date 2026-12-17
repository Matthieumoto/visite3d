# Modèles 3D

- `<id-du-bien>.glb` : maison **vide** générée par `npm run house` (ou exportée à la main depuis Blender).
  Référencée dans `public/data/properties.json` (champ `model`, chemin relatif à ce dossier).
- `furniture/` (à venir) : un `.glb` par meuble du catalogue (`public/data/furniture.json`, champ `file`).

Poids visé : < 5 Mo par maison, < 150 000 triangles. Toujours passer par `npm run optimize:glb` (Draco).
