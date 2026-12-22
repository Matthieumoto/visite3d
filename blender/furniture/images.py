#!/usr/bin/env python3
"""
Images des meubles maison, en plus des matières de textures.py : public/textures/lib/*.webp (aucune image tierce)

    /usr/bin/python3 blender/furniture/images.py [nom…]        (numpy + Pillow ; sans nom : toutes)

Même principe que textures.py : motifs qui se répètent sans raccord, presque blancs, teintés par la couleur du matériau.
"""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from textures import OUT, TAU, grid, noise, normal_map, save, smooth


def toile(n: int, fils: int, seed: int) -> np.ndarray:
    """Trame de tissu dessus-dessous, de 0 (creux) à 1 (fil) ; `fils` pair pour rester périodique."""
    u, v = grid(n, n)
    a, b = np.abs(np.sin(np.pi * fils * u)) ** 0.8, np.abs(np.sin(np.pi * fils * v)) ** 0.8
    dessus = 0.5 + 0.5 * np.sin(np.pi * fils * u) * np.sin(np.pi * fils * v) / (a * b + 0.15)
    haut = np.maximum(a * (0.55 + 0.45 * dessus), b * (1 - 0.45 * dessus))
    return haut + 0.06 * noise(n, n, 6, 60, seed) + 0.06 * noise(n, n, 60, 6, seed + 1)


def cane() -> None:
    """Cannage : paires de brins droits et diagonales, trous octogonaux sombres (4 mailles par image)."""
    n, k = 256, 4
    u, v = grid(n, n)
    x, y = u * k, v * k

    def brin(d: np.ndarray, centre: float, r: float) -> np.ndarray:
        ecart = np.abs((d - centre + 0.5) % 1.0 - 0.5)
        return np.sqrt(np.clip(1 - (ecart / r) ** 2, 0, 1))
    droits = [np.maximum(brin(a, 0.105, 0.078), brin(a, -0.105, 0.078)) * (0.86 + s * 0.12 * np.cos(TAU * b)) for a, b, s in ((x, y, 1), (y, x, -1))]
    biais = [brin(x + s * y, 0.5, 0.1) * 0.93 for s in (1, -1)]                 # 0,1 le long de x = 0,07 en travers du brin
    haut = np.maximum.reduce([*droits, *biais])
    paille = 0.8 + 0.2 * haut + 0.025 * noise(n, n, 30, 30, 101)
    save("cane_color", 0.27 + (paille - 0.27) * smooth(0.05, 0.5, haut))
    save("cane_normal", normal_map(haut, 2.4), 84)


def quilt() -> None:
    """Matelassé : losanges gonflés entre deux piqûres (2 par image), sur une toile fine."""
    n = 512
    u, v = grid(n, n)
    bombe = (np.abs(np.sin(TAU * (u + v))) * np.abs(np.sin(TAU * (u - v)))) ** 0.38
    fil = toile(n, 80, 111)
    save("quilt_color", np.clip(1 - 0.3 * (1 - bombe) ** 2.2 - 0.07 * (1 - fil), 0, 1))
    save("quilt_normal", normal_map(13 * bombe + 0.5 * noise(n, n, 9, 9, 113) + 0.7 * fil, 1.0), 84)


def stripe() -> None:
    """Rayures de coutil le long de V, ton sur ton : une large entre deux filets, deux fois par image."""
    n = 512
    u, _ = grid(n, n)
    d = np.abs((u * 2) % 1.0 - 0.5)                                             # distance à la rayure, 1 = 8 cm
    bande = np.maximum(1 - smooth(0.082, 0.09, d), smooth(0.146, 0.152, d) * (1 - smooth(0.182, 0.188, d)))
    fil = toile(n, 64, 121)
    save("stripe_color", np.clip((1 - 0.2 * (1 - fil)) * (1 - 0.42 * bande), 0, 1))


def etoile(x: np.ndarray, y: np.ndarray, r: float, tour: float) -> np.ndarray:
    """Étoile à cinq branches un peu rondes, centrée à l'origine : 1 dedans, 0 dehors."""
    a = np.abs((np.arctan2(y, x) + tour) % (TAU / 5) - TAU / 10)                # 0 = pointe, TAU / 10 = creux
    creux = 0.52 * r
    bord = r * creux * np.sin(TAU / 10) / (r * np.sin(a) + creux * np.sin(TAU / 10 - a))
    return 1 - smooth(0.96, 1.04, np.hypot(x, y) / bord)


def stars() -> None:
    """Semis d'étoiles pour le linge d'enfant : fond clair, étoiles un ton plus foncé."""
    n = 512
    u, v = grid(n, n)
    motif = np.zeros((n, n))
    for cx, cy, r, tour in ((0.2, 0.22, 0.062, 0.2), (0.7, 0.12, 0.04, 0.9), (0.47, 0.5, 0.05, 0.5), (0.93, 0.44, 0.062, 1.1), (0.18, 0.74, 0.042, 0.0), (0.68, 0.8, 0.064, 0.7), (0.42, 0.95, 0.036, 0.3), (0.44, 0.26, 0.03, 0.8), (0.9, 0.7, 0.032, 0.1), (0.42, 0.73, 0.03, 1.0), (0.05, 0.5, 0.034, 0.6), (0.93, 0.92, 0.03, 0.4), (0.7, 0.55, 0.03, 0.2)):
        x, y = (u - cx + 0.5) % 1.0 - 0.5, (v - cy + 0.5) % 1.0 - 0.5
        motif = np.maximum(motif, etoile(x, y, r, tour))
    save("stars_color", np.clip(1 - 0.34 * motif + 0.012 * noise(n, n, 120, 120, 131), 0, 1))


def cord() -> None:
    """Velours côtelé : côtes de 8 mm le long de V, dix par image."""
    n, k = 256, 10
    u, v = grid(n, n)
    cote = np.abs(np.sin(np.pi * k * (u + 0.0016 * noise(n, n, 3, 5, 141)))) ** 0.62
    poil = noise(n, n, 60, 26, 142)
    save("cord_color", np.clip(0.6 + 0.4 * cote + 0.028 * poil * cote + 0.012 * noise(n, n, 5, 3, 143), 0, 1))
    save("cord_normal", normal_map(5.2 * cote + 0.16 * poil, 1.0), 84)


def curl() -> None:
    """Bouclette : fils frisés serrés, creux un peu plus sombres, sans grandes taches."""
    n = 320
    crete = [np.clip(1 - np.abs(noise(n, n, f, f, g)) / 0.85, 0, 1) for f, g in ((21, 151), (24, 152), (36, 153))]
    haut = np.maximum(crete[0], 0.94 * crete[1]) * 0.8 + 0.2 * crete[2]
    haut = haut / haut.max()
    save("curl_color", np.clip(0.87 + 0.15 * haut ** 0.8 + 0.006 * noise(n, n, 5, 5, 154), 0, 1))
    save("curl_normal", normal_map(4.2 * haut + 0.2 * noise(n, n, 60, 60, 155), 1.0), 76)


def marble() -> None:
    """Marbre clair : voile gris très doux, veines fines et cassées en biais, d'épaisseur régulière."""
    n = 1024
    u, v = grid(n, n)
    ondule = 0.75 * noise(n, n, 2.0, 2.0, 161) + 0.26 * noise(n, n, 7, 7, 162) + 0.05 * noise(n, n, 26, 26, 163)
    out = 0.962 + 0.016 * noise(n, n, 2.6, 2.6, 164)
    for pas, large, force, g in ((1, 2.6, 0.34, 165), (2, 1.6, 0.24, 166), (3, 1.0, 0.16, 167)):
        phase = np.sin(TAU * pas * (u + v) + (1.5 + 0.25 * pas) * ondule + pas)
        pente = np.hypot((np.roll(phase, -1, 1) - np.roll(phase, 1, 1)) / 2, (np.roll(phase, -1, 0) - np.roll(phase, 1, 0)) / 2)
        ecart = np.abs(phase) / np.maximum(pente, 0.0035)                       # distance à la veine, en pixels
        present = smooth(-0.3, 1.2, noise(n, n, 3.2, 3.2, g))
        out = out - force * present * np.exp(-(ecart / large) ** 2) - 0.055 * present * np.exp(-(ecart / 26) ** 2)
    save("marble_color", np.dstack([out, out * 1.002, out * 1.008]), 80)


