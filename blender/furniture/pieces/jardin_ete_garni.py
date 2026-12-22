"""L'été au jardin, suite : ce qui se garnit. Four à pizza et ses bûches, séchoir parapluie et son linge, gradin de plantes.

Ombre, table et assises : jardin_ete.py. Piscines, spa et douche : jardin_ete_eau.py.
"""
import math

import bmesh
from mathutils import Vector

from kit import Kit, bm_prism, linear, piece, smooth_path
from pieces.buanderie import chaussette, pince
from pieces.exterieur import TOILES, nappe, nuance
from pieces.exterieur_decor import charbon, langue
from pieces.jardin_abris import Facettes, lame, tas_de_bois
from pieces.jardin_cabanes import pot_terre
from pieces.jardin_ete import ZINC, chant
from pieces.plantations import BACS, composee, marguerite
from pieces.plantes import OR
from pieces.rangements import buche
from pieces.salon import semis
from pieces.vegetation import AMANDE, DELTA, HAUT, LOSANGE, TRILOBEE, Houppe, epi, hasard
from pieces.vegetation import nuance as verdure

ENDUITS = [("chaux", "Blanc de chaux", "#ece6da"), ("terre", "Terre cuite", "#c98a66"), ("sable", "Sable", "#d6bf98"), ("gris", "Gris pierre", "#a9a59d")]


# --------------------------------------------------------------------------- four à pizza

def arche(demi: float, jambe: float, fleche: float, e: float, n: int) -> list:
    """Contour (x, z) d'une ouverture cintrée, écarté de `e` vers l'extérieur, du pied droit au pied gauche : n pas sur le cintre."""
    a, b = demi + e, fleche + e
    return [(a, 0.0), (a, jambe / 2), *((a * math.cos(math.pi * i / n), jambe + b * math.sin(math.pi * i / n)) for i in range(n + 1)), (-a, jambe / 2), (-a, 0.0)]


def voute(rayon: float, haut: float, yc: float, z0: float, trou: tuple, rangs: int, pans: int, dehors: bool) -> bmesh.types.BMesh:
    """Coupole posée en z0, percée devant ; trou = (demi-largeur, hauteur du départ de l'arc, flèche) : son bord suit exactement cet arc."""
    bm, grille, ote = bmesh.new(), [], set()
    a, pied, b = trou

    def rho(z: float) -> float:
        return rayon * math.cos(math.asin(min(1, max(0, (z - z0) / haut)))) ** 0.82
    for j in range(rangs):
        z = z0 + haut * math.sin(math.pi / 2 * j / rangs)
        grille.append([bm.verts.new((rho(z) * math.sin(g), yc - rho(z) * math.cos(g), z)) for g in (math.tau * i / pans for i in range(pans))])
    pole = bm.verts.new((0, yc, z0 + haut))
    for j in range(rangs):
        for i in range(pans):
            n = (i + 1) % pans
            coins = [grille[j][i], grille[j][n], *((grille[j + 1][n], grille[j + 1][i]) if j + 1 < rangs else (pole,))]
            c = sum((v.co for v in coins), Vector()) / len(coins)
            if c.y < yc and (c.x / a) ** 2 + (max(0, c.z - pied) / b) ** 2 < 1:
                ote.update(coins)
                continue
            bm.faces.new(coins if dehors else coins[::-1])
    for v in [v for v in ote if v.link_faces]:                # bord du trou ramené sur l'arc
        x, z = math.copysign(a, v.co.x), v.co.z
        if z > pied:
            g = math.atan2((z - pied) / b, v.co.x / a)
            x, z = a * math.cos(g), pied + b * math.sin(g)
        v.co = (x, yc - math.sqrt(max(0, rho(z) ** 2 - x * x)), z)
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    return bm


@piece("four_pizza", "Four à pizza maçonné", "outdoor", "outdoor_decor", variants=ENDUITS, styles=["mediterraneen", "jardin", "classique"],
       tags=["jardin", "terrasse", "four", "pizza", "pain", "brique", "feu", "bûches", "cuisine d'été", "grillade", "maçonnerie"])
