"""Jeux de jardin : balançoire, toboggan, bac à sable, trampoline, cabane, cage de foot, petit vélo, table de ping-pong.

Le bois se teinte comme une lasure (tint_oak) ; plastique, toile et métal laqué prennent des couleurs douces.
"""
import math

from mathutils import Vector, noise

from kit import at_z, linear, oval, piece, rounded_rect, smooth_path
from pieces.exterieur import nuance, pilule
from pieces.salon import semis
from pieces.vegetation import Houppe
from pieces.vegetation import nuance as verdure

LASURES = [("naturel", "Pin naturel", "#d2ab72"), ("sauge", "Vert sauge", "#9aab90"), ("bleu", "Bleu gris", "#8ba0ae"), ("blanc", "Blanc", "#efece5")]
DOUX = [("sauge", "Vert sauge", "#8fa189"), ("bleu", "Bleu gris", "#7191a8"), ("terracotta", "Terracotta", "#c07a58"), ("ocre", "Ocre", "#d6ab55")]
PIN, SABLE = "#f6e3c4", "#e6cd9d"                             # sur lib_pine : pin huilé ; sur lib_terry : sable


def rondin(k, a, b, r, mat, color=None, n=12, tip=0.006):
    """Rondin ou barre ronde de a à b, fil du bois le long."""
    d = (Vector(b) - Vector(a)).normalized()
    up = min(((1, 0, 0), (0, 1, 0), (0, 0, 1)), key=lambda u: abs(d.dot(Vector(u))))
    return k.sweep([a, b], [(r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n)) for i in range(n)], mat, up=up, tip=tip, color=color)


def planche(k, a, b, large, ep, mat, up=(0, 0, 1), color=None):
    """Planche droite de a à b : `large` en travers, `ep` d'épaisseur vers `up`."""
    return k.sweep([a, b], (large, ep), mat, up=up, corner=0.003, tip=0.0015, n=1, color=color)


# --------------------------------------------------------------------------- balançoire

def agres(k, x, h, angle):
    """Balançoire à planche pendue sous la poutre : anneaux, mousquetons, deux cordes nouées sous l'assise."""
    debut, acier, corde, bas = len(k.parts), "lib_zinc", "lib_jute", -1.56
    for s in (-1, 1):
        q = s * 0.205
        k.tube([(q, 0.017 * math.cos(a), -0.018 + 0.02 * math.sin(a)) for a in (math.tau * i / 12 for i in range(12))], 0.0045, acier, seg=6, closed=True)
        k.tube([(q + 0.012 * math.cos(a), 0, -0.063 + 0.032 * math.sin(a)) for a in (math.tau * i / 12 for i in range(12))], 0.0042, acier, seg=6, closed=True)
        k.tube([(q, 0, -0.09), (q, 0, -0.105), (q, 0, -0.175)], [0.0125, 0.0135, 0.0115], corde, seg=8)                   # épissure
        k.tube([(q, 0, -0.17), (q * 1.01, 0, -0.8), (q * 1.02, 0, bas - 0.014)], 0.0075, corde, seg=7)
        k.sphere(0.0165, (q * 1.02, 0, bas - 0.036), corde, scale=(1, 1, 0.85), sub=2)
        k.strands([[(q * 1.02, 0, bas - 0.034), (q * 1.02 + dx, dy, bas - 0.075)] for dx, dy in ((0.006, 0.004), (-0.007, 0.003), (0.001, -0.007))], 0.0026, corde)
    k.prism(rounded_rect(0.5, 0.185, 0.055, 5), 0.026, (0, 0, bas - 0.013), "lib_pine", r=0.007, color=nuance(k, PIN))
    k.group(debut, (0, 0, 0), (angle, 0, 0))
    k.group(debut, (x, 0, h))


@piece("balancoire", "Balançoire en bois", "outdoor", "outdoor_decor", variants=LASURES, styles=["jardin", "scandinave"],
       tags=["jardin", "balançoire", "portique", "jeux", "enfants", "bois", "corde", "agrès"])
def balancoire(k):
    m, acier, h = "tint_oak", "lib_zinc", 2.045
    rondin(k, (-1.2, 0, h), (1.2, 0, h), 0.05, m, nuance(k), 14, 0.008)

    def pied(s, sy, z):                                      # axe d'un pied à la hauteur z
        t = z / 2.02
        return Vector((s * (1.15 - 0.095 * t), sy * (0.8 - 0.745 * t), z))
    for s in (-1, 1):
        for sy in (-1, 1):
            rondin(k, pied(s, sy, 0.016), pied(s, sy, 2.03), 0.045, m, nuance(k))
            dehors = Vector((0, 0.938 * sy, 0.346)) * 0.0465
            k.sweep([pied(s, sy, 0.02) + dehors, pied(s, sy, 0.24) + dehors], (0.04, 0.004), acier, up=dehors, corner=0.0015, tip=0.0015, n=1)                              # patte d'ancrage
            semis(k, [(pied(s, sy, z) + dehors * 1.04, dehors.normalized()) for z in (0.1, 0.2)], 0.0085, 0.006, acier, 6)
        rondin(k, pied(s, -1, 0.62) + Vector((0, -0.07, 0)), pied(s, 1, 0.62) + Vector((0, 0.07, 0)), 0.034, m, nuance(k), 10)
        for cote in (-1, 1):                                 # goussets d'acier de part et d'autre des pieds
            x = s * 1.0595 + cote * 0.053
            k.prism([(-0.155, 1.8), (0.155, 1.8), (0.16, 1.815), (0.07, 2.1), (0.06, 2.108), (-0.06, 2.108), (-0.07, 2.1), (-0.16, 1.815)], 0.004, (x - 0.002, 0, 0), acier, r=0.001, rot=(90, 0, 90))
            semis(k, [(Vector((x + cote * 0.002, y, z)), Vector((cote, 0, 0))) for y, z in ((-0.108, 1.86), (0.108, 1.86), (-0.07, 1.975), (0.07, 1.975), (0, h))], 0.011, 0.007, acier, 6)
    agres(k, -0.5, h - 0.05, 0)
    agres(k, 0.5, h - 0.05, -10)                              # celle-ci bouge encore un peu


# --------------------------------------------------------------------------- toboggan

