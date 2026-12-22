"""Cuisine, fin : ce qui pend au mur ou au plafond et ce qui se pose au sol. Torchons, couteaux, légumes, poubelle, casseroles.

Emplacement « decor » et non « kitchen_wall » : ces objets se placent où l'on veut, sans s'aligner sur les meubles hauts, et gardent leur
couleur quand une ambiance repeint les façades. Le cuivre est du laiton (lib_brass) rosi par la couleur de sommet.
"""
import math

from kit import at_z, oval, piece, rounded_rect, smooth_path
from pieces.cuisine_objets import feuille, melange
from pieces.cuisine2_objets import EMAIL, TOILES, bulbe
from pieces.luminaires import peau
from pieces.rangements import BOIS
from pieces.repas import tourne

CUIVRE, ECRU = "#f0c1f1", "#f1eadb"
ESSE = [(-0.0085, -0.004), (-0.0075, 0.0055), (0, 0.0095), (0.0075, 0.0055), (0.0085, -0.004), (0.004, -0.016), (-0.004, -0.028), (-0.0085, -0.039), (-0.006, -0.048), (0.001, -0.0515), (0.008, -0.047), (0.009, -0.039)]


def crochet(k, x, y, z, cap=0.0, mat="lib_steel", q=1.0):
    """Crochet en S passé sur une barre d'axe (x, y, z), dessiné dans le plan YZ puis tourné de cap. Ce qu'on y pend tient à z - 0,05 q."""
    debut = len(k.parts)
    k.tube([(0, u * q, v * q) for u, v in ESSE], 0.0017, mat, seg=4)
    k.group(debut, (x, y, z), (0, 0, cap))


# --------------------------------------------------------------------------- au mur

def torchon(k, x, w, avant, arriere, barre, mat, color=None, rayures=(), liteaux=(), fil="lib_cotton", ton=None, onde=0.0042, nx=12):
    """Torchon plié à cheval sur une barre le long de X, barre = (y, z). rayures = (bas, haut) comptés depuis l'ourlet, liteaux = (gauche, droite)
    dans la largeur : tissés dans la matière `fil`, à 0,8 mm du tissu."""
    (y0, z0), rb, ph, f = barre, 0.0088, k.rng.uniform(0, 6), k.rng.uniform(1.7, 2.3) * math.pi / w
    us = sorted({*(w * (i / nx - 0.5) for i in range(nx + 1)), *(u for b in liteaux for u in b)})

    def rang(y, z, cote, colonnes):
        chute, points = min(1, max(0, -z) / 0.2), []
        for u in colonnes:
            bosse = math.sin(2 * f * u + ph) + 0.5 * math.sin(5.1 * f * u + 2 * ph)
            points.append((x + u * (1 - 0.03 * chute), y0 + y - cote * onde * chute * (0.8 + bosse), z0 + z + 0.004 * chute * math.sin(f * u + ph)))
        return points

    def chemin(r):
        return [(-r, avant * (i / 8 - 1), 1) for i in range(8)] + [(-r * math.cos(math.pi * i / 6), r * math.sin(math.pi * i / 6), 0) for i in range(7)] + [(r, -arriere * i / 5, -0.7) for i in range(1, 6)]
    k.sheet([rang(*p, us) for p in chemin(rb)], mat, thick=0.0026, color=color)
    for a, b in liteaux:
        k.sheet([rang(*p, [u for u in us if a <= u <= b]) for p in chemin(rb + 0.0008)], fil, color=ton)
    for a, b in rayures:
        k.sheet([rang(-rb - 0.0008, z - avant, 1, us) for z in (a, b)], fil, color=ton)