def travertine() -> None:
    """Travertin : strates horizontales beiges, trous allongés dans le sens des couches."""
    n = 1024
    u, v = grid(n, n)
    onde = 0.012 * noise(n, n, 2, 2, 171)
    couches = noise(n, n, 1.6, 26, 172) * 0.55 + noise(n, n, 1.1, 9, 173) * 0.5 + noise(n, n, 4, 70, 174) * 0.25
    couches = 0.5 + 0.5 * np.tanh(0.9 * couches + 0.8 * np.sin(TAU * (6 * v + 8 * onde)))
    trous = smooth(1.75, 2.35, noise(n, n, 34, 90, 175) + 0.75 * noise(n, n, 2.5, 14, 176))
    ton = 0.985 - 0.14 * couches + 0.012 * noise(n, n, 60, 60, 177) - 0.26 * trous
    save("travertine_color", np.dstack([ton, ton * (0.985 - 0.035 * couches), ton * (0.95 - 0.085 * couches)]), 80)
    creux = trous.reshape(n // 2, 2, n // 2, 2).mean(axis=(1, 3))               # relief deux fois moins fin : 3 fois plus léger
    save("travertine_normal", normal_map(-2.4 * creux, 1.0), 78)


def birch() -> None:
    """Écorce de bouleau, le tronc le long de U : peau blanche, traits sombres en travers, quelques cicatrices noires."""
    n = 512
    peau = 0.93 + 0.022 * noise(n, n, 3, 3, 181) + 0.014 * noise(n, n, 90, 12, 182)
    traits = smooth(1.55, 2.0, noise(n, n, 62, 6, 183) + 0.55 * noise(n, n, 7, 4, 184))
    cicatrices = smooth(2.05, 2.35, noise(n, n, 11, 4.5, 185))
    sombre = np.clip(0.7 * traits + cicatrices, 0, 1)
    out = peau * (1 - sombre) + 0.17 * sombre
    save("birch_color", np.dstack([out, out * 0.985, out * (0.955 - 0.03 * sombre)]), 80)


IMAGES = {f.__name__: f for f in (cane, quilt, stripe, stars, cord, curl, marble, travertine, birch)}

# --------------------------------------------------------------------------- dessins entiers : tapis et affiches
# Une image par pièce (matière « unit », v = 0 en haut), dessinée quatre fois plus grande puis réduite.

MARINE, IVOIRE, OCRE, SAUGE, BRIQUE, CIEL = "#27344b", "#eadfc7", "#c8994d", "#8b9b83", "#9c4431", "#86a2b0"


class Dessin:
    """Feuille de large × haut unités, origine en haut à gauche ; fond None = transparent (le fond teinté du meuble se voit)."""

    FIN = 4

    def __init__(self, nx: int, ny: int, large: float, haut: float, fond: str | None = None) -> None:
        self.n, self.ex, self.ey = (nx, ny), nx * self.FIN / large, ny * self.FIN / haut
        self.im = Image.new("RGBA", (nx * self.FIN, ny * self.FIN), fond or (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def aplat(self, pts, couleur: str | None) -> None:
        self.d.polygon([(x * self.ex, y * self.ey) for x, y in pts], fill=couleur or (0, 0, 0, 0))

    def rect(self, x0: float, y0: float, x1: float, y1: float, couleur: str | None) -> None:
        self.aplat([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], couleur)

    def rond(self, x: float, y: float, r: float, couleur: str | None, ry: float | None = None, n: int = 40) -> None:
        self.aplat([(x + r * np.cos(a), y + (ry or r) * np.sin(a)) for a in np.linspace(0, TAU, n, endpoint=False)], couleur)

    def trait(self, pts, couleur: str, gros: float, fin: float | None = None) -> None:
        """Ligne à bouts ronds, d'épaisseur `gros` au départ et `fin` à l'arrivée."""
        p = np.asarray(pts, float)
        r = np.linspace(gros, gros if fin is None else fin, len(p)) / 2
        for i, (a, b) in enumerate(zip(p, p[1:])):
            t = (b - a) / (np.hypot(*(b - a)) + 1e-9)
            n = np.array([-t[1], t[0]])
            self.aplat([a + n * r[i], b + n * r[i + 1], b - n * r[i + 1], a - n * r[i]], couleur)
        for q, e in zip(p, r):
            self.rond(*q, e, couleur, n=14)

    def pixels(self) -> np.ndarray:
        """Image réduite, de 0 à 1 (rouge, vert, bleu, opacité)."""
        return np.array(self.im.resize(self.n, Image.LANCZOS), float) / 255


def garder(nom: str, img: np.ndarray, qualite: int = 80) -> None:
    """Enregistre une image avec sa transparence (quatre canaux) ou opaque (trois). webp étale lui-même la couleur sous les pixels vides."""
    path = os.path.join(OUT, f"{nom}.webp")
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, quality=qualite, alpha_quality=40, method=6)
    print(f"{nom:16s} {img.shape[1]}x{img.shape[0]}  {os.path.getsize(path) / 1024:.0f} Ko")


def courbe(points, n: int = 12, ferme: bool = False) -> np.ndarray:
    """Ligne souple (Catmull-Rom) passant par les points."""
    p = [np.array(q, float) for q in points]
    p = [p[-1], *p, p[0], p[1]] if ferme else [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out if ferme else [*out, p[-2][None]])


def festons(cx: float, cy: float, rx: float, ry: float, n: int, creux: float, a0: float = 0.0, a1: float = TAU, pas: int = 240) -> list:
    """Contour à n lobes arrondis (n sur le tour), centré, le premier lobe sur l'axe horizontal."""
    a = np.linspace(a0, a1, pas)
    r = 1 - creux * (1 - np.abs(np.cos(n * a / 2)) ** 0.7)
    return list(zip(cx + rx * r * np.cos(a), cy + ry * r * np.sin(a)))


def rosace(d: Dessin, x: float, y: float, r: float, petales: str, bord: str, coeur: str, n: int = 8) -> None:
    for k, c, creux in ((1.0, bord, 0.16), (0.86, petales, 0.2), (0.46, bord, 0.12), (0.34, coeur, 0.0), (0.13, bord, 0.0)):
        d.aplat(festons(x, y, r * k, r * k, n, creux, pas=90), c)


def limbe(x: float, y: float, angle: float, long: float, large: float, courbure: float = 0.25) -> tuple:
    """Contour (un bord puis l'autre, 18 points chacun) et nervure d'une feuille pointue, un peu courbée, attachée en (x, y)."""
    t = np.linspace(0, 1, 18)
    demi, axe = large / 2 * np.sin(np.pi * t ** 0.8) ** 0.85, courbure * long * t ** 2
    ca, sa = np.cos(angle), np.sin(angle)

    def pose(u, v):
        return list(zip(x + u * ca - v * sa, y + u * sa + v * ca))
    return pose(np.concatenate([long * t, long * t[::-1]]), np.concatenate([axe + demi, (axe - demi)[::-1]])), pose(long * t, axe)


def feuille(d: Dessin, x: float, y: float, angle: float, long: float, large: float, couleur: str, courbure: float = 0.25, nerf: str | None = None) -> None:
    contour, axe = limbe(x, y, angle, long, large, courbure)
    d.aplat(contour, couleur)
    if nerf:
        d.trait(axe[1:-3], nerf, large * 0.09, large * 0.03)


def palmette(d: Dessin, x: float, y: float, r: float, angle: float, couleurs) -> None:
    """Fleur de profil des tapis d'Orient : gouttes emboîtées, tournées vers `angle`."""
    a = np.linspace(-np.pi, np.pi, 100)
    for k, c in zip((1.0, 0.84, 0.58, 0.32), couleurs):
        rho = r * k * (0.5 + 0.5 * np.cos(a)) ** 0.62 * (1 + (0.07 * np.abs(np.sin(5.5 * a)) if k > 0.8 else 0)) * 1.25
        cote = 1.15 * rho * np.sin(a)
        d.aplat(list(zip(x + rho * np.cos(a) * np.cos(angle) - cote * np.sin(angle), y + rho * np.cos(a) * np.sin(angle) + cote * np.cos(angle))), c)


def rinceau(d: Dessin, pts, tige: str, feuilles: str, gros: float, long: float, pas: int = 9, nerf: str | None = None) -> None:
    """Tige souple garnie de feuilles de part et d'autre."""
    p = courbe(pts, 16)
    d.trait(p, tige, gros, gros * 0.7)
    for j, i in enumerate(range(pas // 2, len(p) - 2, pas)):
        t = np.arctan2(*(p[i + 1] - p[i])[::-1])
        s = 1 if j % 2 else -1
        feuille(d, *p[i], t + s * 0.75, long, long * 0.4, feuilles, s * -0.22, nerf)


def rug_persian() -> None:
    """Quart de tapis persan, milieu du tapis en haut à gauche, le reste par symétrie. Le champ est transparent."""
    L, H = 1.0, 1.39
    d = Dessin(512, 512, L, H)

    def bande(marge: float, nx: int, ny: int):
        """Points réguliers le long des deux côtés : position, sens de la marche, côté extérieur, rang."""
        for i in range(ny + 1):
            yield (L - marge, i * (H - marge) / ny), (0.0, 1.0), (1.0, 0.0), i, i < ny, (H - marge) / ny
        for i in range(nx + 1):
            yield (i * (L - marge) / nx, H - marge), (1.0, 0.0), (0.0, 1.0), i, i < nx, (L - marge) / nx

    # champ : une tige fleurie dans la bande qui sépare le médaillon des écoinçons
    X, Y = L - 0.322, H - 0.322
    fleurs = [(0.11, 0.86, OCRE, MARINE), (0.3, 0.85, CIEL, IVOIRE), (0.28, 0.67, IVOIRE, BRIQUE), (0.46, 0.67, OCRE, MARINE), (0.43, 0.46, IVOIRE, BRIQUE), (0.6, 0.42, CIEL, IVOIRE), (0.5, 0.2, OCRE, MARINE), (0.64, 0.14, IVOIRE, BRIQUE), (0.0, 0.93, IVOIRE, BRIQUE)]
    tige = [(0.0, 1.02), (0.13, 0.93), (0.2, 0.8), (0.34, 0.74), (0.41, 0.6), (0.52, 0.52), (0.5, 0.36), (0.6, 0.27), (0.57, 0.12), (0.63, 0.0)]
    pris = np.vstack([courbe(tige), [f[:2] for f in fleurs]])
    hasard = np.random.default_rng(5)
    for x, y in hasard.uniform((0.015, 0.02), (X - 0.02, Y - 0.02), (5000, 2)):     # semis de fleurettes là où il reste de la place
        libre = (x / 0.425) ** 2 + (y / 0.64) ** 2 > 1 and ((X - x) / 0.39) ** 2 + ((Y - y) / 0.5) ** 2 > 1 and not (x < 0.14 and y < 0.86) and not (y < 0.09 and x < 0.56)
        if libre and np.hypot(*(pris - (x, y)).T).min() > 0.05:
            pris = np.vstack([pris, (x, y)])
            a, c = hasard.uniform(0, TAU), (IVOIRE, OCRE, CIEL)[len(pris) % 3]
            for s in (-0.5, 0.5):
                feuille(d, x, y, a + s, 0.038, 0.014, SAUGE, 0.3 * s)
            rosace(d, x, y, 0.0165, c, MARINE, BRIQUE, 5)
    rinceau(d, tige, IVOIRE, IVOIRE, 0.007, 0.062, 7, BRIQUE)
    for x, y, c, o in fleurs:
        rosace(d, x, y, 0.034, c, MARINE, o, 6)
    # écoinçon
    for k, c in ((1.0, MARINE), (0.972, IVOIRE)):
        d.aplat([(X, Y), *festons(X, Y, 0.37 * k, 0.47 * k, 16, 0.1, np.pi, 1.5 * np.pi)], c)
    rinceau(d, [(X - 0.03, Y - 0.41), (X - 0.09, Y - 0.32), (X - 0.05, Y - 0.22), (X - 0.12, Y - 0.14), (X - 0.2, Y - 0.06), (X - 0.27, Y - 0.1), (X - 0.33, Y - 0.03)], SAUGE, SAUGE, 0.006, 0.05, 7, MARINE)
    for x, y, r, c in ((0.115, 0.145, 0.055, BRIQUE), (0.045, 0.3, 0.03, CIEL), (0.235, 0.045, 0.03, CIEL), (0.03, 0.05, 0.036, OCRE), (0.17, 0.24, 0.024, OCRE)):
        rosace(d, X - x, Y - y, r, c, MARINE, IVOIRE if c != CIEL else BRIQUE)
    # médaillon et ses pendentifs
    d.trait([(0, 0.58), (0, 0.84)], IVOIRE, 0.012)
    d.trait([(0.38, 0), (0.56, 0)], IVOIRE, 0.012)
    palmette(d, 0, 0.625, 0.115, np.pi / 2, (IVOIRE, MARINE, OCRE, IVOIRE))
    palmette(d, 0, 0.775, 0.05, np.pi / 2, (IVOIRE, BRIQUE, OCRE, IVOIRE))
    palmette(d, 0.405, 0, 0.075, 0, (IVOIRE, MARINE, OCRE, IVOIRE))
    for k, c in ((1.0, IVOIRE), (0.968, BRIQUE), (0.935, MARINE)):
        d.aplat(festons(0, 0, 0.4 * k, 0.6 * k, 12, 0.13), c)
    tour = [(0.4 * q * np.cos(a), 0.6 * q * np.sin(a)) for a, q in ((j * TAU / 24, 0.76 if j % 2 else 0.64) for j in range(-1, 9))]
    rinceau(d, tour, SAUGE, SAUGE, 0.006, 0.046, 6, IVOIRE)
    for j in range(7):
        a = j * TAU / 24
        x, y = 0.4 * 0.71 * np.cos(a), 0.6 * 0.71 * np.sin(a)
        if j % 2:
            palmette(d, 0.8 * x, 0.8 * y, 0.05, np.arctan2(y, x), (IVOIRE, BRIQUE, OCRE, IVOIRE))
        else:
            rosace(d, x, y, 0.04, OCRE if j % 4 else CIEL, IVOIRE, BRIQUE)
    for k, c in ((0.47, IVOIRE), (0.44, BRIQUE), (0.415, IVOIRE)):
        d.aplat(festons(0, 0, 0.4 * k, 0.6 * k, 8, 0.1), c)
    for j in range(-1, 6):                                                      # feuilles rayonnantes du cœur
        a = (j + 0.5) * TAU / 16
        feuille(d, 0.05 * np.cos(a), 0.07 * np.sin(a), np.arctan2(1.5 * np.sin(a), np.cos(a)), 0.088 + 0.055 * abs(np.sin(a)), 0.036, SAUGE if j % 2 else MARINE, 0)
    rosace(d, 0, 0, 0.078, BRIQUE, MARINE, OCRE, 10)
    # bordures, de l'extérieur vers l'intérieur : anneaux dessinés autour du champ
    for m0, m1, c in ((0.018, 0.027, IVOIRE), (0.027, 0.066, OCRE), (0.066, 0.074, IVOIRE), (0.074, 0.258, MARINE), (0.258, 0.267, IVOIRE), (0.267, 0.305, BRIQUE), (0.305, 0.313, IVOIRE), (0.313, 0.322, MARINE)):
        d.rect(L - m1, 0, L - m0, H - m0, c)
        d.rect(0, H - m1, L - m0, H - m0, c)
    d.rect(L - 0.018, 0, L, H, None)
    d.rect(0, H - 0.018, L, H, None)
    for (x, y), t, _, i, *_ in bande(0.0465, 20, 28):
        rosace(d, x, y, 0.0165, IVOIRE if i % 2 else MARINE, MARINE if i % 2 else IVOIRE, BRIQUE, 4)
    for (x, y), t, n, i, suite, pas in bande(0.286, 14, 20):
        if suite:
            u = np.linspace(0, 1, 9)
            onde = 0.011 * np.sin(np.pi * u) * (1 if i % 2 else -1)
            d.trait(list(zip(x + t[0] * u * pas + n[0] * onde, y + t[1] * u * pas + n[1] * onde)), IVOIRE, 0.004)
        rosace(d, x, y, 0.0105, OCRE, IVOIRE, MARINE, 5)
    for (x, y), t, n, i, suite, pas in bande(0.166, 6, 8):
        if not suite:
            continue
        u, s = np.linspace(0, 1, 16), 1 if i % 2 else -1
        onde = 0.052 * np.sin(np.pi * u) * s
        ligne = list(zip(x + t[0] * u * pas + n[0] * onde, y + t[1] * u * pas + n[1] * onde))
        d.trait(ligne, SAUGE, 0.0065)
        a = np.arctan2(t[1], t[0])
        for q, e in ((4, 1), (8, -1), (11, 1)):
            feuille(d, *ligne[q], a + e * s * (1.0 if n[0] == 0 else -1.0), 0.052, 0.022, CIEL if e > 0 else SAUGE, 0.2 * e)
    for (x, y), t, n, i, *_ in bande(0.166, 6, 8):
        if i % 2:
            s = 1 if i % 4 == 1 else -1
            palmette(d, x - s * n[0] * 0.05, y - s * n[1] * 0.05, 0.078, np.arctan2(s * n[1], s * n[0]), (IVOIRE, OCRE, MARINE, IVOIRE))
        else:
            rosace(d, x, y, 0.056, BRIQUE if i % 4 == 0 else CIEL, IVOIRE, OCRE if i % 4 == 0 else BRIQUE)
    img = d.pixels()
    rangs = 0.03 * noise(512, 512, 1.5, 22, 201) + 0.008 * noise(512, 512, 200, 200, 202) + 0.02 * noise(512, 512, 5, 5, 203)
    img[..., :3] *= (1 + rangs)[..., None]                                      # laine teinte en plusieurs bains
    garder("rug_persian", img, 55)


def rug_circuit() -> None:
    """Petite ville vue de haut pour rouler des voitures ; l'herbe est transparente."""
    L, H = 1.1, 1.65
    d = Dessin(512, 512, L, H)
    bitume, blanc = "#666b73", "#f4efe4"

    def route(p: np.ndarray) -> None:
        d.trait(p, blanc, 0.132)
        rues.append(p)

    def allee(pts) -> None:
        d.trait(courbe(pts, 12), "#e8d6b3", 0.036)

    def arbre(x: float, y: float, r: float) -> None:
        d.rond(x + 0.12 * r, y + 0.16 * r, r, "#5c7f58")
        d.aplat(festons(x, y, r, r, 9, 0.12, pas=80), "#7ba070")
        d.rond(x - 0.28 * r, y - 0.3 * r, 0.42 * r, "#98b98a")

    def maison(x: float, y: float, w: float, h: float, a: float, clair: str, sombre: str) -> None:
        ca, sa = np.cos(a), np.sin(a)

        def pose(pts):
            return [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in pts]
        d.aplat(pose([(-w / 2 + 0.008, -h / 2 + 0.01), (w / 2 + 0.008, -h / 2 + 0.01), (w / 2 + 0.008, h / 2 + 0.01), (-w / 2 + 0.008, h / 2 + 0.01)]), "#55704f")
        d.aplat(pose([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, 0), (-w / 2, 0)]), clair)
        d.aplat(pose([(-w / 2, 0), (w / 2, 0), (w / 2, h / 2), (-w / 2, h / 2)]), sombre)
        for v in (-0.36, -0.22, 0.14, 0.28):
            d.trait(pose([(-w / 2 + 0.006, v * h), (w / 2 - 0.006, v * h)]), sombre if v < 0 else clair, 0.0025)
        d.trait(pose([(-w / 2, 0), (w / 2, 0)]), blanc, 0.007)
        d.aplat(pose([(w * 0.2, -h * 0.32), (w * 0.34, -h * 0.32), (w * 0.34, -h * 0.14), (w * 0.2, -h * 0.14)]), blanc)

    def voiture(x: float, y: float, a: float, c: str) -> None:
        ca, sa = np.cos(a), np.sin(a)
        for lo, la, dx, teinte, n in ((0.031, 0.0155, 0, c, 5), (0.0165, 0.0125, -0.003, "#3f4a57", 4), (0.0095, 0.0115, -0.003, c, 4)):
            t = np.linspace(0, TAU, 40)
            px, py = dx + lo * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / n), la * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / n)
            d.aplat(list(zip(x + px * ca - py * sa, y + px * sa + py * ca)), teinte)

    # étang, prairie, terrain de jeu
    d.aplat(courbe([(0.3, 0.36), (0.36, 0.27), (0.48, 0.29), (0.55, 0.25), (0.65, 0.3), (0.62, 0.4), (0.51, 0.43), (0.42, 0.48), (0.31, 0.46)], 12, True), "#e8d6b3")
    d.aplat(courbe([(0.32, 0.37), (0.37, 0.29), (0.48, 0.31), (0.55, 0.27), (0.63, 0.31), (0.6, 0.385), (0.5, 0.415), (0.42, 0.46), (0.33, 0.445)], 12, True), "#8dbbcf")
    d.aplat(courbe([(0.38, 0.37), (0.42, 0.33), (0.5, 0.345), (0.56, 0.31), (0.58, 0.34), (0.5, 0.38), (0.42, 0.42)], 12, True), "#a9cfdd")
    feuille(d, 0.43, 0.375, 0.1, 0.06, 0.03, BRIQUE, 0)
    d.trait([(0.445, 0.378), (0.472, 0.381)], blanc, 0.006)
    d.rect(0.655, 1.0, 0.875, 1.33, blanc)
    d.rect(0.662, 1.007, 0.868, 1.323, "#83a970")
    for x0, y0, x1, y1 in ((0.662, 1.162, 0.868, 1.168), (0.722, 1.007, 0.727, 1.052), (0.803, 1.007, 0.808, 1.052), (0.722, 1.049, 0.808, 1.054), (0.722, 1.278, 0.727, 1.323), (0.803, 1.278, 0.808, 1.323), (0.722, 1.276, 0.808, 1.281)):
        d.rect(x0, y0, x1, y1, blanc)
    d.rond(0.765, 1.165, 0.037, blanc)
    d.rond(0.765, 1.165, 0.0315, "#83a970")
    # chemins puis rues
    allee([(0.28, 0.2), (0.27, 0.3), (0.22, 0.4)])
    allee([(0.72, 0.2), (0.74, 0.33), (0.8, 0.44), (0.88, 0.46)])
    allee([(0.2, 0.95), (0.33, 0.98), (0.4, 1.1), (0.36, 1.24), (0.4, 1.36), (0.38, 1.45)])
    rues: list = []
    tour = [(cx + 0.19 * np.cos(a), cy + 0.19 * np.sin(a)) for cx, cy, a0 in ((0.77, 0.33, -0.25), (0.77, 1.32, 0.0), (0.33, 1.32, 0.25), (0.33, 0.33, 0.5)) for a in (a0 + np.linspace(0, 0.25, 14)) * TAU]
    route(np.array([*tour, tour[0]]))
    route(courbe([(0.14, 0.62), (0.28, 0.63), (0.42, 0.72), (0.55, 0.76), (0.68, 0.74), (0.82, 0.65), (0.96, 0.62)]))
    route(courbe([(0.55, 0.76), (0.56, 0.95), (0.54, 1.15), (0.56, 1.35), (0.55, 1.51)]))
    d.rond(0.55, 0.76, 0.158, blanc)
    for p in rues:
        d.trait(p, bitume, 0.11)
    d.rond(0.55, 0.76, 0.146, bitume)
    for p in rues:
        pas = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
        for s in np.arange(0.03, pas[-1] - 0.03, 0.062):
            a, b = ([np.interp(q, pas, p[:, k]) for k in (0, 1)] for q in (s, s + 0.032))
            if np.hypot(a[0] - 0.55, a[1] - 0.76) > 0.19:
                d.trait([a, b], blanc, 0.0065)
    d.rond(0.55, 0.76, 0.07, blanc)
    d.rond(0.55, 0.76, 0.062, "#8fb27f")
    arbre(0.55, 0.76, 0.034)
    for x, y, vertical in ((0.3, 0.64, False), (0.955, 1.02, True), (0.55, 1.3, True), (0.55, 0.135, False)):
        d.rect(x - (0.055 if vertical else 0.034), y - (0.034 if vertical else 0.056), x + (0.055 if vertical else 0.034), y + (0.034 if vertical else 0.056), bitume)
        for q in np.linspace(-0.045, 0.045, 6):
            d.rect(x + (q - 0.0055 if vertical else -0.026), y + (-0.026 if vertical else q - 0.0055), x + (q + 0.0055 if vertical else 0.026), y + (0.026 if vertical else q + 0.0055), blanc)
    maison(0.29, 0.26, 0.1, 0.082, 0.05, "#d98a68", "#c26f50")
    maison(0.8, 0.27, 0.12, 0.09, -0.08, "#e8bb6a", "#d3a04c")
    maison(0.82, 0.52, 0.095, 0.08, 0.35, "#93a9bd", "#768da3")
    maison(0.285, 0.9, 0.115, 0.09, 0.0, "#93a9bd", "#768da3")
    maison(0.275, 1.12, 0.09, 0.105, np.pi / 2, "#d98a68", "#c26f50")
    maison(0.27, 1.36, 0.12, 0.09, 0.06, "#e8bb6a", "#d3a04c")
    for x, y, r in ((0.42, 0.225, 0.03), (0.62, 0.2, 0.026), (0.68, 0.45, 0.034), (0.47, 0.54, 0.028), (0.25, 0.51, 0.036), (0.33, 0.55, 0.024), (0.72, 0.55, 0.025), (0.4, 0.89, 0.028), (0.44, 1.24, 0.03), (0.45, 1.0, 0.024), (0.24, 1.23, 0.026), (0.44, 1.42, 0.024),
                    (0.68, 0.9, 0.034), (0.78, 0.86, 0.026), (0.86, 0.93, 0.03), (0.66, 1.4, 0.03), (0.75, 1.42, 0.024), (0.86, 1.41, 0.032), (0.05, 0.06, 0.03), (1.05, 0.07, 0.028), (0.045, 0.72, 0.026), (1.055, 0.55, 0.028), (0.05, 1.58, 0.032), (1.05, 1.58, 0.03), (1.055, 1.15, 0.024), (0.04, 1.1, 0.024)):
        arbre(x, y, r)
    for x, y, a, c in ((0.118, 0.42, np.pi / 2, "#c9574a"), (0.982, 0.88, -np.pi / 2, "#e0ad48"), (0.36, 1.495, 0.0, "#5d87a8"), (0.76, 0.665, -0.52, blanc), (0.7, 0.158, 0.02, "#7aa06e"), (0.583, 1.08, np.pi / 2, "#c9574a")):
        voiture(x, y, a, c)
    img = d.pixels()
    img[..., :3] *= (1 + 0.016 * noise(512, 512, 150, 150, 211) + 0.012 * noise(512, 512, 6, 6, 212))[..., None]
    garder("rug_circuit", img, 80)


# --------------------------------------------------------------------------- tableaux et affiches : compositions originales

TERRE, SOLEIL, FORET, NUIT, CREME, ROSE, SABLE, CHARBON = "#c5714f", "#d9a441", "#3f5a4d", "#2f3e52", "#f3ecdf", "#e6c3b1", "#dcc6a0", "#33302d"


def teinte(c: str) -> np.ndarray:
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]) / 255


