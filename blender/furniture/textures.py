#!/usr/bin/env python3
"""
Textures des meubles maison, calculées ici (aucune image tierce) : public/textures/lib/*.webp

    python3 blender/furniture/textures.py            (numpy + Pillow)

Toutes se répètent sans raccord (bruit périodique, filtré dans le domaine de Fourier). Les cartes de couleur sont
presque blanches : c'est la couleur du matériau (public/data/lib-materials.json) qui donne le ton.
"""
from __future__ import annotations

import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "public", "textures", "lib")
TAU = 2 * np.pi


def noise(h: int, w: int, fx: float, fy: float, seed: int, power: float = 2.0) -> np.ndarray:
    """Bruit périodique lisse : fx, fy = nombre de motifs sur la largeur / la hauteur. Normalisé (moyenne 0, écart 1)."""
    rng = np.random.default_rng(seed)
    spec = np.fft.fft2(rng.standard_normal((h, w)))
    ky = np.fft.fftfreq(h)[:, None] * h
    kx = np.fft.fftfreq(w)[None, :] * w
    r2 = (kx / fx) ** 2 + (ky / fy) ** 2
    out = np.real(np.fft.ifft2(spec * np.exp(-(r2 ** (power / 2)))))
    return (out - out.mean()) / (out.std() + 1e-9)


def grid(h: int, w: int):
    v, u = np.mgrid[0:h, 0:w]
    return (u + 0.5) / w, (v + 0.5) / h


