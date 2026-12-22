"""Buanderie : machines, lessive, séchage, repassage et ménage.

Machines : une seule carrosserie, au gabarit du lave-linge de bains.py ; seuls le hublot, le bandeau et la plinthe changent.
Sacs, housses et linge : leur mou est calculé (plis et ondes douces), bien plus léger qu'un tissu simulé.
"""
import math

from kit import Kit, at_z, oval, piece, rounded_rect
from pieces.bains import pastilles, serviette_pliee, tole_hublot
from pieces.entree import teindre
from pieces.rangements import panier

APPAREILS = [("blanc", "Blanc", "#f4f5f4"), ("anthracite", "Anthracite", "#4a4d51"), ("noir", "Noir", "#2b2d30")]
BOIS = [("chene", "Chêne", "#c8a06f"), ("noyer", "Noyer", "#74492d"), ("noir", "Noir", "#322f2d"), ("blanc", "Blanc", "#efece5")]
TOILES = [("ecru", "Écru", "#e8dfcc"), ("gris", "Gris chiné", "#a6a6a0"), ("sauge", "Vert sauge", "#a5b098"), ("bleu", "Bleu nuit", "#56667b")]
HOUSSES = [("bleu", "Bleu ciel", "#9db4c6"), ("sauge", "Vert sauge", "#a9b79b"), ("terracotta", "Terracotta", "#cf9579"), ("gris", "Gris perle", "#b9b9b4")]
FILS = [("blanc", "Blanc", "#f3f2ee"), ("noir", "Noir", "#2d2e31"), ("sauge", "Vert sauge", "#93a28b"), ("bleu", "Bleu ardoise", "#5f7688")]
FACADES = [("sauge", "Vert sauge", "#a2ad94"), ("blanc", "Blanc", "#f2f1ec"), ("bleu", "Bleu nuit", "#46566a"), ("sable", "Sable", "#d2c3a9")]
TUBES = [("bleu", "Bleu", "#41688f"), ("rouge", "Rouge", "#b03a2e"), ("blanc", "Blanc", "#efeeea"), ("cuivre", "Cuivre", "#b0714a")]
SEAUX = [("bleu", "Bleu", "#5b86a5"), ("vert", "Vert sauge", "#8ea38a"), ("gris", "Gris", "#8d9093"), ("rouge", "Rouge brique", "#b5543f")]

W, AV, AR, ZC = 0.596, -0.272, 0.3, 0.385                    # lave_linge : largeur, façade, dos, centre du hublot
FACE = (90, 0, 0)                                            # pièce tournée : son axe sort de la façade, vers -Y


# --------------------------------------------------------------------------- machines

def rond(r: float, z: float, n: int) -> list:
    return at_z(oval(2 * r, 2 * r, n), z)


def carrosserie(k: Kit, z: float, r: float, n: int, pieds: bool = True) -> None:
    """Caisse de machine posée à la hauteur z : flancs, dos, dessus, façade percée d'un rond de rayon r, plinthe et bandeau nus."""
    m, y = "tint_appliance", (AR + AV) / 2
    for s in (-1, 1):
        k.box((0.02, AR - AV - 0.02, 0.81), (s * (W / 2 - 0.01), y + 0.01, z + 0.012), m, r=0.004, seg=1)
    k.box((W - 0.03, 0.01, 0.81), (0, AR - 0.006, z + 0.012), m, r=0)
    k.box((W - 0.03, AR - AV - 0.03, 0.01), (0, y + 0.01, z + 0.012), "lib_plastic_dark", r=0)
    k.box((W + 0.002, AR - AV + 0.006, 0.026), (0, y - 0.003, z + 0.824), m, r=0.006)
    tole_hublot(k, W, z + 0.083, z + 0.69, AV, z + ZC, r, 0.0195, m, n)
    k.box((W, 0.018, 0.066), (0, AV + 0.012, z + 0.014), m, r=0.003, seg=1)
    k.box((W, 0.0195, 0.128), (0, AV + 0.0098, z + 0.693), m, r=0.003, seg=1)
    for sx in (-1, 1) if pieds else ():
        for sy in (-1, 1) if n > 50 else (-1,):
            k.cyl(0.021, 0.019, 0.0135, (sx * 0.24, y + sy * 0.22, z), "lib_plastic_dark", seg=10)


def bandeau(k: Kit, z: float, heure: str, reservoir: bool, fin: bool) -> None:
    """Commandes : bac à lessive ou réservoir d'eau, programmateur et ses repères, afficheur, trois touches (affleurantes si fin = False)."""
    k.box((0.176, 0.004, 0.09), (-0.198, AV - 0.001, z + 0.712), "tint_appliance", r=0.0014, seg=1)
    if reservoir:                                            # poignée creuse, large comme la main
        k.plate(0.112, 0.036, 0.0012, (-0.198, AV - 0.0026, z + 0.757), "lib_plastic_dark", corner=0.016, r=0, rot=FACE, n=4)
    else:
        k.box((0.13, 0.003, 0.016), (-0.198, AV - 0.0024, z + 0.718), "lib_plastic_dark", r=0.001, seg=1)
    k.lathe([(0, 0), (0.0385, 0), (0.038, 0.0035), (0.0315, 0.005), (0.03, 0.022), (0.0275, 0.0245), (0, 0.0245)], (-0.045, AV, z + 0.757), "lib_steel", 26 if fin else 16, rot=FACE)
    k.box((0.0018, 0.0012, 0.015), (-0.045, AV - 0.0247, z + 0.766), "lib_plastic_dark", r=0)
    pastilles(k, [(0.047 * math.cos(math.tau * i / 12), 0.047 * math.sin(math.tau * i / 12)) for i in range(12)], 0.0021, "lib_plastic_dark", (-0.045, AV - 0.0004, z + 0.757), FACE, n=4)
    k.box((0.112, 0.003, 0.05), (0.096, AV - 0.0006, z + 0.734), "lib_screen", r=0.0012, seg=1)
    k.digits(heure, (0.096, AV - 0.0024, z + 0.748), 0.022, "lib_steel")
    touches = [0.19 + i * 0.033 for i in range(3)]
    for x in touches if fin else ():
        k.cyl(0.0085, 0.0085, 0.0035, (x, AV, z + 0.757), "lib_steel", seg=12, rot=FACE, bevel=0.0008)
    if not fin:
        pastilles(k, [(x, 0) for x in touches], 0.0085, "lib_steel", (0, AV - 0.0005, z + 0.757), FACE, n=10)


def tambour(k: Kit, z: float, r: float, n: int, linge: tuple) -> None:
    """Joint, tambour inox perforé et linge derrière un hublot de rayon r. linge = (x, recul, z, rayon, couleur) depuis le centre du hublot."""
    c = (0, AV, z + ZC)
    k.loft([rond(a, h, n) for a, h in ((r + 0.002, -0.004), (r - 0.017, -0.02), (r - 0.015, -0.04), (r - 0.001, -0.05))], "lib_plastic_dark", c, caps=(False, False), rot=FACE)
    k.loft([rond(a, h, n) for a, h in ((r - 0.004, -0.048), (r + 0.036, -0.06), (r + 0.044, -0.3), (0.1, -0.316))] + [[(0, 0, -0.318)]], "lib_steel", c, caps=(False, False), rot=FACE)
    if n > 36:                                               # détails visibles seulement le nez dans le hublot
        trous = [(q * math.cos(math.tau * i / m + q * 30), q * math.sin(math.tau * i / m + q * 30)) for q, m in ((0.045, 7), (0.09, 13), (0.135, 20)) for i in range(m)]
        pastilles(k, trous, 0.0042, "lib_plastic_dark", (0, AV + 0.296, z + ZC), FACE)
    for i in range(3) if n > 36 else ():                     # aubes qui brassent le linge
        a, q = math.radians(115 + 120 * i), r + 0.028
        k.box((0.026, 0.2, 0.034), (q * math.cos(a), AV + 0.185, z + ZC + q * math.sin(a)), "lib_steel", r=0.008, seg=1, rot=(0, math.degrees(-a) + 90, 0))
    for x, recul, dz, rayon, color in linge[:3 if n > 36 else 2]:
        k.rumple(k.sphere(rayon, (x, AV + recul, z + ZC + dz), "lib_cotton", scale=(1.2, 1, 0.76), sub=2, color=color), 0.034, 0.06)