def four_pizza(k: Kit) -> None:
    m, brique, zs, rng = "tint_concrete", "lib_terracotta", 0.8, k.rng       # zs = dessous de la dalle
    z0, yc, R, H = zs + 0.075, 0.02, 0.43, 0.46                              # sol du four, centre et rayon de la voûte, sa hauteur
    demi, jambe, fleche, seuil = 0.19, 0.1, 0.16, z0 + 0.024                 # bouche : demi-largeur, pieds droits, flèche du cintre, son pied
    trou = (demi + 0.045, seuil + jambe, fleche + 0.045)                     # les voûtes s'arrêtent dans l'épaisseur de la gorge

    def terre_cuite() -> str:
        return nuance(k, rng.choice(("#ffffff", "#f1d9c8", "#e2b9a2", "#fff0e2")), 0.16)
    k.plate(0.98, 0.9, 0.035, (0, 0, 0), m, corner=0.012, r=0.004, n=2, color="#b9b2a6")                               # semelle
    u = [(-0.46, -0.4), (-0.32, -0.4), (-0.32, 0.29), (0.32, 0.29), (0.32, -0.4), (0.46, -0.4), (0.46, 0.42), (-0.46, 0.42)]
    k.add(bm_prism(u, zs - 0.034, 0.006, 1), m, (0, 0, 0.034), color="#efe9df")
    for s in (-1, 1):                                         # jambages de brique, une assise sur deux en boutisse
        for i in range(10):
            z, w = 0.036 + 0.0763 * i, 0.142
            if i % 2:
                k.box((w, 0.052, 0.068), (s * 0.39, -0.42, z), brique, r=0.004, seg=1, color=terre_cuite())
            else:
                for q in (-1, 1):
                    k.box((w / 2 - 0.004, 0.052, 0.068), (s * 0.39 + q * (w / 4 + 0.002), -0.42, z), brique, r=0.004, seg=1, color=terre_cuite())
    tas_de_bois(k, -0.317, 0.317, 0.036, 0.66, -0.41, 0.24, 0.055, 0.085)
    k.plate(1.02, 0.98, 0.075, (0, -0.005, zs), m, corner=0.03, r=0.012, n=3, color="#d8d1c5")

    k.rumple(k.add(voute(R, H, yc, z0, trou, 9, 36, True), m, soft=True), 0.01, 0.16)                                  # voûte enduite, puis sa brique noircie dedans
    k.paint(k.add(voute(R - 0.07, H - 0.08, yc, z0, trou, 6, 20, False), brique, soft=True), lambda x, y, z: [v * max(0.12, 1 - 2.6 * max(0, z - z0 - 0.08)) for v in linear("#9a6a52")])
    k.lathe([(0.39, 0), (0.39, 0.027), (0, 0.027)], (0, yc, z0), brique, 20, color="#b99683")                          # sole ronde, prolongée jusqu'au seuil
    k.box((0.386, 0.12, 0.026), (0, -0.32, z0), brique, r=0, color="#b99683")
    gorge = arche(demi, jambe, fleche, 0.005, 12) + arche(demi, jambe, fleche, 0.078, 12)[::-1]                        # tunnel enduit : il affleure entre les briques de l'arc et fait leurs joints
    k.add(bm_prism(gorge[::-1], 0.379, 0.003, 1), m, (0, -0.09, seuil), (90, 0, 0), color="#d9d1c4")
    suie = k.loft([[(x, y, seuil + z) for x, z in arche(demi, jambe, fleche, 0.003, 12)] for y in (-0.377, -0.23, -0.088)], brique, caps=(False, False), closed=False)
    k.paint(suie, lambda x, y, z: [v * (1 - 0.85 * (y + 0.377) / 0.289) for v in linear("#c98f74")])
    dedans, dehors = arche(demi, jambe, fleche, 0.0, 11), arche(demi, jambe, fleche, 0.088, 11)
    for i in range(len(dedans) - 1):                          # arc de briques et sa clef
        p, q, r, s = (Vector(v) for v in (dedans[i], dehors[i], dehors[i + 1], dedans[i + 1]))
        jeu = (s - p).normalized() * 0.0035
        clef = 0.012 if i == (len(dedans) - 1) // 2 else 0.0
        q, r = q + (q - p).normalized() * clef, r + (r - s).normalized() * clef
        k.add(bm_prism([tuple(v) for v in (p + jeu, q + jeu, r - jeu, s - jeu)], 0.105 + clef, 0.004, 1), brique, (0, -0.375, seuil + 0.002), (90, 0, 0), terre_cuite())
    for i in range(5):                                        # seuil de briques à plat
        k.box((0.109, 0.112, 0.03), (0.113 * (i - 2), -0.43, z0 - 0.003), brique, r=0.004, seg=1, color=terre_cuite())

    y = -0.27                                                 # cheminée : souche enduite, mitron de terre cuite
    k.lathe([(0.14, z0 + 0.305), (0.125, z0 + 0.36), (0.098, z0 + 0.46), (0.09, z0 + 0.6), (0.09, z0 + 0.655), (0.102, z0 + 0.66), (0.102, z0 + 0.69), (0.06, z0 + 0.694)], (0, y, 0), m, 22)
    k.lathe([(0.074, 0), (0.082, 0.006), (0.082, 0.024), (0.07, 0.034), (0.062, 0.15), (0.074, 0.158), (0.074, 0.178), (0.056, 0.18), (0.052, 0.02)], (0, y, z0 + 0.692), brique, 18, color="#f0d6c4")
    for a in (90, 210, 330):
        c, s = 0.062 * math.cos(math.radians(a)), 0.062 * math.sin(math.radians(a))
        k.cyl(0.008, 0.008, 0.05, (c, y + s, z0 + 0.868), brique, seg=6, bevel=0, color="#f0d6c4")
    k.lathe([(0, 0), (0.098, 0), (0.1, 0.006), (0.06, 0.028), (0, 0.04)], (0, y, z0 + 0.915), brique, 18, color="#f0d6c4")

    z = z0 + 0.027                                            # feu : braises, quartiers de bûche, flammes
    for i in range(15):
        a, r = OR * i, 0.036 * math.sqrt(i + 0.5)
        chaud = i % 3 < 2
        charbon(k, -0.02 + 1.25 * r * math.cos(a), 0.03 + 0.75 * r * math.sin(a), z + 0.03, rng.uniform(0.017, 0.027), "lib_flame" if chaud else "lib_paper", "#d0481a" if chaud else "#2d2825")
    for a, b, r in (((-0.18, -0.03, z + 0.045), (0.12, 0.06, z + 0.06), 0.034), ((-0.11, 0.12, z + 0.05), (0.13, -0.03, z + 0.1), 0.031)):
        buche(k, a, b, r, fendue=1)
    for x, yy, h, r, phase in ((-0.03, 0.03, 0.24, 0.026, 0.4), (0.04, 0.0, 0.2, 0.023, 2.1), (-0.1, 0.02, 0.17, 0.022, 3.7)):
        langue(k, x, yy, z + 0.02, h, r, phase, penche=0.15, jaune=0.45)
    k.light((0, -0.95, z0 + 0.1), "#ff9d57", 1.5, 2.8)        # devant la bouche : dedans, elle brûlerait les flammes et passerait à travers la dalle

    debut = len(k.parts)                                      # pelle à enfourner, appuyée contre la dalle
    k.add(bm_prism([(-0.014, 0), (0.014, 0), (0.014, 0.95), (0.05, 0.985), (0.12, 1.0), (0.14, 1.02), (0.14, 1.25), (0.128, 1.28), (0.1, 1.29), (-0.1, 1.29), (-0.128, 1.28), (-0.14, 1.25), (-0.14, 1.02), (-0.12, 1.0), (-0.05, 0.985), (-0.014, 0.95)], 0.013, 0.004, 1), "lib_paper", color="#cfa877")
    k.group(debut, (0, 0, 0), (90, 0, 90))
    k.group(debut, (0.665, 0.06, 0), (0, -9.2, 0))


