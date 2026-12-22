"""Objets de plan de travail : bouilloire, cafetière, pain, fruits, ustensiles, vaisselle, micro-ondes, aromates."""
import math

from mathutils import Vector

from kit import at_z, linear, oval, piece, rounded_rect, smooth_path
from pieces.cuisine import STYLES, assiette, bol, decale, tasse, verre

APPAREILS = [("creme", "Crème", "#ece4d2"), ("noir", "Noir mat", "#2b2c2e"), ("sauge", "Vert sauge", "#9dab92")]
TERRE = [("blanc", "Blanc", "#f3f1ea"), ("sauge", "Vert sauge", "#a5b09a"), ("terracotta", "Terracotta", "#bd7b5c"), ("bleu", "Bleu gris", "#8496a6")]


def melange(a, b, t):
    """Couleur linéaire entre deux teintes (#hex), t de 0 à 1."""
    t, p, q = max(0.0, min(1.0, t)), linear(a), linear(b)
    return tuple(p[i] + (q[i] - p[i]) * t for i in range(3))


def feuille(k, base, cap, monte, long, large, mat="lib_leaf", creux=0.16, tombe=0.9, color=None, n=6):
    """Feuille ovale et bombée. cap = direction (degrés), monte = angle de départ, tombe = courbure vers le sol (radians)."""
    a, angle = math.radians(cap), math.radians(monte)
    u, s, p = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)), Vector(base)
    rows = []
    for i in range(n + 1):
        w = large / 2 * max(0.03, math.sin(math.pi * (i / n) ** 0.72)) ** 0.75
        d, haut = u * math.cos(angle) + Vector((0, 0, math.sin(angle))), Vector((0, 0, math.cos(angle))) - u * math.sin(angle)
        rows.append([p + s * w - haut * w * creux, p + haut * w * creux * 0.4, p - s * w - haut * w * creux])
        p, angle = p + d * long / n, angle - tombe / n
    return k.sheet(rows, mat, color=color, soft=True)


def galet(k, rx, ry, h, at, mat, color=None, n=14, m=8):
    """Tête de cuillère : ovale aplati, plus large vers le haut."""
    tours = [math.pi * i / m for i in range(1, m)]
    tranches = [at_z(oval(2 * rx, 2 * ry, n), h * (1 - math.cos(a)) / 2, k=math.sin(a) * (0.9 - 0.16 * math.cos(a))) for a in tours]
    return k.loft([[(0, 0, 0)], *tranches, [(0, 0, h)]], mat, at, soft=True, grain=2, color=color)


@piece("bouilloire", "Bouilloire à bec fin", "kitchen", "worktop_decor", mount="surface", variants=APPAREILS, styles=STYLES,
       tags=["cuisine", "bouilloire", "thé", "électroménager"])
def bouilloire(k):
    k.cyl(0.083, 0.079, 0.018, (0, 0, 0), "lib_plastic_dark", seg=32, bevel=0.003)
    k.cyl(0.075, 0.075, 0.007, (0, 0, 0.0172), "lib_steel", seg=32)
    k.lathe([(0, 0), (0.074, 0), (0.078, 0.004), (0.0785, 0.02), (0.074, 0.085), (0.064, 0.128), (0.054, 0.146), (0.046, 0.152), (0, 0.152)], (0, 0, 0.0235), "tint_lacquer", 36)
    k.lathe([(0, 0), (0.0445, 0), (0.0445, 0.005), (0.036, 0.011), (0.014, 0.015), (0, 0.0155)], (0, 0, 0.1752), "tint_lacquer", 28)
    k.lathe([(0, 0), (0.006, 0), (0.006, 0.006), (0.013, 0.011), (0.012, 0.018), (0, 0.020)], (0, 0, 0.1895), "lib_plastic_dark", 16)
    k.taper([(-0.062, 0, 0.055), (-0.1, 0, 0.07), (-0.118, 0, 0.11), (-0.124, 0, 0.155), (-0.142, 0, 0.187), (-0.168, 0, 0.192)], 0.0145, 0.0062, "tint_lacquer", seg=12)
    k.tube([(0.045, 0, 0.172), (0.075, 0, 0.198), (0.11, 0, 0.192), (0.128, 0, 0.158), (0.13, 0, 0.11), (0.12, 0, 0.068)], 0.0085, "lib_plastic_dark", smooth=0.012, seg=10)