@piece("toboggan", "Toboggan de jardin", "outdoor", "outdoor_decor", variants=DOUX, styles=["jardin", "scandinave"], tags=["jardin", "toboggan", "glissade", "jeux", "enfants", "échelle", "bois", "plastique"])
def toboggan(k):
    m, b, dx, zp = "tint_plastic", "lib_pine", 0.292, 1.09
    ligne = smooth_path([(0, 0.37, zp + 0.017), (0, 0.25, zp + 0.013), (0, 0.1, 1.03), (0, -0.2, 0.795), (0, -0.62, 0.478), (0, -0.98, 0.262), (0, -1.3, 0.172), (0, -1.56, 0.152), (0, -1.66, 0.147)], 0.1)
    demi = [(0, 0), (0.12, 0.0015), (0.172, 0.008), (0.202, 0.027), (0.215, 0.058), (0.221, 0.102), (0.227, 0.115), (0.239, 0.12), (0.251, 0.115), (0.256, 0.102), (0.252, 0.091), (0.243, 0.09), (0.236, 0.05), (0.22, 0.012), (0.182, -0.01), (0.12, -0.0165), (0, -0.0175)]
    contour, rangs, n = demi + [(-x, h) for x, h in demi[-2:0:-1]], [], len(ligne)
    for i, p in enumerate(ligne):
        t = (ligne[min(i + 1, n - 1)] - ligne[max(i - 1, 0)]).normalized()
        monte = min(1, 0.55 + 0.25 * i, 0.42 + 0.22 * (n - 1 - i))          # les joues naissent et meurent en pente
        rangs.append([(x, p.y + (h * monte if h > 0.03 else h) * t.z, p.z - (h * monte if h > 0.03 else h) * t.y) for x, h in contour])
    k.loft(rangs, m)

    def montant(z):                                          # l'échelle penche vers la plate-forme
        return 1.21 - 0.5 * z / 1.62
    for s in (-1, 1):
        x = s * dx
        planche(k, (x, montant(0.006), 0.006), (x, montant(1.6), 1.6), 0.075, 0.034, b, (1, 0, 0), nuance(k, PIN))
        planche(k, (x, 0.335, 0), (x, 0.335, 1.64), 0.075, 0.034, b, (1, 0, 0), nuance(k, PIN))
        for z, y0, y1, large in ((zp - 0.066, 0.275, 0.93, 0.08), (zp + 0.09, 0.275, montant(1.18) + 0.05, 0.085), (zp + 0.215, 0.275, montant(1.305) + 0.05, 0.085), (zp + 0.34, 0.275, montant(1.43) + 0.05, 0.085), (zp + 0.485, 0.275, montant(1.575) + 0.055, 0.06), (0.05, 0.275, 1.27, 0.07)):
            planche(k, (x + s * 0.0285, y0, z), (x + s * 0.0285, y1, z), large, 0.021, b, (1, 0, 0), nuance(k, PIN))
            semis(k, [(Vector((x + s * 0.0393, y, z)), Vector((s, 0, 0))) for y in (0.335, min(y1 - 0.045, montant(z)))], 0.007, 0.0035, "lib_zinc", 8)
        planche(k, (x + s * 0.0285, 0.36, 0.13), (x + s * 0.0285, montant(0.93), 0.93), 0.06, 0.021, b, (1, 0, 0), nuance(k, PIN))                                             # écharpe
        k.box((0.05, 0.05, 0.128), (s * 0.17, -1.5, 0), b, r=0.004, seg=1, grain=2, color=nuance(k, PIN))
    planche(k, (-0.21, -1.4655, 0.07), (0.21, -1.4655, 0.07), 0.06, 0.02, b, (0, 1, 0), nuance(k, PIN))
    for i in range(5):                                       # plate-forme, puis marches
        k.box((2 * dx - 0.038, 0.101, 0.022), (0, 0.4 + 0.104 * i, zp - 0.022), b, r=0.0025, seg=1, grain=0, color=nuance(k, PIN))
    for i in range(4):
        z = 0.2 + 0.217 * i
        k.box((2 * dx - 0.036, 0.1, 0.028), (0, montant(z) - 0.006, z), b, r=0.006, seg=1, grain=0, color=nuance(k, PIN))
    planche(k, (-dx, 0.383, 0.5), (dx, 0.383, 0.5), 0.07, 0.021, b, (0, 1, 0), nuance(k, PIN))


# --------------------------------------------------------------------------- bac à sable

def tour_de_sable(k, x, y, z, r, h):
    """Château : pâté démoulé du seau, créneaux au doigt."""
    k.lathe([(1.02 * r, 0), (0.98 * r, 0.12 * h), (0.86 * r, 0.96 * h), (0.83 * r, h), (0, 0.985 * h)], (x, y, z), "lib_terry", 18, color="#d6b981")
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        k.box((0.3 * r, 0.34 * r, 0.17 * h), (x + 0.66 * r * math.cos(a), y + 0.66 * r * math.sin(a), z + 0.96 * h), "lib_terry", r=0.003, seg=1, rot=(0, 0, math.degrees(a)), color="#d9bd86")


@piece("bac_a_sable", "Bac à sable à couvercle", "outdoor", "outdoor_decor", variants=LASURES, styles=["jardin", "scandinave"],
       tags=["jardin", "bac à sable", "sable", "jeux", "enfants", "couvercle", "banc", "seau", "pelle", "bois"])
