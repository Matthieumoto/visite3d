"""Bêtes en bac : aquarium sur son meuble, bocal du poisson rouge, cage du lapin. (Bêtes, herbes et foin : animaux_petits.py.)"""
import math
from typing import NamedTuple

from mathutils import Vector

from kit import piece
from pieces.animaux_betes import nappe
from pieces.animaux_formes import ombrer
from pieces.animaux_petits import CORAIL, EAU, NEON, ROUGE, SCALAIRE, foin, galets, lapin, larges, poisson, rubans, touffe
from pieces.jardin_cabanes import grillage_droit
from pieces.plantes import Feuillage
from pieces.rangements import BOIS

NOIR_MAT = "#24272a"


def caillou(k, at, r, aplat=0.7, color="#a39a8c", mat=EAU, bosse=0.35):
    """Pierre roulée, à demi enfoncée."""
    o = k.sphere(r, at, mat, scale=(k.rng.uniform(0.9, 1.35), k.rng.uniform(0.8, 1.1), aplat), sub=3 if r > 0.035 else 2, color=color, rot=(0, 0, k.rng.uniform(0, 180)))
    return k.rumple(o, r * bosse, r * 0.9)


def lit(k, x0, x1, y0, y1, z, avant, arriere, mat, color=None, nx=16, ny=6):
    """Sable ou gravier : surface douce, plus haute au fond, et sa tranche visible derrière la vitre."""
    def h(i, j):
        t = j / ny
        return z + avant + (arriere - avant) * t * t + 0.007 * math.sin(1.7 * i + 2 * t) * math.sin(2.9 * t + 0.6 * i)
    pts = [[(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, h(i, j)) for i in range(nx + 1)] for j in range(ny + 1)]
    k.sheet(pts, mat, color=color, soft=True)
    k.sheet([[(x, y0, z) for x, _, _ in pts[0]], pts[0]], mat, color=color)
    for i, x in ((0, x0), (nx, x1)):
        bord = [(x, y0 + (y1 - y0) * j / ny, h(i, j)) for j in range(ny + 1)]
        k.sheet([[(x, y, z) for _, y, _ in bord], bord] if i else [bord, [(x, y, z) for _, y, _ in bord]], mat, color=color)


def vitre(k, pied, bas, haut, color="#6fa3ad"):
    """Pan de verre vu de dehors : une seule face, un peu d'eau dans la teinte (deux faces voileraient ce qu'il y a derrière)."""
    k.sheet([[(x, y, z) for x, y in pied] for z in (bas, haut)], "lib_glass", color=color)


# --------------------------------------------------------------------------- aquarium

def meuble_bas(k, w, d, hm):
    """Meuble d'aquarium : socle en retrait, caisse, plateau, deux portes affleurantes à poignées barres."""
    k.box((w - 0.06, d - 0.05, 0.06), (0, 0.015, 0), EAU, r=0.001, seg=1, color=NOIR_MAT)
    for x in (-w / 2 + 0.0095, w / 2 - 0.0095):
        k.box((0.019, d - 0.022, hm - 0.06 - 0.025), (x, 0.011, 0.06), "tint_oak", r=0.001, seg=1, grain=2)
    k.box((w - 0.038, 0.006, hm - 0.085), (0, d / 2 - 0.006, 0.06), "tint_oak", r=0, grain=0)
    k.box((w - 0.038, d - 0.030, 0.019), (0, 0.010, 0.06), "tint_oak", r=0, grain=0)
    k.box((w + 0.012, d + 0.008, 0.025), (0, 0, hm - 0.025), "tint_oak", r=0.002, grain=0)
    for s in (-1, 1):
        k.front(w / 2 - 0.0035, hm - 0.06 - 0.025 - 0.006, (s * w / 4, -d / 2, 0.063), "tint_oak", t=0.019, r=0.0015)
        k.tube([(s * 0.032, -d / 2 - 0.018, 0.44), (s * 0.032, -d / 2 - 0.018, 0.56)], 0.0045, "lib_foliage", seg=8, color=NOIR_MAT)
        for z in (0.452, 0.548):
            k.cyl(0.0036, 0.0036, 0.019, (s * 0.032, -d / 2 + 0.001, z), "lib_foliage", seg=6, bevel=0, rot=(90, 0, 0), color=NOIR_MAT)