@piece("cafetiere", "Cafetière filtre", "kitchen", "worktop_decor", mount="surface", variants=[APPAREILS[1], APPAREILS[0], APPAREILS[2]], styles=STYLES,
       tags=["cuisine", "café", "cafetière", "machine à café", "électroménager"])
def cafetiere(k):
    y, z = -0.032, 0.036
    k.plate(0.19, 0.24, 0.032, (0, 0, 0), "tint_lacquer", corner=0.028, r=0.005)
    k.cyl(0.058, 0.058, 0.004, (0, y, 0.0315), "lib_steel", seg=32)
    k.plate(0.19, 0.088, 0.24, (0, 0.076, 0.03), "tint_lacquer", corner=0.022, r=0.003)
    k.plate(0.19, 0.24, 0.068, (0, 0, 0.262), "tint_lacquer", corner=0.028, r=0.008)
    k.plate(0.168, 0.218, 0.004, (0, 0, 0.3292), "lib_plastic_dark", corner=0.02, r=0.0015)
    k.plate(0.1915, 0.2415, 0.006, (0, 0, 0.268), "lib_steel", corner=0.0285, r=0.001)
    k.cyl(0.042, 0.062, 0.052, (0, y, 0.211), "lib_plastic_dark", seg=30)
    # sous le niveau du café, la paroi est peinte café (brillante) : deux verres superposés paraîtraient laiteux
    k.lathe([(0.0632, 0.052), (0.0614, 0.067), (0.048, 0.1), (0.045, 0.118), (0.049, 0.13), (0.0465, 0.13), (0.0425, 0.118), (0.0455, 0.1), (0.0585, 0.067), (0.0605, 0.052), (0.0632, 0.052)],
            (0, y, z), "lib_glass", 28)
    k.lathe([(0, 0), (0.048, 0), (0.056, 0.006), (0.064, 0.035), (0.0632, 0.0525), (0.0595, 0.054), (0, 0.054)], (0, y, z), "lib_ceramic", 28, color="#2f180c")
    k.lathe([(0.0465, 0), (0.0505, 0.001), (0.0488, 0.016), (0.0458, 0.018), (0.0465, 0)], (0, y, z + 0.1), "lib_plastic_dark", 28)
    k.lathe([(0, 0), (0.046, 0), (0.0465, 0.005), (0.04, 0.012), (0, 0.014)], (0, y, z + 0.129), "lib_plastic_dark", 28)
    d = (-0.42, -0.907)
    k.tube([(d[0] * r, y + d[1] * r, z + h) for r, h in ((0.047, 0.108), (0.078, 0.118), (0.1, 0.103), (0.103, 0.065), (0.09, 0.036), (0.062, 0.03))], 0.0075, "lib_plastic_dark", smooth=0.012, seg=10)
    k.cyl(0.0095, 0.0095, 0.0035, (0.058, -0.1195, 0.016), "lib_steel", seg=20, rot=(90, 0, 0))
    k.box((0.012, 0.001, 0.0025), (-0.058, -0.1201, 0.015), "lib_accent", r=0, color="#d8542e")


@piece("grille_pain", "Grille-pain 2 fentes", "kitchen", "worktop_decor", mount="surface", variants=APPAREILS, styles=STYLES,
       tags=["cuisine", "grille-pain", "toasts", "petit déjeuner", "électroménager"])