def bac_a_sable(k):
    m, l, d, haut, ep = "tint_oak", 1.3, 1.2, 0.247, 0.022
    for rang in range(2):
        z = 0.002 + 0.123 * rang
        for s in (-1, 1):
            k.box((l, ep, 0.12), (0, s * (d - ep) / 2, z), m, r=0.003, seg=1, grain=0, color=nuance(k))
            k.box((ep, d - 2 * ep - 0.002, 0.12), (s * (l - ep) / 2, 0, z), m, r=0.003, seg=1, grain=1, color=nuance(k))
            semis(k, [(Vector((sx * (l / 2 - 0.045), s * d / 2, z + q)), Vector((0, s, 0))) for sx in (-1, 1) for q in (0.032, 0.088)], 0.0055, 0.0025, "lib_zinc", 8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((0.045, 0.045, haut - 0.004), (sx * (l / 2 - ep - 0.0235), sy * (d / 2 - ep - 0.0235), 0), m, r=0.002, seg=1, grain=2, color=nuance(k))

    def relief(x, y):                                        # sable tassé, une butte, des creux de pelle
        q = 0.022 * noise.noise(Vector((x * 5, y * 5, 2))) + 0.008 * noise.noise(Vector((x * 17, y * 17, 5)))
        return 0.142 + q + 0.03 * math.exp(-((x + 0.03) ** 2 + (y - 0.24) ** 2) / 0.05) - 0.035 * math.exp(-((x - 0.1) ** 2 + (y + 0.12) ** 2) / 0.012)
    nx, ny, w, p = 18, 17, l - 2 * ep, d - 2 * ep
    k.sheet([[(w * (i / nx - 0.5), p * (j / ny - 0.5), relief(w * (i / nx - 0.5), p * (j / ny - 0.5))) for i in range(nx + 1)] for j in range(ny + 1)], "lib_terry", soft=True, color=SABLE)

    def panneau(fond, at, rot):                              # trois lames et deux tasseaux ; charnière en x = 0, posé vers +x
        debut = len(k.parts)
        for i in range(3):
            k.box((0.104, d + 0.03, 0.018), (0.053 + 0.1065 * i, 0, 0), m, r=0.003, seg=1, grain=1, color=nuance(k))
        for y in (-0.36, 0.36):
            k.box((0.27, 0.045, 0.018), (0.16, y, 0.018 if fond > 0 else -0.018), m, r=0.002, seg=1, grain=0, color=nuance(k))
        k.group(debut, at, rot)
    bord = l / 2 + 0.012
    panneau(1, (bord, 0, haut), (0, 0, 180))                 # à droite, ouvert en banc : assise et dossier
    panneau(-1, (bord + 0.001, 0, haut + 0.026), (0, -103, 0))
    panneau(1, (-bord, 0, haut), (0, 0, 0))                  # à gauche, replié à plat
    panneau(1, (-bord + 0.004, 0, haut + 0.0372), (0, 0, 0))
    for s in (-1, 1):
        for y in (-0.36, 0.36):                              # charnières
            k.tube([(s * (bord + 0.004), y - 0.03, haut + 0.021 + 0.008 * (s < 0)), (s * (bord + 0.004), y + 0.03, haut + 0.021 + 0.008 * (s < 0))], 0.0055, "lib_zinc", seg=8)
    for x, y, r, h in ((-0.045, 0.3, 0.075, 0.12), (-0.17, 0.2, 0.05, 0.075), (0.085, 0.2, 0.05, 0.075)):
        tour_de_sable(k, x, y, relief(x, y) - 0.012, r, h)
    debut = len(k.parts)                                     # seau et son anse, pelle plantée
    k.lathe([(0, 0), (0.054, 0), (0.057, 0.003), (0.0755, 0.138), (0.081, 0.139), (0.082, 0.144), (0.0785, 0.147), (0.0735, 0.146), (0.0555, 0.008), (0, 0.007)], (0, 0, 0), "lib_plastic", 24, color="#c9745a")
    k.tube([(0.083 * math.cos(a), -0.066 * math.sin(a), 0.137 - 0.036 * math.sin(a)) for a in (math.pi * i / 10 for i in range(11))], 0.0028, "lib_plastic", seg=6, color="#efe6d2")
    k.group(debut, (0.2, -0.33, relief(0.2, -0.33) - 0.01), (4, -5, 25))
    debut = len(k.parts)
    k.sheet([[(q * large, 0.012 * q * q, z) for q in (-1, -0.5, 0, 0.5, 1)] for large, z in ((0.012, 0.0), (0.036, 0.012), (0.043, 0.05), (0.042, 0.1), (0.03, 0.118))], "lib_plastic", thick=0.003, color="#7c9bb0", flip=True)
    k.tube([(0, 0.002, 0.108), (0, 0.004, 0.17), (0, 0.004, 0.26)], [0.0085, 0.0075, 0.0085], "lib_plastic", seg=8, color="#7c9bb0")
    k.tube([(0.028 * math.cos(a), 0.004, 0.285 + 0.026 * math.sin(a)) for a in (math.tau * i / 14 for i in range(14))], 0.0062, "lib_plastic", seg=6, closed=True, color="#7c9bb0")
    k.group(debut, (-0.17, -0.21, relief(-0.17, -0.21) - 0.05), (16, 9, 32))


# --------------------------------------------------------------------------- trampoline

@piece("trampoline_240", "Trampoline avec filet", "outdoor", "outdoor_decor", variants=DOUX, styles=["jardin"], tags=["jardin", "trampoline", "filet", "jeux", "enfants", "sport", "échelle"], budget=5000)
def trampoline_240(k):
    m, acier, r, z = "tint_plastic", "lib_zinc", 1.19, 0.62

    def rond(q, a, h):
        return q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), h
    k.tube([rond(r, 9 * i, z) for i in range(40)], 0.021, acier, seg=7, closed=True)
    k.lathe([(0, z + 0.006), (0.35, z + 0.0085), (0.7, z + 0.016), (0.99, z + 0.024), (0.99, z + 0.01), (0, z - 0.004)], (0, 0, 0), "lib_rubber", 40)
    for q in (0.33, 0.62):                                   # repères de saut, dans la couleur du tour
        k.loft([[rond(q + e, 9 * i, z + 0.0165 * (q / 0.7) ** 1.6 + 0.0072) for i in range(40)] for e in (0.011, -0.011)], m, caps=(False, False))
    k.loft([[rond(q, 9 * i, z + h) for i in range(40)] for q, h in ((1.216, -0.02), (1.226, 0.004), (1.222, 0.026), (1.19, 0.043), (1.12, 0.05), (1.04, 0.047), (0.975, 0.037), (0.95, 0.024), (0.955, 0.016))], m, caps=(False, False))
    for i in range(3):                                       # pieds en W : trois tubes cintrés
        a0, a1 = 120 * i - 118, 120 * i - 62
        arc = [rond(1.17, a0 + 3, z - 0.01), rond(1.185, a0 + 3.5, 0.2), rond(1.18, a0 + 5, 0.055), rond(1.165, a0 + 9, 0.021), rond(1.075, (a0 + a1) / 2, 0.02), rond(1.165, a1 - 9, 0.021), rond(1.18, a1 - 5, 0.055), rond(1.185, a1 - 3.5, 0.2), rond(1.17, a1 - 3, z - 0.01)]
        k.tube(arc, 0.0195, acier, seg=7, smooth=0.16)
    haut, poteaux = 2.1, [-120, -60, 0, 60, 120, 180]
    for a in poteaux:                                        # poteaux gainés de mousse, coiffés d'une boule
        x, y, _ = rond(1.262, a, 0)
        k.tube([(x, y, 0.3), (x, y, 0.7)], 0.0145, acier, seg=8)
        k.tube([(x, y, 0.665), (x, y, 0.67), (x, y, 1.4), (x, y, haut - 0.01), (x, y, haut)], [0.02, 0.0245, 0.0245, 0.0245, 0.02], m, seg=9)
        k.lathe([(0.026, -0.012), (0.0275, 0.004), (0.02, 0.022), (0, 0.03)], (x, y, haut), "lib_plastic_dark", 9)
        for zc in (0.36, 0.55):                               # colliers sur les pieds
            k.box((0.085, 0.034, 0.028), rond(1.226, a, zc), acier, r=0, rot=(0, 0, a))

    def maille(i, j):                                        # filet : il creuse entre deux poteaux, son bord fait la guirlande
        a, t = 7.5 * i, j / 4
        creux = abs(math.sin(math.radians(3 * a)))
        q = 1.226 - 0.035 * creux * (0.35 + 0.65 * math.sin(math.pi * (0.15 + 0.7 * t)))
        return rond(q, a, z + 0.045 + (haut - 0.075 - 0.05 * creux - z - 0.045) * t)
    k.loft([[maille(i, j) for i in range(48)] for j in range(5)], "lib_voile", caps=(False, False), color="#3b4144")
    k.tube([maille(i, 4) for i in range(48)], 0.0065, m, seg=4, closed=True)
    for a in (-97, -83):                                     # entrée : deux bandes de renfort et leur fermeture
        k.strands([[(1.198 * math.cos(math.radians(a)), 1.198 * math.sin(math.radians(a)) - 0.006, z + 0.05), (1.2 * math.cos(math.radians(a)), 1.2 * math.sin(math.radians(a)) - 0.01, haut - 0.12)]], 0.007, m, seg=4)
    for s in (-1, 1):                                        # échelle accrochée au cadre
        k.tube([(s * 0.17, -1.2, z + 0.02), (s * 0.17, -1.232, z + 0.01), (s * 0.17, -1.25, z - 0.03), (s * 0.17, -1.44, 0.02)], 0.0125, acier, seg=7)
        k.cyl(0.018, 0.018, 0.02, (s * 0.17, -1.442, 0), "lib_plastic_dark", seg=8)
    for zm in (0.2, 0.4):
        k.box((0.335, 0.07, 0.016), (0, -1.437 + 0.32 * zm, zm), m, r=0.005, seg=1)


