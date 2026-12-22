"""
Fabrique les meubles maison : npm run furniture -- [id…] [--no-thumbs] [--size=240]

Lancé par scripts/make-furniture.mjs (Blender en arrière-plan). Écrit blender/exports/furniture/<id>.glb (brut), <id>.png
(vignette) et <id>.json (fiche) ; make-furniture.mjs compresse ensuite et met à jour public/data/furniture.json.
"""
from __future__ import annotations

import importlib
import json
import os
import pkgutil
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import kit  # noqa: E402
import pieces  # noqa: E402


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = [a for a in argv if not a.startswith("--")]
    size = next((int(a.split("=")[1]) for a in argv if a.startswith("--size=")), 240)
    for mod in pkgutil.iter_modules(pieces.__path__):
        importlib.import_module(f"pieces.{mod.name}")
    if "--list" in argv:
        print("\n".join(kit.REGISTRY))
        return 0
    ids = [i for i in kit.REGISTRY if not only or i in only or any(o.endswith("*") and i.startswith(o[:-1]) for o in only)]
    missing = [o for o in only if not o.endswith("*") and o not in kit.REGISTRY]
    if missing:
        print("[meubles] inconnus :", ", ".join(missing))
        return 2
    failed = []
    for pid in ids:
        t = time.time()
        try:
            entry = kit.build_piece(pid, "--no-thumbs" not in argv, size)
            with open(os.path.join(kit.RAW_DIR, f"{pid}.json"), "w", encoding="utf-8") as fh:
                json.dump(entry, fh, ensure_ascii=False)
            print(f"[meubles]   {time.time() - t:.1f} s")
        except Exception:  # un meuble raté n'arrête pas les autres, mais la commande finit en erreur
            traceback.print_exc()
            failed.append(pid)
    if failed:
        print("[meubles] ÉCHEC :", ", ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
