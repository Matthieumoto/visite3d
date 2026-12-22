"""Salle d'eau et WC : sanitaires, douches, baignoire, miroirs, linge et accessoires.

Sanitaires : une seule peau tendue du sol au fond de la cuvette (k.loft), donc sans raccord visible.
Le dos (+Y) est toujours plan : la pièce se pose contre le mur.
"""
import math

import bmesh

from kit import at_z, bm_box, oval, piece, rounded_rect, uv_box

STYLES = ["scandinave", "industriel", "classique"]
FACADES = [("blanc", "Blanc", "#f2f1ec"), ("sauge", "Vert sauge", "#a2ad94"), ("bleu", "Bleu nuit", "#46566a"), ("noir", "Noir mat", "#2e3032")]
LINGE = [("blanc", "Blanc", "#f4f1ea"), ("sable", "Sable", "#d5c4aa"), ("sauge", "Vert sauge", "#a4af97"), ("terracotta", "Terracotta", "#bf8568")]
CERAMIQUE = [("blanc", "Blanc", "#f3f1ea"), ("gres", "Grès beige", "#cdbfa9"), ("sauge", "Vert sauge", "#a5b09a"), ("noir", "Noir mat", "#303234")]


# --------------------------------------------------------------------------- éléments communs

def tranche(z, w, av, ar, c=0.0, p=2.6, pf=2.1, n=44):
    """Section horizontale d'un sanitaire : largeur w, de y = av (avant) à y = ar (mur), la plus large en y = c.
    p et pf = exposants de l'arrière et de l'avant (2 = ellipse, 6 = presque droit)."""
    return at_z(oval(w, 2 * (ar - c), n, p, c - av, pf), z, 0, c)


def abattant(k, z, w, av, ar, mat="tint_lacquer"):
    """Lunette et couvercle fermés, charnières chromées derrière."""
    c = av + w * 0.58

    def couche(zz, e):
        return tranche(zz, w - 2 * e, av + e, ar - e, c, 3.6, 2.05)
    k.loft([couche(z, 0.005), couche(z + 0.003, 0.001), couche(z + 0.014, 0.001), couche(z + 0.017, 0.005)], mat, soft=True)
    k.loft([couche(z + 0.0195, 0.004), couche(z + 0.0225, -0.001), couche(z + 0.033, -0.001), couche(z + 0.0385, 0.003), couche(z + 0.0425, 0.017),
            couche(z + 0.0455, 0.05), couche(z + 0.047, 0.1)], mat, soft=True)
    for s in (-1, 1):
        k.cyl(0.0125, 0.0125, 0.03, (s * 0.078, ar + 0.014, z - 0.001), "lib_chrome", seg=18, bevel=0.003)


def double_chasse(k, at, r=0.031, rot=(0, 0, 0), mat="lib_chrome"):
    """Bouton rond en deux parties (petite et grande chasse)."""
    debut = len(k.parts)
    k.cyl(r + 0.005, r + 0.004, 0.0035, (0, 0, 0), mat, seg=32, bevel=0.001)
    for s, a0, a1 in ((1, -52, 52), (-1, 66, 294)):
        arc = [(r * math.cos(math.radians(a0 + (a1 - a0) * i / 14)), r * math.sin(math.radians(a0 + (a1 - a0) * i / 14))) for i in range(15)]
        k.prism(arc, 0.004, (0, 0, 0.0025), mat, r=0.0012)
    k.group(debut, at, rot)


def mitigeur(k, x, y, z, corps=0.045, bec=0.115, mat="lib_chrome"):
    """Mitigeur de lavabo : corps droit, bec vers l'avant, levier sur le dessus. corps = hauteur sous le bec."""
    k.lathe([(0, 0), (0.0265, 0), (0.0265, 0.004), (0.0225, 0.0075), (0.0215, corps + 0.03), (0.0225, corps + 0.033), (0.0225, corps + 0.05), (0.018, corps + 0.057), (0, corps + 0.058)],
            (x, y, z), mat, 24)
    h = z + corps + 0.017
    k.tube([(x, y - 0.008, h), (x, y - bec * 0.55, h + 0.002), (x, y - bec + 0.012, h - 0.004), (x, y - bec, h - 0.012)], [0.0135, 0.0128, 0.0118, 0.0112], mat, seg=14, smooth=None)
    k.cyl(0.0112, 0.0112, 0.012, (x, y - bec, h - 0.024), mat, seg=16)
    k.box((0.019, 0.088, 0.006), (x, y - 0.03, z + corps + 0.0585), mat, r=0.0028, rot=(-10, 0, 0))


def bonde(k, x, y, z, r=0.031):
    k.lathe([(0, -0.004), (r, -0.004), (r, 0.0012), (r - 0.004, 0.0026), (r - 0.0065, 0.0012), (r - 0.008, 0.0012), (r - 0.0095, 0.003), (0, 0.0045)], (x, y, z), "lib_chrome", 28)


def serviette_pliee(k, w, d, ep, at, mat, color=None, rot=0.0, nx=5):
    """Serviette pliée en quatre, pli rond vers l'avant : les couches se voient sur les côtés. ep = épaisseur du paquet."""
    e, g = ep / 4, 0.0007
    y0, y1 = -d / 2 + 2 * e, d / 2 - e
    path = [(y1 + 0.4 * e, 0), (0, 0), (y0, 0)]
    path += [(y0 - 2 * e * math.sin(math.pi * i / 8), 2 * e - 2 * e * math.cos(math.pi * i / 8)) for i in range(1, 8)]
    path += [(y0, 4 * e), (y0 * 0.45, 4 * e), (0, 4 * e), (y1 * 0.5, 4 * e), (y1, 4 * e)]
    path += [(y1 + (e - g) * math.sin(math.pi * i / 5), 3 * e + (e - g) * math.cos(math.pi * i / 5)) for i in range(1, 5)]
    path += [(y1, 2 * e + g), (0, 2 * e + g), (y0 + 0.2 * e, 2 * e + g), (y0 - 0.5 * e, 2 * e), (y0 + 0.2 * e, 2 * e - g), (0, 2 * e - g), (y1 - 0.5 * e, 2 * e - g)]
    ph, rows = k.rng.uniform(0, 6), []
    for j, (y, z) in enumerate(path):
        bord = 1 + 0.012 * math.sin(j * 0.9 + ph)
        rows.append([(w * (i / nx - 0.5) * bord, y, z + (z / ep) * 0.0022 * math.sin(9 * w * (i / nx - 0.5) + ph + 14 * y)) for i in range(nx + 1)])
    return k.sheet(rows, mat, at, thick=e * 0.93, rot=(0, 0, rot), color=color)


# --------------------------------------------------------------------------- WC

LUNETTES = [("blanc", "Blanc", "#f4f3ef"), ("noir", "Noir", "#2b2c2e"), ("taupe", "Taupe", "#a2968a")]


@piece("wc_sol", "WC à poser avec réservoir", "bathroom", "toilet", variants=LUNETTES, styles=STYLES,
       tags=["wc", "toilettes", "cuvette", "sanitaire", "réservoir"])
def wc_sol(k):
    k.loft([tranche(0, 0.234, -0.15, 0.285, 0.07, 5, 2.4), tranche(0.004, 0.24, -0.153, 0.288, 0.07, 5, 2.4), tranche(0.03, 0.236, -0.151, 0.289, 0.07, 5, 2.4),
            tranche(0.11, 0.225, -0.15, 0.292, 0.065, 5, 2.3), tranche(0.19, 0.246, -0.192, 0.302, 0.05, 5, 2.2), tranche(0.26, 0.292, -0.262, 0.318, 0.03, 5, 2.1),
            tranche(0.32, 0.331, -0.311, 0.331, 0.01, 5, 2.05), tranche(0.365, 0.352, -0.334, 0.338, 0, 5, 2.05), tranche(0.39, 0.357, -0.34, 0.34, 0, 5, 2.05),
            tranche(0.3975, 0.355, -0.338, 0.339, 0, 5, 2.05), tranche(0.4, 0.348, -0.334, 0.336, 0, 5, 2.05)], "lib_ceramic", soft=True)
    abattant(k, 0.4015, 0.362, -0.342, 0.128)
    y = 0.258

    def bloc(z, w, d, c=0.03):
        return at_z(rounded_rect(w, d, c, 5), z, 0, y)
    k.loft([bloc(0.399, 0.33, 0.14), bloc(0.404, 0.342, 0.149), bloc(0.43, 0.347, 0.152), bloc(0.742, 0.362, 0.158)], "lib_ceramic", soft=False)
    k.loft([bloc(0.7435, 0.369, 0.16), bloc(0.747, 0.376, 0.164), bloc(0.764, 0.377, 0.164), bloc(0.7715, 0.371, 0.159), bloc(0.775, 0.352, 0.142)], "lib_ceramic", soft=True)
    double_chasse(k, (0, y, 0.7745))
    # arrivée d'eau : robinet d'équerre et flexible qui monte sous le réservoir ; caches des vis de fixation au sol
    k.cyl(0.019, 0.017, 0.006, (-0.152, 0.34, 0.17), "lib_chrome", seg=16, rot=(90, 0, 0))
    k.cyl(0.0085, 0.0085, 0.04, (-0.152, 0.336, 0.17), "lib_chrome", seg=12, rot=(90, 0, 0))
    k.cyl(0.013, 0.013, 0.016, (-0.152, 0.299, 0.17), "lib_chrome", seg=8, rot=(90, 0, 0))
    k.tube([(-0.152, 0.309, 0.172), (-0.153, 0.31, 0.21), (-0.148, 0.302, 0.27), (-0.14, 0.292, 0.345)], 0.0052, "lib_chrome", seg=8, smooth=0.02)
    for s in (-1, 1):
        k.cyl(0.0095, 0.008, 0.005, (s * 0.1165, 0.1, 0.035), "lib_ceramic", seg=14, rot=(0, 90 * s, 0))


