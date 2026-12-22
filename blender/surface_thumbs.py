#!/usr/bin/env python3
"""
Pastilles des matières pour l'éditeur : public/textures/thumbs/<chemin-de-l-image>.webp (floors/oak/color → floors-oak-color)

    python3 blender/surface_thumbs.py          à relancer après surface_textures.py

Chaque pastille montre la matière éclairée de côté, presque blanche : la page lui donne sa teinte
(`background-blend-mode: multiply`). Une seule pastille sert donc à toutes les couleurs.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent / "public"
OUT = ROOT / "textures" / "thumbs"
SIZE = 144
# Largeur de matière montrée (m) : assez pour reconnaître le motif, assez près pour voir le grain.
SPAN = {"wall": 1.1, "floor": 1.3, "facade": 1.1, "roof": 1.7, "woodwork": 0.4}
LIGHT = np.array([-0.55, 0.55, 0.62]) / np.linalg.norm([-0.55, 0.55, 0.62])


def read(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"), float) / 255


def patch(image: np.ndarray, tile: tuple[float, float], span: float) -> np.ndarray:
    """Carré de `span` mètres pris dans l'image, répétée si elle est plus petite."""
    h, w = image.shape[:2]
    px, py = int(round(span / tile[0] * w)), int(round(span / tile[1] * h))
    return image[np.ix_(np.arange(py) % h, np.arange(px) % w)]


def lit(color: np.ndarray, normal: np.ndarray | None) -> Image.Image:
    shade = 1.0
    if normal is not None:
        n = normal * 2 - 1
        shade = (np.clip((n * LIGHT).sum(axis=-1) / LIGHT[2], 0, 1.6) * 0.8 + 0.2)[..., None]
    img = np.clip(color ** 2.2 * shade, 0, 1) ** (1 / 2.2)
    return Image.fromarray((img * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.LANCZOS)


def main() -> None:
    bank = json.loads((ROOT / "data" / "materials.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    done: set[str] = set()
    for m in bank["materials"]:
        maps = {k: v for k, v in m.get("maps", {}).items() if v.endswith(".webp")}
        image = maps.get("map") or maps.get("normalMap")
        if not image or image in done:
            continue
        done.add(image)
        size = m.get("tileSizeM", 1)
        tile = tuple(size) if isinstance(size, list) else (size, size)
        span = SPAN[m["target"]]
        normal = patch(read(ROOT / "textures" / maps["normalMap"]), tile, span) if "normalMap" in maps else None
        color = patch(read(ROOT / "textures" / maps["map"]), tile, span) if "map" in maps else np.ones_like(normal)
        if normal is not None and normal.shape != color.shape:
            normal = np.asarray(Image.fromarray((normal * 255).astype(np.uint8)).resize(color.shape[1::-1], Image.LANCZOS), float) / 255
        lit(color, normal).save(OUT / image.replace("/", "-"), quality=82, method=6)
    total = sum(f.stat().st_size for f in OUT.glob("*.webp"))
    print(f"[surface_thumbs] {len(done)} pastilles, {total / 1024:.0f} Ko")


if __name__ == "__main__":
    main()
