"""
Matières à motifs : carreaux de ciment, papiers peints, fresques, éclats de granito. Formes dessinées ici, aucune image
tierce, aucun motif de marque.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from surface_kit import TAU, Canvas, Maps, mix, rgb, smooth, tiled, tint


# --------------------------------------------------------------------------------------------------------------- dessin

class Sheet:
    """Dessin en niveaux de gris ou en couleur, en mètres, qui se referme sur les bords."""

    def __init__(self, c: Canvas, base):
        self.c, self.k = c, c.nx / c.w
        self.img = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8), "RGB") if isinstance(base, np.ndarray) else Image.new("RGB", (c.nx, c.ny), base)
        self.draw = ImageDraw.Draw(self.img)

    def _copies(self, pts, margin):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        for ox in (-self.c.w, 0, self.c.w):
            for oy in (-self.c.h, 0, self.c.h):
                if max(xs) + ox + margin < 0 or min(xs) + ox - margin > self.c.w or max(ys) + oy + margin < 0 or min(ys) + oy - margin > self.c.h:
                    continue
                yield [((x + ox) * self.k, (y + oy) * self.k) for x, y in pts]

    def polygon(self, pts, fill):
        for p in self._copies(pts, 0):
            self.draw.polygon(p, fill=fill)

    def line(self, pts, fill, width):
        for p in self._copies(pts, width):
            self.draw.line(p, fill=fill, width=max(1, round(width * self.k)), joint="curve")

    def disc(self, x, y, r, fill):
        self.polygon([(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, TAU, 40, endpoint=False)], fill)

    def array(self) -> np.ndarray:
        return np.asarray(self.img, float) / 255


def grey(v: float):
    return (round(v * 255),) * 3


def hexa(h: str):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def chips(c: Canvas, base: np.ndarray, palette, count: int, sizes) -> np.ndarray:
    """Éclats de marbre anguleux, sans chevauchement grossier."""
    sheet = Sheet(c, base)
    placed: list[tuple[float, float, float]] = []
    for _ in range(count * 6):
        if len(placed) >= count:
            break
        r = sizes[0] + (sizes[1] - sizes[0]) * c.rng.random() ** 2.2
        x, y = c.rng.random() * c.w, c.rng.random() * c.h
        if any(min(abs(x - a), c.w - abs(x - a)) ** 2 + min(abs(y - b), c.h - abs(y - b)) ** 2 < (0.86 * (r + s)) ** 2 for a, b, s in placed):
            continue
        placed.append((x, y, r))
        turns = np.sort(c.rng.random(c.rng.integers(5, 9)) + np.arange(0, 1, 1)[0]) * TAU
        sx, sy, rot = c.rng.uniform(0.65, 1.1), c.rng.uniform(0.6, 1.0), c.rng.random() * TAU
        pts = [(sx * r * math.cos(a), sy * r * math.sin(a)) for a in turns]
        sheet.polygon([(x + p * math.cos(rot) - q * math.sin(rot), y + p * math.sin(rot) + q * math.cos(rot)) for p, q in pts], hexa(palette[c.rng.integers(len(palette))]))
    return sheet.array()


# --------------------------------------------------------------------------------------------------- carreaux de ciment

def cement(design, colors: tuple[str, str, str], seed: int):
    """Carreaux de ciment 20 × 20. `design(p, q)` : 0, 1 ou 2 (fond, moyen, foncé) pour p, q de -1 à 1."""
    c = Canvas(0.8, 0.8, 1024, seed)
    ids, lx, ly, edge = c.grid(0.2, 0.2)
    zone = design(lx / 0.1 - 1, ly / 0.1 - 1)
    palette = np.array([rgb(h) for h in colors])
    wear = 1 + 0.022 * c.scatter(c.noise(0.03), ids) + 0.016 * c.noise(0.004)
    color, height, on = tiled(c, ids, edge, joint=0.0014, face=palette[zone] * wear[..., None], grout="#a8a196", spread=0.022, depth=0.4)
    return c, Maps(color, height, rough=0.95 - 0.3 * on, relief=1.2)


def star(p, q):
    """Étoile à huit branches et quarts de rosace aux coins."""
    a, b = np.abs(p), np.abs(q)
    square, diamond = np.maximum(a, b), (a + b) / math.sqrt(2)
    r_corner = np.hypot(1 - a, 1 - b)
    zone = np.zeros(p.shape, int)
    zone[np.minimum(square, diamond) < 0.56] = 2
    zone[np.minimum(square, diamond) < 0.44] = 0
    zone[np.minimum(square, diamond) < 0.30] = 1
    zone[np.hypot(p, q) < 0.12] = 2
    zone[r_corner < 0.52] = 1
    zone[r_corner < 0.38] = 0
    zone[r_corner < 0.24] = 2
    return zone


def petals(p, q):
    """Quatre pétales en diagonale dans un cercle."""
    a, b = np.abs(p), np.abs(q)
    r = np.hypot(p, q)
    petal = np.maximum(np.hypot(a - 1.02, b - 0.02), np.hypot(a - 0.02, b - 1.02)) < 0.98
    zone = np.zeros(p.shape, int)
    zone[(r > 0.86) & (r < 0.98)] = 1
    zone[petal & (r < 0.86)] = 2
    zone[petal & (np.maximum(np.hypot(a - 1.02, b - 0.02), np.hypot(a - 0.02, b - 1.02)) < 0.86) & (r < 0.86)] = 1
    zone[r < 0.13] = 0
    zone[np.hypot(1 - a, 1 - b) < 0.3] = 2
    return zone


# ------------------------------------------------------------------------------------------------------- papiers peints

def paper(c: Canvas, color: np.ndarray) -> Maps:
    """Papier intissé : un grain très fin."""
    return Maps(color * (1 + 0.006 * c.noise(0.0022))[..., None], 0.05 * c.noise(0.0025), relief=1.0)


def stripes():
    """Rayures de 5,3 cm ton sur ton, filet fin."""
    c = Canvas(0.53, 0.53, 1024, 71)
    lx = c.x % 0.106
    band = smooth(0.0265 - 0.0004, 0.0265 + 0.0004, np.abs(lx - 0.053))
    thread = 1 - smooth(0.0006, 0.0012, np.abs(np.abs(lx - 0.053) - 0.0325))
    return c, paper(c, tint(0.86 + 0.12 * band - 0.1 * thread))


def leaf(sheet: Sheet, x, y, angle, size, tone, vein):
    """Feuille de bananier : contour souple, nervure centrale, nervures latérales."""
    ca, sa = math.cos(angle), math.sin(angle)
    bend = 0.18 * size

    def at(t, side):
        """t le long de la feuille (0 tige, 1 pointe), side en travers (-1 à 1)."""
        half = 0.27 * size * math.sin(math.pi * min(1, t ** 0.72)) ** 0.8 if 0 < t < 1 else 0
        px, py = t * size, side * half + bend * t * t
        return x + px * ca - py * sa, y + px * sa + py * ca

    ts = np.linspace(0, 1, 26)
    sheet.polygon([at(t, 1) for t in ts] + [at(t, -1) for t in ts[::-1]], grey(tone))
    for t in np.linspace(0.12, 0.88, 13):
        for side in (-1, 1):
            sheet.line([at(t, 0), at(min(0.99, t + 0.07), side * 0.6), at(min(0.995, t + 0.10), side * 0.96)], grey(vein), 0.0011)
    sheet.line([at(t, 0) for t in ts], grey(vein), 0.0032)


def foliage():
    """Grand feuillage ton sur ton."""
    c = Canvas(1.06, 1.06, 1024, 72)
    sheet = Sheet(c, grey(0.97))
    for tone, vein, count, size in ((0.9, 0.95, 16, 0.42), (0.8, 0.9, 13, 0.36), (0.68, 0.82, 9, 0.3)):
        for i in range(count):
            x, y = (i * 0.618034 + c.rng.uniform(-0.05, 0.05)) % 1 * c.w, (i + c.rng.random()) / count * c.h
            leaf(sheet, x, y, -math.pi / 2 + c.rng.normal(0, 0.75), size * c.rng.uniform(0.8, 1.15), tone, vein)
    return c, paper(c, sheet.array())


def fans():
    """Éventails Art déco : écailles à filets concentriques."""
    r = 0.0884
    c = Canvas(6 * r, 6 * r, 1024, 73)
    sheet = Sheet(c, grey(0.96))
    for row in range(-2, 15):
        for col in range(-1, 5):
            x, y = (col * 2 + row % 2) * r, row * r / 2
            for k, tone in ((1.0, 0.7), (0.965, 0.97), (0.8, 0.74), (0.775, 0.965), (0.6, 0.74), (0.575, 0.96), (0.4, 0.74), (0.375, 0.955), (0.2, 0.72)):
                sheet.draw.ellipse([(x - r * k) * sheet.k, (y - r * k) * sheet.k, (x + r * k) * sheet.k, (y + r * k) * sheet.k], fill=grey(tone))
    return c, paper(c, sheet.array())


def suns():
    """Soleils et arcs, pour une chambre d'enfant."""
    c = Canvas(0.6, 0.6, 1024, 74)
    sheet = Sheet(c, grey(0.985))
    for i, (x, y) in enumerate([(0.1, 0.1), (0.4, 0.1), (0.25, 0.25), (0.55, 0.25), (0.1, 0.4), (0.4, 0.4), (0.25, 0.55), (0.55, 0.55)]):
        if i % 2:
            sheet.disc(x, y, 0.017, grey(0.76))
            for a in np.linspace(0, TAU, 12, endpoint=False):
                sheet.line([(x + 0.024 * math.cos(a), y + 0.024 * math.sin(a)), (x + 0.036 * math.cos(a), y + 0.036 * math.sin(a))], grey(0.8), 0.0034)
            continue
        for r, tone in ((0.042, 0.72), (0.029, 0.84), (0.016, 0.78)):
            sheet.line([(x + r * math.cos(a), y + 0.014 + r * math.sin(a)) for a in np.linspace(-math.pi, 0, 24)], grey(tone), 0.0075)
    return c, paper(c, sheet.array())