def gant(k, at, cap, mat="tint_cotton"):
    """Gant de four pendu par sa bride, matelassé : une couture en creux toutes les trois mailles. at = sommet de la bride."""
    debut, n, tours = len(k.parts), 36, []
    profil = smooth_path([(0.068, 0.014, 0), (0.071, 0.0165, -0.03), (0.072, 0.02, -0.09), (0.071, 0.0215, -0.15), (0.063, 0.019, -0.2), (0.046, 0.0145, -0.236), (0.022, 0.008, -0.256), (0.004, 0.002, -0.261)], 0.0112)
    for j, p in enumerate(profil):
        tour = []
        for i, (u, v) in enumerate(oval(2 * p.x, 2 * p.y, n, p=2.3)):
            a, b = u / p.x ** 2, v / p.y ** 2                 # direction de la normale
            m = (0.0024 if i % 3 and j % 3 and j > 3 else 0.0) / max(1e-6, math.hypot(a, b))
            tour.append((u + a * m, v + b * m, p.z))
        tours.append(tour)
    k.loft(tours, mat, soft=True)
    pouce = smooth_path([(0.042, -0.084, 0.0185), (0.066, -0.1, 0.0205), (0.085, -0.125, 0.0195), (0.0945, -0.153, 0.0165), (0.0962, -0.17, 0.0108), (0.096, -0.1785, 0.003)], 0.012)      # (x, z, rayon)
    k.tube([(p.x, 0, p.y) for p in pouce], [p.z for p in pouce], mat, seg=14)
    k.loft([at_z(oval(0.1405 + dw, 0.0335 + dw, 36, p=2.3), z) for dw, z in ((0.0045, -0.024), (0.0015, 0.0015), (-0.0065, 0.0028), (-0.0105, -0.014))], "lib_cotton", caps=(False, True), color=ECRU)      # biais du poignet, ouvert
    k.tube([(-0.007, 0.012, -0.004), (-0.0085, 0.009, 0.014), (0, 0.002, 0.0255), (0.0085, 0.009, 0.014), (0.007, 0.012, -0.004)], 0.0018, "lib_cotton", seg=6, smooth=0.006, color=ECRU)
    k.group(debut, (0, 0, -0.0255), (0, 0, 0))
    k.group(debut, at, (0, 0, cap))


@piece("torchons", "Barre à torchons et gant de four", "kitchen", "decor", mount="wall", mount_height=0.94, variants=TOILES, styles=["classique", "mediterraneen", "scandinave", "retro"],
       tags=["cuisine", "torchons", "barre", "laiton", "gant de four", "linge", "lin"])
def torchons(k):
    lai, y = "lib_brass", -0.056
    k.tube([(-0.325, y, 0), (0.325, y, 0)], 0.006, lai, seg=12)
    for s in (-1, 1):
        k.sphere(0.0095, (s * 0.328, y, -0.0095), lai, sub=2)
        k.lathe([(0, 0), (0.021, 0), (0.0215, 0.003), (0.017, 0.0062), (0.0082, 0.0088), (0.0062, 0.014), (0.0062, 0.05)], (s * 0.298, 0, 0), lai, 18, rot=(90, 0, 0))
        k.sphere(0.0098, (s * 0.298, y, -0.0098), lai, sub=2)
    torchon(k, -0.17, 0.205, 0.4, 0.33, (y, 0), "tint_cotton", rayures=((0.028, 0.04), (0.048, 0.052), (0.06, 0.064), (0.072, 0.084)), ton=ECRU)
    torchon(k, 0.043, 0.18, 0.365, 0.3, (y, 0), "lib_linen", color="#f3ead8", liteaux=((-0.078, -0.07), (-0.064, -0.061), (0.061, 0.064), (0.07, 0.078)), rayures=((0.03, 0.038), (0.045, 0.048)), fil="tint_cotton", nx=9)
    crochet(k, 0.212, y, 0, mat=lai)
    gant(k, (0.212, y, -0.0495), -9)


def lame(k, profil, long, ep=0.0022, ton="#cdd1d5"):
    """Lame debout, dos à x = 0 et fil vers +X. profil = [(avancée 0-1, dos, fil), …] du talon à la pointe ; le tranchant accroche la lumière."""
    tours = []
    for t, dos, fil in profil:
        q, g, z = ep / 2 * (1 - 0.55 * t), dos + (fil - dos) * 0.55, long * t
        tours.append([(dos, q, z), (dos, -q, z), (g, -q * 0.92, z), (fil, 0, z), (g, q * 0.92, z)])
    return k.paint(k.loft(tours, "lib_steel"), lambda x, y, z: "#ffffff" if abs(y) < 1e-6 else ton)


def couteau(k, x, z, profil, long, q=1.0, penche=0.0, y=-0.0213):
    """Couteau à soie traversante, manche en bas : lame plaquée sur la barre, mitre, plaquettes de noyer, trois rivets. (x, z) = dos de la lame au talon."""
    debut, a = len(k.parts), "lib_steel"
    lame(k, profil, long)
    stations = ((-0.001, 0.0145, 0.0215, 0.0155), (-0.014, 0.0145, 0.0228, 0.018), (-0.04, 0.0153, 0.0258, 0.0192), (-0.066, 0.0145, 0.0242, 0.019), (-0.092, 0.015, 0.0262, 0.0195), (-0.11, 0.0168, 0.0288, 0.0188), (-0.119, 0.0172, 0.0262, 0.0165), (-0.1235, 0.0172, 0.0185, 0.0105))
    k.loft([at_z(oval(w * q, d * q, 16, p=2.6), zz * q, c * q) for zz, c, w, d in stations[::-1]], "lib_walnut", grain=2)
    bord = [((c + w / 2) * q + 0.0006, zz * q) for zz, c, w, _ in stations] + [((c - w / 2) * q - 0.0006, zz * q) for zz, c, w, _ in stations[::-1]]
    k.prism(bord, 0.0022, (0, 0.0011, 0), a, r=0, rot=(90, 0, 0))
    k.loft([at_z(oval(w * q, d * q, 16, p=2.6), zz * q, 0.0145 * q) for zz, w, d in ((-0.0025, 0.0224, 0.0164), (0.003, 0.0216, 0.014), (0.0085, 0.0204, 0.006), (0.0135, 0.0196, 0.0026))], a)
    for zz, c, d in ((-0.03, 0.015, 0.0188), (-0.061, 0.0147, 0.019), (-0.092, 0.015, 0.0195)):
        k.cyl(0.0025 * q, 0.0025 * q, 0.0014, (c * q, -d * q / 2 + 0.0008, zz * q), a, seg=10, bevel=0.0003, rot=(90, 0, 0))
    k.group(debut, (0, 0, 0), (0, penche, 0))
    k.group(debut, (x, y, z))