# --------------------------------------------------------------------------- linge au vent

def bandes(o: object, nx: int, tons: list) -> None:
    """Colore un linge (voir k.sheet) rangée par rangée de mailles, dessus et dessous ; None = on n'y touche pas."""
    couche = o.data.attributes["tone"].data
    for j, ton in enumerate(tons):
        for p in o.data.polygons[2 * nx * j:2 * nx * (j + 1)] if ton else ():
            for li in p.loop_indices:
                couche[li].color = (*linear(ton), 1)


def linge(k: Kit, w: float, chute: float, at: tuple, mat: str, color: str | None = None, cap: float = 0.0, souffle: float = 0.06, nx: int = 7, pinces: int = 2, lis: tuple = ()) -> None:
    """Linge à cheval sur un fil (le long de X avant `cap`), poussé par le vent vers +Y avant `cap` ; at = milieu du fil.
    lis = rayures du pan de devant : (bas, haut, couleur), comptés depuis l'ourlet."""
    debut, phase, onde = len(k.parts), k.rng.uniform(0, 6), k.rng.uniform(1.3, 1.9) * math.tau / w
    devant = sorted({0.0, *(q * chute for q in (0.22, 0.46, 0.7, 0.89)), *(z for rayure in lis for z in rayure[:2])})
    lignes = [(-0.004, z - chute, 1) for z in devant] + [(-0.0035, 0.002, 1), (0, 0.005, 0), (0.0035, 0.002, -1)] + [(0.004, -0.93 * chute * q, -1) for q in (0.12, 0.4, 0.7, 1)]
    points = []
    for y, z, face in lignes:                                 # les deux pans ondulent ensemble et s'écartent vers le bas : ils ne se croisent pas
        f = min(1, max(0, -z / chute))
        points.append([(x * (1 - 0.04 * f), y - 0.014 * face * f + souffle * f ** 1.6 + (0.02 * f + 0.004) * math.sin(onde * x + phase + 0.16 * face), z - 0.006 * f * math.cos(onde * x + phase))
                       for x in (w * (i / nx - 0.5) for i in range(nx + 1))])
    o = k.sheet(points, mat, thick=0.003, soft=True, color=color)
    o.data.set_sharp_from_angle(angle=math.radians(66))
    bandes(o, nx, [next((ton for bas, haut, ton in lis if bas < (a + b) / 2 < haut), None) for a, b in zip(devant, devant[1:])])
    for i in range(pinces):
        pince(k, (w * (0.46 * (2 * i / max(1, pinces - 1) - 1)), 0, -0.024), (k.rng.uniform(-6, 6), 0, k.rng.uniform(-14, 14)), "#d9b27a")
    k.group(debut, at, (0, 0, cap))


