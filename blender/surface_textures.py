#!/usr/bin/env python3
"""
Matières des sols, murs, façades et toits, calculées ici (aucune image tierce) : public/textures/<famille>/<matière>/

    python3 blender/surface_textures.py                 tout refaire (numpy + Pillow, quelques minutes)
    python3 blender/surface_textures.py parquet zellige     seulement celles-là

À l'échelle réelle et sans raccord visible. Une carte presque blanche prend la teinte du matériau (`color` dans
public/data/materials.json) : un même parquet sert au chêne clair, au chêne fumé et au noyer. Le haut de l'image est le
haut du mur, ou le haut de la pente du toit. Tailles à reporter dans `tileSizeM`.
"""
from __future__ import annotations

import math
import sys

import numpy as np

from surface_kit import TAU, Canvas, Grain, Maps, boards, mix, rgb, save, smooth, tiled, tint
from surface_patterns import PATTERNS

ROOT2 = math.sqrt(2)
ROOT3 = math.sqrt(3)
_grain: list[Grain] = []


def grain() -> Grain:
    if not _grain:
        _grain.append(Grain())
    return _grain[0]


# ----------------------------------------------------------------------------------------------------------- parquets

def parquet():
    """Lames droites de 18 cm, joints décalés, posées dans la longueur (haut-bas de l'image)."""
    c = Canvas(1.62, 2.4, 1024, 11)
    col = np.floor(c.x / 0.18).astype(int)
    slide = c.rng.random(9)[col] * 1.2
    ids = col * 2 + np.floor((c.y + slide) / 1.2).astype(int) % 2
    lx, ly = c.x % 0.18, (c.y + slide) % 1.2
    edge = np.minimum(np.minimum(lx, 0.18 - lx), np.minimum(ly, 1.2 - ly))
    return c, boards(c, grain(), ids, ly, lx, edge)


def herringbone():
    """Bâtons rompus : blocs de 9 × 45 cm à 45°."""
    w, n = 0.09, 5
    c = Canvas(2 * ROOT2 * w * n, 10 * ROOT2 * w, 1024, 12)
    a, b = (c.x + c.y) / (ROOT2 * w), (c.y - c.x) / (ROOT2 * w)
    i, j = np.floor(a).astype(int), np.floor(b).astype(int)
    k = (i - j) % (2 * n)
    lying = k < n
    along = np.where(lying, a - (i - k), b - (j - (2 * n - 1 - k)))
    across = np.where(lying, b - j, a - i)
    # Numéro du bloc : son centre, ramené dans l'image.
    ca = np.where(lying, i - k + n / 2, i + 0.5)
    cb = np.where(lying, j + 0.5, j - (2 * n - 1 - k) + n / 2)
    key = np.round(2 * (ca - cb)).astype(int) % (8 * n) * 1000 + np.round(2 * (ca + cb)).astype(int) % 40
    ids = np.unique(key, return_inverse=True)[1].reshape(key.shape)
    edge = np.minimum(np.minimum(along, n - along), np.minimum(across, 1 - across)) * w
    return c, boards(c, grain(), ids, along * w, across * w, edge, spread=0.07)


def chevron():
    """Point de Hongrie : lames de 10 cm coupées à 45°, en colonnes de 50 cm."""
    column, pitch = 0.5, 0.1 * ROOT2
    c = Canvas(2 * column, 12 * pitch, 1024, 13)
    col, lx = np.floor(c.x / column).astype(int), c.x % column
    s = c.y + np.where(col == 0, lx, column - lx)
    ids = col * 12 + np.floor(s / pitch).astype(int) % 12
    across = (s % pitch) / ROOT2
    edge = np.minimum(np.minimum(across, 0.1 - across), np.minimum(lx, column - lx))
    return c, boards(c, grain(), ids, lx * ROOT2, across, edge, spread=0.065)


# --------------------------------------------------------------------------------------------------- carrelages, pierre

def veins(c: Canvas, size: float, width: float) -> np.ndarray:
    """Veines de marbre : fines lignes sinueuses, plus ou moins marquées (0 à 1)."""
    path = c.noise(size) + 0.35 * c.noise(size / 4)
    return np.exp(-(path / width) ** 2) * smooth(-0.6, 1.4, c.noise(size * 0.8))