def grille_pain(k):
    def tranche(w, d, z, c):
        return at_z(rounded_rect(w, d, c, 6), z)
    k.plate(0.262, 0.142, 0.014, (0, 0, 0), "lib_plastic_dark", corner=0.034, r=0.002)
    k.loft([tranche(0.272, 0.152, 0.0135, 0.036), tranche(0.283, 0.163, 0.021, 0.04), tranche(0.286, 0.166, 0.06, 0.041), tranche(0.284, 0.164, 0.142, 0.04),
            tranche(0.277, 0.157, 0.164, 0.038), tranche(0.262, 0.142, 0.178, 0.035), tranche(0.236, 0.116, 0.1835, 0.03)], "tint_lacquer", soft=True)
    k.box((0.176, 0.094, 0.001), (0, 0, 0.1833), "lib_plastic_dark", r=0)
    k.holes(rounded_rect(0.222, 0.108, 0.02, 4), [decale(rounded_rect(0.166, 0.03, 0.004, 2), 0, y) for y in (-0.026, 0.026)], 0.0028, (0, 0, 0.183), "lib_steel", r=0.0008)
    mie = [(p.x, p.y) for p in smooth_path([(-0.05, 0, 0), (0, 0, 0), (0.05, 0, 0), (0.052, 0.055, 0), (0.059, 0.078, 0), (0.05, 0.1, 0), (0, 0.106, 0), (-0.05, 0.1, 0), (-0.059, 0.078, 0), (-0.052, 0.055, 0)], 0.011, True)]
    for y, z, dx in ((-0.026, 0.114, 0.006), (0.026, 0.119, -0.004)):
        k.prism(mie, 0.013, (dx, y + 0.0065, z), "lib_accent", r=0.0025, rot=(90, 0, 0), color="#a9672f")
        k.prism([(a * 0.9, 0.005 + b * 0.9) for a, b in mie], 0.0142, (dx, y + 0.0071, z), "lib_accent", r=0.0006, rot=(90, 0, 0), color="#dda965")
    k.box((0.002, 0.009, 0.082), (-0.1424, 0, 0.066), "lib_plastic_dark", r=0)
    k.box((0.02, 0.034, 0.011), (-0.15, 0, 0.128), "lib_plastic_dark", r=0.003)
    k.lathe([(0, 0), (0.0155, 0), (0.015, 0.012), (0.0135, 0.014), (0, 0.014)], (-0.1428, 0, 0.042), "lib_steel", 22, rot=(0, -90, 0))


def miche(k, at, cap=0.0):
    """Pain de campagne entamé : tranche nette à gauche, trois grignes."""
    lon, larg, haut, n, m = 0.125, 0.06, 0.088, 42, 24
    phi = math.radians(38)

    def grigne(x, y):
        return min(abs((x - c) * math.cos(phi) + y * math.sin(phi)) for c in (-0.02, 0.028, 0.076))

    def section(t, q=1.0):
        w, h = larg * (1 - abs(t) ** 2.6) ** 0.5 * q, haut * (1 - abs(t) ** 2.4) ** 0.45 * q
        z0 = h * 0.3
        out = []
        for j in range(m):
            c, s = math.cos(math.tau * j / m), math.sin(math.tau * j / m)
            out.append((w * math.copysign(abs(c) ** 0.85, c), z0 + (h - z0) * s if s > 0 else z0 * (1 - abs(s) ** 0.6)))
        return out

    rings = []
    for i in range(n + 1):
        t = -0.5 + 1.497 * i / n
        ring = []
        for y, z in section(t):
            x, d = t * lon, grigne(t * lon, y)
            k_haut = max(0.0, min(1.0, (z / haut - 0.55) * 4))
            ring.append((x, y, z + k_haut * (0.0035 * math.exp(-((d - 0.0085) / 0.004) ** 2) - 0.0075 * math.exp(-(d / 0.005) ** 2))))
        rings.append(ring)
    debut = len(k.parts)
    pain = k.loft(rings, "lib_accent", soft=True)

    def croute(x, y, z):
        d = grigne(x, y)
        base = melange("#c98f50", "#8a4a20", (z / haut - 0.25) * 1.3)
        clair = math.exp(-(d / 0.0055) ** 2) if z > haut * 0.55 else 0
        farine = 0.35 * max(0.0, math.sin(x * 190 + 1.7 * math.sin(y * 160)) * math.sin(y * 210 + x * 70))
        clair_lin, blanc = linear("#ecd2a0"), linear("#efe3cd")
        return tuple(b * (1 - clair) * (1 - farine) + clair_lin[i] * clair + blanc[i] * farine * (1 - clair) for i, b in enumerate(base))
    k.paint(pain, croute)
    k.rumple(pain, 0.002, 0.03)
    coupe = [(y, z + 0.003) for y, z in section(-0.5, 0.93)]
    k.prism(coupe, 0.002, (-0.5 * lon + 0.0007, 0, 0), "lib_accent", r=0.0004, rot=(90, 0, -90), color="#efdcb4")
    k.group(debut, at, (0, 0, cap))
    return [(y, z) for y, z in section(-0.5)], coupe