@piece("wc_suspendu", "WC suspendu sur bâti", "bathroom", "toilet", variants=FACADES, styles=STYLES,
       tags=["wc", "toilettes", "suspendu", "bâti", "sanitaire"])
def wc_suspendu(k):
    mur, ar = 0.182, 0.342                                   # face avant du coffrage, mur
    h, n, pas = 1.13, 6, 0.1
    k.box((0.6, ar - mur - 0.012, h), (0, (ar + mur + 0.012) / 2, 0), "tint_lacquer", r=0.0015, seg=1)
    for i in range(n):                                       # lambris : six lames et leurs rainures
        k.box((pas - 0.0025, 0.014, h - 0.085), ((i - (n - 1) / 2) * pas, mur + 0.007, 0.084), "tint_lacquer", r=0.0022, seg=1)
    k.box((0.6, 0.018, 0.081), (0, mur + 0.006, 0.001), "tint_lacquer", r=0.003)
    k.box((0.624, ar - mur + 0.022, 0.024), (0, (ar + mur - 0.022) / 2, h), "lib_oak", r=0.0025)
    k.surface(h + 0.024)
    k.loft([tranche(0.105, 0.17, mur - 0.2, mur + 0.004, mur - 0.05, 5, 2.4), tranche(0.108, 0.196, mur - 0.225, mur + 0.004, mur - 0.05, 5, 2.4),
            tranche(0.125, 0.236, mur - 0.285, mur + 0.004, mur - 0.06, 5, 2.3), tranche(0.17, 0.284, mur - 0.372, mur + 0.004, mur - 0.09, 5, 2.2),
            tranche(0.23, 0.322, mur - 0.446, mur + 0.004, mur - 0.13, 5, 2.1), tranche(0.3, 0.348, mur - 0.499, mur + 0.004, mur - 0.16, 5, 2.05),
            tranche(0.36, 0.358, mur - 0.522, mur + 0.004, mur - 0.18, 5, 2.05), tranche(0.39, 0.36, mur - 0.526, mur + 0.004, mur - 0.18, 5, 2.05),
            tranche(0.3975, 0.358, mur - 0.524, mur + 0.004, mur - 0.18, 5, 2.05), tranche(0.4, 0.35, mur - 0.519, mur + 0.004, mur - 0.18, 5, 2.05)], "lib_ceramic", soft=True)
    abattant(k, 0.4015, 0.364, mur - 0.528, mur - 0.052, "lib_ceramic")
    k.plate(0.246, 0.164, 0.009, (0, mur, 0.98), "lib_chrome", corner=0.012, r=0.0025, rot=(90, 0, 0))
    double_chasse(k, (0, mur - 0.0085, 0.98), 0.047, (90, 0, 0))
    for s in (-1, 1):
        k.cyl(0.011, 0.0095, 0.005, (s * 0.1755, mur - 0.09, 0.305), "lib_ceramic", seg=14, rot=(0, 90 * s, 0))


# --------------------------------------------------------------------------- lavabo, vasque

@piece("lavabo_colonne", "Lavabo sur colonne 60", "bathroom", "washbasin", styles=STYLES,
       tags=["salle de bain", "lavabo", "colonne", "vasque", "mitigeur", "sanitaire"])
def lavabo_colonne(k):
    n = 48
    k.loft([tranche(0.668, 0.2, -0.04, 0.2, 0.1, 3, 2.4, n), tranche(0.678, 0.3, -0.1, 0.225, 0.08, 4, 2.4, n), tranche(0.72, 0.45, -0.175, 0.237, 0.05, 5.5, 2.5, n),
            tranche(0.77, 0.548, -0.219, 0.24, 0.03, 7, 2.6, n), tranche(0.812, 0.588, -0.236, 0.24, 0.02, 7.5, 2.7, n), tranche(0.836, 0.598, -0.24, 0.24, 0.02, 7.5, 2.7, n),
            tranche(0.8455, 0.597, -0.2395, 0.24, 0.02, 7.5, 2.7, n), tranche(0.85, 0.586, -0.234, 0.235, 0.02, 7.5, 2.7, n),
            tranche(0.8502, 0.51, -0.214, 0.112, -0.04, 3.4, 2.6, n), tranche(0.847, 0.496, -0.207, 0.105, -0.04, 3.2, 2.6, n), tranche(0.83, 0.483, -0.2, 0.099, -0.04, 3, 2.6, n),
            tranche(0.79, 0.455, -0.187, 0.088, -0.04, 2.8, 2.5, n), tranche(0.75, 0.385, -0.155, 0.062, -0.04, 2.5, 2.4, n), tranche(0.727, 0.24, -0.112, 0.022, -0.045, 2.2, 2.2, n),
            tranche(0.7205, 0.07, -0.08, -0.01, -0.045, 2, 2, n), [(0, -0.045, 0.72)]], "lib_ceramic", soft=True)
    k.loft([at_z(oval(w, d, 32, 3.2), z, 0, 0.105) for z, w, d in ((0, 0.196, 0.186), (0.003, 0.202, 0.192), (0.02, 0.2, 0.19), (0.06, 0.178, 0.17), (0.2, 0.156, 0.152), (0.42, 0.152, 0.148),
                                                                  (0.56, 0.164, 0.156), (0.64, 0.196, 0.176), (0.685, 0.24, 0.19))], "lib_ceramic", soft=True)
    bonde(k, 0, -0.045, 0.7222)
    k.cyl(0.0125, 0.0125, 0.004, (0, 0.0965, 0.812), "lib_chrome", seg=20, rot=(76, 0, 0), bevel=0.001)
    k.cyl(0.0085, 0.0085, 0.0008, (0, 0.0926, 0.8131), "lib_plastic_dark", seg=14, rot=(76, 0, 0), bevel=0)
    mitigeur(k, 0, 0.17, 0.85)
    # savon dans son creux, sur le plat du lavabo
    k.disc(0.108, 0.076, 0.009, (0.225, 0.165, 0.8502), "lib_ceramic", r=0.003, n=28)
    savon = k.cushion(0.072, 0.046, 0.021, (0.225, 0.165, 0.8585), "lib_accent", r=0.0095, crown=0.003, res=0.03, rot=(0, 0, 12), color="#e9dcc0")
    k.rumple(savon, 0.0012, 0.02)


@piece("vasque_80", "Meuble vasque 2 tiroirs 80", "bathroom", "washbasin", variants=FACADES, styles=STYLES,
       tags=["salle de bain", "vasque", "meuble", "tiroirs", "mitigeur", "lavabo"], budget=7000)