def cuve(k, x, y, z0, z1):
    """Cuve : cadre bas, vitres, joints noirs, fond dégradé, eau et rampe. x, y = demi-cotes."""
    k.prism([(-x - 0.003, -y - 0.003), (x + 0.003, -y - 0.003), (x + 0.003, y + 0.003), (-x - 0.003, y + 0.003)], 0.022, (0, 0, z0 - 0.002), EAU, r=0.0015, color=NOIR_MAT)
    for s in (-1, 1):
        vitre(k, [(s * x, -s * y), (s * x, s * y)], z0 + 0.018, z1)
        for t in (-1, 1):                                    # joints d'angle
            k.box((0.005, 0.005, z1 - z0 - 0.02), (s * (x - 0.0085), t * (y - 0.0085), z0 + 0.018), EAU, r=0, color=NOIR_MAT)
        k.box((0.018, 2 * y + 0.004, 0.012), (s * (x - 0.008), 0, z1 - 0.004), EAU, r=0.0015, seg=1, color=NOIR_MAT)
    vitre(k, [(-x, -y), (x, -y)], z0 + 0.018, z1)
    for t in (-1, 1):
        k.box((2 * x + 0.002, 0.018, 0.012), (0, t * (y - 0.008), z1 - 0.004), EAU, r=0.0015, seg=1, color=NOIR_MAT)
    bas, haut = z0 + 0.018, z1 - 0.045                       # fond de la cuve, niveau de l'eau
    fond = [("#164a5c", 0.0), ("#1f6f8b", 0.35), ("#3aa0bf", 0.75), ("#7accdc", 1.0)]
    nappe(k, [[Vector((u * (x - 0.007), y - 0.004, bas + (z1 - 0.006 - bas) * t)) for u in (-1, 0, 1)] for _, t in fond], [(a[0], b[0]) for a, b in zip(fond, fond[1:])], EAU)
    k.sheet([[(u * (x - 0.007), v * (y - 0.007), haut) for u in (-1, 0, 1)] for v in (-1, 1)], "lib_water", color="#bfe6ec")
    k.box((0.72, 0.085, 0.016), (0, -0.03, z1 + 0.020), EAU, r=0.004, color=NOIR_MAT)
    k.box((0.68, 0.050, 0.003), (0, -0.03, z1 + 0.0175), "lib_bulb", r=0, color="#e8f3ff")
    for s in (-1, 1):
        k.box((0.012, 0.070, 0.016), (s * 0.330, -0.03, z1 + 0.006), EAU, r=0.002, seg=1, color=NOIR_MAT)


def decor_aquarium(k, x, y, bas):
    """Gravier, pierres, racine et plantes."""
    lit(k, -x + 0.007, x - 0.007, -y + 0.007, y - 0.005, bas, 0.035, 0.075, "lib_gravel", "#fff4e2")
    for px, py, r, t in ((0.175, 0.030, 0.062, 0.85), (0.255, -0.020, 0.043, 0.75), (0.105, -0.055, 0.030, 0.7), (-0.245, -0.075, 0.027, 0.7), (-0.05, -0.115, 0.016, 0.7)):
        caillou(k, (px, py, bas + 0.045), r, t, k.rng.choice(("#8d8a84", "#9b958a", "#7f8184")))
    brun = "#80593d"                                         # racine
    k.rumple(k.taper([(-0.02, 0.05, bas + 0.03), (-0.08, 0.02, bas + 0.12), (-0.17, 0.02, bas + 0.17), (-0.235, -0.02, bas + 0.235)], 0.021, 0.005, EAU, step=0.03, seg=8, color=brun), 0.007, 0.03)
    k.rumple(k.taper([(-0.075, 0.022, bas + 0.115), (-0.045, -0.01, bas + 0.19), (-0.07, -0.03, bas + 0.255)], 0.013, 0.004, EAU, step=0.03, seg=7, color=brun), 0.005, 0.03)
    k.rumple(k.taper([(-0.05, 0.03, bas + 0.07), (0.02, -0.02, bas + 0.10), (0.075, -0.055, bas + 0.075)], 0.014, 0.004, EAU, step=0.03, seg=7, color=brun), 0.005, 0.03)
    f = Feuillage(k)
    rubans(k, f, -0.315, 0.095, bas + 0.06, 13, 0.36)
    rubans(k, f, 0.330, 0.100, bas + 0.06, 11, 0.33, vert="#4b8a3c", clair="#a2c463")
    touffe(k, f, -0.150, 0.105, bas + 0.06, 7, 0.22, "#b5483c", "#e8836a", 0.034)
    touffe(k, f, 0.215, 0.115, bas + 0.07, 6, 0.25, "#4f8f3b", "#b3d06a", 0.026)
    larges(k, f, -0.110, -0.060, bas + 0.035, 7, 0.062)
    larges(k, f, 0.300, -0.085, bas + 0.035, 6, 0.050)
    for i in range(16):                                      # gazon de l'avant
        px = -0.36 + 0.048 * i + k.rng.uniform(-0.012, 0.012)
        for q in range(4):
            f.losange((px, -0.150 + k.rng.uniform(0, 0.03), bas + 0.036), 90 * q + 31 * i, 58, 0.026, 0.006, "#4c8c3a", "#a9cc63")
    f.poser(mat=EAU)


