#!/usr/bin/env python3
"""
Grands tableaux, un par ambiance : public/textures/lib/art_*.webp (compositions originales, aucune image tierce)

    /usr/bin/python3 blender/furniture/tableaux.py [nom…]        (numpy + Pillow ; sans nom : tous)

Mêmes outils que images.py : une feuille en unités libres, origine en haut à gauche, puis le grain du papier.
"""
from __future__ import annotations

import sys

import numpy as np

from images import TAU, Dessin, courbe, feuille, fondre, garder, horizon, papier, rameau, teinte
from textures import noise

QUART = np.pi / 2


def coller(img: np.ndarray, dessin: Dessin) -> np.ndarray:
    """Pose un dessin à fond transparent sur une image."""
    calque = dessin.pixels()
    return fondre(img, calque[..., :3], calque[..., 3])


def aplat(ny: int, nx: int, couleur: str) -> np.ndarray:
    return np.ones((ny, nx, 3)) * teinte(couleur)


# --------------------------------------------------------------------------- herbier

def planche() -> Dessin:
    d = Dessin(256, 366, 0.7, 1.0, "#f2ead8")
    for y, l in ((0.905, 0.13), (0.93, 0.09)):                                   # étiquette : deux lignes d'écriture
        x = np.linspace(0.5, 0.5 + l, 26)
        d.trait(list(zip(x, y + 0.0035 * np.sin(x * 260) * np.sin(x * 71))), "#857a68", 0.0032)
    return d


def ruban(d: Dessin, x: float, y: float, angle: float) -> None:
    """Bande de papier gommé qui tient la tige."""
    c, s = np.cos(angle), np.sin(angle)
    d.aplat([(x + a * c - b * s, y + a * s + b * c) for a, b in ((-0.045, -0.011), (0.045, -0.011), (0.045, 0.011), (-0.045, 0.011))], "#dccfb2")


def fougere(d: Dessin) -> None:
    axe = courbe([(0.4, 0.95), (0.36, 0.72), (0.33, 0.48), (0.36, 0.26), (0.43, 0.08)], 18)
    n = len(axe)
    for i in range(12, n - 1, 3):
        t = np.arctan2(*(axe[i] - axe[i - 1])[::-1])
        long = 0.27 * np.sin(np.pi * ((i - 8) / (n - 4)) ** 0.62) ** 0.9 + 0.012
        for s in (-1, 1):
            a = t + s * 1.12
            rachis = [axe[i] + q * long * np.array([np.cos(a - 0.12 * s * q), np.sin(a - 0.12 * s * q)]) for q in np.linspace(0, 1, 12)]
            d.trait(rachis, "#4f6b4c", 0.004, 0.0015)
            for j, p in enumerate(rachis[1:], 1):
                for u in (-1, 1):
                    feuille(d, *p, a + u * 1.0, 0.044 * (1 - 0.72 * j / 12) * (long / 0.27) ** 0.5, 0.0145, "#5d7b55" if (i + j) % 3 else "#6f8c62", 0.1 * u)
    d.trait(axe, "#4a6146", 0.0095, 0.003)


def ombelles(d: Dessin) -> None:
    pied = np.array([0.35, 0.97])
    for (x, y), r, courbure in (((0.36, 0.2), 0.165, -0.02), ((0.17, 0.41), 0.105, -0.05), ((0.56, 0.46), 0.115, 0.05)):
        tige = courbe([pied, (0.35 + 0.35 * (x - 0.35) + courbure, 0.72), (x - 0.4 * courbure, y + r)], 18)
        d.trait(tige, "#71805a", 0.0075, 0.0045)
        for a in np.linspace(-2.75, -0.39, 13):
            bout = tige[-1] + r * np.array([np.cos(a), np.sin(a) * 0.86])
            d.trait(courbe([tige[-1], tige[-1] + 0.55 * (bout - tige[-1]) + (0, 0.012), bout], 8), "#7f8d63", 0.0035, 0.002)
            for b in np.linspace(0, TAU, 9, endpoint=False):
                d.rond(bout[0] + 0.02 * np.cos(b), bout[1] + 0.014 * np.sin(b), 0.0068, "#cf9a4e" if int(b * 3) % 2 else "#dcb673")
    for x, y, a, s in ((0.33, 0.8, -2.5, 1), (0.37, 0.76, -0.6, -1), (0.35, 0.88, -2.3, 1)):
        for e in (-0.42, 0.0, 0.42):
            feuille(d, x, y, a + e, 0.13 - 0.05 * abs(e), 0.024, "#6d7f5a", 0.16 * s)