def vasque_80(k):
    z0, z1, av, ar = 0.44, 0.752, -0.212, 0.23
    k.box((0.79, ar - av - 0.022, z1 - z0), (0, (ar + av + 0.022) / 2, z0), "tint_lacquer", r=0.002, seg=1)
    k.box((0.786, 0.002, z1 - z0 - 0.004), (0, av + 0.021, z0 + 0.002), "lib_metal_black", r=0)
    for s in (-1, 1):
        k.front(0.3925, z1 - z0 - 0.004, (s * 0.1978, av, z0 + 0.002), "tint_lacquer", r=0.0022)
        k.handle((s * 0.1978, av, z1 - 0.075), length=0.16)
        for y in (av + 0.045, ar - 0.03):
            k.box((0.024, 0.024, z0 + 0.002), (s * 0.375, y, 0), "lib_metal_black", r=0.002, seg=1)
        k.box((0.02, ar - av - 0.1, 0.02), (s * 0.375, (ar + av + 0.015) / 2, 0.122), "lib_metal_black", r=0.0015, seg=1)
    k.box((0.772, ar - av - 0.045, 0.019), (0, (ar + av + 0.015) / 2, 0.1425), "lib_oak", r=0.0025)
    k.box((0.8, 0.46, 0.03), (0, 0, z1), "lib_oak", r=0.0035)
    haut, yv = z1 + 0.03, -0.04
    k.lathe([(0, 0), (0.092, 0), (0.104, 0.003), (0.142, 0.038), (0.17, 0.088), (0.1795, 0.122), (0.1785, 0.1275), (0.1755, 0.1295), (0.1715, 0.128), (0.1695, 0.122), (0.1605, 0.088), (0.134, 0.043),
             (0.092, 0.017), (0.04, 0.0125), (0, 0.012)], (0, yv, haut), "lib_ceramic", 52)
    bonde(k, 0, yv, haut + 0.0145)
    mitigeur(k, 0, 0.178, haut, corps=0.152, bec=0.15)
    for i, (c, w) in enumerate((("#d9c7ab", 0.3), (None, 0.295), ("#a9b39c", 0.29))):
        serviette_pliee(k, w, 0.27, 0.052, (-0.17 + 0.004 * i, 0.012, 0.162 + i * 0.0525), "lib_terry", c, nx=4, rot=(-1) ** i)
    # panier de rangement en tôle noire, avec deux rouleaux de rechange
    k.loft([at_z(rounded_rect(w, d, 0.02, 3), z, 0.19, 0.012) for w, d, z in ((0.2, 0.2, 0.163), (0.216, 0.216, 0.29), (0.211, 0.211, 0.29), (0.195, 0.195, 0.168))], "lib_metal_black", caps=(True, True))
    for x in (0.145, 0.24):
        rouleau(k, (x, 0.012, 0.17), r=0.05, coeur=None)
    k.surface(haut)


def rouleau(k, at, r=0.055, h=0.1, rot=(0, 0, 0), coeur="lib_cardboard", seg=26):
    """Rouleau de papier toilette debout (axe Z), mandrin en carton si coeur."""
    k.lathe([(0.0215, 0.001), (r - 0.002, 0), (r, 0.002), (r, h - 0.002), (r - 0.002, h), (0.0215, h - 0.001), (0.0215, 0.001)], at, "lib_terry" if coeur is None else "lib_paper", seg, rot=rot)
    if coeur:
        k.lathe([(0.0195, 0.0005), (0.0216, 0.0005), (0.0216, h - 0.0005), (0.0195, h - 0.0005), (0.0195, 0.0005)], at, coeur, 20, rot=rot)


# --------------------------------------------------------------------------- douches, baignoire

def panneau_mural(k, w, h, y, z, mat, ep=0.012):
    """Mur de douche posé derrière la cabine ; carreaux comptés depuis le bas à gauche."""
    bm = bm_box(w, ep, h, 0.0008, 1)
    uv_box(bm, (w / 2, 0), 0)
    return k.add(bm, mat, (0, y, z), keep_uv=True)


def flacon(k, at, h, r, color, mat="lib_accent", bouchon="lib_accent", teinte="#f1efe8"):
    k.lathe([(0, 0), (r * 0.94, 0), (r, 0.004), (r, h * 0.7), (r * 0.8, h * 0.78), (r * 0.42, h * 0.81), (0, h * 0.81)], at, mat, 16, color=color)
    k.cyl(r * 0.5, r * 0.46, h * 0.19, (at[0], at[1], at[2] + h * 0.81), bouchon, seg=12, color=teinte)


def douchette(k, at, mat):
    """Pommeau à main sur son support, jet vers l'avant et vers le bas."""
    debut = len(k.parts)
    k.taper([(0, 0, 0), (0, -0.004, 0.08), (0, -0.018, 0.155), (0, -0.038, 0.185)], 0.0095, 0.0125, mat, seg=12, step=0.02)
    k.lathe([(0, 0), (0.044, 0), (0.048, 0.003), (0.0485, 0.009), (0.036, 0.018), (0.014, 0.027), (0, 0.028)], (0, -0.062, 0.166), mat, 28, rot=(-38, 0, 0))
    k.lathe([(0, 0), (0.039, 0), (0.038, -0.0014), (0, -0.0016)], (0, -0.062, 0.1655), "lib_plastic_dark" if mat == "lib_metal_black" else "lib_ceramic", 24, rot=(-38, 0, 0))
    k.group(debut, at, (6, 0, 0))


def colonne_douche(k, x, y, z, h, mat, pluie=False):
    """Contre le mur y : mitigeur thermostatique en z, barre de longueur h, flexible et douchette ; pluie = grand pommeau de tête."""
    ya, zs = y - 0.056, z + h * (0.52 if pluie else 0.74)
    k.cyl(0.0205, 0.0205, 0.21, (x - 0.105, ya, z), mat, seg=22, rot=(0, 90, 0))
    for s in (-1, 1):
        k.cyl(0.0232, 0.022, 0.046, (x + s * 0.1055, ya, z), mat, seg=22, rot=(0, 90 * s, 0), bevel=0.003)
        k.cyl(0.03, 0.027, 0.009, (x + s * 0.075, y, z), mat, seg=22, rot=(90, 0, 0), bevel=0.003)
        k.cyl(0.0125, 0.0125, 0.055, (x + s * 0.075, y, z), mat, seg=14, rot=(90, 0, 0))
    haut = [(x, ya, z + 0.01), (x, ya, z + h * 0.5), (x, ya, z + h)]
    if pluie:
        haut += [(x, ya - 0.012, z + h + 0.05), (x, ya - 0.06, z + h + 0.075), (x, ya - 0.2, z + h + 0.075), (x, ya - 0.33, z + h + 0.075)]
        k.tube([(x, ya - 0.33, z + h + 0.078), (x, ya - 0.33, z + h + 0.045)], 0.012, mat, seg=12)
        k.cyl(0.118, 0.122, 0.011, (x, ya - 0.33, z + h + 0.034), mat, seg=32, bevel=0.003)
        k.cyl(0.108, 0.108, 0.0012, (x, ya - 0.33, z + h + 0.0332), "lib_plastic_dark", seg=24, bevel=0)
    k.tube(haut, 0.0095, mat, seg=12, smooth=0.03 if pluie else None)
    k.cyl(0.0165, 0.015, 0.058, (x, y, z + h - 0.07), mat, seg=16, rot=(90, 0, 0), bevel=0.003)
    k.cyl(0.0165, 0.0165, 0.045, (x, ya, zs - 0.02), mat, seg=16, bevel=0.003)
    k.tube([(x, ya, zs), (x, ya - 0.042, zs + 0.004)], 0.011, mat, seg=12)
    douchette(k, (x, ya - 0.046, zs - 0.045), mat)
    k.tube([(x + 0.045, ya, z - 0.018), (x + 0.05, ya - 0.004, z - 0.15), (x + 0.1, ya - 0.012, z - 0.31), (x + 0.175, ya - 0.022, z - 0.26), (x + 0.185, ya - 0.032, z - 0.02), (x + 0.12, ya - 0.042, z + 0.22),
            (x + 0.03, ya - 0.048, zs - 0.18), (x, ya - 0.046, zs - 0.04)], 0.0062, mat, seg=7, smooth=0.022)


def receveur(k, w, h, bord, fond, mat, trou=0.045, coin=0.03):
    """Bac de douche carré : rebord, cuvette en pente douce vers la bonde."""
    carre = [(rounded_rect(w - e, w - e, c, 5), z) for e, c, z in ((0.006, coin, 0), (0, coin, 0.003), (0, coin, h - 0.006), (0.004, coin, h - 0.0015), (0.012, coin, h),
                                                                   (2 * bord, coin, h), (2 * bord + 0.012, coin, h - 0.004), (2 * bord + 0.03, coin, h - fond * 0.7), (2 * bord + 0.07, coin, h - fond))]
    base = carre[-1][0]
    centre = [(trou * math.cos(math.atan2(y, x)), trou * math.sin(math.atan2(y, x))) for x, y in base]
    k.loft([at_z(c, z) for c, z in carre] + [at_z(centre, h - fond - 0.006)], mat, caps=(True, True))


@piece("douche_80", "Cabine de douche porte dépolie 80", "bathroom", "shower", styles=STYLES,
       tags=["salle de bain", "douche", "cabine", "porte dépolie", "receveur"])