def fondre(img: np.ndarray, couleur, masque: np.ndarray) -> np.ndarray:
    """Pose une couleur (ou une image) selon un masque de 0 à 1."""
    m = masque[..., None]
    return img * (1 - m) + (teinte(couleur) if isinstance(couleur, str) else couleur) * m


def papier(img: np.ndarray, seed: int, force: float = 0.012) -> np.ndarray:
    """Grain de papier et encre un peu inégale."""
    h, w = img.shape[:2]
    return img[..., :3] * (1 + force * noise(h, w, w / 2.4, h / 2.4, seed) + force * noise(h, w, 9, 9, seed + 1))[..., None]


def horizon(nx: int, ny: int, large: float, haut: float, ciel, astre, plans, seed: int, grain: float = 0.26) -> np.ndarray:
    """
    Paysage en aplats grenés : ciel dégradé, astre (x, y, rayon, haut, bas), puis les plans du plus loin au plus près,
    (crête, couleur, couleur du pied, profondeur du dégradé, relief, fréquence) : chacun s'éclaircit vers son pied, comme dans la brume.
    """
    h, w = ny * 2, nx * 2
    u, v = grid(h, w)
    x, y, px = u * large, v * haut, large / w
    points = np.random.default_rng(seed).uniform(-1, 1, (h, w))

    def degrade(t: np.ndarray, a: str, b: str) -> np.ndarray:
        m = smooth(0, 1, t + grain * points)[..., None]
        return teinte(a) * (1 - m) + teinte(b) * m
    img = degrade(y / (0.7 * haut), *ciel)
    cx, cy, r, a, b = astre
    img = fondre(img, degrade((y - cy + r) / (2 * r), a, b), smooth(0.7 * px, -0.7 * px, np.hypot(x - cx, y - cy) - r))
    for i, (crete, dessus, pied, fond, relief, f) in enumerate(plans):
        p = courbe(crete, 30)
        c = np.interp(x[0], p[:, 0], p[:, 1]) + relief * noise(4, w, f, 1, seed + 5 * i + 1)[0] + 0.22 * relief * noise(4, w, 6 * f, 1, seed + 5 * i + 2)[0]
        img = fondre(img, degrade((y - c) / fond, dessus, pied), smooth(-0.7 * px, 0.7 * px, y - c))
    return img.reshape(ny, 2, nx, 2, 3).mean((1, 3))