def art_herbier() -> None:
    """Trois planches d'herbier côte à côte : fougère, olivier, ombelles séchées."""
    feuilles = []
    for i, dessiner in enumerate((fougere, lambda d: rameau(d, [(0.31, 0.96), (0.37, 0.74), (0.33, 0.5), (0.39, 0.28), (0.36, 0.08)], "#7a6b4f", ("#7e9377", "#a3b096", "#667f68"), 0.2, 0.05, 6, None, 0.011), ombelles)):
        d = planche()
        dessiner(d)
        ruban(d, *((0.386, 0.86), (0.345, 0.84), (0.35, 0.9))[i], 0.12 - 0.1 * i)
        feuilles.append(papier(d.pixels(), 431 + i, 0.016))
    garder("art_herbier", np.concatenate(feuilles, axis=1), 86)


# --------------------------------------------------------------------------- brume

def art_brume() -> None:
    """Montagnes à l'encre qui se perdent dans la brume, un soleil rouge."""
    nx, ny, large, haut = 768, 304, 1.5, 0.594
    img = horizon(nx, ny, large, haut, ("#e7e1d3", "#f1ece1"), (1.09, 0.17, 0.062, "#c4513a", "#d67a5c"), [
        ([(-0.1, 0.34), (0.16, 0.27), (0.38, 0.33), (0.62, 0.22), (0.8, 0.3), (1.02, 0.26), (1.24, 0.32), (1.6, 0.24)], "#c3c6bf", "#efeadf", 0.17, 0.008, 8),
        ([(-0.1, 0.32), (0.12, 0.38), (0.3, 0.29), (0.46, 0.2), (0.6, 0.31), (0.86, 0.39), (1.14, 0.35), (1.4, 0.27), (1.6, 0.34)], "#9ba39f", "#ebe6da", 0.17, 0.01, 9),
        ([(-0.1, 0.43), (0.22, 0.4), (0.44, 0.46), (0.76, 0.42), (0.98, 0.35), (1.18, 0.42), (1.6, 0.45)], "#707b79", "#e4dfd2", 0.15, 0.009, 10),
        ([(-0.1, 0.42), (0.1, 0.46), (0.36, 0.53), (0.7, 0.51), (1.1, 0.54), (1.36, 0.47), (1.6, 0.44)], "#454f50", "#cfcabd", 0.14, 0.007, 11),
        ([(-0.1, 0.5), (0.14, 0.53), (0.34, 0.6), (0.8, 0.62), (1.24, 0.6), (1.6, 0.53)], "#262d30", "#5d6564", 0.13, 0.005, 12)], 441, 0.2)
    d = Dessin(nx, ny, large, haut)
    for x, y, h in ((0.06, 0.512, 0.105), (0.105, 0.52, 0.075), (0.15, 0.53, 0.09), (1.4, 0.558, 0.08), (1.445, 0.55, 0.11), (1.482, 0.545, 0.07)):   # pins
        d.trait([(x, y + 0.01), (x + 0.002, y - h)], "#262d30", 0.0042, 0.0018)
        for q in np.linspace(0.22, 0.97, 9):
            r = 0.3 * h * (1.05 - q)
            d.aplat([(x - r, y - h * q + 0.007), (x, y - h * q - 0.006), (x + 0.86 * r, y - h * q + 0.005), (x, y - h * q + 0.002)], "#262d30")
    for x, y, e in ((0.87, 0.115, 0.015), (0.915, 0.095, 0.011), (0.945, 0.128, 0.009), (0.83, 0.1, 0.008)):
        d.trait([(x - e, y - 0.35 * e), (x - 0.45 * e, y - 0.5 * e), (x, y), (x + 0.5 * e, y - 0.55 * e), (x + e, y - 0.3 * e)], "#4b5253", 0.0032, 0.0016)
    garder("art_brume", papier(coller(img, d), 447, 0.014), 88)