def ciseaux(k, x, z, y=-0.0215):
    """Ciseaux de cuisine fermés, pointes en haut, anneaux noirs en bas."""
    debut, n = len(k.parts), "lib_plastic_dark"
    for s, dy, ton in ((1, 0.0006, "#c3c8cc"), (-1, -0.0012, "#eef1f3")):
        k.prism([(s * u, v) for u, v in ((-0.0085, -0.012), (0.0045, -0.012), (0.0062, 0.012), (0.0022, 0.1), (-0.0006, 0.106), (-0.0042, 0.04))], 0.0016, (0, dy + 0.0008, 0), "lib_steel", r=0.0003, rot=(90, 0, 0), color=ton)
        k.tube([(s * 0.0025, dy, -0.004), (s * 0.008, dy, -0.022), (s * 0.0095, dy, -0.036)], [0.0042, 0.0052, 0.0046], n, seg=8)
        k.tube([(s * 0.0195 + 0.0128 * math.cos(math.tau * i / 16), dy, -0.0565 + 0.0245 * math.sin(math.tau * i / 16)) for i in range(16)], 0.0044, n, seg=7, closed=True)
    k.lathe([(0, 0), (0.0052, 0), (0.0052, 0.0012), (0.004, 0.002), (0, 0.0021)], (0, -0.0018, 0), "lib_steel", 14, rot=(90, 0, 0))
    k.group(debut, (x, y, z), (0, 1.5, 0))


@piece("barre_couteaux", "Barre aimantée et couteaux", "kitchen", "decor", mount="wall", mount_height=1.03, variants=BOIS, styles=["scandinave", "japandi", "industriel", "contemporain"],
       tags=["cuisine", "couteaux", "barre aimantée", "ciseaux", "bois", "chef"])
def barre_couteaux(k):
    k.box((0.47, 0.02, 0.046), (0, -0.01, -0.023), "tint_oak", r=0.0035, grain=0)
    chef = [(0, 0, 0.046), (0.15, 0, 0.0458), (0.35, 0, 0.0432), (0.55, 0.0004, 0.0372), (0.74, 0.0014, 0.0275), (0.88, 0.0034, 0.0175), (0.97, 0.006, 0.0095), (1, 0.0078, 0.0079)]
    santoku = [(0, 0, 0.045), (0.3, 0, 0.0448), (0.6, 0.0004, 0.0428), (0.76, 0.004, 0.0402), (0.87, 0.011, 0.0368), (0.95, 0.02, 0.0335), (1, 0.0298, 0.0305)]
    pain = [(i / 40, 0, 0.0305 - (0.0019 if i % 2 else 0)) for i in range(37)] + [(0.95, 0.0035, 0.0262), (1, 0.0135, 0.0142)]
    filet = [(0, 0, 0.0235), (0.12, 0, 0.0205), (0.4, 0.0008, 0.0178), (0.7, 0.0002, 0.0138), (0.9, -0.002, 0.0065), (1, -0.0042, -0.004)]
    office = [(0, 0, 0.02), (0.3, 0, 0.0195), (0.6, 0.0008, 0.0162), (0.85, 0.0035, 0.0105), (1, 0.0066, 0.0067)]
    for x, profil, long, q, penche in ((-0.21, chef, 0.205, 1.0, 0.6), (-0.13, santoku, 0.172, 1.0, -0.8), (-0.0515, pain, 0.2, 1.0, 0.4), (0.0155, filet, 0.158, 0.94, 1.0), (0.076, office, 0.092, 0.8, -1.2)):
        couteau(k, x, -0.03, profil, long, q, penche)
    ciseaux(k, 0.171, -0.026)


# --------------------------------------------------------------------------- au sol