def lattice():
    """Losanges à double filet."""
    c = Canvas(0.48, 0.64, 1024, 75)
    a, b = c.x / 0.12, c.y / 0.16
    d1, d2 = np.abs((a + b) % 1 - 0.5), np.abs((a - b) % 1 - 0.5)
    near = np.minimum(d1, d2) * 0.096
    line = (1 - smooth(0.0010, 0.0017, near)) + 0.75 * (1 - smooth(0.0004, 0.0010, np.abs(near - 0.0052)))
    return c, paper(c, tint(0.975 - 0.24 * np.clip(line, 0, 1)))


def mountains():
    """Fresque : crêtes dans la brume, du sol au plafond (2,70 m d'un étage à l'autre)."""
    c = Canvas(3.6, 2.7, 1024, 76)
    u = c.x[0] / c.w
    tone = np.broadcast_to(np.linspace(1.0, 0.93, c.ny)[:, None], (c.ny, c.nx)).copy()
    for k in range(6):
        ridge = 1.02 + 0.27 * k + sum(c.rng.normal(0, 0.16) / (f ** 1.05) * np.sin(TAU * (f * u + c.rng.random())) for f in range(1, 42))
        depth = c.y - ridge[None, :]
        shade = 0.9 - 0.115 * k
        mist = shade + (1 - shade) * 0.55 * smooth(0.0, 0.5, depth)
        tone = np.where(depth > 0, mist, tone)
    return c, paper(c, tint(tone, -0.02 * (1 - tone)))


PATTERNS = {
    "cement_blue": ("floors/ciment-bleu", lambda: cement(star, ("#e9e4d8", "#7f99ab", "#33485c"), 31)),
    "cement_black": ("floors/ciment-noir", lambda: cement(star, ("#ebe7de", "#a39e95", "#2c2c2e"), 32)),
    "cement_ochre": ("floors/ciment-ocre", lambda: cement(petals, ("#efe6d4", "#cf9a68", "#8a4a33"), 33)),
    "cement_sage": ("floors/ciment-sauge", lambda: cement(petals, ("#ece8da", "#a8b69b", "#53664f"), 34)),
    "stripes": ("walls/papier-rayures", stripes), "foliage": ("walls/papier-feuillage", foliage), "fans": ("walls/papier-eventails", fans),
    "suns": ("walls/papier-soleils", suns), "lattice": ("walls/papier-losanges", lattice), "mountains": ("walls/fresque-montagnes", mountains),
}