# --------------------------------------------------------------------------- plan de vélo

class Plan(Dessin):
    """Tirage bleu : traits clairs, tubes à deux lignes."""

    ENCRE, FOND = "#e4edf0", "#24486c"

    def cercle(self, x: float, y: float, r: float, gros: float) -> None:
        self.trait([(x + r * np.cos(a), y + r * np.sin(a)) for a in np.linspace(0, TAU, 73)], self.ENCRE, gros)

    def tube(self, pts, gros: float) -> None:
        self.trait(pts, self.ENCRE, gros)
        self.trait(pts, self.FOND, gros - 0.0052)

    def cote(self, a, b, decale: float) -> None:
        """Ligne de cote entre deux points, à `decale` d'eux, avec ses flèches et son chiffre."""
        a, b = np.array(a, float), np.array(b, float)
        t = (b - a) / np.hypot(*(b - a))
        n = np.array([-t[1], t[0]])
        p, q = a + n * decale, b + n * decale
        for u, v in ((a, p), (b, q)):
            self.trait([u + n * 0.15 * decale, v + n * 0.012 * np.sign(decale)], self.ENCRE, 0.0014)
        m = (p + q) / 2
        for u, v in ((p, m - t * 0.03), (m + t * 0.03, q)):
            self.trait([u, v], self.ENCRE, 0.0017)
        for u, s in ((p, 1), (q, -1)):
            self.aplat([u, u + s * t * 0.016 + n * 0.0042, u + s * t * 0.016 - n * 0.0042], self.ENCRE)
        for i in (-1, 0, 1):
            self.trait([m + t * 0.011 * i - n * 0.006, m + t * 0.011 * i + n * 0.006], self.ENCRE, 0.0026)