def cagette(k, w, d, h, z, devant):
    """Caisse à claire-voie : quatre tasseaux, lattes clouées dehors, fond à lattes. devant = lattes de la façade, basse pour se servir."""
    b, e, hl = "tint_oak", 0.01, 0.058
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((0.022, 0.022, h - 0.001), (sx * (w / 2 - e - 0.0115), sy * (d / 2 - e - 0.0115), z), b, r=0.002, seg=1, grain=2)
        for i in range(3):
            k.box((e, d, hl), (sx * (w / 2 - e / 2), 0, z + 0.014 + i * 0.07), b, r=0.002, seg=1, grain=1)
    for sy, nb in ((1, 3), (-1, devant)):
        for i in range(nb):
            zl = z + 0.014 + i * 0.07
            k.box((w - 2 * e - 0.001, e, hl), (0, sy * (d / 2 - e / 2), zl), b, r=0.002, seg=1, grain=0)
            if sy < 0:                                        # têtes de clous
                clous = [(x, zl + dz) for x in (-w / 2 + 0.022, w / 2 - 0.022) for dz in (0.016, 0.042)]
                k.strands([[(x, -d / 2 + 0.001, v), (x, -d / 2 - 0.0008, v)] for x, v in clous], 0.0024, "lib_accent", 6, color="#6b6259", caps=True)
    for i in range(5):
        k.box((w - 2 * e - 0.002, 0.046, 0.008), (0, -d / 2 + 0.038 + i * 0.056, z + 0.018), b, r=0, grain=0)


def patate(k, at, r):
    o = k.sphere(r, at, "lib_accent", scale=(k.rng.uniform(1.2, 1.45), 1, 0.86), sub=2, color=k.rng.choice(("#cfab6c", "#c49e60", "#d8b87e", "#bd9457")), rot=(k.rng.uniform(-14, 14), k.rng.uniform(-14, 14), k.rng.uniform(0, 180)))
    k.rumple(o, r * 0.16, r * 1.1)


