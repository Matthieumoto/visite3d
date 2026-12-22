"""Salle de bains, autres allures : douches et baignoires (suite de bains2.py).

Douches : murs carrelés compris, au fond (+Y) et à droite (+X) ; la porte et l'entrée regardent vers -X / -Y. Tourner le meuble d'un
quart de tour l'installe dans n'importe quel angle. Baignoires : une seule peau, du dessous au fond de la cuve ; le rebord sert de plateau.
"""
import math

import bmesh

from kit import at_z, bm_holes, oval, piece, rounded_rect, uv_box
from pieces.bains import FACADES, colonne_douche, douchette, flacon
from pieces.bains2 import croisillon, savonnette, vidage
from pieces.luminaires import METAUX

PROFILES = [("chrome", "Chrome", "#e2e4e6"), ("laiton", "Laiton", "#c39a55"), ("noir", "Noir", "#2b2c2f")]
FERS = [("noir", "Noir", "#26272a"), ("blanc", "Blanc", "#eceae4"), ("bronze", "Bronze", "#5d4a39"), ("sauge", "Vert sauge", "#8d9a86")]
EMAUX = [("sauge", "Vert sauge", "#a3b39d"), ("blanc", "Blanc", "#f1ede3"), ("terracotta", "Terracotta", "#c07e5e"), ("bleu", "Bleu profond", "#46647c")]
COQUES = [("vert", "Vert anglais", "#33504a"), ("noir", "Noir", "#2b2d30"), ("bleu", "Bleu ardoise", "#5a7183"), ("blanc", "Blanc", "#f2f0ea")]


# --------------------------------------------------------------------------- éléments communs

def alleger(k, debut):
    """Fond les anneaux inutiles des parties droites (tubes, barres) des pièces créées depuis `debut` : même forme, moitié moins de triangles."""
    for o in k.parts[debut:]:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1.2), verts=bm.verts, edges=bm.edges)
        bm.to_mesh(o.data)
        bm.free()


def colonne(k, x, y, z, h, mat):
    """Colonne de douche à ciel de pluie (celle de bains.py, allégée)."""
    debut = len(k.parts)
    colonne_douche(k, x, y, z, h, mat, pluie=True)
    alleger(k, debut)


def mur(k, w, h, at, mat, droite=False, niches=(), ep=0.012):
    """Mur carrelé, carreaux comptés depuis le bas à gauche. at = milieu du bas de la face vue ; droite = contre +X, tourné vers -X ; niches = [(x, z, largeur, hauteur)]."""
    trous = [[(x - a / 2, z), (x + a / 2, z), (x + a / 2, z + b), (x - a / 2, z + b)] for x, z, a, b in niches]
    bm = bm_holes([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], trous, ep, 0)
    uv_box(bm, (w / 2, 0), 0)
    x, y, z = at
    return k.add(bm, mat, (x + ep, y, z) if droite else (x, y + ep, z), (90, 0, -90 if droite else 0), keep_uv=True)


def bac(k, contour, h, bord=0.03, fond=0.02, bonde=(0.0, 0.0), trou=0.045, mat="lib_ceramic", metal="lib_chrome"):
    """Receveur de forme libre et sa bonde : contour(e) = tracé rentré de e, cuvette en pente douce."""
    rangs = [(0.004, 0), (0, 0.003), (0, h - 0.006), (0.002, h - 0.0015), (0.007, h), (bord, h), (bord + 0.007, h - 0.004), (bord + 0.02, h - 0.7 * fond), (bord + 0.05, h - fond)]
    bx, by = bonde
    cercle = [(bx + trou * math.cos(a), by + trou * math.sin(a)) for a in (math.atan2(y - by, x - bx) for x, y in contour(rangs[-1][0]))]
    k.loft([at_z(contour(e), z) for e, z in rangs] + [at_z(cercle, h - fond - 0.006)], mat)
    vidage(k, bx, by, h - fond - 0.0045, metal, trou * 0.98)


def carre(w, d, x=0.0, y=0.0, c=0.012, m=5):
    """Contour rectangulaire (fonction de e) aux côtés subdivisés : la pente du receveur reste régulière."""
    def contour(e):
        coins = rounded_rect(w - 2 * e, d - 2 * e, c, 2)
        out = []
        for (x0, y0), (x1, y1) in zip(coins, coins[1:] + coins[:1]):
            n = m if math.hypot(x1 - x0, y1 - y0) > 0.2 else 1
            out += [(x + x0 + (x1 - x0) * i / n, y + y0 + (y1 - y0) * i / n) for i in range(n)]
        return out
    return contour