def tiles():
    """Grès cérame 60 × 60, joint de 3 mm."""
    c = Canvas(1.8, 1.8, 1024, 21)
    ids, _, _, edge = c.grid(0.6, 0.6)
    cloud = c.scatter(0.012 * c.noise(0.25) + 0.012 * c.noise(0.06) + 0.008 * c.noise(0.008), ids)
    color, height, on = tiled(c, ids, edge, joint=0.003, face=tint(0.95 + cloud), grout="#b9b4aa", spread=0.012, depth=0.8)
    return c, Maps(color, height, rough=0.95 - 0.55 * on, relief=1.4)


def tiles_30():
    """Carreaux 30 × 30 mouchetés, joint clair de 5 mm : les sols des années 80."""
    c = Canvas(1.5, 1.5, 1024, 22)
    ids, _, _, edge = c.grid(0.3, 0.3)
    mottle = c.scatter(0.035 * c.noise(0.05) + 0.03 * c.noise(0.012) + 0.012 * c.noise(0.004), ids)
    color, height, on = tiled(c, ids, edge, joint=0.005, face=tint(0.9 + mottle, 0.02), grout="#d9d2c4", spread=0.03, depth=1.1)
    return c, Maps(color, height + 0.05 * mottle, rough=0.95 - 0.5 * on, relief=1.5)


def marble_check():
    """Damier de marbre blanc et noir, 30 × 30."""
    c = Canvas(1.2, 1.2, 1024, 23)
    ids, _, _, edge = c.grid(0.3, 0.3)
    dark = ((np.floor(c.x / 0.3) + np.floor(c.y / 0.3)) % 2)[..., None]
    vein = c.scatter(veins(c, 0.22, 0.09), ids)[..., None]
    cloud = c.scatter(c.noise(0.09), ids)[..., None]
    white = rgb("#ece9e2") * (1 + 0.012 * cloud) - 0.17 * vein
    black = rgb("#292a2d") * (1 + 0.06 * cloud) + 0.32 * vein
    color, height, on = tiled(c, ids, edge, joint=0.0018, face=white * (1 - dark) + black * dark, grout="#8f8a82", depth=0.4)
    return c, Maps(color, height, rough=0.9 - 0.7 * on, relief=1.2)


def cabochon():
    """Dalles claires à pans coupés et petits cabochons noirs : l'entrée des maisons bourgeoises."""
    c = Canvas(1.2, 1.2, 1024, 24)
    ids, lx, ly, straight = c.grid(0.3, 0.3)
    corner = np.minimum(lx, 0.3 - lx) + np.minimum(ly, 0.3 - ly) - 0.052
    edge = np.where(corner > 0, np.minimum(straight, corner / ROOT2), -corner / ROOT2)
    dark = (corner < 0)[..., None]
    cloud = c.scatter(c.noise(0.12) + 0.5 * c.noise(0.02), ids)[..., None]
    face = np.where(dark, rgb("#33322f"), rgb("#e6dfcf") * (1 + 0.018 * cloud))
    color, height, on = tiled(c, ids, edge, joint=0.0022, face=face, grout="#b3aa99", spread=0.012, depth=0.5)
    return c, Maps(color, height, rough=0.95 - 0.55 * on, relief=1.2)


def tomettes():
    """Tomettes hexagonales de 16 cm en terre cuite."""
    d = 0.16
    c = Canvas(8 * d, 5 * ROOT3 * d, 1024, 25)
    near = None
    for shift in (0.0, 0.5):
        i, j = np.round(c.x / d - shift), np.round(c.y / (ROOT3 * d) - shift)
        dx, dy = np.abs(c.x - (i + shift) * d), np.abs(c.y - (j + shift) * ROOT3 * d)
        edge = d / 2 - np.maximum(dx, dx / 2 + dy * ROOT3 / 2)
        ids = (i.astype(int) % 8) + 8 * (j.astype(int) % 5) + 40 * int(shift * 2)
        near = (ids, edge) if near is None else (np.where(edge > near[1], ids, near[0]), np.maximum(edge, near[1]))
    ids, edge = near
    wear = c.scatter(0.035 * c.noise(0.05) + 0.028 * c.noise(0.008), ids)
    color, height, on = tiled(c, ids, edge + 0.0004 * c.noise(0.01), joint=0.003, face=tint(0.86 + wear, 0.02 + c.per(ids, 0.02)), grout="#a99c8c", spread=0.07, soft=0.006)
    return c, Maps(color, height + 0.25 * c.noise(0.05), rough=0.95 - 0.3 * on, relief=1.5)


