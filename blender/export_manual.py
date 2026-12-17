"""
export_manual.py : pour une maison modélisée À LA MAIN dans Blender.
Vérifie les noms (convention du projet) puis exporte un .glb prêt pour le viewer.

Dans Blender : onglet « Scripting » > Ouvrir ce fichier > Run Script
  (ou en ligne de commande : blender -b maison.blend -P blender/export_manual.py -- public/models/maison.glb)
Ensuite : npm run optimize:glb -- public/models/maison.glb   puis   npm run validate:glb -- public/models/maison.glb
"""
import os
import re
import sys

import bpy

PREFIX = re.compile(r"^(wall|floor|ceiling|roof|door|window|stairs|railing|furniture|terrain|spawn)_", re.I)
LEVEL = re.compile(r"^level_\d+$", re.I)


def lint():
    problems = []
    levels = [o for o in bpy.data.objects if LEVEL.match(o.name)]
    if not levels:
        problems.append("Aucun Empty `level_0`, `level_1`… (parent de tout ce qui est à ce niveau).")

    def kind_ok(o):
        p = o
        while p:
            if PREFIX.match(p.name) or LEVEL.match(p.name):
                return True
            p = p.parent
        return False

    for o in bpy.data.objects:
        if o.type == "MESH" and not kind_ok(o):
            problems.append(f"Objet « {o.name} » : préfixe inconnu (wall_, floor_, roof_, furniture_…).")
        if o.type == "MESH" and o.name.lower().startswith("furniture_") and "furnitureId" not in o:
            problems.append(f"Meuble « {o.name} » : ajoutez la propriété personnalisée furnitureId (ex. sofa_01).")
        if o.type == "MESH" and any(abs(s - 1) > 1e-4 for s in o.scale):
            problems.append(f"Objet « {o.name} » : échelle non appliquée (Ctrl+A > Scale).")
    if not any(o.name.lower().startswith("spawn_") for o in bpy.data.objects):
        problems.append("(conseil) Pas d'Empty `spawn_start` : point de départ de la visite à pied.")
    return problems


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[0] if argv else os.path.splitext(bpy.data.filepath or "maison.blend")[0] + ".glb"
    for p in lint():
        print("⚠", p)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", export_yup=True, export_extras=True, export_apply=True,
        export_cameras=False, export_lights=False, use_visible=True,
        export_draco_mesh_compression_enable=True,
    )
    print("Exporté :", out)


main()
