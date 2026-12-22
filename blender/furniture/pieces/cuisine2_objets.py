"""Cuisine, suite : ce qui vit sur le plan de travail. Robot, balance, épices, théière, expresso, huiles, recettes, confitures, tarte, blender, salade.

Un flacon plein est peint à la couleur de son contenu, brillant, et le verre ne commence qu'au-dessus du niveau : deux verres superposés
paraîtraient laiteux.
"""
import math

from kit import at_z, bm_lathe, linear, oval, piece, rounded_rect
from pieces.cuisine import assiette, tasse
from pieces.cuisine_objets import APPAREILS, feuille, galet, melange
from pieces.luminaires import cercle, eclaircir
from pieces.rangements import BOIS, plateau
from pieces.repas import tourne

EMAIL = [("eau", "Vert d'eau", "#a9c7b8"), ("creme", "Crème", "#ece4d2"), ("rouge", "Rouge cerise", "#a3302c"), ("noir", "Noir mat", "#2b2c2e")]
GRES = [("creme", "Crème", "#efe8da"), ("sauge", "Vert sauge", "#a3ae97"), ("bleu", "Bleu gris", "#8096a5"), ("ocre", "Ocre", "#c99a55")]
TOILES = [("rouge", "Rouge", "#b5473c"), ("bleu", "Bleu", "#5f7f9b"), ("sauge", "Vert sauge", "#93a487"), ("moutarde", "Moutarde", "#d1a13e")]


def citron(k, at, cap, taille=1.0, color="#e8c437"):
    """Citron couché, bouts pointus ; at = point d'appui, axe selon Y tourné de cap."""
    debut = len(k.parts)
    o = k.lathe([(0, -0.039), (0.0045, -0.038), (0.007, -0.033), (0.0165, -0.025), (0.0255, -0.011), (0.0275, 0.001), (0.0252, 0.014), (0.016, 0.0265), (0.008, 0.0325), (0.005, 0.0385), (0, 0.04)],
                (0, 0, 0), "lib_plastic", 14, color=color)
    k.rumple(o, 0.0008, 0.005)
    k.group(debut, (0, 0, 0.0275), (90, 0, 0))
    k.group(debut, at, (0, 0, cap), taille)


def bulbe(k, at, r, color, rot=(0, 0, 0), mat="lib_plastic", seg=12):
    """Oignon, échalote ou tête d'ail, pointe en haut."""
    return k.lathe([(0, 0.05 * r), (0.3 * r, 0), (0.8 * r, 0.3 * r), (r, 0.8 * r), (0.92 * r, 1.2 * r), (0.5 * r, 1.6 * r), (0.17 * r, 1.85 * r), (0.1 * r, 2.3 * r), (0, 2.35 * r)], at, mat, seg, rot=rot, color=color)


def etiquette(k, x, y, z, r, h, ouvre=62, color="#f3ecda", mat="lib_paper"):
    """Étiquette collée sur un pot rond, tournée vers l'avant, sans texte."""
    arc = [math.radians(-ouvre + 2 * ouvre * i / 7) for i in range(8)]
    k.loft([[(x + r * math.sin(a), y - r * math.cos(a), zz) for a in arc] for zz in (z, z + h)], mat, caps=(False, False), closed=False, color=color)


# --------------------------------------------------------------------------- petit électroménager

@piece("robot_patissier", "Robot pâtissier", "kitchen", "worktop_decor", mount="surface", variants=EMAIL, styles=["retro", "classique", "scandinave"],
       tags=["cuisine", "robot", "pâtisserie", "gâteau", "bol inox", "électroménager"])
def robot_patissier(k):
    m, a, xb = "tint_lacquer", "lib_steel", -0.088
    pied = rounded_rect(0.345, 0.212, 0.095, 8)
    k.loft([at_z(pied, z, k=q) for z, q in ((0.003, 0.95), (0.0065, 0.985), (0.012, 1), (0.023, 1), (0.03, 0.985), (0.034, 0.945))], m, soft=True)
    for x in (-0.11, 0.12):
        for s in (-1, 1):
            k.cyl(0.013, 0.013, 0.005, (x, s * 0.06, 0), "lib_plastic_dark", seg=12)
    k.loft([at_z(oval(w, d, 28, p=2.6), z, dx) for w, d, z, dx in ((0.148, 0.17, 0.031, 0.094), (0.126, 0.146, 0.05, 0.103), (0.103, 0.118, 0.11, 0.113), (0.1, 0.108, 0.18, 0.112), (0.13, 0.112, 0.245, 0.1))], m, soft=True)
    tete = ((-0.183, 0.012, 0.012, 0.288), (-0.179, 0.034, 0.032, 0.288), (-0.17, 0.047, 0.0445, 0.288), (-0.15, 0.0555, 0.053, 0.288), (-0.11, 0.061, 0.059, 0.287), (-0.03, 0.0635, 0.0615, 0.286),
            (0.06, 0.0625, 0.0595, 0.284), (0.12, 0.0575, 0.0535, 0.281), (0.155, 0.047, 0.0435, 0.278), (0.172, 0.032, 0.03, 0.276), (0.178, 0.013, 0.012, 0.275))
    k.loft([[(x, u, zc + v) for u, v in oval(2 * p, 2 * q, 26, p=2.4)] for x, p, q, zc in tete], m, soft=True)
    k.loft([[(x, u, 0.287 + v) for u, v in oval(2 * p, 1.934 * p, 26, p=2.4)] for x, p in ((-0.1285, 0.0607), (-0.1165, 0.062))], a)       # collier
    k.lathe([(0, 0), (0.021, 0), (0.021, 0.006), (0.018, 0.009), (0, 0.0095)], (-0.179, 0, 0.288), a, 20, rot=(0, -90, 0))
    k.lathe([(0, 0), (0.028, 0), (0.036, 0.007), (0.044, 0.024), (0.045, 0.036), (0, 0.036)], (xb, 0, 0.2), a, 26)
    k.cyl(0.0085, 0.0085, 0.04, (xb + 0.014, 0, 0.17), a, seg=12)
    k.tube([(xb + 0.014 + x, 0, z) for x, z in ((0, 0.18), (-0.03, 0.165), (-0.052, 0.135), (-0.046, 0.108), (0, 0.095), (0.046, 0.108), (0.052, 0.135), (0.03, 0.165))], 0.0045, "lib_accent", seg=6, closed=True, smooth=0.02, color="#e9e6df")
    k.lathe([(0, 0), (0.045, 0), (0.05, 0.003), (0.05, 0.011), (0.072, 0.029), (0.098, 0.074), (0.1055, 0.12), (0.107, 0.15), (0.1098, 0.1525), (0.1075, 0.155), (0.1045, 0.151), (0.1028, 0.12), (0.095, 0.0755), (0.07, 0.033), (0, 0.02)], (xb, 0, 0.034), a, 36)
    k.rumple(k.lathe([(0, 0), (0.0925, 0), (0.07, 0.008), (0.035, 0.004), (0, 0.012)], (xb, 0, 0.117), "lib_accent", 24, color="#f0dcae"), 0.0024, 0.03)      # pâte
    c, s = math.cos(math.radians(-128)), math.sin(math.radians(-128))
    k.tube([(xb + r * c, r * s, z) for r, z in ((0.104, 0.172), (0.126, 0.177), (0.138, 0.152), (0.132, 0.108), (0.112, 0.086), (0.09, 0.09))], 0.0055, a, smooth=0.012, seg=8)
    k.box((0.05, 0.003, 0.007), (0.03, -0.0622, 0.2815), "lib_plastic_dark", r=0.001, seg=1)
    k.tube([(0.018, -0.062, 0.285), (0.018, -0.079, 0.285)], 0.003, a, seg=8)
    k.sphere(0.0078, (0.018, -0.083, 0.2772), "lib_plastic_dark", sub=2)


