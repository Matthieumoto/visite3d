"""Technique et garage : chauffage, eau chaude, outils, rangement métallique, vélo, jardin.

Les outils (marteau, pince, clés…) sont dessinés debout dans le plan x, z, face à -Y, puis posés avec `rot` :
ils servent au panneau, à l'établi et à la caisse.
"""
import math

from mathutils import Vector

from kit import at_z, oval, piece, rounded_rect, smooth_path
from pieces.bains import pastilles

PEINTURES = [("bleu", "Bleu", "#43607a"), ("rouge", "Rouge brique", "#94463a"), ("vert", "Vert", "#52705a"), ("gris", "Gris", "#666a6e")]


def vers(d):
    """Rotation (degrés) qui couche l'axe d'une pièce tournée sur la direction d."""
    return tuple(math.degrees(a) for a in Vector(d).to_track_quat("Z", "Y").to_euler())


# --------------------------------------------------------------------------- chauffage et eau chaude

@piece("convecteur_100", "Convecteur électrique 100", "utility", "radiator", mount="wall", mount_height=0.12,
       variants=[("blanc", "Blanc", "#f1f1ee"), ("sable", "Sable", "#d9cfbf"), ("anthracite", "Anthracite", "#44474b")],
       tags=["chauffage", "convecteur", "radiateur", "électrique", "mur"])
def convecteur_100(k):
    w, av, ar, pente, z0, long = 1.0, -0.058, 0.034, 55, 0.358, 0.084
    c, s = math.cos(math.radians(pente)), math.sin(math.radians(pente))

    def sur(t, x, creux=0.0):                                 # point du pan incliné : t de 0 (bas) à 1 (haut), creux = enfoncement
        return x, av + long * t * c + creux * s, z0 + long * t * s - creux * c
    _, yh, zh = sur(1, 0)
    joue = [(ar, 0), (av + 0.012, 0), (av + 0.003, 0.004), (av, 0.013), (av, z0 - 0.006), (av + 0.003, z0 + 0.004), (yh - 0.004, zh - 0.006), (yh + 0.006, zh), (ar, zh)]
    for x in (-w / 2, w / 2 - 0.024):
        k.prism(joue, 0.024, (x, 0, 0), "tint_lacquer", r=0.0025, rot=(90, 0, 90))
    lg, boite = w - 0.05, 0.14
    k.front(lg, z0 - 0.02, (0, av + 0.0015, 0.016), "tint_lacquer", t=0.01, frame=0.03, depth=0.0025)
    k.box((lg, 0.004, zh - 0.012), (0, ar - 0.003, 0.008), "tint_lacquer", r=0)
    k.box((lg, ar - yh, 0.008), (0, (ar + yh) / 2, zh - 0.009), "tint_lacquer", r=0.0015, seg=1)
    k.box((lg, 0.075, 0.003), (0, -0.008, 0.02), "lib_plastic_dark", r=0)
    for i in range(7):                                       # ailettes de sortie d'air
        k.box((lg - boite, 0.021, 0.0022), sur((i + 0.45) / 7, -boite / 2, 0.0085), "tint_lacquer", r=0, rot=(12, 0, 0))
    k.box((lg - boite, long, 0.002), sur(0.5, -boite / 2, 0.024), "lib_plastic_dark", r=0, rot=(pente, 0, 0))
    for i in range(1, 4):
        k.box((0.0025, long, 0.014), sur(0.5, -lg / 2 + (lg - boite) * i / 4, 0.0165), "tint_lacquer", r=0, rot=(pente, 0, 0))
    xb = lg / 2 - boite / 2                                  # pupitre : molette, repères, bouton et voyant
    k.box((boite, long, 0.012), sur(0.5, xb, 0.0112), "tint_lacquer", r=0.002, seg=1, rot=(pente, 0, 0))
    k.lathe([(0.0185, 0), (0.0185, 0.002), (0.0155, 0.003), (0.0148, 0.0125), (0.0128, 0.014), (0, 0.014)], sur(0.5, xb - 0.022, -0.0008), "lib_plastic", 24, rot=(pente, 0, 0))
    k.box((0.0024, 0.011, 0.0008), sur(0.58, xb - 0.022, -0.0148), "lib_plastic_dark", r=0, rot=(pente, 0, 0))
    pastilles(k, [(0.0255 * math.cos(math.radians(a)), 0.0255 * math.sin(math.radians(a))) for a in range(-40, 221, 26)], 0.0013, "lib_plastic_dark", sur(0.5, xb - 0.022, -0.0016), rot=(pente, 0, 0))
    k.box((0.021, 0.0135, 0.0045), sur(0.5, xb + 0.035, -0.0006), "lib_plastic_dark", r=0.0015, seg=1, rot=(pente, 0, 0))
    k.cyl(0.0022, 0.002, 0.0015, sur(0.8, xb + 0.035, -0.0007), "lib_accent", seg=8, rot=(pente, 0, 0), bevel=0, color="#d2583c")
    for x in (-0.3, 0.3):                                    # pattes de fixation
        for z in (0.07, 0.31):
            k.box((0.05, 0.013, 0.035), (x, ar + 0.0055, z), "lib_steel", r=0.001, seg=1)


@piece("ballon_eau_chaude", "Ballon d'eau chaude 150 L", "utility", "utility", mount="wall", mount_height=0.88,
       tags=["chauffe-eau", "cumulus", "ballon", "plomberie", "garage", "buanderie", "salle de bain"])
def ballon_eau_chaude(k):
    r, h, zb, mur = 0.27, 1.16, 0.27, 0.31
    k.lathe([(0.262, zb + 0.032), (0.268, zb + 0.032), (r, zb + 0.036), (r, zb + h - 0.036), (0.268, zb + h - 0.032), (0.262, zb + h - 0.032)], (0, 0, 0), "lib_appliance", 56)
    k.lathe([(0, zb), (0.14, zb), (0.225, zb + 0.004), (0.255, zb + 0.013), (0.2665, zb + 0.03), (0.2645, zb + 0.034), (0.255, zb + 0.034)], (0, 0, 0), "lib_plastic", 56)
    k.lathe([(0.255, zb + h - 0.034), (0.2645, zb + h - 0.034), (0.2665, zb + h - 0.03), (0.255, zb + h - 0.013), (0.225, zb + h - 0.004), (0.14, zb + h), (0, zb + h)], (0, 0, 0), "lib_plastic", 56)
    for z in (zb + 0.2, zb + h - 0.2):                       # étriers scellés au mur
        k.box((0.36, 0.004, 0.05), (0, mur - 0.003, z), "lib_steel", r=0.001, seg=1)
        for x in (-0.1, 0.1):
            k.box((0.03, mur - 0.235, 0.05), (x, (mur + 0.235) / 2, z), "lib_steel", r=0.002, seg=1)
    k.lathe([(0.055, 0), (0.055, 0.012), (0.05, 0.016), (0, 0.016)], (0, -0.09, zb + 0.004), "lib_plastic", 28, rot=(180, 0, 0), color="#d4d5d3")     # capot de la résistance
    # voyant et plaque signalétique, plaqués sur la cuve
    k.sheet([[(1.0008 * r * math.sin(a), -1.0008 * r * math.cos(a), z) for a in (-0.16, -0.08, 0, 0.08, 0.16)] for z in (zb + 0.12, zb + 0.23)], "lib_accent", color="#b9c4c9")
    for i, l in enumerate((0.1, 0.15, 0.15, 0.08)):
        k.sheet([[(1.0025 * r * math.sin(a), -1.0025 * r * math.cos(a), zb + 0.213 - 0.022 * i + dz) for a in (-0.13, -0.13 + l / 2, -0.13 + l)] for dz in (0, 0.0035)], "lib_plastic_dark")
    k.cyl(0.006, 0.0055, 0.003, (0, -r + 0.0005, zb + 0.27), "lib_accent", seg=12, rot=(90, 0, 0), bevel=0, color="#6fae5c")
    # tuyaux : eau froide à droite avec groupe de sécurité, eau chaude à gauche
    for x, bague in ((-0.11, "#b5402f"), (0.11, "#3a6a9c")):
        k.cyl(0.0145, 0.0145, 0.035, (x, 0.02, zb - 0.034), "lib_brass", seg=6, bevel=0.001)
        k.cyl(0.0205, 0.0205, 0.007, (x, 0.02, zb - 0.006), "lib_accent", seg=20, color=bague)
    k.tube([(-0.11, 0.02, zb - 0.03), (-0.11, 0.02, 0.17), (-0.11, 0.05, 0.14), (-0.11, mur - 0.002, 0.14)], 0.008, "lib_brass", seg=10, smooth=0.02, color="#d58f68")
    k.cyl(0.0165, 0.0165, 0.06, (0.11, 0.02, zb - 0.092), "lib_brass", seg=16)
    k.cyl(0.0135, 0.0135, 0.05, (0.11, -0.004, zb - 0.068), "lib_brass", seg=14, rot=(90, 0, 0))
    k.cyl(0.0185, 0.0165, 0.017, (0.11, -0.053, zb - 0.068), "lib_accent", seg=8, rot=(90, 0, 0), color="#b5402f")
    k.tube([(0.11, 0.02, zb - 0.09), (0.11, 0.02, 0.12), (0.11, 0.05, 0.09), (0.11, mur - 0.002, 0.09)], 0.008, "lib_brass", seg=10, smooth=0.02, color="#d58f68")
    k.tube([(0.124, 0.02, zb - 0.075), (0.165, 0.02, zb - 0.078), (0.168, 0.02, zb - 0.105)], 0.0065, "lib_brass", seg=8, smooth=0.015)
    k.lathe([(0.013, 0), (0.0135, 0.02), (0.024, 0.042), (0.0255, 0.042), (0.016, 0.018), (0.016, 0)], (0.168, 0.02, 0.105), "lib_plastic", 18)
    k.tube([(0.168, 0.02, 0.112), (0.168, 0.02, 0.05), (0.168, 0.06, 0.016), (0.168, mur - 0.002, 0.016)], 0.0155, "lib_plastic", seg=12, smooth=0.02, color="#c9cbc9")
    k.tube([(-0.02, 0.09, zb + 0.004), (-0.022, 0.11, 0.2), (-0.03, 0.2, 0.19), (-0.03, mur - 0.002, 0.22)], 0.0042, "lib_plastic", seg=6, smooth=0.025)


