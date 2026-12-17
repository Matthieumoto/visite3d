# Pipeline Blender → web

Deux façons de produire une maison, qui donnent le **même type de .glb** (voir `docs/CONVENTIONS.md`) :

| | Quand | Commande |
|---|---|---|
| **Automatique** | 90 % des cas : maison « boîte + toit » depuis un plan coté | `npm run house -- blender/plans/<id>.json` |
| **À la main** | formes complexes, finitions | modéliser dans Blender, puis `blender/export_manual.py`, `npm run optimize:glb`, `npm run validate:glb` |

Le mieux : **automatique d'abord, puis retouche manuelle** (`--blend` sauvegarde `blender/exports/<id>.blend`).

## Prérequis
Blender ≥ 4.2 (testé 5.3) — ou `pip install bpy` (Python 3.13). `BLENDER=/chemin/blender` si Blender n'est pas dans le PATH.
Le script utilise les outils internes de Blender : **Boolean** (ouvertures, arches), **Bevel** (arêtes adoucies), **Solidify** (dalles, toit),
bevel + sphères pour le mobilier arrondi.

## Schéma de la fiche plan
Schéma complet et à jour : `blender/plans/plan.schema.json` (exemples : `maison-temoin.json`, `demo-formes.json`, `vm3562.json`).
Repère : **X droite, Y vers le fond, Z haut ; façade côté -Y**. Mètres. Voir `plans/maison-temoin.json` (exemple complet).
```jsonc
{
  "id": "maison-xyz",                 // = nom du .glb
  "wallHeight": 2.5, "slab": 0.2, "outerWall": 0.25, "innerWall": 0.1,
  "footprint": [[-5,-4],[5,-4],[5,4],[-5,4]],   // contour extérieur, sens anti-horaire (modifiable par niveau)
  "roof": { "type": "gable|flat|none", "ridgeAxis": "x|y", "rise": 2.4, "overhang": 0.5, "thickness": 0.12 },
  "spawn": { "at": [2.1,-2.9], "yaw": 0 },       // départ de la visite ; yaw 0° = regarde vers le fond (+Y)
  "levels": [{
    "name": "Rez-de-chaussée", "height": 2.5,     // height optionnel
    "footprint": [...],                            // optionnel : si le niveau est différent
    "edges": { "0": [ <ouverture>, ... ] },        // murs EXTÉRIEURS : index de l'arête du contour (0 = de footprint[0] vers [1])
    "walls": [{ "name":"int_x", "from":[x,y], "to":[x,y], "thickness":0.1, "openings":[ <ouverture> ] }],
    "stairs": [{ "name":"main", "from":[x,y], "to":[x,y], "width":0.95, "steps":15 }],   // du bas vers le haut
    "stairwell": [ [[x,y],...] ],                  // trémie(s) découpée(s) dans la dalle
    "railings": [{ "name":"..", "at":[x,y], "rot":90, "length":4.0, "height":1.0 }],
    "furniture": [{ "id":"sofa_01", "at":[x,y], "rot":90 }],   // id du catalogue ; rot en degrés (anti-horaire)
    "rooms": [{ "id":"salon", "name":"Séjour", "polygon": [[x,y],...] }]   // pour surfaces/volumes
  }]
}
// <ouverture> : { "type":"window|door", "shape":"rect|arch", "at": distance depuis le début du mur (m),
//                 "width":1.2, "sill":0.9, "height":1.25, "name":"cuisine" }
// door = baie + vantail ouvert ; "type":"door" + "shape":"arch" sans vantail utile = arche.
```
Les niveaux s'empilent automatiquement (hauteur + dalle). `at` se mesure **le long du mur, depuis son point de départ**.

## Sorties
- `public/models/<id>.glb` (Draco, via gltf-transform) — chargé par le viewer.
- `blender/exports/<id>.levels.json` — surfaces/volumes à coller dans `properties.json` (`levels`).
- `blender/exports/<id>.blend` avec `--blend` (dossier ignoré par Git : ne pas versionner les .blend lourds).

## Dépannage
- `import bmesh` échoue avec le module pip : importer `bpy` **avant** (déjà fait dans le script).
- Pas de Draco dans l'export Blender du module pip : normal, `optimize:glb` s'en charge (il ne touche ni noms ni hiérarchie).
- Murs qui « bavent » aux angles : vérifier le sens anti-horaire du `footprint`.