@piece("planche_pain", "Planche à pain et miche", "kitchen", "worktop_decor", mount="surface", styles=STYLES,
       tags=["cuisine", "pain", "planche", "couteau", "petit déjeuner"], budget=7000)
def planche_pain(k):
    k.holes(rounded_rect(0.43, 0.26, 0.035, 6), [decale(oval(0.03, 0.03, 20), 0.185, 0.0)], 0.02, (0, 0, 0), "lib_walnut", r=0.003)
    croute, mie = miche(k, (0.035, 0.035, 0.0195), 14)
    for x, y, z, rot in ((-0.125, 0.015, 0.0202, (0, 0, 24)), (-0.148, -0.012, 0.031, (0, -7, 58))):
        k.prism([(a, b - 0.04) for a, b in croute], 0.0115, (x, y, z), "lib_accent", r=0.002, rot=rot, color="#a8672f")
        k.prism([(a, b - 0.04) for a, b in mie], 0.0125, (x, y, z - 0.0002), "lib_accent", r=0.0005, rot=rot, color="#efdcb4")
    debut = len(k.parts)
    k.prism([(-0.1, -0.012), (0.075, -0.014), (0.098, -0.006), (0.105, 0.005), (0.09, 0.0125), (-0.1, 0.0125)], 0.0016, (0, 0, 0.006), "lib_steel", r=0.0005)
    k.plate(0.115, 0.023, 0.014, (-0.15, 0, 0), "lib_plastic_dark", corner=0.009, r=0.0035)
    for x in (-0.185, -0.152, -0.118):
        k.cyl(0.0032, 0.0032, 0.0008, (x, 0, 0.0136), "lib_steel", seg=10, bevel=0)
    k.group(debut, (0.07, -0.088, 0.0202), (0, 0, 6))
    for i in range(9):
        k.sphere(k.rng.uniform(0.0012, 0.0024), (k.rng.uniform(-0.12, -0.02), k.rng.uniform(-0.07, -0.02), 0.0195), "lib_accent", sub=1, color="#e4c48c")


def pomme(k, at, rouge, rot=(0, 0, 0)):
    o = k.lathe([(0, 0.006), (0.012, 0.0015), (0.021, 0), (0.0325, 0.011), (0.0385, 0.031), (0.0375, 0.047), (0.030, 0.061), (0.0185, 0.0665), (0.007, 0.0625), (0, 0.057)], at, "lib_plastic", 20, rot=rot)
    fond = "#c9c25a"
    k.paint(o, lambda x, y, z: melange(fond, rouge, 0.62 + 0.38 * math.sin(math.atan2(y, x) + 0.6) - max(0, (z - 0.055) * 45) - max(0, (0.008 - z) * 60)))
    debut = len(k.parts)
    k.taper([(0, 0, 0.056), (0.001, 0, 0.067), (0.005, 0, 0.077)], 0.0011, 0.0017, "lib_bark", seg=6)
    k.group(debut, at, rot)