def mariniere(k: Kit, at: tuple, cap: float) -> None:
    """T-shirt rayé pendu par les épaules, manches ouvertes, gonflé vers +Y avant `cap` ; at = milieu du fil."""
    debut, demi, bas, clair, fonce, rangs = len(k.parts), 0.235, 0.61, "#f2ecdf", "#3f5876", 14

    def vent(x: float, z: float) -> float:
        return 0.12 * z * z + 0.016 * min(1, -3 * z) * math.sin(11 * x + 1.2)

    def epaule(x: float) -> float:                            # bord du haut : encolure ronde, puis l'épaule qui descend
        q = abs(x)
        return -0.068 * math.sqrt(1 - (q / 0.092) ** 2) if q < 0.09 else -0.052 * (q - 0.09) / (demi - 0.09)
    corps = []
    for j in range(rangs + 1):
        rang = [(x, epaule(x) * (1 - j / rangs) - bas * j / rangs) for x in (demi * (i / 4 - 1) for i in range(9))]
        corps.append([(x, vent(x, z), z) for x, z in rang])
    bandes(nappe(k, corps, "lib_cotton", 0.005), 8, [clair] * 3 + [fonce, clair] * 5 + [clair])
    for s in (-1, 1):
        manche = []
        for j in range(5):                                    # de l'emmanchure au poignet
            rang = []
            for i in range(3):
                x0, z0, x1, z1 = demi - 0.004, -0.052 - 0.155 * i / 2, 0.395 - 0.045 * i / 2, -0.165 - 0.115 * i / 2
                x, z = x0 + (x1 - x0) * j / 4, z0 + (z1 - z0) * j / 4
                rang.append((s * x, vent(s * demi, z) + 0.012 * math.sin(math.pi * i / 2) * j / 4, z))
            manche.append(rang)
        bandes(nappe(k, manche, "lib_cotton", 0.006), 2, [clair, fonce, clair, fonce])
        pince(k, (s * 0.115, 0, -0.034), (4, 0, 8 * s), "#d9b27a")
    k.group(debut, at, (0, 0, cap))