def art_velo() -> None:
    """Plan bleu d'un vélo de route, coté, avec le détail du pédalier."""
    nx, ny, large, haut = 704, 480, 1.1, 0.75
    d = Plan(nx, ny, large, haut)
    for i in range(1, 22):
        d.trait([(0.05 * i, 0), (0.05 * i, haut)], "#335a80", 0.0012)
    for i in range(1, 15):
        d.trait([(0, 0.05 * i), (large, 0.05 * i)], "#335a80", 0.0012)
    marge = 0.028
    d.trait([(marge, marge), (large - marge, marge), (large - marge, haut - marge), (marge, haut - marge), (marge, marge)], d.ENCRE, 0.0026)

    arriere, avant, pedalier, selle, potence, douille = (0.3, 0.44), (0.765, 0.44), (0.488, 0.452), (0.436, 0.222), (0.654, 0.2), (0.672, 0.262)
    for roue in (arriere, avant):
        for r, e in ((0.166, 0.0052), (0.157, 0.0022), (0.149, 0.0022), (0.011, 0.0024)):
            d.cercle(*roue, r, e)
        for i in range(28):
            a, b = TAU * i / 28, TAU * i / 28 + (0.42 if i % 2 else -0.42)
            d.trait([(roue[0] + 0.011 * np.cos(b), roue[1] + 0.011 * np.sin(b)), (roue[0] + 0.149 * np.cos(a), roue[1] + 0.149 * np.sin(a))], d.ENCRE, 0.0011)
    d.tube([arriere, pedalier], 0.0115)
    d.tube([arriere, selle], 0.0095)
    d.tube(courbe([douille, (0.69, 0.33), (0.725, 0.41), avant], 10), 0.0125)
    d.tube([(selle[0] + 0.004, selle[1] + 0.014), (potence[0] + 0.004, potence[1] + 0.016)], 0.0165)
    d.tube([pedalier, douille], 0.0185)
    d.tube([pedalier, selle, (0.425, 0.172)], 0.0165)
    d.tube([(potence[0] - 0.003, potence[1] - 0.012), (douille[0] + 0.002, douille[1] + 0.008)], 0.0215)
    d.aplat(courbe([(0.362, 0.158), (0.395, 0.152), (0.44, 0.158), (0.49, 0.163), (0.488, 0.172), (0.44, 0.173), (0.4, 0.181), (0.366, 0.177)], 8, True), d.ENCRE)
    d.tube(courbe([(0.65, 0.188), (0.68, 0.168), (0.722, 0.166), (0.748, 0.186), (0.742, 0.222), (0.708, 0.236), (0.684, 0.232)], 10), 0.0115)
    d.trait([(0.742, 0.18), (0.752, 0.212), (0.735, 0.25)], d.ENCRE, 0.0045, 0.003)                # levier de frein
    for r, e in ((0.047, 0.003), (0.039, 0.0018), (0.012, 0.0026)):
        d.cercle(*pedalier, r, e)
    for i in range(36):
        a = TAU * i / 36
        d.rond(pedalier[0] + 0.0495 * np.cos(a), pedalier[1] + 0.0495 * np.sin(a), 0.0021, d.ENCRE, n=8)
    for a in np.linspace(0, TAU, 5, endpoint=False) + 0.3:
        d.trait([(pedalier[0] + q * np.cos(a), pedalier[1] + q * np.sin(a)) for q in (0.012, 0.039)], d.ENCRE, 0.0042)
    for s, y in ((-1, 0.0465), (1, 0.0465)):                                                        # chaîne
        d.trait([(arriere[0] + 0.002, arriere[1] + s * 0.018), (pedalier[0], pedalier[1] + s * y)], d.ENCRE, 0.0026)
    d.cercle(*arriere, 0.018, 0.0024)
    for a in (0.95, 0.95 + np.pi):
        bout = (pedalier[0] + 0.082 * np.cos(a), pedalier[1] + 0.082 * np.sin(a))
        d.trait([pedalier, bout], d.ENCRE, 0.0072, 0.005)
        d.rect(bout[0] - 0.02, bout[1] - 0.0045, bout[0] + 0.02, bout[1] + 0.0045, d.ENCRE)
    d.cote(arriere, avant, 0.212)
    d.cote((0.3, 0.606), (0.3, 0.274), 0.212)
    d.cote(selle, potence, -0.115)

    x, y = 0.945, 0.585                                                                             # détail du plateau
    for r, e in ((0.062, 0.0026), (0.05, 0.0016), (0.018, 0.0024), (0.008, 0.002)):
        d.cercle(x, y, r, e)
    for i in range(24):
        a = TAU * i / 24
        d.aplat([(x + r * np.cos(a + b), y + r * np.sin(a + b)) for r, b in ((0.062, -0.075), (0.071, 0), (0.062, 0.075))], d.ENCRE)
    for a in np.linspace(0, TAU, 5, endpoint=False) - QUART:
        d.cercle(x + 0.034 * np.cos(a), y + 0.034 * np.sin(a), 0.0062, 0.0018)
    for a in (0, QUART):
        d.trait([(x - 0.086 * np.cos(a), y - 0.086 * np.sin(a)), (x + 0.086 * np.cos(a), y + 0.086 * np.sin(a))], d.ENCRE, 0.0012)
    d.trait(courbe([(0.532, 0.485), (0.62, 0.62), (0.76, 0.66), (0.87, 0.615)], 12), d.ENCRE, 0.0015)
    for i, l in enumerate((0.1, 0.07, 0.085)):                                                      # cartouche
        d.trait([(0.07, 0.635 + 0.02 * i), (0.07 + l, 0.635 + 0.02 * i)], d.ENCRE, 0.0055 if i == 0 else 0.003)
    fond = aplat(ny, nx, d.FOND) * (1 + 0.05 * noise(ny, nx, 2, 2, 451) + 0.02 * noise(ny, nx, 40, 40, 452))[..., None]
    garder("art_velo", papier(coller(fond, d), 455, 0.012), 88)


