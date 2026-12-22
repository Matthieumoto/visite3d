#!/usr/bin/env python3
"""
Textures du jardin, calculées ici (aucune image tierce) : pelouse, dallage, gravier -> public/textures/lib/*.webp

    python3 blender/ground_textures.py            (numpy + Pillow)
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "furniture"))
from textures import grid, noise, normal_map, save, smooth  # noqa: E402


def grass(n: int = 1024, blades: int = 52000) -> None:
    """Brins courts dans tous les sens, du plus sombre (dessous) au plus clair (dessus). Sans raccord."""
    rng = np.random.default_rng(11)
    soil = Image.new("RGB", (n, n), (52, 60, 30))
    height = Image.new("L", (n, n), 20)
    draw, hdraw = ImageDraw.Draw(soil), ImageDraw.Draw(height)
    patch = noise(n, n, 3, 3, 12)
    for i in range(blades):
        t = i / blades
        x, y = rng.uniform(0, n, 2)
        a, length = rng.uniform(0, math.tau), rng.uniform(9, 23)
        dx, dy = math.cos(a) * length, math.sin(a) * length
        dry = max(0.0, rng.normal(0, 0.16) + 0.05 * patch[int(y), int(x)])
        light = 0.42 + 0.5 * t + rng.normal(0, 0.075)
        rgb = np.array([92 + 80 * dry, 122 + 22 * dry, 52 + 26 * dry]) * light * 1.28
        color = tuple(int(np.clip(c, 0, 255)) for c in rgb)
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                if -30 < x + ox < n + 30 and -30 < y + oy < n + 30:
                    seg = [(x + ox, y + oy), (x + ox + dx * 0.6, y + oy + dy * 0.6), (x + ox + dx, y + oy + dy + 2)]
                    draw.line(seg, fill=color, width=2)
                    hdraw.line(seg, fill=int(40 + 200 * t), width=2)
    save("grass_color", np.asarray(soil.filter(ImageFilter.GaussianBlur(0.5)), float) / 255, 74)
    small = height.filter(ImageFilter.GaussianBlur(1.1)).resize((512, 512), Image.LANCZOS)
    save("grass_normal", normal_map(np.asarray(small, float) / 255, 2.2), 76)


def pavers(n: int = 1024) -> None:
    """Dalles de pierre reconstituée 60 × 40 en quinconce (motif de 1,20 m) : nuance par dalle, joints creux."""
    u, v = grid(n, n)
    rows = 3
    r = np.floor(v * rows)
    x = (u * 2 + 0.5 * (r % 2)) % 2
    c = np.floor(x)
    fx, fy = x - c, v * rows - r
    edge = np.minimum(np.minimum(fx, 1 - fx) * 0.6, np.minimum(fy, 1 - fy) * 0.4)   # distance au joint, en mètres
    edge = edge + 0.0012 * noise(n, n, 60, 60, 21)
    slab = smooth(0.0035, 0.0075, edge)
    shade = np.random.default_rng(22).uniform(-0.05, 0.05, (rows, 2))[r.astype(int), c.astype(int)]
    grain = 0.02 * noise(n, n, 90, 90, 23) + 0.022 * noise(n, n, 9, 9, 24)
    pits = smooth(1.7, 2.6, noise(n, n, 120, 120, 25))
    tone = (0.9 + shade + grain - 0.12 * pits) * slab + 0.5 * (1 - slab)
    save("pavers_color", np.dstack([tone, tone * 0.99, tone * 0.965]), 80)
    save("pavers_normal", normal_map(1.4 * smooth(0.002, 0.012, edge) + 0.05 * noise(n, n, 90, 90, 23) - 0.25 * pits, 1.3), 82)


def gravel(n: int = 768) -> None:
    """Gravillon : cellules de Voronoï périodiques, une nuance par caillou."""
    rng = np.random.default_rng(31)
    k = 46
    pts = (np.stack(np.meshgrid(np.arange(k), np.arange(k)), -1).reshape(-1, 2) + rng.uniform(0.1, 0.9, (k * k, 2))) / k
    tone = rng.uniform(0.62, 1.0, k * k)
    u, v = grid(n, n)
    best = np.full((n, n), 9.0)
    second = np.full((n, n), 9.0)
    owner = np.zeros((n, n), int)
    cu, cv = np.floor(u * k).astype(int), np.floor(v * k).astype(int)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            idx = ((cv + dj) % k) * k + (cu + di) % k
            du, dv = np.abs(u - pts[idx, 0]), np.abs(v - pts[idx, 1])
            d = np.hypot(np.minimum(du, 1 - du), np.minimum(dv, 1 - dv)) * k
            closer = d < best
            second = np.where(closer, best, np.minimum(second, d))
            owner = np.where(closer, idx, owner)
            best = np.where(closer, d, best)
    dome = smooth(0.0, 0.5, second - best)
    c = tone[owner] * (0.45 + 0.55 * dome) + 0.02 * noise(n, n, 120, 120, 32)
    save("gravel_color", np.dstack([c, c * 0.975, c * 0.93]), 76)
    save("gravel_normal", normal_map(dome, 1.6), 78)


if __name__ == "__main__":
    grass()
    pavers()
    gravel()