def verriere(k, w, z0, z1, cols, rangs, at, mat, rot=0.0, cadre=0.024, fer=0.013):
    """Panneau d'atelier face à -Y : cadre, petits bois et verre. at = milieu du bas ; cols × rangs carreaux."""
    debut, h = len(k.parts), z1 - z0
    for s in (-1, 1):
        k.box((cadre, 0.024, h), (s * (w - cadre) / 2, 0, 0), mat, r=0.0025, seg=1)
        k.box((w - 2 * cadre + 0.002, 0.022, cadre), (0, 0, (h - cadre) * (s + 1) / 2), mat, r=0.0025, seg=1)
    for i in range(1, cols):
        k.box((fer, 0.019, h - 2 * cadre), (-w / 2 + cadre / 2 + (w - cadre) * i / cols, 0, cadre), mat, r=0.002, seg=1)
    for i in range(1, rangs):
        k.box((w - 2 * cadre, 0.016, fer), (0, 0, cadre / 2 - fer / 2 + (h - cadre) * i / rangs), mat, r=0.002, seg=1)
    k.box((w - cadre, 0.005, h - cadre), (0, 0, cadre / 2), "lib_glass", r=0)
    k.group(debut, (at[0], at[1], z0), (0, 0, rot))


def barre_appui(k, p0, p1, mat, r=0.0085):
    """Barre de renfort d'une paroi, rosace au mur (p1, contre +Y)."""
    k.tube([p0, p1], r, mat, seg=10)
    k.cyl(0.02, 0.018, 0.01, (p1[0], p1[1], p1[2]), mat, seg=16, rot=(90, 0, 0), bevel=0.003)


# --------------------------------------------------------------------------- douches

def quart(w, r, n=12):
    """Tracé d'une douche d'angle arrondie, murs à +X et +Y."""
    c = r - w / 2

    def contour(e):
        a = w / 2 - e
        arc = [(c - (r - e) * math.cos(t), c - (r - e) * math.sin(t)) for t in (math.pi / 2 * i / n for i in range(n + 1))]
        return [(a - a * i / 2, a) for i in range(5)] + [(-a, a - (a - c) * i / 3) for i in (1, 2)] + arc + [(c + (a - c) * i / 3, -a) for i in (1, 2, 3)] + [(a, a * i / 2 - a) for i in (1, 2, 3)]
    return contour


@piece("douche_angle_90", "Douche d'angle arrondie", "bathroom", "shower", variants=PROFILES, styles=["contemporain", "classique"],
       tags=["salle de bain", "douche", "angle", "arrondie", "cabine", "portes coulissantes", "marbre", "receveur"], budget=7000)
def douche_angle_90(k):
    m, w, r, zb, zh, k.net = "tint_chrome", 0.9, 0.55, 0.055, 1.95, True
    bac(k, quart(w, r), zb, 0.036, 0.028, (-0.03, -0.03), metal=m)
    face = w / 2 - 0.012
    mur(k, w, 2.1 - zb, (0, face, zb), "lib_marble")
    mur(k, w - 0.012, 2.1 - zb, (face, -0.006, zb), "lib_marble", droite=True)
    a, c = w / 2 - 0.02, r - w / 2                          # parois : deux fixes droites, deux portes cintrées qui coulissent derrière
    ligne = [(-a, face - 0.001), (-a, c + 0.12)] + [(c - (r - 0.02) * math.cos(math.radians(t)), c - (r - 0.02) * math.sin(math.radians(t))) for t in range(0, 91, 9)] + [(c + 0.12, -a), (face - 0.001, -a)]
    for z, ht in ((zb, 0.02), (zh - 0.042, 0.042)):
        k.sweep([(x, y, z + ht / 2) for x, y in ligne], (0.032, ht), m, corner=0.003, n=1)
    z0, z1 = zb + 0.018, zh - 0.036
    k.box((0.006, face - c, z1 - z0), (-a - 0.004, (face + c) / 2, z0), "lib_glass", r=0)
    k.box((face - c, 0.006, z1 - z0), ((face + c) / 2, -a - 0.004, z0), "lib_glass", r=0)
    k.box((0.032, 0.024, z1 - z0), (-a, face - 0.012, z0), m, r=0.003, seg=1)
    k.box((0.024, 0.032, z1 - z0), (face - 0.012, -a, z0), m, r=0.003, seg=1)

    def arc(rr, t, z):
        return c - rr * math.cos(math.radians(t)), c - rr * math.sin(math.radians(t)), z
    for t0, t1, tp in ((-5, 44.4, 39.5), (95, 45.6, 50.5)):
        pas = [t0 + (t1 - t0) * i / 9 for i in range(10)]
        k.sheet([[arc(r - 0.028, t, z) for t in pas] for z in (z0 + 0.004, z1)], "lib_glass", thick=0.006, flip=t1 < t0)
        k.sweep([arc(r - 0.031, t1, z0 + 0.004), arc(r - 0.031, t1, z1)], (0.012, 0.012), m, up=(1, 1, 0), corner=0.003)      # joint aimanté
        k.tube([arc(r + 0.026, tp, 0.88), arc(r + 0.026, tp, 1.2)], 0.0085, m, seg=12)
        for z in (0.925, 1.155):
            k.tube([arc(r - 0.03, tp, z), arc(r + 0.026, tp, z)], 0.0055, m, seg=8)
        for t in (t0 * 0.7 + t1 * 0.3, t0 * 0.2 + t1 * 0.8):                                                                   # galets de roulement
            k.cyl(0.0135, 0.0135, 0.014, arc(r - 0.036, t, z1 - 0.03), m, seg=12, rot=(0, 90, t), bevel=0.002)
    colonne(k, 0.1, face, 1.05, 0.84, m)
    for z in (1.12, 1.4):                                    # tablettes d'angle et flacons
        k.prism([(face, face)] + [(face - 0.19 * math.sin(math.radians(t)), face - 0.19 * math.cos(math.radians(t))) for t in range(90, -1, -10)], 0.006, (0, 0, z), "lib_glass", r=0.0008)
        k.tube([(face - 0.192 * math.sin(math.radians(t)), face - 0.192 * math.cos(math.radians(t)), z + 0.022) for t in range(90, -1, -10)], 0.003, m, seg=6)
    flacon(k, (0.37, 0.385, 1.126), 0.19, 0.028, "#8fa08a")
    flacon(k, (0.395, 0.315, 1.126), 0.15, 0.024, "#e8dfce", teinte="#7a5c43")
    flacon(k, (0.385, 0.375, 1.406), 0.165, 0.027, "#c9a48c", teinte="#f3eee3")