def douche_80(k):
    m, h, zb = "lib_chrome", 1.96, 0.13
    receveur(k, 0.8, zb, 0.034, 0.045, "lib_ceramic")
    bonde(k, 0, 0, zb - 0.0495, 0.043)
    panneau_mural(k, 0.8, h - zb, 0.393, zb, "lib_tile_beige")
    p, c = 0.0245, 0.3835
    for sx in (-1, 1):
        k.box((p, p, h - zb), (sx * c, -c, zb), m, r=0.004)
        k.box((p, 0.014, h - zb), (sx * c, 0.38, zb), m, r=0.003, seg=1)
        for z in (zb, h - 0.022):
            k.box((0.018, 0.744, 0.022), (sx * c, -0.0005, z), m, r=0.002, seg=1)
        k.box((0.006, 0.75, h - zb - 0.04), (sx * c, 0, zb + 0.02), "lib_glass", r=0.0008, seg=1)
    k.box((0.744, 0.018, 0.022), (0, -c, h - 0.022), m, r=0.002, seg=1)
    k.box((0.744, 0.018, 0.012), (0, -c, zb), m, r=0.002, seg=1)
    # porte pivotante : verre dépoli dans un cadre fin, paumelles à gauche, tirant à droite
    z0, z1 = zb + 0.016, h - 0.026
    k.box((0.722, 0.006, z1 - z0 - 0.008), (0, -c - 0.001, z0 + 0.004), "lib_glass_frosted", r=0.0008, seg=1)
    for x in (-0.3625, 0.3625):
        k.box((0.0145, 0.015, z1 - z0), (x, -c - 0.001, z0), m, r=0.0025, seg=1)
    for z in (z0 + 0.14, z1 - 0.2):
        k.cyl(0.0085, 0.0085, 0.06, (-0.374, -c - 0.0145, z), m, seg=12)
    for z in (0.95, 1.19):
        k.tube([(0.31, -c + 0.002, z), (0.31, -c - 0.033, z)], 0.0055, m, seg=10)
    k.tube([(0.31, -c - 0.033, 0.915), (0.31, -c - 0.033, 1.225)], 0.0085, m, seg=12)
    colonne_douche(k, -0.02, 0.387, 1.08, 0.8, m)
    # tablette d'angle et flacons
    k.prism([(0.37, 0.372), (0.18, 0.372), (0.2, 0.33), (0.3, 0.24), (0.37, 0.21)], 0.006, (0, 0, 1.23), "lib_glass", r=0.0008)
    k.tube([(0.18, 0.372, 1.262), (0.2, 0.328, 1.262), (0.3, 0.238, 1.262), (0.37, 0.206, 1.262)], 0.003, m, seg=6, smooth=0.03)
    flacon(k, (0.318, 0.325, 1.237), 0.2, 0.029, "#8fa08a")
    flacon(k, (0.248, 0.342, 1.237), 0.165, 0.025, "#d9c9ad", teinte="#7a5c43")


@piece("douche_italienne_90", "Douche à l'italienne 90", "bathroom", "shower", styles=STYLES,
       variants=[("gris", "Gris béton", "#a7a59f"), ("sable", "Sable", "#cfc2ac"), ("anthracite", "Anthracite", "#4d4f51")], tags=["salle de bain", "douche", "italienne", "paroi fixe", "béton ciré"])
def douche_italienne_90(k):
    m, h = "lib_metal_black", 2.02
    dos = 0.4335
    k.box((0.9, 0.9, 0.028), (0, 0, 0), "tint_concrete", r=0.003)
    panneau_mural(k, 0.9, 2.12, 0.4425, 0.0275, "tint_concrete", ep=0.015)
    # caniveau au fond : cadre et grille à fentes
    k.box((0.61, 0.06, 0.0015), (0, 0.345, 0.0275), "lib_plastic_dark", r=0)
    for y in (0.314, 0.376):
        k.box((0.62, 0.008, 0.004), (0, y, 0.0275), m, r=0.0008, seg=1)
    for i in range(24):
        k.box((0.0125, 0.056, 0.003), (-0.299 + 0.026 * i, 0.345, 0.0278), m, r=0, seg=1)
    # paroi fixe à gauche, profilés noirs, barre de renfort en biais
    x, y0 = -0.438, -0.4
    k.box((0.008, dos - y0, h - 0.034), (x, (dos + y0) / 2, 0.032), "lib_glass", r=0.001, seg=1)
    k.box((0.02, 0.018, h - 0.028), (x, dos - 0.009, 0.0275), m, r=0.002, seg=1)
    k.box((0.02, dos - y0, 0.014), (x, (dos + y0) / 2, 0.0275), m, r=0.002, seg=1)
    k.box((0.02, dos - y0, 0.012), (x, (dos + y0) / 2, h - 0.006), m, r=0.002, seg=1)
    k.tube([(x, -0.12, h + 0.004), (-0.02, dos - 0.004, h + 0.004)], 0.0085, m, seg=12)
    k.cyl(0.02, 0.018, 0.012, (-0.02, dos + 0.001, h + 0.004), m, seg=16, rot=(90, 0, 0), bevel=0.003)
    k.box((0.034, 0.034, 0.03), (x, -0.12, h - 0.012), m, r=0.004)
    colonne_douche(k, 0.12, dos + 0.0015, 1.08, 0.9, m, pluie=True)
    # tablette murale et flacons
    k.box((0.26, 0.105, 0.004), (-0.24, dos - 0.052, 1.14), m, r=0.001, seg=1)
    k.tube([(-0.366, dos, 1.18), (-0.366, dos - 0.1, 1.18), (-0.114, dos - 0.1, 1.18), (-0.114, dos, 1.18)], 0.003, m, seg=6)
    flacon(k, (-0.31, dos - 0.05, 1.144), 0.2, 0.029, "#e9e2d3", teinte="#3a3835")
    flacon(k, (-0.235, dos - 0.055, 1.144), 0.17, 0.027, "#8d6e52", teinte="#3a3835")
    flacon(k, (-0.168, dos - 0.05, 1.144), 0.135, 0.024, "#7e8d78", teinte="#efece4")


@piece("baignoire_170", "Baignoire arrondie 170", "bathroom", "bathtub", styles=STYLES,
       tags=["salle de bain", "baignoire", "bain", "mitigeur", "douchette"], budget=9000)
def baignoire_170(k):
    n, h = 80, 0.58

    def bord(z, e, c=0.0, p=9, pf=3.1):
        return tranche(z, 1.7 - 2 * e, -0.375 + e, 0.375 - min(e, 0.05), 0.12 + c, p, pf, n)

    def fond(z, wx, y0, y1, dx=0.0):                          # cuve plus ronde que le bord : elle reste toujours dedans
        return [(x + dx, y, zz) for x, y, zz in tranche(z, wx, y0, y1, (y0 + y1) / 2, 3.4, 2.5, n)]
    k.loft([bord(0.012, 0.052), bord(0.016, 0.047), bord(0.1, 0.04), bord(0.3, 0.021), bord(0.48, 0.005), bord(0.545, 0.0), bord(0.566, 0.0015), bord(0.576, 0.006), bord(h, 0.016),
            fond(h, 1.58, -0.325, 0.228), fond(h - 0.004, 1.566, -0.318, 0.221), fond(h - 0.018, 1.548, -0.311, 0.214), fond(0.44, 1.47, -0.293, 0.198), fond(0.3, 1.37, -0.269, 0.176),
            fond(0.2, 1.27, -0.242, 0.151, 0.01), fond(0.155, 1.15, -0.2, 0.11, 0.015), fond(0.14, 0.9, -0.12, 0.03, 0.02), [(0.02, -0.045, 0.1385)]], "lib_ceramic", soft=True)
    k.loft([bord(0.0, 0.075), bord(0.0125, 0.075)], "lib_plastic_dark")
    k.cyl(0.034, 0.034, 0.003, (0.42, -0.045, 0.1465), "lib_chrome", seg=26)
    k.cyl(0.033, 0.03, 0.009, (0.42, 0.196, 0.435), "lib_chrome", seg=26, rot=(80, 0, 0), bevel=0.003)
    # mélangeur sur la plage arrière : bec, deux croisillons, douchette sur son socle
    y, z = 0.305, h - 0.001
    k.lathe([(0, 0), (0.026, 0), (0.026, 0.004), (0.019, 0.009), (0.0175, 0.05), (0, 0.05)], (0, y, z), "lib_chrome", 22)
    k.tube([(0, y, z + 0.04), (0, y, z + 0.1), (0, y - 0.012, z + 0.135), (0, y - 0.05, z + 0.155), (0, y - 0.11, z + 0.15), (0, y - 0.145, z + 0.122)], 0.0125, "lib_chrome", seg=14, smooth=0.018)
    k.cyl(0.0145, 0.0145, 0.014, (0, y - 0.147, z + 0.107), "lib_chrome", seg=16, rot=(-14, 0, 0))
    for x in (-0.13, 0.13):
        k.lathe([(0, 0), (0.025, 0), (0.025, 0.004), (0.017, 0.009), (0.0145, 0.036), (0.011, 0.04), (0.011, 0.052), (0, 0.054)], (x, y, z), "lib_chrome", 20)
        for a in (20, 110):
            c, s = math.cos(math.radians(a)) * 0.032, math.sin(math.radians(a)) * 0.032
            k.tube([(x - c, y - s, z + 0.046), (x, y, z + 0.046), (x + c, y + s, z + 0.046)], [0.0062, 0.0046, 0.0062], "lib_chrome", seg=9)
    k.lathe([(0, 0), (0.024, 0), (0.024, 0.004), (0.015, 0.01), (0.013, 0.03), (0, 0.03)], (0.3, y, z), "lib_chrome", 20)
    douchette(k, (0.3, y, z + 0.022), "lib_chrome")
    # pont de baignoire et bougie ; serviette sur le rebord
    zp = h + 0.0005
    for dy in (-0.052, 0.0, 0.052):
        k.box((0.046, 0.7, 0.014), (-0.36 + dy, -0.03, zp), "lib_oak", r=0.003)
    for y1 in (-0.29, 0.22):
        k.box((0.15, 0.03, 0.012), (-0.36, y1, zp + 0.0135), "lib_oak", r=0.003)
    k.lathe([(0, 0), (0.028, 0), (0.03, 0.003), (0.03, 0.062), (0.0275, 0.062), (0.0275, 0.05), (0, 0.05)], (-0.36, 0.135, zp + 0.0142), "lib_ceramic", 24, color="#cdbda3")
    k.cyl(0.0009, 0.0009, 0.009, (-0.36, 0.135, zp + 0.064), "lib_plastic_dark", seg=5, bevel=0)
    k.hung(0.36, 0.33, 0.2, (0.42, -0.345, h + 0.004), "lib_terry", bar=0.022, thick=0.007, wave=0.007, color="#d9c7ab", nx=12)
    k.surface(h)