def peindre(base: np.ndarray, seed: int, brosses, biais: float = 0.0) -> np.ndarray:
    """Repeint une image à la brosse, de la plus grosse à la plus fine : brosses = [(longueur, largeur, nombre), …] en pixels ; les touches suivent les formes, sinon `biais`."""
    h, w = base.shape[:2]
    rng = np.random.default_rng(seed)
    flou = np.array(Image.fromarray((np.clip(base.mean(2), 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)), float) / 255
    gy, gx = np.gradient(flou)
    sens = np.arctan2(gx * np.sign(-gy + 1e-9) + 0.004 * np.sin(biais), np.abs(gy) + 0.004 * np.cos(biais))
    im = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).resize((w * 2, h * 2))
    d = ImageDraw.Draw(im)
    for long, large, nombre in brosses:
        for x, y in rng.uniform((0, 0), (w, h), (nombre, 2)):
            a = sens[int(y), int(x)] + rng.normal(0, 0.16)
            c, demi = base[int(y), int(x)] * rng.normal(1, 0.045) + rng.normal(0, 0.012, 3), long * rng.uniform(0.35, 0.65)
            for q in np.linspace(-0.4, 0.4, 5):                                 # cinq mèches de poils par touche
                e, bout = q * large, demi * rng.uniform(0.75, 1.1, 2)
                mx, my = x - e * np.sin(a), y + e * np.cos(a)
                ton = tuple(int(255 * t) for t in np.clip(c * rng.normal(1, 0.028), 0, 1))
                d.line([2 * (mx - bout[0] * np.cos(a)), 2 * (my - bout[0] * np.sin(a)), 2 * (mx + bout[1] * np.cos(a)), 2 * (my + bout[1] * np.sin(a))], fill=ton, width=max(1, round(large * 0.55)))
    return np.array(im.resize((w, h), Image.LANCZOS), float) / 255


