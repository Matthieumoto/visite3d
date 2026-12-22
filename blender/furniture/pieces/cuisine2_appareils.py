"""Cuisine, suite : gros électroménager, hottes, crédence en zellige, étagère bistrot, table haute et banquette de coin repas.

Le dos des appareils est au même plan que celui des meubles bas : ils s'alignent avec les deux familles de cuisine. L'inox, le verre
noir et le laiton sont fixes ; l'émail, la façade ou le tissu suivent le coloris choisi.
"""
import math

import bmesh

from kit import bm_box, piece, rounded_rect
from pieces.cuisine import AVANT, PLAN, Z0, bol, decale, prise, tasse, verre
from pieces.cuisine2 import ALLURE, LISSES, ZF, assiettes, caisse, coquille, facade, plan_quartz, rect
from pieces.luminaires import eclaircir
from pieces.rangements import BOIS, bouteille, bouton, coupe, lattes, plateau
from pieces.repas import coudes
from pieces.salon import TISSUS, coussin

EMAUX = [("bleu", "Bleu nuit", "#2f4259"), ("creme", "Crème", "#ece3cf"), ("bordeaux", "Bordeaux", "#6f2a2d"), ("anglais", "Vert anglais", "#33493d")]
INOX = [("inox", "Gris inox", "#b0b4b6"), ("noir", "Noir mat", "#2b2d30"), ("blanc", "Blanc", "#f3f4f3")]


# --------------------------------------------------------------------------- cuisson

def manette(k, x, y, z):
    """Manette de gaz : rosace de laiton, corps noir à ailette, repère."""
    k.lathe([(0, 0), (0.0235, 0), (0.0235, 0.003), (0.018, 0.0055), (0, 0.0055)], (x, y, z), "lib_brass", 16, rot=(90, 0, 0))
    k.lathe([(0, 0), (0.0165, 0), (0.0155, 0.017), (0.0135, 0.0195), (0, 0.0195)], (x, y - 0.0055, z), "lib_metal_black", 14, rot=(90, 0, 0))
    k.box((0.007, 0.011, 0.031), (x, y - 0.0275, z - 0.0155), "lib_metal_black", r=0.0015, seg=1)
    k.box((0.0018, 0.0008, 0.009), (x, y - 0.0332, z + 0.004), "lib_brass", r=0)


def rail_laiton(k, x0, x1, y, z, ecart=0.045):
    """Barre de porte en laiton : elle sert aussi à pendre le torchon."""
    k.tube([(x0, y - ecart, z), (x1, y - ecart, z)], 0.0085, "lib_brass", seg=12)
    for x, s in ((x0, -1), (x1, 1)):
        k.sphere(0.0125, (x, y - ecart, z - 0.0125), "lib_brass", sub=2)
        k.tube([(x - s * 0.03, y + 0.002, z), (x - s * 0.03, y - ecart, z)], 0.0065, "lib_brass", seg=8)
        k.cyl(0.0135, 0.0115, 0.005, (x - s * 0.03, y, z), "lib_brass", seg=14, rot=(90, 0, 0))


def porte_four(k, x0, x1, z0, z1, y, hublot):
    """Porte de four émaillée : hublot de verre noir cerclé de laiton, ou panneau embouti."""
    w, h, xc = x1 - x0, z1 - z0, (x0 + x1) / 2
    if hublot:
        lw, lh, zc = w - 0.17, h - 0.25, h / 2 - 0.028
        k.holes(rect(-w / 2, w / 2, 0, h), [decale(rounded_rect(lw, lh, 0.022, 4), 0, zc)], 0.026, (xc, y + 0.026, z0), "tint_lacquer", r=0.004, rot=(90, 0, 0))
        k.box((lw + 0.012, 0.003, lh + 0.012), (xc, y + 0.01, z0 + zc - lh / 2 - 0.006), "lib_screen", r=0)
        k.tube([(xc + a, y - 0.0005, z0 + zc + b) for a, b in rounded_rect(lw + 0.012, lh + 0.012, 0.026, 4)], 0.0038, "lib_brass", seg=6, closed=True)
    else:
        k.front(w, h, (xc, y, z0), "tint_lacquer", t=0.026, frame=0.055, depth=0.005, r=0.004)
    rail_laiton(k, x0 + 0.03, x1 - 0.03, y, z1 - 0.045)