def terrazzo():
    """Granito : éclats de marbre noyés dans un ciment clair, poli."""
    from surface_patterns import chips
    c = Canvas(1.0, 1.0, 1024, 26)
    color = np.broadcast_to(rgb("#ebe5d9"), (c.ny, c.nx, 3)) * (1 + 0.01 * c.noise(0.004))[..., None]
    palette = ["#b9ad9c", "#8d8377", "#d8b48f", "#c98f6f", "#5f6a66", "#f7f4ec", "#a9b3a4", "#3f4245"]
    return c, Maps(chips(c, color, palette, 1500, (0.004, 0.017)))


def limestone():
    """Pierre de Bourgogne 40 × 60, bords adoucis."""
    c = Canvas(1.8, 1.6, 1024, 27)
    ids, _, _, edge = c.grid(0.6, 0.4, 0.5)
    vein = c.scatter(0.03 * c.noise(0.3, 0.12) + 0.02 * c.noise(0.05) - 0.05 * smooth(1.6, 2.6, c.noise(0.012)), ids)
    soft_edge = edge + 0.0008 * c.noise(0.02)
    color, height, on = tiled(c, ids, soft_edge, joint=0.004, face=tint(0.92 + vein, 0.015 + 0.2 * vein), grout="#c9bda6", spread=0.03, soft=0.009, depth=1.6)
    return c, Maps(color, height + 0.3 * c.noise(0.12) + 2 * vein, rough=0.98 - 0.3 * on, relief=1.4)


def concrete():
    """Béton ciré : nuages larges et passages de lisseuse."""
    c = Canvas(2.4, 2.4, 1024, 28)
    trowel = c.noise(0.5, 0.05) * 0.5 + c.noise(0.05, 0.5) * 0.5
    tone = 0.92 + 0.009 * c.noise(0.6) + 0.009 * c.noise(0.16) + 0.006 * trowel + 0.012 * c.noise(0.006)
    return c, Maps(tint(tone), 0.12 * trowel + 0.12 * c.noise(0.02), rough=0.85 - 1.6 * (tone - 0.92), relief=1.0)


def granite():
    c = Canvas(0.8, 0.8, 1024, 29)
    dark = smooth(0.7, 1.5, c.noise(0.0045))
    light = smooth(0.9, 1.7, c.noise(0.006))
    return c, Maps(tint(0.72 - 0.42 * dark + 0.26 * light + 0.05 * c.noise(0.002)))


def carpet():
    """Moquette bouclée."""
    c = Canvas(0.8, 0.8, 768, 30)
    loops = np.sin(TAU * c.x / 0.0053 + 0.7 * c.noise(0.02)) * np.sin(TAU * c.y / 0.0053 + 0.7 * c.noise(0.02))
    tone = 0.87 + 0.06 * loops + 0.018 * c.noise(0.2) + 0.022 * c.noise(0.004)
    return c, Maps(tint(tone), 0.9 * loops + 0.35 * c.noise(0.004), relief=1.0)


# ---------------------------------------------------------------------------------------------------------------- murs

def paint():
    """Peinture mate : le grain du rouleau, à peine visible en lumière rasante."""
    c = Canvas(0.7, 0.7, 512, 41)
    return c, Maps(tint(np.ones((c.ny, c.nx))), 0.035 * c.noise(0.0028) + 0.05 * c.noise(0.02), relief=1.6)


def zellige():
    """Zellige 10 × 10 : chaque carreau a sa nuance et sa pente, l'émail ondule."""
    c = Canvas(0.8, 0.8, 1024, 42)
    ids, lx, ly, edge = c.grid(0.1, 0.1)
    waves = c.scatter(c.noise(0.03), ids)
    pool = c.scatter(c.noise(0.045), ids)
    rim = 1 - smooth(0.0005, 0.007, edge + 0.0012 * c.noise(0.004))
    face = tint(0.9 + 0.025 * pool - 0.07 * rim, c.per(ids, 0.012))
    color, height, on = tiled(c, ids, edge + 0.0005 * c.noise(0.006), joint=0.0016, face=face, grout="#d6d1c6", spread=0.075, depth=0.9, soft=0.003)
    tilt = (lx - 0.05) * c.per(ids, 14) + (ly - 0.05) * c.per(ids, 14)
    return c, Maps(color, height + (tilt + 0.17 * waves) * on, rough=0.95 - 0.75 * on, relief=1.7)