def pluie_encastree(k, x, y, mat):
    """Robinetterie encastrée dans le mur y : ciel de pluie sur bras droit, platine à deux boutons, douchette sur son coude."""
    zp = 2.03
    k.cyl(0.032, 0.03, 0.008, (x, y, zp), mat, seg=20, rot=(90, 0, 0), bevel=0.002)
    k.tube([(x, y, zp), (x, y - 0.31, zp), (x, y - 0.352, zp - 0.012), (x, y - 0.36, zp - 0.05)], 0.0115, mat, seg=12, smooth=0.03)
    k.lathe([(0, 0), (0.146, 0), (0.15, 0.002), (0.15, 0.007), (0.144, 0.01), (0.034, 0.014), (0.022, 0.03), (0, 0.03)], (x, y - 0.36, zp - 0.078), mat, 40)
    k.lathe([(0, 0), (0.136, 0), (0.136, 0.0015), (0, 0.0015)], (x, y - 0.36, zp - 0.0785), "lib_ceramic", 32)
    k.plate(0.1, 0.25, 0.007, (x, y, 1.16), mat, corner=0.049, r=0.002, rot=(90, 0, 0), n=8)
    for z in (1.085, 1.235):
        k.lathe([(0, 0), (0.026, 0), (0.026, 0.004), (0.021, 0.006), (0.021, 0.036), (0.019, 0.038), (0, 0.038)], (x, y - 0.006, z), mat, 24, rot=(90, 0, 0))
        k.tube([(x, y - 0.034, z), (x + 0.036, y - 0.034, z + 0.004)], [0.0048, 0.0038], mat, seg=8)
    xd, zd = x + 0.26, 1.2
    k.cyl(0.024, 0.022, 0.008, (xd, y, zd), mat, seg=20, rot=(90, 0, 0), bevel=0.002)
    k.tube([(xd, y, zd), (xd, y - 0.046, zd)], 0.0115, mat, seg=12)
    k.cyl(0.0155, 0.0145, 0.036, (xd, y - 0.05, zd - 0.018), mat, seg=16, bevel=0.002)
    douchette(k, (xd, y - 0.05, zd - 0.03), mat)
    k.tube([(xd, y - 0.05, zd - 0.028), (xd - 0.004, y - 0.05, zd - 0.16), (xd - 0.06, y - 0.045, zd - 0.42), (xd - 0.16, y - 0.035, zd - 0.44), (xd - 0.22, y - 0.03, zd - 0.24), (x + 0.02, y - 0.022, 1.03)], 0.0058, mat, seg=7, smooth=0.03)


@piece("douche_walkin_120", "Douche ouverte en zelliges", "bathroom", "shower", variants=EMAUX, styles=["mediterraneen", "contemporain", "japandi"],
       tags=["salle de bain", "douche", "walk-in", "ouverte", "zellige", "carrelage", "niche", "laiton", "paroi fixe"], budget=7000)