def carotte(k, at, cap, pente, q=1.0):
    """Carotte couchée avec ses fanes : at = pointe, cap = direction des fanes, pente = angle au-dessus de l'horizontale."""
    debut, lignes = len(k.parts), []
    o = k.lathe([(0, 0), (0.0018, 0.001), (0.0055, 0.03), (0.0098, 0.08), (0.0135, 0.13), (0.0148, 0.15), (0.0115, 0.1635), (0.0045, 0.167), (0, 0.165)], (0, 0, 0), "lib_plastic", 9, color="#e2792a")
    k.rumple(o, 0.0007, 0.014)
    for i in range(3):
        a, l = 2.1 * i + k.rng.uniform(-0.3, 0.3), k.rng.uniform(0.085, 0.115)
        pts = [(math.cos(a) * 0.026 * t * t - 0.085 * t * t, math.sin(a) * 0.04 * t * t, 0.164 + l * t) for t in (0, 0.3, 0.65, 1)]      # elles se redressent contre la caisse
        lignes.append(pts)
        for j in range(5):
            p = pts[1 + j // 2]
            feuille(k, (p[0], p[1], p[2] + 0.012 * (j % 2)), math.degrees(a) + (95 if j % 2 else -80) * (j < 4), 35, 0.046, 0.026, "lib_petal", n=2, creux=0.12, tombe=0.9, color=k.rng.choice(("#5f9438", "#74a848", "#4f8232")))
    k.strands(lignes, (0.0017, 0.0008), "lib_petal", 4, color="#86b155")
    k.group(debut, (0, 0, 0), (0, 90 - pente, 0), q)
    k.group(debut, at, (0, 0, cap))


def poireau(k, at, cap, penche, q=1.0):
    """Poireau debout appuyé au fond de la caisse : fût blanc, feuilles en éventail pliées en gouttière."""
    debut = len(k.parts)
    o = k.tube([(0, 0, 0), (0, 0, 0.09), (0.001, 0, 0.16), (0, 0, 0.215)], [0.0135, 0.0135, 0.0148, 0.0172], "lib_petal", seg=10)
    k.paint(o, lambda x, y, z: melange("#f7f5e6", "#a9c878", max(0, (z - 0.07) / 0.14)))
    for i, (cote, monte, long) in enumerate(((1, 58, 0.17), (-1, 62, 0.18), (1, 72, 0.2), (-1, 76, 0.19), (1, 86, 0.17))):
        an, p, rangs = math.radians(monte), [cote * 0.004, 0.0015 * (i - 2), 0.165 + 0.01 * i], []
        for j in range(6):
            t = j / 5
            w = 0.0165 * min(1, (1 - t) * 2.4 + 0.06)
            rangs.append([(p[0] - cote * math.sin(an) * w * 0.6, p[1] + v * w, p[2] + math.cos(an) * w * 0.6) if v else tuple(p) for v in (1, 0, -1)])
            p = [p[0] + cote * math.cos(an) * long / 5, p[1], p[2] + math.sin(an) * long / 5]
            an -= 0.26 + 0.1 * t
        k.paint(k.sheet(rangs, "lib_petal", soft=True), lambda x, y, z: melange("#a9c878", "#3f6f43", min(1, math.hypot(x, z - 0.165) / 0.11)))
    k.group(debut, (0, 0, 0), (penche, 0, 0), q)
    k.group(debut, at, (0, 0, cap))


def potimarron(k, at, r):
    x, y, z = at
    k.loft([[(x + r * s * (1 + 0.045 * abs(math.cos(5 * t)) ** 0.7) * math.cos(t), y + r * s * (1 + 0.045 * abs(math.cos(5 * t)) ** 0.7) * math.sin(t), z + r * h) for t in (math.tau * i / 40 for i in range(40))]
            for s, h in ((0.25, 0.03), (0.62, 0.05), (0.93, 0.4), (1, 0.75), (0.9, 1.15), (0.62, 1.48), (0.3, 1.62), (0.1, 1.6))], "lib_plastic", soft=True, color="#d8642a")
    k.taper([(x, y, z + 1.56 * r), (x + 0.003, y, z + 1.56 * r + 0.018), (x + 0.013, y - 0.004, z + 1.56 * r + 0.032)], 0.0085, 0.0058, "lib_accent", seg=7, color="#b7a26c")


def aubergine(k, at, cap):
    debut = len(k.parts)
    k.lathe([(0, 0), (0.02, 0.002), (0.0325, 0.014), (0.037, 0.036), (0.0345, 0.066), (0.0278, 0.1), (0.0222, 0.127), (0.019, 0.141), (0.012, 0.149), (0, 0.15)], (0, 0, 0), "lib_plastic", 16, color="#43204a")
    for i in range(5):
        feuille(k, (0, 0, 0.1515), 72 * i, -6, 0.034, 0.019, "lib_petal", n=3, creux=0.1, tombe=1.25, color="#6f8f45")
    k.taper([(0, 0, 0.147), (0.001, 0, 0.162), (0.006, 0, 0.177)], 0.0062, 0.005, "lib_petal", seg=7, color="#6f8f45")
    k.group(debut, (0, 0, 0.0355), (0, 84, 0))
    k.group(debut, at, (0, 0, cap))


@piece("panier_legumes", "Caisses à légumes", "kitchen", "decor", variants=BOIS, styles=["mediterraneen", "classique", "scandinave", "jardin"],
       tags=["cuisine", "légumes", "caisses", "cagettes", "pommes de terre", "carottes", "poireaux", "oignons", "rangement"], budget=7500)
def panier_legumes(k):
    w, d, h = 0.42, 0.3, 0.25
    cagette(k, w, d, h, 0, 2)
    cagette(k, w, d, h, h, 2)
    k.box((w - 0.03, d - 0.03, 0.085), (0, 0, 0.0265), "lib_accent", r=0.004, seg=1, color="#7d6038")      # fond des tas, invisible sous les légumes
    k.box((w - 0.03, d - 0.03, 0.1), (0, 0, h + 0.0265), "lib_accent", r=0.004, seg=1, color="#6d5a34")
    for i in range(5):                                        # bas : pommes de terre et potimarron
        for j in range(3):
            if i < 3 or (i == 3 and j != 1):
                patate(k, (-0.155 + 0.068 * i + k.rng.uniform(-0.008, 0.008), -0.098 + 0.085 * j + 0.03 * (i % 2) + k.rng.uniform(-0.006, 0.006), 0.098 + k.rng.uniform(-0.004, 0.006)), k.rng.uniform(0.029, 0.035))
    for x, y in ((-0.12, -0.06), (-0.055, -0.02), (-0.118, 0.035)):
        patate(k, (x, y, 0.148), 0.031)
    potimarron(k, (0.112, -0.03, 0.105), 0.071)
    for x, cap, penche, q in ((-0.132, 12, -7, 0.92), (-0.09, -16, -9, 0.97), (-0.048, 26, -6, 0.88)):      # haut : poireaux au fond
        poireau(k, (x, 0.068, h + 0.1), cap, penche, q)
    for x, y, z, r, c, rot in ((-0.158, -0.095, 0.112, 0.031, "#c98a3d", (12, -8, 0)), (-0.092, -0.1, 0.112, 0.029, "#d39a4c", (-10, 14, 30)), (-0.03, -0.092, 0.112, 0.03, "#7d2f45", (8, 10, 60)), (-0.125, -0.042, 0.128, 0.029, "#8a3550", (-6, -12, 0)),
                               (-0.058, -0.04, 0.132, 0.031, "#cb8f45", (14, 6, 90)), (-0.17, -0.03, 0.12, 0.026, "#d8a45a", (4, 16, 0))):
        o = bulbe(k, (x, y, h + z), r, c, rot, seg=10)
        k.paint(o, lambda px, py, pz, c=c: melange(c, "#f0d9a8", 0.28 * abs(math.sin(4 * math.atan2(py, px))) + (0.3 if pz > 0.05 else 0)))
    for x, y, z, cap, pente, q in ((-0.004, -0.04, 0.138, -5, 16, 1.0), (-0.012, -0.008, 0.14, 4, 17, 0.95), (0.0, 0.026, 0.138, 12, 16, 1.04), (0.006, -0.026, 0.164, 1, 15, 0.98), (0.002, 0.01, 0.166, 8, 16, 0.92)):
        carotte(k, (x, y, h + z), cap, pente, q)
    aubergine(k, (0.04, -0.103, h + 0.126), 4)


@piece("poubelle_cuisine", "Poubelle à pédale", "kitchen", "decor", variants=[EMAIL[1], EMAIL[0], EMAIL[2], EMAIL[3]], styles=["retro", "scandinave", "contemporain"],
       tags=["cuisine", "poubelle", "pédale", "déchets", "tri", "inox"])
def poubelle_cuisine(k):
    m, a, n = "tint_lacquer", "lib_steel", "lib_plastic_dark"

    def tours(*etapes):
        return [at_z(oval(0.29, 0.29, 44, p=3.0), z, k=q) for q, z in etapes]
    k.loft(tours((0.955, 0), (0.985, 0.003), (0.99, 0.024), (0.965, 0.027)), n)
    k.loft(tours((0.95, 0.0265), (0.972, 0.031), (0.985, 0.2), (1, 0.44), (1, 0.4995), (0.985, 0.503)), m)
    k.loft(tours((0.985, 0.5025), (1.022, 0.504), (1.026, 0.507), (1.026, 0.5255), (1.022, 0.5285), (0.98, 0.529)), a)      # bandeau inox
    k.loft(tours((0.975, 0.5285), (0.975, 0.5325)), n)
    k.loft(tours((0.98, 0.532), (1.014, 0.534), (1.02, 0.539), (1.02, 0.549), (1.008, 0.559), (0.955, 0.582), (0.845, 0.605), (0.66, 0.6235), (0.42, 0.634), (0.14, 0.6385)), m, soft=True)      # couvercle bombé
    k.plate(0.056, 0.02, 0.005, (0, -0.151, 0.5355), a, corner=0.007, r=0.0015, n=4)      # patte pour l'ouvrir à la main
    k.cyl(0.0068, 0.0068, 0.076, (-0.038, 0.1565, 0.532), a, seg=14, rot=(0, 90, 0))      # charnière
    for x in (-0.024, 0.024):
        k.box((0.013, 0.004, 0.046), (x, 0.1525, 0.488), a, r=0.001, seg=1)
    k.tube([(-0.062, 0.14, 0.4), (-0.062, 0.162, 0.4), (-0.05, 0.172, 0.4), (0.05, 0.172, 0.4), (0.062, 0.162, 0.4), (0.062, 0.14, 0.4)], 0.004, a, seg=8, smooth=0.012)      # poignée de transport
    k.box((0.052, 0.014, 0.013), (0, -0.1395, 0.0075), n, r=0.002, seg=1, color="#565656")
    k.box((0.026, 0.05, 0.005), (0, -0.158, 0.0115), a, r=0.0012, seg=1)
    debut = len(k.parts)                                      # pédale à patin strié
    k.plate(0.088, 0.05, 0.0055, (0, 0, 0), a, corner=0.016, r=0.0016, n=5)
    k.plate(0.074, 0.037, 0.0022, (0, 0, 0.0052), n, corner=0.011, r=0.0006, n=4)
    for i in range(5):
        k.box((0.058, 0.0026, 0.0014), (0, -0.0132 + 0.0066 * i, 0.0072), n, r=0.0004, seg=1)
    k.group(debut, (0, -0.2, 0.0125), (7, 0, 0))


# --------------------------------------------------------------------------- au plafond

def casserole(k, x, y, z, r, h, long, cap=0.0, fond=True, mat="lib_brass", color=CUIVRE, dedans="lib_steel", seg=26):
    """Casserole pendue par l'anneau de son manche de fer, (x, y, z) = centre de l'anneau. fond = montre son fond vers -Y, sinon son intérieur."""
    debut, f, zc, s = len(k.parts), "lib_metal_black", -long - r, 1 if fond else -1
    peau(k, [(0, 0), (r - 0.013, 0), (r - 0.004, 0.0035), (r, 0.013), (r, h - 0.0025), (r + 0.003, h)], mat, seg, color=color)
    peau(k, [(0, 0.003), (r - 0.014, 0.0034), (r - 0.0024, 0.014), (r - 0.0022, h - 0.0012), (r + 0.003, h)], dedans, seg, dedans=True)
    k.group(debut, (0, s * (0.012 - h), zc), (-90 * s, 0, 0))
    k.box((0.034, 0.02, 0.0045), (0, 0, zc + r - 0.0032), f, r=0.0012, seg=1)
    for u in (-0.0125, 0.0125):
        k.sphere(0.0028, (u, 0, zc + r + 0.0002), mat, sub=1, color=color)
    k.sweep([(0, 0, zc + r - 0.002), (0, s * 0.003, zc + r + 0.03), (0, s * 0.002, -0.06), (0, 0, -0.0085)], (0.0175, 0.0052), f, up=(0, 1, 0), scale=[(1.1, 1), (0.95, 1), (0.72, 0.9), (0.62, 0.9)], corner=0.0018, n=1, tip=0)
    k.tube([(0.0092 * math.cos(math.tau * i / 11), 0, 0.0092 * math.sin(math.tau * i / 11)) for i in range(11)], 0.0027, f, seg=5, closed=True)
    k.group(debut, (0, 0, 0), (-3 * s, 0, 0))
    k.group(debut, (x, y, z), (0, 0, cap))


def ustensile(k, x, y, z, louche, cap=0.0):
    """Louche ou écumoire d'inox pendue par le bout du manche."""
    debut, a = len(k.parts), "lib_steel"
    k.tube([(0.0052 * math.cos(math.tau * i / 10), 0, 0.0075 * math.sin(math.tau * i / 10)) for i in range(10)], 0.0014, a, seg=5, closed=True)
    k.sweep([(0, 0, -0.0068), (0, 0, -0.11), (0, 0.004, -0.2), (0, 0.004, -0.228)], (0.0125, 0.0024), a, up=(0, 1, 0), scale=[(0.75, 1), (1, 1), (0.8, 1), (0.62, 1)], corner=0.0008, n=1, tip=0)
    if louche:
        k.lathe([(0, 0), (0.018, 0.0032), (0.032, 0.0135), (0.0405, 0.029), (0.0425, 0.04), (0.041, 0.0402), (0.031, 0.0152), (0.017, 0.0052), (0, 0.0022)], (0, 0.038, -0.268), a, 22, rot=(90, 0, 0))
    else:
        k.lathe([(0, 0), (0.03, 0.0014), (0.049, 0.0075), (0.0505, 0.0095), (0.0488, 0.0097), (0.03, 0.0034), (0, 0.002)], (0, 0.012, -0.276), a, 24, rot=(90, 0, 0))
        trous = [(r * math.cos(math.tau * (i + 0.5) / nb), 0.0094 - (r / 0.03) ** 2 * 0.0014, r * math.sin(math.tau * (i + 0.5) / nb) - 0.276) for r, nb in ((0, 1), (0.0135, 6), (0.027, 11)) for i in range(nb)]
        k.strands([[(u, v, w), (u, v - 0.0008, w)] for u, v, w in trous], 0.0026, "lib_metal_black", 5, caps=True)
    k.group(debut, (x, y, z), (0, 0, cap))


def tresse_ail(k, x, y, z, nb=8):
    """Tresse d'ail : trois brins, têtes de part et d'autre, pointe vers la tresse."""
    debut = len(k.parts)
    for s in range(3):
        k.tube([(0.0062 * math.sin(math.tau * (i / 6 + s / 3)), 0.0042 * math.sin(2 * math.tau * (i / 6 + s / 3)), -0.0145 * i) for i in range(18)], 0.0036, "lib_petal", seg=4, color="#cdbb93")
    k.tube([(-0.004, 0, -0.004), (-0.008, 0, 0.01), (0, 0, 0.018), (0.008, 0, 0.01), (0.004, 0, -0.004)], 0.0018, "lib_petal", seg=5, color="#b89f6b")
    for i in range(nb):
        cote, r = (-1, 1)[i % 2], k.rng.uniform(0.0175, 0.021)
        o = bulbe(k, (cote * 0.027, -0.007 if i % 3 else 0.007, -0.082 - 0.0245 * i), r, "#f3ecdd", (-10, -38 * cote, k.rng.uniform(0, 60)), "lib_petal", 9)
        k.paint(o, lambda px, py, pz: melange("#f4eee1", "#c9a0a8", 0.5 * abs(math.sin(3.5 * math.atan2(py, px))) * (1 if pz < 0.032 else 0.3)))
    k.group(debut, (x, y, z))


def bouquet_sec(k, x, y, z):
    """Herbes liées, tête en bas."""
    debut, lignes = len(k.parts), []
    for i in range(7):
        a, long, ouvre = math.tau * (i + 0.3 * k.rng.random()) / 7, k.rng.uniform(0.165, 0.215), k.rng.uniform(0.2, 0.34) if i else 0.04

        def tige(t):
            r = 0.005 + long * ouvre * max(0.0, t - 0.15) ** 1.4
            return (r * math.cos(a), r * math.sin(a), 0.01 + long * t)
        lignes.append([tige(t) for t in (0, 0.15, 0.4, 0.7, 1)])
        for j in range(8):
            t = 0.3 + 0.7 * j / 7
            feuille(k, tige(t), math.degrees(a) + (80 if j % 2 else -80) * (1 - 0.7 * t) + k.rng.uniform(-20, 20), k.rng.uniform(30, 60), 0.042 - 0.014 * t, 0.018, "lib_petal", n=2, creux=0.1, color=k.rng.choice(("#7f9460", "#8ea26c", "#6e8450")))
    k.strands(lignes, (0.0018, 0.0009), "lib_petal", 4, color="#8f8455")
    k.lathe([(0.0085, 0.026), (0.0105, 0.029), (0.0105, 0.037), (0.0085, 0.04)], (0, 0, 0), "lib_petal", 10, color="#cdbb93")
    k.tube([(0, 0.009, 0.033), (0, 0.004, 0.012), (0, 0, 0), (0, -0.004, 0.012), (0, -0.009, 0.033)], 0.0012, "lib_petal", seg=5, color="#cdbb93")
    k.group(debut, (x, y, z), (180, 0, 0))


@piece("suspension_casseroles", "Échelle à casseroles en cuivre", "kitchen", "decor", mount="ceiling", variants=BOIS, styles=["classique", "industriel", "mediterraneen", "retro"],
       tags=["cuisine", "casseroles", "cuivre", "échelle", "suspension", "poêle", "ail", "plafond", "îlot"], budget=8500)
def suspension_casseroles(k):
    b, f, corde, zb, yb = "tint_oak", "lib_metal_black", "lib_cord", -0.215, 0.145
    for s in (-1, 1):
        x = s * 0.37
        k.box((0.94, 0.02, 0.036), (0, s * yb, zb - 0.018), b, r=0.005, grain=0)
        k.lathe([(0, 0), (0.009, 0), (0.0225, 0.0035), (0.024, 0.009), (0, 0.009)], (x, 0, -0.009), f, 20)
        k.tube([(x, 0.009 * math.cos(math.tau * i / 10), -0.017 + 0.009 * math.sin(math.tau * i / 10)) for i in range(10)], 0.0022, f, seg=5, closed=True)
        for t in (-1, 1):                                     # corde en V renversé, nouée autour du longeron
            k.tube([(x, t * 0.002, -0.024), (x, t * 0.012, -0.036), (x, t * (yb - 0.004), zb + 0.023)], 0.0036, corde, seg=7)
            k.tube([(x, t * yb + u, zb + v) for u, v in rounded_rect(0.0275, 0.0435, 0.006, 1)], 0.0036, corde, seg=6, closed=True)
            k.sphere(0.0066, (x, t * (yb - 0.004), zb + 0.019), corde, sub=1)
    for i in range(7):                                        # barreaux, bouts visibles dans les longerons
        tourne(k, [(0, 0), (0.0105, 0), (0.0105, 2 * yb + 0.0235), (0, 2 * yb + 0.0235)], (-0.39 + 0.13 * i, yb + 0.01175, zb), b, 12, rot=(90, 0, 0))
    bas = zb - 0.078
    for x, y, long, r, h, cap, fond, noir in ((-0.26, -0.085, 0.155, 0.098, 0.085, 8, True, False), (0, -0.08, 0.142, 0.08, 0.075, -12, False, False), (0.13, 0.085, 0.125, 0.062, 0.06, 14, True, False), (0.26, -0.085, 0.165, 0.112, 0.036, -6, False, True)):
        crochet(k, x, y, zb, 90 + cap, f, 1.5)
        casserole(k, x, y, bas - 0.004, r, h, long, cap, fond, **({"mat": f, "color": None, "dedans": f} if noir else {}))
    for x, y, louche, cap in ((-0.13, -0.045, True, 16), (-0.13, 0.095, False, -20)):
        crochet(k, x, y, zb, 90 + cap, f, 1.5)
        ustensile(k, x, y, bas - 0.003, louche, cap)
    crochet(k, -0.39, 0.02, zb, 80, f, 1.5)
    tresse_ail(k, -0.39, 0.02, bas - 0.014)
    crochet(k, 0.39, 0.03, zb, 100, f, 1.5)
    bouquet_sec(k, 0.39, 0.03, bas + 0.003)