# --------------------------------------------------------------------------- miroirs

@piece("miroir_rond_60", "Miroir rond 60", "bathroom", "mirror", mount="wall", mount_height=1.2, styles=STYLES,
       variants=[("noir", "Noir", "#26272a"), ("laiton", "Laiton", "#b99555"), ("blanc", "Blanc", "#f0eee8")], tags=["salle de bain", "miroir", "rond", "mur"])
def miroir_rond_60(k):
    k.lathe([(0, 0), (0.29, 0), (0.29, 0.016), (0, 0.016)], (0, 0.022, 0.3), "lib_mirror", 72, rot=(90, 0, 0))
    k.lathe([(0.2885, 0), (0.2985, 0), (0.3, 0.0015), (0.3, 0.0265), (0.2985, 0.028), (0.2905, 0.028), (0.289, 0.0265), (0.2885, 0)], (0, 0.022, 0.3), "tint_metal_black", 72, rot=(90, 0, 0))


@piece("miroir_led_80", "Miroir lumineux 80 x 60", "bathroom", "mirror", mount="wall", mount_height=1.18, styles=STYLES,
       tags=["salle de bain", "miroir", "led", "lumineux", "mur"])
def miroir_led_80(k):
    w, h, y = 0.8, 0.6, 0.017
    k.box((w - 0.07, 0.029, h - 0.07), (0, y, 0.035), "lib_plastic", r=0.002, seg=1)["sans_reflet"] = True
    k.plate(w, h, 0.005, (0, 0.0025, h / 2), "lib_mirror", corner=0.012, r=0.0012, rot=(90, 0, 0))
    ext, intr = rounded_rect(w - 0.05, h - 0.05, 0.012, 3), rounded_rect(w - 0.082, h - 0.082, 0.006, 3)
    k.holes(ext, [intr], 0.0016, (0, -0.0022, h / 2), "lib_bulb", r=0, rot=(90, 0, 0))
    for x, r in ((0, 0.009),):
        k.ring(r - 0.0016, r, (x, -0.0042, 0.055), "lib_bulb", n=24, rot=(90, 0, 0))
    k.light((0, -0.12, h / 2), "#ffe6c8", 5.0, 3.2)


@piece("armoire_toilette", "Armoire de toilette 2 portes", "bathroom", "mirror", mount="wall", mount_height=1.2, styles=STYLES, variants=FACADES,
       tags=["salle de bain", "armoire", "miroir", "rangement", "pharmacie", "mur"])
def armoire_toilette(k):
    w, h, p, zn = 0.6, 0.72, 0.15, 0.135
    for s in (-1, 1):
        k.box((0.016, p, h), (s * (w / 2 - 0.008), 0, 0), "tint_lacquer", r=0.0015, seg=1)
    for z in (0, zn, h - 0.016):
        k.box((w - 0.0315, p - 0.0015, 0.016), (0, 0, z), "tint_lacquer", r=0.001, seg=1)
    k.box((w - 0.0315, 0.006, h - 0.02), (0, p / 2 - 0.004, 0.01), "tint_lacquer", r=0, seg=1)
    av = -p / 2
    for s in (-1, 1):                                        # portes miroir : 16 mm, chant visible, bouton
        k.box((w / 2 - 0.0025, 0.014, h - zn - 0.004), (s * w / 4, av - 0.0085, zn + 0.002), "tint_lacquer", r=0.001, seg=1)
        k.box((w / 2 - 0.0045, 0.0035, h - zn - 0.006), (s * w / 4, av - 0.0172, zn + 0.003), "lib_mirror", r=0.0008, seg=1)
        k.cyl(0.0085, 0.0085, 0.013, (s * 0.026, av - 0.0185, zn + 0.055), "lib_chrome", seg=16, rot=(90, 0, 0))
    # niche ouverte du bas : flacons, pot de crème, verre
    z = 0.0163
    flacon(k, (-0.235, 0.0, z), 0.1, 0.02, "#8c6a4c", teinte="#2f2e2d")
    flacon(k, (-0.185, 0.012, z), 0.085, 0.017, "#e6ddca", teinte="#b08f5a")
    k.cyl(0.026, 0.026, 0.024, (-0.12, -0.012, z), "lib_accent", seg=22, color="#dfe3da")
    k.cyl(0.0268, 0.0268, 0.013, (-0.12, -0.012, z + 0.0245), "lib_accent", seg=22, color="#a9b39c")
    k.lathe([(0, 0), (0.034, 0), (0.036, 0.003), (0.036, 0.068), (0.0345, 0.068), (0.0345, 0.005), (0, 0.004)], (0.205, 0.0, z), "lib_glass", 24)
    for i in range(6):                                       # bocal de disques de coton
        k.cyl(0.029, 0.029, 0.0068, (0.205 + 0.0016 * (-1) ** i, 0.001, z + 0.0048 + i * 0.0072), "lib_accent", seg=18, bevel=0.002, color="#f8f6f0")
    k.cyl(0.0372, 0.0372, 0.009, (0.205, 0.0, z + 0.0683), "lib_accent", seg=24, color="#b08f5a")
    serviette_pliee(k, 0.12, 0.1, 0.034, (0.07, 0.006, z), "lib_accent", "#cfc0a6", nx=4)


def brosse_a_dents(k, at, penche, color, h=0.17):
    """Brosse à dents debout, penchée de `penche` degrés vers X."""
    debut = len(k.parts)
    k.taper([(0, 0, 0), (0, 0, h * 0.35), (0, 0.001, h * 0.7), (0, 0, h)], 0.0048, 0.0032, "lib_accent", step=0.03, seg=7, color=color)
    k.box((0.0105, 0.0052, 0.028), (0, 0, h - 0.004), "lib_accent", r=0.0022, seg=1, color=color)
    k.box((0.0092, 0.0095, 0.023), (0, -0.0068, h - 0.0015), "lib_accent", r=0.0012, seg=1, color="#f6f6f2")
    k.group(debut, at, (6, penche, 0))


# --------------------------------------------------------------------------- linge et chauffage

@piece("seche_serviettes", "Sèche-serviettes 50 x 130", "bathroom", "radiator", mount="wall", mount_height=0.45, styles=STYLES,
       variants=[("blanc", "Blanc", "#f2f2ef"), ("anthracite", "Anthracite", "#43474b"), ("noir", "Noir mat", "#242527")], tags=["salle de bain", "radiateur", "sèche-serviettes", "chauffage", "mur"])