def douche_walkin_120(k):
    m, w, h, zb, fond, dr, k.net = "lib_brass", 1.2, 2.15, 0.036, 0.35, 0.588, True
    bac(k, carre(w - 0.012, fond + 0.45, -0.006, (fond - 0.45) / 2), zb, 0.022, 0.014, (0.12, -0.02), metal=m)
    nx, nz, nl, nh = -0.26, 1.1, 0.5, 0.3                    # niche dans la cloison de fond
    mur(k, w, h, (0, fond, 0), "tint_zellige", niches=[(nx, nz, nl, nh)], ep=0.1)
    k.loft([[(x, y, z) for x, y in ((nx - nl / 2, nz), (nx + nl / 2, nz), (nx + nl / 2, nz + nh), (nx - nl / 2, nz + nh))] for z in (0.0985, 0.012)], "tint_zellige", (0, fond + 0.1, 0), caps=(False, True), rot=(90, 0, 0), grain=0)
    k.box((nl + 0.02, 0.004, nh + 0.02), (nx, fond + 0.0985, nz - 0.01), "tint_zellige", r=0)                                # dos de la niche
    mur(k, fond + 0.45, h, (dr, (fond - 0.45) / 2, 0), "tint_zellige", droite=True)
    for x, y, ax, ay in ((-w / 2 - 0.001, fond - 0.0005, 0.003, 0.004), (dr - 0.0005, -0.451, 0.004, 0.003)):                 # baguettes de finition
        k.box((ax, ay, h), (x, y, 0), m, r=0)
    k.box((nl + 0.012, 0.082, 0.01), (nx, fond + 0.036, nz), "lib_ceramic", r=0.003)
    for x, ht, r, c, b in ((-0.42, 0.2, 0.03, "#e9e2d3", "#3a3835"), (-0.34, 0.165, 0.027, "#8d6e52", "#3a3835"), (-0.13, 0.13, 0.026, "#7e8d78", "#efece4")):
        flacon(k, (x, fond + 0.04, nz + 0.0098), ht, r, c, teinte=b)
    savonnette(k, (-0.235, fond + 0.036, nz + 0.0098), 8)
    # paroi fixe côté droit, entrée libre à gauche
    y, x0 = -0.436, -0.2
    k.box((dr - x0, 0.008, 1.965), ((dr + x0) / 2, y, zb + 0.004), "lib_glass", r=0.001, seg=1)
    k.box((0.018, 0.02, 1.965), (dr - 0.009, y, zb + 0.002), m, r=0.002, seg=1)
    k.box((dr - x0, 0.018, 0.012), ((dr + x0) / 2, y, zb - 0.0005), m, r=0.002, seg=1)
    xb, zh = x0 + 0.05, 2.004
    k.box((0.034, 0.03, 0.03), (xb, y, zh - 0.02), m, r=0.004)
    barre_appui(k, (xb, y, zh), (xb, fond, zh), m)
    pluie_encastree(k, 0.12, fond, m)
    k.hung(0.3, 0.5, 0.42, (0.16, y, zh + 0.0015), "lib_terry", bar=0.0065, thick=0.0065, wave=0.006, color="#efe7d8", nx=7, bands=((0.05, 0.058, "#b9a98c"), (0.068, 0.084, "#b9a98c")))


@piece("douche_noire_100", "Douche atelier à petits carreaux", "bathroom", "shower", variants=FERS, styles=["industriel", "contemporain", "retro"],
       tags=["salle de bain", "douche", "atelier", "verrière", "métal", "carreaux métro", "cabine", "porte battante"], budget=7000)