def poissons_aquarium(k, bas):
    """Deux scalaires, un banc de néons, deux petits poissons corail."""
    poisson(k, SCALAIRE, (0.055, -0.030, bas + 0.235), cap=18, pique=-4)
    poisson(k, SCALAIRE, (0.180, 0.055, bas + 0.275), cap=-14, pique=3, taille=0.85, courbe=-0.1)
    for px, py, pz, cap in ((-0.235, -0.085, 0.150, 172), (-0.175, -0.060, 0.172, 165), (-0.285, -0.050, 0.180, 176), (-0.215, -0.105, 0.195, 168), (-0.150, -0.095, 0.140, 160), (-0.265, -0.095, 0.215, 170)):
        poisson(k, NEON, (px, py, bas + pz), cap=cap, courbe=k.rng.uniform(-0.15, 0.15), n=6)
    poisson(k, CORAIL, (0.265, -0.080, bas + 0.165), cap=-22, pique=6)
    poisson(k, CORAIL, (0.015, -0.110, bas + 0.115), cap=188, pique=-5, courbe=-0.12)


@piece("aquarium_80", "Aquarium sur meuble", "leisure", "decor", variants=BOIS, budget=7000, styles=["contemporain", "scandinave", "classique"],
       tags=["animal", "aquarium", "poisson", "poissons", "eau", "plantes", "meuble", "lumière", "salon", "chambre", "bureau"])
def aquarium_80(k):
    w, d, hm, hv = 0.81, 0.41, 0.70, 0.45                    # meuble : largeur, profondeur, hauteur ; hauteur de la cuve
    x, y, z0, z1 = 0.40, 0.19, hm + 0.003, hm + hv
    bas = z0 + 0.018
    meuble_bas(k, w, d, hm)
    cuve(k, x, y, z0, z1)
    k.light((0, -0.05, z1 - 0.09), color="#d6ecff", intensity=0.6, distance=2.0)
    decor_aquarium(k, x, y, bas)
    poissons_aquarium(k, bas)
    k.fit(w + 0.012, d + 0.020, hm + hv + 0.036)


# --------------------------------------------------------------------------- bocal

GALETS = [("blanc", "Galets blancs", "#efeae0"), ("bleu", "Galets bleus", "#4f9ab5"), ("naturel", "Galets naturels", "#b59c80"), ("noir", "Galets noirs", "#44474c")]


@piece("bocal_poisson", "Bocal et son poisson rouge", "leisure", "decor", mount="surface", variants=GALETS, budget=6000,
       tags=["animal", "poisson", "poisson rouge", "bocal", "aquarium", "eau", "galets", "bureau", "salon", "cuisine", "chambre"])