def seche_serviettes(k):
    h, y = 1.3, -0.012
    for s in (-1, 1):
        k.box((0.032, 0.03, h - 0.05), (s * 0.234, y, 0.05), "tint_lacquer", r=0.009, seg=3)
        for z in (0.24, h - 0.16):
            k.cyl(0.011, 0.011, 0.045, (s * 0.234, 0.045, z), "tint_lacquer", seg=12, rot=(90, 0, 0))
            k.cyl(0.02, 0.018, 0.007, (s * 0.234, 0.048, z), "tint_lacquer", seg=16, rot=(90, 0, 0))
    barres = [0.1 + 0.042 * i for i in range(6)] + [0.46 + 0.042 * i for i in range(6)] + [0.86 + 0.042 * i for i in range(9)]
    for z in barres:
        k.tube([(-0.225, y - 0.014, z), (0.225, y - 0.014, z)], 0.0108, "tint_lacquer", seg=10)
    # boîtier de commande à gauche en bas
    k.box((0.05, 0.04, 0.07), (-0.234, y - 0.002, 0.0), "lib_plastic", r=0.006)
    k.cyl(0.0145, 0.013, 0.012, (-0.234, y - 0.021, 0.036), "lib_plastic", seg=20, rot=(90, 0, 0))
    k.box((0.0016, 0.001, 0.008), (-0.234, y - 0.0335, 0.039), "lib_plastic_dark", r=0)
    for z, x, w, c, av, ar in ((barres[17], -0.02, 0.36, "#d8c7ac", 0.37, 0.34), (barres[9], 0.03, 0.3, "#8f9d88", 0.31, 0.25)):
        k.hung(w, av, ar, (x, y - 0.014, z), "lib_terry", bar=0.0135, thick=0.0075, wave=0.0045, color=c, nx=12, bands=((0.045, 0.053, "#f6f1e6"), (0.062, 0.078, "#f6f1e6")))


@piece("porte_serviettes", "Porte-serviettes mural garni", "bathroom", "bath_accessory", mount="wall", mount_height=0.72, styles=STYLES, variants=LINGE,
       tags=["salle de bain", "serviette", "porte-serviettes", "mur", "linge"])
def porte_serviettes(k):
    z = 0.56
    for s in (-1, 1):
        k.cyl(0.0235, 0.022, 0.009, (s * 0.29, 0.04, z), "lib_metal_black", seg=22, rot=(90, 0, 0), bevel=0.002)
        k.tube([(s * 0.29, 0.036, z), (s * 0.29, -0.03, z)], 0.0075, "lib_metal_black", seg=12)
    k.tube([(-0.315, -0.03, z), (0.315, -0.03, z)], 0.0085, "lib_metal_black", seg=12)
    k.hung(0.4, 0.55, 0.46, (-0.04, -0.03, z), "tint_terry", bar=0.011, thick=0.0085, wave=0.008, nx=18, bands=((0.06, 0.068, "#cfc6b5"), (0.08, 0.1, "#cfc6b5"), (0.112, 0.12, "#cfc6b5")))


@piece("pile_serviettes", "Pile de serviettes", "bathroom", "bath_accessory", mount="surface", styles=STYLES, variants=LINGE,
       tags=["salle de bain", "serviettes", "linge", "pile"])
def pile_serviettes(k):
    z = 0.0
    for i, (w, d, ep, c) in enumerate(((0.34, 0.25, 0.058, None), (0.335, 0.245, 0.055, "#e2ddd2"), (0.33, 0.24, 0.052, None), (0.2, 0.15, 0.034, "#d8d2c5"))):
        serviette_pliee(k, w, d, ep, (0.003 * (-1) ** i, 0.002 * i, z), "tint_terry", c, rot=1.6 * (-1) ** i, nx=6)
        z += ep + 0.0006
    s = k.cushion(0.082, 0.055, 0.024, (0.012, 0.004, z + 0.001), "lib_accent", r=0.0105, crown=0.003, res=0.03, rot=(0, 0, 18), color="#e7d9bd")
    k.rumple(s, 0.001, 0.02)
    c, si = math.cos(math.radians(18)), math.sin(math.radians(18))      # ficelle autour du savon
    tour = ((0.0292, 0.006), (0.029, 0.017), (0.0205, 0.0272), (0.0, 0.0312), (-0.0205, 0.0272), (-0.029, 0.017), (-0.0292, 0.006))
    k.tube([(0.012 - y * si, 0.004 + y * c, z + h) for y, h in tour], 0.0012, "lib_jute", seg=5, smooth=0.006)


@piece("panier_linge", "Panier à linge en rotin", "bathroom", "bath_accessory", styles=["scandinave", "classique"],
       tags=["salle de bain", "panier", "linge", "rotin", "chambre", "buanderie"])
def panier_linge(k):
    prof = ((0.0, 0.168), (0.006, 0.174), (0.1, 0.19), (0.22, 0.203), (0.34, 0.206), (0.45, 0.2), (0.52, 0.194))
    k.loft([at_z(oval(2 * r, 2 * r, 36), z) for z, r in prof], "lib_rattan", caps=(True, False))
    k.tube([(0.194 * math.cos(math.tau * i / 36), 0.194 * math.sin(math.tau * i / 36), 0.522) for i in range(36)], 0.0115, "lib_rattan", seg=8, closed=True)
    k.tube([(0.17 * math.cos(math.tau * i / 30), 0.17 * math.sin(math.tau * i / 30), 0.008) for i in range(30)], 0.0085, "lib_rattan", seg=6, closed=True)
    # housse de coton rabattue sur le bord, à bord ondulé
    n = 48

    def rang(r, z, dz=0.0):
        return [(r * math.cos(math.tau * i / n) * (1 + 0.006 * math.sin(9 * math.tau * i / n)), r * math.sin(math.tau * i / n) * (1 + 0.006 * math.sin(9 * math.tau * i / n)),
                 z + dz * (math.sin(5 * math.tau * i / n) + 0.6 * math.sin(11 * math.tau * i / n))) for i in range(n)]
    k.loft([rang(0.2085, 0.425, 0.006), rang(0.2095, 0.45, 0.003), rang(0.2085, 0.5), rang(0.207, 0.53), rang(0.199, 0.5385), rang(0.187, 0.537), rang(0.182, 0.52), rang(0.181, 0.42)], "lib_cotton",
           caps=(False, False), soft=True)
    for s in (-1, 1):
        k.tube([(s * 0.206, -0.05, 0.395), (s * 0.228, -0.04, 0.372), (s * 0.236, 0, 0.352), (s * 0.228, 0.04, 0.372), (s * 0.206, 0.05, 0.395)], 0.0075, "lib_jute", seg=8, smooth=0.016)
    tas = k.sphere(0.165, (0, 0, 0.36), "lib_terry", scale=(1.05, 1.05, 0.62), sub=3, color="#e7decb")
    k.rumple(tas, 0.03, 0.09)
    k.drape(0.52, 0.42, (0.03, -0.04, 0.6), "lib_terry", list(k.parts), res=0.02, frames=46, thick=0.0065, stiffness=6, rot=32, budget=2800, color="#b98a70", wrinkle=0.006)


@piece("tapis_bain", "Tapis de bain 80 x 50", "bathroom", "rug", mount="rug", styles=STYLES, variants=[LINGE[2], LINGE[0], LINGE[1], LINGE[3]],
       tags=["salle de bain", "tapis", "bain", "éponge"])
def tapis_bain(k):
    w, d, cadre = 0.8, 0.5, 0.055
    xs = [0, 0.004, 0.014, 0.045, cadre, cadre + 0.012] + [cadre + 0.012 + (w - 2 * cadre - 0.024) * i / 15 for i in range(1, 15)]
    xs += [w - x for x in reversed(xs[:6])]
    ribs, sub = 15, 4
    y0, y1 = cadre + 0.012, d - cadre - 0.012
    ys = [0, 0.004, 0.014, 0.045, cadre, y0] + [y0 + (y1 - y0) * i / (ribs * sub) for i in range(1, ribs * sub)] + [y1, d - cadre, d - 0.045, d - 0.014, d - 0.004, d]

    def haut(x, y):
        b = min(x, w - x, y, d - y)
        if b <= 0:
            return 0.0
        if b < 0.014:
            return 0.013 * (b / 0.014) ** 0.45
        if b < 0.0451:
            return 0.0145
        if b < cadre + 0.004:
            return 0.0088
        t = (y - y0) / (y1 - y0) * ribs
        return 0.0118 + 0.0038 * abs(math.sin(math.pi * t)) ** 0.7
    tapis = k.sheet([[(x - w / 2, y - d / 2, haut(x, y)) for x in xs] for y in ys], "tint_terry", soft=True)
    for v in tapis.data.vertices:                             # bords vivants : à peine ondulés
        x, y = v.co.x, v.co.y
        v.co.x += 0.003 * math.sin(y * 13 + 1) * abs(x) / (w / 2)
        v.co.y += 0.003 * math.sin(x * 9) * abs(y) / (d / 2)