# --------------------------------------------------------------------------- outils

def marteau(k, at, rot=(0, 0, 0)):
    """Marteau de menuisier, manche en bas ; origine au centre de la tête."""
    debut = len(k.parts)
    k.loft([at_z(oval(a, b, 10, 2.4), z) for z, a, b in ((-0.285, 0.02, 0.015), (-0.28, 0.027, 0.0205), (-0.2, 0.029, 0.022), (-0.11, 0.0225, 0.0175), (-0.03, 0.023, 0.016), (0.0165, 0.022, 0.015))], "lib_oak", grain=2)
    carre = [(1, -0.55), (1, 0.55), (0.55, 1), (-0.55, 1), (-1, 0.55), (-1, -0.55), (-0.55, -1), (0.55, -1)]
    k.loft([[(x, a * u, b * v) for u, v in carre] for x, a, b in ((-0.053, 0.0115, 0.0115), (-0.051, 0.0135, 0.0135), (-0.035, 0.0135, 0.0135), (-0.029, 0.0115, 0.0115), (0.016, 0.0115, 0.0115), (0.03, 0.0115, 0.0095), (0.057, 0.0115, 0.002))],
           "lib_steel", color="#8e9296")
    k.group(debut, at, rot)


def tournevis(k, at, color, rot=(0, 0, 0), long=0.1, gros=1.0):
    """Tournevis lame en bas ; origine à la jonction manche-lame."""
    debut = len(k.parts)
    m = k.lathe([(0, 0), (0.0065 * gros, 0), (0.0088 * gros, 0.007), (0.0082 * gros, 0.017), (0.013 * gros, 0.034), (0.0135 * gros, 0.078), (0.0105 * gros, 0.094), (0, 0.097)], (0, 0, 0), "lib_accent", 12, color=color)
    for v in m.data.vertices:                                # cannelures
        if 0.02 < v.co.z < 0.09:
            f = 1 - 0.07 * (1 + math.cos(6 * math.atan2(v.co.y, v.co.x)))
            v.co.x, v.co.y = v.co.x * f, v.co.y * f
    k.tube([(0, 0, 0.003), (0, 0, -long)], 0.0027 * gros, "lib_steel", seg=6)
    k.box((0.0062 * gros, 0.0014, 0.012), (0, 0, -long - 0.008), "lib_steel", r=0)
    k.group(debut, at, rot)


def pince(k, at, color, rot=(0, 0, 0), bec=0.046):
    """Pince, mâchoires en haut ; origine à l'axe."""
    debut = len(k.parts)
    k.prism([(-0.0115, -0.012), (0.0115, -0.012), (0.013, 0.006), (0.0075, bec - 0.004), (0.004, bec), (-0.004, bec), (-0.0075, bec - 0.004), (-0.013, 0.006)], 0.011, (0, 0.0055, 0), "lib_steel", r=0.0015, rot=(90, 0, 0), color="#9ba0a4")
    k.box((0.0011, 0.0122, bec - 0.016), (0, 0, 0.0145), "lib_plastic_dark", r=0)
    k.cyl(0.0062, 0.0062, 0.0135, (0, 0.0068, 0), "lib_steel", seg=12, rot=(90, 0, 0))
    for s in (-1, 1):
        k.taper([(s * 0.006, 0, -0.008), (s * 0.016, 0, -0.03), (s * 0.0245, 0, -0.07), (s * 0.02, 0, -0.125)], 0.006, 0.0074, "lib_accent", step=0.022, seg=7, color=color)
    k.group(debut, at, rot)