@piece("etendoir_jardin", "Séchoir parapluie et son linge", "outdoor", "outdoor_decor", variants=TOILES, styles=["jardin", "retro", "bord-de-mer"],
       tags=["jardin", "séchoir", "étendoir", "parapluie", "linge", "corde à linge", "draps", "lessive", "pinces à linge", "buanderie"])
def etendoir_jardin(k: Kit) -> None:
    m, t, gris, vert, bout, z1 = "lib_lacquer", "tint_linen", "#c9cfd1", "#5f8a7a", 1.17, 1.72

    def bras(q: float) -> float:                              # hauteur du bras à la distance q du mât
        return 1.42 + (z1 - 1.42) * q / bout
    k.lathe([(0.075, 0), (0.075, 0.012), (0.05, 0.03), (0.032, 0.034), (0.032, 0.09), (0.028, 0.094)], (0, 0, 0), "lib_plastic", 16, color="#7f878a")      # fourreau scellé au sol
    k.tube([(0, 0, 0.02), (0, 0, 1.0)], 0.0255, m, seg=12, color=gris)
    k.tube([(0, 0, 0.98), (0, 0, 1.78)], 0.0205, m, seg=12, color=gris)
    for z, r, h in ((0.97, 0.036, 0.075), (1.385, 0.036, 0.075), (1.77, 0.026, 0.03)):
        k.lathe([(0.02, 0), (r, 0.004), (r, h - 0.006), (r - 0.008, h), (0, h + 0.002)], (0, 0, z), "lib_plastic", 12, color=vert)
    fils, distances = [], (0.42, 0.62, 0.81, 0.99, 1.15)
    for i in range(4):
        a, b = math.radians(45 + 90 * i), math.radians(135 + 90 * i)
        c, s = math.cos(a), math.sin(a)
        k.tube([(0.03 * c, 0.03 * s, bras(0.03)), (bout * c, bout * s, z1)], 0.0105, m, seg=7, color=gris)
        k.tube([(0.03 * c, 0.03 * s, 1.01), (0.6 * c, 0.6 * s, bras(0.6) - 0.009)], 0.0075, m, seg=6, color=gris)
        k.sphere(0.0135, (bout * c, bout * s, z1 - 0.013), "lib_plastic", sub=1, color=vert)
        for q in distances:
            p, r = Vector((q * c, q * s, bras(q) + 0.012)), Vector((q * math.cos(b), q * math.sin(b), bras(q) + 0.012))
            fils.append([p.lerp(r, j / 4) - HAUT * 0.05 * q * (j / 4) * (1 - j / 4) for j in range(5)])
    k.strands(fils, 0.0021, "lib_plastic", 3, color="#e6efe6")

    f, z = distances[-1] * math.cos(math.radians(45)), bras(distances[-1]) + 0.002          # f = distance d'un fil du tour au mât ; le vent souffle vers +Y
    linge(k, 1.02, 0.86, (-0.2, -f, z), t, None, 0, 0.1, 10, 3)
    linge(k, 0.36, 0.46, (0.56, -f, z), "lib_cotton", "#f6f1e4", 0, 0.07, 5, lis=((0.05, 0.068, "#c4573f"), (0.085, 0.092, "#c4573f"), (0.3, 0.318, "#c4573f")))
    mariniere(k, (f, -0.435, z), 90)
    for y, ton in ((0.02, "#5d7486"), (0.17, "#5d7486"), (0.36, "#d9b56a"), (0.5, "#d9b56a")):
        debut = len(k.parts)
        chaussette(k, 0, 0, 0, ton, "#efe8da", 1)
        k.group(debut, (f, y, z), (0, 0, 90))
    linge(k, 0.52, 0.7, (0.42, f, z), t, "#e3dccf", 180, -0.09, 6)
    linge(k, 0.52, 0.7, (-0.2, f, z), t, None, 180, -0.1, 6)
    linge(k, 0.52, 0.66, (-f, 0.2, z), "lib_terry", "#f3e8d4", -90, 0.03, 6, lis=((0.06, 0.082, "#c9795a"), (0.1, 0.11, "#c9795a")))
    linge(k, 0.36, 0.46, (-f, -0.42, z), "lib_terry", "#9fb39a", -90, 0.03, 5, lis=((0.05, 0.068, "#eee8d8"),))
    linge(k, 0.66, 0.5, (0.02, distances[2] * math.cos(math.radians(45)), bras(distances[2]) + 0.004), "lib_cotton", "#fbf7ee", 180, -0.06, 6)