# --------------------------------------------------------------------------- lave-linge

def tole_hublot(k, w, z0, z1, y, zc, r, ep, mat, n=64):
    """Façade percée d'un rond centré en zc. Les anneaux autour du trou gardent l'ombre du hublot près de lui."""
    angles = [math.tau * i / n for i in range(n)]
    for x, z in ((w / 2, z1 - zc), (-w / 2, z1 - zc), (-w / 2, z0 - zc), (w / 2, z0 - zc)):       # un point exactement dans chaque coin
        a = math.atan2(z, x) % math.tau
        angles[min(range(n), key=lambda i: abs(angles[i] - a))] = a

    def rond(rr, z):
        return [(rr * math.cos(a), rr * math.sin(a), z) for a in angles]

    def cadre(e, z):
        out = []
        for a in angles:
            c, s = math.cos(a), math.sin(a)
            t = min((w / 2 - e) / max(1e-9, abs(c)), ((z1 - zc if s > 0 else zc - z0) - e) / max(1e-9, abs(s)))
            out.append((t * c, t * s, z))
        return out
    k.loft([cadre(0, -ep), cadre(0, -0.003), cadre(0.003, 0), rond(r * 1.5, 0), rond(r * 1.28, 0), rond(r * 1.14, 0), rond(r + 0.002, 0), rond(r, -0.002), rond(r, -ep)], mat, (0, y, zc),
           caps=(False, False), rot=(90, 0, 0))


def pastilles(k, centres, r, mat, at, rot=(0, 0, 0), color=None, n=6):
    """Petits polygones plats (trous de tambour, de grille) dans le plan local x, y ; n = 4 : carrés droits."""
    bm = bmesh.new()
    angles = [math.tau * i / n + (math.pi / 4 if n == 4 else 0) for i in range(n)]
    for x, y in centres:
        bm.faces.new([bm.verts.new((x + r * math.cos(a), y + r * math.sin(a), 0)) for a in angles])
    return k.add(bm, mat, at, rot, color)


@piece("lave_linge", "Lave-linge hublot 60", "bathroom", "appliance", styles=STYLES,
       variants=[("blanc", "Blanc", "#f4f5f4"), ("anthracite", "Anthracite", "#4a4d51"), ("noir", "Noir", "#2b2d30")], tags=["lave-linge", "machine à laver", "électroménager", "buanderie", "salle de bain"])
def lave_linge(k):
    w, av, ar, zc = 0.596, -0.272, 0.3, 0.385
    for s in (-1, 1):
        k.box((0.02, ar - av - 0.02, 0.81), (s * (w / 2 - 0.01), (ar + av + 0.02) / 2, 0.012), "tint_appliance", r=0.004, seg=1)
    k.box((w - 0.03, 0.01, 0.81), (0, ar - 0.006, 0.012), "tint_appliance", r=0, seg=1)
    k.box((w - 0.03, ar - av - 0.03, 0.01), (0, (ar + av + 0.02) / 2, 0.012), "lib_plastic_dark", r=0, seg=1)
    k.box((w + 0.002, ar - av + 0.006, 0.026), (0, (ar + av - 0.006) / 2, 0.824), "tint_appliance", r=0.006)
    tole_hublot(k, w, 0.083, 0.69, av, zc, 0.167, 0.0195, "tint_appliance")
    k.box((w, 0.018, 0.066), (0, av + 0.012, 0.014), "tint_appliance", r=0.003)
    k.box((0.1, 0.002, 0.045), (0.215, av + 0.0022, 0.024), "tint_appliance", r=0.0006, seg=1, color="#dcdcdc")
    k.box((w, 0.0195, 0.128), (0, av + 0.0098, 0.693), "tint_appliance", r=0.003)
    # bandeau : bac à lessive, programmateur, afficheur, touches
    k.box((0.176, 0.004, 0.09), (-0.198, av - 0.001, 0.712), "tint_appliance", r=0.0014, seg=1)
    k.box((0.13, 0.003, 0.016), (-0.198, av - 0.0024, 0.718), "lib_plastic_dark", r=0.001, seg=1)
    k.lathe([(0, 0), (0.0385, 0), (0.038, 0.0035), (0.0315, 0.005), (0.03, 0.022), (0.0275, 0.0245), (0, 0.0245)], (-0.045, av, 0.757), "lib_steel", 32, rot=(90, 0, 0))
    k.box((0.0018, 0.0012, 0.015), (-0.045, av - 0.0247, 0.766), "lib_plastic_dark", r=0)
    for i in range(12):
        a = math.tau * i / 12
        k.box((0.0055, 0.0008, 0.0022), (-0.045 + 0.047 * math.cos(a), av - 0.0002, 0.7559 + 0.047 * math.sin(a)), "lib_plastic_dark", r=0)
    k.box((0.112, 0.003, 0.05), (0.096, av - 0.0006, 0.734), "lib_screen", r=0.0012, seg=1)
    k.digits("1:15", (0.096, av - 0.0024, 0.748), 0.022, "lib_steel")
    for i in range(3):
        k.cyl(0.0085, 0.0085, 0.0035, (0.19 + i * 0.033, av, 0.757), "lib_steel", seg=16, rot=(90, 0, 0))
    # tambour inox perforé, joint, linge, hublot
    n = 40

    def rond(r, z):
        return at_z(oval(2 * r, 2 * r, n), z)
    k.loft([rond(0.169, -0.004), rond(0.158, -0.012), rond(0.15, -0.02), rond(0.152, -0.04), rond(0.166, -0.05)], "lib_plastic_dark", (0, av, zc), caps=(False, False), rot=(90, 0, 0))
    k.loft([rond(0.163, -0.048), rond(0.205, -0.058), rond(0.212, -0.075), rond(0.212, -0.3), rond(0.1, -0.316), [(0, 0, -0.318)]], "lib_steel", (0, av, zc), caps=(False, False), rot=(90, 0, 0), soft=False)
    trous = [(r * math.cos(math.tau * i / m + r * 30), r * math.sin(math.tau * i / m + r * 30)) for r, m in ((0.03, 6), (0.065, 12), (0.1, 18), (0.135, 24), (0.17, 30)) for i in range(m)]
    pastilles(k, trous, 0.0034, "lib_plastic_dark", (0, av + 0.297, zc), (90, 0, 0))
    for i in range(3):
        a = math.radians(90 + 120 * i + 25)
        k.box((0.026, 0.2, 0.034), (0.196 * math.cos(a), av + 0.185, zc + 0.196 * math.sin(a)), "lib_steel", r=0.008, rot=(0, math.degrees(-a) + 90, 0))
    for x, dy, z, r, c, e in ((-0.07, 0.17, -0.165, 0.085, "#8ea0ae", (1.1, 1, 0.8)), (0.055, 0.15, -0.175, 0.09, "#efe9dc", (1.15, 1, 0.75)), (0.0, 0.19, -0.06, 0.07, "#c58f77", (1.2, 1, 0.7))):
        linge = k.sphere(r, (x, av + dy, zc + z), "lib_cotton", scale=e, sub=2, color=c)
        k.rumple(linge, 0.034, 0.06)
    k.lathe([(0.134, 0.0), (0.186, 0.0), (0.189, 0.004), (0.187, 0.017), (0.176, 0.026), (0.152, 0.029), (0.139, 0.024), (0.134, 0.012), (0.134, 0.0)], (0, av, zc), "lib_steel", 56, rot=(90, 0, 0))
    k.lathe([(0.1375, 0.018), (0.12, 0.027), (0.08, 0.036), (0.04, 0.0405), (0, 0.042)], (0, av, zc), "lib_glass", 40, rot=(90, 0, 0))
    k.box((0.016, 0.01, 0.07), (0.164, av - 0.0275, zc - 0.035), "lib_plastic_dark", r=0.004)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl(0.021, 0.019, 0.0135, (sx * 0.24, (ar + av) / 2 + sy * 0.22, 0), "lib_plastic_dark", seg=14)
    k.surface(0.85)


# --------------------------------------------------------------------------- petits accessoires