def vase(d: Dessin, x: float, y: float, profil, couleur: str, ombre: str) -> None:
    """Vase de face posé en (x, y) : profil [(demi-largeur, hauteur), …] ; un côté dans l'ombre."""
    p = courbe(profil, 14)
    d.aplat([*((x + r, y - z) for r, z in p), *((x - r, y - z) for r, z in p[::-1])], couleur)
    d.aplat([*((x + r, y - z) for r, z in p), *((x + 0.34 * r, y - z) for r, z in p[::-1])], ombre)


def rameau(d: Dessin, pts, tige: str, couleurs, long: float, large: float, pas: int, encre: str | None = None, gros: float = 0.006) -> None:
    """Tige et ses feuilles alternées, plus petites vers la pointe ; encre = contour au trait, un peu décalé de la couleur comme une impression."""
    p = courbe(pts, 16)
    d.trait(p, encre or tige, gros, gros * 0.45)
    places = [*range(pas, len(p) - 1, pas), len(p) - 2]
    for j, i in enumerate(places):
        t, s = np.arctan2(*(p[i + 1] - p[i - 1])[::-1]), (0 if i == places[-1] else (1 if j % 2 else -1))
        q = 1 - 0.45 * i / len(p)
        a, l, e = t + 0.85 * s, long * q, large * q
        feuille(d, p[i][0] + (0.012 if encre else 0), p[i][1] + (0.009 if encre else 0), a, l, e, couleurs[j % len(couleurs)], -0.2 * s)
        if encre:
            contour, nerf = limbe(*p[i], a, l, e, -0.2 * s)
            d.trait([*contour, contour[0]], encre, 0.0042)
            d.trait(nerf[:-2], encre, 0.0036, 0.0016)
            for n in range(3, len(nerf) - 5, 3):
                for cote in (contour[n + 2], contour[2 * len(nerf) - 3 - n]):
                    d.trait([nerf[n], nerf[n] + (np.array(cote) - nerf[n]) * 0.72], encre, 0.0022)