# --------------------------------------------------------------------------- régate

def voilier(d: Dessin, x: float, y: float, h: float, voile: str, foc: str, coque: str, gite: float) -> None:
    """Voilier posé en (x, y), mât de hauteur h, penché de `gite`."""
    c, s = np.cos(gite), np.sin(gite)

    def pose(pts):
        return [(x + a * h * c - b * h * s, y + a * h * s + b * h * c) for a, b in pts]
    d.aplat(pose([(-0.3, -0.05), (0.34, -0.06), (0.24, 0.05), (-0.23, 0.05)]), coque)
    d.trait(pose([(0.02, -0.05), (0.02, -1.0)]), "#4a3d33", 0.028 * h, 0.018 * h)
    d.aplat(pose([*courbe([(-0.01, -0.98), (-0.16, -0.62), (-0.3, -0.16)], 10), (-0.01, -0.14)]), voile)
    d.aplat(pose([*courbe([(0.05, -0.86), (0.2, -0.5), (0.33, -0.12)], 10), (0.055, -0.15)]), foc)
    for i in range(3):                                                                              # reflet
        l, z = h * (0.24 - 0.05 * i), y + h * (0.1 + 0.055 * i)
        d.trait([(x - l + 0.02 * i, z), (x + l * 0.7, z)], "#eef2ea", 0.02 * h, 0.012 * h)


def art_regate() -> None:
    """Jour de régate : cinq voiliers sur une mer en bandes, un phare."""
    nx, ny, large, haut = 704, 480, 1.1, 0.75
    d = Dessin(nx, ny, large, haut, "#dfe8e2")
    d.rect(0, 0.16, large, 0.31, "#ece7d6")
    d.rect(0, 0.24, large, 0.31, "#f4e3c6")
    d.rond(0.27, 0.19, 0.062, "#f0b978")
    for x, y, l in ((0.5, 0.1, 0.11), (0.58, 0.125, 0.085), (0.12, 0.075, 0.075), (0.8, 0.06, 0.1)):
        d.trait([(x - l, y), (x + l, y)], "#f7f3e9", 0.024)
    d.aplat([*courbe([(0.78, 0.312), (0.84, 0.292), (0.92, 0.262), (1.0, 0.252), (1.12, 0.24)], 10), (1.12, 0.33), (0.78, 0.33)], "#7f9a80")
    d.aplat([*courbe([(0.84, 0.312), (0.92, 0.29), (1.02, 0.284), (1.12, 0.276)], 10), (1.12, 0.33), (0.84, 0.33)], "#c8b48c")
    d.aplat([(0.952, 0.262), (0.96, 0.128), (0.992, 0.128), (1.0, 0.262)], "#f8f4ea")
    for a, b in ((0.158, 0.186), (0.214, 0.24)):
        e0, e1 = 0.0165 + 0.0075 * (a - 0.128) / 0.134, 0.0165 + 0.0075 * (b - 0.128) / 0.134
        d.aplat([(0.976 - e0, a), (0.976 + e0, a), (0.976 + e1, b), (0.976 - e1, b)], "#cf5d43")
    d.rect(0.955, 0.12, 0.997, 0.129, "#2f4a5c")
    d.rect(0.964, 0.096, 0.988, 0.12, "#f4d58d")
    d.aplat([(0.958, 0.097), (0.976, 0.075), (0.994, 0.097)], "#cf5d43")
    mer = ((0.31, "#a5c6c8"), (0.375, "#7fb0bb"), (0.45, "#5b95a8"), (0.54, "#3f7a92"), (0.64, "#2b5f7a"))
    for i, (y, c) in enumerate(mer):
        x = np.linspace(0, large, 90)
        d.aplat([*zip(x, y + (0.0065 * i) * np.sin(x * (17 - 1.5 * i) + 1.7 * i)), (large, haut), (0, haut)], c)
    for i, (x, y, l) in enumerate(((0.08, 0.4, 0.05), (0.43, 0.415, 0.06), (0.93, 0.405, 0.05), (0.16, 0.49, 0.07), (0.62, 0.505, 0.06), (0.99, 0.5, 0.06), (0.09, 0.6, 0.08), (0.5, 0.605, 0.07), (0.86, 0.59, 0.08), (0.27, 0.69, 0.1), (0.72, 0.7, 0.1), (1.02, 0.68, 0.07))):
        q = np.linspace(-l, l, 14)
        d.trait(list(zip(x + q, y + 0.004 * np.sin(q * 90 + i))), "#d5e6e2", 0.0035 + 0.0022 * y, 0.0015)
    voilier(d, 0.52, 0.345, 0.115, "#f6f1e4", "#f6f1e4", "#2f4a5c", -0.03)
    voilier(d, 0.7, 0.372, 0.15, "#e3ad4b", "#f6f1e4", "#5a3d2f", 0.05)
    voilier(d, 0.19, 0.44, 0.22, "#f8f4ea", "#cf5d43", "#26394d", -0.06)
    voilier(d, 0.87, 0.54, 0.29, "#f8f4ea", "#2f4a5c", "#cf5d43", 0.07)
    voilier(d, 0.46, 0.645, 0.42, "#cf5d43", "#f8f4ea", "#f4ecd9", -0.08)
    for x, y, e in ((0.62, 0.17, 0.02), (0.665, 0.145, 0.015), (0.4, 0.09, 0.013)):
        d.trait([(x - e, y - 0.35 * e), (x - 0.45 * e, y - 0.55 * e), (x, y), (x + 0.5 * e, y - 0.6 * e), (x + e, y - 0.35 * e)], "#5b6a70", 0.0042, 0.002)
    garder("art_regate", papier(d.pixels(), 461, 0.018), 88)