def banane(k, at, cap, bascule=0, courbe=0.098):
    arc = [math.radians(200 + 128 * i / 12) for i in range(13)]
    rayons = [0.0042, 0.0052, 0.0095, 0.0145, 0.0165, 0.0172, 0.0174, 0.0172, 0.0166, 0.0152, 0.0115, 0.0065, 0.0042]
    debut = len(k.parts)
    o = k.tube([(courbe * math.cos(a), 0, courbe * math.sin(a) + courbe) for a in arc], rayons, "lib_plastic", seg=7)

    def teinte(x, y, z):
        t = (math.degrees(math.atan2(z - courbe, x)) % 360 - 200) / 128
        if t > 0.955:
            return melange("#3a2a1c", "#3a2a1c", 0)
        return melange("#e7c24b", "#a9a645", max(0, 0.17 - t) * 6) if t < 0.5 else melange("#e7c24b", "#d9ab3c", (t - 0.5) * 1.6)
    k.paint(o, teinte)
    k.group(debut, at, (bascule, 0, cap))


@piece("corbeille_fruits", "Coupe de fruits", "kitchen", "worktop_decor", mount="surface", styles=STYLES,
       tags=["cuisine", "fruits", "pommes", "oranges", "bananes", "coupe"])
def corbeille_fruits(k):
    k.lathe([(0, 0), (0.062, 0), (0.067, 0.004), (0.108, 0.026), (0.138, 0.052), (0.151, 0.075), (0.1475, 0.0775), (0.133, 0.057), (0.103, 0.032), (0.062, 0.012), (0, 0.009)], (0, 0, 0), "lib_walnut", 44)
    # cinq fruits en couronne (rayon 7 cm : ils touchent la paroi sans la traverser), une pomme et les bananes par-dessus
    for x, y, z in ((0.068, -0.016, 0.022), (-0.046, 0.053, 0.022)):
        k.sphere(0.0385, (x, y, z), "lib_plastic", scale=(1, 1, 0.94), sub=3, color="#e58a2c")
        k.cyl(0.0035, 0.003, 0.002, (x + 0.002, y, z + 0.0716), "lib_bark", seg=7, bevel=0)
    pomme(k, (0.006, -0.071, 0.028), "#a02a24", (6, 4, 20))
    pomme(k, (-0.066, -0.03, 0.028), "#ac3528", (4, -8, 130))
    pomme(k, (0.037, 0.061, 0.028), "#8fa548", (-6, 6, 60))
    pomme(k, (-0.004, -0.02, 0.077), "#a02a24", (-7, 9, 200))
    for i, (dy, b) in enumerate(((0.014, 14), (0.044, 4), (0.073, -8))):
        banane(k, (0.014, dy, 0.079 + 0.004 * i), 6 + 5 * i, b)
    k.tube([(-0.081, 0.013, 0.139), (-0.089, 0.036, 0.145), (-0.087, 0.063, 0.146)], 0.0048, "lib_bark", seg=7, color="#c9b27a")


@piece("pot_ustensiles", "Pot à ustensiles", "kitchen", "worktop_decor", mount="surface", variants=TERRE, styles=STYLES,
       tags=["cuisine", "ustensiles", "cuillère", "fouet", "spatule", "pot"])
