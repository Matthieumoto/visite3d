"""Cuisine, deuxième allure : façades lisses sans poignée (gorge), plan mince en quartz clair ; îlot bar, billot, kitchenette.

S'aligne sur cuisine.py : plan à 0,91 m, profondeur 0,60 m, même nu de façade, même plinthe, meubles hauts au même niveau.
Une gorge en alu court sous le plan et entre deux tiroirs, à la même hauteur partout : les lignes se prolongent d'un meuble à l'autre.
"""
import math

import bmesh

from kit import at_z, bm_holes, bm_prism, piece, rounded_rect, uv_box
from pieces.cuisine import (AVANT, DOS, JEU, PLAN, Z0, assiette, bocal, bol, col_de_cygne, cuve, decale, egouttoir_raye,
                            plaque_induction, tasse)
from pieces.rangements import lattes, pile, roulette

LISSES = [("blanc", "Blanc mat", "#efeee9"), ("cachemire", "Cachemire", "#cdbfab"), ("foret", "Vert forêt", "#44574a"), ("graphite", "Graphite", "#3c3f43")]
ALLURE = ["contemporain", "japandi", "scandinave"]
EPQ = 0.02                                       # épaisseur du quartz
ZQ = PLAN - EPQ                                  # dessous du plan
GORGE = 0.035                                    # hauteur d'une gorge
ZF = ZQ - GORGE                                  # haut des façades sous le plan
MILIEU = 0.47                                    # bas de la gorge entre deux tiroirs
CORPS, CREUX = AVANT + 0.0245, AVANT + 0.052     # nu de la caisse, fond des gorges
HAV, HDOS, HAUT = -0.14, 0.175, 0.6985           # meubles hauts : nu des façades, mur, hauteur
ACCROCHE = 1.46                                  # façades au même niveau que celles des meubles hauts à cadre


# --------------------------------------------------------------------------- éléments communs