def bocal_poisson(k):
    profil = [(0.052, 0.0), (0.078, 0.006), (0.104, 0.030), (0.120, 0.064), (0.1235, 0.092), (0.118, 0.124), (0.101, 0.156), (0.084, 0.174), (0.0775, 0.184), (0.0790, 0.193), (0.0835, 0.199)]
    k.lathe([(0, 0), *profil, (0.0822, 0.2006), (0.0800, 0.1990), (0.0758, 0.1930), (0.0742, 0.1850)], (0, 0, 0), "lib_glass", 34, color="#d3e6e9")
    for r, z, ep in ((0.0822, 0.1990, 0.0027), (0.0560, 0.0030, 0.0029)):                                     # lèvre et pied : verre épais, plus visible
        k.tube([(r * math.cos(math.tau * i / 34), r * math.sin(math.tau * i / 34), z) for i in range(34)], ep, "lib_water", seg=6, closed=True, color="#e6f3f4")
    # galets : un fond plein, deux rangs contre le verre, puis des pierres posées
    k.lathe([(0, 0.0046), (0.046, 0.0046), (0.066, 0.0090), (0.0830, 0.030), (0.080, 0.033), (0, 0.035)], (0, 0, 0), "tint_stoneware", 18, color="#7d7d7d")
    poses = []
    for i in range(46):
        a, t = 2.4 * i, math.sqrt((i + 0.5) / 46)
        poses.append(((0.082 * t * math.cos(a), 0.082 * t * math.sin(a), 0.0350 - 0.004 * t * t), (0.3 * t * math.cos(a) + k.rng.uniform(-0.15, 0.15), 0.3 * t * math.sin(a) + k.rng.uniform(-0.15, 0.15), 1), k.rng.uniform(0.0096, 0.0124)))
    for loin, z, monte, n in ((0.0855, 0.0300, 0.35, 25), (0.0750, 0.0165, -0.15, 22)):
        for i in range(n):
            a = math.tau * (i + 0.5 * (n == 22)) / n + 0.05 * math.sin(5 * i)
            poses.append(((loin * math.cos(a), loin * math.sin(a), z + k.rng.uniform(-0.0012, 0.0012)), (math.cos(a), math.sin(a), monte), k.rng.uniform(0.0100, 0.0120)))
    galets(k, poses, "tint_stoneware")
    k.disc(0.2150, 0.2150, 0.0004, (0, 0, 0.140), "lib_water", r=0, n=34, color="#cdebef")
    f = Feuillage(k)
    rubans(k, f, 0.052, 0.038, 0.036, 8, 0.115, large=0.0085, ecart=0.012)
    larges(k, f, -0.055, 0.042, 0.038, 6, 0.040)
    f.poser(mat=EAU)
    poisson(k, ROUGE, (-0.006, -0.022, 0.092), cap=24, pique=-5, courbe=0.22, taille=1.12, n=12)


# --------------------------------------------------------------------------- cage du lapin

class Cage(NamedTuple):
    """Demi-cotes, section du bois, dessous, haut du bac, haut du cadre, cloison du nid (fermé, à gauche)."""
    x: float = 0.51
    y: float = 0.26
    c: float = 0.030
    bas: float = 0.10
    bac: float = 0.22
    haut: float = 0.62
    cloison: float = -0.165

    @property
    def xs(self) -> tuple[float, float]:
        return -self.x + self.c / 2, self.x - self.c / 2

    @property
    def ys(self) -> tuple[float, float]:
        return -self.y + self.c / 2, self.y - self.c / 2

    @property
    def baie(self) -> tuple[float, float]:
        """Dessous et dessus des grillages."""
        return self.bac + 0.010, self.haut - self.c


def grillage_cote(k, x, y0, y1, z0, z1, pas=0.024):
    """Même grillage, tendu sur un côté (plan yz)."""
    debut = len(k.parts)
    grillage_droit(k, y0, y1, z0, z1, 0, pas)
    k.group(debut, (x, 0, 0), (0, 0, 90))


def bati_cage(k, g: Cage):
    """Montants, lisses, bac de planches."""
    w, d, c, bas, bac, haut, xs, ys = 2 * g.x, 2 * g.y, g.c, g.bas, g.bac, g.haut, g.xs, g.ys
    for xx in xs:
        for yy in ys:
            k.box((c, c, haut - c), (xx, yy, 0), "tint_oak", r=0.002, seg=1, grain=2)
    for yy in ys:                                            # lisses et bac de planches
        for z in (bas, haut - c):
            k.box((w - (2 * c if z < haut - c else 0), c, c), (0, yy, z), "tint_oak", r=0.002, seg=1, grain=0)
        k.box((w - 2 * c, 0.012, bac - bas - c + 0.010), (0, yy, bas + c), "tint_oak", r=0.001, seg=1, grain=0)
    for xx in xs:
        for z in (bas, haut - c):
            k.box((c, d - 2 * c, c), (xx, 0, z), "tint_oak", r=0.002, seg=1, grain=1)
        k.box((0.012, d - 2 * c, bac - bas - c + 0.010), (xx, 0, bas + c), "tint_oak", r=0.001, seg=1, grain=1)
    k.box((w - c, d - c, 0.012), (0, 0, bas + 0.004), "tint_oak", r=0, grain=0)