def metro():
    """Carreaux métro 15 × 7,5 biseautés."""
    c = Canvas(0.9, 0.9, 1024, 43)
    ids, _, _, edge = c.grid(0.15, 0.075, 0.5)
    face = tint(0.97 + 0.006 * c.noise(0.05))
    color, height, on = tiled(c, ids, edge, joint=0.0022, face=face, grout="#cfcac0", spread=0.012, depth=0.5)
    return c, Maps(color, height + 2.6 * np.clip((edge - 0.0015) / 0.009, 0, 1), rough=0.95 - 0.78 * on, relief=1.1)


def brick_height(c: Canvas):
    ids, _, _, edge = c.grid(0.23, 0.075, 0.5)
    rough_edge = edge + 0.0011 * c.noise(0.009) + 0.0006 * c.noise(0.003)
    on = smooth(0.0045, 0.0062, rough_edge)
    pores = 0.4 * c.noise(0.006) + 0.35 * c.noise(0.0022) - 1.2 * smooth(1.8, 2.8, c.noise(0.007))
    return ids, on, 4.2 * smooth(0.0040, 0.0075, rough_edge) + pores * on + 0.4 * (1 - on) * c.noise(0.003)


def brick_red():
    """Brique rouge, joint à la chaux."""
    c = Canvas(0.92, 0.9, 1024, 44)
    ids, on, height = brick_height(c)
    clay = np.array([rgb(h) for h in ("#86604f", "#8f6a55", "#795444", "#96755f", "#815a49", "#6d4a3d")])[c.rng.integers(0, 6, int(ids.max()) + 1)][ids]
    face = clay * (1 + 0.045 * c.noise(0.02) + 0.035 * c.noise(0.004))[..., None]
    lime = rgb("#b3a897") * (1 + 0.045 * c.noise(0.004))[..., None]
    return c, Maps(mix(lime, face, on), height, relief=1.0)


def brick_painted():
    """Brique peinte : même appareil, une seule teinte."""
    c = Canvas(0.92, 0.9, 1024, 44)
    ids, on, height = brick_height(c)
    return c, Maps(tint(0.84 + 0.11 * on + 0.012 * c.noise(0.01) + c.per(ids, 0.012) * on), height * 0.7, relief=0.8)


def rubble():
    """Pierres apparentes montées en assises, joints beurrés."""
    c = Canvas(1.6, 1.6, 1024, 45)
    x = (c.x + 0.011 * c.noise(0.09)) % c.w
    y = (c.y + 0.010 * c.noise(0.09)) % c.h
    rows = np.cumsum(np.r_[0, c.rng.uniform(0.09, 0.2, 11)])
    rows *= c.h / rows[-1]
    row = np.clip(np.searchsorted(rows, y, side="right") - 1, 0, 10)
    ids, edge = np.zeros(x.shape, int), np.zeros(x.shape)
    first = 0
    for r in range(11):
        cuts = np.cumsum(np.r_[0, c.rng.uniform(0.14, 0.42, 6)])
        cuts *= c.w / cuts[-1]
        here = row == r
        lx = (x[here] + c.w * r * 0.37) % c.w
        k = np.clip(np.searchsorted(cuts, lx, side="right") - 1, 0, 5)
        ids[here] = first + k
        gap_x = np.minimum(lx - cuts[k], cuts[k + 1] - lx)
        gap_y = np.minimum(y[here] - rows[r], rows[r + 1] - y[here])
        edge[here] = np.minimum(gap_x, gap_y) - 0.03 * np.exp(-(gap_x ** 2 + gap_y ** 2) / 0.0007)
        first += 6
    on = smooth(0.006, 0.013, edge + 0.002 * c.noise(0.01))
    tone = 0.86 + c.per(ids, 0.05) + 0.035 * c.noise(0.05) + 0.03 * c.noise(0.007)
    color = mix(rgb("#dcd0b8") * (0.96 + 0.03 * c.noise(0.006))[..., None], tint(tone, 0.035 + c.per(ids, 0.016)), on)
    height = 9 * smooth(0.004, 0.035, edge) + (1.1 * c.noise(0.05) + 0.5 * c.noise(0.008)) * on + 0.4 * c.noise(0.005)
    return c, Maps(color, height, relief=0.9)