def douche_noire_100(k):
    m, w, d, zb, zh, k.net = "tint_metal_black", 1.0, 0.8, 0.05, 2.0, True
    bac(k, carre(w, d), zb, 0.034, 0.024, (0.02, -0.02), metal=m)
    fy, fx = d / 2 - 0.012, w / 2 - 0.012
    mur(k, w, 2.1 - zb, (0, fy, zb), "lib_metro")
    mur(k, d - 0.012, 2.1 - zb, (fx, -0.006, zb), "lib_metro", droite=True)
    y, x = -d / 2 + 0.018, -w / 2 + 0.018
    verriere(k, fy - y + 0.012, zb, zh, 2, 5, (x, (fy + y - 0.012) / 2), m, rot=-90)
    xm = -0.124                                              # à gauche un fixe, à droite la porte, ferrée contre le mur
    verriere(k, xm - x - 0.0145, zb, zh, 1, 5, ((xm + x + 0.0115) / 2, y), m)
    verriere(k, fx - xm - 0.026, zb + 0.012, zh - 0.004, 2, 5, ((fx + xm - 0.018) / 2, y), m)
    k.box((0.018, 0.022, zh - zb), (fx - 0.009, y, zb), m, r=0.002, seg=1)
    for z in (0.3, 1.0, 1.7):
        k.cyl(0.0075, 0.0075, 0.07, (fx - 0.0205, y - 0.0145, z), m, seg=10, bevel=0.002)
    xp = xm + 0.016
    k.tube([(xp, y - 0.05, 0.9), (xp, y - 0.05, 1.16)], 0.0095, m, seg=12)
    for z in (0.925, 1.135):
        k.tube([(xp, y - 0.01, z), (xp, y - 0.05, z)], 0.006, m, seg=8)
    colonne(k, 0.12, fy, 1.05, 0.84, m)
    zt = 1.14                                                # tablette en fil : fond plein, garde-corps
    k.box((0.3, 0.11, 0.004), (-0.26, fy - 0.055, zt), m, r=0.001, seg=1)
    k.tube([(-0.407, fy, zt + 0.045), (-0.407, fy - 0.106, zt + 0.045), (-0.113, fy - 0.106, zt + 0.045), (-0.113, fy, zt + 0.045)], 0.003, m, seg=6)
    for xx, ht, r, c, b in ((-0.36, 0.2, 0.029, "#c8b293", "#2f2e2d"), (-0.285, 0.17, 0.027, "#5f6d5c", "#e9e4d8"), (-0.17, 0.12, 0.028, "#e9e2d3", "#2f2e2d")):
        flacon(k, (xx, fy - 0.054, zt + 0.004), ht, r, c, teinte=b)
    savonnette(k, (-0.225, fy - 0.05, zt + 0.004), 70, "#dccdb0")


# --------------------------------------------------------------------------- baignoires

def patte(k, at, cap, mat="lib_brass"):
    """Pied griffe : jambe en S, volutes contre la coque, serre sur une boule. Tourné vers -Y avant rotation."""
    debut = len(k.parts)
    k.tube([(0, 0.045, 0.218), (0, 0.012, 0.216), (0, -0.026, 0.196), (0, -0.045, 0.155), (0, -0.041, 0.11), (0, -0.03, 0.075), (0, -0.034, 0.05), (0, -0.044, 0.036)],
           [0.014, 0.028, 0.034, 0.026, 0.0175, 0.0155, 0.019, 0.02], mat, seg=9)
    for s in (-1, 1):
        k.taper([(s * 0.008, -0.036, 0.17), (s * 0.03, -0.026, 0.2), (s * 0.05, 0.0, 0.222), (s * 0.066, 0.018, 0.214), (s * 0.06, 0.012, 0.196)], 0.0105, 0.0052, mat, step=0.02, seg=7)
    k.sphere(0.0235, (0, -0.052, 0), mat, sub=2)
    for x, y in ((-0.023, -0.058), (0.0, -0.078), (0.023, -0.058)):
        k.taper([(x * 0.4, -0.042, 0.052), (x * 1.0, y * 0.9, 0.04), (x * 1.25, y, 0.014)], 0.0098, 0.0045, mat, step=0.02, seg=7)
    k.group(debut, at, (0, 0, cap))