@piece("derouleur_papier", "Dérouleur de papier WC", "bathroom", "bath_accessory", mount="wall", mount_height=0.62, styles=STYLES,
       tags=["wc", "toilettes", "papier", "dérouleur", "mur"])
def derouleur_papier(k):
    y, z, m = -0.03, 0.115, "lib_chrome"
    k.plate(0.05, 0.05, 0.008, (-0.075, 0.034, z + 0.005), m, corner=0.012, r=0.0025, rot=(90, 0, 0))
    k.tube([(-0.075, 0.03, z + 0.005), (-0.075, 0.0, z + 0.005), (-0.075, y, z), (-0.06, y, z), (0.02, y, z), (0.068, y, z)], 0.0072, m, seg=12)
    k.sphere(0.0098, (0.069, y, z - 0.0098), m, sub=2)
    # le rouleau pend sur la tige : son axe est 1 cm plus bas
    zr, r = z - 0.0118, 0.054
    rouleau(k, (-0.05, y, zr), r, 0.1, (0, 90, 0))
    feuille = [(y - r * math.sin(a) - 0.0006, zr + r * math.cos(a) + 0.0003) for a in [math.pi * i / 12 for i in range(1, 7)]]
    feuille += [(y - r - 0.0008 - 0.004 * t * t, zr - 0.098 * t) for t in (0.2, 0.4, 0.6, 0.8, 1.0)]
    k.sheet([[(x, yy + 0.0016 * math.sin(38 * x + 60 * zz) * max(0, zr - zz) / 0.09, zz + (0.003 * x / 0.05 if j == len(feuille) - 1 else 0)) for x in [-0.0495 + 0.099 * i / 8 for i in range(9)]]
             for j, (yy, zz) in enumerate(feuille)], "lib_paper", thick=0.0005, flip=True)


@piece("accessoires_lavabo", "Set de lavabo", "bathroom", "bath_accessory", mount="surface", styles=STYLES, variants=CERAMIQUE,
       tags=["salle de bain", "savon", "gobelet", "brosse à dents", "flacon", "lavabo"])
def accessoires_lavabo(k):
    # plateau à rebord, flacon pompe ambré, gobelet et brosses, savon
    k.loft([at_z(rounded_rect(w, d, c, 6), z) for w, d, c, z in ((0.262, 0.112, 0.022, 0), (0.266, 0.116, 0.024, 0.002), (0.27, 0.12, 0.026, 0.0135), (0.264, 0.114, 0.023, 0.0135), (0.258, 0.108, 0.02, 0.007))], "lib_oak",
           grain=0)
    z, x, y = 0.0072, -0.085, 0.004
    k.lathe([(0, 0), (0.0305, 0), (0.0335, 0.003), (0.0335, 0.088), (0.031, 0.1), (0.018, 0.111), (0.0155, 0.114), (0.0155, 0.122), (0, 0.122)], (x, y, z), "lib_glass_amber", 28)
    k.loft([at_z([(0.0338 * math.cos(a), 0.0338 * math.sin(a)) for a in [math.radians(-150 + 120 * i / 12) for i in range(13)]], zz) for zz in (0.024, 0.072)], "lib_paper", (x, y, z), caps=(False, False), closed=False)
    for zz, w in ((0.058, 0.03), (0.05, 0.02), (0.036, 0.026)):
        k.box((w, 0.0006, 0.0022), (x, y - 0.0339, z + zz), "lib_plastic_dark", r=0)
    k.lathe([(0, 0), (0.0175, 0), (0.0175, 0.016), (0.012, 0.019), (0.006, 0.02), (0.006, 0.034), (0, 0.034)], (x, y, z + 0.118), "lib_plastic_dark", 20)
    k.tube([(x + 0.007, y + 0.004, z + 0.156), (x, y, z + 0.156), (x - 0.017, y - 0.014, z + 0.1565), (x - 0.029, y - 0.0235, z + 0.151)], [0.0068, 0.0072, 0.0058, 0.0042], "lib_plastic_dark", seg=10)
    k.lathe([(0, 0), (0.03, 0), (0.0335, 0.003), (0.0355, 0.012), (0.0355, 0.096), (0.0345, 0.0975), (0.033, 0.096), (0.0325, 0.012), (0, 0.008)], (0.0, 0.006, z), "tint_ceramic", 30)
    for px, py, a, c in ((-0.004, 0.0, -10, "#7f94a3"), (0.006, 0.01, 9, "#c98b74")):
        brosse_a_dents(k, (0.0 + px, 0.006 + py, z + 0.0095), a, c)
    debut = len(k.parts)                                    # tube de dentifrice, tête en bas
    k.loft([at_z(oval(0.026, 0.026, 18), 0), at_z(oval(0.03, 0.03, 18), 0.006), at_z(oval(0.033, 0.026, 18), 0.04), at_z(oval(0.036, 0.012, 18), 0.085), at_z(oval(0.037, 0.002, 18), 0.108)], "lib_accent", soft=True, color="#f2f4f0")
    k.group(debut, (0.0125, -0.0045, z + 0.021), (-4, 14, 35))
    k.loft([at_z(oval(w, d, 32), zz, 0.082, 0.0) for w, d, zz in ((0.07, 0.05, 0), (0.086, 0.066, 0.004), (0.094, 0.074, 0.013), (0.09, 0.07, 0.013), (0.078, 0.058, 0.0065))], "tint_ceramic", (0, 0.0, z))
    savon = k.cushion(0.062, 0.042, 0.02, (0.082, 0.0, z + 0.0068), "lib_accent", r=0.009, crown=0.003, res=0.03, rot=(0, 0, -14), color="#e9dcc0")
    k.rumple(savon, 0.0012, 0.02)


@piece("balai_wc", "Brosse WC sur socle", "bathroom", "bath_accessory", styles=STYLES, variants=[CERAMIQUE[0], CERAMIQUE[3], CERAMIQUE[1]],
       tags=["wc", "toilettes", "brosse", "balai"])
def balai_wc(k):
    k.lathe([(0, 0), (0.046, 0), (0.05, 0.003), (0.0515, 0.012), (0.0515, 0.232), (0.05, 0.236), (0.047, 0.236), (0.0465, 0.23), (0, 0.23)], (0, 0, 0), "tint_ceramic", 36)
    k.lathe([(0, 0), (0.0485, 0), (0.0495, 0.002), (0.0485, 0.006), (0.02, 0.0115), (0.0085, 0.015), (0, 0.015)], (0, 0, 0.2355), "lib_chrome", 32)
    k.tube([(0, 0, 0.245), (0, 0, 0.385)], 0.0062, "lib_chrome", seg=14)
    k.lathe([(0, 0), (0.0085, 0), (0.0105, 0.004), (0.0105, 0.058), (0.008, 0.063), (0, 0.064)], (0, 0, 0.355), "lib_chrome", 20)


@piece("petit_meuble_wc", "Petit meuble WC à rouleaux", "bathroom", "bath_accessory", styles=STYLES, variants=FACADES,
       tags=["wc", "toilettes", "rangement", "papier", "meuble étroit"])
def petit_meuble_wc(k):
    w, p, h, zn = 0.22, 0.22, 0.82, 0.46
    for s in (-1, 1):
        k.box((0.016, p, h - 0.02), (s * (w / 2 - 0.008), 0, 0), "tint_lacquer", r=0.0015, seg=1)
    k.box((w - 0.0315, 0.006, h - 0.022), (0, p / 2 - 0.004, 0.001), "tint_lacquer", r=0, seg=1)
    for z in (0.05, zn):
        k.box((w - 0.0315, p - 0.006, 0.016), (0, 0.001, z), "tint_lacquer", r=0.001, seg=1)
    k.box((w - 0.0315, 0.012, 0.05), (0, -p / 2 + 0.03, 0), "tint_lacquer", r=0, seg=1)
    k.box((w + 0.016, p + 0.012, 0.02), (0, 0, h - 0.02), "lib_oak", r=0.0025)
    k.front(w - 0.036, zn - 0.055, (0, -p / 2 + 0.002, 0.0525), "tint_lacquer", t=0.018, frame=0.03, depth=0.005)
    k.knob((w / 2 - 0.036, -p / 2 + 0.002, zn - 0.075), "lib_metal_black", r=0.0105)
    for x, z in ((-0.0475, 0.0), (0.0475, 0.0), (0.0, 0.0905)):
        if z:
            rouleau(k, (x, p / 2 - 0.115, zn + 0.0165 + 0.0475 + z), 0.0475, 0.095, (90, 0, 0), seg=22)
        else:
            rouleau(k, (x, p / 2 - 0.115, zn + 0.0165 + 0.0475), 0.0475, 0.095, (90, 0, 0), seg=22)
    k.surface(h)
