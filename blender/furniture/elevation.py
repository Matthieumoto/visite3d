"""
Meubles vus bien de face, sans perspective et sur fond transparent, tous à la même échelle : les meubles alignés de l'accueil.
Lancé par scripts/shoot-home.mjs :
  blender -b -P blender/furniture/elevation.py -- --out=dossier --scale=360 lit_double velo …
L'image a exactement la taille du meuble : `scale` pixels par mètre.
"""
from __future__ import annotations

import importlib
import os
import pkgutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import kit  # noqa: E402
import pieces  # noqa: E402

SAMPLES = 64


def shoot(pid: str, scale: float, out: str) -> None:
    kit.build_piece(pid, thumb=False)
    obj = bpy.data.objects[pid]
    kit.studio(obj, SAMPLES)
    sc = bpy.context.scene
    w, d, h = obj.dimensions
    cam = bpy.data.cameras.new("face")
    cam.type = "ORTHO"
    cam.ortho_scale = max(w, h)
    co = bpy.data.objects.new("face", cam)
    co.location = (0, -d / 2 - 2, h / 2)
    co.rotation_euler = (1.5707963, 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co
    sc.render.resolution_x, sc.render.resolution_y = round(w * scale), round(h * scale)
    sc.render.filepath = os.path.join(out, f"{pid}.png")
    bpy.ops.render.render(write_still=True)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:]
    options = dict(a[2:].split("=", 1) for a in argv if a.startswith("--"))
    os.makedirs(options["out"], exist_ok=True)
    for mod in pkgutil.iter_modules(pieces.__path__):
        importlib.import_module(f"pieces.{mod.name}")
    for pid in (a for a in argv if not a.startswith("--")):
        shoot(pid, float(options["scale"]), options["out"])


if __name__ == "__main__":
    main()