def telephone(k, y, z, mat="lib_brass"):
    """Mélangeur rétro sur colonnes : deux tubes au sol, croisillons en bout, bec, combiné de porcelaine couché sur sa fourche."""
    for s in (-1, 1):
        k.lathe([(0, 0), (0.03, 0), (0.03, 0.004), (0.02, 0.011), (0.0125, 0.02), (0, 0.02)], (s * 0.076, y, 0), mat, 18)
        k.tube([(s * 0.076, y, 0.01), (s * 0.076, y, z)], 0.0115, mat, seg=10)
        k.cyl(0.0165, 0.0165, 0.02, (s * 0.076, y, z - 0.045), mat, seg=14, bevel=0.003)
        croisillon(k, (s * 0.098, y, z), (0, 90 * s, 0), mat, cap=45)
    k.tube([(-0.1, y, z), (0.1, y, z)], 0.0175, mat, seg=14)
    k.taper([(0, y, z), (0, y - 0.05, z + 0.012), (0, y - 0.115, z + 0.006), (0, y - 0.15, z - 0.03)], 0.0145, 0.0115, mat, step=0.022, seg=11)
    zf = z + 0.088
    k.lathe([(0, 0), (0.015, 0), (0.0105, 0.012), (0.0085, 0.03), (0.0085, 0.052), (0, 0.052)], (0, y, z + 0.014), mat, 14)
    k.tube([(-0.05, y, zf + 0.012), (-0.047, y, zf - 0.012), (0, y, zf - 0.022), (0.047, y, zf - 0.012), (0.05, y, zf + 0.012)], 0.0055, mat, seg=7, smooth=0.02)
    k.taper([(-0.062, y, zf + 0.004), (0, y, zf + 0.003), (0.062, y, zf + 0.004)], 0.0128, 0.0112, "lib_ceramic", step=0.03, seg=11)
    for s in (-1, 1):
        k.cyl(0.0142, 0.013, 0.016, (s * 0.06, y, zf + 0.004), mat, seg=12, rot=(0, 90 * s, 0), bevel=0.003)
    k.taper([(-0.07, y, zf + 0.004), (-0.105, y - 0.004, zf + 0.006), (-0.13, y - 0.022, zf - 0.004)], 0.009, 0.011, mat, step=0.016, seg=9)
    k.lathe([(0, 0), (0.033, 0), (0.036, 0.003), (0.036, 0.008), (0.022, 0.02), (0.01, 0.028), (0, 0.028)], (-0.137, y - 0.034, zf - 0.024), mat, 22, rot=(-32, 0, 0))
    k.lathe([(0, 0), (0.029, 0), (0.028, -0.0012), (0, -0.0014)], (-0.137, y - 0.034, zf - 0.024), "lib_ceramic", 18, rot=(-32, 0, 0))
    k.tube([(0.074, y, zf + 0.004), (0.11, y + 0.004, zf - 0.006), (0.128, y + 0.012, zf - 0.09), (0.118, y + 0.02, zf - 0.25), (0.06, y + 0.024, zf - 0.33), (0.012, y + 0.018, zf - 0.23), (0.0, y + 0.012, z - 0.012)], 0.0058, mat, seg=7, smooth=0.028)


@piece("baignoire_pattes", "Baignoire sabot sur pieds griffes", "bathroom", "bathtub", variants=COQUES, styles=["retro", "classique"],
       tags=["salle de bain", "baignoire", "îlot", "pattes de lion", "ancienne", "laiton", "bain", "rétro"], budget=9000)