def art_paysage() -> None:
    """Grand soleil derrière des collines : terre cuite, ocre, vert profond."""
    img = horizon(366, 512, 1.0, 1.4, ("#ecd2ae", "#f4dcc4"), (0.61, 0.5, 0.205, "#d3603f", "#eda670"), [
        ([(-0.1, 0.66), (0.1, 0.6), (0.24, 0.52), (0.36, 0.6), (0.52, 0.66), (0.7, 0.6), (0.84, 0.55), (1.1, 0.65)], "#d99d84", "#f1d3ba", 0.3, 0.008, 6),
        ([(-0.1, 0.76), (0.12, 0.78), (0.32, 0.7), (0.5, 0.78), (0.72, 0.73), (0.9, 0.79), (1.1, 0.74)], "#c27455", "#ecbf9d", 0.3, 0.006, 5),
        ([(-0.1, 0.84), (0.2, 0.9), (0.44, 0.87), (0.66, 0.94), (0.86, 0.88), (1.1, 0.86)], "#8c6a55", "#dcb48e", 0.32, 0.004, 4),
        ([(-0.1, 1.1), (0.16, 1.02), (0.4, 1.06), (0.64, 1.0), (0.84, 1.04), (1.1, 0.97)], "#5a7263", "#a9b190", 0.34, 0.003, 3),
        ([(-0.1, 1.17), (0.2, 1.21), (0.46, 1.16), (0.72, 1.23), (1.1, 1.15)], "#2f4a42", "#54705f", 0.36, 0.003, 3)], 301)
    d = Dessin(366, 512, 1.0, 1.4)
    for x, y, h in ((0.14, 1.215, 0.2), (0.205, 1.225, 0.145), (0.262, 1.22, 0.17), (0.81, 1.225, 0.13), (0.862, 1.215, 0.18)):   # cyprès
        d.aplat(courbe([(x, y), (x - 0.021, y - 0.03), (x - 0.02, y - h * 0.42), (x - 0.007, y - h * 0.8), (x, y - h), (x + 0.008, y - h * 0.8), (x + 0.019, y - h * 0.42), (x + 0.021, y - 0.03)], 8, True), "#243c37")
    for x, y, e in ((0.3, 0.3, 0.022), (0.36, 0.265, 0.017), (0.25, 0.245, 0.014)):
        d.trait([(x - e, y - 0.3 * e), (x - 0.45 * e, y - 0.55 * e), (x, y), (x + 0.5 * e, y - 0.6 * e), (x + e, y - 0.35 * e)], "#5b4a43", 0.0042, 0.002)
    arbres = d.pixels()
    garder("art_paysage", papier(fondre(img, arbres[..., :3], arbres[..., 3]), 311), 88)


def art_botanique() -> None:
    """Branche au trait sur des taches de couleur décalées."""
    d = Dessin(366, 512, 1.0, 1.4, "#f4ede0")
    d.aplat(courbe([(0.2, 0.34), (0.44, 0.2), (0.74, 0.28), (0.84, 0.52), (0.7, 0.76), (0.42, 0.74), (0.2, 0.6)], 14, True), "#eccdb9")
    d.aplat(courbe([(0.26, 0.92), (0.46, 0.84), (0.66, 0.92), (0.7, 1.08), (0.52, 1.2), (0.3, 1.14)], 14, True), "#e2cd9c")
    rameau(d, [(0.43, 1.31), (0.47, 1.1), (0.55, 0.88), (0.52, 0.64), (0.46, 0.44), (0.52, 0.24)], CHARBON, ("#8fa287", "#5f7a69", "#a9b594"), 0.34, 0.145, 11, CHARBON, 0.0085)
    garder("art_botanique", papier(d.pixels(), 321), 88)


def art_formes() -> None:
    """Formes découpées : arche, galets, demi-lune et ligne souple."""
    d = Dessin(366, 512, 1.0, 1.4, "#f3eadb")
    d.aplat(courbe([(0.12, 0.3), (0.3, 0.16), (0.52, 0.22), (0.6, 0.42), (0.46, 0.6), (0.24, 0.58), (0.1, 0.46)], 14, True), ROSE)
    d.aplat([(0.9 - 0.0, 0.4), *((0.66 + 0.24 * np.cos(a), 0.4 - 0.24 * np.sin(a)) for a in np.linspace(0, np.pi, 40))], SOLEIL)
    arche = [(0.3 + r * np.cos(a), 0.98 - r * np.sin(a)) for r, sens in ((0.2, 1), (0.085, -1)) for a in np.linspace(0, np.pi, 40)[::sens]]
    d.aplat([(0.5, 1.26), *arche[:40], (0.1, 1.26), (0.215, 1.26), *arche[40:], (0.385, 1.26)], TERRE)
    d.aplat(courbe([(0.52, 0.72), (0.7, 0.56), (0.9, 0.66), (0.92, 0.88), (0.8, 1.02), (0.62, 0.98), (0.5, 0.88)], 14, True), FORET)
    d.aplat(courbe([(0.62, 1.12), (0.74, 1.08), (0.88, 1.12), (0.9, 1.22), (0.76, 1.28), (0.62, 1.23)], 12, True), "#8ea3a8")
    d.rond(0.3, 0.72, 0.052, NUIT, 0.05)
    d.rond(0.3, 0.98, 0.03, NUIT)
    d.trait(courbe([(0.16, 0.86), (0.28, 0.5), (0.42, 0.42), (0.44, 0.62), (0.58, 0.78), (0.74, 0.7), (0.7, 0.5), (0.82, 0.24)], 18), CHARBON, 0.0085, 0.0065)
    for i in range(5):
        d.trait([(0.7 + 0.036 * i, 0.82 - 0.02 * (i % 2)), (0.69 + 0.036 * i, 0.9 - 0.02 * (i % 2))], "#c9d1b8", 0.007)
    garder("art_formes", papier(d.pixels(), 331, 0.016), 88)


def art_lignes() -> None:
    """Courbes de niveau, comme une carte de montagne, qui changent de couleur dans le soleil et la colline."""
    nx, ny = 366, 512
    h, w = ny * 2, nx * 2
    u, v = grid(h, w)
    x, y, px = u, v * 1.4, 1 / w
    f = 5.2 * (0.55 * noise(h, w, 1.5, 1.9, 341) + 0.2 * noise(h, w, 3.2, 4, 342)) + 5.5 * y
    gy, gx = np.gradient(f)
    traits = smooth(1.75, 0.55, np.abs((f + 0.5) % 1.0 - 0.5) / (np.hypot(gx, gy) + 1e-4))
    fond = np.ones((h, w, 3)) * teinte("#f4eddf")
    soleil = smooth(0.7 * px, -0.7 * px, np.hypot(x - 0.6, y - 0.47) - 0.235)
    colline = smooth(-0.7 * px, 0.7 * px, y - (0.99 + 0.075 * np.sin(5.2 * x + 0.6) + 0.02 * np.sin(11 * x)))
    encre = fondre(fondre(np.ones((h, w, 3)) * teinte("#3d4a47"), "#f6dcc6", soleil), "#c9d2bb", colline)
    img = fondre(fondre(fondre(fond, "#cf7049", soleil), FORET, colline), encre, traits * 0.92)
    garder("art_lignes", papier(img.reshape(ny, 2, nx, 2, 3).mean((1, 3)), 345, 0.009), 84)


def art_triptyque() -> None:
    """Paysage continu coupé en trois : lune, pic et lac dans des bleus de fin de journée."""
    img = horizon(512, 228, 2.25, 1.0, ("#c9d6d6", "#f3e3cd"), (0.4, 0.33, 0.165, "#e2a653", "#f3d3a0"), [
        ([(-0.1, 0.55), (0.3, 0.5), (0.62, 0.42), (0.86, 0.32), (1.06, 0.18), (1.2, 0.3), (1.4, 0.42), (1.66, 0.34), (1.86, 0.27), (2.05, 0.4), (2.4, 0.5)], "#8ea6ad", "#e3dccd", 0.4, 0.012, 9),
        ([(-0.1, 0.62), (0.35, 0.66), (0.7, 0.57), (1.0, 0.62), (1.35, 0.54), (1.62, 0.6), (1.95, 0.52), (2.4, 0.6)], "#64838d", "#c9cfc6", 0.3, 0.008, 9),
        ([(-0.1, 0.77), (0.3, 0.72), (0.75, 0.78), (1.2, 0.73), (1.65, 0.79), (2.4, 0.71)], "#40606d", "#93a8a6", 0.26, 0.005, 9),
        ([(-0.1, 0.86), (0.4, 0.91), (0.9, 0.86), (1.3, 0.92), (1.8, 0.86), (2.4, 0.91)], "#253d4b", "#48636e", 0.24, 0.004, 8)], 351)
    garder("art_triptyque", papier(img, 355), 88)