@piece("balance_cuisine", "Balance à cadran et citrons", "kitchen", "worktop_decor", mount="surface", variants=[EMAIL[1], EMAIL[0], EMAIL[2], EMAIL[3]], styles=["retro", "classique", "mediterraneen"],
       tags=["cuisine", "balance", "cadran", "citrons", "pâtisserie", "vintage"])
def balance_cuisine(k):
    noir, dy = "#2a2a2c", 0.019
    k.loft([at_z(rounded_rect(w, d, c, 5), z, 0, y) for w, d, c, z, y in ((0.19, 0.145, 0.022, 0.006, 0), (0.198, 0.153, 0.026, 0.012, 0), (0.15, 0.108, 0.03, 0.145, dy), (0.14, 0.098, 0.03, 0.155, dy), (0.112, 0.07, 0.024, 0.16, dy))], "tint_lacquer", soft=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl(0.011, 0.011, 0.009, (sx * 0.075, sy * 0.052, 0), "lib_plastic_dark", seg=10)
    debut = len(k.parts)                                  # cadran dessiné debout, puis couché sur la face inclinée
    k.cyl(0.057, 0.057, 0.006, (0, 0.003, 0), "lib_accent", seg=36, bevel=0, rot=(90, 0, 0), color="#f8f4e8")
    k.lathe([(0.0555, 0), (0.061, 0), (0.0625, 0.005), (0.0605, 0.0085), (0.0565, 0.0075), (0.0555, 0)], (0, 0.001, 0), "lib_steel", 36, rot=(90, 0, 0))
    for i in range(40):
        long, e = 0.0085 if i % 4 == 0 else 0.0048, len(k.parts)
        k.box((0.0016 if i % 4 == 0 else 0.0008, 0.0004, long), (0, -0.0032, 0.0525 - long), "lib_accent", r=0, color=noir)
        k.group(e, (0, 0, 0), (0, 9 * i, 0))
    for i, t in enumerate("01234"):
        an = math.radians(72 * i)
        k.digits(t, (0.0365 * math.sin(an), -0.0034, 0.0365 * math.cos(an) - 0.0045), 0.009, "lib_accent", color=noir)
    e = len(k.parts)
    k.prism([(-0.0021, -0.014), (0.0021, -0.014), (0.0007, 0.043), (-0.0007, 0.043)], 0.0008, (0, -0.0042, 0), "lib_accent", r=0, rot=(90, 0, 0), color="#b8322a")
    k.group(e, (0, 0, 0), (0, 47, 0))
    k.cyl(0.005, 0.0042, 0.003, (0, -0.0038, 0), "lib_steel", seg=12, rot=(90, 0, 0))
    k.group(debut, (0, -0.0553, 0.08), (-17.3, 0, 0))
    k.lathe([(0, 0), (0.026, 0), (0.026, 0.004), (0.017, 0.007), (0.0145, 0.02), (0, 0.02)], (0, dy, 0.159), "lib_steel", 20)
    k.lathe([(0, 0), (0.05, 0), (0.056, 0.003), (0.1, 0.021), (0.12, 0.038), (0.1218, 0.0395), (0.1195, 0.0408), (0.0985, 0.0248), (0.054, 0.0062), (0, 0.0042)], (0, dy, 0.177), "lib_steel", 40)
    for an in (80, 200, 320):
        citron(k, (0.037 * math.cos(math.radians(an)), dy + 0.037 * math.sin(math.radians(an)), 0.1815), an + 8)
    citron(k, (0.002, dy, 0.223), 40, 0.95, "#dfbb33")
    feuille(k, (0.026, dy - 0.0288, 0.2492), -62, 42, 0.046, 0.021, "lib_leaf", n=4, creux=0.1, tombe=1.3)      # tient au bout du citron du dessus


@piece("machine_expresso", "Machine à expresso", "kitchen", "worktop_decor", mount="surface", variants=[EMAIL[2], EMAIL[1], EMAIL[3], EMAIL[0]], styles=["retro", "contemporain", "industriel"],
       tags=["cuisine", "café", "expresso", "machine à café", "tasses", "petit déjeuner", "électroménager"])
def machine_expresso(k):
    m, a, n, x, y = "tint_lacquer", "lib_steel", "lib_plastic_dark", -0.035, -0.068
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl(0.014, 0.012, 0.01, (sx * 0.1, sy * 0.11 + 0.005, 0), n, seg=12)
    k.plate(0.26, 0.29, 0.052, (0, 0.005, 0.009), m, corner=0.022, r=0.004, n=4)
    k.plate(0.215, 0.135, 0.004, (0, -0.066, 0.0605), a, corner=0.008, r=0.001, n=3)
    for i in range(10):
        k.box((0.17, 0.0045, 0.0006), (0, -0.118 + i * 0.0115, 0.0644), n, r=0)
    k.plate(0.26, 0.13, 0.19, (0, 0.085, 0.06), m, corner=0.02, r=0.002, n=4)
    k.box((0.225, 0.003, 0.178), (0, 0.019, 0.066), a, r=0.001, seg=1)
    k.plate(0.26, 0.285, 0.09, (0, 0.0075, 0.248), m, corner=0.024, r=0.006, n=5)
    k.plate(0.2615, 0.2865, 0.005, (0, 0.0075, 0.2455), a, corner=0.0245, r=0.001, n=5)
    k.lathe([(0, 0), (0.03, 0), (0.0365, 0.004), (0.037, 0.03), (0, 0.03)], (x, y, 0.216), a, 24)       # groupe, porte-filtre, deux becs
    k.lathe([(0, 0), (0.02, 0), (0.031, 0.006), (0.0395, 0.008), (0.0395, 0.022), (0, 0.022)], (x, y, 0.194), a, 24)
    for s in (-1, 1):
        k.tube([(x, y, 0.197), (x + s * 0.004, y, 0.186), (x + s * 0.0125, y, 0.179), (x + s * 0.0135, y, 0.167)], 0.0045, a, seg=8, smooth=0.008)
    k.tube([(x, y - 0.036, 0.207), (x, y - 0.062, 0.206)], 0.0075, a, seg=10)
    k.tube([(x, y - 0.058, 0.206), (x, y - 0.064, 0.206), (x, y - 0.1, 0.2045), (x, y - 0.15, 0.201), (x, y - 0.161, 0.2)], [0.007, 0.0105, 0.0125, 0.0138, 0.0095], n, seg=12)
    tasse(k, (x, y, 0.065), "lib_ceramic", r=0.03, h=0.052, seg=20)
    k.lathe([(0, 0), (0.0262, 0)], (x, y, 0.108), "lib_ceramic", 18, color="#8a5a30")
    gx, gz = 0.066, 0.294                                 # manomètre
    k.lathe([(0, 0), (0.0225, 0), (0.024, 0.003), (0.0235, 0.0075), (0.0208, 0.0085), (0.0198, 0.005), (0, 0.005)], (gx, -0.1345, gz), a, 24, rot=(90, 0, 0))
    k.cyl(0.0196, 0.0196, 0.0006, (gx, -0.1392, gz), "lib_ceramic", seg=20, bevel=0, rot=(90, 0, 0))
    for i in range(9):
        e = len(k.parts)
        k.box((0.001, 0.0003, 0.004), (0, -0.1401, 0.0135), "lib_ceramic", r=0, color="#2a2a2c")
        k.group(e, (gx, 0, gz), (0, -120 + 30 * i, 0))
    e = len(k.parts)
    k.box((0.0014, 0.0004, 0.02), (0, -0.1404, -0.005), "lib_ceramic", r=0, color="#b8322a")
    k.group(e, (gx, 0, gz), (0, -32, 0))
    for i in range(3):
        k.lathe([(0, 0), (0.0108, 0), (0.0108, 0.002), (0.0082, 0.0035), (0.0076, 0.0065), (0, 0.007)], (-0.1 + i * 0.034, -0.135, gz), a, 16, rot=(90, 0, 0))
    k.cyl(0.0024, 0.0024, 0.0012, (0.006, -0.135, gz), "lib_ceramic", seg=8, bevel=0, rot=(90, 0, 0), color="#e2542f")
    k.lathe([(0, 0), (0.006, 0), (0.006, 0.01), (0.017, 0.012), (0.0175, 0.028), (0.015, 0.031), (0, 0.031)], (0.1295, -0.07, 0.292), n, 16, rot=(0, 90, 0))
    k.tube([(0.098, -0.105, 0.249), (0.097, -0.103, 0.2), (0.09, -0.094, 0.14), (0.087, -0.09, 0.106)], 0.0038, a, seg=8, smooth=0.02)
    k.lathe([(0, 0), (0.027, 0), (0.03, 0.003), (0.0305, 0.022), (0.024, 0.05), (0.0262, 0.066), (0.0248, 0.066), (0.0225, 0.05), (0.0285, 0.022), (0.027, 0.006), (0, 0.004)], (0.083, -0.083, 0.0645), a, 20)
    k.tube([(0.1065, -0.083, 0.122), (0.127, -0.083, 0.12), (0.13, -0.083, 0.098), (0.112, -0.083, 0.08)], 0.0028, a, seg=6, smooth=0.01)
    k.tube([(px, py + 0.0075, 0.362) for px, py in rounded_rect(0.232, 0.256, 0.03, 4)], 0.0035, a, seg=5, closed=True)       # galerie chauffe-tasses
    for px, py in ((-0.1, -0.118), (0.1, -0.118), (-0.1, 0.133), (0.1, 0.133)):
        k.cyl(0.0032, 0.0032, 0.026, (px, py, 0.336), a, seg=8, bevel=0)
    for px, py, c, cap in ((-0.055, 0.035, None, 40), (0.03, 0.055, "#d8cdb9", -60), (0.045, -0.05, None, 15)):
        e = len(k.parts)
        tasse(k, (0, 0, 0), "lib_ceramic", color=c, r=0.031, h=0.05, seg=13)
        k.group(e, (px, py, 0.338), (0, 0, cap))


@piece("blender", "Blender et smoothie", "kitchen", "worktop_decor", mount="surface", variants=APPAREILS + [EMAIL[2]], styles=["contemporain", "retro", "scandinave"],
       tags=["cuisine", "blender", "mixeur", "smoothie", "fraises", "électroménager"])
def blender(k):
    m, n, a = "tint_lacquer", "lib_plastic_dark", "lib_steel"
    k.plate(0.152, 0.152, 0.008, (0, 0, 0), n, corner=0.036, r=0.002)
    k.loft([at_z(rounded_rect(w, w, c, 6), z) for w, c, z in ((0.16, 0.04, 0.006), (0.168, 0.044, 0.014), (0.16, 0.043, 0.05), (0.138, 0.041, 0.1), (0.118, 0.038, 0.126), (0.108, 0.035, 0.132))], m, soft=True)
    k.lathe([(0, 0), (0.052, 0), (0.054, 0.003), (0.054, 0.011), (0.05, 0.014), (0, 0.014)], (0, 0, 0.131), a, 30)
    debut = len(k.parts)
    k.lathe([(0, 0), (0.0245, 0), (0.0245, 0.003), (0.02, 0.0045), (0.0192, 0.016), (0.0172, 0.018), (0, 0.018)], (0, 0, 0), a, 24, rot=(90, 0, 0))
    k.box((0.0028, 0.0006, 0.013), (0, -0.0181, 0.003), n, r=0)
    for s in (-1, 1):
        k.box((0.017, 0.004, 0.009), (s * 0.044, 0, -0.0045), n, r=0.0012, seg=1)
    k.group(debut, (0, -0.0772, 0.062), (-12.4, 0, 0))
    k.loft([at_z(rounded_rect(w, w, 0.03, 5), z) for w, z in ((0.104, 0.144), (0.108, 0.147), (0.108, 0.164), (0.103, 0.167))], n)

    def cote(z):
        return 0.1 + 0.03 * (z - 0.165) / 0.22
    niveau = 0.302                                        # paroi peinte sous le niveau, verre au-dessus
    k.loft([at_z(rounded_rect(cote(z), cote(z), 0.03, 6), z) for z in (0.166, 0.21, 0.256, niveau)], "lib_ceramic", color="#d1788f")
    k.rumple(k.loft([at_z(rounded_rect(cote(niveau) - 0.002, cote(niveau) - 0.002, 0.03, 6), niveau + dz, k=q) for dz, q in ((0, 1), (0.0025, 0.92), (0.0015, 0.45))], "lib_ceramic", color="#eab6c2"), 0.0012, 0.012)
    k.loft([at_z(rounded_rect(cote(z), cote(z), 0.03, 6), z) for z in (niveau, 0.345, 0.386)], "lib_glass", caps=(False, False))
    k.tube(at_z(rounded_rect(0.1305, 0.1305, 0.03, 6), 0.386), 0.002, "lib_glass", seg=6, closed=True)
    for i in range(6):
        z = 0.2 + i * 0.03
        k.box((0.016 if i % 2 else 0.01, 0.0005, 0.0014), (-0.028, -cote(z) / 2 - 0.0004, z), "lib_ceramic", r=0)
    k.plate(0.134, 0.134, 0.013, (0, 0, 0.386), n, corner=0.032, r=0.004)
    k.lathe([(0, 0), (0.027, 0), (0.0265, 0.012), (0.024, 0.0145), (0, 0.0145)], (0, 0, 0.3985), n, 22)
    k.tube([(0.056, 0, 0.36), (0.082, 0, 0.365), (0.102, 0, 0.348), (0.105, 0, 0.3), (0.096, 0, 0.238), (0.074, 0, 0.216), (0.05, 0, 0.217)], 0.0085, n, seg=10, smooth=0.016)
    for x, y, cap, t in ((-0.062, -0.118, 25, 1.0), (-0.018, -0.128, 150, 0.9)):     # deux fraises au pied
        debut = len(k.parts)
        o = k.lathe([(0, 0), (0.005, 0.002), (0.0125, 0.014), (0.0155, 0.025), (0.013, 0.033), (0.006, 0.036), (0, 0.0355)], (0, 0, 0), "lib_ceramic", 12, color="#c22f2b")
        k.rumple(o, 0.0006, 0.004)
        for i in range(5):
            feuille(k, (0, 0, 0.0355), 72 * i, 5, 0.013, 0.007, "lib_leaf", n=2, creux=0.05, tombe=0.6)
        k.group(debut, (0, 0, 0.0162), (90, 0, 0))
        k.group(debut, (x, y, 0), (0, 0, cap), t)


# --------------------------------------------------------------------------- épices, huiles, bocaux

@piece("etagere_epices", "Étagère à épices", "kitchen", "worktop_decor", mount="surface", variants=BOIS, styles=["scandinave", "japandi", "classique", "mediterraneen"],
       tags=["cuisine", "épices", "étagère", "bocaux", "paprika", "curry", "herbes"])
def etagere_epices(k):
    b, l, p, r, h = "tint_oak", 0.342, 0.082, 0.0225, 0.078
    flanc = [(-p / 2, 0), (p / 2, 0), (p / 2, 0.268), (0.014, 0.268), (-0.012, 0.258), (-0.03, 0.236), (-p / 2, 0.205)]
    for x in (-l / 2, l / 2 - 0.012):
        k.prism(flanc, 0.012, (x, 0, 0), b, r=0.0025, rot=(90, 0, 90))
    teintes = (("#b5451f", "#d99a22", "#6d7a45", "#8c4f2b", "#2e2925", "#e3b5a2"), ("#8f1f1a", "#c9a35c", "#77804f", "#cf8a2e", "#5b3d28", "#a98f55"))
    for z, tons in zip((0.018, 0.146), teintes):
        k.box((l - 0.024, p - 0.008, 0.01), (0, 0.004, z), b, r=0.0015, seg=1, grain=0)
        k.box((l - 0.024, 0.007, 0.034), (0, p / 2 - 0.0036, z + 0.048), b, r=0.0015, seg=1, grain=0)
        k.tube([(-l / 2 + 0.01, -p / 2 + 0.008, z + 0.034), (l / 2 - 0.01, -p / 2 + 0.008, z + 0.034)], 0.0038, b, seg=8)
        for i, c in enumerate(tons):
            x, y, zz, s = -0.1295 + i * 0.0518, 0.003, z + 0.0102, h * k.rng.uniform(0.6, 0.78)
            eclaircir(k.lathe([(0, 0), (r - 0.002, 0), (r, 0.0025), (r, s), (0, s + 0.002)], (x, y, zz), "lib_ceramic", 14, color=c), 1.7)
            eclaircir(k.lathe([(r, s), (r, h * 0.82), (r - 0.0045, h * 0.93), (r - 0.0045, h)], (x, y, zz), "lib_glass", 14), 1.7)
            k.cyl(r - 0.0022, r - 0.0022, 0.015, (x, y, zz + h - 0.002), "lib_steel", seg=14)
            etiquette(k, x, y, zz + 0.03, r + 0.0006, 0.021, 48)


def huilier(k, at, r, h, plein, couleur, cap=0.0):
    """Bouteille à bec verseur : bas peint à la couleur de l'huile, haut en verre."""
    (x, y, z), s, debut = at, h * plein, len(k.parts)
    k.lathe([(0, 0), (r - 0.003, 0), (r, 0.003), (r, s), (0, s + 0.0004)], (0, 0, 0), "lib_ceramic", 22, color=couleur)
    k.lathe([(r, s), (r, h * 0.56), (r * 0.9, h * 0.64), (r * 0.5, h * 0.74), (r * 0.36, h * 0.81), (r * 0.34, h * 0.96), (r * 0.43, h * 0.965), (r * 0.43, h)], (0, 0, 0), "lib_glass", 22)
    k.cyl(r * 0.33, r * 0.42, 0.016, (0, 0, h - 0.007), "lib_accent", seg=14, color="#c39a6b")
    k.tube([(0, 0, h + 0.006), (0, 0, h + 0.024), (0.004, 0, h + 0.034), (0.014, 0, h + 0.044)], [0.0045, 0.0042, 0.0036, 0.003], "lib_steel", seg=8)
    etiquette(k, 0, 0, h * 0.14, r + 0.0006, h * 0.23, 58)
    k.box((r * 0.9, 0.0005, 0.0024), (0, -r - 0.0013, h * 0.29), "lib_accent", r=0, color=couleur)
    k.group(debut, at, (0, 0, cap))


@piece("bouteilles_huile", "Huile, vinaigre et moulin à poivre", "kitchen", "worktop_decor", mount="surface", variants=BOIS, styles=["mediterraneen", "classique", "scandinave", "japandi"],
       tags=["cuisine", "huile d'olive", "vinaigre", "poivre", "sel", "moulin", "ail", "condiments"])
def bouteilles_huile(k):
    b, z = "tint_oak", 0.0142
    plateau(k, 0.33, 0.175, 0.07, 0, 0.014, b, biseau=0.004, grain=0)
    huilier(k, (-0.108, 0.022, z), 0.033, 0.232, 0.47, "#a9942b", 14)
    huilier(k, (-0.03, 0.04, z), 0.028, 0.182, 0.42, "#3b1a13", -20)
    tourne(k, [(0, 0), (0.0265, 0), (0.028, 0.004), (0.0265, 0.016), (0.0205, 0.045), (0.0195, 0.075), (0.0235, 0.105), (0.0265, 0.12), (0.0262, 0.127), (0.0215, 0.13), (0.0215, 0.1325), (0.0262, 0.136), (0.0272, 0.152), (0.0225, 0.172), (0.012, 0.183), (0, 0.185)],
           (0.043, 0.036, z), b, seg=26)
    k.lathe([(0, 0), (0.0045, 0), (0.0045, 0.005), (0.0078, 0.009), (0.0078, 0.014), (0.0045, 0.0175), (0, 0.018)], (0.043, 0.036, z + 0.1845), "lib_steel", 14)
    x, y = 0.11, 0.018                                    # main à sel, petite cuillère de bois
    k.lathe([(0, 0), (0.03, 0), (0.034, 0.003), (0.038, 0.02), (0.0365, 0.042), (0.0372, 0.0455), (0.035, 0.0462), (0.0335, 0.042), (0.0345, 0.02), (0, 0.012)], (x, y, z), "lib_ceramic", 28)
    k.rumple(k.lathe([(0, 0), (0.0338, 0), (0.02, 0.006), (0, 0.009)], (x, y, z + 0.029), "lib_accent", 18, color="#fbfaf6"), 0.0012, 0.006)
    debut = len(k.parts)
    galet(k, 0.0095, 0.004, 0.024, (0, 0, 0), b, n=10, m=6)
    k.tube([(0, 0, 0.02), (0, 0, 0.055), (0, 0, 0.074)], [0.0024, 0.0026, 0.0034], b, seg=8)
    k.group(debut, (x - 0.004, y + 0.002, z + 0.031), (14, 38, 0))
    for dx, dy, rr, rot in ((0.034, -0.042, 0.0205, (8, -6, 20)), (0.079, -0.052, 0.0185, (-10, 12, 70))):       # têtes d'ail
        o = bulbe(k, (dx, dy, z), rr, "#f2ebdc", rot, "lib_accent", 14)
        k.paint(o, lambda px, py, pz: melange("#f4eee1", "#c9a3a8", 0.45 * abs(math.sin(3.5 * math.atan2(py, px))) * (1 if pz < 0.034 else 0.3)))


def coiffe(k, r, h, mat="tint_cotton", n=44):
    """Rond de tissu froncé sur le couvercle, serré par une ficelle : fronces de plus en plus larges vers le bas."""
    phase = k.rng.uniform(0, 6)

    def tour(rr, z, onde, e=0.0):
        return [((rr - e) * (1 + onde * math.cos(9 * t + phase) + onde * 0.4 * math.cos(5 * t)) * math.cos(t), (rr - e) * (1 + onde * math.cos(9 * t + phase) + onde * 0.4 * math.cos(5 * t)) * math.sin(t),
                 z + 0.05 * onde * math.sin(4 * t + phase)) for t in (math.tau * i / n for i in range(n))]
    bas = [tour(r * 1.46, h - 0.034, 0.075), tour(r * 1.24, h - 0.021, 0.05), tour(r * 0.965, h - 0.0125, 0.012)]
    k.loft([*bas, tour(r * 0.985, h - 0.004, 0.004), tour(r * 0.9, h + 0.0022, 0), tour(r * 0.45, h + 0.004, 0), [(0, 0, h + 0.0045)]], mat, caps=(False, False), soft=True)
    k.loft([tour(r * 1.46, h - 0.034, 0.075, 0.0007), tour(r * 1.24, h - 0.021, 0.05, 0.0009), tour(r * 0.965, h - 0.0125, 0.012, 0.0012)], mat, caps=(False, False), flip=True, soft=True)
    k.tube(cercle(r * 0.975, h - 0.0125, 24), 0.0016, "lib_accent", seg=5, closed=True, color="#d8c69a")
    y = -r * 0.99
    for s in (-1, 1):                                     # nœud : deux boucles, deux bouts
        k.tube([(0, y, h - 0.0125), (s * 0.009, y - 0.005, h - 0.0085), (s * 0.0165, y - 0.006, h - 0.0135), (s * 0.009, y - 0.0055, h - 0.0175), (0, y - 0.001, h - 0.0135)], 0.0011, "lib_accent", seg=5, smooth=0.004, color="#d8c69a")
        k.tube([(0, y - 0.001, h - 0.013), (s * 0.006, y - 0.0075, h - 0.026), (s * 0.0105, y - 0.0115, h - 0.041)], 0.0011, "lib_accent", seg=5, color="#d8c69a")


def confiture(k, at, r, h, couleur, cap=0.0):
    debut, s = len(k.parts), h * 0.8
    k.lathe([(0, 0), (r - 0.003, 0), (r, 0.004), (r, s), (0, s + 0.0004)], (0, 0, 0), "lib_ceramic", 24, color=couleur)
    k.lathe([(r, s), (r, h * 0.86), (r * 0.9, h * 0.92), (r * 0.9, h), (0, h)], (0, 0, 0), "lib_glass", 24)
    coiffe(k, r, h)
    etiquette(k, 0, 0, h * 0.13, r + 0.0007, h * 0.36, 52)
    for dz, w in ((0.3, 1.0), (0.235, 0.66)):
        k.box((r * w, 0.0005, 0.0019), (0, -r - 0.0014, h * dz), "lib_accent", r=0, color="#6d6257")
    k.cyl(0.0048, 0.0048, 0.0005, (0, -r - 0.0009, h * 0.405), "lib_accent", seg=12, bevel=0, rot=(90, 0, 0), color=couleur)
    k.group(debut, at, (0, 0, cap))


@piece("pots_conserve", "Confitures et bocal d'olives", "kitchen", "worktop_decor", mount="surface", variants=TOILES, styles=["classique", "mediterraneen", "retro"],
       tags=["cuisine", "confiture", "conserve", "bocal", "olives", "tissu", "pots"], budget=7000)
def pots_conserve(k):
    confiture(k, (-0.062, -0.028, 0), 0.036, 0.092, "#8a1d22", -14)
    confiture(k, (0.03, -0.045, 0), 0.034, 0.082, "#d07f22", 10)
    r, h, x, y = 0.05, 0.148, 0.026, 0.052                # bocal à étrier : joint de caoutchouc, étrier d'acier
    k.lathe([(0, 0), (r - 0.004, 0), (r, 0.005), (r, h * 0.74), (r * 0.86, h * 0.85), (r * 0.84, h * 0.93), (r * 0.9, h * 0.94)], (x, y, 0), "lib_glass", 24)
    k.lathe([(0.0395, 0), (0.0465, 0), (0.0468, 0.002), (0.0465, 0.004), (0.0395, 0.004), (0.0395, 0)], (x, y, h * 0.94), "lib_accent", 26, color="#cf6a33")
    k.lathe([(0.0445, 0), (0.0455, 0.004), (0.043, 0.008), (0.03, 0.013), (0, 0.0145)], (x, y, h * 0.94 + 0.004), "lib_glass", 24)
    for zz, rr in ((h * 0.9, 0.0435), (h * 0.94 + 0.0075, 0.0452)):
        k.tube(cercle(rr, zz, 26, x, y), 0.0014, "lib_steel", seg=5, closed=True)
    for s in (-1, 1):
        k.tube([(x + s * 0.017, y - 0.0425, h * 0.94 + 0.008), (x + s * 0.019, y - 0.052, h * 0.9), (x + s * 0.0165, y - 0.057, h * 0.72)], 0.0014, "lib_steel", seg=5)
        k.tube([(x + s * 0.012, y + 0.043, h * 0.94 + 0.008), (x + s * 0.012, y + 0.052, h * 0.92), (x + s * 0.012, y + 0.043, h * 0.89)], 0.0014, "lib_steel", seg=5)
    k.tube([(x - 0.0165, y - 0.057, h * 0.72), (x + 0.0165, y - 0.057, h * 0.72)], 0.0014, "lib_steel", seg=5)
    for couche in range(6):
        for i in range(9):
            a, pose = math.tau * (i + 0.5 * (couche % 2)) / 9 + k.rng.uniform(-0.08, 0.08), len(k.parts)
            o = k.add(bm_lathe([(0, -0.0112), (0.0058, -0.0088), (0.0088, 0), (0.0058, 0.0088), (0, 0.0112)], 7), "lib_ceramic", color=k.rng.choice(("#8f9a3e", "#a0a54c", "#7f8a38", "#6a4d3a")), keep_uv=True, soft=True)
            eclaircir(o, 1.3)
            k.group(pose, (0, 0, 0), (90, 0, k.rng.uniform(0, 180)))
            k.group(pose, (x + 0.0385 * math.cos(a), y + 0.0385 * math.sin(a), 0.0115 + couche * 0.0162 + k.rng.uniform(-0.001, 0.001)))
    k.lathe([(0, 0), (0.0375, 0), (0.0375, 0.09), (0, 0.092)], (x, y, 0.003), "lib_ceramic", 14, color="#59602c")      # cœur du bocal : les olives cachées


# --------------------------------------------------------------------------- à table

@piece("theiere_tasses", "Théière à anse de rotin et deux tasses", "kitchen", "worktop_decor", mount="surface", variants=[GRES[1], GRES[0], GRES[2], GRES[3]], styles=["japandi", "scandinave", "classique"],
       tags=["cuisine", "thé", "théière", "tasses", "madeleine", "petit déjeuner", "goûter", "grès"])
def theiere_tasses(k):
    g, debut = "tint_stoneware", len(k.parts)
    k.lathe([(0, 0.003), (0.04, 0.003), (0.043, 0), (0.047, 0.004), (0.07, 0.02), (0.0825, 0.044), (0.083, 0.054), (0.076, 0.076), (0.06, 0.092), (0.046, 0.099), (0.044, 0.1025), (0, 0.1)], (0, 0, 0), g, 36)
    k.lathe([(0, 0.099), (0.046, 0.1005), (0.0465, 0.1035), (0.038, 0.1085), (0.014, 0.1145), (0.0065, 0.1165), (0.006, 0.121), (0.0125, 0.126), (0.013, 0.131), (0.0075, 0.136), (0, 0.137)], (0, 0, 0), g, 30)
    k.taper([(0.064, 0, 0.044), (0.096, 0, 0.056), (0.115, 0, 0.081), (0.131, 0, 0.098)], 0.0185, 0.0088, g, seg=12)
    k.cyl(0.0063, 0.0063, 0.0008, (0.1307, 0, 0.0978), "lib_accent", seg=12, bevel=0, rot=(0, 45, 0), color="#3a2c22")
    for s in (-1, 1):
        k.tube([(s * 0.045, 0, 0.094), (s * 0.049, 0, 0.11), (s * 0.058, 0, 0.111), (s * 0.063, 0, 0.086)], 0.0036, g, seg=8, smooth=0.008)
        for i in range(4):                                # ligature de l'anse
            k.lathe([(0.0055, 0), (0.0072, 0.0012), (0.0072, 0.0026), (0.0055, 0.0038)], (s * (0.0565 + 0.0009 * i), 0, 0.114 + 0.0036 * i), "lib_accent", 10, color="#8a6238")
    k.tube([(-0.0545, 0, 0.107), (-0.0575, 0, 0.13), (-0.056, 0, 0.16), (-0.034, 0, 0.188), (0, 0, 0.197), (0.034, 0, 0.188), (0.056, 0, 0.16), (0.0575, 0, 0.13), (0.0545, 0, 0.107)], 0.0054, "lib_rattan", seg=9, smooth=0.012)
    k.group(debut, (-0.085, 0.03, 0), (0, 0, -24))
    for x, y, cap in ((0.098, 0.052, 25), (0.058, -0.088, -40)):
        assiette(k, 0.07, (x, y, 0), g, seg=30)
        debut = len(k.parts)
        tasse(k, (0, 0, 0), g, r=0.0385, h=0.055, seg=24)
        k.lathe([(0, 0), (0.0335, 0)], (0, 0, 0.0455), "lib_ceramic", 20, color="#a4602a")
        k.group(debut, (x, y, 0.0055), (0, 0, cap))
    for x, y, cap in ((0.05, 0.098, 40), (0.007, -0.084, -65)):      # une madeleine sur chaque soucoupe
        debut = len(k.parts)
        o = k.sphere(0.02, (0, 0, 0), "lib_accent", scale=(1.3, 0.8, 0.46), sub=2)
        k.paint(o, lambda px, py, pz: melange("#c5843c", "#e7bd74", 0.5 + 0.5 * math.sin(px * 420) * (pz > 0.004) + (0.3 if pz < 0.004 else 0)))
        k.group(debut, (x, y, 0.0105), (0, 14, cap))
    k.sweep([(0.045, -0.139, 0.0205), (0.082, -0.144, 0.018), (0.114, -0.137, 0.0185)], (0.0048, 0.0016), "lib_steel", smooth=0.02)
    k.lathe([(0, 0), (0.009, 0.0016), (0.0098, 0.0028), (0, 0.0014)], (0.124, -0.133, 0.0165), "lib_steel", 14)


@piece("livre_recettes", "Livre de recettes sur lutrin", "kitchen", "worktop_decor", mount="surface", variants=BOIS, styles=["scandinave", "classique", "japandi", "mediterraneen"],
       tags=["cuisine", "livre", "recettes", "lutrin", "bois"])
def livre_recettes(k):
    b, encre, penche = "tint_oak", "#77706a", -23
    debut = len(k.parts)
    k.box((0.33, 0.011, 0.235), (0, 0.0056, 0), b, r=0.004, grain=0)
    k.box((0.35, 0.052, 0.012), (0, -0.02, 0), b, r=0.003, grain=0)
    k.box((0.35, 0.009, 0.013), (0, -0.0415, 0.0105), b, r=0.0025, grain=0)
    for s in (-1, 1):                                     # couverture, blocs de pages bombés près du pli
        k.box((0.208, 0.0024, 0.272), (s * 0.106, -0.0016, 0.0125), "lib_accent", r=0.0008, seg=1, color="#7a3b30")
        tranche = [(0, -0.003), (0, -0.009), (0.005, -0.0145), (0.017, -0.0195), (0.045, -0.0205), (0.196, -0.0125), (0.199, -0.0105), (0.2, -0.003)]
        k.prism([(s * x, y) for x, y in tranche], 0.262, (0, 0, 0.0175), "lib_paper", r=0.0008)
        k.tube([(s * 0.12, -0.0335, 0.012), (s * 0.12, -0.034, 0.045), (s * 0.12, -0.0305, 0.052)], 0.0022, "lib_brass", seg=6)
    k.sweep([(0.004, -0.0165, 0.279), (0.006, -0.0185, 0.15), (0.012, -0.022, 0.03), (0.02, -0.05, -0.004), (0.024, -0.052, -0.03)], (0.007, 0.0006), "lib_accent", up=(0, 1, 0), smooth=0.02, corner=0.0002, tip=0, n=1, color="#b8322a")
    gauche = len(k.parts)                                 # page de gauche : la photo du plat
    for w, h, x, z, c, e in ((0.146, 0.212, 0, 0.03, "#b98a5c", 0), (0.05, 0.075, -0.045, 0.158, "#6f8797", 1)):
        k.box((w, 0.0003, h), (x, -0.0003 * e, z), "lib_accent", r=0, color=c, rot=(0, 9 * e, 0))
    for r, x, z, c in ((0.056, 0.006, 0.128, "#f6f2e8"), (0.05, 0.006, 0.128, "#e8e0cf"), (0.041, 0.006, 0.128, "#b4452a")):
        k.cyl(r, r, 0.0004, (x, -0.0006 - (0.06 - r) * 0.03, z), "lib_accent", seg=26, bevel=0, rot=(90, 0, 0), color=c)
    for i in range(9):
        a, q = 2.4 * i, 0.011 * math.sqrt(i + 0.4)
        k.disc(0.0125, 0.007 if i % 3 else 0.0125, 0.0004, (0.006 + q * math.cos(a), -0.0019, 0.128 + q * math.sin(a)), "lib_accent", r=0, n=8, rot=(90, 40 * i, 0), color="#5f8040" if i % 3 else "#f3e3b8")
    k.box((0.0045, 0.0004, 0.105), (0.068, -0.0008, 0.07), "lib_accent", r=0, rot=(0, 4, 0), color="#d5d3cd")
    k.group(gauche, (-0.114, -0.0174, 0.0175), (0, 0, -3.03))
    droite = len(k.parts)                                 # page de droite : titre, ingrédients, étapes (des traits)
    k.box((0.088, 0.0004, 0.0075), (-0.024, 0, 0.232), "lib_accent", r=0, color="#a34a33")
    k.box((0.05, 0.0004, 0.0032), (-0.043, 0, 0.221), "lib_accent", r=0, color=encre)
    for i in range(7):
        k.cyl(0.0013, 0.0013, 0.0004, (-0.066, 0, 0.2015 - i * 0.0095), "lib_accent", seg=6, bevel=0, rot=(90, 0, 0), color="#a34a33")
        k.box((k.rng.uniform(0.026, 0.044), 0.0003, 0.0017), (-0.043 + k.rng.uniform(-0.002, 0.002), 0, 0.2005 - i * 0.0095), "lib_accent", r=0, color=encre)
    for bloc in range(3):
        for i in range(4):
            w = 0.136 if i < 3 else k.rng.uniform(0.05, 0.1)
            k.box((w, 0.0003, 0.0017), (-0.068 + w / 2, 0, 0.118 - bloc * 0.037 - i * 0.0072), "lib_accent", r=0, color=encre)
    k.cyl(0.021, 0.021, 0.0004, (0.043, 0, 0.176), "lib_accent", seg=20, bevel=0, rot=(90, 0, 0), color="#dfc07c")
    k.cyl(0.013, 0.013, 0.0004, (0.043, -0.0004, 0.176), "lib_accent", seg=16, bevel=0, rot=(90, 0, 0), color="#c8602f")
    k.group(droite, (0.114, -0.0174, 0.0175), (0, 0, 3.03))
    k.group(debut, (0, 0, 0.0185), (penche, 0, 0))
    for s in (-1, 1):                                     # patins et béquille
        k.box((0.016, 0.185, 0.014), (s * 0.1, 0.045, 0), b, r=0.003, grain=1)
    k.box((0.17, 0.01, 0.172), (0, 0.132, 0.0125), b, r=0.003, rot=(17.7, 0, 0), grain=0)


def tranche_pomme(k, chair, peau="#b4552b"):
    """Demi-lune de pomme : chair dorée, peau brunie sur le seul bord rond (couleur face par face)."""
    arc = [(0.0214 * math.cos(t), 0.0206 * math.sin(t)) for t in (math.pi * i / 7 for i in range(8))]
    o = k.prism(arc, 0.0038, (0, 0, 0), "lib_accent", r=0)
    ton = o.data.attributes["tone"].data
    for p in o.data.polygons:
        c = peau if abs(p.normal.z) < 0.5 and math.hypot(p.center.x, p.center.y) > 0.012 else chair
        for li in p.loop_indices:
            ton[li].color = (*linear(c), 1)


@piece("plat_a_tarte", "Tarte aux pommes dans son plat", "kitchen", "worktop_decor", mount="surface", variants=GRES, styles=["classique", "retro", "scandinave"],
       tags=["cuisine", "tarte", "pommes", "plat", "dessert", "gâteau", "goûter"])
def plat_a_tarte(k):
    n = 112

    def tour(r, z, onde):
        return [(r * (1 + onde * math.cos(28 * t)) * math.cos(t), r * (1 + onde * math.cos(28 * t)) * math.sin(t), z) for t in (math.tau * i / n for i in range(n))]
    k.loft([tour(0.122, 0, 0), tour(0.127, 0.002, 0.006), tour(0.143, 0.032, 0.018), tour(0.1505, 0.036, 0.016), tour(0.15, 0.0385, 0.016), tour(0.1405, 0.0355, 0.016), tour(0.126, 0.008, 0)], "tint_ceramic")
    k.rumple(k.lathe([(0.112, 0.012), (0.1385, 0.033), (0.1415, 0.0405), (0.139, 0.0455), (0.133, 0.044), (0.128, 0.034), (0, 0.032)], (0, 0, 0), "lib_accent", 48, color="#d9a55a"), 0.002, 0.012)      # croûte et compote
    for i in range(44):                                   # bord pincé
        a = math.tau * i / 44
        k.sphere(0.0062, (0.1375 * math.cos(a), 0.1375 * math.sin(a), 0.0385), "lib_accent", scale=(1.1, 0.85, 1), sub=1, color=k.rng.choice(("#cf9850", "#c0823e", "#d9a660")), rot=(0, 0, math.degrees(a)))
    for r, nb, penche in ((0.108, 30, 24), (0.073, 20, 26), (0.041, 11, 30), (0.013, 4, 36)):
        for i in range(nb):
            a, e = 360 * (i + 0.35 * k.rng.random()) / nb, len(k.parts)
            tranche_pomme(k, k.rng.choice(("#f3d08a", "#ecc06f", "#f6dca2", "#e6b05a")))
            k.group(e, (0, -0.0105, 0), (0, penche, 0))
            k.group(e, (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 0.037), (0, 0, a - 90))
    for i in range(3):
        feuille(k, (0.001 * i, 0.002, 0.047), 100 + 120 * i, 25, 0.024, 0.013, "lib_leaf", n=3, creux=0.12, tombe=0.8)


def laitue(k, base, cap, monte, long, large, bord, coeur="#e4ebb0", n=7, m=6):
    """Feuille de salade ondulée : côte pâle, bord coloré, frisée de plus en plus vers le bout."""
    a, an, rangs = math.radians(cap), math.radians(monte), []
    u, s, p, ph = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a)), list(base), k.rng.uniform(0, 6)
    for i in range(n + 1):
        t, rang = i / n, []
        w = large / 2 * (0.3 + 0.7 * math.sin(math.pi * min(1, 0.18 + 0.64 * t))) * (1 - max(0, t - 0.7) ** 2 * 5)      # bout arrondi
        for j in range(m + 1):
            q = 2 * j / m - 1
            fris = 0.1 * large * q * q * math.sin(2.3 * t * math.pi + 1.4 * j + ph) + 0.22 * large * q * q
            rang.append((p[0] + s[0] * q * w - u[0] * math.sin(an) * fris, p[1] + s[1] * q * w - u[1] * math.sin(an) * fris, p[2] + math.cos(an) * fris))
        rangs.append(rang)
        p = [p[0] + u[0] * math.cos(an) * long / n, p[1] + u[1] * math.cos(an) * long / n, p[2] + math.sin(an) * long / n]
        an -= 0.9 / n
    o = k.sheet(rangs, "lib_petal", soft=True)
    tons = {}
    for i, rang in enumerate(rangs):
        for j, q in enumerate(rang):
            tons[tuple(round(c, 4) for c in q)] = min(1.0, abs(2 * j / m - 1) * 0.75 + 0.45 * i / n)
    eclaircir(k.paint(o, lambda x, y, z: melange(coeur, bord, tons.get((round(x, 4), round(y, 4), round(z, 4)), 0.6))), 1.45)