def panelling():
    """Lambris peint : frises de 9 cm à rainure en V."""
    c = Canvas(0.9, 0.9, 768, 46)
    lx = c.x % 0.09
    edge = np.minimum(lx, 0.09 - lx)
    groove = 1 - smooth(0.0006, 0.0045, edge)
    fibre = c.noise(0.0025, 0.3)
    return c, Maps(tint(0.98 - 0.3 * groove ** 2 + 0.004 * fibre), -3 * groove + 0.03 * fibre, relief=1.1)


def slats():
    """Tasseaux de bois verticaux sur fond sombre."""
    pitch, width = 0.046, 0.031
    c = Canvas(20 * pitch, 2.4, 768, 47)
    ids, lx = np.floor(c.x / pitch).astype(int), c.x % pitch
    edge = np.minimum(lx, width - lx)
    on = smooth(-0.0004, 0.0012, edge)
    wood = boards(c, grain(), ids, c.y, lx, np.full(c.x.shape, 0.01), spread=0.05)
    shade = 0.75 + 0.25 * smooth(0, 0.004, edge)
    return c, Maps(mix(rgb("#1b1917"), wood.color * shade[..., None], on), 7 * smooth(-0.001, 0.003, edge) + 0.1 * wood.height, relief=0.7)


# ------------------------------------------------------------------------------------------------------------- façades

def roughcast():
    """Enduit gratté : grain serré, petits arrachements."""
    c = Canvas(1.5, 1.5, 1024, 51)
    grit = 0.6 * c.noise(0.0048) + 0.45 * c.noise(0.010)
    pits = smooth(1.3, 2.5, c.noise(0.011))
    tone = 0.94 + 0.02 * grit - 0.08 * pits + 0.004 * c.noise(0.35)
    return c, Maps(tint(tone, 0.004), 0.75 * grit - 1.5 * pits, relief=1.0)


def ashlar():
    """Pierre de taille 60 × 30, joint creux de 6 mm."""
    c = Canvas(1.8, 1.8, 1024, 52)
    ids, _, _, edge = c.grid(0.6, 0.3, 0.5)
    bed = c.scatter(0.02 * c.noise(0.25, 0.05) + 0.022 * c.noise(0.04) + 0.02 * c.noise(0.006) - 0.07 * smooth(1.7, 2.8, c.noise(0.012)), ids)
    color, height, on = tiled(c, ids, edge + 0.0006 * c.noise(0.02), joint=0.006, face=tint(0.92 + bed, 0.012), grout="#b9ad95", spread=0.03, depth=3.2, soft=0.005)
    return c, Maps(color, height + 9 * bed * on, relief=1.0)


def cladding():
    """Bardage bois vertical, lames de 14,5 cm et joint creux."""
    c = Canvas(8 * 0.15, 2.4, 1024, 53)
    ids, lx = np.floor(c.x / 0.15).astype(int), c.x % 0.15
    edge = np.minimum(lx, 0.15 - lx) - 0.0025
    wood = boards(c, grain(), ids, c.y, lx, np.maximum(edge, 0), spread=0.06)
    on = smooth(-0.0005, 0.001, edge)
    return c, Maps(mix(rgb("#16130f"), wood.color, on), wood.height + 4 * smooth(-0.001, 0.003, edge), relief=1.0)


# --------------------------------------------------------------------------------------------------------------- toits

def shingles(c: Canvas, w: float, h: float, *, lip: float, spread: float, gap: float, wave=None) -> Maps:
    """Rangs de tuiles qui se recouvrent : chacune monte vers son bord bas, qui fait de l'ombre au rang suivant."""
    ids, lx, ly, _ = c.grid(w, h, 0.5)
    down = np.clip((ly + 0.0012 * c.per(ids)) / h, 0, 1)
    side = np.minimum(lx, w - lx)
    shadow = 1 - 0.62 * np.exp(-(ly / 0.011)) - 0.5 * (1 - smooth(gap / 2, gap / 2 + 0.002, side))
    stain = 0.025 * c.noise(0.4) + 0.03 * c.noise(0.05) + 0.03 * c.noise(0.007)
    tone = 0.84 * (1 + c.per(ids, spread)) + stain
    height = lip * down + (lx / w - 0.5) * c.per(ids, lip * 0.12) + 0.35 * c.noise(0.006) - 2 * (1 - smooth(0, gap, side))
    if wave is not None:
        height = height + wave(lx / w)
    return Maps(tint(tone * np.clip(shadow, 0.12, 1), 0.01 + c.per(ids, 0.02)), height, relief=1.0)