def nid_cage(k, g: Cage):
    """Nid fermé : lames de façade et de côté, dos, cloison percée d'une arche, toit."""
    d, c, haut, cloison, xs, ys, (z0, z1) = 2 * g.y, g.c, g.haut, g.cloison, g.xs, g.ys, g.baie
    k.box((c, c, z1 - z0), (cloison, ys[0], z0), "tint_oak", r=0.002, seg=1, grain=2)
    # nid : lames de façade, dos, côté, cloison percée d'une arche
    lames = 4
    for i in range(lames):
        pas = (z1 - z0) / lames
        k.box((cloison - c / 2 - xs[0] - c / 2 - 0.001, 0.012, pas - 0.003), ((cloison + xs[0]) / 2, ys[0] - 0.004, z0 + i * pas + 0.0015), "tint_oak", r=0.002, seg=1, grain=0)
        k.box((0.012, d - 2 * c - 0.001, pas - 0.003), (xs[0] - 0.004, 0, z0 + i * pas + 0.0015), "tint_oak", r=0.002, seg=1, grain=1)
    k.box((cloison - xs[0] + 0.012, 0.010, z1 - z0), ((cloison + xs[0]) / 2, ys[1], z0), "tint_oak", r=0, grain=0)
    arche = [(0.075 * math.cos(a), 0.145 + 0.075 * math.sin(a)) for a in (math.pi * i / 10 for i in range(11))] + [(-0.075, 0.012), (0.075, 0.012)]
    k.holes([(-d / 2 + c, 0), (d / 2 - c, 0), (d / 2 - c, z1 - z0), (-d / 2 + c, z1 - z0)], [[(u - 0.045, v) for u, v in arche]], 0.012, (cloison - 0.006, 0, z0), "tint_oak", rot=(90, 0, 90))
    k.box((cloison - xs[0] + 0.004 + c, d - 0.004, 0.014), ((cloison + xs[0]) / 2 - c / 4, 0, haut), "tint_oak", r=0.002, seg=1, grain=0)


def grillages_cage(k, g: Cage):
    """Façade, dos, côté droit, et dessus en cadre ouvrant avec son loquet."""
    x, y, d, c, haut, cloison, xs, ys, (z0, z1) = g.x, g.y, 2 * g.y, g.c, g.haut, g.cloison, g.xs, g.ys, g.baie
    a, b = cloison + c / 2, xs[1] - c / 2
    grillage_droit(k, a, b, z0, z1, ys[0], 0.026)
    grillage_droit(k, a, b, z0, z1, ys[1], 0.044)
    grillage_cote(k, xs[1], ys[0] + c / 2, ys[1] - c / 2, z0, z1, 0.030)
    e = 0.022
    for yy in (-y + e / 2 + 0.001, y - e / 2 - 0.001):
        k.box((x - a + 0.012, e, 0.016), ((a + x) / 2 - 0.006, yy, haut + 0.001), "tint_oak", r=0.002, seg=1, grain=0)
    for xx in (a - 0.001, x - e / 2 - 0.001):
        k.box((e, d - 2 * e - 0.002, 0.016), (xx, 0, haut + 0.001), "tint_oak", r=0.002, seg=1, grain=1)
    debut = len(k.parts)
    grillage_droit(k, a, x - e, -y + e, y - e, 0, 0.040)
    k.group(debut, (0, 0, haut + 0.007), (-90, 0, 0))
    k.box((0.050, 0.004, 0.018), ((a + x) / 2, -y - 0.0018, haut - 0.006), "lib_zinc", r=0.001, seg=1)       # loquet
    k.cyl(0.0050, 0.0050, 0.010, ((a + x) / 2, -y - 0.003, haut + 0.003), "lib_zinc", seg=8, bevel=0.001, rot=(90, 0, 0))