def grille_fonte(k, xc, z, w=0.262, d=0.46):
    """Grille de fonte sur quatre pieds, doigts tournés vers les deux feux."""
    e, h, m = 0.0095, 0.011, "lib_metal_black"
    barres = [((w, e, h), (xc, s * (d - e) / 2)) for s in (-1, 1)] + [((e, d, h), (xc + s * (w - e) / 2, 0)) for s in (-1, 1)]
    barres += [((w / 2 - 0.034, e, h), (xc + s * (w / 4 + 0.017), t * 0.12)) for s in (-1, 1) for t in (-1, 1)]
    barres += [((e, 0.07, h), (xc, s * 0.194)) for s in (-1, 1)] + [((e, 0.16, h), (xc, 0))]
    for taille, (x, y) in barres:
        k.box(taille, (x, y - 0.005, z), m, r=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((0.014, 0.014, 0.022), (xc + sx * (w / 2 - 0.01), sy * (d / 2 - 0.01) - 0.005, z - 0.021), m, r=0)


@piece("cuisiniere_piano_90", "Piano de cuisson émaillé 90", "kitchen", "appliance", variants=EMAUX, styles=["classique", "retro", "mediterraneen"],
       tags=["cuisine", "cuisinière", "piano de cuisson", "four", "gaz", "laiton", "émail", "électroménager"], budget=8000)
def cuisiniere_piano_90(k):
    m, y, z0, z1, k.net = "tint_lacquer", -0.276, 0.222, 0.755, True
    k.box((0.82, 0.46, 0.09), (0, 0.03, 0.01), "lib_metal_black", r=0)
    for sx in (-1, 1):
        for sy in (-0.2, 0.25):
            k.lathe([(0, 0), (0.026, 0), (0.026, 0.008), (0.017, 0.014), (0.017, 0.1), (0, 0.1)], (sx * 0.405, sy, 0), "lib_brass", 14)
    k.box((0.898, 0.55, 0.775), (0, 0.025, 0.098), m, r=0.003, seg=1)
    k.box((0.89, 0.004, 0.64), (0, -0.2505, 0.11), "lib_metal_black", r=0)
    for x0, x1, hublot in ((-0.447, 0.079, True), (0.084, 0.447, False)):
        porte_four(k, x0, x1, z0, z1, y, hublot)
        k.front(x1 - x0, 0.117, ((x0 + x1) / 2, y, 0.1), m, t=0.026, r=0.004)
        coquille(k, (x0 + x1) / 2, y, 0.152, w=0.085)
    k.box((0.9, 0.05, 0.1), (0, y + 0.016, 0.768), m, r=0.004)
    k.box((0.902, 0.02, 0.006), (0, y, 0.7605), "lib_brass", r=0.0015, seg=1)
    for i in range(7):
        manette(k, -0.36 + i * 0.12, y - 0.009, 0.819)
    # table de cuisson : tôle d'inox, cuvette noire, cinq feux sous trois grilles
    k.box((0.9, 0.596, 0.034), (0, 0.002, 0.872), "lib_steel", r=0.004)
    k.plate(0.845, 0.492, 0.003, (0, -0.005, 0.9045), "lib_screen", corner=0.012, r=0.001, n=3)
    k.box((0.9, 0.018, 0.055), (0, 0.291, 0.9035), "lib_steel", r=0.003, seg=1)
    for x, dy, r in ((-0.28, -0.12, 0.034), (-0.28, 0.12, 0.046), (0, 0.0, 0.058), (0.28, -0.12, 0.046), (0.28, 0.12, 0.034)):
        k.lathe([(r * 1.3, 0), (r * 1.22, 0.004), (r * 0.98, 0.006), (r * 0.94, 0.013), (0, 0.013)], (x, dy - 0.005, 0.9072), "lib_steel", 20)
        k.lathe([(r, 0), (r, 0.0045), (r * 0.88, 0.0075), (0, 0.0085)], (x, dy - 0.005, 0.9195), "lib_metal_black", 20)
    for x in (-0.28, 0, 0.28):
        grille_fonte(k, x, 0.929)
    k.hung(0.2, 0.31, 0.2, (0.265, y - 0.045, z1 - 0.045), "lib_cotton", bar=0.0088, thick=0.0026, wave=0.003, nx=9, color="#efe9dc",
           bands=((0.025, 0.045, "#5f7488"), (0.055, 0.062, "#5f7488")))
    k.surface(0.94)


# --------------------------------------------------------------------------- froid

def photo(k, x, y, z, tourne, ciel, sol, aimant):
    """Photo à bord blanc tenue par un aimant rond."""
    debut = len(k.parts)
    k.box((0.072, 0.0006, 0.084), (0, 0, 0), "lib_accent", r=0, color="#f7f4ec")
    k.box((0.06, 0.0004, 0.03), (0, -0.0005, 0.017), "lib_accent", r=0, color=sol)
    k.box((0.06, 0.0004, 0.031), (0, -0.0005, 0.047), "lib_accent", r=0, color=ciel)
    k.cyl(0.0085, 0.0075, 0.005, (0.004, -0.0006, 0.077), "lib_accent", seg=12, rot=(90, 0, 0), color=aimant)
    k.group(debut, (x, y, z), (0, tourne, 0))


def porte_niche(k, w, h, ep, at, mat, nw, nh, zc, coin=0.014, r=0.008):
    """Porte pleine ouverte d'une niche : la face avant est taillée en trapèzes francs, donc sans pli de lumière. at = milieu du bas, au centre de l'épaisseur."""
    bm = bm_box(w, ep, h, r, 2)
    face = min(bm.faces, key=lambda f: f.calc_center_median().y)
    dehors, y = {(v.co.x > 0, v.co.z > h / 2): v for v in face.verts}, -ep / 2
    bmesh.ops.delete(bm, geom=[face], context="FACES_ONLY")
    bord = [bm.verts.new((x, y, zc + z)) for x, z in rounded_rect(nw, nh, coin, 3)]
    coins = ((True, True), (False, True), (False, False), (True, False))
    for i, c in enumerate(coins):
        q = bord[i * 4:i * 4 + 4]
        for a, b in zip(q, q[1:]):
            bm.faces.new((dehors[c], b, a))
        bm.faces.new((dehors[c], dehors[coins[(i + 1) % 4]], bord[(i * 4 + 4) % 16], q[-1]))
    return k.add(bm, mat, at)


@piece("frigo_americain_90", "Réfrigérateur américain 90", "kitchen", "appliance", variants=INOX, styles=["contemporain", "industriel"],
       tags=["cuisine", "frigo", "réfrigérateur", "congélateur", "deux portes", "distributeur d'eau", "électroménager"])
def frigo_americain_90(k):
    av, ep, h, k.net = -0.335, 0.072, 1.72, True          # net : les portes restent planes à la lumière
    k.box((0.908, 0.6, 1.74), (0, 0.055, 0.035), "tint_appliance", r=0.004)
    k.box((0.892, 0.016, 1.7), (0, -0.253, 0.052), "lib_plastic_dark", r=0)
    k.box((0.87, 0.02, 0.05), (0, -0.25, 0.004), "lib_plastic_dark", r=0.002, seg=1)
    for sx in (-1, 1):
        for y in (-0.2, 0.3):
            k.cyl(0.02, 0.02, 0.037, (sx * 0.4, y, 0), "lib_plastic_dark", seg=14)
        k.box((0.09, 0.07, 0.012), (sx * 0.39, -0.21, 1.7745), "lib_plastic_dark", r=0.003, seg=1)
        k.handle((sx * 0.044, av, 1.02), "lib_steel", 0.98, vertical=True, r=0.0095, stand=0.046)
    k.box((0.449, ep, h), (0.2285, av + ep / 2, 0.06), "tint_appliance", r=0.008, seg=2)
    # porte gauche : niche du distributeur d'eau et de glaçons
    x, zn, ln, hn = -0.2285, 1.0, 0.19, 0.33
    porte_niche(k, 0.449, h, ep, (x, av + ep / 2, 0.06), "tint_appliance", ln, hn, zn - 0.06 + hn / 2)
    k.holes(rounded_rect(ln + 0.014, hn + 0.014, 0.02, 4), [rounded_rect(ln - 0.002, hn - 0.002, 0.013, 4)], 0.004, (x, av + 0.0025, zn + hn / 2), "lib_plastic_dark", r=0.0008, rot=(90, 0, 0))
    fond = [[(x + a * (ln / 2 + 0.001), yy, zn + hn / 2 + b * (hn / 2 + 0.001)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for yy in (av + 0.0008, av + ep - 0.004)]
    k.loft([fond[1], fond[0]], "lib_plastic_dark", caps=(True, False), flip=True)
    for dx in (-0.04, 0.04):
        k.cyl(0.014, 0.011, 0.03, (x + dx, av + 0.036, zn + hn - 0.036), "lib_steel", seg=14)
        k.box((0.05, 0.004, 0.085), (x + dx, av + 0.052, zn + 0.13), "lib_steel", r=0.0015, seg=1, rot=(-7, 0, 0))
    for i in range(8):
        k.box((0.004, 0.05, 0.004), (x - 0.077 + i * 0.022, av + 0.036, zn + 0.003), "lib_steel", r=0)
    k.box((ln + 0.012, 0.0016, 0.05), (x, av - 0.0004, zn + hn + 0.022), "lib_screen", r=0.0005, seg=1)
    for dx, t in ((-0.052, "4"), (0.05, "18")):
        k.digits(t, (x + dx, av - 0.0014, zn + hn + 0.038), 0.018, "lib_steel")
    k.box((0.008, 0.0006, 0.002), (x + 0.028, av - 0.0014, zn + hn + 0.046), "lib_steel", r=0)
    for px, pz, t, ciel, sol, a in ((0.2, 1.38, -4, "#a9c6d6", "#7d9a6a", "#c4573f"), (0.29, 1.33, 5, "#e2b28a", "#5d7f95", "#3f6f8c"), (0.225, 1.27, 2, "#d8dfe0", "#c98f5e", "#e0ac38")):
        photo(k, px, av - 0.001, pz, t, ciel, sol, a)


def coque_ronde(k, w, h, zc, rangs, coin, mat, n=7):
    """Caisson aux angles ronds vu de face : rangs = [(y, retrait), …] du dos vers l'avant."""
    k.loft([[(x, y, zc + z) for x, z in rounded_rect(w - 2 * e, h - 2 * e, max(0.03, coin - e * 0.55), n)] for y, e in rangs], mat, soft=True)


@piece("frigo_retro_60", "Réfrigérateur rétro arrondi 60", "kitchen", "appliance", styles=["retro", "classique"],
       variants=[("eau", "Vert d'eau", "#a5c8b8"), ("creme", "Crème", "#efe4ca"), ("rouge", "Rouge", "#a52f2b"), ("bleu", "Bleu pastel", "#9fbccc")],
       tags=["cuisine", "frigo", "réfrigérateur", "années 50", "vintage", "arrondi", "électroménager"])
def frigo_retro_60(k):
    zc, h = 0.79, 1.46
    coque_ronde(k, 0.598, h, zc, ((0.345, 0.03), (0.34, 0.012), (0.325, 0.002), (0.3, 0), (-0.215, 0), (-0.222, 0.004)), 0.09, "tint_lacquer")
    coque_ronde(k, 0.598, h, zc, ((-0.22, 0.014), (-0.236, 0.014)), 0.09, "lib_plastic_dark")
    coque_ronde(k, 0.6, h + 0.002, zc, ((-0.233, 0.004), (-0.238, 0), (-0.29, 0), (-0.303, 0.005), (-0.313, 0.016), (-0.321, 0.04), (-0.3265, 0.09), (-0.329, 0.16)), 0.09, "tint_lacquer")
    for sx in (-1, 1):
        for y in (-0.17, 0.27):
            k.lathe([(0, 0), (0.022, 0), (0.024, 0.006), (0.015, 0.016), (0.015, 0.075), (0, 0.075)], (sx * 0.22, y, 0), "lib_chrome", 16)
    k.box((0.42, 0.03, 0.05), (0, -0.19, 0.022), "lib_plastic_dark", r=0.004, seg=1)
    # poignée levier chromée, charnières du côté opposé
    z = 1.02
    k.lathe([(0, 0), (0.032, 0), (0.034, 0.006), (0.028, 0.014), (0.017, 0.02), (0.015, 0.045), (0, 0.045)], (0.222, -0.312, z), "lib_chrome", 24, rot=(90, 0, 0))
    k.tube([(0.236, -0.35, z), (0.222, -0.362, z), (0.18, -0.369, z), (0.11, -0.368, z), (0.05, -0.362, z), (0.03, -0.358, z)], [0.0135, 0.0165, 0.0155, 0.014, 0.0135, 0.0095], "lib_chrome", seg=14, smooth=None)
    for zz in (0.2, 1.36):
        k.cyl(0.0085, 0.0085, 0.06, (-0.2925, -0.2325, zz), "lib_chrome", seg=12)
    # liste de courses et aimants citron, sur la partie presque plane de la porte
    y = -0.3305
    k.box((0.078, 0.0006, 0.125), (-0.03, y, 1.12), "lib_accent", r=0, rot=(0, -3, 0), color="#fbf6e4")
    for i, w in enumerate((0.034, 0.046, 0.03, 0.042, 0.037)):
        k.box((w, 0.0004, 0.0016), (-0.062 + w / 2, y - 0.0005, 1.212 - i * 0.016), "lib_accent", r=0, color="#5b6470")
    for x, zz, c in ((-0.028, 1.236, "#e6c33a"), (0.045, 1.25, "#d3713a"), (-0.085, 1.17, "#6f9650")):
        k.sphere(0.0105, (x, y - 0.002, zz - 0.0105), "lib_accent", scale=(1.15, 0.5, 1), sub=2, color=c)


def bouteille_couchee(k, x, y, z, capsule, verre_noir="#1c2a1c"):
    """Bouteille de vin couchée, goulot vers l'avant : seul le devant se voit, le fond reste ouvert."""
    r = 0.0375
    o = k.lathe([(0, 0), (0.0125, 0), (0.0145, 0.002), (0.0142, 0.045), (0.0135, 0.0455), (0.0142, 0.08), (0.0235, 0.103), (0.0335, 0.12), (r, 0.142), (r, 0.3)][::-1], (0, 0, 0), "lib_ceramic", 10)
    eclaircir(k.paint(o, lambda a, b, c: capsule if c < 0.0453 else verre_noir), 2.0)
    o.matrix_world = o.matrix_world.__class__.Translation((x, y, z)) @ o.matrix_world.__class__.Rotation(-math.pi / 2, 4, "X")


@piece("cave_a_vin_60", "Cave à vin garnie 60", "kitchen", "appliance", styles=["contemporain", "industriel", "classique"], variants=[INOX[1], INOX[0], INOX[2]],
       tags=["cuisine", "cave à vin", "bouteilles", "vin", "salle à manger", "électroménager"], budget=7000)
def cave_a_vin_60(k):
    l, h, av, m, n, k.net = 0.595, 1.27, -0.285, "tint_appliance", "lib_plastic_dark", True
    k.holes(rect(-l / 2, l / 2, 0.03, h), [rect(-l / 2 + 0.03, l / 2 - 0.03, 0.11, h - 0.05)], 0.52, (0, 0.285, 0), m, r=0.003, rot=(90, 0, 0))
    fond = [[(a * (l / 2 - 0.0295), y, z) for a, z in ((-1, 0.1095), (1, 0.1095), (1, h - 0.0495), (-1, h - 0.0495))] for y in (-0.236, 0.27)]
    eclaircir(k.loft([fond[1], fond[0]], "lib_ceramic", caps=(True, False), flip=True, color="#9b9a95"), 1.9)
    k.box((l - 0.006, 0.004, h - 0.036), (0, 0.2805, 0.033), m, r=0)          # dos de l'appareil
    k.box((l - 0.03, 0.02, 0.055), (0, -0.225, 0.02), n, r=0, color="#8a8a8a")
    for sx in (-1, 1):
        for y in (-0.19, 0.23):
            k.cyl(0.018, 0.018, 0.031, (sx * 0.25, y, 0), n, seg=12)
    ph = h - 0.09                                         # porte : cadre et vitre sombre
    k.holes(rect(-l / 2, l / 2, 0, ph), [decale(rounded_rect(l - 0.09, ph - 0.11, 0.008, 2), 0, ph / 2)], 0.042, (0, av + 0.042, 0.085), m, r=0.0025, rot=(90, 0, 0))
    k.box((l - 0.08, 0.004, ph - 0.1), (0, av + 0.008, 0.085 + 0.05), "lib_glass", r=0, color="#4b5356")   # fumé : ne voile pas le fond
    k.handle((l / 2 - 0.022, av, 0.72), m, 0.42, vertical=True, r=0.007, stand=0.034)
    k.box((l - 0.1, 0.03, 0.005), (0, -0.2, h - 0.0565), "lib_bulb", r=0)
    k.box((0.1, 0.004, 0.026), (0, av + 0.0125, h - 0.093), n, r=0)
    k.digits("12", (0, av + 0.0098, h - 0.0885), 0.016, "lib_bulb")
    capsules = ("#7a2230", "#7a2230", "#c9a24c", "#1b1b1d", "#4d5f3b", "#c9a24c", "#7a2230", "#d8d2c4")
    for i in range(6):
        z = 0.128 + i * 0.176
        eclaircir(k.box((l - 0.064, 0.022, 0.034), (0, -0.206, z), "lib_oak", r=0.002, seg=1, grain=0), 1.25)
        eclaircir(k.box((l - 0.064, 0.4, 0.008), (0, 0.005, z + 0.012), "lib_oak", r=0, grain=0), 1.5)
        for j in range(5):
            if (i, j) in ((1, 4), (4, 1), (5, 3)):        # quelques places vides : la cave vit
                continue
            bouteille_couchee(k, -0.206 + j * 0.103 + k.rng.uniform(-0.002, 0.002), -0.19 + k.rng.uniform(-0.006, 0.004), z + 0.0585, k.rng.choice(capsules), k.rng.choice(("#36502f", "#4a2f1c", "#2c4636")))
    k.surface(h)


@piece("lave_vaisselle_lisse_60", "Lave-vaisselle lisse 60", "kitchen", "kitchen_base", variants=LISSES, styles=ALLURE,
       tags=["cuisine", "lave-vaisselle", "vaisselle", "sans poignée", "encastré", "électroménager"])
def lave_vaisselle_lisse_60(k):
    caisse(k, -0.3, 0.3)
    zb, y = ZF - 0.082, AVANT
    facade(k, -0.3, 0.3, Z0, zb)
    k.box((0.597, 0.02, ZF - zb - 0.0025), (0, y + 0.01, zb + 0.0015), "lib_screen", r=0.0015, seg=1)
    z = (zb + ZF) / 2
    k.ring(0.0115, 0.0135, (-0.255, y - 0.0006, z), "lib_steel", n=22, rot=(90, 0, 0))
    k.box((0.0016, 0.0006, 0.008), (-0.255, y - 0.0005, z), "lib_steel", r=0)
    k.digits("1:25", (0.0, y - 0.0006, z - 0.009), 0.018, "lib_steel")
    for i in range(5):
        k.box((0.012, 0.0006, 0.0018), (-0.2 + i * 0.03, y - 0.0005, z - 0.001), "lib_steel", r=0)
    for i in range(4):
        k.cyl(0.0034, 0.0034, 0.0006, (0.12 + i * 0.038, y, z), "lib_steel", seg=10, bevel=0, rot=(90, 0, 0))
    plan_quartz(k, -0.3, 0.3)
    k.surface(PLAN)


# --------------------------------------------------------------------------- hottes

@piece("hotte_inclinee", "Hotte inclinée en verre 60", "kitchen", "kitchen_wall", mount="wall", mount_height=1.56, styles=["contemporain", "industriel"],
       variants=[("noir", "Verre noir", "#17181a"), ("blanc", "Verre blanc", "#f1f1ee"), ("gris", "Verre gris", "#7f868a"), ("foret", "Verre vert forêt", "#34463b")],
       tags=["cuisine", "hotte", "aspiration", "verre", "inclinée", "électroménager"])
def hotte_inclinee(k):
    dos, by, cy, cz, k.net = 0.2, 0.075, -0.175, 0.4, True
    k.extrude([(dos, 0), (by, 0), (cy, cz), (cy, cz + 0.03), (cy + 0.09, cz + 0.06), (dos, cz + 0.06)], 0.598, (0, 0, 0), "lib_metal_black")
    k.box((0.27, 0.235, 0.89 - cz - 0.055), (0, dos - 0.1175, cz + 0.055), "lib_metal_black", r=0.0025, seg=1)
    long, pente = math.hypot(cy - by, cz), math.degrees(math.atan2(by - cy, cz))
    debut = len(k.parts)                                  # panneau dessiné debout, puis couché sur la pente
    k.box((0.572, 0.008, long - 0.026), (0, -0.018, 0.013), "tint_ceramic", r=0.002, seg=1)
    k.box((0.574, 0.012, 0.0022), (0, -0.0185, long * 0.6), "lib_metal_black", r=0)
    for i in range(5):
        k.ring(0.0052, 0.0066, (-0.06 + i * 0.03, -0.0226, 0.05), "lib_steel", n=18, rot=(90, 0, 0))
    k.box((0.05, 0.0006, 0.0014), (0, -0.0225, 0.068), "lib_steel", r=0)
    k.group(debut, (0, by, 0), (pente, 0, 0))
    k.box((0.44, 0.026, 0.004), (0, 0.13, -0.0035), "lib_bulb", r=0.001, seg=1)


@piece("hotte_ilot", "Hotte d'îlot cerclée de chêne", "kitchen", "appliance", mount="ceiling", styles=["contemporain", "scandinave", "japandi"],
       variants=[("noir", "Noir mat", "#2a2b2d"), ("blanc", "Blanc", "#f0efeb"), ("inox", "Gris inox", "#aeb2b4")],
       tags=["cuisine", "hotte", "îlot", "aspiration", "plafond", "chêne", "éclairage", "électroménager"])
def hotte_ilot(k):
    m, w, d, z = "tint_appliance", 0.95, 0.62, -0.93
    k.box((0.312, 0.312, 0.012), (0, 0, -0.012), m, r=0.002, seg=1)
    k.box((0.296, 0.296, 0.42), (0, 0, -0.425), m, r=0.002, seg=1)
    k.box((0.31, 0.31, 0.46), (0, 0, z + 0.082), m, r=0.0025, seg=1)
    k.plate(w - 0.004, d - 0.004, 0.012, (0, 0, z + 0.072), m, corner=0.034, r=0.002, n=5)
    dedans = rounded_rect(w - 0.044, d - 0.044, 0.014, 4)
    k.holes(rounded_rect(w, d, 0.036, 5), [dedans], 0.074, (0, 0, z), "lib_oak", r=0.0025)
    k.holes(dedans, [rounded_rect(w - 0.075, d - 0.075, 0.008, 3)], 0.004, (0, 0, z + 0.012), "lib_bulb", r=0)     # liseré lumineux
    k.box((w - 0.074, d - 0.074, 0.01), (0, 0, z + 0.014), m, r=0)
    for s in (-1, 1):                                     # filtres à lames
        k.box((0.41, 0.5, 0.004), (s * 0.212, 0, z + 0.0105), "lib_steel", r=0.0015, seg=1)
        for i in range(12):
            k.box((0.385, 0.006, 0.002), (s * 0.212, -0.2145 + i * 0.039, z + 0.009), "lib_plastic_dark", r=0)
        k.box((0.05, 0.01, 0.003), (s * 0.212, -0.236, z + 0.0085), "lib_plastic_dark", r=0.001, seg=1)
    k.light((0, 0, z - 0.03), intensity=5.0, distance=3.5)


# --------------------------------------------------------------------------- au mur : zellige, étagère

def zellige(k, w, h, nx, nz):
    """Carreaux émaillés à la main : chacun penché, bombé et nuancé à sa façon, arêtes fondues vers le joint."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    a, b, s, teintes = w / nx, h / nz, (-1, -0.93, 0, 0.93, 1), {}
    for i in range(nx):
        for j in range(nz):
            xc, zc, px, pz = a * (i + 0.5) - w / 2, b * (j + 0.5), k.rng.uniform(-0.02, 0.02), k.rng.uniform(-0.02, 0.02)
            ton, chaud, bosse = 1 - 0.2 * k.rng.random() ** 1.6, k.rng.uniform(-0.024, 0.024), k.rng.uniform(-0.0006, 0.0008)
            G = []
            for v in s:
                rang = []
                for u in s:
                    x, z, bord = u * (a / 2 - 0.0008), v * (b / 2 - 0.0008), abs(u) == 1 or abs(v) == 1
                    y = -0.0036 if bord else -0.0088 + px * x + pz * z - (bosse if u == 0 or v == 0 else 0)
                    p = bm.verts.new((xc + x, y, zc + z))
                    t = ton * (0.8 if bord else 1 - 0.05 * k.rng.random())
                    teintes[p] = (min(1, t * (1 + chaud)), t, min(1, t * (1 - chaud)))
                    rang.append(p)
                G.append(rang)
            for q in range(4):
                for r in range(4):
                    bm.faces.new((G[q][r], G[q][r + 1], G[q + 1][r + 1], G[q + 1][r]))
    bm.verts.index_update()
    par_sommet = [teintes[p] for p in bm.verts]
    for f in bm.faces:
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co.x, loop.vert.co.z)
    o = k.add(bm, "tint_ceramic", keep_uv=True)
    ton = o.data.attributes["tone"].data
    for loop in o.data.loops:
        ton[loop.index].color = (*par_sommet[loop.vertex_index], 1)


@piece("credence_zellige_120", "Crédence en zellige 120", "kitchen", "kitchen_wall", mount="wall", mount_height=0.915, styles=["mediterraneen", "retro", "bord-de-mer", "contemporain"],
       variants=[("nacre", "Blanc nacré", "#f0eade"), ("emeraude", "Vert émeraude", "#4d8068"), ("canard", "Bleu canard", "#3f7284"), ("rose", "Terre rosée", "#d39d85")],
       tags=["cuisine", "crédence", "zellige", "carrelage", "faïence", "mur", "artisanal"])
def credence_zellige_120(k):
    zellige(k, 1.2, 0.55, 13, 6)
    k.box((1.2, 0.004, 0.55), (0, -0.002, 0), "lib_accent", r=0, color="#ebe4d6")
    k.box((1.2, 0.0105, 0.005), (0, -0.0052, 0.55), "lib_brass", r=0.0012, seg=1)
    prise(k, 0.415, 0.23, -0.0085)


@piece("etagere_bistrot_120", "Étagère bistrot laiton et bois", "kitchen", "kitchen_wall", mount="wall", mount_height=1.33, variants=BOIS, styles=["classique", "retro", "industriel"],
       tags=["cuisine", "étagère", "laiton", "bois", "verres", "bouteilles", "bistrot", "vaisselle"], budget=8000)
def etagere_bistrot_120(k):
    l, dos, av, z1, z2 = "lib_brass", 0.125, -0.112, 0.205, 0.5
    for z in (z1, z2):
        k.box((1.2, 0.212, 0.022), (0, 0.007, z - 0.022), "tint_oak", r=0.003, grain=0)
        k.tube([(-0.59, av, z + 0.045), (0.59, av, z + 0.045)], 0.0055, l, seg=8)
        for s in (-1, 1):
            k.sphere(0.009, (s * 0.592, av, z + 0.036), l, sub=2)
            k.tube([(s * 0.54, av, z - 0.029), (s * 0.54, dos, z - 0.029)], 0.0062, l, seg=8)
    for s in (-1, 1):
        x = s * 0.54
        k.tube(coudes([(x, dos, 0.14), (x, av, 0.14), (x, av, 0.62), (x, dos, 0.62)], 0.035), 0.0075, l, seg=8)
        for z in (0.14, 0.62):
            k.cyl(0.021, 0.018, 0.006, (x, dos, z), l, seg=14, rot=(90, 0, 0))
    # sous la première planche : verres à pied glissés par le pied, tasses pendues
    for i in range(5):
        x = -0.4 + i * 0.1
        k.tube([(x - 0.05, av + 0.03, z1 - 0.034), (x - 0.05, dos - 0.03, z1 - 0.034)], 0.0028, l, seg=6)
        if i < 4:
            debut = len(k.parts)
            coupe(k, (0, 0, 0), h=0.165, r=0.036)
            k.group(debut, (x, 0.0, z1 - 0.0285), (180, 0, 0))
    barre = (-0.03, z1 - 0.045)
    k.tube([(0.1, *barre), (0.5, *barre)], 0.004, l, seg=8)
    for x, c, dy in ((0.17, None, 5), (0.29, "#a9b29b", -7), (0.41, "#c98f6c", 3)):
        k.tube([(x, barre[0] - 0.006, barre[1] + 0.005), (x, barre[0], barre[1] + 0.0062), (x, barre[0] + 0.006, barre[1]), (x, barre[0], barre[1] - 0.011),
                (x, barre[0] - 0.007, barre[1] - 0.021), (x, barre[0], barre[1] - 0.028), (x, barre[0] + 0.006, barre[1] - 0.022)], 0.0015, l, seg=5)
        debut = len(k.parts)
        tasse(k, (0, 0, 0), "lib_ceramic", color=c, seg=14, r=0.037, h=0.08)
        k.group(debut, (0, 0, -0.0635), (0, -90, 0))
        k.group(debut, (x + 0.037, barre[0], barre[1] - 0.022), (0, 0, dy))
    assiettes(k, 0.094, (-0.36, 0.005, z1), 6, "lib_ceramic", seg=16)
    for i, c in enumerate(("#a9b29b", None)):
        bol(k, 0.062, (-0.17, 0.01, z1 + i * 0.019), "lib_ceramic", color=c, seg=16)
    for x, y in ((0.02, 0.055), (0.1, 0.05), (0.06, -0.025), (0.14, -0.03)):
        verre(k, (x, y, z1), r=0.032, h=0.1, seg=12)
    k.lathe([(0, 0), (0.045, 0), (0.05, 0.006), (0.05, 0.11), (0.052, 0.112), (0.052, 0.13), (0, 0.133)], (0.34, 0.02, z1), "lib_paper", 22, color="#8c3f33")
    k.lathe([(0, 0), (0.007, 0), (0.006, 0.006), (0.011, 0.012), (0, 0.016)], (0.34, 0.02, z1 + 0.132), l, 12)
    for x, y, h, r, mat, c in ((-0.42, 0.04, 0.28, 0.036, "lib_glass_amber", None), (-0.32, 0.02, 0.25, 0.038, "lib_glass_amber", "#8fae7a"), (-0.225, 0.05, 0.3, 0.034, "lib_glass_amber", None), (0.36, 0.03, 0.26, 0.04, "lib_glass_amber", "#8fae7a")):
        bouteille(k, (x, y, z2), h, r, mat, c)
    k.lathe([(0, 0), (0.05, 0), (0.054, 0.005), (0.058, 0.06), (0.04, 0.12), (0.024, 0.16), (0.026, 0.2), (0.034, 0.225), (0.032, 0.225), (0.022, 0.2), (0.036, 0.12), (0.052, 0.06), (0, 0.012)], (0.2, 0.02, z2), "lib_glass", 16)
    for i, c in enumerate(("#efe6d0", "#59697a", "#b0674a")):
        k.box((0.028, 0.15, 0.2 - 0.014 * i), (-0.06 + i * 0.0295, 0.025, z2), "lib_paper", r=0.002, seg=1, color=c)
    k.surface(z2)


# --------------------------------------------------------------------------- table haute, banquette

@piece("table_haute_120", "Table haute à repose-pieds", "table", "dining_table", variants=BOIS, styles=["scandinave", "retro", "contemporain"],
       tags=["cuisine", "salle à manger", "table haute", "mange-debout", "bar", "snack", "bois", "laiton"])
def table_haute_120(k):
    b, h, xt, yt, ouvre = "tint_oak", 0.884, 0.515, 0.27, 0.026
    plateau(k, 1.2, 0.7, 0.045, h, 0.036, b, biseau=0.01)

    def pied(z):
        t = 1 - z / h
        return xt + ouvre * t, yt + ouvre * t
    x0, y0 = pied(0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.sweep([(sx * x0, sy * y0, 0), (sx * xt, sy * yt, h + 0.002)], (0.058, 0.058), b, up=(0, 1, 0), scale=[(0.62, 0.62), (1, 1)], corner=0.012, tip=0.002)
    for s in (-1, 1):
        k.box((2 * xt - 0.05, 0.022, 0.085), (0, s * (yt + 0.004), h - 0.085), b, r=0.002, seg=1, grain=0)
        k.box((0.022, 2 * yt - 0.05, 0.085), (s * (xt + 0.004), 0, h - 0.085), b, r=0.002, seg=1, grain=1)
    k.front(0.4, 0.066, (0, -yt - 0.0165, h - 0.076), b, t=0.012, r=0.002)
    bouton(k, (0, -yt - 0.0165, h - 0.043), 0.0125)
    z = 0.225                                             # repose-pieds : traverses de bois, dessus gainé de laiton
    xr, yr = pied(z)
    for s in (-1, 1):
        k.box((2 * xr - 0.03, 0.03, 0.042), (0, s * yr, z - 0.021), b, r=0.004, grain=0)
        k.box((2 * xr - 0.13, 0.034, 0.012), (0, s * yr, z + 0.0125), "lib_brass", r=0.004)
        k.box((0.026, 2 * yr - 0.03, 0.036), (s * xr, 0, z - 0.018), b, r=0.004, grain=1)
    k.surface(h + 0.036)


def sangle(k, x, y, z, rot):
    """Boucle de cuir qui pend un coussin de dossier à sa barre."""
    tour = [(0, 0.0165 * math.cos(a), 0.0165 * math.sin(a)) for a in [math.radians(-55 + 290 * i / 10) for i in range(11)]]
    k.sweep([(0, 0.012, -0.075), *tour, (0, -0.012, -0.075)], (0.026, 0.0028), "lib_leather", up=(1, 0, 0), tip=0, corner=0.0008, n=1, at=(x, y, z), rot=(0, 0, rot))


@piece("banquette_coin_160", "Banquette d'angle coin repas", "seating", "bench", variants=TISSUS, styles=["scandinave", "japandi", "classique"],
       tags=["cuisine", "banquette", "coin repas", "angle", "salle à manger", "assise", "coussins", "lambris"], budget=9000)
def banquette_coin_160(k):
    b, t, z0, z1, m, d, p = "lib_oak", "tint_linen", 0.07, 0.36, 0.8, 0.475, 0.5
    xi, yi = m - p, d - p                                 # nus des assises dans le creux du L
    r = 0.022                                             # retrait du socle sous les coussins
    k.prism([(-m + r, d), (-m + r, yi + r + 0.018), (xi + r + 0.018, yi + r + 0.018), (xi + r + 0.018, -d + r + 0.018), (m, -d + r + 0.018), (m, d)], z1 - z0, (0, 0, z0), b, r=0)
    k.prism([(-m + 0.06, d), (-m + 0.06, yi + 0.09), (xi + 0.09, yi + 0.09), (xi + 0.09, -d + 0.09), (m, -d + 0.09), (m, d)], z0 + 0.002, (0, 0, 0), "lib_plastic_dark", r=0)
    lattes(k, -m + r, xi + r + 0.018, z0, z1, yi + r, b, pas=0.09, creux=0.005, ep=0.018, jour=0.05)
    lattes(k, xi + r, m, z0, z1, -d + r, b, pas=0.09, creux=0.005, ep=0.018, jour=0.05)
    debut = len(k.parts)
    lattes(k, d - p - r, d - r - 0.018, z0, z1, xi + r, b, pas=0.09, creux=0.005, ep=0.018, jour=0.05)
    k.group(debut, (0, 0, 0), (0, 0, -90))
    # assises : deux carreaux au fond, un sur le retour
    lg, ha = (2 * m - 0.004) / 2, 0.09
    for s in (-1, 1):
        k.boxed(lg - 0.004, p - 0.004, ha, (s * lg / 2, d - p / 2, z1), t, soft=0.32, res=0.078, bow=0.03, piping=0.004, both=False)
    k.boxed(p - 0.004, 2 * d - p - 0.006, ha, (m - p / 2, (yi - d) / 2, z1), t, soft=0.32, res=0.078, bow=0.03, piping=0.004, both=False)
    # dossiers pendus par des boucles de cuir à une barre de chêne
    zb, yb, xb = 0.865, d - 0.036, m - 0.036
    k.tube([(-m + 0.02, yb, zb), (xb, yb, zb)], 0.0135, b, seg=10)
    k.tube([(xb, yb + 0.012, zb), (xb, -d + 0.03, zb)], 0.0135, b, seg=10)
    for x in (-m + 0.1, -0.02, m - 0.18):
        k.tube([(x, d, zb), (x, yb, zb)], 0.0085, b, seg=8)
        k.cyl(0.021, 0.019, 0.008, (x, d, zb), b, seg=14, rot=(90, 0, 0))
    for y in (d - 0.2, -d + 0.1):
        k.tube([(m, y, zb), (xb, y, zb)], 0.0085, b, seg=8)
        k.cyl(0.021, 0.019, 0.008, (m, y, zb), b, seg=14, rot=(0, -90, 0))
    lc, hc, ep = 0.485, 0.33, 0.085
    for i in range(3):
        x = -m + 0.012 + (lc + 0.012) * (i + 0.5)
        k.boxed(lc, hc, ep, (x, d - 0.088, zb - 0.078 - hc / 2), t, soft=0.5, res=0.078, bow=0.05, piping=0.004, both=False, rot=(90, 0, 0))
        for s in (-1, 1):
            sangle(k, x + s * 0.15, yb, zb, 0)
    debut = len(k.parts)
    k.boxed(0.6, hc, ep, (0, 0, zb - 0.078 - hc / 2), t, soft=0.5, res=0.078, bow=0.05, piping=0.004, both=False, rot=(90, 0, 0))
    k.group(debut, (m - 0.088, d - 0.615, 0), (0, 0, -90))
    for s in (-1, 1):
        sangle(k, xb, d - 0.615 + s * 0.19, zb, 90)
    z = z1 + ha + 0.004                                   # appuyés contre les dossiers, sans y entrer
    coussin(k, -0.55, 0.16, z, 0.42, "#efe6d4", penche=71, cap=5)
    coussin(k, 0.37, 0.05, z, 0.44, "#6f7f74", penche=68, cap=-34)
    coussin(k, -0.09, 0.15, z, 0.35, "#d8b27c", penche=68, cap=-5, puff=0.11)