def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def quartz(k, contour, trous=(), net=None, z=ZQ, h=EPQ):
    """Dalle de quartz, chants adoucis ; net(p) = arêtes laissées vives (bouts qui touchent un voisin ou le mur)."""
    bm = bm_holes(contour, trous, h, 0)
    vives = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6 and e.calc_face_angle(0) > 1
             and not (net and net((e.verts[0].co + e.verts[1].co) / 2))]
    bmesh.ops.bevel(bm, geom=vives, offset=0.002, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
    uv_box(bm, (0, 0), 0)
    return k.add(bm, "lib_quartz", (0, 0, z), keep_uv=True)


def plan_quartz(k, x0, x1, trous=()):
    return quartz(k, rect(x0, x1, -DOS, DOS), trous, lambda p: min(abs(p.x - x0), abs(p.x - x1), DOS - p.y) < 1e-4)


def gorge(k, long, g, haut=None, at=(0, 0, 0), rot=(0, 0, 0)):
    """Profilé alu creux, le long de X. g = haut de la façade du dessous ; haut = bas de celle du dessus (None : le plan ferme la gorge)."""
    y0, y1, fin = AVANT + 0.0205, CREUX, haut or g + GORGE
    quart = [(math.cos(a), math.sin(a)) for a in [math.pi / 2 * i / 4 for i in range(5)]]
    profil = [(y1 + 0.001, g - 0.017), (y0, g - 0.017)] + [(y0 + (y1 - y0) * c, g + 0.01 - 0.024 * s) for c, s in quart[::-1]]
    if haut:
        profil += [(y0 + (y1 - y0) * c, haut - 0.01 + 0.024 * s) for c, s in quart] + [(y0, haut + 0.017), (y1 + 0.001, haut + 0.017)]
    else:
        profil += [(y1, fin), (y1 + 0.001, fin)]
    return k.extrude(profil, long, at, "lib_steel", rot=rot)


def caisse(k, x0, x1, gorges=(ZF,), z0=Z0, z1=ZQ, vide=None, sombre=None, socle=True):
    """Caisse entaillée d'une gorge au-dessus de chaque cote de `gorges`, fond sombre dans les jeux, plinthe en retrait.
    vide = hauteur au-dessus de laquelle il ne reste que les parois (cuve, four) ; sombre = haut du fond sombre."""
    w, xc, bas = x1 - x0, (x0 + x1) / 2, z0
    k.net = True                                          # une façade laquée reste plane à la lumière
    profil = [(DOS, z0), (CORPS, z0)]

    def ombre(za, zb):
        zb = min(zb, sombre or zb)
        if zb - za > 0.005:
            k.box((w - 0.003, 0.0025, zb - za - 0.002), (xc, CORPS - 0.002, za + 0.001), "lib_plastic_dark", r=0)
    for g in gorges:
        dessus = g + GORGE if g + GORGE < z1 - 1e-6 else None
        ombre(bas, g - 0.017)
        gorge(k, w, g, dessus, (xc, 0, 0))
        profil += [(CORPS, g - 0.017), (CREUX + 0.001, g - 0.017), (CREUX + 0.001, dessus + 0.017 if dessus else z1)]
        if dessus:
            profil.append((CORPS, dessus + 0.017))
        bas = dessus + 0.017 if dessus else z1
    if bas < z1:
        ombre(bas, z1)
        profil.append((CORPS, z1))
    profil.append((DOS, z1))
    if vide:
        for s in (-1, 1):
            k.extrude(profil, 0.018, (xc + s * (w / 2 - 0.009), 0, 0), "tint_lacquer")
        k.box((w - 0.036, DOS - CORPS, vide - z0), (xc, (DOS + CORPS) / 2, z0), "tint_lacquer", r=0)
        k.box((w - 0.036, 0.008, z1 - vide), (xc, DOS - 0.005, vide), "tint_lacquer", r=0)
    else:
        k.extrude(profil, w, (xc, 0, 0), "tint_lacquer")
    if socle:
        ys = AVANT + 0.055
        k.box((w, DOS - ys, z0 + 0.001), (xc, (DOS + ys) / 2, 0), "tint_lacquer", r=0)


def facade(k, x0, x1, z0, z1, avant=AVANT):
    """Façade lisse, jeu de 3 mm avec ses voisines."""
    return k.front(x1 - x0 - JEU, z1 - z0 - JEU, ((x0 + x1) / 2, avant, z0 + JEU / 2), "tint_lacquer", r=0.0015)


def tiroirs_lisses(k, x0, x1):
    """Grand tiroir, gorge, puis deux tiroirs : la ligne du milieu est la même sur tous les meubles."""
    for z0, z1 in ((Z0, MILIEU), (MILIEU + GORGE, 0.705), (0.705, ZF)):
        facade(k, x0, x1, z0, z1)


def reglette(k, long, x, y, z, mat="lib_steel"):
    """Réglette lumineuse sous un panneau dont le dessous est à z."""
    k.box((long, 0.02, 0.006), (x, y, z - 0.006), mat, r=0.001, seg=1)
    k.box((long - 0.004, 0.012, 0.0022), (x, y, z - 0.0075), "lib_bulb", r=0)


def cocotte(k, at, r=0.125, couleur="#b4472f", mat="lib_accent", bouton="lib_steel", seg=30):
    """Cocotte en fonte émaillée : couvercle bombé, deux anses pleines."""
    x, y, z = at
    h = r * 0.92
    k.lathe([(0, 0), (r * 0.86, 0), (r * 0.93, 0.006), (r * 0.985, 0.03), (r, h * 0.55), (r, h - 0.006), (r * 1.025, h - 0.004), (r * 1.025, h + 0.004), (r * 0.98, h + 0.009),
             (r * 0.72, h + 0.03), (r * 0.36, h + 0.042), (0, h + 0.045)], at, mat, seg, color=couleur)
    k.lathe([(0, 0), (0.008, 0), (0.007, 0.01), (0.019, 0.016), (0.02, 0.022), (0.012, 0.028), (0, 0.029)], (x, y, z + h + 0.044), bouton, 14)
    for s in (-1, 1):
        k.tube([(x + s * (r - 0.004), y - 0.042, z + h * 0.74), (x + s * (r + 0.022), y - 0.034, z + h * 0.78), (x + s * (r + 0.031), y, z + h * 0.79),
                (x + s * (r + 0.022), y + 0.034, z + h * 0.78), (x + s * (r - 0.004), y + 0.042, z + h * 0.74)], 0.0075, mat, seg=8, smooth=0.018, color=couleur)


def assiettes(k, r, at, n, mat="lib_accent", clair="#f0ebe0", fonce="#cfc3ae", seg=20):
    """Pile de n assiettes : entières en bas et en haut, seule l'aile se voit au milieu."""
    x, y, z = at
    for i in range(n):
        c, zi = fonce if i % 3 == 2 else clair, z + i * 0.0078
        if i in (0, n - 1):
            assiette(k, r, (x, y, zi), mat, color=c, seg=seg)
        else:
            k.lathe([(r * 0.62, 0.003), (r * 0.985, 0.0165), (r, 0.0187), (r * 0.985, 0.0208), (r * 0.62, 0.006)], (x, y, zi), mat, seg, color=c)


# --------------------------------------------------------------------------- meubles bas

def rainures(k, x0, x1, y0, y1, z, n=6):
    """Paillasse taillée dans le quartz : n rainures qui se creusent vers la cuve (côté x0)."""
    pas = (y1 - y0) / n
    xs = ((x0, 0), (x0 + 0.012, 0.8), (x0 + 0.035, 1), (x1 - 0.05, 0.55), (x1 - 0.014, 0.35), (x1, 0))
    ys = [(y0, 0)] + [(y0 + pas * (i + 0.5) + dy, p) for i in range(n) for dy, p in ((-0.0065, 0), (-0.004, 0.72), (0, 1), (0.004, 0.72), (0.0065, 0))] + [(y1, 0)]
    k.sheet([[(x, y, z - 0.0042 * p * q) for x, q in xs] for y, p in ys], "lib_quartz")


@piece("lisse_evier_120", "Meuble évier lisse 120", "kitchen", "kitchen_base", variants=LISSES, styles=ALLURE,
       tags=["cuisine", "évier", "sans poignée", "meuble bas", "robinet", "quartz", "plan de travail"])
def lisse_evier_120(k):
    caisse(k, -0.6, 0.6, vide=0.64)
    for s in (-1, 1):
        facade(k, min(0, s * 0.6), max(0, s * 0.6), Z0, ZF)
    x, y, w, p = -0.2, -0.025, 0.54, 0.4
    plan_quartz(k, -0.6, 0.6, (decale(rounded_rect(w, p, 0.045, 5), x, y), rect(0.115, 0.52, y - 0.18, y + 0.18)))
    cuve(k, x, y, w + 0.005, p + 0.005, ZQ + 0.0005, 0.19)
    rainures(k, 0.115, 0.52, y - 0.18, y + 0.18, PLAN)
    col_de_cygne(k, x, 0.232, PLAN, h=0.25, r=0.095, mat="lib_metal_black")
    k.lathe([(0, 0), (0.019, 0), (0.019, 0.004), (0.0125, 0.007), (0.0125, 0.045), (0.0145, 0.047), (0.0145, 0.06), (0, 0.061)], (x + 0.17, 0.232, PLAN), "lib_metal_black", 18)
    k.tube([(x + 0.17, 0.232, PLAN + 0.053), (x + 0.17, 0.185, PLAN + 0.056), (x + 0.17, 0.165, PLAN + 0.047)], 0.0048, "lib_metal_black", seg=8, smooth=0.012)
    k.surface(PLAN)


@piece("lisse_60_tiroirs", "Meuble bas lisse 3 tiroirs 60", "kitchen", "kitchen_base", variants=LISSES, styles=ALLURE,
       tags=["cuisine", "meuble bas", "tiroirs", "casserolier", "sans poignée", "quartz", "plan de travail"])
def lisse_60_tiroirs(k):
    caisse(k, -0.3, 0.3, (MILIEU, ZF))
    tiroirs_lisses(k, -0.3, 0.3)
    plan_quartz(k, -0.3, 0.3)
    k.surface(PLAN)


@piece("lisse_80_portes", "Meuble bas lisse 2 portes 80", "kitchen", "kitchen_base", variants=LISSES, styles=ALLURE,
       tags=["cuisine", "meuble bas", "portes", "sans poignée", "quartz", "plan de travail"])
def lisse_80_portes(k):
    caisse(k, -0.4, 0.4)
    facade(k, -0.4, 0, Z0, ZF)
    facade(k, 0, 0.4, Z0, ZF)
    plan_quartz(k, -0.4, 0.4)
    k.surface(PLAN)


def barre_plate(k, x, z, long, y=AVANT):
    """Poignée d'appareil : lame d'acier sur deux tiges, sous l'aplomb du plan."""
    k.box((long, 0.009, 0.017), (x, y - 0.0295, z - 0.0085), "lib_steel", r=0.002, seg=1)
    for s in (-1, 1):
        k.box((0.012, 0.027, 0.01), (x + s * (long / 2 - 0.03), y - 0.0125, z - 0.005), "lib_steel", r=0.0015, seg=1)


def four_noir(k, x, z, w=0.594, h=0.594):
    """Four tout en verre noir : bandeau tactile, porte vitrée, plat à gratin sur la grille."""
    y, b = AVANT, 0.092
    k.box((w, 0.02, b), (x, y + 0.01, z + h - b), "lib_screen", r=0.0015, seg=1)
    k.digits("19:20", (x, y - 0.0006, z + h - b / 2 - 0.011), 0.022, "lib_steel")
    for s in (-1, 1):
        k.ring(0.0105, 0.0122, (x + s * 0.22, y - 0.0006, z + h - b / 2), "lib_steel", n=24, rot=(90, 0, 0))
        for i in range(3):
            k.box((0.011, 0.0008, 0.0018), (x + s * (0.095 + i * 0.032), y - 0.0004, z + h - b / 2 - 0.001), "lib_steel", r=0)
    hp = h - b - 0.004
    vitre = decale(rounded_rect(w - 0.13, hp - 0.17, 0.014, 4), 0, hp / 2 - 0.018)
    k.holes(rect(-w / 2, w / 2, 0, hp), [vitre], 0.02, (x, y + 0.02, z), "lib_screen", r=0.0015, rot=(90, 0, 0))
    k.box((w - 0.12, 0.003, hp - 0.16), (x, y + 0.008, z + 0.062), "lib_glass", r=0, color="#4a5054")
    cw, ch, cp, cz = w - 0.1, hp - 0.14, 0.34, z + 0.052
    cavite = [[(x + a * cw / 2, yy, cz + ch * (0.5 + c / 2)) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for yy in (y + 0.021, y + 0.021 + cp)]
    k.loft([cavite[1], cavite[0]], "lib_plastic_dark", caps=(True, False), flip=True)
    zg = cz + 0.09
    for i in range(11):
        k.box((0.003, cp - 0.04, 0.003), (x + (i / 10 - 0.5) * (cw - 0.03), y + 0.03 + cp / 2, zg), "lib_steel", r=0)
    k.box((cw - 0.004, 0.005, 0.005), (x, y + 0.05, zg - 0.004), "lib_steel", r=0)
    plat = [at_z(rounded_rect(0.3 * q, 0.2 * q, 0.03, 4), zz, x, y + 0.03 + cp / 2) for q, zz in ((0.88, zg + 0.003), (0.93, zg + 0.008), (1, zg + 0.055), (0.96, zg + 0.055), (0.92, zg + 0.043))]
    k.loft(plat, "lib_steel", color="#f4f0e6")
    k.box((cw - 0.01, 0.012, 0.004), (x, y + 0.05, cz + ch - 0.006), "lib_steel", r=0)
    barre_plate(k, x, z + hp - 0.04, w - 0.1)


@piece("lisse_four_60", "Meuble four lisse et plaque 60", "kitchen", "kitchen_base", variants=LISSES, styles=ALLURE,
       tags=["cuisine", "four", "plaque", "induction", "cuisson", "sans poignée", "électroménager"])
def lisse_four_60(k):
    caisse(k, -0.3, 0.3, vide=0.258, sombre=0.258)
    facade(k, -0.3, 0.3, Z0, 0.26)
    four_noir(k, 0, ZF - 0.594)
    plan_quartz(k, -0.3, 0.3)
    plaque_induction(k, 0, 0.005, PLAN - 0.0044)
    k.surface(PLAN + 0.001)


@piece("lisse_angle_90", "Meuble d'angle lisse 90", "kitchen", "kitchen_base", variants=LISSES, styles=ALLURE,
       tags=["cuisine", "meuble bas", "angle", "coin", "sans poignée", "quartz", "plan de travail"])
def lisse_angle_90(k):
    m, f = 0.45, 0.115                                    # demi-côté ; nu des deux façades du creux
    corps, creux = f - (CORPS - AVANT), f - (CREUX - AVANT)

    def equerre(c):
        return [(-m, m), (-m, -m), (c, -m), (c, -c), (m, -c), (m, m)]
    k.prism(equerre(corps), ZF - 0.017 - Z0, (0, 0, Z0), "tint_lacquer", r=0)
    k.prism(equerre(creux - 0.001), ZQ - ZF + 0.017, (0, 0, ZF - 0.017), "tint_lacquer", r=0)
    k.prism(equerre(f - 0.055), Z0 + 0.001, (0, 0, 0), "tint_lacquer", r=0)
    c = corps + 0.0032
    k.prism([(corps - 0.005, 0.0015 - m), (c, 0.0015 - m), (c, -c), (m - 0.0015, -c), (m - 0.0015, 0.005 - corps), (corps - 0.005, 0.005 - corps)],
            ZF - 0.019 - Z0, (0, 0, Z0 + 0.001), "lib_plastic_dark", r=0)
    long, milieu = m - creux, (m + creux) / 2
    gorge(k, long, ZF, at=(milieu, -f - AVANT, 0))
    gorge(k, long, ZF, at=(f + AVANT, -milieu, 0), rot=(0, 0, 90))
    w, h = m - f - JEU * 1.5, ZF - Z0 - JEU
    k.front(w, h, ((f + m) / 2 + JEU / 4, -f, Z0 + JEU / 2), "tint_lacquer", r=0.0015)
    k.front(w, h, (f, -(f + m) / 2 - JEU / 4, Z0 + JEU / 2), "tint_lacquer", r=0.0015, rot=(0, 0, 90))
    e = f + 0.035
    quartz(k, equerre(e), net=lambda p: max(abs(p.x), abs(p.y)) > m - 1e-4)
    k.surface(PLAN)


# --------------------------------------------------------------------------- meubles hauts

def coffre_haut(k, w, z0, z1):
    """Caisse d'un meuble haut et fond sombre dans les jeux."""
    y0, k.net = HAV + 0.0245, True
    k.box((w, HDOS - y0, z1 - z0), (0, (HDOS + y0) / 2, z0), "tint_lacquer", r=0.001, seg=1)
    k.box((w - 0.003, 0.0025, z1 - z0 - 0.004), (0, y0 - 0.002, z0 + 0.002), "lib_plastic_dark", r=0)


@piece("lisse_haut_80", "Meuble haut relevable 80", "kitchen", "kitchen_wall", mount="wall", mount_height=ACCROCHE, variants=LISSES, styles=ALLURE,
       tags=["cuisine", "meuble haut", "placard", "porte relevable", "sans poignée"])
def lisse_haut_80(k):
    coffre_haut(k, 0.8, 0.022, HAUT)                      # la porte descend plus bas que la caisse : on la prend par dessous
    k.front(0.8 - JEU, 0.335, (0, HAV, 0), "tint_lacquer", r=0.0015)
    k.front(0.8 - JEU, HAUT - 0.36, (0, HAV, 0.36), "tint_lacquer", r=0.0015)
    k.box((0.797, 0.001, 0.037), (0, HAV + 0.0202, 0.329), "lib_steel", r=0)
    reglette(k, 0.72, 0, HAV + 0.075, 0.022)


@piece("lisse_haut_60", "Meuble haut lisse à niche 60", "kitchen", "kitchen_wall", mount="wall", mount_height=ACCROCHE, variants=LISSES, styles=ALLURE,
       tags=["cuisine", "meuble haut", "placard", "niche", "étagère", "tasses", "bols", "livres"])
def lisse_haut_60(k):
    n, b = 0.225, "lib_oak"
    coffre_haut(k, 0.6, n, HAUT)
    k.front(0.6 - JEU, HAUT - n, (0, HAV, n), "tint_lacquer", r=0.0015)
    prof, yc = HDOS - HAV, (HDOS + HAV) / 2
    k.box((0.6, prof, 0.018), (0, yc, 0), b, r=0.0015, seg=1, grain=0)
    k.box((0.564, prof - 0.03, 0.014), (0, yc + 0.012, n - 0.014), b, r=0, grain=0)
    for s in (-1, 1):
        k.box((0.018, prof, n - 0.0195), (s * 0.291, yc, 0.018), b, r=0.0015, seg=1, grain=2)
    k.box((0.564, 0.006, n - 0.02), (0, HDOS - 0.005, 0.018), b, r=0, grain=0)
    reglette(k, 0.5, 0, HAV + 0.06, n - 0.014, "lib_plastic_dark")
    z = 0.018
    for i, c in enumerate(("#e9e2d4", None, "#d6cbb7")):
        bol(k, 0.066, (-0.195, 0.03, z + i * 0.0205), "lib_ceramic", color=c, seg=24)
    for x, y, c, cap in ((-0.07, 0.055, None, 20), (-0.045, -0.055, "#a9b29b", -50), (0.045, 0.03, "#c98f6c", 35)):
        debut = len(k.parts)
        tasse(k, (0, 0, 0), "lib_ceramic", color=c, seg=20)
        k.group(debut, (x, y, z), (0, 0, cap))
    haut = pile(k, 0.185, 0.02, z, [(0.17, 0.225, 0.026, "#59697a"), (0.16, 0.21, 0.02, "#e6dcc6"), (0.15, 0.19, 0.022, "#b0674a")], cap=4)
    k.lathe([(0, 0), (0.026, 0), (0.03, 0.004), (0.036, 0.034), (0.034, 0.055), (0.03, 0.055), (0.03, 0.036), (0, 0.03)], (0.185, 0.02, haut), "lib_ceramic", 20, color="#efe9dc")


# --------------------------------------------------------------------------- colonnes

@piece("lisse_colonne_four_60", "Colonne four et micro-ondes 60", "kitchen", "kitchen_tall", variants=LISSES, styles=ALLURE,
       tags=["cuisine", "colonne", "four", "micro-ondes", "encastré", "sans poignée", "électroménager"])
def lisse_colonne_four_60(k):
    zb, zm, zh = 0.70, 1.301, 1.683
    caisse(k, -0.3, 0.3, (MILIEU,), z1=zb)
    facade(k, -0.3, 0.3, Z0, MILIEU)
    facade(k, -0.3, 0.3, MILIEU + GORGE, zb)
    for s in (-1, 1):
        k.box((0.0028, DOS - AVANT - 0.02, zh - 0.018 - zb), (s * 0.2986, (DOS + AVANT + 0.02) / 2, zb), "tint_lacquer", r=0)
    k.box((0.59, 0.008, zh - 0.018 - zb), (0, DOS - 0.005, zb), "tint_lacquer", r=0)
    four_noir(k, 0, zb + 0.003)
    # micro-ondes : même verre, fenêtre tramée, même poignée
    y, hm = AVANT, zh - zm - 0.003
    k.box((0.594, 0.02, hm), (0, y + 0.01, zm), "lib_screen", r=0.0015, seg=1)
    k.box((0.42, 0.0008, 0.2), (0, y - 0.0003, zm + 0.05), "lib_plastic_dark", r=0)
    for i in range(1, 16):
        k.box((0.41, 0.0004, 0.0014), (0, y - 0.0008, zm + 0.05 + i * 0.0125), "lib_screen", r=0)
    k.digits("800", (0.235, y - 0.0006, zm + hm - 0.045), 0.015, "lib_steel")
    for i in range(4):
        k.box((0.01, 0.0008, 0.0018), (-0.24 + i * 0.03, y - 0.0004, zm + hm - 0.038), "lib_steel", r=0)
    barre_plate(k, 0, zm + hm - 0.075, 0.494)
    caisse(k, -0.3, 0.3, (zh,), z0=zh - 0.018, z1=2.15, socle=False)
    facade(k, -0.3, 0.3, zh + GORGE, 2.15)


def garnir_garde_manger(k, z, ze):
    """Bocaux, huile et citrons sur le plan (z) ; assiettes, bols et tasses sur l'étagère (ze)."""
    for x, y, h, plein, c in ((-0.315, 0.12, 0.2, 0.8, "#e3c27c"), (-0.21, 0.15, 0.165, 0.7, "#f0e8d6"), (-0.222, 0.035, 0.13, 0.75, "#54331f"), (-0.105, 0.13, 0.19, 0.6, "#b5653a")):
        bocal(k, (x, y, z), h, plein, c, seg=16)
    for x, y, h, c in ((0.015, 0.17, 0.215, "#c9c06a"), (0.09, 0.19, 0.18, "#8a4a35")):
        k.lathe([(0, 0), (0.03, 0), (0.032, 0.004), (0.032, h * 0.6), (0.012, h * 0.8), (0.0115, h * 0.95), (0.0135, h * 0.96), (0.0135, h), (0, h)], (x, y, z), "lib_glass", 16, color=c)
        k.cyl(0.0095, 0.008, 0.02, (x, y, z + h), "lib_oak", seg=10, bevel=0.002)
    bol(k, 0.1, (0.25, 0.06, z), "lib_accent", color="#ece5d6", seg=28)
    for x, y, dz, cap in ((0.212, 0.04, 0.03, 10), (0.283, 0.032, 0.031, 80), (0.25, 0.108, 0.031, 150), (0.247, 0.05, 0.075, 40)):
        k.sphere(0.031, (x, y, z + dz), "lib_accent", scale=(1.25, 0.92, 0.92), sub=2, color="#e8c53c", rot=(0, 8, cap))
    assiettes(k, 0.112, (-0.25, 0.14, ze), 7, seg=18)
    for i, c in enumerate(("#a9b29b", "#f1ede3")):
        bol(k, 0.066, (-0.05, 0.13, ze + i * 0.0205), "lib_accent", color=c, seg=18)
    for x, y, c, cap in ((0.1, 0.13, "#f1ede3", 30), (0.2, 0.16, "#c98f6c", -40), (0.3, 0.12, "#f1ede3", 60)):
        debut = len(k.parts)
        tasse(k, (0, 0, 0), "lib_accent", color=c, seg=16)
        k.group(debut, (x, y, ze), (0, 0, cap))


@piece("lisse_colonne_80", "Colonne garde-manger 80", "kitchen", "kitchen_tall", variants=LISSES, styles=ALLURE,
       tags=["cuisine", "colonne", "garde-manger", "placard", "niche", "bocaux", "rangement", "sans poignée"], budget=8000)
def lisse_colonne_80(k):
    b, z0, z1, ze = "lib_oak", PLAN, ACCROCHE, 1.195
    caisse(k, -0.4, 0.4)
    for s in (-1, 1):
        facade(k, min(0, s * 0.4), max(0, s * 0.4), Z0, ZF)
        facade(k, min(0, s * 0.4), max(0, s * 0.4), z1, 2.15)
    prof, yc = DOS - AVANT, (DOS + AVANT) / 2
    k.box((0.8, prof, EPQ), (0, yc, ZQ), b, r=0.0015, seg=1, grain=0)
    k.box((0.8, prof, 0.018), (0, yc, z1 - 0.018), b, r=0.0015, seg=1, grain=0)
    for s in (-1, 1):
        k.box((0.018, prof, z1 - z0 - 0.0182), (s * 0.391, yc, z0), b, r=0.0015, seg=1, grain=2)
    k.box((0.766, 0.008, z1 - z0 - 0.018), (0, DOS - 0.03, z0), b, r=0, grain=0)
    k.box((0.763, 0.25, 0.018), (0, 0.142, ze - 0.018), b, r=0.0015, seg=1, grain=0)
    k.box((0.8, DOS - CORPS, 2.15 - z1), (0, (DOS + CORPS) / 2, z1), "tint_lacquer", r=0.001, seg=1)
    k.box((0.797, 0.0025, 2.146 - z1), (0, CORPS - 0.002, z1 + 0.002), "lib_plastic_dark", r=0)
    garnir_garde_manger(k, z0, ze)


# --------------------------------------------------------------------------- îlots et kitchenette

def niche_ilot(k, x0, x1):
    """Niche en chêne au milieu de l'îlot : cocotte en bas, vaisselle au-dessus."""
    b, xc, w, y0 = "lib_oak", (x0 + x1) / 2, x1 - x0, AVANT + 0.002
    prof, yc = DOS - y0, (DOS + y0) / 2
    k.box((w, prof, 0.018), (xc, yc, Z0), b, r=0.0015, seg=1, grain=0)
    k.box((w, prof, 0.018), (xc, yc, ZF - 0.018), b, r=0.0015, seg=1, grain=0)
    for s in (-1, 1):
        k.box((0.018, prof, ZF - Z0 - 0.0364), (xc + s * (w / 2 - 0.009), yc, Z0 + 0.0182), b, r=0.0015, seg=1, grain=2)
    k.box((w - 0.03, 0.008, ZF - Z0 - 0.03), (xc, DOS - 0.03, Z0 + 0.015), b, r=0, grain=0)
    ze = Z0 + 0.4
    k.box((w - 0.038, prof - 0.045, 0.018), (xc, yc - 0.012, ze - 0.018), b, r=0.0015, seg=1, grain=0)
    cocotte(k, (xc - 0.1, 0.0, Z0 + 0.018))
    for i in range(3):
        bol(k, 0.075, (xc + 0.16, -0.06, Z0 + 0.018 + i * 0.022), "lib_accent", color=("#d9cfbd", "#efe9dd", "#9fab98")[i], seg=20)
    assiettes(k, 0.128, (xc - 0.13, 0.0, ze), 8)
    z = ze                                                # livres de recettes à plat
    for w, p, ep, c, cap in ((0.21, 0.27, 0.028, "#59697a", -7), (0.19, 0.25, 0.022, "#e6dcc6", -2), (0.18, 0.22, 0.024, "#b0674a", 5)):
        k.box((w - 0.004, p - 0.004, ep - 0.005), (xc + 0.13, 0.002, z + 0.0025), "lib_accent", r=0, rot=(0, 0, cap), color="#f3ecdc")
        for dz in (0, ep - 0.0026):
            k.box((w, p, 0.0026), (xc + 0.13, 0, z + dz), "lib_accent", r=0.0008, seg=1, rot=(0, 0, cap), color=c)
        k.box((w, 0.003, ep - 0.001), (xc + 0.13 + math.sin(math.radians(cap)) * p / 2, -math.cos(math.radians(cap)) * p / 2, z + 0.0005), "lib_accent", r=0, rot=(0, 0, cap), color=c)
        z += ep + 0.0004


@piece("ilot_180_bar", "Îlot bar à lattes 180", "kitchen", "kitchen_base", variants=LISSES, styles=["contemporain", "japandi", "scandinave"],
       tags=["cuisine", "îlot", "bar", "snack", "plan de travail", "quartz", "lattes", "tiroirs"], budget=9000, legroom=0.3)
def ilot_180_bar(k):
    debut, m, n = len(k.parts), 0.88, 0.29
    for x0, x1 in ((-m, -n), (n, m)):
        caisse(k, x0, x1, (MILIEU, ZF))
        tiroirs_lisses(k, x0, x1)
    ys = AVANT + 0.055
    k.box((2 * n, DOS - ys, Z0 + 0.001), (0, (DOS + ys) / 2, 0), "tint_lacquer", r=0)
    gorge(k, 2 * n, ZF)
    k.box((2 * n, DOS - CREUX, ZQ - ZF), (0, (DOS + CREUX) / 2 + 0.0005, ZF), "tint_lacquer", r=0)
    niche_ilot(k, -n, n)
    dos = len(k.parts)                                    # côté tabourets : lattes de chêne
    lattes(k, -m, m, 0.03, ZQ, 0, "lib_oak", pas=0.04, creux=0.012, ep=0.02, jour=0.3)
    k.group(dos, (0, DOS + 0.0205, 0), (0, 0, 180))
    k.group(debut, (0, -0.175, 0))
    c = 0.002                                             # plan et jambages d'un seul tenant, débord de 33 cm pour les genoux
    u = [(-0.9, 0), (-0.9, PLAN - c), (c - 0.9, PLAN), (0.9 - c, PLAN), (0.9, PLAN - c), (0.9, 0), (m, 0), (m, ZQ), (-m, ZQ), (-m, 0)]
    k.add(bm_prism(u[::-1], 0.95, 0.002, 1), "lib_quartz", (0, 0.475, 0), (90, 0, 0))
    k.surface(PLAN)


def bois_de_bout(k, w, d, z, nx, ny, mat="lib_oak"):
    """Dessus d'un billot : carreaux de bois de bout, chacun sa teinte et son grain."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    a, b, teintes = w / nx, d / ny, []
    for i in range(nx):
        decal = b * k.rng.uniform(-0.3, 0.3)
        bords = [-d / 2] + [-d / 2 + b * j + decal for j in range(1, ny)] + [d / 2]
        for y0, y1 in zip(bords, bords[1:]):
            x0 = -w / 2 + a * i
            f = bm.faces.new([bm.verts.new((x, y, z)) for x, y in rect(x0, x0 + a, y0, y1)])
            du, dv, tourne = k.rng.uniform(0, 3), k.rng.uniform(0, 3), k.rng.random() < 0.5
            for loop in f.loops:
                p = (loop.vert.co.x * 0.35 + du, loop.vert.co.y * 0.35 + dv)
                loop[uv].uv = p[::-1] if tourne else p
            t = k.rng.uniform(0.62, 1.0)
            teintes.append((t, t * k.rng.uniform(0.9, 0.97), t * k.rng.uniform(0.76, 0.9)))
    o = k.add(bm, mat, keep_uv=True)
    ton = o.data.attributes["tone"].data
    for p, t in zip(o.data.polygons, teintes):
        for li in p.loop_indices:
            ton[li].color = (*t, 1)
    return o


def coquille(k, x, y, z, w=0.09, mat="lib_brass"):
    """Poignée coquille : quart d'ellipsoïde ouvert dessous, posé sur une façade vers -Y."""
    n, m = 10, 5
    pts = [[(-w / 2 * math.cos(math.pi * i / n), -0.026 * math.sin(math.pi * i / n) * math.sin(math.pi / 2 * j / m), 0.03 * math.sin(math.pi * i / n) * math.cos(math.pi / 2 * j / m))
            for j in range(m + 1)] for i in range(n + 1)]
    k.sheet(pts, mat, (x, y, z), thick=0.0016, flip=True)


@piece("ilot_billot_90", "Billot de boucher sur roulettes", "kitchen", "kitchen_base", styles=["industriel", "classique", "mediterraneen"],
       variants=[("creme", "Crème", "#ebe4d3"), ("sauge", "Vert sauge", "#8f9f86"), ("bleu", "Bleu nuit", "#3f5063"), ("noir", "Noir", "#2d2e30")],
       tags=["cuisine", "îlot", "billot", "desserte", "roulettes", "bois de bout", "plan de travail"], budget=7000)
def ilot_billot_90(k):
    b, z, x, y, c = "tint_lacquer", 0.83, 0.35, 0.215, 0.055
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((c, c, z - 0.1), (sx * x, sy * y, 0.1), b, r=0.004)
            roulette(k, sx * x, sy * y, 0.1, r=0.036, large=0.022, cap=sx * 25 + sy * 40, bande="lib_metal_black", seg=14)
    k.box((0.9, 0.56, 0.07), (0, 0, z), "lib_oak", r=0.006)
    bois_de_bout(k, 0.886, 0.546, z + 0.0704, 19, 8)
    for s in (-1, 1):                                     # ceinture, traverses basses
        k.box((0.02, 2 * y - c, 0.15), (s * (x - 0.012), 0, z - 0.15), b, r=0.0015, seg=1)
        k.box((0.022, 2 * y - c, 0.045), (s * x, 0, 0.165), b, r=0.0015, seg=1)
        k.box((2 * x - c, 0.022, 0.045), (0, s * y, 0.165), b, r=0.0015, seg=1)
    k.box((2 * x - c, 0.02, 0.15), (0, y - 0.012, z - 0.15), b, r=0.0015, seg=1)
    k.box((2 * x - c, 0.012, 0.148), (0, 0.012 - y, z - 0.149), "lib_metal_black", r=0)
    for s in (-1, 1):
        k.front((2 * x - c) / 2 - 0.0045, 0.138, (s * (2 * x - c) / 4, -y - c / 2 + 0.006, z - 0.145), b, frame=0.018, depth=0.004)
        coquille(k, s * (2 * x - c) / 4, -y - c / 2 + 0.01, z - 0.085)
    for i in range(6):
        k.box((2 * x + 0.02, 0.055, 0.016), (0, (i - 2.5) * 0.0628, 0.2102), "lib_oak", r=0.002, seg=1, grain=0)
    xt, zt = -x - c / 2 - 0.034, z - 0.055                 # barre à torchon, à l'abri du débord
    k.tube([(xt, -0.17, zt), (xt, 0.17, zt)], 0.0065, "lib_brass", seg=10)
    for s in (-1, 1):
        k.tube([(xt, s * 0.155, zt), (-x + 0.01, s * 0.155 + s * 0.045, zt)], 0.0055, "lib_brass", seg=8)
    k.hung(0.23, 0.34, 0.27, (xt, 0.0, zt), "lib_cotton", bar=0.007, thick=0.0028, wave=0.003, nx=8, rot=(0, 0, -90), color="#efe9dc", bands=((0.03, 0.045, "#b0523a"), (0.055, 0.062, "#b0523a")))
    ze = 0.2262
    cocotte(k, (-0.16, 0.0, ze), 0.12, "#33505c", bouton="lib_brass", seg=26)
    k.lathe([(0, 0), (0.06, 0), (0.066, 0.004), (0.108, 0.04), (0.128, 0.09), (0.1235, 0.0905), (0.102, 0.046), (0.06, 0.013), (0, 0.011)], (0.16, 0, ze), "lib_oak", 28)
    for i, t in enumerate(("#efe9dd", "#b9a78a")):
        bol(k, 0.075, (0.163, 0.0, ze + 0.0125 + i * 0.022), "lib_accent", color=t, seg=18)
    k.surface(z + 0.07)


def porte_trouee(k, x0, x1, z0, z1, trou):
    """Façade à trou de doigt cerclé de chêne ; trou = (x, z)."""
    r, (xt, zt) = 0.0185, trou
    cercle = [(xt + r * math.cos(math.tau * i / 20), zt + r * math.sin(math.tau * i / 20)) for i in range(20)]
    k.holes(rect(x0 + JEU / 2, x1 - JEU / 2, z0 + JEU / 2, z1 - JEU / 2), [cercle], 0.019, (0, AVANT + 0.019, 0), "tint_lacquer", r=0.0015, rot=(90, 0, 0))
    k.lathe([(r - 0.001, 0), (r + 0.0035, 0), (r + 0.0035, 0.0022), (r + 0.002, 0.0032), (r - 0.0025, 0.0032), (r - 0.0025, -0.012), (r - 0.001, -0.012)], (xt, AVANT, zt), "lib_oak", 20, rot=(90, 0, 0))


@piece("kitchenette_120", "Kitchenette 120", "kitchen", "kitchen_base", styles=["scandinave", "retro", "contemporain"],
       variants=[("blanc", "Blanc", "#f0eee8"), ("menthe", "Vert menthe", "#a9c1ae"), ("jaune", "Jaune paille", "#dfc070"), ("bleu", "Bleu gris", "#6f8699")],
       tags=["cuisine", "kitchenette", "studio", "évier", "plaque", "frigo", "petit espace"], budget=7000)
def kitchenette_120(k):
    t, zi, xa, xb = "tint_lacquer", PLAN - 0.03, -0.1, 0.25     # frigo | niche | porte, tiroir au-dessus des deux derniers
    haut, zt, k.net = zi - 0.004, 0.7, True
    y0, ys = CORPS, AVANT + 0.055
    k.box((1.2, DOS - ys, Z0 + 0.001), (0, (DOS + ys) / 2, 0), t, r=0)
    for i in range(9):                                    # grille d'aération du frigo dans la plinthe
        k.box((0.036, 0.0015, 0.05), (-0.54 + i * 0.047, ys - 0.0002, 0.035), "lib_plastic_dark", r=0)
    for x, w in ((-0.35, 0.5), (0.425, 0.35)):            # caisses pleines jusque sous la cuve, puis de simples parois
        k.box((w, DOS - y0, zt - Z0), (x, (DOS + y0) / 2, Z0), t, r=0)
    for s in (-1, 1):
        k.box((0.004, DOS - y0, zi - zt), (s * 0.598, (DOS + y0) / 2, zt), t, r=0)
    k.box((1.19, 0.006, zi - zt), (0, DOS - 0.004, zt), t, r=0)
    for x, w, za, zb in ((-0.35, 0.5, Z0, zi), (0.425, 0.35, Z0, zt), (0.25, 0.7, zt, zi)):
        k.box((w - 0.003, 0.0025, zb - za - 0.002), (x, y0 - 0.002, za + 0.001), "lib_plastic_dark", r=0)
    porte_trouee(k, -0.6, xa, Z0, haut, (xa - 0.05, haut - 0.05))
    porte_trouee(k, xa, 0.6, zt, haut, (0.25, haut - 0.05))
    porte_trouee(k, xb, 0.6, Z0, zt, (xb + 0.05, zt - 0.05))
    # niche garnie de casseroles
    b, xc, wn = "lib_oak", (xa + xb) / 2, xb - xa
    for z in (Z0, zt - 0.018):
        k.box((wn, DOS - AVANT - 0.004, 0.018), (xc, (DOS + AVANT) / 2 + 0.002, z), b, r=0.0015, seg=1, grain=0)
    for s in (-1, 1):
        k.box((0.016, DOS - AVANT - 0.004, zt - Z0 - 0.0364), (xc + s * (wn / 2 - 0.008), (DOS + AVANT) / 2 + 0.002, Z0 + 0.0182), b, r=0.0015, seg=1, grain=2)
    k.box((wn - 0.03, 0.008, zt - Z0 - 0.03), (xc, 0.2, Z0 + 0.015), b, r=0, grain=0)
    k.box((wn - 0.034, 0.42, 0.016), (xc, -0.02, 0.42), b, r=0.0015, seg=1, grain=0)
    for r, h, y, z in ((0.105, 0.1, 0.02, Z0 + 0.018), (0.09, 0.075, 0.02, 0.436)):
        k.lathe([(0, 0), (r * 0.95, 0), (r, 0.006), (r, h), (r + 0.003, h + 0.002), (r + 0.003, h + 0.006), (r * 0.6, h + 0.018), (0, h + 0.021)], (xc, y, z), "lib_steel", 28)
        k.lathe([(0, 0), (0.007, 0), (0.007, 0.01), (0.017, 0.014), (0.015, 0.023), (0, 0.025)], (xc, y, z + h + 0.02), "lib_plastic_dark", 14)
        k.box((0.018, 0.11, 0.012), (xc + 0.03, y - r - 0.045, z + h * 0.72), "lib_plastic_dark", r=0.004, rot=(0, 0, 14))
    # plan inox d'une pièce : égouttoir, cuve, deux feux
    xs, yc = -0.075, -0.015
    trous = [decale(rounded_rect(0.34, 0.38, 0.06, 5), xs, yc), rect(-0.56, -0.28, yc - 0.19, yc + 0.19)]
    k.holes(rect(-0.6, 0.6, -DOS, DOS), trous, 0.03, (0, 0, zi), "lib_steel", r=0.0025, seg=1)
    k.box((1.2, 0.014, 0.04), (0, DOS - 0.007, PLAN - 0.001), "lib_steel", r=0.0025, seg=1)
    cuve(k, xs, yc, 0.345, 0.385, PLAN - 0.0035, 0.155)
    egouttoir_raye(k, -0.56, -0.28, yc - 0.19, yc + 0.19, PLAN)
    col_de_cygne(k, xs, 0.235, PLAN, h=0.2, r=0.085)
    k.plate(0.29, 0.5, 0.005, (0.4, -0.01, PLAN), "lib_screen", corner=0.006, r=0.0015, n=3)
    for dy, r in ((-0.115, 0.075), (0.125, 0.095)):
        k.ring(r - 0.002, r, (0.4, dy, PLAN + 0.0058), "lib_steel", n=40)
        k.ring(r * 0.6, r * 0.6 + 0.0012, (0.4, dy, PLAN + 0.0058), "lib_steel", n=30)
    for i in range(-2, 3):
        k.box((0.008, 0.0016, 0.0006), (0.4 + i * 0.03, -0.236, PLAN + 0.0055), "lib_steel", r=0)
    k.surface(PLAN)