# --------------------------------------------------------------------------- gradin de plantes

@piece("desserte_plantes", "Gradin à plantes garni", "outdoor", "outdoor_decor", variants=BACS, styles=["jardin", "scandinave", "mediterraneen", "japandi"],
       tags=["jardin", "terrasse", "balcon", "étagère", "gradin", "plantes", "pot", "fleurs", "terre cuite", "aromates", "bois"])
def desserte_plantes(k: Kit) -> None:
    m, w, rng, k.net = "tint_oak", 0.9, k.rng, True
    etages = ((0.2, -0.235), (0.47, 0.0), (0.74, 0.225))      # hauteur et milieu de chaque tablette
    for s in (-1, 1):
        x = s * 0.4
        chant(k, [(-0.385, 0), (-0.335, 0), (0.17, 0.722), (0.12, 0.722)], 0.022, x, m, cap=55)
        lame(k, (x, 0.32, 0), (x, 0.32, 0.722), 0.045, 0.022, m, up=(1, 0, 0), bas=0.85)
        for z, y in etages:
            lame(k, (x - s * 0.0225, y - 0.115, z - 0.038), (x - s * 0.0225, 0.34, z - 0.038), 0.04, 0.022, m, up=(1, 0, 0))
    for z, y in etages:
        for i in range(3):
            lame(k, (-w / 2, y + 0.078 * (i - 1), z - 0.009), (w / 2, y + 0.078 * (i - 1), z - 0.009), 0.073, 0.018, m, up=(0, 0, 1), coin=0.003)
    lame(k, (-0.37, 0.333, 0.36), (0.37, 0.333, 0.36), 0.045, 0.018, m)
    semis(k, [(Vector((s * 0.3785, y + 0.078 * (i - 1), z)), HAUT) for s in (-1, 1) for z, y in etages for i in range(3)], 0.0048, 0.0009, ZINC, 6)

    terreau, h, x_, f, tiges = Facettes(k), Houppe(k), Houppe(k), Houppe(k), []

    def pot(i: int, x: float, r: float, haut: float, dy: float = 0.0, zinc: bool = False) -> Vector:
        """Pot posé sur la tablette i. Rend le milieu de sa terre."""
        z, y = etages[i]
        if zinc:
            k.lathe([(0, 0), (0.8 * r, 0), (r, haut), (1.03 * r, haut + 0.003), (r, haut + 0.005), (0.94 * r, haut - 0.002), (0.88 * r, 0.8 * haut)], (x, y + dy, z), ZINC, 13)
            tour = [(x + 0.92 * r * math.cos(math.tau * j / 10), y + dy + 0.92 * r * math.sin(math.tau * j / 10), z + 0.86 * haut) for j in range(10)]
            terreau.face(tour, [p[:2] for p in tour], (0.9, 0.9, 0.9), (x, y))
        else:
            pot_terre(k, terreau, x, y + dy, z, r, haut, 12)
        return Vector((x, y + dy, z + 0.86 * haut))
    vert, tendre, gris, sombre = (verdure(k, 0.15, couleur=c) for c in ("#7fa850", "#9cc05c", "#a9b99f", "#5f8f4b"))

    p = pot(2, -0.3, 0.078, 0.13)                             # lierre : cascade devant l'étagère
    h.touffe(p + HAUT * 0.045, (0.085, 0.08, 0.055))
    h.coeur(0.8, 0.5, 1, 0.8, "#6f9a4b")
    h.feuiller(66, 0.052, 0.052, vert, TRILOBEE, rentre=0.2, bas=-0.3, ouvre=(0, 45), eclat=0.25)
    for i in range(9):
        a = math.radians(-165 + 150 * i / 8 + rng.uniform(-8, 8))
        c, s, bas = math.cos(a), math.sin(a), rng.uniform(0.14, 0.42)
        ligne = smooth_path([p + Vector((0.03 * c, 0.03 * s, 0.03)), p + Vector((0.092 * c, 0.092 * s, 0.032)), p + Vector((0.125 * c, 0.12 * s - 0.03, -0.06)), p + Vector((0.13 * c, 0.115 * s - 0.045, -bas))], 0.034)
        tiges.append([*ligne[::3], ligne[-1]])
        for q in ligne[2:]:
            n0 = Vector((0.6 * c + rng.uniform(-0.4, 0.4), -0.9, 0.35)).normalized()
            h.ecaille(q + n0 * 0.006 + hasard(rng) * 0.012, n0, 0.042, 0.042, vert(n0), LOSANGE, ouvre=(0, 40), vent=0.8, eclat=0.2)
    p = pot(2, -0.01, 0.085, 0.15)                            # lavande
    x_.gerbe(p, 42, 0.19, 0.0068, gris, base=0.05, couche=42, segs=2, chute=0.1)
    for i in range(14):
        a, q = OR * i, math.sqrt((i + 0.5) / 14)
        bout = p + Vector((0.12 * q * math.cos(a), 0.1 * q * math.sin(a), rng.uniform(0.25, 0.32) - 0.05 * q))
        pied = p + Vector((0.03 * q * math.cos(a), 0.03 * q * math.sin(a), 0))
        tiges.append([pied, bout])
        epi(x_, pied.lerp(bout, 0.76), bout, 0.0125, verdure(k, 0.13, 0.05, couleur="#8f79c4"), 5)
    p = pot(2, 0.29, 0.08, 0.135)                             # basilic en boule
    basilic = Houppe(k, p)
    basilic.touffe(p + HAUT * 0.095, (0.1, 0.1, 0.09))
    basilic.coeur(0.8, 0.55, 1, 0.7, "#86b54c")
    basilic.feuiller(86, 0.054, 0.038, tendre, AMANDE, rentre=0.2, bas=-0.55, ouvre=(0, 50), eclat=0.25)
    basilic.poser("lib_leaves", 0.001)

    p = pot(1, -0.28, 0.092, 0.15)                            # géranium
    geranium = Houppe(k, p)
    for dx, dy, dz, r in ((-0.045, -0.02, 0.06, 0.075), (0.05, 0.0, 0.055, 0.075), (0.0, -0.01, 0.1, 0.07)):
        geranium.touffe(p + Vector((dx, dy, dz)), (r, r, 0.8 * r))
    geranium.coeur(0.8, 0.5, 1, 0.8, "#6a944a")
    geranium.feuiller(76, 0.064, 0.064, sombre, TRILOBEE, rentre=0.2, bas=-0.4, ouvre=(0, 40), pend=0.5, eclat=0.25)
    geranium.poser("lib_leaves", 0.001)
    for i in range(8):                                        # ses ombelles rouges
        a, q = OR * i + 0.5, math.sqrt((i + 0.5) / 8)
        c = p + Vector((0.11 * q * math.cos(a), 0.09 * q * math.sin(a) - 0.015, 0.2 - 0.05 * q))
        tiges.append([p + Vector((0.4 * (c.x - p.x), 0.4 * (c.y - p.y), 0.06)), c])
        for j in range(8):
            z = 1 - 1.25 * (j + 0.5) / 8
            n0 = Vector((math.sqrt(1 - z * z) * math.cos(OR * j), math.sqrt(1 - z * z) * math.sin(OR * j), z))
            f.corolle(c + n0 * 0.02, n0, 0.0165, 5, [rng.uniform(0.85, 1) * v for v in linear("#d8433a")], 0.8, 0.15, DELTA)
    p = pot(1, 0.03, 0.075, 0.1, zinc=True)                   # joubarbe en rosette
    for i in range(30):
        t, a = i / 29, OR * i
        d, monte = Vector((math.cos(a), math.sin(a), 0)), math.radians(8 + 68 * t)
        axe, dessus = d * math.cos(monte) + HAUT * math.sin(monte), HAUT * math.cos(monte) - d * math.sin(monte)
        h.feuille(p + HAUT * (0.006 + 0.02 * t), axe, dessus, 0.083 - 0.05 * t, 0.034 - 0.015 * t, tuple(v * (0.75 + 0.3 * t) for v in gris(HAUT)), (dessus + d * 0.3).normalized(), AMANDE, 0.35, 0.8)
    p = pot(1, 0.3, 0.085, 0.14)                              # graminée blonde
    x_.gerbe(p, 70, 0.3, 0.0063, verdure(k, 0.2, 0.08, couleur="#a3b95f"), base=0.035, couche=40, segs=3, chute=0.34, bout=linear("#d8cd92"))

    p = pot(0, -0.27, 0.105, 0.15, 0.01)                      # fougère
    for i in range(13):
        t, a = i / 12, OR * i
        d, l, haut = Vector((math.cos(a), math.sin(a) * 0.8, 0)), 0.25 - 0.1 * t, 0.09 + 0.13 * t
        axe = smooth_path([p + d * 0.012, p + d * 0.4 * l + HAUT * 0.85 * haut, p + d * 0.8 * l + HAUT * 0.95 * haut, p + d * 1.05 * l + HAUT * 0.55 * haut], 0.025)
        composee(h, axe, 7, 0.058, 0.021, tendre, LOSANGE, 0.12, 72, lambda q: 0.35 + 0.95 * math.sin(math.pi * min(1, 0.22 + 0.72 * q)) * (1 - 0.45 * q), 0.15)
        tiges.append([axe[0], *axe[3::4], axe[-1]])
    p = pot(0, 0.04, 0.088, 0.14)                             # marguerites
    x_.gerbe(p, 46, 0.13, 0.0095, vert, base=0.05, couche=50, segs=2, chute=0.2)
    for i in range(10):
        a, q = OR * i, math.sqrt((i + 0.5) / 10)
        bout = p + Vector((0.115 * q * math.cos(a), 0.1 * q * math.sin(a) - 0.01, rng.uniform(0.13, 0.19) - 0.03 * q))
        face = (HAUT + Vector((0.5 * q * math.cos(a), 0.5 * q * math.sin(a) - 0.55, 0))).normalized()
        marguerite(f, x_, tiges, p + Vector((0.02 * math.cos(a), 0.02 * math.sin(a), 0)), bout, face, rng.uniform(0.024, 0.029))
    p = pot(0, 0.31, 0.07, 0.09, zinc=True)                   # petit cactus
    o = k.loft([[(q * r * math.cos(b), q * r * math.sin(b), zz) for b, q in ((math.tau * j / 20, 1 if j % 2 else 0.84) for j in range(20))] for r, zz in ((0.03, -0.006), (0.044, 0.02), (0.047, 0.045), (0.04, 0.075), (0.022, 0.094), (0.004, 0.098))],
               "lib_foliage", p, caps=(False, True), soft=True)
    k.paint(o, lambda x, y, z: linear("#5c8a55") if math.hypot(x, y) > 0.9 * 0.047 else linear("#44703f"))
    f.corolle(p + HAUT * 0.098, HAUT, 0.021, 7, linear("#e88aa0"), 0.7, 0.55)
    h.poser("lib_leaves", 0.001)
    x_.poser("lib_foliage", 0.001)
    f.poser("lib_petal", 0.001)
    k.strands(tiges, 0.0014, "lib_foliage", 3, color="#8a9d5c")
    k.paint(terreau.poser("lib_foliage"), lambda *_: linear("#3a2c22"))