def pot_ustensiles(k):
    k.lathe([(0, 0), (0.053, 0), (0.057, 0.004), (0.0595, 0.03), (0.0595, 0.142), (0.061, 0.146), (0.059, 0.15), (0.0545, 0.147), (0.054, 0.012), (0, 0.009)], (0, 0, 0), "tint_ceramic", 36)

    def manche(h, r=0.0052, mat="lib_pine"):
        k.tube([(0, 0, 0), (0, 0, h * 0.5), (0, 0, h)], [r * 0.85, r, r * 0.9], mat, seg=9)

    def pose(debut, x, y, rx, ry, rz):
        k.group(debut, (0, 0, 0), (0, 0, rz))
        k.group(debut, (x, y, 0.012), (rx, ry, 0))
    d = len(k.parts)
    manche(0.25)
    galet(k, 0.024, 0.0085, 0.075, (0, 0, 0.235), "lib_pine")
    pose(d, -0.012, 0.008, -2, -14, 25)
    d = len(k.parts)
    manche(0.23)
    fentes = [decale(rounded_rect(0.006, 0.05, 0.0029, 3), x, 0.048) for x in (-0.013, 0, 0.013)]
    k.holes(decale(rounded_rect(0.056, 0.092, 0.013, 4), 0, 0.044), fentes, 0.0055, (0, 0.0028, 0.222), "lib_pine", r=0.0016, rot=(90, 0, 0))
    pose(d, 0.006, 0.012, -7, 10, -18)
    d = len(k.parts)
    k.cyl(0.0085, 0.0075, 0.15, (0, 0, 0), "lib_steel", seg=14, bevel=0.003)
    for i in range(5):
        a = math.pi * i / 5
        boucle = [(-0.004, 0.148), (-0.017, 0.172), (-0.0295, 0.212), (-0.027, 0.24), (-0.0145, 0.257), (0, 0.262)]
        boucle += [(-x, z) for x, z in boucle[-2::-1]]
        k.tube([(x * math.cos(a), x * math.sin(a), z) for x, z in boucle], 0.0009, "lib_steel", seg=5)
    pose(d, -0.012, -0.012, 9, -5, 0)
    d = len(k.parts)
    k.box((0.013, 0.0022, 0.25), (0, 0, 0), "lib_steel", r=0.0006, seg=1)
    k.lathe([(0, 0.0012), (0.02, 0.005), (0.032, 0.016), (0.036, 0.03), (0.0375, 0.03), (0.0335, 0.0155), (0.021, 0.0035), (0, 0)], (0, -0.034, 0.243), "lib_steel", 22)
    pose(d, 0.01, -0.01, 8, 9, 35)
    d = len(k.parts)
    manche(0.21)
    k.prism([(-0.02, 0), (0.02, 0), (0.0245, 0.012), (0.0245, 0.066), (0.016, 0.079), (-0.0225, 0.083), (-0.0245, 0.07), (-0.0245, 0.012)], 0.009, (0, 0.0045, 0.196), "lib_accent", r=0.003, rot=(90, 0, 0), color="#b9694c")
    pose(d, 0.004, 0.002, 0, 16, 60)


@piece("egouttoir_vaisselle", "Égouttoir à vaisselle garni", "kitchen", "worktop_decor", mount="surface", styles=STYLES,
       tags=["cuisine", "égouttoir", "vaisselle", "assiettes", "tasses", "évier"], budget=7000)