def smooth(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def normal_map(height: np.ndarray, strength: float) -> np.ndarray:
    """Carte de normales OpenGL (Y vers le haut) d'une hauteur périodique."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.dstack([-dx, dy, np.ones_like(height)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def save(name: str, img: np.ndarray, quality: int = 82) -> None:
    if img.ndim == 2:
        img = np.dstack([img] * 3)
    path = os.path.join(OUT, f"{name}.webp")
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, quality=quality, method=6)
    print(f"{name:16s} {img.shape[1]}x{img.shape[0]}  {os.path.getsize(path) / 1024:.0f} Ko")


def wood() -> None:
    """
    Fil du bois le long de U, comme une planche de chêne sciée droit : cernes presque parallèles, d'écart et de force
    inégaux, qui dérivent lentement ; pores courts rangés le long du cerne. Peu de contraste : de loin, on voit une teinte.
    """
    h, w = 512, 1024
    _, v = grid(h, w)
    count = 34
    rng = np.random.default_rng(3)
    drift = 0.85 * noise(h, w, 1.1, 1.6, 3) + 0.14 * noise(h, w, 3.5, 6, 4)
    spacing = 1.1 * noise(h, w, 0.2, 5, 8)
    phase = count * v + drift + spacing
    index = np.floor(phase).astype(int) % count
    along = phase - np.floor(phase)
    strength = rng.uniform(0.25, 1.0, count)[index]
    ring = strength * np.exp(-3.4 * along) * smooth(0, 0.06, along)      # trait net d'un côté, fondu de l'autre
    fine = noise(h, w, 4, 190, 5)
    pores = smooth(1.2, 2.4, noise(h, w, 22, 230, 6)) * (0.25 + 0.75 * np.exp(-2.2 * along))
    broad = noise(h, w, 1.4, 4, 7)
    tone = 0.965 - 0.085 * ring + 0.011 * fine - 0.085 * pores + 0.014 * broad
    save("wood_color", np.dstack([tone, tone * (0.995 - 0.02 * ring), tone * (0.985 - 0.045 * ring)]))
    save("wood_normal", normal_map(-1.0 * pores + 0.1 * fine - 0.25 * ring, 0.7), 86)


def weave(name: str, threads: int, contrast: float, irregular: float, seed: int, strength: float) -> None:
    """Toile (dessus-dessous) ; `threads` pair pour rester périodique."""
    n = 512
    u, v = grid(n, n)
    thick_u = 1 + irregular * noise(n, n, threads * 0.6, 3, seed)
    thick_v = 1 + irregular * noise(n, n, 3, threads * 0.6, seed + 1)
    warp_t = np.abs(np.sin(np.pi * threads * u)) ** np.clip(0.75 * thick_u, 0.3, 2)
    weft_t = np.abs(np.sin(np.pi * threads * v)) ** np.clip(0.75 * thick_v, 0.3, 2)
    over = 0.5 + 0.5 * np.sin(np.pi * threads * u) * np.sin(np.pi * threads * v) / (warp_t * weft_t + 0.15)
    over = np.clip(over, 0, 1)
    height = np.maximum(warp_t * (0.55 + 0.45 * over), weft_t * (1 - 0.45 * over))
    slub = noise(n, n, 6, 60, seed + 2) * 0.5 + noise(n, n, 60, 6, seed + 3) * 0.5
    color = 1 - contrast * (1 - height) + 0.022 * slub
    save(f"{name}_color", np.clip(color, 0.3, 1))
    save(f"{name}_normal", normal_map(height + 0.12 * slub, strength), 84)


def knit() -> None:
    """Grosse maille : colonnes de V."""
    n, cols, rows = 512, 12, 14
    u, v = grid(n, n)
    x = (u * cols) % 1.0
    side = np.where(x < 0.5, x * 2, (1 - x) * 2)          # 0 au bord de la colonne, 1 au centre du V
    y = (v * rows + 0.42 * side) % 1.0
    strand = np.sin(np.pi * y) ** 0.8 * np.sin(np.pi * np.clip(side, 0.02, 0.98)) ** 0.55
    fuzz = noise(n, n, 90, 90, 21)
    height = strand + 0.07 * fuzz
    save("knit_color", np.clip(0.66 + 0.34 * strand + 0.025 * fuzz, 0, 1))
    save("knit_normal", normal_map(height, 3.2), 84)


def pile() -> None:
    """Fibres courtes : bouclette, tapis, éponge."""
    n = 512
    lumps = noise(n, n, 46, 46, 31)
    fine = noise(n, n, 130, 130, 32)
    height = 0.6 * lumps + 0.4 * fine
    save("pile_color", np.clip(0.9 + 0.055 * height + 0.02 * noise(n, n, 6, 6, 33), 0, 1))
    save("pile_normal", normal_map(height, 0.55), 82)


def rattan() -> None:
    n, k = 512, 12
    u, v = grid(n, n)
    cx, cy = np.floor(u * k), np.floor(v * k)
    fx, fy = (u * k) % 1.0, (v * k) % 1.0
    horiz = (cx + cy) % 2 == 0
    along = np.where(horiz, fx, fy)
    across = np.where(horiz, fy, fx)
    strands = np.abs(np.sin(np.pi * 3 * across)) ** 0.5   # trois brins par tresse
    height = np.sin(np.pi * np.clip(along, 0.01, 0.99)) ** 0.45 * np.sin(np.pi * np.clip(across, 0.01, 0.99)) ** 0.25 * (0.7 + 0.3 * strands)
    tone = noise(n, n, 14, 14, 41)
    save("rattan_color", np.clip(0.36 + 0.62 * height + 0.03 * tone, 0, 1))
    save("rattan_normal", normal_map(height, 3.0), 84)


def leather() -> None:
    n, cells = 512, 1500
    rng = np.random.default_rng(51)
    pts = rng.random((cells, 2)) * n
    grid_n = 32
    size = n / grid_n
    buckets: dict[tuple[int, int], list] = {}
    for p in pts:
        buckets.setdefault((int(p[0] // size), int(p[1] // size)), []).append(p)
    d1 = np.full((n, n), 1e9)
    d2 = np.full((n, n), 1e9)
    yy, xx = np.mgrid[0:n, 0:n]
    for gy in range(grid_n):
        for gx in range(grid_n):
            ys, xs = slice(int(gy * size), int((gy + 1) * size)), slice(int(gx * size), int((gx + 1) * size))
            px, py = xx[ys, xs], yy[ys, xs]
            for oy in (-1, 0, 1):
                for ox in (-1, 0, 1):
                    for p in buckets.get(((gx + ox) % grid_n, (gy + oy) % grid_n), []):
                        dx = np.abs(px - p[0]); dy = np.abs(py - p[1])
                        d = np.hypot(np.minimum(dx, n - dx), np.minimum(dy, n - dy))
                        a, b = d1[ys, xs], d2[ys, xs]
                        d2[ys, xs] = np.where(d < a, a, np.minimum(b, d))
                        d1[ys, xs] = np.minimum(a, d)
    creases = smooth(0, 4.5, d2 - d1)
    save("leather_normal", normal_map(creases + 0.12 * noise(n, n, 70, 70, 52), 1.5), 84)


def clouds() -> None:
    n = 512
    c = 0.955 + 0.022 * noise(n, n, 4, 4, 61) + 0.014 * noise(n, n, 16, 16, 62) + 0.012 * noise(n, n, 110, 110, 63)
    save("clouds_color", np.clip(c, 0, 1), 78)


def quartz() -> None:
    n = 512
    fine = noise(n, n, 150, 150, 71)
    specks = smooth(1.7, 2.6, noise(n, n, 70, 70, 72)) - 0.8 * smooth(1.6, 2.6, noise(n, n, 90, 90, 73))
    save("quartz_color", np.clip(0.95 + 0.012 * fine - 0.1 * specks + 0.012 * noise(n, n, 4, 4, 74), 0, 1), 80)


def tiles() -> None:
    """Faïence 15 × 15 cm, joint 3 mm (4 × 4 carreaux par image de 60 cm)."""
    n, k = 512, 4
    u, v = grid(n, n)
    fx, fy = (u * k) % 1.0, (v * k) % 1.0
    edge = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy))
    tile = smooth(0.010, 0.026, edge)
    rng = np.random.default_rng(81)
    tone = rng.normal(0, 1, (k, k))[np.floor(v * k).astype(int), np.floor(u * k).astype(int)]
    marbling = noise(n, n, 10, 10, 82)
    glaze = 0.955 + 0.014 * tone + 0.016 * marbling
    save("tile_color", np.clip(glaze * tile + 0.8 * (1 - tile), 0, 1), 84)
    save("tile_normal", normal_map(1.6 * smooth(0.006, 0.05, edge) + 0.02 * marbling, 1.6), 86)


def bark() -> None:
    n = 512
    ridges = noise(n, n, 34, 6, 91)
    height = smooth(-1.2, 1.2, ridges) + 0.14 * noise(n, n, 90, 40, 92)
    save("bark_color", np.clip(0.62 + 0.36 * height, 0, 1), 80)
    save("bark_normal", normal_map(height, 2.6), 82)


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    wood()
    weave("linen", 64, 0.3, 0.16, 11, 1.5)
    weave("jute", 24, 0.55, 0.22, 15, 2.6)
    knit()
    pile()
    rattan()
    leather()
    clouds()
    quartz()
    tiles()
    bark()


if __name__ == "__main__":
    main()