def cle_mixte(k, at, s, rot=(0, 0, 0)):
    """Clé mixte de s mètres d'ouverture, fourche en haut ; origine au centre de la fourche."""
    long, r1, r2, hw = 0.055 + 7.2 * s, 1.12 * s, 0.82 * s, 0.32 * s

    def arc(cz, r, a0, a1, n):
        return [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    b1, b2 = math.degrees(math.asin(hw / r1)), math.degrees(math.asin(hw / r2))
    haut = [(0.5 * s, 0.93 * r1), (0.5 * s, 0.05 * s), (0.24 * s, -0.32 * s), (-0.24 * s, -0.32 * s), (-0.5 * s, 0.05 * s), (-0.5 * s, 0.93 * r1)]
    contour = arc(0, r1, 270 + b1, 360 + 58, 5) + haut + arc(0, r1, 122, 270 - b1, 5) + arc(-long, r2, 90 + b2, 450 - b2, 9)
    k.holes(contour, [[(0.52 * s * math.cos(math.tau * i / 9), -long + 0.52 * s * math.sin(math.tau * i / 9)) for i in range(9)]], 0.3 * s + 0.0015, at, "lib_steel", r=0, rot=(90 + rot[0], rot[1], rot[2]))


def scie(k, at, rot=(0, 0, 0)):
    """Scie égoïne, lame vers la droite, dents en bas ; origine au talon de la lame."""
    debut = len(k.parts)
    n, long = 34, 0.45
    dents = [p for i in range(n) for p in ((long * i / n, 0), (long * (i + 0.65) / n, -0.0055))]
    k.prism(dents + [(long, 0), (long + 0.004, 0.012), (long, 0.05), (0, 0.112)], 0.0014, (0, 0.0007, 0), "lib_steel", r=0, rot=(90, 0, 0))

    def contour(points):
        return [(p.x, p.y) for p in smooth_path([(x, z, 0) for x, z in points], 0.016, closed=True)]
    dehors = contour([(0.034, 0.012), (0.026, 0.06), (0.032, 0.112), (-0.012, 0.13), (-0.075, 0.125), (-0.104, 0.1), (-0.092, 0.06), (-0.112, 0.012), (-0.088, -0.016), (-0.035, -0.006)])
    k.holes(dehors, [contour([(-0.02, 0.03), (-0.018, 0.088), (-0.048, 0.099), (-0.066, 0.085), (-0.06, 0.05), (-0.072, 0.022), (-0.05, 0.012)])], 0.021, (0, 0.0105, 0), "lib_oak", r=0.004, rot=(90, 0, 0))
    for x, z in ((0.012, 0.035), (0.01, 0.092)):
        k.cyl(0.005, 0.005, 0.0225, (x, 0.0113, z), "lib_steel", seg=10, rot=(90, 0, 0), bevel=0.0006)
    k.group(debut, at, rot)


def niveau(k, at, long=0.5, color="#c39a3a"):
    """Niveau à bulle posé sur chant, trois fioles."""
    x, y, z = at
    k.box((long, 0.022, 0.05), at, "lib_accent", r=0.0025, seg=1, color=color)
    k.box((long - 0.02, 0.0235, 0.027), (x, y, z + 0.0115), "lib_accent", r=0.0008, seg=1, color="#a9842e")
    for dx in (-long / 2, long / 2):
        k.box((0.007, 0.0245, 0.052), (x + dx, y, z - 0.001), "lib_plastic_dark", r=0.0015, seg=1)
    for dx, debout in ((0, 0), (-long * 0.36, 1), (long * 0.36, 1)):
        k.box((0.046, 0.0247, 0.022), (x + dx, y, z + 0.014), "lib_plastic_dark", r=0.0006, seg=1)
        k.tube([(x + dx, y - 0.0125, z + 0.017), (x + dx, y - 0.0125, z + 0.033)] if debout else [(x + dx - 0.018, y - 0.0125, z + 0.025), (x + dx + 0.018, y - 0.0125, z + 0.025)], 0.0045, "lib_accent", seg=8, color="#c3d86a")


def bocal_vis(k, at, h, r, color, plein=0.7):
    """Bocal de visserie à couvercle de métal."""
    x, y, z = at
    k.lathe([(r - 0.003, 0), (r, 0.004), (r, h - 0.012), (r - 0.005, h - 0.004)], at, "lib_glass", 16)
    vrac = k.lathe([(r - 0.003, 0), (r - 0.0025, h * plein), (r * 0.5, h * plein + 0.003), (0, h * plein)], (x, y, z + 0.001), "lib_steel", 16, color=color)
    k.rumple(vrac, 0.002, 0.008)
    k.lathe([(r - 0.002, 0), (r - 0.002, 0.012), (r - 0.004, 0.014), (0, 0.014)], (x, y, z + h - 0.004), "lib_plastic_dark", 16)


@piece("panneau_outils", "Panneau d'outils 120 x 60", "utility", "utility", mount="wall", mount_height=1.15, variants=[PEINTURES[3], PEINTURES[0], PEINTURES[2], ("blanc", "Blanc", "#e9e8e3")],
       tags=["garage", "atelier", "outils", "panneau", "bricolage", "mur"], budget=7000)
def panneau_outils(k):
    w, h = 1.2, 0.6
    for s in (-1, 1):
        k.box((w / 2 - 0.0015, 0.016, h), (s * w / 4, 0.008, 0), "tint_lacquer", r=0.003, seg=1)
    pas = 0.04
    pastilles(k, [(s * (0.04 + pas * i), 0.04 + pas * j) for s in (-1, 1) for i in range(14) for j in range(14)], 0.0062, "lib_plastic_dark", (0, -0.0007, 0), rot=(90, 0, 0), n=4)

    def crochet(x, z, long=0.026):
        k.tube([(x, 0, z), (x, -long, z), (x, -long - 0.005, z + 0.012)], 0.0023, "lib_steel", seg=5)
    scie(k, (-0.44, -0.016, 0.43), (0, -3, 0))
    crochet(-0.495, 0.53, 0.034)
    crochet(-0.1, 0.4415)
    marteau(k, (-0.49, -0.026, 0.325))
    for dx in (-0.016, 0.016):
        crochet(-0.49 + dx, 0.31, 0.034)
    for x, c, bec in ((-0.385, "#a8453a", 0.046), (-0.3, "#3f6a8c", 0.06)):
        pince(k, (x, -0.014, 0.3), c, bec=bec)
        crochet(x, 0.285)
    for i, s in enumerate((0.024, 0.021, 0.018, 0.015, 0.012, 0.01)):
        x = -0.215 + 0.052 * i - 0.0012 * i * i
        cle_mixte(k, (x, -0.007, 0.345), s)
        crochet(x, 0.345 - 0.32 * s, 0.018)
    niveau(k, (0.31, -0.019, 0.49), 0.46)
    for x in (0.16, 0.46):
        crochet(x, 0.486, 0.032)
    k.box((0.31, 0.04, 0.012), (0.39, -0.02, 0.315), "lib_oak", r=0.0015, seg=1)      # râtelier à tournevis
    for i, (c, l, g) in enumerate((("#a8453a", 0.13, 1.1), ("#a8453a", 0.11, 1.0), ("#a8453a", 0.09, 0.9), ("#3f6a8c", 0.12, 1.05), ("#3f6a8c", 0.09, 0.9), ("#c39a3a", 0.07, 0.8))):
        tournevis(k, (0.265 + 0.05 * i, -0.022, 0.3275), c, long=l, gros=g)
    k.box((0.52, 0.085, 0.012), (0.3, -0.0425, 0.045), "lib_oak", r=0.0015, seg=1)       # tablette et visserie
    for i, (c, hb, p) in enumerate((("#d5d7d8", 0.085, 0.7), ("#c9a35e", 0.085, 0.55), ("#8d9195", 0.085, 0.8), ("#d5d7d8", 0.062, 0.6), ("#c9a35e", 0.062, 0.75))):
        bocal_vis(k, (0.09 + 0.077 * i, -0.044, 0.0572), hb, 0.0315, c, p)
    k.lathe([(0.027, 0), (0.046, 0), (0.046, 0.026), (0.027, 0.026), (0.027, 0)], (0.5, -0.044, 0.0572), "lib_accent", 26, color="#c9b27c")      # rouleaux de ruban adhésif
    k.lathe([(0.027, 0), (0.04, 0), (0.04, 0.022), (0.027, 0.022), (0.027, 0)], (0.501, -0.043, 0.0836), "lib_plastic_dark", 26)


def etau(k, at):
    """Étau d'établi, mors vers -Y ; origine au milieu de la semelle."""
    debut = len(k.parts)
    k.lathe([(0, 0), (0.068, 0), (0.07, 0.003), (0.07, 0.009), (0.05, 0.017), (0.045, 0.034), (0, 0.034)], (0, 0, 0), "tint_lacquer", 28)
    for a in (45, 135, 225, 315):
        k.cyl(0.0085, 0.0085, 0.0065, (0.058 * math.cos(math.radians(a)), 0.058 * math.sin(math.radians(a)), 0.0085), "lib_steel", seg=6, bevel=0.0008)
    k.box((0.082, 0.13, 0.052), (0, 0.004, 0.03), "tint_lacquer", r=0.012)
    k.box((0.062, 0.052, 0.022), (0, 0.045, 0.074), "lib_steel", r=0.004)
    for y, z0, y_mors in ((-0.045, 0.05, -0.066), (-0.128, 0.034, -0.107)):              # mors fixe, mors mobile
        k.box((0.128, 0.034, 0.126 - z0), (0, y, z0), "tint_lacquer", r=0.008)
        k.box((0.124, 0.0085, 0.027), (0, y_mors, 0.0995), "lib_steel", r=0.0012, seg=1)
    k.box((0.044, 0.12, 0.034), (0, -0.085, 0.036), "lib_steel", r=0.004, seg=1, color="#a9adb0")
    k.cyl(0.0115, 0.0115, 0.075, (0, -0.14, 0.053), "lib_steel", seg=14, rot=(90, 0, 0))
    k.cyl(0.0185, 0.0165, 0.026, (0, -0.196, 0.053), "lib_steel", seg=16, rot=(90, 0, 0), bevel=0.004)
    k.tube([(-0.052, -0.209, 0.115), (0.036, -0.209, 0.01)], 0.0055, "lib_steel", seg=8)
    for x, z in ((-0.052, 0.106), (0.036, 0.001)):
        k.sphere(0.0092, (x, -0.209, z), "lib_steel", sub=2)
    k.group(debut, at)


@piece("etabli", "Établi avec étau 140", "utility", "utility", variants=PEINTURES, tags=["garage", "atelier", "établi", "étau", "bricolage", "bois"], budget=7000)
def etabli(k):
    w, d, h = 1.4, 0.65, 0.88
    tons = ("#fff4e4", "#f0dcc0", "#fbeeda", "#e9d5b8", "#fff8ec")
    for i, c in enumerate(tons):                             # plateau épais en madriers
        k.box((w, d / 5 - 0.0012, 0.052), (0, (i - 2) * d / 5, h - 0.052), "lib_pine", r=0.0025, seg=1, color=c)
    xp, yp = w / 2 - 0.1, d / 2 - 0.075
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((0.08, 0.08, h - 0.0525), (sx * xp, sy * yp, 0), "lib_pine", r=0.004, seg=1)
        for z, e in ((h - 0.155, 0.1), (0.16, 0.08)):
            k.box((0.03, 2 * yp - 0.081, e), (sx * xp, 0, z), "lib_pine", r=0.002, seg=1, color=tons[1])
    k.box((2 * xp - 0.081, 0.03, 0.1), (0, yp, h - 0.155), "lib_pine", r=0.002, seg=1, color=tons[3])
    for sy in (-1, 1):
        k.box((2 * xp - 0.081, 0.03, 0.08), (0, sy * yp, 0.16), "lib_pine", r=0.002, seg=1, color=tons[3])
    for i in range(5):
        k.box((2 * xp - 0.01, 0.09, 0.018), (0, (i - 2) * 0.098, 0.2405), "lib_pine", r=0.0018, seg=1, color=tons[(i * 2 + 1) % 5])
    # tiroir à droite du devant, traverse à gauche
    xt, lt = 0.24, 0.52
    k.box((2 * xp - 0.081 - lt - 0.045, 0.03, 0.1), (-xp + 0.0405 + (2 * xp - 0.081 - lt - 0.045) / 2, -yp, h - 0.155), "lib_pine", r=0.002, seg=1, color=tons[1])
    k.box((0.024, 0.4, 0.1), (xt - lt / 2 - 0.021, -yp + 0.18, h - 0.155), "lib_pine", r=0.001, seg=1)
    k.front(lt - 0.006, 0.108, (xt - 0.003, -yp - 0.017, h - 0.163), "tint_lacquer", t=0.02)
    k.box((lt - 0.03, 0.4, 0.085), (xt - 0.003, -yp + 0.206, h - 0.157), "lib_pine", r=0, color=tons[3])
    k.handle((xt, -yp - 0.017, h - 0.108), "lib_steel", length=0.16)
    # dessus : étau, planche en cours, marteau, équerre, crayon
    etau(k, (-w / 2 + 0.17, -d / 2 + 0.105, h))
    k.box((0.52, 0.145, 0.022), (0.16, 0.13, h + 0.0002), "lib_oak", r=0.0018, seg=1, rot=(0, 0, 7))
    k.box((0.17, 0.028, 0.02), (0.115, 0.128, h + 0.0225), "lib_oak", r=0.0015, seg=1, rot=(0, 0, 97), color="#a8785a")
    k.box((0.25, 0.036, 0.0015), (0.225, 0.055, h + 0.0225), "lib_steel", r=0, rot=(0, 0, 7))
    marteau(k, (0.6, -0.07, h + 0.0142), (-90, 0, -58))
    k.tube([(0.02, -0.17, h + 0.0038), (0.185, -0.145, h + 0.0038)], 0.0038, "lib_accent", seg=6, color="#d0a13c")
    k.lathe([(0, 0), (0.0036, 0), (0.0008, 0.014), (0, 0.0145)], (0.185, -0.145, h + 0.0038), "lib_pine", 6, rot=vers((0.165, 0.025, 0)))
    # dessous : pots et caisse
    pot_peinture(k, (0.36, 0.02, 0.259), 0.088, 0.19, "#7f9183")
    pot_peinture(k, (0.17, 0.07, 0.259), 0.052, 0.11, "#b77452")
    bac(k, (-0.27, 0.0, 0.259), 0.44, 0.33, 0.2, "#7c8084", "#3f4245")
    k.surface(h)


# --------------------------------------------------------------------------- rangement

def bac(k, at, w, d, h, color, couvercle):
    """Bac de rangement en plastique et son couvercle à rebord."""
    x, y, z = at
    k.loft([at_z(rounded_rect(a, b, 0.035, 3), z + e, x, y) for a, b, e in ((w * 0.84, d * 0.82, 0), (w * 0.86, d * 0.84, 0.006), (w * 0.95, d * 0.94, h - 0.035), (w * 0.985, d * 0.98, h - 0.033), (w * 0.985, d * 0.98, h - 0.018))], "lib_plastic", color=color)
    k.loft([at_z(rounded_rect(a, b, 0.038, 3), z + e, x, y) for a, b, e in ((w, d, h - 0.022), (w, d, h - 0.006), (w - 0.012, d - 0.012, h), (w - 0.05, d - 0.05, h), (w - 0.062, d - 0.062, h - 0.006))], "lib_plastic", color=couvercle)
    for s in (-1, 1):                                        # nervures et poignées
        k.box((w * 0.13, 0.016, 0.034), (x + s * w * 0.27, y - d * 0.468, z + h - 0.07), "lib_plastic", r=0.004, seg=1, color=color)
        k.box((0.016, d * 0.34, 0.034), (x + s * w * 0.478, y, z + h - 0.055), "lib_plastic", r=0.005, seg=1, color=couvercle)


def pot_peinture(k, at, r, h, color, coulure=True):
    """Pot de peinture métallique, étiquette de couleur, anse retombée devant."""
    x, y, z = at
    k.lathe([(r, 0), (r, 0.004), (r - 0.002, 0.007), (r - 0.002, h - 0.007), (r, h - 0.005), (r, h), (r - 0.008, h), (r - 0.009, h - 0.005), (0, h - 0.005)], at, "lib_steel", 20)
    k.lathe([(r - 0.0014, h * 0.2), (r - 0.0014, h * 0.78)], at, "lib_accent", 20, color=color)
    k.lathe([(r - 0.0009, h * 0.36), (r - 0.0009, h * 0.6)], at, "lib_accent", 20, color="#f3f0e6")
    k.tube([(x + r * math.cos(a), y + (r + 0.004) * math.sin(a), z + h * 0.8 + h * 0.42 * math.sin(a)) for a in [math.pi + math.pi * i / 10 for i in range(11)]], 0.0016, "lib_steel", seg=5)
    if coulure:
        for a, l, e in ((-1.9, 0.34, 0.007), (-1.25, 0.2, 0.005)):
            k.box((e, 0.0016, h * l), (x + (r - 0.0006) * math.cos(a), y + (r - 0.0006) * math.sin(a), z + h * (0.985 - l)), "lib_accent", r=0.0006, seg=1, rot=(0, 0, math.degrees(a) + 90), color=color)


def carton(k, at, w, d, h, cap=0.0, ouvert=False, ton="#ffffff"):
    """Carton de déménagement : ruban adhésif, fente des rabats, poignée découpée, flèches. ouvert = rabats dressés."""
    debut = len(k.parts)
    e, ruban = 0.004, "#cdb48a"
    if ouvert:
        for s in (-1, 1):
            k.box((w, e, h), (0, s * (d - e) / 2, 0), "lib_cardboard", r=0.001, seg=1, color=ton)
            k.box((e, d - 2 * e, h), (s * (w - e) / 2, 0, 0), "lib_cardboard", r=0.001, seg=1, color=ton)
            for ax, long, larg, ouv in ((0, w - 0.004, d / 2 - 0.004, 118 if s < 0 else 97), (1, d - 0.012, d / 2 - 0.02, 128 if s < 0 else 112)):
                n = len(k.parts)                             # rabat : charnière sur l'arête haute
                k.box((long, e * 0.8, larg), (0, 0, 0.001), "lib_cardboard", r=0.0008, seg=1, color="#f4e6d2")
                k.group(n, (0, -(d if ax == 0 else w) / 2 + e / 2, h - 0.001), (ouv - 90, 0, 0))
                k.group(n, (0, 0, 0), (0, 0, (0 if s < 0 else 180) + (90 if ax else 0)))
        k.box((w - 0.01, d - 0.01, e), (0, 0, 0), "lib_cardboard", r=0)
    else:
        boite = k.box((w, d, h), (0, 0, 0), "lib_cardboard", r=0.003, seg=1, color=ton)
        boite.name = "carton"
        k.box((w - 0.004, 0.0022, 0.0006), (0, 0, h - 0.0001), "lib_plastic_dark", r=0, color="#8a7a66")
        k.box((w + 0.0012, 0.05, 0.0007), (0, 0.001, h + 0.0002), "lib_plastic", r=0, color=ruban)
        for s in (-1, 1):
            k.box((0.0007, 0.05, 0.075), (s * (w / 2 + 0.0002), 0.001, h - 0.0745), "lib_plastic", r=0, color=ruban)
    for s in (-1, 1):                                        # poignées découpées sur les petits côtés
        k.prism([(p[0], p[1]) for p in oval(0.085, 0.026, 16, 3.5)], 0.0006, (s * (w / 2 - 0.0002), 0, h * 0.62), "lib_plastic_dark", r=0, rot=(90, 0, 90 * s), color="#6a5138")
    fleche = [(-0.004, 0), (0.004, 0), (0.004, 0.028), (0.0115, 0.028), (0, 0.044), (-0.0115, 0.028), (-0.004, 0.028)]
    for dx in (0, 0.03):
        k.prism(fleche, 0.0006, (w / 2 - 0.075 + dx, -d / 2 + 0.0002, h * 0.12), "lib_plastic_dark", r=0, rot=(90, 0, 0), color="#7a5e42")
    k.box((0.075, 0.0006, 0.0025), (w / 2 - 0.06, -d / 2 - 0.0002, h * 0.12 - 0.008), "lib_plastic_dark", r=0, color="#7a5e42")
    k.group(debut, at, (0, 0, cap))


@piece("etagere_metal", "Étagère métallique garnie 90", "utility", "shelf", variants=[("galva", "Galvanisé", "#8f979b"), ("noir", "Noir", "#2b2d2f"), ("bleu", "Bleu", "#43607a")],
       tags=["garage", "atelier", "étagère", "rangement", "cave", "cartons", "peinture"], budget=8000)
def etagere_metal(k):
    w, d, h = 0.9, 0.4, 1.8
    niveaux = [0.06, 0.5, 0.93, 1.35, h - 0.045]
    aile, ep = 0.034, 0.002
    trous = [(0, 0.03 + 0.05 * i) for i in range(36)]
    for sx in (-1, 1):
        for sy in (-1, 1):                                   # cornières perforées
            k.prism([(0, 0), (-sx * aile, 0), (-sx * aile, -sy * ep), (-sx * ep, -sy * ep), (-sx * ep, -sy * aile), (0, -sy * aile)], h, (sx * w / 2, sy * d / 2, 0), "tint_zinc", r=0)
            if sy < 0:
                pastilles(k, trous, 0.0056, "lib_plastic_dark", (sx * (w / 2 - aile / 2), -d / 2 - 0.0008, 0), rot=(90, 0, 0), n=4)
            pastilles(k, trous, 0.0056, "lib_plastic_dark", (sx * (w / 2 + 0.0008), sy * (d / 2 - aile / 2), 0), rot=(90, 0, 90 * sx), n=4)
            k.box((aile + 0.004, aile + 0.004, 0.012), (sx * (w / 2 - aile / 2), sy * (d / 2 - aile / 2), 0), "lib_plastic_dark", r=0)
    for z in niveaux:                                        # longerons, traverses et panneau d'aggloméré
        for s in (-1, 1):
            k.box((w - 2 * ep - 0.002, 0.012, 0.045), (0, s * (d / 2 - ep - 0.0065), z - 0.012), "tint_zinc", r=0.0015 * (s < 0), seg=1)
            k.box((0.012, d - 0.04, 0.045), (s * (w / 2 - ep - 0.0065), 0, z - 0.012), "tint_zinc", r=0)
        k.box((w - 0.034, d - 0.034, 0.012), (0, 0, z + 0.0125), "lib_cardboard", r=0, color="#fff1dc")
    hauts = [z + 0.0247 for z in niveaux[:-1]] + [h + 0.0002 - 0.0205]
    bac(k, (-0.215, -0.005, hauts[0]), 0.4, 0.335, 0.26, "#9aa1a5", "#4a4e52")
    bac(k, (0.21, -0.005, hauts[0]), 0.4, 0.335, 0.31, "#b9bdbd", "#56697a")
    carton(k, (-0.19, 0.0, hauts[1]), 0.42, 0.31, 0.3, cap=1.5)
    carton(k, (0.22, 0.005, hauts[1]), 0.33, 0.28, 0.2, cap=-3, ton="#f1e2cc")
    carton(k, (0.225, 0.01, hauts[1] + 0.2012), 0.29, 0.25, 0.14, cap=4, ton="#fff6ea")
    for x, y, r, hp, c in ((-0.33, 0.03, 0.09, 0.2, "#e9e4d4"), (-0.13, 0.04, 0.09, 0.2, "#7f9183"), (0.045, -0.02, 0.055, 0.12, "#b77452"), (0.175, 0.03, 0.055, 0.12, "#5f7a90")):
        pot_peinture(k, (x, y, hauts[2]), r, hp, c)
    pot_peinture(k, (-0.325, 0.03, hauts[2] + 0.2002), 0.055, 0.12, "#c9a34e", coulure=False)
    mallette(k, (0.335, -0.01, hauts[2]), 0.115, 0.3, 0.27, "#5c6b60")
    coffre(k, (-0.18, 0.0, hauts[3]), 0.44, 0.21, 0.2, "#94463a")
    for i, (c, hb) in enumerate((("#dcd6c6", 0.12), ("#a9b3a6", 0.12), ("#c08a6a", 0.1))):
        k.lathe([(0.041, 0), (0.042, 0.002), (0.042, hb)], (0.13 + 0.095 * i, 0.02 - 0.03 * (i % 2), hauts[3]), "lib_accent", 18, color=c)
        k.lathe([(0.043, 0), (0.043, 0.017), (0.04, 0.02), (0, 0.02)], (0.13 + 0.095 * i, 0.02 - 0.03 * (i % 2), hauts[3] + hb), "lib_plastic_dark", 18)


def mallette(k, at, w, d, h, color):
    """Mallette de perceuse posée sur chant : deux coques, fermoirs, poignée."""
    x, y, z = at
    for s in (-1, 1):
        k.box((w / 2 - 0.001, d, h), (x + s * w / 4, y, z), "lib_plastic", r=0.012, seg=2, color=color)
    for dy in (-0.09, 0.09):
        k.box((0.05, 0.034, 0.012), (x, y + dy, z + h - 0.006), "lib_plastic_dark", r=0.003, seg=1)
    k.tube([(x, y - 0.055, z + h - 0.004), (x, y - 0.05, z + h + 0.026), (x, y + 0.05, z + h + 0.026), (x, y + 0.055, z + h - 0.004)], 0.0085, "lib_plastic_dark", seg=8)
    k.box((w * 0.55, 0.0016, h * 0.3), (x, y - d / 2 - 0.0004, z + h * 0.38), "lib_accent", r=0, color="#d9d3c2")


@piece("cartons", "Pile de 3 cartons", "utility", "utility", tags=["cartons", "déménagement", "garage", "cave", "rangement"])
def cartons(k):
    carton(k, (0, 0, 0), 0.6, 0.4, 0.4, cap=-2)
    carton(k, (-0.025, 0.012, 0.4014), 0.5, 0.36, 0.3, cap=5, ton="#f3e4cf")
    z = 0.7028
    carton(k, (0.02, -0.004, z), 0.4, 0.3, 0.24, cap=-8, ouvert=True)
    debut = len(k.parts)                                     # contenu : livres et papier froissé
    for i, (c, lx, ly, e) in enumerate((("#7f9183", 0.2, 0.15, 0.03), ("#b77452", 0.19, 0.14, 0.024), ("#e9e0cb", 0.21, 0.15, 0.034), ("#56697a", 0.18, 0.13, 0.026))):
        hz = 0.125 + (0, 0.031, 0.0555, 0.09)[i]
        k.box((lx, ly, e), (-0.07, 0.045 - 0.004 * i, hz), "lib_paper", r=0.002, seg=1, rot=(0, 0, (4, -3, 7, 1)[i]), color=c)
        k.box((lx - 0.004, 0.002, e - 0.006), (-0.07 + 0.0012 * (4, -3, 7, 1)[i], 0.045 - 0.004 * i - ly / 2 - 0.0004, hz + 0.003), "lib_paper", r=0, rot=(0, 0, (4, -3, 7, 1)[i]), color="#f5efe0")
    k.box((0.386, 0.286, 0.004), (0, 0, 0.12), "lib_cardboard", r=0)
    for x, y, r in ((0.105, -0.055, 0.066), (0.115, 0.06, 0.06), (-0.1, -0.085, 0.042), (0.015, -0.085, 0.043)):
        boule = k.sphere(r, (x, y, 0.118), "lib_paper", scale=(1, 0.95, 1.15), sub=3, color="#f3eee2")
        k.rumple(boule, r * 0.4, r * 0.7)
        k.rumple(boule, r * 0.22, r * 0.2)
        boule.data.shade_flat()                              # plis nets du papier froissé
    k.group(debut, (0.02, -0.004, z), (0, 0, -8))


def coffre(k, at, w, d, h, color=None, mat=None):
    """Caisse à outils en tôle : deux couvercles, compas de charnière, deux anses. mat = matériau recolorable du corps."""
    debut = len(k.parts)
    m, c = (mat, None) if mat else ("lib_accent", color)
    e = 0.0022
    zc, zt = h * 0.46, h * 0.7
    k.box((w, d, zc), (0, 0, 0.006), m, r=0.006, color=c)
    k.box((w - 0.004, d - 0.004, zt - zc - 0.003), (0, 0, zc + 0.0075), m, r=0.004, seg=1, color=c)
    for s in (-1, 1):                                        # couvercles à deux pans qui se rejoignent au milieu
        profil = [(s * e / 2, zt + 0.007), (s * d / 2, zt + 0.007), (s * d / 2, zt + 0.022), (s * (d / 2 - 0.03), h - 0.006), (s * (d / 2 - 0.045), h), (s * e / 2, h)]
        k.prism(profil[::s], w + 0.003, (-(w + 0.003) / 2, 0, 0), m, r=0.0018, rot=(90, 0, 90), color=c)
        for sx in (-1, 1):                                   # compas en feuillard et rivets
            x = sx * (w / 2 + 0.0028)
            for (y0, z0), (y1, z1) in (((s * d * 0.12, zc * 0.55), (s * d * 0.36, zt + 0.02)), ((s * d * 0.33, zc * 0.55), (s * d * 0.12, zt + 0.02))):
                k.box((0.0022, 0.012, math.hypot(y1 - y0, z1 - z0) + 0.012), (x, y0 - (y1 - y0) * 0.05, z0 - 0.006), "lib_steel", r=0.0008, seg=1, rot=(-math.degrees(math.atan2(y1 - y0, z1 - z0)), 0, 0))
                for y, z in ((y0, z0), (y1, z1)):
                    k.lathe([(0.0042, 0), (0.0036, 0.003), (0, 0.0034)], (x + sx * 0.0004, y, z), "lib_steel", 8, rot=(0, 90 * sx, 0))
        coude = [(0.27, 0.013, -0.002), (0.27, 0.016, 0.028), (0.258, 0.0135, 0.041), (0.22, 0.011, 0.048)]
        k.tube([(-w * a, s * b, h + c) for a, b, c in coude] + [(w * a, s * b, h + c) for a, b, c in coude[::-1]], 0.0052, "lib_steel", seg=8)
        k.tube([(-w * 0.13, s * 0.011, h + 0.048), (w * 0.13, s * 0.011, h + 0.048)], 0.0088, "lib_plastic_dark", seg=10)
        for x in (-w / 2 + 0.03, w / 2 - 0.03):
            k.box((0.03, 0.03, 0.007), (x, s * (d / 2 - 0.03), 0), "lib_plastic_dark", r=0.001, seg=1)
    k.group(debut, at)


@piece("caisse_outils", "Caisse à outils métal", "utility", "utility", variants=[PEINTURES[1], PEINTURES[0], PEINTURES[2], PEINTURES[3]], tags=["garage", "atelier", "outils", "caisse", "bricolage"])
def caisse_outils(k):
    coffre(k, (0, 0, 0), 0.46, 0.22, 0.215, mat="tint_lacquer")


@piece("escabeau", "Escabeau 4 marches", "utility", "utility", variants=[("blanc", "Blanc", "#ecebe6"), ("noir", "Noir", "#2b2d2f"), ("vert", "Vert sauge", "#93a08a")],
       tags=["garage", "escabeau", "échelle", "bricolage", "buanderie", "jardin"])
def escabeau(k):
    pas, zs = 0.235, [0.235, 0.47, 0.705, 0.94]
    bas, haut = Vector((0.235, -0.42, 0.012)), Vector((0.19, 0.045, 0.96))

    def montant(z, s=1):                                     # point du montant avant à la hauteur z
        p = bas.lerp(haut, (z - bas.z) / (haut.z - bas.z))
        return Vector((s * p.x, p.y, z))
    for s in (-1, 1):
        k.tube([montant(0.012, s), montant(0.95, s)], 0.0135, "tint_lacquer", seg=12)
        k.tube([(s * 0.236, 0.36, 0.012), (s * 0.196, 0.075, 0.93)], 0.0125, "tint_lacquer", seg=12)
        k.box((0.004, 0.075, 0.05), (s * 0.205, 0.062, 0.905), "lib_steel", r=0.001, seg=1)
        for y in (0.04, 0.084):
            k.cyl(0.006, 0.006, 0.006, (s * 0.206, y, 0.93), "lib_steel", seg=8, rot=(0, 90 * s, 0), bevel=0.001)
        for p in (montant(0, s), Vector((s * 0.2365, 0.364, 0))):
            k.cyl(0.019, 0.0165, 0.04, (p.x, p.y, 0), "lib_rubber", seg=14, bevel=0.003)
        a, b = montant(0.5, s), Vector((s * 0.218, 0.227, 0.44))                         # compas de sécurité
        k.tube([a, b], 0.0042, "lib_steel", seg=6)
    for z in (0.26, 0.6):
        f = (z - 0.012) / 0.918
        x, y = 0.236 - 0.04 * f, 0.36 - 0.285 * f
        k.tube([(-x, y, z), (x, y, z)], 0.0085, "tint_lacquer", seg=8)
    for i, z in enumerate(zs):                               # marches : tôle pliée, tapis strié
        p = montant(z)
        prof, y = (0.225, p.y + 0.015) if i == 3 else (0.135, p.y + 0.012)
        lg = 2 * p.x - 0.02
        k.box((lg, prof, 0.03), (0, y, z - 0.032), "tint_lacquer", r=0.006, seg=2)
        k.box((lg - 0.024, prof - 0.022, 0.004), (0, y, z - 0.0025), "lib_rubber", r=0.001, seg=1)
        for j in range(int((prof - 0.04) / 0.016)):
            k.box((lg - 0.034, 0.0055, 0.0018), (0, y - prof / 2 + 0.024 + 0.016 * j, z + 0.0012), "lib_rubber", r=0)
    x = haut.x - 0.004                                       # garde-corps
    k.tube([(-x, 0.05, 0.93), (-x + 0.006, 0.08, 1.3), (-x + 0.05, 0.088, 1.4), (x - 0.05, 0.088, 1.4), (x - 0.006, 0.08, 1.3), (x, 0.05, 0.93)], 0.0125, "tint_lacquer", seg=12, smooth=0.03)
    k.tube([(-0.09, 0.088, 1.4), (0.09, 0.088, 1.4)], 0.0165, "lib_rubber", seg=12)


def roue(k, at, r, l, cote, moyeu="#9a9d9f"):
    """Petite roue pleine, axe selon x ; cote = +1 ou -1, côté de l'enjoliveur."""
    x, y, z = at
    e, m = l / 0.048, r / 0.1
    profil = [(0, -0.024), (0.094, -0.024), (0.1, -0.015), (0.1, 0.015), (0.094, 0.024), (0.076, 0.024), (0.07, 0.015), (0.036, 0.015), (0.032, 0.022), (0, 0.022)]
    k.lathe([(a * m, b * e) for a, b in profil], at, "lib_rubber", 24, rot=(0, 90 * cote, 0))
    k.lathe([(0.028 * m, 0), (0.028 * m, 0.004), (0.025 * m, 0.006), (0, 0.007)], (x + cote * 0.021 * e, y, z), "lib_accent", 14, rot=(0, 90 * cote, 0), color=moyeu)


@piece("poubelles", "Deux conteneurs à roulettes", "utility", "utility", tags=["poubelle", "conteneur", "tri", "garage", "extérieur"], budget=6000)
def poubelles(k):
    for x, cap, couvercle in ((-0.27, 2, "#4b5a4c"), (0.27, -3, "#c5a13a")):
        debut = len(k.parts)
        k.loft([at_z(rounded_rect(a, b, r, 4), z, 0, dy) for a, b, r, z, dy in ((0.33, 0.34, 0.05, 0.022, 0.025), (0.345, 0.355, 0.05, 0.03, 0.025), (0.375, 0.4, 0.05, 0.3, 0.012), (0.425, 0.46, 0.045, 0.8, -0.005), (0.43, 0.465, 0.045, 0.805, -0.005),
                                                                              (0.452, 0.492, 0.05, 0.81, -0.005), (0.456, 0.496, 0.05, 0.845, -0.005))], "lib_plastic_dark", color="#dfe4e6")
        k.loft([at_z(rounded_rect(a, b, r, 4), z, 0, dy) for a, b, r, z, dy in ((0.466, 0.512, 0.052, 0.842, -0.01), (0.47, 0.518, 0.052, 0.852, -0.01), (0.462, 0.51, 0.055, 0.872, -0.008), (0.41, 0.455, 0.06, 0.895, 0.0), (0.3, 0.34, 0.08, 0.905, 0.005))],
               "lib_accent", color=couvercle)
        k.box((0.2, 0.03, 0.02), (0, -0.273, 0.846), "lib_accent", r=0.006, color=couvercle)       # prise du couvercle
        for s in (-1, 1):
            k.box((0.045, 0.05, 0.035), (s * 0.15, 0.262, 0.83), "lib_plastic_dark", r=0.006, seg=1, color="#dfe4e6")
            k.box((0.03, 0.014, 0.4), (s * 0.115, -0.2085, 0.36), "lib_plastic_dark", r=0.004, seg=1, rot=(3.5, 0, 0), color="#dfe4e6")
            roue(k, (s * 0.205, 0.205, 0.1), 0.1, 0.048, s)
        k.tube([(-0.2, 0.205, 0.1), (0.2, 0.205, 0.1)], 0.009, "lib_steel", seg=8)
        k.tube([(-0.17, 0.292, 0.852), (0.17, 0.292, 0.852)], 0.0135, "lib_plastic_dark", seg=12, color="#dfe4e6")
        k.box((0.1, 0.001, 0.07), (0, -0.2105, 0.62), "lib_paper", r=0, rot=(3.5, 0, 0), color="#eeeade")
        for i in range(3):
            k.box((0.075 - 0.02 * (i == 2), 0.001, 0.006), (-0.008 * (i == 2), -0.2108 + 0.0013 * i * -0.6, 0.67 - 0.018 * i), "lib_plastic_dark", r=0, rot=(3.5, 0, 0))
        k.group(debut, (x, 0, 0), (0, 0, cap))


# --------------------------------------------------------------------------- vélo (roule vers +x, chaîne côté -Y)

RAYON, AVANT = 0.345, 1.05                                    # rayon de roue, abscisse du moyeu avant
PEDALIER, HAUT_SELLE = Vector((0.435, 0, 0.28)), Vector((0.2888, 0, 0.758))
TUBE_SELLE = (HAUT_SELLE - PEDALIER).normalized()


def direction(t, avance=0.0, y=0.0):
    """Point de l'axe de direction, à t mètres au-dessus du moyeu ; avance = décalage de la fourche vers l'avant."""
    return Vector((1.00745 - 0.3256 * t + 0.9455 * avance, y, 0.3303 + 0.9455 * t + 0.3256 * avance))


def cercle(x, r, a, y=0.0):
    """Point à l'angle a (degrés) et au rayon r autour du moyeu d'abscisse x."""
    return x + r * math.cos(math.radians(a)), y, RAYON + r * math.sin(math.radians(a))


def cadre_velo(k):
    cadre, chrome = "tint_lacquer", "lib_chrome"
    bas, haut, dos = direction(0.43), direction(0.515), Vector((0.2937, 0, 0.742))
    for a, b, r in ((PEDALIER, HAUT_SELLE, 0.0145), (PEDALIER, bas, 0.0165), (dos, haut, 0.0135), (direction(0.402), direction(0.54), 0.0172)):
        k.tube([a, b], r, cadre, seg=12)
    for a, b, r in ((dos, haut, 0.0152), (haut, dos, 0.0152), (bas, PEDALIER, 0.0182), (HAUT_SELLE, PEDALIER, 0.0165)):       # raccords brasés
        k.tube([a, a + (b - a).normalized() * 0.042], r, cadre, seg=10)
    k.cyl(0.0205, 0.0205, 0.074, (PEDALIER.x, 0.037, PEDALIER.z), cadre, seg=16, rot=(90, 0, 0))
    k.tube([direction(0.39, y=-0.0475), direction(0.39, y=0.0475)], 0.0145, cadre, seg=10)
    for a, b in ((0.396, 0.408), (0.532, 0.548)):              # jeu de direction
        k.tube([direction(a), direction(b)], 0.0205, chrome, seg=14)
    for s in (-1, 1):                                        # haubans, bases, pattes, fourreaux
        k.tube([(0.287, s * 0.015, 0.742), (0.245, s * 0.034, 0.686), (0.004, s * 0.0625, 0.352)], 0.0075, cadre, seg=8)
        k.tube([(0.418, s * 0.024, 0.284), (0.345, s * 0.036, 0.296), (0.004, s * 0.0625, 0.343)], 0.0085, cadre, seg=8)
        k.box((0.034, 0.005, 0.044), (0, s * 0.0625, 0.323), cadre, r=0.0015, seg=1)
        k.taper([direction(0.39, y=s * 0.0405), direction(0.25, y=s * 0.043), direction(0.13, 0.002, s * 0.046), direction(0.06, 0.014, s * 0.0495), direction(0, 0.045, s * 0.0525)], 0.0125, 0.0075, cadre, step=0.045, seg=8)
        for x, y in ((0, 0.065), (AVANT, 0.056)):
            k.cyl(0.0085, 0.0085, 0.011, (x, s * y, RAYON), chrome, seg=6, rot=(-90 * s, 0, 0), bevel=0)


def roue_velo(k, x, large):
    """Pneu, jante, moyeu et 32 rayons croisés ; large = demi-largeur du moyeu."""
    n = 42
    k.tube([cercle(x, 0.3275, 360 * i / n) for i in range(n)], 0.0175, "lib_rubber", seg=7, closed=True)
    k.lathe([(0.2975, -0.0125), (0.313, -0.0125), (0.313, 0.0125), (0.2975, 0.0125), (0.2975, -0.0125)], (x, 0, RAYON), "lib_chrome", n, rot=(90, 0, 0), color="#d9dcde")
    k.lathe([(0.005, -large), (0.005, -0.034), (0.0235, -0.0305), (0.0235, -0.0275), (0.013, -0.023), (0.013, 0.023), (0.0235, 0.0275), (0.0235, 0.0305), (0.005, 0.034), (0.005, large)], (x, 0, RAYON), "lib_chrome", 10, rot=(90, 0, 0))
    for j in range(32):
        phi, s = 11.25 * j, 1 if j % 2 else -1
        k.tube([cercle(x, 0.0215, phi + (67.5 if (j // 2) % 2 else -67.5), s * 0.029), cercle(x, 0.297, phi, s * 0.003)], 0.0011, "lib_chrome", seg=3)
    k.box((0.044, 0.007, 0.018), cercle(x, 0.19, 68), "lib_accent", r=0.002, seg=1, rot=(0, 22, 0), color="#d58a35")          # catadioptre


def transmission(k):
    chrome, xp, zp = "lib_chrome", PEDALIER.x, PEDALIER.z

    def plateau(r, a, y=0.0):
        return xp + r * math.cos(math.radians(a)), y, zp + r * math.sin(math.radians(a))
    k.tube([cercle(0, 0.0365, a, -0.048) for a in range(95, 266, 24)] + [plateau(0.0835, a, -0.048) for a in range(255, 446, 17)], 0.0033, chrome, seg=4, closed=True, color="#7f8386")
    k.lathe([(0.066, -0.0013), (0.0815, -0.0013), (0.0815, 0.0013), (0.066, 0.0013), (0.066, -0.0013)], (xp, -0.048, zp), chrome, 28, rot=(90, 0, 0))
    k.cyl(0.035, 0.035, 0.0025, (0, -0.0467, RAYON), chrome, seg=18, rot=(90, 0, 0), bevel=0, color="#8b8f92")
    for i in range(5):
        a = 90 - (20 + 72 * i)
        k.box((0.014, 0.0035, 0.055), plateau(0.014, 90 - a, -0.0485), chrome, r=0, rot=(0, a, 0))
    carter = [(-0.012, 0.3905), (0.425, 0.3775)] + [plateau(0.0965, a)[::2] for a in range(82, -28, -18)] + [plateau(0.067, a)[::2] for a in range(-26, 98, 20)] + [(-0.012, 0.3625)]
    k.prism(carter[::-1], 0.004, (0, -0.0545, 0), "tint_lacquer", r=0.0014, rot=(90, 0, 0))
    k.tube([(xp, -0.074, zp), (xp, 0.074, zp)], 0.0085, chrome, seg=10)
    for s, a in ((-1, -24), (1, 156)):                       # manivelles et pédales
        x, _, z = plateau(0.17, a)
        k.tube([(xp, s * 0.068, zp), plateau(0.05, a, s * 0.071), plateau(0.18, a, s * 0.077)], [0.0125, 0.0098, 0.0105], chrome, seg=8)
        k.tube([(x, s * 0.07, z), (x, s * 0.1, z)], 0.0055, chrome, seg=8)
        k.box((0.072, 0.082, 0.02), (x, s * 0.134, z - 0.01), "lib_rubber", r=0.004, seg=1)
        for dy in (-0.043, 0.043):
            k.box((0.077, 0.003, 0.024), (x, s * 0.134 + dy, z - 0.012), chrome, r=0)
        for dx in (-0.0365, 0.0365):
            k.box((0.003, 0.05, 0.011), (x + dx, s * 0.134, z - 0.0055), "lib_accent", r=0, color="#d58a35")


def guidon_selle(k):
    chrome, cuir = "lib_chrome", "lib_leather"
    demi = [(0.87, 0.06, 0.942), (0.862, 0.15, 0.955), (0.825, 0.235, 0.963), (0.75, 0.28, 0.955), (0.655, 0.292, 0.942)]
    k.tube([(x, -y, z) for x, y, z in demi[::-1]] + [(0.868, 0, 0.94)] + demi, 0.0111, chrome, seg=8, smooth=0.045)
    k.tube([direction(0.545), direction(0.625), (0.866, 0, 0.94)], 0.0118, chrome, seg=10, smooth=0.03)
    k.cyl(0.0172, 0.0172, 0.044, (0.868, 0.022, 0.94), chrome, seg=14, rot=(90, 0, 0))
    for s in (-1, 1):                                        # poignées, leviers, colliers
        k.tube([(0.772, s * 0.27, 0.9572), (0.74, s * 0.2825, 0.9537), (0.69, s * 0.2895, 0.947), (0.648, s * 0.2925, 0.941)], [0.0162, 0.0148, 0.0165, 0.017], cuir, seg=10)
        k.box((0.022, 0.024, 0.03), (0.797, s * 0.2565, 0.94), chrome, r=0.003, seg=1, rot=(0, 0, s * 35))
        k.taper([(0.803, s * 0.268, 0.95), (0.785, s * 0.293, 0.938), (0.725, s * 0.322, 0.926), (0.652, s * 0.329, 0.92)], 0.0052, 0.0042, chrome, step=0.035, seg=6)
    k.tube([(0.866, 0.13, 0.95), (0.868, 0.13, 0.972)], 0.006, chrome, seg=8)
    k.lathe([(0.0235, 0), (0.0228, 0.006), (0.0172, 0.0145), (0.007, 0.019), (0, 0.0195)], (0.868, 0.13, 0.971), chrome, 16)
    # selle à ressorts sur sa tige
    k.tube([HAUT_SELLE, HAUT_SELLE + TUBE_SELLE * 0.158], 0.0127, chrome, seg=10)
    k.tube([HAUT_SELLE - TUBE_SELLE * 0.003, HAUT_SELLE + TUBE_SELLE * 0.014], 0.0188, chrome, seg=12)
    k.cyl(0.0135, 0.0135, 0.052, (0.243, 0.026, 0.909), chrome, seg=10, rot=(90, 0, 0), bevel=0)
    k.loft([[(x, u, zc + v) for u, v in oval(2 * b, h, 14, 2.5)] for x, b, h, zc in ((0.112, 0.036, 0.02, 0.946), (0.118, 0.066, 0.036, 0.945), (0.145, 0.082, 0.047, 0.942), (0.19, 0.08, 0.048, 0.938), (0.235, 0.06, 0.046, 0.935),
           (0.285, 0.036, 0.042, 0.935), (0.34, 0.025, 0.037, 0.936), (0.375, 0.021, 0.031, 0.935), (0.39, 0.011, 0.017, 0.934))], cuir)
    for s in (-1, 1):
        k.tube([(0.13, s * 0.045, 0.902), (0.18, s * 0.024, 0.907), (0.29, s * 0.02, 0.907), (0.352, s * 0.008, 0.922)], 0.0035, chrome, seg=5)
        k.lathe([p for i in range(3) for p in ((0.0125, 0.002 + 0.01 * i), (0.0085, 0.007 + 0.01 * i))], (0.136, s * 0.045, 0.895), chrome, 8)


def equipement_velo(k):
    cadre, chrome = "tint_lacquer", "lib_chrome"
    for x, a0, a1 in ((0, -4, 196), (AVANT, 60, 208)):       # garde-boue galbés et tringles
        n = round((a1 - a0) / 8.5)
        k.sheet([[cercle(x, 0.367 + h, a0 + (a1 - a0) * i / n, y) for y, h in ((-0.0235, -0.006), (-0.0155, 0.0005), (0, 0.003), (0.0155, 0.0005), (0.0235, -0.006))] for i in range(n + 1)], cadre, thick=0.0012)
        for s in (-1, 1):
            for a in ((140, 184) if x == 0 else (196,)):
                k.tube([(x, s * (0.0685 if x == 0 else 0.0585), RAYON), cercle(x, 0.3625, a, s * 0.0245)], 0.0021, chrome, seg=5)
    for x, a in ((0, 62), (AVANT, 109)):                     # étriers de frein
        k.tube([cercle(x, r, a, y) for r, y in ((0.306, -0.021), (0.336, -0.034), (0.374, -0.032), (0.386, -0.014), (0.386, 0.014), (0.374, 0.032), (0.336, 0.034), (0.306, 0.021))], 0.0048, chrome, seg=6)
        for s in (-1, 1):
            k.box((0.046, 0.009, 0.011), cercle(x, 0.306, a, s * 0.0185), "lib_rubber", r=0, rot=(0, 90 - a, 0))
    # porte-bagages
    z = 0.752
    k.tube([(x - 0.055, y, z) for x, y in rounded_rect(0.4, 0.12, 0.03, 2)], 0.005, chrome, seg=6, closed=True)
    for y in (-0.022, 0.022):
        k.tube([(-0.25, y, z), (0.14, y, z)], 0.0034, chrome, seg=5)
    for x in (-0.15, 0.04):
        k.tube([(x, -0.06, z - 0.005), (x, 0.06, z - 0.005)], 0.0034, chrome, seg=5)
    for s in (-1, 1):
        k.tube([(-0.14, s * 0.06, z), (-0.085, s * 0.0705, 0.58), (-0.004, s * 0.0725, 0.36)], 0.0045, chrome, seg=6)
        k.tube([(0.02, s * 0.06, z), (0.004, s * 0.0725, 0.36)], 0.0045, chrome, seg=6)
        k.tube([(0.142, s * 0.04, z), (0.257, s * 0.036, 0.705)], 0.004, chrome, seg=5)
    # phare, feu arrière, béquille, câbles de frein
    k.lathe([(0, 0), (0.012, 0.002), (0.025, 0.014), (0.032, 0.036), (0.033, 0.045), (0.0295, 0.0455)], (0.905, 0, 0.772), chrome, 16, rot=(0, 90, 0))
    k.lathe([(0.0298, 0.043), (0.021, 0.049), (0, 0.0515)], (0.905, 0, 0.772), "lib_accent", 16, rot=(0, 90, 0), color="#efe6cc")
    k.tube([direction(0.4, 0.012), (0.913, 0, 0.75)], 0.005, chrome, seg=6)
    k.lathe([(0.0175, 0), (0.0175, 0.009), (0.0135, 0.0115), (0, 0.012)], cercle(0, 0.3705, 164), "lib_accent", 14, rot=vers((math.cos(math.radians(164)), 0, math.sin(math.radians(164)))), color="#a3332a")
    k.tube([(0.345, 0.03, 0.287), (0.332, 0.056, 0.262), (0.272, 0.19, 0.0229)], 0.0068, chrome, seg=8)
    k.tube([(0.808, 0.262, 0.946), (0.868, 0.232, 0.94), (0.92, 0.14, 0.9), (0.932, 0.065, 0.835), (0.92, 0.046, 0.77), (0.914, 0.02, 0.733)], 0.0025, "lib_rubber", seg=4, smooth=0.026)
    arriere = smooth_path([(0.808, -0.262, 0.946), (0.862, -0.228, 0.936), (0.9, -0.14, 0.9), (0.892, -0.055, 0.85), (0.838, -0.0165, 0.806), (0.76, -0.0155, 0.796)], 0.026)
    k.tube(arriere + [(0.32, -0.016, 0.738), (0.26, -0.013, 0.728), (0.215, -0.011, 0.716), (0.188, -0.01, 0.695)], 0.0025, "lib_rubber", seg=4)


@piece("velo", "Vélo de ville", "utility", "utility", variants=[("sauge", "Vert sauge", "#8fa08a"), ("bleu", "Bleu nuit", "#34475a"), ("creme", "Crème", "#e8dfca"), ("noir", "Noir", "#26272a")],
       tags=["vélo", "bicyclette", "garage", "entrée", "sport", "extérieur"], budget=9000)
def velo(k):
    cadre_velo(k)
    roue_velo(k, 0, 0.066)
    roue_velo(k, AVANT, 0.057)
    transmission(k)
    guidon_selle(k)
    equipement_velo(k)
    k.group(0, rot=(-5, 0, 0))                               # penché sur sa béquille


# --------------------------------------------------------------------------- jardin

@piece("tondeuse", "Tondeuse thermique", "utility", "utility", variants=[("vert", "Vert", "#4f6b4a"), ("rouge", "Rouge brique", "#94463a"), ("gris", "Gris", "#666a6e")],
       tags=["tondeuse", "jardin", "garage", "pelouse", "extérieur"], budget=7000)
def tondeuse(k):
    coque, noir = "tint_lacquer", "lib_plastic_dark"
    # carter : jupe, épaule, bossage de lame
    k.loft([at_z(oval(a, b, 36, p), z, 0, -0.03) for a, b, p, z in ((0.455, 0.545, 3.4, 0.05), (0.462, 0.552, 3.4, 0.054), (0.462, 0.552, 3.4, 0.118), (0.456, 0.546, 3.3, 0.13), (0.425, 0.512, 3.1, 0.142), (0.39, 0.45, 2.8, 0.146), (0.375, 0.42, 2.6, 0.156), (0.345, 0.385, 2.4, 0.176), (0.28, 0.31, 2.2, 0.184))], coque)
    k.loft([at_z(oval(a, b, 36, 3.4), z, 0, -0.03) for a, b, z in ((0.466, 0.556, 0.05), (0.47, 0.56, 0.054), (0.47, 0.56, 0.064), (0.466, 0.556, 0.068))], coque)
    # moteur : bloc à ailettes, capot, lanceur, réservoir, échappement
    k.cyl(0.095, 0.09, 0.03, (0, -0.03, 0.18), "lib_steel", seg=24, color="#a4a8ab")
    for i in range(6):
        k.box((0.15, 0.1, 0.0045), (0, -0.155, 0.202 + 0.0125 * i), "lib_steel", r=0.0012, seg=1, color="#a4a8ab")
    k.box((0.11, 0.09, 0.074), (0, -0.15, 0.2), "lib_steel", r=0.002, seg=1, color="#777b7e")
    k.cyl(0.011, 0.009, 0.022, (0, -0.2, 0.235), "lib_accent", seg=10, rot=(90, 0, 0), color="#e8e4da")
    k.cyl(0.0125, 0.0105, 0.024, (0, -0.216, 0.235), "lib_rubber", seg=10, rot=(90, 0, 0))
    k.tube([(0, -0.232, 0.237), (0.05, -0.225, 0.25), (0.085, -0.17, 0.262), (0.09, -0.12, 0.265)], 0.0035, "lib_rubber", seg=6, smooth=0.03)
    k.loft([at_z(oval(a, b, 30, p), z, 0, dy) for a, b, p, z, dy in ((0.225, 0.235, 2.6, 0.208, -0.02), (0.24, 0.25, 2.6, 0.214, -0.02), (0.24, 0.25, 2.6, 0.262, -0.02), (0.225, 0.235, 2.5, 0.284, -0.018), (0.195, 0.205, 2.3, 0.297, -0.015), (0.178, 0.185, 2.1, 0.3, -0.012))], noir)
    k.lathe([(0.086, 0), (0.086, 0.012), (0.08, 0.019), (0.05, 0.023), (0, 0.024)], (0, -0.012, 0.299), coque, 30)
    for i in range(16):                                      # ouïes du lanceur
        a = 22.5 * i
        k.box((0.0042, 0.024, 0.0012), (0.064 * math.cos(math.radians(a)), -0.012 + 0.064 * math.sin(math.radians(a)), 0.3205), noir, r=0, rot=(0, 0, a - 90))
    k.lathe([(0.021, 0), (0.021, 0.014), (0.018, 0.018), (0, 0.0185)], (0.082, 0.055, 0.284), "lib_accent", 16, color="#a3332a")
    k.box((0.05, 0.085, 0.06), (-0.142, -0.05, 0.205), "lib_steel", r=0.008, color="#8b8f92")
    for i in range(4):
        k.box((0.0012, 0.05, 0.005), (-0.1675, -0.05, 0.218 + 0.0105 * i), noir, r=0)
    k.box((0.042, 0.085, 0.07), (0.135, -0.05, 0.2), noir, r=0.008)
    # roues et réglage de hauteur
    for s in (-1, 1):
        for x, y, r in ((0.247, -0.225, 0.09), (0.262, 0.235, 0.105)):
            roue(k, (s * x, y, r), r, 0.044, s, "#c9cbc9")
            k.tube([(s * 0.2, y, r), (s * (x - 0.02), y, r)], 0.009, "lib_steel", seg=8)
        # mancheron
        k.tube([(s * 0.2, 0.2, 0.115), (s * 0.2, 0.24, 0.16), (s * 0.2, 0.62, 0.62)], 0.0125, "lib_steel", seg=10, color="#4a4d50")
        k.box((0.012, 0.075, 0.06), (s * 0.205, 0.215, 0.105), noir, r=0.004, seg=1)
        k.lathe([(0.02, 0), (0.021, 0.008), (0.017, 0.018), (0, 0.02)], (s * 0.212, 0.6, 0.596), noir, 9, rot=(0, 90 * s, 0))
    k.tube([(-0.2, 0.585, 0.578), (-0.2, 0.9, 0.955), (-0.185, 0.93, 0.985), (-0.14, 0.94, 0.997), (0.14, 0.94, 0.997), (0.185, 0.93, 0.985), (0.2, 0.9, 0.955), (0.2, 0.585, 0.578)], 0.0125, "lib_steel", seg=10, color="#4a4d50")
    k.tube([(-0.155, 0.9405, 0.9975), (0.155, 0.9405, 0.9975)], 0.0165, "lib_rubber", seg=12)
    k.tube([(-0.19, 0.868, 0.917), (-0.178, 0.915, 0.94), (-0.13, 0.93, 0.95), (0.13, 0.93, 0.95), (0.178, 0.915, 0.94), (0.19, 0.868, 0.917)], 0.0045, "lib_accent", seg=6, color="#a3332a")      # arceau de sécurité
    k.tube([(0.2, 0.845, 0.905), (0.217, 0.7, 0.74), (0.214, 0.5, 0.5), (0.2, 0.32, 0.3), (0.14, 0.12, 0.25), (0.1, 0.05, 0.27)], 0.0034, "lib_rubber", seg=5, smooth=0.07)
    k.tube([(0.185, 0.7, 0.716), (0.07, 0.07, 0.318)], 0.0022, "lib_rubber", seg=4)                          # corde du lanceur, tendue
    k.tube([(0.163, 0.703, 0.718), (0.198, 0.703, 0.718)], 0.008, noir, seg=8)
    # bac de ramassage en toile, dessus en plastique
    def tranche(y, w, z0, z1, p=4.0):
        return [(u, y, (z0 + z1) / 2 + v) for u, v in oval(w, z1 - z0, 28, p)][::-1]
    toile = k.loft([tranche(*t) for t in ((0.235, 0.33, 0.15, 0.36), (0.26, 0.345, 0.145, 0.4), (0.34, 0.365, 0.135, 0.425), (0.45, 0.375, 0.13, 0.43), (0.56, 0.37, 0.135, 0.42), (0.64, 0.355, 0.15, 0.4), (0.665, 0.32, 0.18, 0.375), (0.672, 0.26, 0.22, 0.34))], "lib_linen", soft=True, color="#4a4c4e")
    k.rumple(toile, 0.012, 0.16)
    k.loft([at_z(oval(a, b, 32, p), z, 0, 0.452) for a, b, p, z in ((0.372, 0.432, 5, 0.362), (0.385, 0.446, 5, 0.366), (0.385, 0.446, 5, 0.392), (0.372, 0.432, 4.6, 0.412), (0.335, 0.395, 4, 0.428), (0.26, 0.31, 3.4, 0.437), (0.12, 0.15, 2.6, 0.441))], noir)
    k.tube([(-0.058, 0.45, 0.435), (-0.05, 0.45, 0.474), (0.05, 0.45, 0.474), (0.058, 0.45, 0.435)], 0.008, noir, seg=8)