def egouttoir_vaisselle(k):
    fil = "lib_metal_black"
    k.plate(0.43, 0.31, 0.004, (0, 0, 0.004), "lib_plastic", corner=0.02, r=0.0015, n=4)
    k.loft([at_z(rounded_rect(0.43 - 2 * i, 0.31 - 2 * i, 0.02, 4), z) for i, z in ((0.0, 0.006), (-0.004, 0.019), (-0.001, 0.0195), (0.004, 0.0075))], "lib_plastic", caps=(False, False))
    for z, w, d in ((0.034, 0.385, 0.265), (0.115, 0.4, 0.28)):
        k.tube([(x, y, z) for x, y in rounded_rect(w, d, 0.03, 4)], 0.0028, fil, seg=6, closed=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.tube([(sx * 0.165, sy * 0.14, 0.115), (sx * 0.165, sy * 0.1325, 0.034), (sx * 0.165, sy * 0.128, 0.009)], 0.0028, fil, seg=6)
    for i in range(12):
        x = -0.172 + i * 0.0313
        k.tube([(x, -0.1385, 0.115), (x, -0.131, 0.034), (x, 0.131, 0.034), (x, 0.1385, 0.115)], 0.0018, fil, seg=5)
    for i in range(7):
        for y in (-0.045, 0.06):
            k.tube([(-0.166 + i * 0.0313, y, 0.034), (-0.166 + i * 0.0313, y, 0.1)], 0.0018, fil, seg=5)
    for i, c in enumerate((None, "#dfd6c4", None, None)):
        assiette(k, 0.122 if i % 3 else 0.105, (-0.158 + i * 0.0313, 0.008, 0.156 if i % 3 else 0.139), "lib_ceramic", color=c, seg=28, rot=(0, 82, 0))
    for x, y, c, cap in ((0.06, -0.07, "#a9b29b", 200), (0.062, 0.055, None, 150)):
        d = len(k.parts)
        tasse(k, (0, 0, 0), "lib_ceramic", color=c, seg=22)
        k.group(d, (x, y, 0.1235), (180, 0, cap))
    d = len(k.parts)
    verre(k, (0, 0, 0))
    k.group(d, (0.144, -0.085, 0.151), (180, 0, 0))
    k.lathe([(0, 0), (0.033, 0), (0.035, 0.004), (0.035, 0.1), (0.033, 0.1), (0.033, 0.006), (0, 0.004)], (0.146, 0.062, 0.037), "lib_steel", 22)
    for x, y, rx, ry, tete in ((0.138, 0.055, 6, -7, 1), (0.153, 0.052, 9, 6, 1), (0.142, 0.072, -7, -4, 0), (0.158, 0.07, -5, 9, 0)):
        d = len(k.parts)
        k.box((0.008, 0.0018, 0.165), (0, 0, 0), "lib_steel", r=0.0006, seg=1)
        k.sphere(0.02, (0, 0, 0.155), "lib_steel", scale=(0.95, 0.16, 1.45) if tete else (0.42, 0.13, 0.9), sub=2)
        k.group(d, (x, y, 0.044), (rx, ry, 25))


@piece("pile_assiettes", "Pile d'assiettes et bols", "kitchen", "worktop_decor", mount="surface", variants=TERRE, styles=STYLES,
       tags=["cuisine", "vaisselle", "assiettes", "bols"])
def pile_assiettes(k):
    z = 0.0
    for r, n in ((0.135, 6), (0.103, 4)):
        for i in range(n):
            at, mat = (k.rng.uniform(-0.0015, 0.0015), k.rng.uniform(-0.0015, 0.0015), z), "tint_ceramic" if r > 0.12 else "lib_stoneware"
            if i in (0, n - 1):
                assiette(k, r, at, mat)
            else:                                           # au milieu de la pile, seule l'aile se voit
                k.lathe([(r * 0.6, 0.002), (r * 0.985, 0.0165), (r, 0.0187), (r * 0.985, 0.0208), (r * 0.6, 0.0055), (r * 0.6, 0.002)], at, mat, 36)
            z += 0.0068
        z += 0.001
    for i in range(2):
        bol(k, 0.07, (0.004, 0.0, z + i * 0.0205), "tint_ceramic", seg=30)


@piece("micro_ondes", "Micro-ondes", "kitchen", "worktop_decor", mount="surface", styles=STYLES,
       variants=[("noir", "Noir", "#2c2e31"), ("blanc", "Blanc", "#f1f2f0"), ("inox", "Gris inox", "#b4b8ba")], tags=["cuisine", "micro-ondes", "électroménager", "four"])
def micro_ondes(k):
    l, h, p, z = 0.46, 0.262, 0.34, 0.012
    k.box((l, p, h), (0, 0.012, z), "tint_appliance", r=0.005)
    av = 0.012 - p / 2
    k.front(0.332, h - 0.012, (-0.058, av - 0.016, z + 0.006), "lib_screen", t=0.015, r=0.003)
    k.box((0.258, 0.001, 0.165), (-0.07, av - 0.0164, z + 0.048), "lib_plastic_dark", r=0)
    for i in range(1, 14):                                  # trame de la grille derrière la vitre
        k.box((0.25, 0.0004, 0.0012), (-0.07, av - 0.0172, z + 0.048 + i * 0.0118), "lib_screen", r=0)
    k.front(0.112, h - 0.012, (0.168, av - 0.016, z + 0.006), "tint_appliance", t=0.015, r=0.003)
    k.handle((0.09, av - 0.016, z + h / 2), "lib_steel", 0.19, vertical=True, r=0.0065, stand=0.026)
    k.box((0.084, 0.0016, 0.034), (0.17, av - 0.0164, z + 0.205), "lib_screen", r=0.0005, seg=1)
    k.digits("12:30", (0.17, av - 0.0175, z + 0.2135), 0.0165, "lib_steel")
    for i in range(6):
        k.box((0.024, 0.0022, 0.0125), (0.141 + (i % 3) * 0.029, av - 0.0166, z + 0.172 - (i // 3) * 0.019), "lib_plastic_dark", r=0.0008, seg=1)
    for zb, r in ((0.09, 0.0225), (0.035, 0.0145)):
        k.lathe([(0, 0), (r, 0), (r * 0.96, 0.013), (r * 0.85, 0.016), (0, 0.016)], (0.17, av - 0.016, z + zb), "lib_steel", 26, rot=(90, 0, 0))
    k.box((0.0016, 0.0012, 0.013), (0.17, av - 0.0324, z + 0.096), "lib_plastic_dark", r=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl(0.013, 0.014, 0.0125, (sx * 0.19, 0.012 + sy * 0.13, 0), "lib_plastic_dark", seg=12)
    for i in range(9):
        k.box((0.0014, 0.05, 0.004), (-l / 2 - 0.0002, 0.1, z + 0.075 + i * 0.013), "lib_plastic_dark", r=0)
    k.surface(z + h)


@piece("plante_aromatique", "Basilic en pot", "kitchen", "worktop_decor", mount="surface", styles=STYLES,
       tags=["cuisine", "basilic", "aromates", "plante", "pot"])
def plante_aromatique(k):
    k.lathe([(0, 0), (0.05, 0), (0.0665, 0.002), (0.0705, 0.014), (0.068, 0.015), (0.064, 0.006), (0, 0.005)], (0, 0, 0), "lib_terracotta", 32)
    k.lathe([(0, 0), (0.042, 0), (0.044, 0.002), (0.055, 0.078), (0.0605, 0.079), (0.062, 0.1), (0.0595, 0.102), (0.0565, 0.1), (0.053, 0.086), (0, 0.086)], (0, 0, 0.005), "lib_terracotta", 32)
    k.rumple(k.cyl(0.053, 0.053, 0.008, (0, 0, 0.086), "lib_soil", seg=20), 0.003, 0.02)
    for i in range(13):
        a, r = i * 2.4, 0.036 * math.sqrt((i + 0.4) / 13)
        h, ecart = k.rng.uniform(0.11, 0.165) * (1.15 - r * 9), 0.2 + r * 9
        pied = Vector((r * math.cos(a), r * math.sin(a), 0.09))
        cime = pied + Vector((math.cos(a) * h * ecart, math.sin(a) * h * ecart, h))
        k.taper([pied, (pied + cime) / 2 + Vector((0, 0, h * 0.09)), cime], 0.0021, 0.0012, "lib_leaf", step=0.03, seg=5)
        noeuds = 4 if h > 0.11 else 3
        for j in range(noeuds):
            t = 0.35 + 0.65 * j / (noeuds - 1)
            p, long = pied.lerp(cime, t) + Vector((0, 0, h * 0.09 * (1 - abs(2 * t - 1)))), 0.056 - 0.024 * t
            for cote in (0, 180, 90, 270) if j == noeuds - 1 else (0, 180):
                teinte, petit = k.rng.choice((None, "#e4f0c8", "#cfe0bd", "#f4ffd8")), 0.75 if cote in (90, 270) else 1
                feuille(k, p, math.degrees(a) + j * 90 + cote + k.rng.uniform(-18, 18), 40 - 8 * t + 20 * (petit < 1) + k.rng.uniform(-8, 8),
                        long * petit * k.rng.uniform(0.95, 1.15), long * petit * 0.72, color=teinte, tombe=1.1, n=5)