def baignoire_pattes(k):
    n, lg, la, zr, k.net = 60, 1.7, 0.76, 0.6, True

    def anneau(l, w, z, dx=0.0, p=2.5):
        """Tranche de la coque ; la tête (-X) se relève en dossier, d'autant plus que l'on monte."""
        out = []
        for x, y in oval(l, w, n, p):
            t = min(1.0, max(0.0, (-x - dx - 0.12) / 0.72))
            out.append((x + dx, y, z + 0.155 * t * t * (3 - 2 * t) * max(0.0, (z - 0.15) / (zr - 0.15)) ** 1.4))
        return out
    k.loft([[(0, 0, 0.15)], anneau(0.62, 0.26, 0.153), anneau(1.02, 0.43, 0.172), anneau(1.25, 0.555, 0.215), anneau(1.4, 0.64, 0.285), anneau(1.5, 0.69, 0.37), anneau(1.57, 0.715, 0.45),
            anneau(1.62, 0.725, 0.525), anneau(1.652, 0.728, 0.572), anneau(1.655, 0.73, 0.589)], "tint_lacquer", caps=(False, False), soft=True)
    jonc = [anneau(lg - 0.036 + 0.036 * math.cos(math.radians(a)), la - 0.036 + 0.036 * math.cos(math.radians(a)), zr + 0.018 * math.sin(math.radians(a))) for a in (-72, -35, 0, 35, 68, 100)]
    k.loft(jonc + [anneau(1.622, 0.682, zr + 0.008), anneau(1.6, 0.66, 0.578), anneau(1.565, 0.64, 0.5), anneau(1.5, 0.605, 0.4), anneau(1.4, 0.545, 0.3, 0.005), anneau(1.24, 0.46, 0.23, 0.012), anneau(0.95, 0.33, 0.197, 0.02),
                   anneau(0.5, 0.16, 0.19, 0.03), [(0.04, 0, 0.1885)]], "lib_ceramic", caps=(False, False), soft=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            patte(k, (sx * 0.5, sy * 0.225, 0), {(-1, -1): -28, (1, -1): 28, (1, 1): 152, (-1, 1): 208}[(sx, sy)])
    vidage(k, 0.04, 0, 0.1915, "lib_brass", 0.032)
    k.cyl(0.03, 0.026, 0.008, (0.724, 0, 0.47), "lib_brass", seg=20, rot=(0, -80, 0), bevel=0.002)
    telephone(k, la / 2 + 0.06, 0.735)
    k.hung(0.34, 0.33, 0.24, (0.4, -la / 2 + 0.034, zr + 0.021), "lib_terry", bar=0.02, thick=0.007, wave=0.007, color="#efe7d8", nx=10, bands=((0.045, 0.053, "#b9a98c"), (0.062, 0.078, "#b9a98c")))
    k.surface(zr + 0.018)


def robinet_sol(k, x, y, mat):
    """Mitigeur de bain sur pied : colonne, bec droit vers -Y, manette et douchette à main."""
    k.lathe([(0, 0), (0.055, 0), (0.055, 0.007), (0.052, 0.01), (0.023, 0.012), (0.0205, 0.018), (0, 0.018)], (x, y, 0), mat, 32)
    k.tube([(x, y, 0.01), (x, y, 0.95)], 0.0185, mat, seg=18)
    k.tube([(x, y, 0.905), (x, y - 0.19, 0.905), (x, y - 0.226, 0.896), (x, y - 0.236, 0.862)], 0.0135, mat, seg=14, smooth=0.024)
    k.cyl(0.0205, 0.0205, 0.052, (x, y, 0.952), mat, seg=20, bevel=0.002)
    k.box((0.014, 0.1, 0.0065), (x, y - 0.045, 0.997), mat, r=0.0028, rot=(-7, 0, 0))
    k.tube([(x, y, 0.76), (x + 0.046, y, 0.76)], 0.0115, mat, seg=12)
    k.cyl(0.0155, 0.0145, 0.04, (x + 0.056, y, 0.74), mat, seg=16, bevel=0.002)
    douchette(k, (x + 0.056, y, 0.726), mat)
    k.tube([(x + 0.056, y, 0.73), (x + 0.058, y - 0.002, 0.6), (x + 0.085, y + 0.004, 0.4), (x + 0.075, y + 0.008, 0.25), (x + 0.035, y + 0.008, 0.235), (x + 0.02, y + 0.004, 0.32), (x + 0.004, y, 0.42)], 0.0058, mat, seg=7, smooth=0.03)


@piece("baignoire_ovale", "Baignoire îlot ovale", "bathroom", "bathtub", variants=METAUX, styles=["contemporain", "japandi", "scandinave"],
       tags=["salle de bain", "baignoire", "îlot", "ovale", "moderne", "robinet sur pied", "bain"], budget=9000)
def baignoire_ovale(k):
    n, h, k.net = 64, 0.58, True

    def anneau(l, w, z, dx=0.0, p=2.25):
        return at_z(oval(l, w, n, p), z, dx)
    k.loft([anneau(1.24, 0.47, 0), anneau(1.252, 0.482, 0.005), anneau(1.31, 0.53, 0.07), anneau(1.415, 0.605, 0.18), anneau(1.52, 0.675, 0.3), anneau(1.612, 0.735, 0.42), anneau(1.678, 0.772, 0.52),
            anneau(1.7, 0.784, h - 0.012), anneau(1.7, 0.784, h - 0.004), anneau(1.693, 0.778, h), anneau(1.68, 0.765, h), anneau(1.673, 0.758, h - 0.004), anneau(1.655, 0.742, h - 0.03), anneau(1.58, 0.69, 0.43),
            anneau(1.47, 0.61, 0.3), anneau(1.31, 0.5, 0.19), anneau(1.09, 0.365, 0.142), anneau(0.62, 0.18, 0.131), [(0, 0, 0.1295)]], "lib_ceramic", soft=True)
    vidage(k, 0, 0, 0.1325, "tint_brass", 0.036)
    k.box((0.07, 0.006, 0.014), (0, 0.349, 0.47), "tint_brass", r=0.0025, rot=(24, 0, 0))                                    # trop-plein : fente fine
    robinet_sol(k, 0.3, 0.47, "tint_brass")
    k.hung(0.38, 0.3, 0.24, (-0.4, -0.352, h + 0.003), "lib_terry", bar=0.014, thick=0.0075, wave=0.008, color="#e6dccb", nx=11, rot=(0, 0, -7))
    k.surface(h)


def tablier(k, w, h, at, mat, n, rot=0.0):
    """Habillage de baignoire à n panneaux en creux : cadre d'une pièce devant un fond."""
    debut, m = len(k.parts), 0.062
    pas = (w - m) / n
    trous = [[(-w / 2 + m + pas * i, m), (-w / 2 + pas * (i + 1), m), (-w / 2 + pas * (i + 1), h - m), (-w / 2 + m + pas * i, h - m)] for i in range(n)]
    k.holes([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], trous, 0.018, (0, 0.018, 0), mat, r=0.0045, rot=(90, 0, 0))
    k.box((w - 0.03, 0.006, h - 0.03), (0, 0.0155, 0.015), mat, r=0)
    for i in range(n):                                       # panneau légèrement bombé dans chaque cadre
        k.box((pas - m - 0.05, 0.008, h - 2 * m - 0.05), (-w / 2 + m / 2 + pas * (i + 0.5), 0.0112, m + 0.025), mat, r=0.0038, seg=1)
    k.group(debut, at, (0, 0, rot))


@piece("baignoire_160_tablier", "Baignoire à tablier et pare-douche", "bathroom", "bathtub", variants=FACADES, styles=["classique", "contemporain", "bord-de-mer"],
       tags=["salle de bain", "baignoire", "tablier", "pare-baignoire", "douche", "droite", "bain", "colonne de douche"], budget=9000)
def baignoire_160_tablier(k):
    m, b, lg, la, h, k.net = "lib_chrome", "tint_lacquer", 1.6, 0.75, 0.57, True
    cuve = oval(1.44, 0.57, 56, 7)
    k.holes(rounded_rect(lg, la, 0.014, 3), [[(x, y - 0.012) for x, y in cuve]], 0.042, (0, 0, h - 0.042), "lib_ceramic", r=0.009, seg=2)

    def rang(l, w, z, dx=0.0, p=7):
        return at_z(oval(l, w, 56, p), z, dx, -0.012)
    k.loft([rang(1.44, 0.57, h - 0.034), rang(1.43, 0.562, h - 0.075), rang(1.385, 0.54, 0.4, 0.012, 6), rang(1.31, 0.51, 0.27, 0.035, 5.5), rang(1.25, 0.48, 0.2, 0.05, 5), rang(1.17, 0.42, 0.165, 0.06, 4.5), rang(1.02, 0.31, 0.152, 0.07, 4),
            rang(0.5, 0.12, 0.147, 0.1, 3), [(0.12, -0.012, 0.1455)]], "lib_ceramic", caps=(False, False), soft=True)
    zp, ht = 0.085, h - 0.042 - 0.085 - 0.002
    k.box((lg - 0.07, la - 0.07, zp + 0.004), (0, 0.012, 0), "lib_plastic_dark", r=0)
    tablier(k, lg - 0.02, ht, (0, -la / 2 + 0.012, zp), b, 3)
    for s in (-1, 1):
        tablier(k, la - 0.034, ht, (s * (lg / 2 - 0.0115), 0.0145, zp), b, 1, rot=90 * s)
    k.box((lg - 0.05, 0.006, ht), (0, la / 2 - 0.006, zp), b, r=0)
    vidage(k, 0.42, -0.012, 0.1515, m, 0.034)
    k.lathe([(0, 0), (0.036, 0), (0.036, 0.004), (0.03, 0.011), (0, 0.012)], (0.706, -0.012, 0.43), m, 24, rot=(0, -82, 0))
    # pare-douche côté robinets : verre à coin rond, profil au mur, barre de maintien
    x0, x1, y, zh = 0.1, lg / 2 - 0.004, -la / 2 + 0.034, 2.0
    arr = [(x0 + 0.12 - 0.12 * math.cos(math.radians(t)), zh - 0.12 + 0.12 * math.sin(math.radians(t))) for t in range(0, 91, 10)]
    k.prism([(x1 - 0.012, h + 0.006), (x1 - 0.012, zh)] + arr[::-1] + [(x0, h + 0.006)], 0.006, (0, y + 0.003, 0), "lib_glass", r=0.0008, rot=(90, 0, 0))
    k.box((0.024, 0.026, zh - h - 0.002), (x1 - 0.012, y, h - 0.0005), m, r=0.003, seg=1)
    k.box((x1 - x0 - 0.02, 0.014, 0.012), ((x0 + x1) / 2 - 0.01, y, h - 0.0008), m, r=0.002, seg=1)
    k.box((0.034, 0.03, 0.03), (0.3, y, zh - 0.022), m, r=0.004)
    barre_appui(k, (0.3, y, zh - 0.004), (0.3, la / 2, zh - 0.004), m)
    colonne(k, 0.52, la / 2, 0.935, 0.92, m)
    k.cyl(0.027, 0.025, 0.008, (0.52, la / 2, 0.715), m, seg=20, rot=(90, 0, 0), bevel=0.002)                               # bec de remplissage
    k.tube([(0.52, la / 2, 0.715), (0.52, la / 2 - 0.13, 0.715), (0.52, la / 2 - 0.155, 0.706), (0.52, la / 2 - 0.16, 0.685)], 0.0145, m, seg=12, smooth=0.022)
    for x, hf, r, c, t in ((-0.7, 0.19, 0.029, "#8fa08a", "#f1efe8"), (-0.63, 0.155, 0.026, "#e6dcc8", "#7a5c43")):
        flacon(k, (x, la / 2 - 0.045, h - 0.0005), hf, r, c, teinte=t)
    savonnette(k, (-0.54, la / 2 - 0.045, h - 0.0005), 6)
    k.surface(h)