def art_mur() -> None:
    """Six petites images rangées dans une planche de 512 px, pour le mur de cadres et le cadre photo."""
    planche = np.ones((512, 512, 3))

    def poser(x: int, y: int, img: np.ndarray) -> None:
        planche[y:y + img.shape[0], x:x + img.shape[1]] = img[..., :3]
    # grande feuille ajourée
    d = Dessin(204, 256, 0.8, 1.0, "#ecd2c1")
    d.aplat(courbe([(0.1, 0.2), (0.4, 0.08), (0.7, 0.22), (0.74, 0.6), (0.5, 0.82), (0.18, 0.7), (0.06, 0.46)], 12, True), "#f3e2d0")
    d.trait(courbe([(0.42, 0.24), (0.44, 0.5), (0.4, 0.74), (0.34, 0.97)], 12), "#2f4a42", 0.014, 0.018)
    t = np.linspace(0, 1, 40)
    demi = 0.305 * np.sin(np.pi * t ** 0.62) ** 0.7
    d.aplat([*zip(0.42 + demi, 0.18 + 0.6 * t), *zip((0.42 - demi)[::-1], (0.18 + 0.6 * t)[::-1])], "#34544a")
    d.aplat([(0.42, 0.24), (0.36, 0.14), (0.48, 0.14)], "#ecd2c1")
    for y0, y1, e in ((0.3, 0.27, 0.05), (0.4, 0.4, 0.056), (0.5, 0.53, 0.054), (0.6, 0.66, 0.046)):
        for s in (-1, 1):
            d.trait([(0.42 + s * 0.36, y1 + 0.045), (0.42 + s * 0.135, y0 + 0.055)], "#f0dac8", e, 0.012)
            d.trait([(0.42, y0), (0.42 + s * 0.23, y1 - 0.012)], "#7f9c86", 0.007, 0.003)
    d.trait([(0.42, 0.24), (0.42, 0.76)], "#8fab93", 0.01, 0.005)
    poser(0, 0, papier(d.pixels(), 361))
    # dunes
    poser(204, 0, papier(horizon(192, 256, 0.75, 1.0, ("#bcd3d2", "#f2e4cd"), (0.22, 0.27, 0.085, "#f6ecd6", "#f6ecd6"), [
        ([(-0.1, 0.46), (0.2, 0.42), (0.45, 0.34), (0.6, 0.42), (0.9, 0.44)], "#e3b173", "#f0d3a6", 0.3, 0.002, 2),
        ([(-0.1, 0.5), (0.16, 0.56), (0.4, 0.5), (0.62, 0.58), (0.9, 0.52)], "#cf8a52", "#ebbd86", 0.3, 0.002, 2),
        ([(-0.1, 0.74), (0.18, 0.64), (0.42, 0.7), (0.66, 0.65), (0.9, 0.7)], "#a65f3c", "#d99c68", 0.3, 0.002, 2),
        ([(-0.1, 0.82), (0.25, 0.88), (0.5, 0.8), (0.9, 0.9)], "#6f3d2c", "#a9633f", 0.26, 0.002, 2)], 365), 366))
    # plage vue du ciel
    u, v = grid(480, 640)
    x, y = u * 4 / 3, v
    bord = y - 0.95 + 0.62 * x + 0.028 * np.sin(9 * x + 1) + 0.014 * noise(480, 640, 9, 9, 371)
    mer = fondre(fondre(np.ones((480, 640, 3)) * teinte("#97cfc8"), "#4b9dab", smooth(0.0, -0.34, bord)), "#2c7189", smooth(-0.25, -0.75, bord + 0.05 * noise(480, 640, 5, 5, 372)))
    img = fondre(mer, "#d9bf94", smooth(0.03, 0.04, bord))
    img = fondre(img, "#ecdab7", smooth(0.075, 0.13, bord + 0.008 * noise(480, 640, 30, 30, 373)))
    for e, l, f in ((0.022, 0.017, 1.0), (-0.055, 0.011, 0.75), (-0.135, 0.007, 0.5)):
        img = fondre(img, "#fbf8f0", f * smooth(l, 0.35 * l, np.abs(bord - e + 0.012 * noise(480, 640, 22, 22, 374))))
    img = img.reshape(240, 2, 320, 2, 3).mean((1, 3))
    d = Dessin(320, 240, 4 / 3, 1.0)
    for px, py, r, c in ((0.72, 0.8, 0.052, TERRE), (0.93, 0.62, 0.048, SOLEIL), (1.12, 0.52, 0.05, NUIT), (0.98, 0.86, 0.054, "#7f9c8c"), (1.2, 0.74, 0.047, TERRE)):
        d.rond(px + 0.03, py + 0.026, r, "#c7ab7d")
        d.aplat([(px - 0.1, py + 0.015), (px - 0.045, py - 0.02), (px - 0.02, py + 0.05), (px - 0.075, py + 0.085)], "#f6efe2")
        for i in range(8):
            d.aplat([(px, py), *((px + r * np.cos(a), py + r * np.sin(a)) for a in np.linspace(i * TAU / 8, (i + 1) * TAU / 8, 6))], c if i % 2 else "#f8f2e6")
    parasols = d.pixels()
    poser(0, 256, papier(fondre(img, parasols[..., :3], parasols[..., 3]), 376))
    # arches emboîtées
    d = Dessin(192, 256, 0.75, 1.0, "#f3eadb")
    for r, c in ((0.27, FORET), (0.215, "#f3eadb"), (0.2, TERRE), (0.145, "#f3eadb"), (0.13, SOLEIL), (0.075, "#f3eadb"), (0.06, ROSE)):
        d.aplat([(0.375 + r, 0.84), *((0.375 + r * np.cos(a), 0.45 - r * np.sin(a)) for a in np.linspace(0, np.pi, 40)), (0.375 - r, 0.84)], c)
    d.rond(0.6, 0.135, 0.05, SOLEIL)
    poser(320, 256, papier(d.pixels(), 381, 0.02))
    # brin d'eucalyptus
    d = Dessin(116, 144, 0.8, 1.0, "#f5efe3")
    tige = courbe([(0.36, 0.93), (0.4, 0.68), (0.37, 0.4), (0.44, 0.12)], 14)
    d.trait(tige, "#5f7a69", 0.012, 0.006)
    for j, i in enumerate(range(6, len(tige), 5)):
        for s in (-1, 1):
            r = 0.092 * (1 - 0.5 * i / len(tige))
            d.rond(tige[i][0] + s * (r + 0.012), tige[i][1] - 0.5 * r, r, "#8fa68f" if (j + (s > 0)) % 2 else "#6e8b79", r * 0.82)
    poser(396, 0, papier(d.pixels(), 385))
    # demi-lunes
    d = Dessin(112, 112, 1.0, 1.0, "#f3eadb")
    for x0, y0, tour, c in ((0.08, 0.08, 0.0, NUIT), (0.52, 0.08, 0.5, TERRE), (0.08, 0.52, 0.25, SOLEIL), (0.52, 0.52, 0.75, FORET)):
        a = TAU * tour + np.linspace(0, np.pi, 40)
        d.aplat(list(zip(x0 + 0.2 - 0.1 * np.cos(TAU * tour + np.pi / 2) + 0.2 * np.cos(a), y0 + 0.2 - 0.1 * np.sin(TAU * tour + np.pi / 2) + 0.2 * np.sin(a))), c)
    poser(396, 144, papier(d.pixels(), 387, 0.02))
    garder("art_mur", planche, 88)


