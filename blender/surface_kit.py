"""
Outils des matières de murs, sols, façades et toits (voir surface_textures.py) : toile à l'échelle réelle, veinage du
bois, relief en millimètres, enregistrement. numpy + Pillow, aucune image tierce.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "furniture"))
from textures import noise, smooth  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), "public", "textures")
#: Calcul deux fois plus fin, puis réduction : des joints et des motifs nets, sans escalier.
OVERSAMPLE = 2
NORMAL_MAX = 230_000                    # octets : au-delà, un relief est compressé davantage
TAU = 2 * np.pi


@dataclass
class Maps:
    """Résultat d'une matière. `height` en millimètres ; `relief` l'accentue (1 = vrai)."""
    color: np.ndarray
    height: np.ndarray | None = None
    rough: np.ndarray | None = None
    relief: float = 1.0


class Canvas:
    """Image d'une matière : `x`, `y` en mètres (y vers le bas), qui se répète tous les `w` × `h` mètres."""

    def __init__(self, w: float, h: float, px: int, seed: int):
        self.w, self.h, self.seed = w, h, seed
        self.nx = px * OVERSAMPLE
        self.ny = int(round(px * h / w)) * OVERSAMPLE
        self.j, self.i = np.mgrid[0:self.ny, 0:self.nx]
        self.x = (self.i + 0.5) / self.nx * w
        self.y = (self.j + 0.5) / self.ny * h
        self.rng = np.random.default_rng(seed)
        self._count = 0

    @property
    def mm_per_px(self) -> float:
        return 1000 * self.w / self.nx

    def noise(self, cell_x: float, cell_y: float | None = None, power: float = 2.0) -> np.ndarray:
        """Bruit lisse dont les motifs font environ `cell` mètres (moyenne 0, écart type 1)."""
        self._count += 1
        return noise(self.ny, self.nx, self.w / cell_x, self.h / (cell_y or cell_x), self.seed * 100 + self._count, power)

    def grid(self, tile_x: float, tile_y: float, stagger: float = 0.0):
        """Carreaux posés droits, ou décalés d'une fraction par rang. Retourne (numéro, x et y dans le carreau, distance au bord)."""
        cols, rows = round(self.w / tile_x), round(self.h / tile_y)
        row = np.floor(self.y / tile_y).astype(int) % rows
        shifted = self.x + tile_x * ((row * stagger) % 1.0)
        col = np.floor(shifted / tile_x).astype(int) % cols
        lx, ly = shifted % tile_x, self.y % tile_y
        edge = np.minimum(np.minimum(lx, tile_x - lx), np.minimum(ly, tile_y - ly))
        return row * cols + col, lx, ly, edge

    def per(self, ids: np.ndarray, spread: float = 1.0) -> np.ndarray:
        """Une valeur au hasard (loi normale) par carreau ou par lame."""
        return self.rng.normal(0, spread, int(ids.max()) + 1)[ids]

    def scatter(self, field: np.ndarray, ids: np.ndarray) -> np.ndarray:
        """Le même motif, pris à un autre endroit pour chaque carreau : les veines ne passent pas d'un carreau à l'autre."""
        at = self.rng.integers(0, [self.ny, self.nx], (int(ids.max()) + 1, 2))[ids]
        return field[(self.j + at[..., 0]) % self.ny, (self.i + at[..., 1]) % self.nx]


class Grain:
    """Fil du bois : `tone` (nuance, moyenne nulle) et `pores` (0 à 1), lus à (le long, en travers) en mètres."""
    LENGTH, WIDTH = 2.4, 0.6

    def __init__(self, seed: int = 7, res: float = 0.0009):
        w, h = int(self.LENGTH / res), int(self.WIDTH / res)
        v = (np.arange(h)[:, None] + 0.5) / h
        warp = 1.25 * noise(h, w, 2.2, 1.6, seed) + 0.32 * noise(h, w, 7, 6, seed + 1) + 0.07 * noise(h, w, 24, 40, seed + 2)
        rings = 0.5 + 0.5 * np.sin(TAU * (13 * v + 1.05 * warp))
        rings = rings ** 1.6
        fibre = noise(h, w, 12, 260, seed + 3)
        self.pores = smooth(1.1, 2.4, noise(h, w, 60, 300, seed + 4)) * (0.35 + 0.65 * rings)
        self.tone = -0.15 * (rings - rings.mean()) + 0.026 * fibre - 0.15 * self.pores + 0.03 * noise(h, w, 3, 5, seed + 5)

    def read(self, field: np.ndarray, along: np.ndarray, across: np.ndarray) -> np.ndarray:
        h, w = field.shape
        a, b = along / self.LENGTH * w, across / self.WIDTH * h
        i, j = np.floor(a).astype(int), np.floor(b).astype(int)
        fa, fb = a - i, b - j
        i0, i1, j0, j1 = i % w, (i + 1) % w, j % h, (j + 1) % h
        return (field[j0, i0] * (1 - fa) + field[j0, i1] * fa) * (1 - fb) + (field[j1, i0] * (1 - fa) + field[j1, i1] * fa) * fb