def machine(k: Kit, z: float, seche: bool, heure: str, n: int = 56, pieds: bool = True) -> None:
    """Lave-linge, ou sèche-linge (seche) à grande porte de verre noir, filtre et grille en bas. n = finesse des ronds."""
    r, c = (0.196 if seche else 0.167), (0, AV, z + ZC)
    carrosserie(k, z, r, n, pieds)
    bandeau(k, z, heure, seche, n > 50)
    if seche:
        tambour(k, z, r, n * 3 // 4, ((-0.09, 0.17, -0.2, 0.09, "#f3efe5"), (0.06, 0.15, -0.21, 0.1, "#9fb0a4"), (0.02, 0.2, -0.1, 0.075, "#d8c3a2")))
        k.lathe([(0.172, 0), (0.243, 0), (0.246, 0.004), (0.246, 0.02), (0.24, 0.029), (0.216, 0.0355), (0.182, 0.037), (0.1745, 0.034), (0.172, 0)], c, "lib_screen", n, rot=FACE)
        k.lathe([(0.2458, 0.0055), (0.2476, 0.0085), (0.2476, 0.0145), (0.2458, 0.0175)], c, "lib_steel", n, rot=FACE)
        k.lathe([(0.1742, 0.0325), (0.13, 0.0415), (0.07, 0.0475), (0, 0.0495)], c, "lib_glass", n // 2, rot=FACE)
        arc = [(0.229 * math.cos(a), 0.229 * math.sin(a), h) for a, h in zip((math.radians(-20 + 5 * i) for i in range(9)), (0.028, 0.041, 0.0445, 0.045, 0.045, 0.045, 0.0445, 0.041, 0.028))]
        k.tube(arc, 0.0048, "lib_steel", c, seg=8, rot=FACE)
        k.box((0.27, 0.002, 0.052), (-0.14, AV + 0.0022, z + 0.021), "tint_appliance", r=0.0006, seg=1, color="#dedede")
        for i in range(6):
            k.box((0.2, 0.001, 0.0034), (-0.155, AV + 0.0008, z + 0.0285 + 0.0068 * i), "lib_plastic_dark", r=0)
        return
    tambour(k, z, r, n * 3 // 4, ((-0.07, 0.17, -0.165, 0.085, "#8ea0ae"), (0.055, 0.15, -0.175, 0.09, "#efe9dc"), (0.0, 0.19, -0.06, 0.07, "#c58f77")))
    k.box((0.1, 0.002, 0.045), (0.215, AV + 0.0022, z + 0.024), "tint_appliance", r=0.0006, seg=1, color="#dcdcdc")
    k.lathe([(0.134, 0), (0.186, 0), (0.189, 0.004), (0.187, 0.017), (0.176, 0.026), (0.152, 0.029), (0.139, 0.024), (0.134, 0)], c, "lib_steel", n, rot=FACE)
    k.lathe([(0.1375, 0.018), (0.12, 0.027), (0.065, 0.0385), (0, 0.042)], c, "lib_glass", n // 2, rot=FACE)
    k.box((0.016, 0.01, 0.07), (0.164, AV - 0.0275, z + ZC - 0.035), "lib_plastic_dark", r=0.004, seg=1)


@piece("seche_linge_60", "Sèche-linge hublot 60", "utility", "utility", variants=APPAREILS,
       tags=["sèche-linge", "séchage", "linge", "électroménager", "buanderie", "salle de bain", "garage"])
def seche_linge_60(k: Kit) -> None:
    machine(k, 0, True, "0:55")
    k.surface(0.85)


@piece("colonne_lavage_60", "Colonne lave-linge et sèche-linge", "utility", "utility", variants=APPAREILS,
       tags=["lave-linge", "sèche-linge", "machine à laver", "colonne", "superposés", "linge", "électroménager", "buanderie", "salle de bain"])
def colonne_lavage_60(k: Kit) -> None:
    machine(k, 0, False, "1:15", 36)
    k.box((W + 0.002, AR - AV + 0.006, 0.03), (0, (AR + AV) / 2 - 0.003, 0.851), "lib_steel", r=0.004, seg=1)     # cadre de jonction et sa tablette tirante
    k.box((W - 0.06, 0.02, 0.018), (0, AV - 0.012, 0.857), "tint_appliance", r=0.004, seg=1)
    k.box((0.16, 0.006, 0.007), (0, AV - 0.0205, 0.8625), "lib_plastic_dark", r=0.001, seg=1)
    machine(k, 0.87, True, "0:55", 36, pieds=False)
    k.surface(1.72)


# --------------------------------------------------------------------------- linge sale

def regulier(w: float, d: float, coin: float, n: int) -> list:
    """Rectangle arrondi à n points régulièrement espacés : une toile peut y onduler partout."""
    tour = rounded_rect(w, d, coin, 5)
    tour, cumul = tour + tour[:1], [0.0]
    for (ax, ay), (bx, by) in zip(tour, tour[1:]):
        cumul.append(cumul[-1] + math.hypot(bx - ax, by - ay))
    out, j = [], 0
    for i in range(n):
        s = cumul[-1] * i / n
        while cumul[j + 1] < s:
            j += 1
        t = (s - cumul[j]) / (cumul[j + 1] - cumul[j])
        out.append(tuple(a + (b - a) * t for a, b in zip(tour[j], tour[j + 1])))
    return out


def sac(k: Kit, x: float, w: float, d: float, z0: float, z1: float, n: int = 40) -> None:
    """Sac de toile w × d pendu à un cadre de tube (hauteur z1) : toile à plis, doublure et rabat passés par-dessus les barres."""
    c, ph, tours = regulier(w, d, 0.045, n), k.rng.uniform(0, 6), [math.tau * i / n for i in range(n)]

    def rang(e: float, z: float, pli: float = 0.0, onde: float = 0.0) -> list:
        out = []
        for (px, py), a in zip(c, tours):
            g = e - pli * (0.65 * math.sin(6 * a + ph) + 0.35 * math.sin(9 * a + 2.3 * ph))
            out.append((x + px * (1 - 2 * g / w), py * (1 - 2 * g / d), z + onde * (math.sin(5 * a + ph) + 0.5 * math.sin(8 * a))))
        return out
    k.loft([rang(0.05, z0 + 0.004), rang(0.02, z0, 0.002), rang(0.004, z0 + 0.014, 0.004), rang(-0.005, z0 + 0.06, 0.007), rang(-0.003, z0 + 0.22, 0.008), rang(0.005, z1 - 0.15, 0.006), rang(0.012, z1 - 0.02, 0.001)],
           "tint_linen", caps=(True, False), soft=True)
    k.loft([rang(0.016, z1 - 0.22, 0.006), rang(0.0125, z1 - 0.09, 0.004), rang(0.011, z1 - 0.004), rang(0.006, z1 + 0.0085), rang(-0.002, z1 + 0.0118), rang(-0.01, z1 + 0.0085), rang(-0.0142, z1 - 0.004),
            rang(-0.0155, z1 - 0.045, 0.002), rang(-0.018, z1 - 0.09, 0.0035, 0.003)], "tint_linen", caps=(False, False), flip=True, soft=True)


def roue(k: Kit, x: float, y: float, h: float, cap: float, r: float = 0.024) -> None:
    """Petite roulette pivotante : bandage, chape pliée, platine à la hauteur h."""
    debut = len(k.parts)
    k.cyl(r, r, 0.018, (-0.009, 0.009, r), "lib_rubber", seg=14, bevel=0.003, rot=(0, 90, 0))
    for s in (-1, 1):
        k.box((0.0025, 0.022, h - r * 0.8), (s * 0.0115, 0.006, r * 0.8), "lib_metal_black", r=0)
    k.box((0.0255, 0.026, 0.003), (0, 0.004, h - 0.003), "lib_metal_black", r=0)
    k.group(debut, (x, y, 0), (0, 0, cap))


def tas(k: Kit, x: float, y: float, z: float, rx: float, ry: float, h: float, color: str, mat: str = "lib_cotton") -> object:
    """Linge en boule, rayons rx et ry, hauteur h : grosses bosses, puis petits plis."""
    r = min(rx, ry)
    o = k.sphere(r, (x, y, z), mat, scale=(rx / r, ry / r, h / 2 / r), sub=3, color=color)
    return k.rumple(k.rumple(o, r * 0.32, r * 0.62), r * 0.12, r * 0.24)


@piece("panier_double", "Bac à linge à deux sacs", "utility", "utility", variants=TOILES, styles=["industriel", "scandinave", "contemporain"],
       tags=["panier à linge", "bac à linge", "linge sale", "tri du linge", "roulettes", "buanderie", "salle de bain"])
def panier_double(k: Kit) -> None:
    m, xb, yb, z0, z1 = "lib_metal_black", 0.335, 0.175, 0.13, 0.66
    for s in (-1, 1):                                        # deux arceaux qui servent aussi de poignées, reliés par les barres
        k.tube([(s * xb, -yb, 0.05), (s * xb, -yb, 0.4), (s * xb, -yb, 0.735), (s * xb, -yb + 0.014, 0.768), (s * xb, -yb + 0.045, 0.782), (s * xb, 0, 0.782), (s * xb, yb - 0.045, 0.782),
                (s * xb, yb - 0.014, 0.768), (s * xb, yb, 0.735), (s * xb, yb, 0.4), (s * xb, yb, 0.05)], 0.009, m, seg=9)
        for z in (z1, 0.092):
            k.tube([(-xb, s * yb, z), (xb, s * yb, z)], 0.008, m, seg=8)
        k.tube([(s * xb, -yb, 0.092), (s * xb, yb, 0.092)], 0.008, m, seg=8)
        for x in (0.3, 0.024):
            k.tube([(s * x, -yb, z1), (s * x, yb, z1)], 0.008, m, seg=8)
        for y in (-yb, yb):
            roue(k, s * xb, y, 0.052, 35 * s + (0 if y < 0 else 70))
    for s in (-1, 1):
        sac(k, s * 0.162, 0.272, 0.346, z0, z1)
    # blanc à gauche, couleurs à droite : c'est ce que disent les deux étiquettes pendues
    tas(k, -0.162, -0.055, 0.55, 0.115, 0.082, 0.13, "#f2eee4")
    tas(k, -0.158, 0.06, 0.57, 0.11, 0.085, 0.14, "#dfe2df")
    tas(k, 0.16, 0.055, 0.51, 0.115, 0.085, 0.15, "#7f94a4")
    tas(k, 0.165, -0.06, 0.5, 0.11, 0.08, 0.13, "#c98f72")
    k.drape(0.27, 0.32, (-0.2, 0.0, 0.76), "lib_terry", list(k.parts), res=0.028, frames=44, thick=0.006, stiffness=6, rot=52, budget=900, color="#efe8d8", wrinkle=0.006)
    for s, color in ((-1, "#f6f4ee"), (1, "#3f566b")):
        k.box((0.05, 0.002, 0.066), (s * 0.165, -0.2, 0.578), "lib_accent", r=0.0006, seg=1, color=color)
        k.tube([(s * 0.165, -0.1995, 0.636), (s * 0.165 + 0.004, -0.199, 0.66), (s * 0.165, -0.19, 0.677), (s * 0.165, -0.175, 0.678)], 0.0013, "lib_accent", seg=4, color="#8a7a62")


# --------------------------------------------------------------------------- étagère murale et ses produits

def bidon(k: Kit, at: tuple, w: float, d: float, h: float, color: str, bouchon: str, cap: float = 0.0, anse: bool = True) -> None:
    """Bidon de lessive : épaules inclinées, anse au dos du col, bouchon doseur strié, bande de couleur sans texte."""
    debut, col = len(k.parts), -w * 0.2 if anse else 0.0

    def tranche(q: float, p: float, z: float, dx: float = 0.0, c: float = 0.024) -> list:
        return at_z(rounded_rect(w * q, d * p, c, 3), z, dx)
    k.loft([tranche(0.94, 0.92, 0), tranche(1, 1, 0.006), tranche(1, 1, h * 0.52), tranche(0.97, 0.98, h * 0.6), tranche(0.62 if anse else 0.8, 0.82, h * 0.74, col * 0.8), tranche(0.42, 0.5, h * 0.82, col, 0.018), tranche(0.36, 0.42, h * 0.84, col, 0.015)],
           "lib_accent", soft=True, color=color)
    if anse:
        k.tube([(col, 0, h * 0.785), (w * 0.12, 0, h * 0.8), (w * 0.36, 0, h * 0.735), (w * 0.425, 0, h * 0.62), (w * 0.39, 0, h * 0.5)], [0.012, 0.0115, 0.0115, 0.012, 0.013], "lib_accent", seg=8, smooth=None, color=color)
    k.lathe([(0, 0), (w * 0.2, 0), (w * 0.2, 0.004), (w * 0.17, 0.008), (w * 0.165, h * 0.15), (w * 0.15, h * 0.16), (0, h * 0.16)], (col, 0, h * 0.835), "lib_accent", 14, color=bouchon)
    k.plate(w * 0.74, h * 0.34, 0.0012, (0, 0.0004 - d / 2, h * 0.29), "lib_accent", corner=0.012, r=0, rot=FACE, color=bouchon, n=3)
    k.box((w * 0.5, 0.0008, h * 0.05), (0, -d / 2 - 0.0011, h * 0.3), "lib_accent", r=0, color="#f4f1e8")
    k.group(debut, at, (0, 0, cap))


def pince(k: Kit, at: tuple, rot: tuple = (0, 0, 0), color: str = "#cfa873") -> None:
    """Pince à linge en bois : deux branches qui s'ouvrent vers le haut. Axe vers +Z, longue de 7 cm."""
    debut = len(k.parts)
    for s in (-1, 1):
        k.box((0.0045, 0.0095, 0.071), (s * 0.0036, 0, 0), "lib_accent", r=0, rot=(0, s * 3, 0), color=color)
    k.group(debut, at, rot)


@piece("etagere_buanderie", "Étagère de buanderie garnie", "utility", "utility", mount="wall", mount_height=0.98, variants=BOIS, styles=["scandinave", "industriel", "classique"],
       tags=["étagère", "lessive", "pinces à linge", "corbeille", "rangement", "mur", "buanderie", "linge"])
def etagere_buanderie(k: Kit) -> None:
    n, w, d, z1, z2 = "lib_metal_black", 0.8, 0.24, 0.3, 0.65
    for z in (z1, z2):
        k.box((w, d, 0.022), (0, -d / 2 - 0.005, z), "tint_oak", r=0.0022, grain=0)
        for s in (-1, 1):                                    # équerres : montant au mur, console et jambe de force
            k.box((0.028, 0.0045, 0.15), (s * 0.29, -0.0023, z - 0.15), n, r=0.0008, seg=1)
            k.box((0.028, d - 0.03, 0.0045), (s * 0.29, -d / 2 + 0.012, z - 0.0047), n, r=0.0008, seg=1)
            k.tube([(s * 0.29, -0.004, z - 0.135), (s * 0.29, -0.05, z - 0.075), (s * 0.29, -0.17, z - 0.006)], 0.0042, n, seg=6)
        pastilles(k, [(s * 0.29, -dz) for s in (-1, 1) for dz in (0.03, 0.125)], 0.0045, "lib_accent", (0, -0.0052, z), FACE, color="#8d9093", n=8)       # vis
    # barre à torchons sous la tablette du bas
    zb, yb = z1 - 0.045, -0.085
    k.tube([(-0.25, yb, zb), (0.25, yb, zb)], 0.0055, n, seg=8)
    for s in (-1, 1):
        k.tube([(s * 0.235, yb, zb), (s * 0.235, yb, z1 + 0.001)], 0.004, n, seg=6)
    k.hung(0.23, 0.245, 0.19, (-0.11, yb, zb), "lib_cotton", bar=0.006, thick=0.004, wave=0.006, color="#efe8d9", nx=5, bands=((0.03, 0.045, "#7f97a6"), (0.055, 0.062, "#7f97a6")))
    k.tube([(0.1, yb - 0.0125, zb + 0.001), (0.1, yb, zb + 0.0125), (0.1, yb + 0.011, zb + 0.001), (0.1, yb - 0.002, zb - 0.03), (0.1, yb - 0.012, zb - 0.044), (0.1, yb - 0.023, zb - 0.036)], 0.0018, n, seg=5)
    k.loft([at_z(oval(a, b, 16), z, 0.1, yb - 0.013) for a, b, z in ((0.03, 0.014, zb - 0.052), (0.052, 0.02, zb - 0.062), (0.06, 0.024, zb - 0.1), (0.058, 0.024, zb - 0.15), (0.04, 0.018, zb - 0.176))][::-1], "tint_oak", grain=2)      # brosse à laver
    k.strands([[(0.1 + dx, yb - 0.022, zb - dz), (0.1 + dx * 1.12, yb - 0.043, zb - dz - 0.001)] for dx in (-0.021, -0.0105, 0, 0.0105, 0.021) for dz in (0.078, 0.092, 0.106, 0.12, 0.134, 0.148)], (0.0042, 0.005), "lib_accent", seg=4, color="#e6d5ae")
    # tablette du bas : lessive, adoucissant, pinces, corbeille
    z = z1 + 0.022
    bidon(k, (-0.29, -0.13, z), 0.165, 0.092, 0.27, "#eef0ec", "#5b86a0", -8)
    bidon(k, (-0.135, -0.12, z), 0.1, 0.066, 0.225, "#d9c4cf", "#f3f0ea", 6, anse=False)
    x, y, r = 0.0, -0.13, 0.055
    for i in range(15):
        a, q = i * 2.4, 0.034 * math.sqrt((i + 0.5) / 15)
        pince(k, (x + q * math.cos(a), y + q * math.sin(a), z + 0.007 + 0.05 * (i % 3) / 2), (k.rng.uniform(-11, 11), k.rng.uniform(-11, 11), k.rng.uniform(0, 180)))
    k.lathe([(0, 0.0), (r - 0.004, 0), (r, 0.004), (r, 0.118), (r - 0.006, 0.13), (r - 0.006, 0.138)], (x, y, z), "lib_glass", 20)
    panier(k, (0.23, -0.125, z), 0.25, 0.19, 0.125, "lib_rattan", 0.04, 0.05, anses=False)
    for i, color in enumerate(("#e3b04b", "#8aa39a", "#d98f77")):                # chiffons roulés, debout dans la corbeille
        k.cyl(0.027, 0.029, 0.15, (0.167 + i * 0.063, -0.125 + 0.012 * (i % 2), z + 0.012), "lib_cotton", seg=12, bevel=0.007, rot=(4 * i - 4, 5 * i - 5, 0), color=color)
    # tablette du haut : serviettes pliées, grande corbeille
    z = z2 + 0.022
    for i, (color, ep) in enumerate((("#f1ede3", 0.05), ("#a9b59f", 0.046), ("#f1ede3", 0.044))):
        serviette_pliee(k, 0.29 - 0.006 * i, 0.2, ep, (-0.21, -0.125, z + (0, 0.0505, 0.097)[i]), "lib_cotton", color, k.rng.uniform(-2, 2), nx=2)
    panier(k, (0.17, -0.125, z), 0.34, 0.215, 0.18, "lib_rattan", 0.045, 0.06)
    tas(k, 0.17, -0.125, z + 0.12, 0.14, 0.082, 0.12, "#ece4d3")
    k.surface(z1 + 0.022)
    k.surface(z2 + 0.022)


# --------------------------------------------------------------------------- évier de buanderie

@piece("bac_buanderie_60", "Bac à laver sur meuble", "utility", "utility", variants=FACADES, styles=["classique", "scandinave", "contemporain"],
       tags=["évier", "bac à laver", "timbre d'office", "lavoir", "robinet", "meuble évier", "buanderie", "garage"])
def bac_buanderie_60(k: Kit) -> None:
    m, w, zb, zh = "tint_lacquer", 0.6, 0.625, 0.87
    k.box((w - 0.05, 0.4, 0.1), (0, 0.03, 0), "lib_metal_black", r=0.002, seg=1)
    k.box((w - 0.02, 0.44, zb - 0.1), (0, 0.025, 0.1), m, r=0.002, seg=1)
    for s in (-1, 1):
        k.front(0.286, 0.508, (s * 0.1445, -0.216, 0.107), m, frame=0.056, depth=0.007)
        k.handle((s * 0.028, -0.216, 0.5), "lib_metal_black", 0.13, True, 0.0048, 0.026)

    # une seule peau d'émail : tablier, bord, cuve et fond en pente vers la bonde
    def tour(a: float, b: float, c: float, z: float, y: float = 0.0) -> list:
        return at_z(rounded_rect(a, b, c, 5), z, 0, y)
    yc = -0.034
    k.loft([tour(w - 0.03, 0.47, 0.014, zb - 0.002), tour(w - 0.006, 0.494, 0.018, zb), tour(w, 0.5, 0.02, zb + 0.008), tour(w, 0.5, 0.02, zh - 0.01), tour(w - 0.003, 0.497, 0.0195, zh - 0.003), tour(w - 0.012, 0.488, 0.017, zh),
            tour(0.548, 0.392, 0.045, zh, yc), tour(0.538, 0.382, 0.044, zh - 0.004, yc), tour(0.532, 0.376, 0.044, zh - 0.02, yc), tour(0.512, 0.356, 0.05, zh - 0.17, yc), tour(0.49, 0.334, 0.055, zh - 0.2, yc),
            tour(0.43, 0.28, 0.06, zh - 0.213, yc), tour(0.08, 0.08, 0.0399, zh - 0.219, yc), tour(0.07, 0.07, 0.0349, zh - 0.223, yc)], "lib_ceramic")
    k.lathe([(0, 0), (0.036, 0), (0.036, 0.0025), (0.028, 0.004), (0.024, 0.002), (0, 0.002)], (0, yc, zh - 0.222), "lib_chrome", 20)
    # planche à frotter : nervures arrondies, du bord droit vers le fond
    rangs, n = [], 44
    for i in range(n + 1):
        t = i / n
        bosse = 0.0042 * abs(math.sin(math.pi * 11 * t)) if 0.06 < t < 0.97 else 0
        rangs.append([(0.262 - 0.15 * t - bosse * 0.7, y, zh - 0.012 - 0.188 * t + bosse * 0.7) for y in (yc - 0.18 + 0.008 * t, yc, yc + 0.18 - 0.008 * t)])
    k.sheet(rangs, "lib_ceramic")
    # robinet à col de cygne, levier sur le côté
    x, y = 0.0, 0.203
    k.lathe([(0, 0), (0.028, 0), (0.028, 0.004), (0.022, 0.009), (0.02, 0.012), (0.02, 0.068), (0.016, 0.075), (0, 0.075)], (x, y, zh), "lib_chrome", 20)
    k.tube([(x, y, zh + 0.07), (x, y, zh + 0.2), (x, y - 0.012, zh + 0.255), (x, y - 0.05, zh + 0.293), (x, y - 0.1, zh + 0.298), (x, y - 0.145, zh + 0.27), (x, y - 0.162, zh + 0.222), (x, y - 0.163, zh + 0.195)], 0.0105, "lib_chrome", seg=12, smooth=0.022)
    k.cyl(0.0132, 0.0132, 0.02, (x, y - 0.163, zh + 0.18), "lib_chrome", seg=14)
    k.cyl(0.0115, 0.0105, 0.034, (x + 0.012, y, zh + 0.045), "lib_chrome", seg=12, rot=(0, 90, 0))
    k.taper([(x + 0.04, y, zh + 0.045), (x + 0.047, y - 0.004, zh + 0.075), (x + 0.06, y - 0.008, zh + 0.118)], 0.0058, 0.0044, "lib_chrome", seg=8, step=0.03)
    # cube de savon, brosse, torchon à cheval sur le bord
    k.box((0.064, 0.06, 0.05), (-0.17, 0.202, zh), "lib_accent", r=0.006, rot=(0, 0, 12), color="#b7a56d")
    k.box((0.042, 0.038, 0.001), (-0.17, 0.202, zh + 0.0498), "lib_accent", r=0, rot=(0, 0, 12), color="#a3925c")
    k.loft([at_z(oval(a, b, 16, 2.6), z, 0.18, 0.203) for a, b, z in ((0.128, 0.046, zh + 0.02), (0.132, 0.05, zh + 0.024), (0.132, 0.05, zh + 0.034), (0.118, 0.04, zh + 0.041))], "lib_accent", color="#b98d5d")
    k.strands([[(0.18 + dx, 0.203 + dy, zh + 0.021), (0.18 + dx * 1.05, 0.203 + dy * 1.15, zh + 0.0005)] for dx in [-0.05 + 0.0125 * i for i in range(9)] for dy in (-0.013, 0, 0.013)], 0.0052, "lib_accent", seg=4, color="#e9dcb9", caps=True)
    k.hung(0.2, 0.2, 0.075, (-0.13, -0.2345, zh - 0.0168), "lib_linen", bar=0.0178, thick=0.005, wave=0.0035, color="#f3ead8", nx=7, bands=((0.02, 0.034, "#b0604a"), (0.044, 0.05, "#b0604a")))
    k.surface(zh)


# --------------------------------------------------------------------------- repassage

def ogive(l: float, w: float, nez: float, coin: float, n: int = 10, p: float = 1.7, q: float = 0.62) -> list:
    """Contour (x, y) d'une planche ou d'une semelle de fer : pointe arrondie vers -X sur la longueur nez, talon droit aux coins arrondis."""
    a, b = l / 2, w / 2
    x0, x1 = a - coin, nez - a
    haut = [(x0 + coin * math.cos(t), b - coin + coin * math.sin(t)) for t in (math.pi / 6 * i for i in range(4))]
    haut += [(x0 + (x1 - x0) * i / 5, b) for i in range(1, 6)]
    haut += [(x1 - nez * u, b * max(0.0, 1 - u ** p) ** q) for u in (math.sin(math.pi / 2 * i / n) for i in range(1, n + 1))]
    return haut + [(x, -y) for x, y in haut[-2::-1]]


def rentre(c: list, e: float) -> list:
    """Contour ramené de e vers l'intérieur, chaque axe à son échelle."""
    a, b = max(x for x, _ in c), max(y for _, y in c)
    return [(x * (1 - e / a), y * (1 - e / b)) for x, y in c]


def fer(k: Kit, at: tuple, cap: float = 0.0) -> None:
    """Fer à vapeur, pointe vers -X : semelle inox, jupe colorée, coque blanche, poignée fermée et molette."""
    debut, c = len(k.parts), ogive(0.262, 0.116, 0.17, 0.02, 8, 2.0, 0.7)

    def rang(e: float, z: float, dx: float = 0.0) -> list:
        return at_z(rentre(c, e), z, dx)
    k.loft([rang(0.003, 0), rang(0, 0.0015), rang(0, 0.006), rang(0.002, 0.0075)], "lib_steel")
    k.loft([rang(0.003, 0.0076), rang(-0.001, 0.01), rang(-0.001, 0.022), rang(0.005, 0.034, 0.003)], "lib_plastic", color="#6d8ba0")
    k.loft([rang(0.006, 0.0342, 0.003), rang(0.012, 0.047, 0.006), rang(0.024, 0.058, 0.01), rang(0.036, 0.063, 0.013)], "lib_plastic", soft=True)
    k.sweep([(0.098, 0, 0.05), (0.112, 0, 0.082), (0.1, 0, 0.113), (0.045, 0, 0.127), (-0.025, 0, 0.12), (-0.062, 0, 0.094), (-0.066, 0, 0.052)], (0.023, 0.034), "lib_plastic", up=(0, 1, 0), corner=0.0105, smooth=0.022)
    k.sweep([(0.088, 0, 0.1205), (0.045, 0, 0.1295), (-0.018, 0, 0.1235)], (0.02, 0.0356), "lib_plastic_dark", up=(0, 1, 0), corner=0.009, smooth=0.022)
    k.cyl(0.018, 0.0165, 0.008, (0.016, 0, 0.0625), "lib_plastic_dark", seg=16)
    k.cyl(0.0075, 0.006, 0.05, (0.098, 0, 0.1), "lib_plastic_dark", seg=8, rot=(0, 62, 0))
    k.group(debut, at, (0, 0, cap))


@piece("planche_repasser", "Planche à repasser et fer", "utility", "utility", variants=HOUSSES,
       tags=["planche à repasser", "table à repasser", "repassage", "fer à repasser", "linge", "buanderie", "chambre"])
def planche_repasser(k: Kit) -> None:
    blanc, noir, h, c = "lib_plastic", "lib_plastic_dark", 0.9, ogive(1.22, 0.38, 0.52, 0.045)

    def rang(e: float, z: float) -> list:
        return at_z(rentre(c, e), h + z)
    housse = k.loft([rang(0.05, -0.027), rang(0.016, -0.0295), rang(0.003, -0.024), rang(0, -0.015), rang(0.003, -0.006), rang(0.013, -0.001), rang(0.05, 0.001), rang(0.1, 0.0025), rang(0.15, 0.003)],
                    "tint_stripe", soft=True, grain=0)
    k.rumple(housse, 0.0018, 0.07)
    k.loft([rang(0.03, -0.036), rang(0.027, -0.034), rang(0.027, -0.0268)], noir)

    def pied(x0: float, x1: float, y: float, barre: float) -> None:
        """Deux tubes en biais, traverse en haut, barre au sol à bouts de caoutchouc."""
        for s in (-1, 1):
            k.tube([(x0, s * y, h - 0.045), (x1, s * y, 0.015)], 0.011, blanc, seg=10)
            k.cyl(0.0138, 0.0138, 0.05, (x1, s * barre + (0.003 if s > 0 else 0.047), 0.0138), noir, seg=12, rot=FACE, bevel=0.003)
        k.tube([(x0, -y - 0.012, h - 0.045), (x0, y + 0.012, h - 0.045)], 0.009, blanc, seg=8)
        k.tube([(x1, -barre, 0.0138), (x1, barre, 0.0138)], 0.0115, blanc, seg=10)
    pied(0.33, -0.37, 0.05, 0.2)
    pied(-0.24, 0.4, 0.078, 0.17)
    k.cyl(0.006, 0.006, 0.18, (0.0325, 0.09, 0.49), "lib_steel", seg=10, rot=FACE)
    for s in (-1, 1):                                        # rails de réglage sous le plateau, manette de blocage
        k.box((0.62, 0.012, 0.014), (0.02, s * 0.032, h - 0.05), blanc, r=0.002, seg=1)
    k.box((0.1, 0.02, 0.007), (0.5, -0.12, h - 0.047), noir, r=0.0025, seg=1, rot=(0, 0, -12))
    # repose-fer, fer et son cordon
    k.tube([(0.54, -0.115, h - 0.03), (0.835, -0.115, h - 0.03), (0.865, -0.103, h - 0.03), (0.877, -0.075, h - 0.03), (0.877, 0.075, h - 0.03), (0.865, 0.103, h - 0.03), (0.835, 0.115, h - 0.03), (0.54, 0.115, h - 0.03)], 0.0065, blanc, seg=8)
    k.box((0.262, 0.226, 0.003), (0.74, 0, h - 0.027), "lib_steel", r=0.001, seg=1)
    for y in (-0.062, 0, 0.062):
        k.box((0.225, 0.014, 0.0045), (0.74, y, h - 0.0242), noir, r=0.0015, seg=1)
    fer(k, (0.742, 0, h - 0.0197))
    k.tube([(0.86, 0, h + 0.095), (0.905, 0.012, h + 0.1), (0.945, 0.03, h + 0.055), (0.962, 0.05, h - 0.05), (0.94, 0.065, h - 0.2), (0.88, 0.08, h - 0.31), (0.815, 0.09, h - 0.3), (0.78, 0.098, h - 0.17), (0.768, 0.1, h - 0.045)], 0.0032, noir, seg=5, smooth=0.022)
    k.cyl(0.011, 0.009, 0.03, (0.768, 0.1, h - 0.058), noir, seg=10)
    # torchon à moitié repassé : à plat sur la housse, il retombe devant avec ses plis
    ligne = [(0.125, 0.004), (0.06, 0.0052), (-0.01, 0.0058), (-0.08, 0.005), (-0.14, 0.0036), (-0.174, 0.0006), (-0.192, -0.009), (-0.1965, -0.028), (-0.1985, -0.07), (-0.2, -0.115), (-0.201, -0.15), (-0.2014, -0.16), (-0.2018, -0.172), (-0.202, -0.186), (-0.2025, -0.205)]
    rangs, nx = [], 10
    for y, z in ligne:
        chute = min(1.0, max(0.0, -z) / 0.14)
        rangs.append([(0.13 + 0.4 * (1 - 0.03 * chute) * (i / nx - 0.5), y - 0.007 * chute * (1 + math.sin(i * 1.25 + 0.6)) - 0.004 * chute * math.sin(i * 2.6), h + z + 0.0025 * chute * math.sin(i * 0.9)) for i in range(nx + 1)])
    torchon = k.sheet(rangs, "lib_linen", thick=0.0026, color="#f4efe2")
    teindre(torchon, nx, (10, 12), "#c0694f")
    k.surface(h)


# --------------------------------------------------------------------------- séchage

def chaussette(k: Kit, x: float, y: float, z: float, color: str, bord: str, sens: int = 1) -> None:
    """Chaussette pendue par le bord-côte, pied tourné vers sens × X ; z = le fil. Sa pince est posée dessus."""
    c = [(-0.041, 0), (-0.04, -0.09), (-0.045, -0.14), (-0.036, -0.176), (-0.008, -0.192), (0.05, -0.203), (0.102, -0.216), (0.124, -0.205), (0.127, -0.18), (0.108, -0.158), (0.066, -0.142), (0.045, -0.115), (0.04, -0.07), (0.041, 0)]
    o = k.prism([(sens * px, py) for px, py in c][::sens], 0.011, (x, y + 0.0055, z + 0.012), "lib_accent", r=0.0045, rot=FACE, color=color)
    k.rumple(o, 0.004, 0.05)
    k.box((0.086, 0.0135, 0.03), (x, y, z - 0.017), "lib_accent", r=0.004, seg=1, color=bord)
    pince(k, (x - 0.012 * sens, y, z - 0.02))


@piece("etendoir", "Étendoir et son linge", "utility", "utility", variants=FILS,
       tags=["étendoir", "séchoir à linge", "tancarville", "séchage", "linge", "pliant", "buanderie", "salle de bain", "terrasse"])
def etendoir(k: Kit) -> None:
    m, h, xc, yb, pente = "tint_lacquer", 0.92, 0.46, 0.27, math.tan(math.radians(6))
    fils = [[(-xc, y, h), (xc, y, h)] for y in [-0.216 + 0.054 * i for i in range(9)]]
    for s in (-1, 1):
        k.tube([(-xc, s * yb, h), (xc, s * yb, h)], 0.0085, m, seg=8)
        k.tube([(s * xc, -yb, h), (s * xc, yb, h)], 0.0085, m, seg=8)

        def aile(dx: float, y: float) -> tuple:             # point d'une aile, à dx de sa charnière : elle remonte un peu vers le bout
            return (s * (xc + dx), y, h + dx * pente)
        ya = yb - 0.004
        k.tube([aile(dx, y) for dx, y in ((0.012, -ya), (0.335, -ya), (0.378, -ya + 0.014), (0.396, -ya + 0.055), (0.396, ya - 0.055), (0.378, ya - 0.014), (0.335, ya), (0.012, ya))], 0.0075, m, seg=8)
        fils += [[aile(0, y), aile(0.396, y)] for y in [-0.216 + 0.054 * i for i in range(9)]]
        for y in (-ya, ya):
            k.tube([aile(0.2, y), (s * 0.222, y * 0.94, 0.72)], 0.0032, m, seg=6)
        # pied en U : montants en biais, barre au sol, patins
        y, bas = 0.252 if s > 0 else 0.229, -s * 0.44
        k.tube([(s * (xc - 0.05), -y, h - 0.004), (bas + s * 0.02, -y, 0.034), (bas, -y + 0.022, 0.0125), (bas, y - 0.022, 0.0125), (bas + s * 0.02, y, 0.034), (s * (xc - 0.05), y, h - 0.004)], 0.0095, m, seg=8)
        for q in (-1, 1):
            k.box((0.028, 0.034, 0.024), (bas, q * (y - 0.05), 0), "lib_rubber", r=0.005, seg=1)
            k.cyl(0.0055, 0.0055, 0.042, (0, q * 0.24 + 0.021, 0.478), "lib_rubber", seg=8, rot=FACE)
    k.strands(fils, 0.0017, m, seg=4)
    k.hung(0.38, 0.5, 0.42, (-0.215, -0.162, h), "lib_terry", bar=0.002, thick=0.0075, wave=0.011, color="#cb9074", nx=8, bands=((0.045, 0.062, "#f0e3d2"), (0.078, 0.086, "#f0e3d2")))
    k.hung(0.34, 0.36, 0.31, (0.225, -0.108, h), "lib_linen", bar=0.002, thick=0.0035, wave=0.01, color="#f1e9d8", nx=7, bands=((0.03, 0.05, "#6f8b9b"), (0.062, 0.069, "#6f8b9b")))
    k.hung(0.76, 0.63, 0.57, (0.02, 0.054, h), "lib_cotton", bar=0.002, thick=0.0035, wave=0.014, color="#f5f2ea", nx=11)
    for x, y, color in ((0.56, -0.162, "#a3b29b"), (0.735, -0.108, "#ece3d1")):
        k.hung(0.145, 0.165, 0.14, (x, y, h + (x - xc) * pente), "lib_terry", bar=0.002, thick=0.006, wave=0.005, color=color, nx=4, rot=(0, -6, 0))
    for x, y, color, bord, sens in ((-0.545, -0.216, "#5d7486", "#e8e2d4", 1), (-0.665, -0.162, "#5d7486", "#e8e2d4", 1), (-0.77, -0.216, "#d9b56a", "#c49a4c", 1)):
        chaussette(k, x, y, h - (x + xc) * pente, color, bord, sens)


# --------------------------------------------------------------------------- ménage

@piece("aspirateur_balai", "Aspirateur balai mural", "utility", "utility", mount="wall", mount_height=0.06, variants=TUBES,
       tags=["aspirateur", "aspirateur balai", "sans fil", "ménage", "support mural", "buanderie", "entrée", "cuisine", "placard"])
def aspirateur_balai(k: Kit) -> None:
    n, y, zb, zm = "lib_plastic_dark", -0.09, 0.845, 0.985
    # brosse motorisée : capot, rouleau de velours, roulettes, rotule
    k.loft([at_z(rounded_rect(a, b, c, 4), z, 0, yy) for a, b, c, z, yy in ((0.236, 0.088, 0.02, 0.008, -0.1), (0.25, 0.1, 0.024, 0.014, -0.1), (0.25, 0.1, 0.024, 0.036, -0.1), (0.238, 0.086, 0.024, 0.053, -0.098), (0.19, 0.046, 0.02, 0.063, -0.092))], n, soft=True)
    k.cyl(0.0235, 0.0235, 0.224, (-0.112, -0.136, 0.0242), "lib_accent", seg=16, rot=(0, 90, 0), color="#9aa6ae")
    for s in (-1, 1):
        k.box((0.012, 0.05, 0.044), (s * 0.119, -0.133, 0.004), n, r=0.005, seg=1)
        k.cyl(0.012, 0.012, 0.014, (s * 0.075 - 0.007, -0.058, 0.012), "lib_steel", seg=12, rot=(0, 90, 0))
    k.cyl(0.0185, 0.0185, 0.06, (-0.03, y, 0.068), n, seg=16, rot=(0, 90, 0), bevel=0.003)
    k.lathe([(0, 0), (0.0205, 0), (0.0195, 0.025), (0.0215, 0.05), (0.0215, 0.09), (0.019, 0.094), (0, 0.094)], (0, y, 0.07), n, 18)
    # tube et raccords, avec leurs boutons
    k.cyl(0.0172, 0.0172, 0.63, (0, y, 0.15), "tint_lacquer", seg=20)
    k.lathe([(0, 0), (0.0205, 0), (0.0215, 0.003), (0.0215, 0.045), (0.03, 0.062), (0.046, 0.074), (0.0515, 0.08), (0.0515, 0.092), (0, 0.092)], (0, y, zb - 0.084), n, 24)
    for z in (0.135, zb - 0.06):
        k.box((0.012, 0.006, 0.022), (0, y - 0.0215, z), "lib_accent", r=0.002, seg=1, color="#c9503c")
    # bac transparent, cyclone, un peu de poussière
    k.lathe([(0.05, 0), (0.0505, 0.01), (0.0505, zm - zb - 0.012), (0.05, zm - zb)], (0, y, zb + 0.006), "lib_glass", 28)
    k.lathe([(0, 0.012), (0.018, 0.012), (0.03, 0.05), (0.034, zm - zb + 0.004), (0, zm - zb + 0.004)], (0, y, zb), "lib_steel", 20)
    for i in range(10):
        a = math.tau * i / 10
        k.box((0.0022, 0.007, 0.07), (0.036 * math.cos(a), y + 0.036 * math.sin(a), zb + 0.062), n, r=0, rot=(0, 0, math.degrees(a) + 90))
    k.rumple(k.sphere(0.034, (0.006, y - 0.004, zb + 0.006), "lib_accent", scale=(1.15, 1.1, 0.5), sub=2, color="#938a7e"), 0.018, 0.02)
    # bloc moteur, poignée pistolet, batterie
    k.lathe([(0, 0), (0.0535, 0), (0.0555, 0.003), (0.0555, 0.016), (0.0535, 0.018), (0, 0.018)], (0, y, zm), "lib_steel", 28)
    k.lathe([(0, 0.016), (0.0545, 0.016), (0.0548, 0.1), (0.052, 0.114), (0.045, 0.12), (0, 0.12)], (0, y, zm), "tint_lacquer", 28)
    k.lathe([(0, 0), (0.041, 0), (0.041, 0.006), (0.036, 0.011), (0, 0.012)], (0, y, zm + 0.119), n, 24)
    pastilles(k, [(q * math.cos(math.tau * i / 12), q * math.sin(math.tau * i / 12)) for q in (0.018, 0.028) for i in range(12)], 0.0026, "lib_steel", (0, y, zm + 0.1316))
    k.sweep([(0, y - 0.04, zm + 0.092), (0, y - 0.078, zm + 0.1), (0, y - 0.103, zm + 0.078), (0, y - 0.109, zm + 0.03), (0, y - 0.102, zm - 0.025), (0, y - 0.092, zm - 0.06)], (0.027, 0.031), n, up=(1, 0, 0), corner=0.011, smooth=0.022)
    k.box((0.052, 0.074, 0.042), (0, y - 0.088, zm - 0.098), n, r=0.009, seg=2)
    k.box((0.03, 0.05, 0.024), (0, y - 0.055, zm - 0.092), n, r=0.004, seg=1)
    k.box((0.012, 0.014, 0.03), (0, y - 0.09, zm + 0.034), "lib_accent", r=0.004, seg=1, rot=(-6, 0, 0), color="#c9503c")
    # station de charge, câble le long du mur, deux embouts rangés
    k.box((0.088, 0.013, 0.3), (0, -0.0065, zm - 0.14), n, r=0.005, seg=2)
    k.box((0.232, 0.011, 0.034), (0, -0.0055, zm - 0.035), n, r=0.004, seg=1)
    for s in (-1, 1):
        k.box((0.011, 0.045, 0.06), (s * 0.036, -0.03, zm + 0.03), n, r=0.003, seg=1)
        k.cyl(0.0215, 0.0215, 0.03, (s * 0.097, -0.031, zm - 0.033), n, seg=16, bevel=0.002)
    k.tube([(0.03, -0.008, zm - 0.135), (0.033, -0.005, 0.6), (0.04, -0.0045, 0.3), (0.047, -0.005, 0.02)], 0.0027, n, seg=5, smooth=0.09)
    k.loft([at_z(oval(a, b, 16, p), z, -0.097, -0.031) for a, b, p, z in ((0.05, 0.011, 4, 0.735), (0.05, 0.013, 4, 0.76), (0.042, 0.02, 3, 0.85), (0.034, 0.032, 2, 0.93), (0.034, 0.034, 2, zm + 0.004))], n, soft=True)
    k.loft([at_z(oval(a, b, 16, p), z, 0.097, -0.031) for a, b, p, z in ((0.058, 0.034, 5, 0.856), (0.062, 0.038, 5, 0.86), (0.06, 0.036, 4, 0.876), (0.036, 0.034, 2, 0.905), (0.034, 0.034, 2, zm + 0.004))], n, soft=True)
    k.strands([[(0.097 + dx, -0.031 + dy, 0.858), (0.097 + dx * 1.1, -0.031 + dy * 1.12, 0.834)] for dx in (-0.022, -0.011, 0, 0.011, 0.022) for dy in (-0.012, 0, 0.012)], 0.0044, "lib_accent", seg=4, color="#4a4d50", caps=True)


@piece("seau_serpillere", "Seau, essoreur et serpillère", "utility", "utility", variants=SEAUX,
       tags=["seau", "serpillère", "balai", "ménage", "nettoyage", "essoreur", "buanderie", "garage", "cuisine"])
def seau_serpillere(k: Kit) -> None:
    m, gris, n, xe = "tint_plastic", "#dcdedb", 40, 0.078

    def tour(q: float, z: float, bec: float = 0.0, e: float = 0.0) -> list:
        """Tranche du seau : ovale réduit de q puis de e, bec verseur poussé vers -X et relevé."""
        out = []
        for i in range(n):
            a = math.tau * i / n
            b = bec * math.exp(-((a - math.pi) / 0.3) ** 2)
            out.append(((0.18 * q - e + b) * math.cos(a), (0.135 * q - e) * math.sin(a), z + 0.3 * b))
        return out
    k.loft([tour(0.75, 0.003), tour(0.77, 0), tour(0.785, 0.004), tour(0.86, 0.1), tour(0.93, 0.2, 0.006), tour(0.965, 0.26, 0.018), tour(1.005, 0.2625, 0.022), tour(1.015, 0.269, 0.024), tour(1.005, 0.276, 0.024), tour(0.975, 0.276, 0.022, 0.001),
            tour(0.955, 0.262, 0.018, 0.003), tour(0.925, 0.2, 0.006, 0.0035), tour(0.855, 0.1, 0, 0.0035), tour(0.78, 0.006, 0, 0.0035)], m)
    k.loft([tour(0.885, 0.146, 0, 0.003), tour(0.89, 0.15, 0, 0.003)], "lib_ceramic", color="#b5cfd0")           # eau savonneuse, mousse au bord
    for i in range(16):
        a, q = math.pi * (0.55 + 0.9 * i / 15) + k.rng.uniform(-0.05, 0.05), k.rng.uniform(0.62, 0.82)
        r = k.rng.uniform(0.006, 0.013)
        k.sphere(r, (0.18 * q * math.cos(a), 0.135 * q * math.sin(a), 0.147), "lib_ceramic", scale=(1, 1, 0.75), sub=1, color="#f2f6f5")
    # essoreur : platine posée sur le bord droit, collerette, panier à claire-voie
    bord = [(0.182 * math.cos(a), 0.137 * math.sin(a)) for a in (math.radians(-96 + 12 * i) for i in range(17))]
    k.holes(bord, [[(xe + 0.082 * math.cos(math.tau * i / 24), 0.082 * math.sin(math.tau * i / 24)) for i in range(24)]], 0.006, (0, 0, 0.2752), "lib_plastic", r=0.0015, color=gris)
    k.lathe([(0.0815, 0), (0.0885, 0), (0.09, 0.008), (0.0885, 0.012), (0.083, 0.012), (0.0815, 0.006), (0.0815, 0)], (xe, 0, 0.2808), "lib_plastic", 24, color=gris)
    k.strands([[(xe + r * math.cos(a), r * math.sin(a), z) for r, z in ((0.082, 0.278), (0.075, 0.22), (0.062, 0.157))] for a in (math.tau * i / 18 for i in range(18))], 0.0042, "lib_plastic", seg=4, color=gris)
    k.cyl(0.066, 0.066, 0.005, (xe, 0, 0.153), "lib_plastic", seg=18, color=gris)
    # serpillère à franges, tête serrée dans l'essoreur, manche un peu penché
    debut, franges = len(k.parts), []
    for i in range(34):
        a, q = math.tau * i / 34 + k.rng.uniform(-0.05, 0.05), k.rng.uniform(0.9, 1.04)
        franges.append([(q * r * math.cos(a), q * r * math.sin(a), z) for r, z in ((0.014, 0.088), (0.043, 0.079), (0.066, 0.045), (0.066, 0), (0.05, -0.05))])
    for a in (-55, -18, 12, 47, 68):                         # quelques mèches passées par-dessus la collerette
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        franges.append([(r * c, r * s, z) for r, z in ((0.014, 0.086), (0.05, 0.089), (0.086, 0.072), (0.103, 0.056), (0.109, 0.048))])
    k.strands(franges[::2], (0.0042, 0.0058), "lib_cotton", seg=5, color="#ece6d8")
    k.strands(franges[1::2], (0.0042, 0.0058), "lib_cotton", seg=5, color="#d9d5c8")
    k.lathe([(0, 0.066), (0.032, 0.066), (0.037, 0.074), (0.034, 0.09), (0.019, 0.113), (0.0165, 0.165), (0.0145, 0.17), (0, 0.17)], (0, 0, 0), m, 20)
    k.cyl(0.0108, 0.0108, 0.95, (0, 0, 0.16), "lib_steel", seg=14)
    k.lathe([(0, 0), (0.0128, 0), (0.0135, 0.004), (0.0135, 0.05), (0.0126, 0.06), (0.0135, 0.07), (0.0135, 0.115), (0.009, 0.126), (0, 0.128)], (0, 0, 1.01), m, 14)
    k.group(debut, (xe, 0, 0.238), (-3.5, 4, 0))
    # anse retombée côté bec, un peu bombée : elle passe devant le chiffon microfibre pendu au bord
    arc = [(-0.206 * math.cos(math.radians(a)), 0.1445 * math.sin(math.radians(a)) + 0.02 * math.sin(math.radians(2 * a)), 0.25 - 0.045 * math.cos(math.radians(a))) for a in range(-90, 91, 12)]
    k.tube(arc, 0.0027, "lib_steel", seg=6)
    k.tube([p for p, a in zip(arc, range(-90, 91, 12)) if abs(a) < 26], 0.0082, "lib_plastic", seg=8, color=gris)
    for s in (-1, 1):                                        # tourillons de l'anse, moulés dans la paroi
        k.cyl(0.0115, 0.0105, 0.02, (0, s * 0.128, 0.25), m, seg=12, rot=(-90 * s, 0, 0))
    k.hung(0.13, 0.125, 0.07, (-0.088, -0.1135, 0.2675), "lib_terry", bar=0.0098, thick=0.0035, wave=0.004, color="#e4bf55", nx=6, rot=(0, 0, -22))


@piece("porte_balais", "Porte-balais mural", "utility", "utility", mount="wall", mount_height=0.12, variants=BOIS, styles=["scandinave", "classique", "industriel"],
       tags=["porte-balais", "balai", "pelle", "balayette", "ménage", "rangement", "mur", "buanderie", "garage", "placard"])
def porte_balais(k: Kit) -> None:
    b, n, zr, crin = "tint_oak", "lib_metal_black", 1.18, "lib_fiber"
    k.box((0.56, 0.02, 0.078), (0, -0.01, zr), b, r=0.003, grain=0)
    pastilles(k, [(s * 0.255, 0) for s in (-1, 1)], 0.0052, "lib_steel", (0, -0.0205, zr + 0.039), FACE, n=10)
    # balai : manche rond, bloc cintré, trois rangs de crin
    x, y = -0.145, -0.055
    k.tube([(x, y, 0.12), (x, y, 1.345), (x, y, 1.355), (x, y, 1.36)], [0.0118, 0.0118, 0.0095, 0.005], b, seg=12)
    k.lathe([(0, 0), (0.0195, 0), (0.0185, 0.03), (0.0145, 0.045), (0, 0.045)], (x, y, 0.126), b, 16)
    k.loft([at_z(rounded_rect(a, c, 0.02, 4), z, x, y) for a, c, z in ((0.276, 0.044, 0.095), (0.282, 0.05, 0.099), (0.282, 0.05, 0.12), (0.26, 0.042, 0.13), (0.16, 0.034, 0.138))], b, grain=0)
    for dy, color in ((-0.0155, "#c7a26c"), (0, "#5a4433"), (0.0155, "#c7a26c")):
        k.strands([[(x + dx, y + dy, 0.098), (x + dx * 1.04, y + dy * 1.25, 0.05), (x + dx * 1.1, y + dy * 1.75, k.rng.uniform(0, 0.004))] for dx in [-0.1275 + 0.015 * i for i in range(18)]], (0.0062, 0.0088), crin, seg=4, color=color)
    # pince à ressort qui tient le manche
    arc = [math.radians(-42 + 264 * i / 11) for i in range(12)]
    k.sheet([[(x + 0.0132 * math.cos(a), y + 0.0132 * math.sin(a), z) for a in arc] for z in (zr + 0.053, zr + 0.025)], n, thick=0.0018)
    k.box((0.016, 0.022, 0.026), (x, -0.0305, zr + 0.026), n, r=0.002, seg=1)
    # chevilles inclinées pour la pelle et la balayette
    for px in (0.07, 0.215):
        k.cyl(0.0062, 0.0058, 0.05, (px, -0.017, zr + 0.032), b, seg=10, rot=(78, 0, 0), bevel=0.002)
    # pelle en tôle : fond, joues en biais, dos cintré, capot, manche plat
    px, z0, l, h = 0.07, 0.86, 0.22, 0.2
    ep = 0.0022
    k.extrude([(-0.004, z0), (-0.004 - ep, z0), (-0.004 - ep, z0 + h), (-0.004, z0 + h)], l, (px, 0, 0), n)
    for s in (-1, 1):
        k.extrude([(-0.004, z0 + 0.004), (-0.012, z0 + 0.004), (-0.062, z0 + h * 0.8), (-0.064, z0 + h), (-0.004, z0 + h)], ep, (px + s * (l - ep) / 2, 0, 0), n)
    k.extrude([(-0.004, z0 + h - ep), (-0.066, z0 + h - ep), (-0.066, z0 + h * 0.74), (-0.0682, z0 + h * 0.74), (-0.0682, z0 + h), (-0.004, z0 + h)], l + 0.002, (px, 0, 0), n)
    k.extrude([(-0.0035, z0 - 0.007), (-0.0075, z0 - 0.007), (-0.0085, z0 + 0.009), (-0.0035, z0 + 0.009)], l + 0.003, (px, 0, 0), "lib_rubber")
    k.sweep([(px, -0.036, z0 + h - 0.004), (px, -0.036, z0 + h + 0.03), (px, -0.034, z0 + h + 0.115)], (0.026, 0.011), b, up=(0, 1, 0), corner=0.005, tip=0.004)
    k.tube([(px + 0.0125 * math.sin(a), -0.036 + 0.004 * math.cos(a), z0 + h + 0.128 + 0.021 * math.cos(a)) for a in (math.tau * i / 12 for i in range(12))], 0.0017, "lib_leather", seg=5, closed=True)
    # balayette : manche galbé, crin sur le côté
    px, z0, yb = 0.2, 0.93, -0.03
    k.loft([at_z(oval(a, c, 14), z0 + z, px + dx, yb) for a, c, z, dx in ((0.018, 0.018, 0, 0.002), (0.028, 0.03, 0.006, 0), (0.03, 0.032, 0.02, 0), (0.03, 0.032, 0.13, 0), (0.026, 0.028, 0.146, 0.001), (0.019, 0.019, 0.165, 0.004), (0.022, 0.021, 0.21, 0.004), (0.023, 0.021, 0.25, 0.003), (0.014, 0.013, 0.268, 0.004))], b, grain=2)
    for dy, color in ((-0.0095, "#c7a26c"), (0, "#5a4433"), (0.0095, "#c7a26c")):
        k.strands([[(px + 0.011, yb + dy, z0 + dz), (px + 0.045, yb + dy * 1.2, z0 + 0.066 + (dz - 0.066) * 1.04), (px + k.rng.uniform(0.071, 0.075), yb + dy * 1.5, z0 + 0.066 + (dz - 0.066) * 1.1)] for dz in [0.012 + 0.0135 * i for i in range(9)]], (0.0058, 0.0078), crin, seg=4, color=color)
    k.tube([(px + 0.004 + 0.012 * math.sin(a) + 0.0055 * (1 + math.cos(a)), yb - 0.002, z0 + 0.274 + 0.014 * math.cos(a)) for a in (math.tau * i / 12 for i in range(12))], 0.0016, "lib_leather", seg=5, closed=True)