def roof_mechanical():
    """Tuile mécanique à emboîtement, 22,5 cm de large, 33 cm de pureau."""
    c = Canvas(1.35, 1.98, 1024, 61)

    def wave(u):
        return 7 * np.cos(TAU * 2 * u) + 10 * np.exp(-((u - 0.93) / 0.05) ** 2)

    return c, shingles(c, 0.225, 0.33, lip=20, spread=0.055, gap=0.003, wave=wave)


def roof_flat():
    """Petite tuile plate de Champagne, 17 cm de large, 11 cm de pureau."""
    c = Canvas(1.36, 1.32, 1024, 62)
    return c, shingles(c, 0.17, 0.11, lip=11, spread=0.065, gap=0.003)


def roof_slate():
    c = Canvas(1.32, 1.2, 1024, 63)
    return c, shingles(c, 0.22, 0.12, lip=4.5, spread=0.09, gap=0.0025)


def seams(c: Canvas, pitch: float, width: float, rise: float) -> Maps:
    lx = np.abs((c.x + pitch / 2) % pitch - pitch / 2)
    rib = 1 - smooth(width / 2 - 0.003, width / 2 + 0.003, lx)
    foot = np.exp(-np.maximum(lx - width / 2, 0) / 0.006) * (1 - rib)
    return Maps(tint(0.95 + 0.012 * c.noise(0.3) - 0.4 * foot), rise * rib + 0.6 * c.noise(0.25), relief=0.35)


def roof_zinc():
    c = Canvas(1.0, 1.0, 768, 64)
    return c, seams(c, 0.5, 0.014, 25)


def roof_ribbed():
    """Bac acier : nervures tous les 25 cm."""
    c = Canvas(1.0, 1.0, 768, 65)
    return c, seams(c, 0.25, 0.034, 30)


# (dossier, fonction, avec carte de couleur ?)
SURFACES = {
    "parquet": ("floors/parquet", parquet), "herringbone": ("floors/herringbone", herringbone), "chevron": ("floors/chevron", chevron),
    "tiles": ("floors/tiles-60", tiles), "tiles_30": ("floors/tiles-30", tiles_30), "marble_check": ("floors/damier", marble_check),
    "cabochon": ("floors/cabochon", cabochon), "tomettes": ("floors/tomettes", tomettes), "terrazzo": ("floors/terrazzo", terrazzo),
    "limestone": ("floors/limestone", limestone), "carpet": ("floors/carpet", carpet), "concrete": ("stone/concrete", concrete),
    "granite": ("stone/granite", granite), "paint": ("walls/paint", paint), "zellige": ("walls/zellige", zellige), "metro": ("walls/metro", metro),
    "brick_red": ("walls/brick-red", brick_red), "brick_painted": ("walls/brick-painted", brick_painted), "rubble": ("walls/rubble", rubble),
    "panelling": ("walls/panelling", panelling), "slats": ("walls/slats", slats), "roughcast": ("walls/roughcast", roughcast),
    "ashlar": ("walls/ashlar", ashlar), "cladding": ("walls/cladding", cladding), "roof_mechanical": ("roofs/mechanical", roof_mechanical),
    "roof_flat": ("roofs/flat", roof_flat), "roof_slate": ("roofs/slate", roof_slate), "roof_zinc": ("roofs/zinc", roof_zinc),
    "roof_ribbed": ("roofs/ribbed", roof_ribbed), **PATTERNS,
}


def main() -> None:
    wanted = sys.argv[1:] or list(SURFACES)
    unknown = [n for n in wanted if n not in SURFACES]
    if unknown:
        raise SystemExit(f"Matière inconnue : {', '.join(unknown)}. Connues : {', '.join(SURFACES)}")
    for name in wanted:
        folder, make = SURFACES[name]
        canvas, maps = make()
        save(folder, canvas, maps, color=name != "paint")


if __name__ == "__main__":
    main()