def art_tableau() -> None:
    """Bord de mer peint à la brosse : ciel de nuages, promontoire, vagues, dune."""
    nx, ny = 512, 358
    u, v = grid(ny, nx)
    x, y = u, v * 0.7
    nuages = noise(ny, nx, 2.4, 6, 391) + 0.5 * noise(ny, nx, 6, 13, 392)
    img = fondre(np.ones((ny, nx, 3)) * teinte("#7fa5bd"), "#f3dcc0", smooth(0.0, 0.29, y))
    img = fondre(img, "#fbf1e2", 0.9 * smooth(0.25, 1.15, nuages) * smooth(0.3, 0.2, y))
    img = fondre(img, "#d9b3a4", 0.55 * smooth(0.9, 0.35, nuages) * smooth(0.15, 0.7, nuages) * smooth(0.3, 0.12, y))
    rive = 0.5 + 0.075 * np.sin(4.2 * x + 0.3) - 0.17 * x + 0.004 * noise(ny, nx, 12, 12, 393)
    mer = fondre(fondre(np.ones((ny, nx, 3)) * teinte("#3f7288"), "#78aeb0", smooth(0.3, 0.42, y)), "#a9d0c5", smooth(0.09, 0.0, rive - y))
    img = fondre(img, mer, smooth(0.299, 0.302, y))
    img = fondre(img, "#eaf1ea", 0.8 * smooth(0.55, 1.0, noise(ny, nx, 5, 34, 394)) * smooth(0.315, 0.38, y))
    cap = 0.3 - 0.115 * smooth(0.46, 0.05, x) - 0.012 * np.sin(23 * x) * smooth(0.45, 0.3, x)
    img = fondre(img, fondre(np.ones((ny, nx, 3)) * teinte("#5c7a72"), "#33504f", smooth(cap, cap + 0.09, y)), smooth(0, 0.004, y - cap) * smooth(0.302, 0.298, y) * smooth(0.47, 0.45, x))
    img = fondre(img, "#f7f4ea", smooth(0.016, 0.008, np.abs(y - rive)))
    img = fondre(img, fondre(np.ones((ny, nx, 3)) * teinte("#c9a67c"), "#ecd6ab", smooth(0.02, 0.1, y - rive)), smooth(0.01, 0.018, y - rive))
    dune = 0.7 - 0.235 * smooth(0.42, 1.05, x) + 0.006 * noise(ny, nx, 8, 8, 395)
    img = fondre(img, fondre(np.ones((ny, nx, 3)) * teinte("#d3b478"), "#9c8a58", smooth(0.03, 0.2, y - dune)), smooth(0, 0.01, y - dune))
    img = peindre(img, 397, [(44, 15, 900), (26, 9, 2600), (15, 5, 4200), (9, 3, 3200)])
    d, hasard = Dessin(nx, ny, 1.0, 0.7), np.random.default_rng(398)
    for _ in range(150):                                                        # oyats de la dune
        gx = 0.5 + 0.52 * hasard.uniform() ** 0.7
        gy, l, s = 0.715 - 0.235 * float(smooth(0.42, 1.05, np.array(gx))) + hasard.uniform(0, 0.1), hasard.uniform(0.06, 0.14), hasard.uniform(-0.05, 0.02)
        d.trait([(gx, gy), (gx + 0.35 * s, gy - 0.6 * l), (gx + s, gy - l)], ("#8a8a52", "#c9b06c", "#5f6f4a", "#e3cf94")[hasard.integers(4)], 0.0048, 0.0012)
    herbe = d.pixels()
    garder("art_tableau", fondre(img, herbe[..., :3], herbe[..., 3]), 88)


def art_abstrait() -> None:
    """Grandes plages de peinture superposées : bleu nuit, terre, ocre, craie, et un trait au fusain."""
    nx, ny = 512, 341
    u, v = grid(ny, nx)
    x, y = u * 1.5, v

    def plage(cx: float, cy: float, rx: float, ry: float, a: float, seed: int, p: float = 3.2) -> np.ndarray:
        """Coup de large brosse : rectangle mou, au bord effiloché dans la longueur."""
        dx, dy = (x - cx) * np.cos(a) + (y - cy) * np.sin(a), -(x - cx) * np.sin(a) + (y - cy) * np.cos(a)
        return smooth(1.06, 0.94, (np.abs(dx / rx) ** p + np.abs(dy / ry) ** p) ** (1 / p) + 0.07 * noise(ny, nx, 3, 40, seed) + 0.04 * noise(ny, nx, 6, 6, seed + 1))
    img = fondre(np.ones((ny, nx, 3)) * teinte("#efe5d3"), "#e2cfb2", smooth(-0.6, 1.4, noise(ny, nx, 3, 3, 401)))
    for cx, cy, rx, ry, a, c, f, s in ((0.36, 0.66, 0.42, 0.24, 0.05, "#2f4258", 1.0, 402), (0.98, 0.34, 0.36, 0.2, -0.12, "#c96f4b", 0.96, 404), (0.62, 0.2, 0.3, 0.115, 0.08, "#dcaf55", 0.95, 406),
                                       (1.2, 0.72, 0.24, 0.21, 0.1, "#9db0a6", 0.95, 408), (0.74, 0.56, 0.34, 0.085, -0.06, "#f6f0e4", 0.92, 410), (0.2, 0.3, 0.13, 0.17, 0.2, "#e6c0ab", 0.9, 412), (1.02, 0.86, 0.33, 0.05, 0.02, "#24303f", 0.95, 414)):
        img = fondre(img, c, f * plage(cx, cy, rx, ry, a, s))
    img = peindre(img, 417, [(90, 22, 420), (52, 13, 1200), (26, 6, 1800)], 0.05)
    d = Dessin(nx, ny, 1.5, 1.0)
    d.trait(courbe([(0.12, 0.52), (0.34, 0.36), (0.6, 0.44), (0.72, 0.68), (0.94, 0.74), (1.1, 0.54), (1.02, 0.34), (1.2, 0.2), (1.42, 0.26)], 20), "#2a2723", 0.011, 0.006)
    d.trait(courbe([(0.9, 0.13), (1.06, 0.1), (1.3, 0.13)], 14), "#c79a45", 0.014, 0.01)
    for i in range(4):
        d.trait([(0.16 + 0.05 * i, 0.77 + 0.012 * (i % 2)), (0.155 + 0.05 * i, 0.89)], "#efe5d3", 0.009, 0.006)
    trait = d.pixels()
    garder("art_abstrait", fondre(img, trait[..., :3], 0.94 * trait[..., 3]), 86)


def art_affiche() -> None:
    """Nature morte : trois vases sur une table, un rameau, deux citrons."""
    d = Dessin(340, 476, 1.0, 1.4, "#ecdcc0")
    d.rond(0.6, 0.5, 0.31, "#f4c9a3")
    d.rect(0, 1.02, 1, 1.4, "#a9553b")
    d.rect(0, 1.02, 1, 1.035, "#c77b58")
    for x, r in ((0.27, 0.17), (0.6, 0.23), (0.84, 0.11)):
        d.rond(x + 0.07, 1.17, r, "#8c4230", 0.035)
    rameau(d, [(0.27, 0.74), (0.25, 0.55), (0.32, 0.36), (0.27, 0.17)], "#3f5a4d", ("#56735f", "#7f9878", "#3f5a4d"), 0.22, 0.072, 7, None, 0.009)
    rameau(d, [(0.28, 0.74), (0.36, 0.6), (0.48, 0.5), (0.58, 0.33)], "#3f5a4d", ("#7f9878", "#3f5a4d", "#56735f"), 0.18, 0.062, 7, None, 0.008)
    vase(d, 0.27, 1.16, [(0.085, 0), (0.12, 0.06), (0.128, 0.18), (0.098, 0.3), (0.05, 0.37), (0.046, 0.42), (0.064, 0.445)], "#f3ead8", "#dcc7a6")
    vase(d, 0.6, 1.17, [(0.1, 0), (0.19, 0.07), (0.215, 0.17), (0.165, 0.27), (0.08, 0.315), (0.076, 0.335), (0.092, 0.35)], "#2f4a5c", "#223747")
    for q, e in ((0.125, 0.207), (0.155, 0.21), (0.185, 0.208)):                # filets qui tournent avec la panse
        d.trait([(0.6 + e * t, 1.17 - q + 0.02 * (1 - t * t)) for t in np.linspace(-1, 1, 16)], "#e9d8b8", 0.007)
    vase(d, 0.845, 1.165, [(0.06, 0), (0.088, 0.03), (0.092, 0.1), (0.07, 0.16), (0.076, 0.19)], "#d79a3f", "#bb7f2c")
    for x, y, a in ((0.45, 1.215, 0.2), (0.545, 1.235, -0.35)):
        d.aplat(courbe([(x + 0.058 * np.cos(b + a) * (1.18 if i % 4 == 0 else 1), y + 0.04 * np.sin(b) - 0.01 * np.cos(b + a)) for i, b in enumerate(np.linspace(0, TAU, 8, endpoint=False))], 8, True), "#e8bd4a")
        d.rond(x - 0.012, y - 0.014, 0.018, "#f4d987", 0.01)
    garder("art_affiche", papier(d.pixels(), 421, 0.018), 88)


IMAGES.update((f.__name__, f) for f in (rug_persian, rug_circuit, art_paysage, art_botanique, art_formes, art_lignes, art_triptyque, art_mur, art_tableau, art_abstrait, art_affiche))

if __name__ == "__main__":
    for nom in sys.argv[1:] or IMAGES:
        IMAGES[nom]()