# --------------------------------------------------------------------------- cage de foot

def ballon(k, x, y, r, tache="#3f4d59"):
    """Ballon cousu : les douze pentagones sont ceux de l'icosphère."""
    b = k.sphere(r, (x, y, 0), "lib_accent", sub=3, color="#f3f1ea", rot=(18, 31, 0))
    me, valence = b.data, {}
    for e in me.edges:
        for v in e.vertices:
            valence[v] = valence.get(v, 0) + 1
    tons = me.attributes["tone"].data
    for f in me.polygons:
        if any(valence[v] == 5 for v in f.vertices):
            for i in f.loop_indices:
                tons[i].color = (*linear(tache), 1)
    return b


@piece("cage_foot", "Cage de foot", "outdoor", "outdoor_decor", variants=[("blanc", "Blanc", "#f4f3ee"), DOUX[0], DOUX[1], DOUX[2]], styles=["jardin"], tags=["jardin", "but", "cage", "football", "ballon", "filet", "sport", "jeux", "enfants"])
def cage_foot(k):
    m, l, h, av, ar, r = "tint_lacquer", 0.88, 1.17, -0.36, 0.36, 0.029
    coude = [(-l, av, 0.0), (-l, av, h - 0.09), (-l + 0.012, av, h - 0.045), (-l + 0.045, av, h - 0.012), (-l + 0.09, av, h)]
    k.tube([(x, y, z + (r if z == 0 else 0)) for x, y, z in coude] + [(-x, y, z + (r if z == 0 else 0)) for x, y, z in coude[::-1]], r, m, seg=12)
    sol = [(-l, av, r), (-l, ar - 0.07, r), (-l + 0.02, ar - 0.02, r), (-l + 0.07, ar, r)]
    k.tube(sol + [(-x, y, z) for x, y, z in sol[::-1]], 0.024, m, seg=10)
    for s in (-1, 1):
        k.tube([(s * l, av, r), (s * l, av, 0.12)], 0.0335, m, seg=12)                           # manchons d'assemblage
        k.tube([(s * l, av - 0.034, r), (s * l, av + 0.1, r)], 0.0295, m, seg=12)
        k.tube([(s * l, av, h - 0.12), (s * (l - 0.004), av + 0.16, h - 0.075), (s * (l - 0.006), av + 0.26, h - 0.14), (s * (l - 0.01), ar - 0.05, r + 0.02)], 0.0115, "lib_zinc", seg=7, smooth=0.12)
    k.tube([(-l + 0.004, av + 0.185, h - 0.085), (l - 0.004, av + 0.185, h - 0.085)], 0.0095, "lib_zinc", seg=6)

    dos = smooth_path([(0, av + 0.02, h + 0.005), (0, av + 0.16, h - 0.07), (0, av + 0.27, h - 0.14), (0, 0.075, 0.62), (0, ar - 0.03, 0.05)], 0.05)

    def poche(u, v):                                         # filet du fond : u de gauche à droite, v de la barre au sol ; il gonfle un peu
        p = dos[round(v * (len(dos) - 1))]
        g = 0.05 * math.sin(math.pi * u) ** 0.7 * math.sin(math.pi * v) ** 0.8
        return (2 * u - 1) * (l - 0.012), p.y + g * 0.85, p.z - 0.45 * g
    fil, nu, nv = [], 16, 14
    fil += [[poche(i / nu, j / 9) for j in range(10)] for i in range(nu + 1)]
    fil += [[poche(i / 6, j / nv) for i in range(7)] for j in range(1, nv + 1)]
    for s in (-1, 1):                                        # côtés : fils debout et fils couchés jusqu'à la pente du fond
        for j in range(1, 11):
            z = 0.05 + (h - 0.19) * j / 10.5
            y1 = min((p for p in dos if p.y > av + 0.25), key=lambda p: abs(p.z - z)).y
            fil.append([(s * l, av, z), (s * (l + 0.016), (av + y1) / 2, z - 0.012), (s * (l - 0.012), y1, z)])
        for i in range(1, 6):
            y = av + 0.115 * i
            z1 = min((p for p in dos), key=lambda p: abs(p.y - y)).z
            fil.append([(s * l, y, 0.045), (s * (l + 0.016), y + 0.004, 0.5 * z1), (s * (l - 0.012), y, z1)])
    k.strands(fil, 0.0019, "lib_accent", 3, color="#ece9df")
    ballon(k, 0.36, -0.13, 0.105)


# --------------------------------------------------------------------------- cabane