# --------------------------------------------------------------------------- ondes années 70

def art_ondes() -> None:
    """Cinq bandes brun, brique, orange, moutarde et crème qui tournent autour d'un soleil."""
    nx, ny, large, haut = 720, 480, 1.2, 0.8
    d = Dessin(nx, ny, large, haut, "#f1dfbd")

    def arc(cx: float, cy: float, r: float, a0: float, a1: float) -> list:
        return [(cx + r * np.cos(a), cy + r * np.sin(a)) for a in np.linspace(a0, a1, 60)]
    chemin = np.array([(-0.2, 0.62), (0.3, 0.62), *arc(0.3, 0.34, 0.28, QUART, 0)[1:], *arc(0.8, 0.34, 0.22, np.pi, TAU)[1:], (1.02, 1.0)])
    sens = np.gradient(chemin, axis=0)
    normale = np.stack([sens[:, 1], -sens[:, 0]], 1) / np.hypot(*sens.T)[:, None]
    pas = 0.042
    d.rond(0.3, 0.27, 0.118, "#c9572f")
    d.rond(0.3, 0.27, 0.078, "#e9b04a")
    for i, c in enumerate(("#5c2f20", "#a8432a", "#d9713a", "#e9b04a", "#7d8c5c")):
        a, b = chemin + normale * pas * (i - 2.5), chemin + normale * pas * (i - 1.5 + 0.04)
        for j in range(len(chemin) - 1):
            d.aplat([a[j], a[j + 1], b[j + 1], b[j]], c)
    img = d.pixels()[..., :3]
    usure = 0.05 * np.clip(noise(ny, nx, 5, 5, 471) - 1.1, 0, 1) + 0.03 * np.clip(noise(ny, nx, 60, 60, 472) - 1.6, 0, 1)
    garder("art_ondes", papier(fondre(img, "#f6ead0", usure * 4), 475, 0.018), 88)


# --------------------------------------------------------------------------- jungle