def garniture_cage(k, g: Cage, sol):
    """Litière de foin, gamelle et ses carottes, biberon accroché dehors."""
    x, y, c, cloison, xs, ys = g.x, g.y, g.c, g.cloison, g.xs, g.ys
    k.sheet([[(cloison + 0.007 + (xs[1] - cloison - 0.0135) * i / 8, (ys[1] - 0.0065) * (j / 2 - 1), sol + 0.055 + 0.012 * math.sin(1.9 * i + 1.3 * j) * math.sin(0.8 * i - 2 * j)) for i in range(9)] for j in range(5)],
            EAU, color="#c9ae70", soft=True)
    foin(k, (cloison + x) / 2, 0, sol + 0.052, 0.300, 0.205, 58, 0.020, color="#dcc583", long=0.12, r=0.0014)
    k.lathe([(0, 0), (0.050, 0), (0.055, 0.005), (0.057, 0.030), (0.054, 0.034), (0.050, 0.030), (0.046, 0.016), (0, 0.014)], (0.395, -0.150, sol + 0.055), "lib_ceramic", 18, color="#b9c4bd")
    k.disc(0.094, 0.094, 0.004, (0.395, -0.150, sol + 0.055 + 0.019), EAU, r=0, n=12, color="#8f7a4c")
    for i, (u, v, q) in enumerate(((0.375, -0.158, 24), (0.410, -0.140, 160))):                              # carottes
        t = math.radians(q)
        k.taper([(u - 0.035 * math.cos(t), v - 0.035 * math.sin(t), sol + 0.090), (u + 0.035 * math.cos(t), v + 0.035 * math.sin(t), sol + 0.096 + 0.006 * i)], 0.003, 0.0095, EAU, step=0.018, seg=7, color="#e07a2c")
    f = Feuillage(k)
    for u, v, q in ((0.375, -0.158, 24), (0.410, -0.140, 160)):
        t = math.radians(q)
        for i in range(5):
            f.losange((u + 0.036 * math.cos(t), v + 0.036 * math.sin(t), sol + 0.097), q - 40 + 20 * i, 25 + 12 * (i % 2), 0.045, 0.010, "#4f8a3c", "#8fbf5b")
    f.poser(mat=EAU)
    r = xs[1] - c / 2 - 0.045                                # biberon accroché au grillage, dehors
    k.lathe([(0, 0), (0.020, 0), (0.0225, 0.004), (0.0225, 0.105), (0.018, 0.118), (0, 0.120)], (r - 0.06, -y - 0.024, 0.415), "lib_glass", 14)
    k.lathe([(0, 0), (0.0165, 0), (0.0195, 0.004), (0.0195, 0.022), (0, 0.023)], (r - 0.06, -y - 0.024, 0.392), EAU, 14, color="#4f8f7c")
    k.tube([(r - 0.06, -y - 0.024, 0.395), (r - 0.06, -y - 0.020, 0.372), (r - 0.06, -y + 0.020, 0.345)], 0.0042, "lib_zinc", seg=7, smooth=0.012)
    k.tube([(r - 0.0835, -y - 0.024, 0.455), (r - 0.0835, -y + 0.010, 0.455)], 0.0014, "lib_zinc", seg=4)
    k.tube([(r - 0.0365, -y - 0.024, 0.455), (r - 0.0365, -y + 0.010, 0.455)], 0.0014, "lib_zinc", seg=4)


@piece("cage_lapin", "Cage et son lapin", "leisure", "decor", variants=BOIS, budget=6000, styles=["scandinave", "classique", "jardin"],
       tags=["animal", "lapin", "cage", "clapier", "foin", "rongeur", "compagnie", "chambre", "salon", "garage", "buanderie"])
def cage_lapin(k):
    g = Cage()
    sol = g.bas + 0.016
    bati_cage(k, g)
    nid_cage(k, g)
    grillages_cage(k, g)
    garniture_cage(k, g, sol)
    debut = len(k.parts)
    o = lapin(k, 1050)
    k.group(debut, (0.105, 0.010, sol + 0.052), (0, 0, -32))
    ombrer(k, o)
    k.fit(2 * g.x, 2 * g.y + 0.03, g.haut + 0.018)