def mur(k, x0, x1, toit, trous, y, mat, ep=0.018, pas=0.1, bas=0.03, faite=None):
    """Mur de lames verticales vu de face, face avant à y. toit(x) = hauteur, trous = [(x0, x1, z0, z1), …], faite = abscisse du sommet."""
    coupes = sorted({x0, x1, *([faite] if faite is not None else []), *(x for t in trous for x in t[:2])})
    for a, b in zip(coupes, coupes[1:]):
        n = max(1, round((b - a) / pas))
        for i in range(n):
            u, v, z, ton = a + (b - a) * i / n + 0.0008, a + (b - a) * (i + 1) / n - 0.0008, bas, nuance(k)
            for t in sorted((t for t in trous if t[0] < (u + v) / 2 < t[1]), key=lambda t: t[2]):
                if t[2] - z > 0.02:
                    k.prism([(u, z), (v, z), (v, t[2]), (u, t[2])], ep, (0, y + ep, 0), mat, r=0.0018, rot=(90, 0, 0), color=ton)
                z = t[3]
            k.prism([(u, z), (v, z), (v, toit(v)), (u, toit(u))], ep, (0, y + ep, 0), mat, r=0.0018, rot=(90, 0, 0), color=ton)


def cadre(k, x0, x1, z0, z1, y, mat, large=0.04, ep=0.012, croix=False, bas=True, color=None):
    """Encadrement de baie posé en applique sur la face avant (y) ; croix = petits bois."""
    for a, b, c, d in ((x0 - large, x0, z0 - large * bas, z1 + large), (x1, x1 + large, z0 - large * bas, z1 + large), (x0, x1, z1, z1 + large)) + (((x0, x1, z0 - large, z0),) if bas else ()):
        k.box((b - a - 0.0006, ep, d - c), ((a + b) / 2, y - ep / 2, c), mat, r=0.002, seg=1, color=color)
    if croix:
        k.box((0.016, 0.014, z1 - z0), ((x0 + x1) / 2, y + 0.004, z0), mat, r=0.0015, seg=1, color=color)
        k.box((x1 - x0, 0.014, 0.016), ((x0 + x1) / 2, y + 0.0032, (z0 + z1) / 2 - 0.008), mat, r=0.0015, seg=1, color=color)


def jardiniere_fleurie(k, x, y, z, w, mat, tons=("#f6f3ea", "#e7a9a0", "#f0cf72")):
    """Petite jardinière de fenêtre, fleurie. (x, y) = milieu du dos, z = dessous."""
    k.box((w, 0.085, 0.08), (x, y - 0.0425, z), mat, r=0.003, seg=1)
    h, f, rng = Houppe(k, (x, y - 0.05, z + 0.06)), Houppe(k), k.rng
    for i in range(4):
        h.touffe((x + w * (0.25 * i - 0.375), y - 0.052, z + 0.088), (0.055, 0.052, 0.045))
    h.coeur(0.8, 0.55, 1, couleur="#7fa35a")
    h.feuiller(90, 0.05, 0.026, verdure(k, 0.14, couleur="#8db463"), rentre=0.2, bas=-0.35, ouvre=(14, 74), pend=0.2, vent=0.6, eclat=0.25)
    for i in range(13):
        px = x + w * ((i + 0.5) / 13 - 0.5) * 0.92
        face = Vector((rng.uniform(-0.3, 0.3), rng.uniform(-1, -0.3), 1)).normalized()
        bout = Vector((px, y - 0.055 - rng.uniform(-0.015, 0.045), z + rng.uniform(0.125, 0.158)))
        f.corolle(bout, face, rng.uniform(0.019, 0.024), 7, linear(tons[i % len(tons)]), 0.62, 0.1)
        f.corolle(bout + face * 0.004, face, 0.007, 5, linear("#d99a36"), 1.0, 0.6)
    h.poser("lib_leaves", 0.001)
    f.poser("lib_petal", 0.001)


@piece("cabane_enfant", "Cabane en bois", "outdoor", "outdoor_decor", variants=LASURES, styles=["jardin", "scandinave"],
       tags=["jardin", "cabane", "maisonnette", "maison", "jeux", "enfants", "bois", "fanions", "fleurs"])