def palme(d: Dessin, pts, couleurs, long: float, gros: float) -> None:
    """Palme : folioles fines des deux côtés d'une nervure souple."""
    axe = courbe(pts, 22)
    n = len(axe)
    for i in range(4, n - 1, 2):
        t, q = np.arctan2(*(axe[i] - axe[i - 1])[::-1]), i / n
        l = long * np.sin(np.pi * (0.14 + 0.8 * q)) ** 0.7
        for s in (-1, 1):
            feuille(d, *axe[i], t + s * (1.05 - 0.45 * q), l, 0.105 * l + 0.004, couleurs[(i // 2 + (s > 0)) % len(couleurs)], 0.12 * s)
    d.trait(axe, couleurs[0], gros, gros * 0.3)


def monstera(d: Dessin, x: float, y: float, r: float, angle: float, limbe: str, nerf: str) -> None:
    """Feuille de monstera : lobes larges de part et d'autre de la nervure, attachée en (x, y)."""
    t = np.array([np.cos(angle), np.sin(angle)])
    base = np.array([x, y])
    for q, l, ouvert in ((0.06, 0.6, 2.2), (0.14, 0.74, 1.72), (0.3, 0.76, 1.36), (0.47, 0.68, 1.08), (0.64, 0.54, 0.82), (0.8, 0.38, 0.52)):
        for s in (-1, 1):
            p = base + t * r * q
            feuille(d, *p, angle + s * ouvert, r * l, r * 0.27, limbe, -0.1 * s)
    feuille(d, *(base - t * 0.02 * r), angle, r * 1.12, r * 0.4, limbe, 0)
    for q, l, ouvert in ((0.06, 0.45, 2.2), (0.14, 0.58, 1.72), (0.3, 0.6, 1.36), (0.47, 0.54, 1.08), (0.64, 0.42, 0.82)):
        for s in (-1, 1):
            p = base + t * r * q
            d.trait([p + k * r * l * np.array([np.cos(angle + s * ouvert - 0.12 * s * k), np.sin(angle + s * ouvert - 0.12 * s * k)]) for k in np.linspace(0, 1, 8)], nerf, 0.018 * r, 0.006 * r)
    d.trait([base - t * 0.3 * r, base + t * r], nerf, 0.034 * r, 0.01 * r)


def bananier(d: Dessin, x: float, y: float, angle: float, long: float, large: float, limbe: str, nerf: str) -> None:
    feuille(d, x, y, angle, long, large, limbe, 0.14)
    c, s = np.cos(angle), np.sin(angle)
    for q in np.linspace(0.08, 0.92, 17):
        demi = 0.44 * large * np.sin(np.pi * q ** 0.8) ** 0.85
        u, v = long * q, 0.14 * long * q * q
        for e in (-1, 1):
            a, b = (u, v), (u + 0.09 * long, v + e * demi)
            d.trait([(x + m * c - n * s, y + m * s + n * c) for m, n in (a, b)], nerf, 0.0026, 0.001)
    d.trait([(x + long * q * c - 0.14 * long * q * q * s, y + long * q * s + 0.14 * long * q * q * c) for q in np.linspace(0, 0.98, 16)], nerf, 0.0085, 0.002)


def toucan(d: Dessin, x: float, y: float, h: float) -> None:
    """Toucan perché en (x, y), tourné vers la droite, haut de h."""
    def pose(pts):
        return [(x + a * h, y - b * h) for a, b in pts]
    d.aplat(pose(courbe([(-0.16, 0.12), (-0.22, -0.2), (-0.17, -0.52), (-0.08, -0.5), (-0.02, -0.1)], 8, True)), "#1b2225")
    d.aplat(pose(courbe([(-0.05, 0.02), (-0.2, 0.2), (-0.21, 0.5), (-0.08, 0.76), (0.08, 0.86), (0.22, 0.78), (0.23, 0.6), (0.16, 0.34), (0.08, 0.08)], 10, True)), "#232b2e")
    d.aplat(pose(courbe([(0.05, 0.76), (0.18, 0.8), (0.24, 0.68), (0.21, 0.5), (0.11, 0.42), (0.04, 0.56)], 10, True)), "#f3ead6")
    d.aplat(pose([*courbe([(0.19, 0.83), (0.38, 0.88), (0.58, 0.78), (0.66, 0.56)], 10), *courbe([(0.6, 0.6), (0.44, 0.66), (0.22, 0.66)], 10)]), "#e58a35")
    d.aplat(pose([*courbe([(0.57, 0.77), (0.63, 0.68), (0.66, 0.56)], 8), (0.6, 0.6), (0.56, 0.66)]), "#22292b")
    d.trait(pose(courbe([(0.22, 0.735), (0.4, 0.745), (0.57, 0.67)], 8)), "#a9552a", 0.012 * h)
    d.rond(*pose([(0.13, 0.72)])[0], 0.05 * h, "#4f9bb3")
    d.rond(*pose([(0.135, 0.72)])[0], 0.024 * h, "#14191b")
    d.trait(pose([(0.0, 0.05), (0.02, -0.03)]), "#5c7f8c", 0.03 * h)


def art_jungle() -> None:
    """Jungle à la gouache : bananiers, palmes, monsteras, fleurs orange et un toucan."""
    nx, ny, large, haut = 720, 480, 1.2, 0.8
    d = Dessin(nx, ny, large, haut, "#17302a")
    d.rond(0.63, 0.3, 0.23, "#e8c58e")
    for x, y, a, l, w, c in ((-0.05, 0.75, -1.05, 0.72, 0.21, "#24473b"), (0.32, 0.86, -1.75, 0.68, 0.2, "#29503f"), (0.9, 0.9, -1.3, 0.76, 0.22, "#24473b"), (1.24, 0.55, -2.45, 0.6, 0.19, "#2b5443"), (0.62, 0.92, -1.42, 0.5, 0.17, "#2f5a47")):
        bananier(d, x, y, a, l, w, c, "#3d6b55")
    palme(d, [(-0.04, 0.44), (0.12, 0.25), (0.3, 0.17), (0.46, 0.2)], ("#4c7d5d", "#5d8f68"), 0.17, 0.009)
    palme(d, [(1.24, 0.2), (1.08, 0.13), (0.92, 0.17), (0.8, 0.27)], ("#457456", "#578862"), 0.16, 0.009)
    palme(d, [(0.4, 0.86), (0.5, 0.66), (0.62, 0.55), (0.78, 0.53)], ("#3f6d53", "#4f8160"), 0.15, 0.008)
    branche = courbe([(0.36, 0.52), (0.55, 0.475), (0.74, 0.485), (0.95, 0.44)], 14)
    d.trait(branche, "#5b4030", 0.02, 0.012)
    toucan(d, 0.625, 0.472, 0.27)
    for x, y, r, a, c, n in ((0.12, 0.62, 0.2, -0.7, "#6f9c6a", "#a9c493"), (0.29, 0.8, 0.19, -1.35, "#87b07a", "#c0d6a4"), (1.06, 0.66, 0.21, -2.25, "#6a9767", "#a4c08f"), (0.84, 0.82, 0.17, -1.8, "#8ab37d", "#c3d8a7"), (1.2, 0.86, 0.17, -2.0, "#7ba672", "#b5cf9b")):
        monstera(d, x, y, r, a, c, n)
    for x, y, e in ((0.5, 0.73, 1.0), (0.97, 0.4, 0.8), (0.05, 0.3, 0.85), (0.7, 0.74, 0.7)):                       # oiseaux de paradis
        for i, (a, l) in enumerate(((-2.2, 0.1), (-1.8, 0.125), (-1.4, 0.12), (-1.0, 0.095))):
            feuille(d, x, y, a, l * e, 0.028 * e, ("#e2763a", "#f0a24a")[i % 2], 0.08)
        feuille(d, x, y, -0.62, 0.095 * e, 0.018 * e, "#3f6ca8", -0.1)
        feuille(d, x - 0.012 * e, y + 0.004, -0.12, 0.13 * e, 0.03 * e, "#a8443a", -0.1)
    garder("art_jungle", papier(d.pixels(), 481, 0.02), 88)


TABLEAUX = {f.__name__: f for f in (art_herbier, art_brume, art_velo, art_regate, art_ondes, art_jungle)}

if __name__ == "__main__":
    for nom in sys.argv[1:] or TABLEAUX:
        TABLEAUX[nom]()