def tint(value: np.ndarray, warm: np.ndarray | float = 0.0) -> np.ndarray:
    """Gris vers couleur ; `warm` > 0 tire vers le miel, < 0 vers le gris bleu."""
    return np.dstack([value * (1 + warm), value, value * (1 - 1.35 * np.asarray(warm))])


def mix(a, b, t: np.ndarray) -> np.ndarray:
    t = t[..., None]
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def rgb(hex_color: str) -> np.ndarray:
    return np.array([int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def boards(c: Canvas, grain: Grain, ids, along, across, edge, *, spread=0.055, joint=0.42, gap=0.0016, depth=0.7, vein=0.58) -> Maps:
    """Lames de bois : chacune sa nuance et son bout de veinage, chant légèrement abattu. `vein` dose le contraste du fil."""
    n = int(ids.max()) + 1
    shift = c.rng.random((n, 2)) * [Grain.LENGTH, Grain.WIDTH]
    a, b = along + shift[ids, 0], across + shift[ids, 1]
    tone, pores = vein * grain.read(grain.tone, a, b), vein * grain.read(grain.pores, a, b)
    face = smooth(0.0002, gap, edge)
    shade = 0.9 * (1 + c.per(ids, spread)) + tone
    color = tint(shade * (1 - joint * (1 - face)), 0.018 + c.per(ids, 0.010) - 0.12 * tone)
    height = -depth * (1 - smooth(0, 0.0035, edge)) - 0.09 * pores + 0.25 * tone
    return Maps(color, height, rough=0.8 + 0.5 * pores - 0.6 * tone, relief=1.6)


def tiled(c: Canvas, ids, edge, *, joint: float, face: np.ndarray, grout, spread=0.02, depth=1.2, soft=0.0025):
    """Carreaux et joints : couleur, relief et masque (1 sur le carreau)."""
    on = smooth(joint / 2 - 0.0006, joint / 2 + 0.0006, edge)
    color = mix(np.broadcast_to(rgb(grout) if isinstance(grout, str) else grout, (*edge.shape, 3)), face * (1 + c.per(ids, spread))[..., None], on)
    height = depth * smooth(joint / 2 - 0.0004, joint / 2 + soft, edge)
    return color, height, on


def normals(height: np.ndarray, mm_per_px: float, relief: float) -> np.ndarray:
    """Carte de normales (vert vers le haut de l'image) d'un relief en millimètres, périodique."""
    k = relief / (2 * mm_per_px)
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * k
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * k
    n = np.dstack([-dx, dy, np.ones_like(height)])
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def reduce(img: np.ndarray, k: int = OVERSAMPLE) -> np.ndarray:
    h, w = img.shape[0] // k, img.shape[1] // k
    return img[:h * k, :w * k].reshape(h, k, w, k, -1).mean(axis=(1, 3))


def write(path: str, img: np.ndarray, quality: int) -> int:
    img = np.clip(img, 0, 1)
    if img.shape[2] == 1:
        img = np.repeat(img, 3, axis=2)
    Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(path, quality=quality, method=6)
    return os.path.getsize(path)


def write_light(path: str, img: np.ndarray) -> int:
    """Relief : la meilleure qualité qui tient dans NORMAL_MAX. Un grain serré (enduit, brique) cache très bien la compression."""
    size = 0
    for quality in (86, 76, 66, 56, 46, 36):
        size = write(path, img, quality)
        if size <= NORMAL_MAX:
            break
    return size


def save(name: str, c: Canvas, m: Maps, *, color: bool = True) -> None:
    """Écrit public/textures/<name>/{color,normal,rough}.webp."""
    folder = os.path.join(OUT, name)
    os.makedirs(folder, exist_ok=True)
    size = 0
    if color:
        size += write(os.path.join(folder, "color.webp"), reduce(m.color), 82)
    if m.height is not None:
        n = reduce(normals(m.height, c.mm_per_px, m.relief))
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        size += write_light(os.path.join(folder, "normal.webp"), n * 0.5 + 0.5)
    if m.rough is not None:
        size += write(os.path.join(folder, "rough.webp"), reduce(m.rough, OVERSAMPLE * 2), 78)
    print(f"{name:28s} {c.w:.2f} x {c.h:.2f} m  {c.nx // OVERSAMPLE}x{c.ny // OVERSAMPLE}  {size / 1024:.0f} Ko")