def cabane_enfant(k):
    m, blanc, bois, l, p, cote, faite, k.net = "tint_oak", "lib_wood_painted", "lib_pine", 0.58, 0.52, 0.9, 1.36, True
    pente = math.degrees(math.atan2(faite - cote, l))

    def toit(x):
        return faite - (faite - cote) * abs(x) / l
    porte, fenetre = (-0.44, -0.02, 0.0, 0.94), (0.13, 0.43, 0.52, 0.84)
    mur(k, -l, l, toit, [porte, fenetre], -p, m, faite=0)
    mur(k, -l, l, toit, [], p - 0.018, m, faite=0, pas=0.145)
    for s in (-1, 1):                                        # longs pans, percés d'une fenêtre
        debut = len(k.parts)
        mur(k, -p + 0.019, p - 0.019, lambda _: cote + 0.012, [(-0.15, 0.15, 0.52, 0.84)], -l, m, pas=0.12)
        cadre(k, -0.15, 0.15, 0.52, 0.84, -l, blanc, croix=True)
        k.group(debut, (0, 0, 0), (0, 0, 90 * s))
        for y in (-1, 1):                                    # cornières blanches
            k.box((0.05, 0.012, cote - 0.045), (s * (l - 0.0185), y * (p + 0.0062), 0.03), blanc, r=0.002, seg=1)
            k.box((0.012, 0.045, cote - 0.02), (s * (l + 0.0062), y * (p - 0.0105), 0.03), blanc, r=0.002, seg=1)
    for i in range(9):                                       # plancher
        k.box((2 * l - 0.04, 0.109, 0.018), (0, -p + 0.0745 + 0.1113 * i, 0.044), bois, r=0.002, seg=1, grain=0, color=nuance(k, PIN))
    for x in (-0.45, 0, 0.45):
        k.box((0.05, 2 * p - 0.05, 0.043), (x, 0, 0), bois, r=0.002, seg=1, grain=1, color=nuance(k, "#c9b79a"))
    cadre(k, *porte[:2], 0.03, porte[3], -p, blanc, bas=False)
    cadre(k, *fenetre, -p, blanc, croix=True)
    debut = len(k.parts)                                     # volet ouvert à plat (l'autre côté est pris par la porte)
    for i in range(2):
        k.box((0.0475, 0.013, 0.36), (-0.0245 + 0.049 * i, 0, 0), blanc, r=0.002, seg=1, color="#e9e4d8")
    for z in (0.07, 0.26):
        k.box((0.088, 0.009, 0.026), (0, -0.0105, z), blanc, r=0.002, seg=1)
    k.group(debut, (fenetre[1] + 0.05, -p - 0.0225, 0.5), (0, 0, 5))
    jardiniere_fleurie(k, 0.28, -p - 0.0125, 0.385, 0.36, blanc)

    # portillon à mi-hauteur, percé d'un cœur, entrebâillé
    debut, w = len(k.parts), porte[1] - porte[0] - 0.012
    coeur = [(w / 2 + 0.0024 * 16 * math.sin(t) ** 3, 0.325 + 0.0024 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in (math.tau * i / 22 for i in range(22))]
    k.holes([(0, 0), (w, 0), (w, 0.47), (0, 0.47)], [coeur[::-1]], 0.018, (0, 0.009, 0), blanc, r=0.002, rot=(90, 0, 0))
    for z in (0.055, 0.395):
        k.box((w - 0.03, 0.013, 0.04), (w / 2, 0.0155, z), blanc, r=0.002, seg=1)
        k.box((0.13, 0.003, 0.016), (0.066, -0.0105, z + 0.012), "lib_metal_black", r=0.0008, seg=1)                                                                       # penture
    k.lathe([(0.006, 0), (0.0055, 0.012), (0.0115, 0.016), (0.0125, 0.021), (0.0095, 0.026), (0, 0.0275)], (w - 0.035, -0.0085, 0.25), "lib_metal_black", 10, rot=(90, 0, 0))
    k.group(debut, (porte[0] + 0.006, -p - 0.004, 0.07), (0, 0, -48))

    long, prof = l / math.cos(math.radians(pente)) + 0.1, 2 * p + 0.2       # toit de clins, chaque planche recouvre la suivante
    for s in (-1, 1):
        debut, pas = len(k.parts), (long - 0.02) / 6
        for i in range(6):
            k.box((pas + 0.022, prof, 0.014), (s * (pas * (i + 0.5) + 0.008), 0, 0.0065), bois, r=0.002, seg=1, rot=(0, -s * 5.6, 0), grain=1, color=nuance(k, "#c7b7a2", 0.22))
        for y in (-1, 1):                                    # planches de rive
            k.box((long, 0.016, 0.075), (s * (long / 2 - 0.004), y * (prof / 2 + 0.0085), -0.062), blanc, r=0.002, seg=1)
        k.group(debut, (0, 0, faite + 0.006), (0, s * pente, 0))
    k.prism([(-0.055, -0.043), (-0.05, -0.051), (0, -0.0105), (0.05, -0.051), (0.055, -0.043), (0, 0.0025)], prof + 0.02, (0, prof / 2 + 0.01, faite + 0.038), bois, r=0.0015, rot=(90, 0, 0), color=nuance(k, "#c7b7a2"))
    for w, h, z in ((0.1, 0.27, faite - 0.26), (0.135, 0.022, faite + 0.01)):                                                                                             # cheminée
        k.box((w, w, h), (0.3, 0.2, z), blanc, r=0.004, seg=1)
    k.cyl(0.026, 0.024, 0.05, (0.3, 0.2, faite + 0.031), "lib_metal_black", seg=14)

    def corde(t):                                            # guirlande de fanions sous le pignon
        return Vector((-0.37 + 0.74 * t, -prof / 2 - 0.0225, faite - 0.31 - 0.26 * t * (1 - t)))
    k.strands([[corde(i / 12) for i in range(13)]], 0.0022, "lib_petal", 3)
    fanions = Houppe(k)
    for i in range(7):
        a, b, ton = corde((i + 0.12) / 7), corde((i + 0.88) / 7), linear(("#c9745a", "#e3bb5c", "#7c9bb0", "#94a789")[i % 4])
        fanions.face([a, (a + b) / 2 + Vector((0, -0.01 + 0.006 * (i % 3), -0.105)), b], Vector((0, -1, 0.1)).normalized(), ton)
    fanions.poser("lib_petal", 0.001)


# --------------------------------------------------------------------------- petit vélo (roule vers +x)

R, HX = 0.2, 0.7                                             # rayon de roue, abscisse du moyeu avant


def sur(x, r, a, y=0.0):
    """Point à l'angle a (degrés) et au rayon r autour du moyeu d'abscisse x."""
    return x + r * math.cos(math.radians(a)), y, R + r * math.sin(math.radians(a))


def roue_enfant(k, x, large):
    n, chrome = 28, "lib_chrome"
    k.tube([sur(x, 0.18, 360 * i / n) for i in range(n)], 0.02, "lib_plastic", seg=7, closed=True, color="#f0e6d0")
    k.lathe([(0.152, -0.012), (0.1645, -0.012), (0.1645, 0.012), (0.152, 0.012), (0.152, -0.012)], (x, 0, R), chrome, n, rot=(90, 0, 0), color="#dfe2e3")
    k.lathe([(0.004, -large), (0.004, -0.03), (0.018, -0.027), (0.018, -0.0235), (0.011, -0.02), (0.011, 0.02), (0.018, 0.0235), (0.018, 0.027), (0.004, 0.03), (0.004, large)], (x, 0, R), chrome, 8, rot=(90, 0, 0))
    k.strands([[sur(x, 0.0165, 18 * j + (62 if (j // 2) % 2 else -62), (-1) ** j * 0.0245), sur(x, 0.153, 18 * j, (-1) ** j * 0.003)] for j in range(20)], 0.0012, chrome, 3)


@piece("velo_enfant", "Petit vélo à roulettes", "outdoor", "outdoor_decor", variants=[DOUX[0], DOUX[1], ("rose", "Rose poudré", "#d3a095"), ("creme", "Crème", "#e8dcc0")], styles=["jardin", "retro", "scandinave"],
       tags=["jardin", "vélo", "enfants", "roulettes", "panier", "jeux", "garage", "entrée"])
def velo_enfant(k):
    c, chrome, cuir, creme = "tint_lacquer", "lib_chrome", "lib_leather", "#f0e6d0"
    axe = Vector((-0.342, 0, 0.94))                          # axe de direction, du bas vers le haut
    tete, ped, selle = Vector((0.587, 0, 0.395)), Vector((0.3, 0, 0.2)), Vector((0.205, 0, 0.462))
    roue_enfant(k, 0, 0.06)
    roue_enfant(k, HX, 0.05)
    k.tube([tete, tete + axe * 0.115], 0.0185, c, seg=12)
    for a in (0.0, 0.103):
        k.tube([tete + axe * (a - 0.004), tete + axe * (a + 0.012)], 0.0215, chrome, seg=12)
    k.tube([ped, (0.4, 0, 0.232), (0.5, 0, 0.315), tete + axe * 0.03], 0.0172, c, seg=10, smooth=0.05)
    k.tube([(0.228, 0, 0.398), (0.33, 0, 0.352), (0.46, 0, 0.392), tete + axe * 0.088], 0.013, c, seg=10, smooth=0.05)
    k.tube([ped, selle], 0.0155, c, seg=10)
    k.cyl(0.0205, 0.0205, 0.064, (ped.x, 0.032, ped.z), c, seg=14, rot=(90, 0, 0))
    for s in (-1, 1):                                        # bases, haubans, fourche
        k.tube([(0.285, s * 0.022, 0.2), (0.2, s * 0.038, 0.2), (0.0, s * 0.052, R)], 0.0085, c, seg=8)
        k.tube([(0.218, s * 0.014, 0.425), (0.17, s * 0.036, 0.375), (0.0, s * 0.052, R)], 0.007, c, seg=8)
        k.taper([tete + Vector((0, s * 0.036, -0.012)), tete + Vector((0.03, s * 0.042, -0.08)), (HX, s * 0.046, R)], 0.0115, 0.0075, c, step=0.05, seg=8)
        for x, y in ((0, 0.058), (HX, 0.05)):
            k.cyl(0.0075, 0.0075, 0.01, (x, s * y, R), chrome, seg=6, rot=(-90 * s, 0, 0), bevel=0)
        # roulettes sur leur béquille
        k.sweep([(-0.012, s * 0.064, R + 0.03), (-0.012, s * 0.066, R - 0.03), (-0.014, s * 0.092, 0.105), (-0.014, s * 0.132, 0.062), (-0.014, s * 0.14, 0.05)], (0.026, 0.004), chrome, up=(0, 1, 0), corner=0.0015, tip=0.001, n=1)
        k.lathe([(0, -0.012), (0.05, -0.012), (0.057, -0.005), (0.057, 0.005), (0.05, 0.012), (0.041, 0.012), (0.036, 0.009), (0.017, 0.009), (0, 0.0135)], (-0.014, s * 0.158, 0.057), "lib_plastic", 18, rot=(-90 * s, 0, 0), color=creme)
    k.tube([tete + Vector((0, -0.045, -0.012)), tete + Vector((0, 0.045, -0.012))], 0.0125, c, seg=8)
    for x, a0, a1 in ((0, 8, 188), (HX, 62, 190)):           # garde-boue
        n = round((a1 - a0) / 13)
        k.sheet([[sur(x, 0.212 + h, a0 + (a1 - a0) * i / n, y) for y, h in ((-0.024, -0.007), (-0.0155, 0.0003), (0, 0.003), (0.0155, 0.0003), (0.024, -0.007))] for i in range(n + 1)], c, thick=0.0012)
    k.prism([(0.15 + x, z) for x, z in pilule(0.15, 0.041, 7)], 0.012, (0, -0.036, R), c, r=0.004, rot=(90, 0, 0))                                          # carter de chaîne
    k.tube([(ped.x, -0.062, R), (ped.x, 0.062, R)], 0.0075, chrome, seg=8)
    for s, a in ((-1, -28), (1, 152)):                       # manivelles, pédales
        x, _, z = ped.x + 0.092 * math.cos(math.radians(a)), 0, R + 0.092 * math.sin(math.radians(a))
        k.tube([(ped.x, s * 0.058, R), (x, s * 0.066, z)], 0.0085, chrome, seg=8)
        k.tube([(x, s * 0.06, z), (x, s * 0.09, z)], 0.005, chrome, seg=6)
        k.box((0.062, 0.07, 0.019), (x, s * 0.11, z - 0.0095), cuir, r=0.004, seg=1)
    # guidon relevé, poignées, sonnette
    pot = tete + axe * 0.2
    k.tube([tete + axe * 0.1, pot], 0.0112, chrome, seg=10)
    demi = [(pot.x + 0.002, 0.05, pot.z + 0.006), (pot.x - 0.004, 0.1, pot.z + 0.05), (pot.x - 0.018, 0.15, pot.z + 0.083), (pot.x - 0.05, 0.205, pot.z + 0.09), (pot.x - 0.115, 0.236, pot.z + 0.084)]
    k.tube([(x, -y, z) for x, y, z in demi[::-1]] + [(pot.x + 0.002, 0, pot.z)] + demi, 0.0092, chrome, seg=8, smooth=0.035)
    for s in (-1, 1):
        k.tube([(pot.x - 0.052, s * 0.206, pot.z + 0.09), (pot.x - 0.08, s * 0.2215, pot.z + 0.088), (pot.x - 0.12, s * 0.2385, pot.z + 0.0835)], [0.0142, 0.0132, 0.0148], cuir, seg=10)
    k.lathe([(0.021, 0), (0.0205, 0.005), (0.0155, 0.013), (0.0065, 0.017), (0, 0.0175)], (pot.x - 0.012, 0.128, pot.z + 0.082), chrome, 12)
    # selle
    dessus = selle + Vector((-0.028, 0, 0.075))
    k.tube([selle, dessus], 0.0115, chrome, seg=10)
    k.tube([selle - Vector((-0.002, 0, 0.006)), selle + Vector((-0.006, 0, 0.016))], 0.0195, chrome, seg=12)
    k.loft([[(dessus.x + x, u, dessus.z + zc + v) for u, v in oval(2 * b, h, 14, 2.5)] for x, b, h, zc in ((-0.092, 0.03, 0.02, 0.024), (-0.086, 0.055, 0.034, 0.023), (-0.06, 0.066, 0.042, 0.021), (-0.02, 0.06, 0.042, 0.017),
           (0.02, 0.04, 0.038, 0.014), (0.065, 0.024, 0.033, 0.014), (0.105, 0.019, 0.028, 0.013), (0.12, 0.01, 0.015, 0.012))], cuir)
    # panier d'osier, sanglé au guidon
    bx, bz = pot.x + 0.118, pot.z - 0.075
    formes = ((0.115, 0.17, 0.0), (0.125, 0.182, 0.006), (0.158, 0.222, 0.12), (0.162, 0.228, 0.132))
    anneaux = [[(bx + 0.012 * z / 0.13 + x, y, bz + z) for x, y in rounded_rect(a, b, 0.045, 4)] for a, b, z in formes]
    dedans = [[(bx + 0.012 * z / 0.13 + x, y, bz + z) for x, y in rounded_rect(a - 0.01, b - 0.01, 0.041, 4)] for a, b, z in formes[:0:-1]]
    k.loft([*anneaux, *dedans, [(x, y, bz + 0.005) for x, y, _ in dedans[-1]]], "lib_rattan")
    k.tube(anneaux[-1], 0.0062, "lib_rattan", seg=5, closed=True)
    for s in (-1, 1):
        k.box((0.024, 0.015, 0.004), (bx - 0.074, s * 0.045, bz + 0.112), cuir, r=0.001, seg=1)
    k.sphere(0.043, (bx + 0.012, 0.03, bz + 0.05), "lib_plastic", sub=2, color="#d99a5b")
    k.group(0, (-0.35, 0, 0))


# --------------------------------------------------------------------------- ping-pong

@piece("table_ping_pong", "Table de ping-pong", "outdoor", "outdoor_decor", variants=[("bleu", "Bleu", "#4f7593"), ("vert", "Vert", "#4d7561"), ("gris", "Gris", "#6d7479"), ("terracotta", "Terracotta", "#a9694f")], styles=["jardin", "contemporain"],
       tags=["jardin", "terrasse", "ping-pong", "tennis de table", "raquettes", "filet", "sport", "jeux", "table pliante"])
def table_ping_pong(k):
    m, noir, trait, k.net = "tint_lacquer", "lib_metal_black", "lib_accent", True
    l, d, z, blanc = 2.74, 1.525, 0.76, "#f4f2ea"
    for s in (-1, 1):
        x = s * (l / 4 + 0.0015)
        k.box((l / 2 - 0.003, d, 0.009), (x, 0, z - 0.009), m, r=0.0025, seg=1)
        for y in (-1, 1):                                    # traits : bords, puis milieu
            k.box((l / 2 - 0.006, 0.02, 0.0009), (x, y * (d / 2 - 0.0125), z), trait, r=0, color=blanc)
            k.box((l / 2 - 0.06, 0.022, 0.048), (x, y * (d / 2 - 0.045), z - 0.0575), noir, r=0.002, seg=1)                       # ceinture d'acier
        k.box((0.02, d - 0.0452, 0.0009), (s * (l / 2 - 0.0125), 0, z), trait, r=0, color=blanc)
        k.box((l / 2 - 0.026, 0.003, 0.0009), (s * (l / 4 - 0.008), 0, z), trait, r=0, color=blanc)
        for q in (0.03, l / 4, l / 2 - 0.045):
            k.box((0.022, d - 0.115, 0.046), (s * q, 0, z - 0.057), noir, r=0.002, seg=1)
        for y in (-1, 1):                                    # pied du bout, réglable, et sa jambe de force
            k.tube([(s * 1.13, y * 0.6, z - 0.05), (s * 1.13, y * 0.6, 0.03)], 0.02, noir, seg=9)
            k.cyl(0.027, 0.025, 0.032, (s * 1.13, y * 0.6, 0), "lib_rubber", seg=12)
            planche(k, (s * 1.12, y * 0.574, 0.36), (s * 0.7, y * 0.574, z - 0.05), 0.024, 0.005, noir, (0, 1, 0), "#d8d8d8")
            k.tube([(s * 0.2, y * 0.5, z - 0.055), (s * 0.27, y * 0.5, 0.17), (s * 0.27, y * 0.5, 0.075)], 0.0175, noir, seg=8)                             # chariot central
            k.lathe([(0, -0.016), (0.055, -0.016), (0.068, -0.012), (0.071, -0.004), (0.071, 0.004), (0.068, 0.012), (0.055, 0.016), (0.05, 0.01), (0.024, 0.01), (0.02, 0.018), (0, 0.018)], (s * 0.27, y * 0.536, 0.071), "lib_rubber", 18, rot=(90 * -y, 0, 0))
            k.tube([(s * 0.27, y * 0.5, 0.071), (s * 0.27, y * 0.556, 0.071)], 0.007, noir, seg=8)
        k.tube([(s * 1.13, -0.6, 0.3), (s * 1.13, 0.6, 0.3)], 0.014, noir, seg=8)
        k.tube([(s * 0.262, -0.5, 0.2), (s * 0.262, 0.5, 0.2)], 0.0145, noir, seg=8)
    for y in (-1, 1):                                        # longerons du chariot, poteaux du filet
        k.tube([(-0.262, y * 0.4, 0.2), (0.262, y * 0.4, 0.2)], 0.0125, noir, seg=8)
        k.box((0.05, 0.13, 0.012), (0, y * 0.815, z - 0.024), noir, r=0.003, seg=1)
        k.box((0.05, 0.05, 0.006), (0, y * 0.738, z + 0.0002), noir, r=0.002, seg=1)
        k.box((0.05, 0.012, 0.03), (0, y * (d / 2 + 0.0085), z - 0.024), noir, r=0.002, seg=1)
        k.tube([(0, y * 0.898, z - 0.03), (0, y * 0.898, z + 0.158)], 0.0085, noir, seg=10)
        k.sphere(0.0105, (0, y * 0.898, z + 0.152), noir, sub=2)

    def tension(y):                                          # le bord du filet fléchit d'un demi-centimètre au milieu
        return z + 0.152 - 0.005 * (1 - (y / 0.89) ** 2)
    ys = [0.89 * (i / 6 - 1) for i in range(13)]
    k.sheet([[(0, y, z + 0.0035 + (tension(y) - z - 0.0035) * t) for y in ys] for t in (0, 0.5, 1)], "lib_voile", color="#3c4a50")
    for e in (-1, 1):
        k.sheet([[(e * 0.0016, y, tension(y) + dz) for y in ys] for dz in (-0.0125, 0.0025)], trait, thick=0.0008, flip=e < 0, color=blanc)

    def raquette(at, rot, ton):
        debut = len(k.parts)
        lame = [(0.075 * math.cos(math.radians(q)), 0.079 * math.sin(math.radians(q))) for q in range(-52, 233, 19)]
        manche_ = [(-0.02, -0.077), (-0.0135, -0.095), (-0.0135, -0.1), (0.0135, -0.1), (0.0135, -0.095), (0.02, -0.077)]
        k.prism([*lame, *manche_], 0.006, (0, 0, 0.0022), "lib_oak", r=0.0012, color="#f3dfbf")
        for h, c in ((0.0005, "#3a3c3f"), (0.0083, ton)):
            k.prism([(x * 0.975, y * 0.975) for x, y in lame], 0.0018, (0, 0, h), trait, r=0.0005, color=c)
        k.loft([[(u, y, 0.0052 + v) for u, v in oval(w, h, 12, 2.6)] for y, w, h in ((-0.084, 0.026, 0.013), (-0.09, 0.0275, 0.0205), (-0.14, 0.0275, 0.0215), (-0.178, 0.033, 0.0225), (-0.182, 0.031, 0.0205))], "lib_oak", color="#d9b184")
        k.group(debut, at, rot)
    raquette((-0.86, -0.34, z + 0.0068), (0, 0, 205), "#a94a3f")
    raquette((0.78, 0.31, z + 0.0068), (0, 0, 40), "#a94a3f")
    k.sphere(0.02, (-0.7, -0.44, z + 0.001), trait, sub=2, color="#f2efe4")
    k.surface(z)