@piece("bol_salade", "Saladier garni et couverts", "kitchen", "worktop_decor", mount="surface", variants=BOIS, styles=["scandinave", "mediterraneen", "japandi", "classique"],
       tags=["cuisine", "salade", "saladier", "tomates", "concombre", "couverts", "repas", "été"], budget=7000)
def bol_salade(k):
    b = "tint_oak"
    k.lathe([(0, 0), (0.055, 0), (0.06, 0.003), (0.095, 0.022), (0.128, 0.056), (0.143, 0.095), (0.1455, 0.108), (0.1425, 0.1105), (0.1385, 0.107), (0.133, 0.09), (0.118, 0.058), (0.088, 0.028), (0.05, 0.012), (0, 0.01)], (0, 0, 0), b, 48)
    k.lathe([(0, 0), (0.12, 0), (0.08, 0.012), (0, 0.018)], (0, 0, 0.066), "lib_petal", 18, color="#5f7a35")      # lit de feuilles, pour ne pas voir le fond
    for nb, r, z, monte in ((12, 0.054, 0.073, 24), (8, 0.018, 0.082, 40)):       # une couronne contre le bois, une touffe au milieu
        for i in range(nb):
            a = 360 * i / nb + k.rng.uniform(-9, 9)
            laitue(k, (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z), a, monte + k.rng.uniform(-6, 10), k.rng.uniform(0.068, 0.084), k.rng.uniform(0.06, 0.08),
                   k.rng.choice(("#77a83e", "#8bb54a", "#649736", "#8bb54a", "#7a3a3e")))
    for i, (x, y) in enumerate(((0.05, -0.045), (-0.058, -0.03), (-0.01, 0.062), (0.072, 0.028), (-0.02, -0.075), (0.012, 0.004))):       # tomates cerises
        k.sphere(0.0145, (x, y, 0.098 + 0.012 * (i == 5)), "lib_plastic", sub=2, color="#c4321f" if i % 3 else "#e0832a")
    for x, y, cap, t in ((0.018, -0.04, 20, 28), (-0.045, 0.028, 120, 34), (0.045, 0.058, 60, 24), (-0.075, 0.005, 200, 40), (0.03, 0.03, 300, 18)):       # rondelles de concombre
        e = len(k.parts)
        k.cyl(0.0185, 0.0185, 0.0034, (0, 0, 0), "lib_plastic", seg=18, bevel=0.0006, color="#3f6b2c")
        k.cyl(0.0168, 0.0168, 0.0038, (0, 0, -0.0002), "lib_plastic", seg=16, bevel=0, color="#dbe6b0")
        k.group(e, (x, y, 0.112), (t, 0, cap))
    for x, y, cap in ((-0.02, -0.018, 15), (0.06, -0.008, 50), (-0.052, 0.062, 80), (0.0, 0.05, 30), (-0.035, -0.055, 65)):       # feta
        k.box((0.0145, 0.013, 0.012), (x, y, 0.1165), "lib_petal", r=0.002, seg=1, rot=(12, -9, cap), color="#fbf9f2")
    for cap, incl, dents in ((38, 60, True), (72, 56, False)):       # cuillère et fourchette de bois, plantées dans la salade
        e = len(k.parts)
        galet(k, 0.0245, 0.0065, 0.072, (0, 0, 0), b, n=14, m=7)
        for s in (-1, 1) if dents else ():
            k.box((0.0036, 0.0165, 0.034), (s * 0.0068, 0, -0.004), "lib_plastic", r=0, color="#5c6f36")
        k.tube([(0, 0, 0.062), (0, 0.002, 0.11), (0, 0.003, 0.17), (0, 0, 0.205)], [0.0062, 0.0052, 0.0058, 0.0072], b, seg=9)
        k.group(e, (0, 0, 0), (0, incl, 0))
        k.group(e, (0.018 * math.cos(math.radians(cap)), 0.018 * math.sin(math.radians(cap)), 0.092), (0, 0, cap))
