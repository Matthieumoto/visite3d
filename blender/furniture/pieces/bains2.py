"""Salle de bains, autres allures : meubles vasque, WC, miroirs.

Façade à y = av, mur à y = ar. Un plan moulé (`plan_moule`) est percé, puis une cuvette (`cuvette`) descend du bord de chaque trou.
La suite est dans bains2_eau.py (douches, baignoires), bains2_objets.py (accessoires) et bains2_linge.py (chauffage, buanderie).
"""
import math

from kit import at_z, bm_prism, oval, piece, rounded_rect
from pieces.bains import FACADES, LUNETTES, brosse_a_dents, mitigeur, rouleau, serviette_pliee, tranche
from pieces.chambre import caisse, lames, panneau
from pieces.cuisine import col_de_cygne
from pieces.cuisine2 import coquille
from pieces.luminaires import METAUX, eclaircir
from pieces.plantes import OR, Feuillage
from pieces.rangements import BOIS, lattes, ossature, panier
from pieces.repas import tourne
from pieces.salon import pieds

ANCIENS = [("creme", "Blanc crème", "#ece5d5"), ("sauge", "Vert sauge", "#9aa78c"), ("bleu", "Bleu ardoise", "#54677a"), ("noir", "Noir mat", "#2e3032")]


# --------------------------------------------------------------------------- éléments communs

def plan_arrondi(w, av, ar, r, n=8):
    """Contour (x, y) d'un meuble contre le mur, angles de façade arrondis au rayon r."""
    arc = [(r - r * math.cos(a), r - r * math.sin(a)) for a in (math.pi / 2 * i / n for i in range(n + 1))]
    return [(w / 2, ar), (-w / 2, ar)] + [(x - w / 2, av + y) for x, y in arc] + [(w / 2 - x, av + y) for x, y in arc[::-1]]


def cuvette(k, c, x, y, z, p, mat="lib_ceramic", e0=0.0):
    """Creux de vasque vu d'en haut, de profondeur p sous z. c = contour centré du trou ; e0 = débord caché sous le plan (vasque sous plan)."""
    rx, ry = max(a for a, _ in c), max(b for _, b in c)

    def rang(e, t):
        return [(x + a * (rx - e) / rx, y + b * (ry - e) / ry, z - t) for a, b in c]
    trou = [(x + 0.034 * math.cos(math.atan2(b, a)), y + 0.034 * math.sin(math.atan2(b, a)), z - p) for a, b in c]
    k.loft([rang(-e0 - 0.0002, 0), rang(0.0015 - e0, 0.12 * p), rang(0.007, 0.42 * p), rang(0.017, 0.7 * p), rang(0.034, 0.88 * p), rang(0.06, 0.96 * p), trou, [(x, y, z - p - 0.0005)]],
           mat, caps=(False, False), soft=True)


def plan_moule(k, contour, z, ep, cuves, mat="lib_ceramic", r=0.005, seg=2):
    """Plan vasque d'une seule pièce : dessous à z, épaisseur ep ; cuves = [(contour centré, x, y, profondeur)]. Rend la hauteur du dessus."""
    k.holes(contour, [[(a + x, b + y) for a, b in c] for c, x, y, _ in cuves], ep, (0, 0, z), mat, r=r, seg=seg)
    for c, x, y, p in cuves:
        cuvette(k, c, x, y, z + 0.004, p, mat)
    return z + ep


def vidage(k, x, y, z, mat="lib_chrome", r=0.03):
    """Bonde à clapet, dans le métal du robinet."""
    k.lathe([(0, -0.003), (r, -0.003), (r, 0.0014), (r - 0.004, 0.0026), (r - 0.007, 0.0012), (r - 0.0095, 0.003), (0, 0.0042)], (x, y, z), mat, 18)


def pompe(k, at, h=0.15, r=0.033, mat="lib_glass_amber", tete="lib_metal_black", color=None, cap=0.0):
    """Flacon à pompe : corps, col, bec vers -Y tourné de cap."""
    debut = len(k.parts)
    k.lathe([(0, 0), (r * 0.93, 0), (r, 0.004), (r, h * 0.66), (r * 0.9, h * 0.76), (r * 0.46, h * 0.84), (r * 0.43, h * 0.88), (0, h * 0.88)], (0, 0, 0), mat, 20, color=color)
    k.cyl(r * 0.5, r * 0.5, h * 0.1, (0, 0, h * 0.87), tete, seg=14)
    k.tube([(0, 0, h * 0.95), (0, 0, h * 1.13)], 0.0034, tete, seg=6)
    k.tube([(0, 0.01, h * 1.145), (0, -0.01, h * 1.15), (0, -0.036, h * 1.13), (0, -0.04, h * 1.08)], [0.0068, 0.0066, 0.0042, 0.0036], tete, seg=8)
    k.group(debut, at, (0, 0, cap))


def savonnette(k, at, cap=12.0, color="#e9dcc0"):
    s = k.cushion(0.076, 0.049, 0.022, at, "lib_accent", r=0.0102, crown=0.003, res=0.045, rot=(0, 0, cap), color=color)
    k.rumple(s, 0.0011, 0.02)


def croisillon(k, at, rot=(0, 0, 0), mat="lib_brass", r=0.027, h=0.052, cap=20.0):
    """Robinet à tête croisée et pastille de porcelaine ; axe +Z avant rotation."""
    debut = len(k.parts)
    k.lathe([(0, 0), (0.0235, 0), (0.0235, 0.004), (0.016, 0.009), (0.0125, h * 0.5), (0.0145, h * 0.6), (0.0145, h * 0.82), (0.011, h * 0.9), (0, h * 0.9)], (0, 0, 0), mat, 14)
    for a in (cap, cap + 90):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.tube([(q * r * c, q * r * s, h * 0.71) for q in (-1, -0.8, -0.45, 0.45, 0.8, 1)], [0.0035, 0.0056, 0.0036, 0.0036, 0.0056, 0.0035], mat, seg=7)
    k.cyl(0.0085, 0.008, 0.0022, (0, 0, h * 0.9), "lib_ceramic", seg=12, bevel=0.0006)
    k.group(debut, at, rot)


def serviette_roulee(k, at, r, long, rot=(0, 0, 0), color=None, mat="lib_terry", tours=2.3, n=22):
    """Serviette roulée, axe Z, base en at : la spirale se lit aux deux bouts."""
    ligne = [(0.009 + (r - 0.009) * i / n, math.tau * tours * i / n) for i in range(n + 1)]
    rangs = [[(q * f * math.cos(a), q * f * math.sin(a), z) for q, a in ligne] for z, f in ((0, 0.96), (long * 0.06, 1), (long * 0.94, 1), (long, 0.96))]
    return eclaircir(k.sheet(rangs, mat, at, thick=(r - 0.009) / tours * 0.86, rot=rot, color=color, soft=True), 1.45)


def pot_feuillu(k, at, r=0.036, h=0.06, color="#c98f6c", n=16, long=0.075):
    """Petite plante d'étagère : pot évasé, terre, feuilles rondes en touffe."""
    x, y, z = at
    k.lathe([(0, 0), (r * 0.76, 0), (r * 0.8, 0.003), (r, h), (r - 0.004, h), (r - 0.006, h - 0.008), (0, h - 0.007)], at, "lib_accent", 22, color=color)
    vert = Feuillage(k)
    for i in range(n):
        a, e = OR * i, i / n
        vert.feuille((x + 0.4 * r * math.cos(a) * (1 - e), y + 0.4 * r * math.sin(a) * (1 - e), z + h - 0.009), math.degrees(a), 24 + 54 * e, long * (0.8 + 0.35 * e), long * 0.5, n=4, tombe=1.0 - 0.5 * e, creux=0.4)
    vert.poser(1.45)


# --------------------------------------------------------------------------- meubles vasque

@piece("vasque_120_double", "Meuble double vasque cannelé", "bathroom", "washbasin", variants=BOIS, styles=["scandinave", "japandi", "contemporain"],
       tags=["salle de bain", "double vasque", "meuble", "tiroirs", "cannelé", "lattes", "bois", "lavabo"])
def vasque_120_double(k):
    b, noir, av, ar, z0, z1, k.net = "tint_oak", "lib_metal_black", -0.228, 0.235, 0.25, 0.822, True
    pieds(k, (-0.52, 0.52), (-0.15, 0.16), z0, b, r0=0.022, r1=0.0135, ecart=0.026, seg=12)
    caisse(k, 1.19, ar - av - 0.02, z1 - z0, (0, (ar + av + 0.02) / 2, z0), b, dos=b, dessus=False)
    k.box((1.16, 0.003, z1 - z0 - 0.028), (0, av + 0.019, z0 + 0.024), "lib_plastic_dark", r=0)              # fond noir des prises de main
    for s in (-1, 1):
        for za, zb in ((z0 + 0.002, 0.523), (0.547, 0.798)):
            lattes(k, s * 0.298 - 0.2965, s * 0.298 + 0.2965, za, zb, av, b, pas=0.0349, creux=0.007, ep=0.018, jour=0.16)
    cuve = oval(0.47, 0.31, 24, 7)
    haut = plan_moule(k, rounded_rect(1.21, 0.475, 0.006, 2), z1, 0.02, [(cuve, s * 0.3, -0.035, 0.1) for s in (-1, 1)], seg=1)
    for s in (-1, 1):
        vidage(k, s * 0.3, -0.035, z1 - 0.0955, noir)
        k.cyl(0.0115, 0.0115, 0.004, (s * 0.3, 0.1165, z1 - 0.022), noir, seg=16, rot=(82, 0, 0), bevel=0.001)
        mitigeur(k, s * 0.3, 0.176, haut, corps=0.078, bec=0.135, mat=noir)
    pompe(k, (0.012, 0.13, haut), 0.145, 0.031, cap=-24)
    k.surface(haut)


@piece("vasque_60_suspendue", "Meuble vasque suspendu arrondi", "bathroom", "washbasin", variants=FACADES, styles=["contemporain", "scandinave", "retro"],
       tags=["salle de bain", "vasque", "meuble suspendu", "arrondi", "laqué", "petit", "panier", "lavabo"])
def vasque_60_suspendue(k):
    m, or_, av, ar, z0, z1 = "tint_lacquer", "lib_brass", -0.205, 0.215, 0.47, 0.822
    joue, w, k.net = av + 0.128, 0.6, True                   # derrière ce trait : la caisse ; devant : deux tiroirs cintrés
    caisse(k, w, ar - joue, z1 - z0, (0, (ar + joue) / 2, z0), m, dos=m, dessus=False)
    k.prism(plan_arrondi(w - 0.03, av + 0.015, joue + 0.002, 0.1), 0.22, (0, 0, z0 + 0.003), "lib_plastic_dark", r=0)     # fond noir du joint, sous la cuvette
    h = (z1 - z0 - 0.0035) / 2
    for i in range(2):
        dedans = plan_arrondi(w - 0.036, av + 0.018, joue - 0.0025, 0.095)
        k.prism(plan_arrondi(w, av, joue - 0.0025, 0.112)[1:] + [(w / 2, joue - 0.0025), dedans[0], *dedans[:1:-1], dedans[1]], h, (0, 0, z0 + i * (h + 0.0035)), m, r=0.0018)
        zp = z0 + i * (h + 0.0035) + h - 0.034
        k.tube([(-0.09, av - 0.022, zp), (0.09, av - 0.022, zp)], 0.0052, or_, seg=10)
        for s in (-1, 1):
            k.tube([(s * 0.075, av + 0.002, zp), (s * 0.075, av - 0.022, zp)], 0.0042, or_, seg=8)
    haut = plan_moule(k, plan_arrondi(w + 0.012, av - 0.006, ar, 0.118), z1, 0.024, [(oval(0.42, 0.275, 40, 2.7), 0, -0.032, 0.105)], r=0.008)
    vidage(k, 0, -0.032, z1 - 0.1005, or_)
    mitigeur(k, 0, 0.158, haut, corps=0.066, bec=0.125, mat=or_)
    # au sol, sous le meuble : le panier des serviettes propres
    panier(k, (0.02, 0.0, 0), 0.36, 0.26, 0.17, anses=True)
    for x, y, r, h, c in ((-0.085, 0.02, 0.062, 0.235, "#efe8da"), (0.04, 0.04, 0.06, 0.22, "#a9b39c"), (0.128, -0.022, 0.05, 0.205, "#d8c5a8"), (-0.01, -0.06, 0.048, 0.2, "#d8c5a8")):
        serviette_roulee(k, (x, y, 0.014), r, h, (0, 0, 70 * x * 10), c)
    k.surface(haut)


def cascade(k, x0, x1, y0, y1, z, ep, mat):
    """Console en cascade : plateau et joues coupés d'onglet, le fil descend avec les joues. z = dessus."""
    d = y1 - y0
    k.add(bm_prism([(x0, z), (x0 + ep, z - ep), (x1 - ep, z - ep), (x1, z)], d, 0.0018, 1), mat, (0, y1, 0), (90, 0, 0), grain=0)
    for s, x in ((1, x0), (-1, x1)):
        poly = [(x, 0), (x + s * ep, 0), (x + s * ep, z - ep), (x, z)]
        k.add(bm_prism(poly[::s], d, 0.0018, 1), mat, (0, y1, 0), (90, 0, 0), grain=1)


def bol_pose(k, x, y, z, w, d, h, n=34):
    """Vasque à poser : flanc galbé, bord fin, creux en pente douce."""
    def c(q, t):
        return at_z(oval(w * q, d * q, n, 2.15), z + t, x, y)
    k.loft([c(0.5, 0), c(0.55, 0.002), c(0.72, h * 0.13), c(0.88, h * 0.42), c(0.965, h * 0.76), c(1, h - 0.004), c(0.997, h - 0.0005), c(0.986, h), c(0.974, h - 0.003), c(0.935, h * 0.75), c(0.84, h * 0.42),
            c(0.66, h * 0.2), c(0.4, h * 0.125), c(0.12, h * 0.11), [(x, y, z + h * 0.108)]], "lib_ceramic", soft=True)


@piece("vasque_a_poser_100", "Console en bois et vasque posée", "bathroom", "washbasin", variants=BOIS, styles=["japandi", "scandinave", "mediterraneen"],
       tags=["salle de bain", "vasque à poser", "bol", "console", "plateau bois", "porte-serviette", "lavabo"])
def vasque_a_poser_100(k):
    b, or_, av, ar, x0, x1, haut = "tint_oak", "lib_brass", -0.235, 0.235, -0.44, 0.5, 0.755
    cascade(k, x0, x1, av, ar, haut, 0.042, b)
    xc, lg = (x0 + x1) / 2, x1 - x0 - 0.086
    for i in range(7):                                       # tablette à claire-voie et ses deux traverses
        k.box((lg, 0.05, 0.018), (xc, -0.189 + 0.063 * i, 0.172), b, r=0.002, seg=1, grain=0)
    for x in (x0 + 0.09, x1 - 0.09):
        k.box((0.04, 0.42, 0.02), (x, 0, 0.1515), b, r=0.002, seg=1, grain=1)
    xv, yv, h = 0.17, -0.02, 0.128
    bol_pose(k, xv, yv, haut, 0.45, 0.35, h)
    vidage(k, xv, yv, haut + h * 0.108 + 0.0025, or_)
    col_de_cygne(k, xv, 0.188, haut, h=0.225, r=0.066, mat=or_)
    pompe(k, (-0.12, 0.13, haut), 0.14, 0.031, "lib_accent", or_, "#8c9886", cap=20)
    xb, zb = x0 - 0.052, 0.62                                # barre de côté et sa serviette
    k.tube([(xb, -0.19, zb), (xb, 0.19, zb)], 0.0065, or_, seg=10)
    for y in (-0.165, 0.165):
        k.tube([(xb, y, zb), (x0 + 0.002, y, zb)], 0.0055, or_, seg=8)
        k.cyl(0.0125, 0.0125, 0.004, (x0, y, zb), or_, seg=14, rot=(0, -90, 0), bevel=0.001)
    k.hung(0.26, 0.36, 0.31, (xb, -0.005, zb), "lib_terry", bar=0.008, thick=0.0065, wave=0.004, color="#e9e1d0", nx=7, rot=(0, 0, -90), bands=((0.05, 0.058, "#b9a98c"), (0.068, 0.084, "#b9a98c")))
    for i, (c, w) in enumerate((("#f3eee3", 0.31), ("#a9b39c", 0.3))):
        serviette_pliee(k, w, 0.27, 0.06, (-0.19 + 0.004 * i, 0.0, 0.1905 + i * 0.0605), "lib_terry", c, nx=3, rot=1.4 * (-1) ** i)
    panier(k, (0.24, 0.0, 0.1905), 0.3, 0.26, 0.17, coin=0.05)
    for x, y, r, c in ((0.17, 0.0, 0.058, "#f3eee3"), (0.298, 0.012, 0.06, "#d9c7ab")):
        serviette_roulee(k, (x, y, 0.2), r, 0.19, (0, 0, 300 * x), c, n=18)
    k.surface(haut)


@piece("lave_mains_40", "Petit meuble lave-mains", "bathroom", "washbasin", variants=FACADES, styles=["scandinave", "classique", "bord-de-mer"],
       tags=["wc", "toilettes", "lave-mains", "petit", "vasque", "lambris", "papier toilette", "lavabo"])
def lave_mains_40(k):
    m, w, av, ar, zn, z1, k.net = "tint_lacquer", 0.4, -0.115, 0.115, 0.3, 0.8, True
    k.box((w - 0.04, ar - av - 0.045, 0.062), (0, 0.0125, 0), "lib_plastic_dark", r=0.001, seg=1)
    for s in (-1, 1):
        k.box((0.016, ar - av - 0.02, z1 - 0.06), (s * (w / 2 - 0.008), 0.01, 0.06), m, r=0.0015, seg=1)
    for z in (0.06, zn - 0.016):
        k.box((w - 0.0325, ar - av - 0.021, 0.016), (0, 0.0105, z), m, r=0.001, seg=1)
    k.box((w - 0.032, 0.006, z1 - 0.07), (0, ar - 0.004, 0.07), m, r=0)
    k.box((w - 0.03, 0.003, z1 - zn - 0.02), (0, av + 0.022, zn + 0.004), "lib_plastic_dark", r=0)
    lames(k, w - 0.002, z1 - zn - 0.004, (0, av, zn), m, n=5, v=0.004, t=0.018, nz=1)                          # porte en lambris
    k.knob((0.155, av, zn + 0.33), "lib_chrome", 0.0125)
    haut = plan_moule(k, rounded_rect(w + 0.01, ar - av + 0.01, 0.022, 4), z1, 0.034, [(oval(0.235, 0.158, 32, 4), -0.055, -0.012, 0.075)], r=0.007)
    vidage(k, -0.055, -0.012, z1 - 0.0705, r=0.024)
    debut = len(k.parts)                                     # robinet sur le côté : la vasque reste libre
    mitigeur(k, 0, 0, 0, corps=0.036, bec=0.092)
    k.group(debut, (0.137, 0.012, haut), (0, 0, -78))
    savonnette(k, (0.142, -0.075, haut), 80, "#dfe3d6")
    for x, z in ((-0.072, 0.0765), (0.066, 0.0765), (-0.004, 0.1772)):
        rouleau(k, (x, 0.004, z), r=0.055, h=0.1, coeur=None, seg=22)
    k.surface(haut)


PIED_TOURNE = [(0, 0), (0.0125, 0), (0.0165, 0.005), (0.0145, 0.02), (0.0185, 0.05), (0.0265, 0.078), (0.0275, 0.09), (0.0215, 0.099), (0.0205, 0.103), (0.029, 0.111), (0.029, 0.132), (0, 0.132)]


@piece("meuble_vasque_retro", "Meuble vasque à l'ancienne en marbre", "bathroom", "washbasin", variants=ANCIENS, styles=["classique", "retro", "mediterraneen"],
       tags=["salle de bain", "vasque", "marbre", "laiton", "rétro", "moulures", "portes", "lavabo", "commode"])
def meuble_vasque_retro(k):
    m, or_, w, av, ar, z0, z1 = "tint_lacquer", "lib_brass", 0.88, -0.24, 0.245, 0.13, 0.806
    yc, d, k.net = (av + ar) / 2, ar - av, True
    for s in (-1, 1):
        for y in (av + 0.042, ar - 0.045):
            tourne(k, PIED_TOURNE, (s * (w / 2 - 0.042), y, 0), m, seg=10)
        k.front(d - 0.05, z1 - z0 - 0.06, (s * (w / 2 + 0.004), yc + 0.008, z0 + 0.04), m, t=0.01, frame=0.052, depth=0.005, rot=(0, 0, 90 * s))
    caisse(k, w, d - 0.018, z1 - z0, (0, yc + 0.009, z0), m, dos=m, dessus=False)
    k.box((w - 0.03, 0.002, z1 - z0 - 0.03), (0, av + 0.0168, z0 + 0.015), "lib_plastic_dark", r=0)
    k.loft([at_z(rounded_rect(w + 2 * e, d + 2 * e, 0.004, 2), z, 0, yc) for e, z in ((0.004, z0 - 0.001), (0.012, z0 + 0.003), (0.012, z0 + 0.02), (0.004, z0 + 0.03), (0.001, z0 + 0.034))], m)   # plinthe moulurée
    trous = [(s * 0.215 - 0.193, s * 0.215 + 0.193, a, b) for s in (-1, 1) for a, b in ((0.193, 0.6), (0.628, 0.772))]
    ossature(k, -w / 2, w / 2, z0 + 0.03, z1, trous, av, m, ep=0.0165)
    for x0, x1, a, b in trous:
        porte = b - a > 0.2
        k.front(x1 - x0 - 0.005, b - a - 0.005, ((x0 + x1) / 2, av + 0.001, a + 0.0025), m, t=0.0155, frame=0.052 if porte else 0.026, depth=0.0055 if porte else 0.0035, r=0.0015)
        if porte:
            k.knob((x1 - 0.03 if x0 < 0 else x0 + 0.03, av + 0.001, b - 0.11), or_, 0.0125)
        else:
            coquille(k, (x0 + x1) / 2, av + 0.0045, (a + b) / 2 - 0.012)
    trou, yv, haut = oval(0.41, 0.3, 30), -0.03, z1 + 0.024
    k.holes([(x, y + yc - 0.004) for x, y in rounded_rect(w + 0.02, d + 0.008, 0.004, 1)], [[(1.12 * x, 1.12 * y + yv) for x, y in trou[::2]]], 0.013, (0, 0, z1 - 0.013), m, r=0.004)
    k.holes(rounded_rect(w + 0.05, d + 0.025, 0.014, 4), [[(x, y + yv) for x, y in trou]], 0.024, (0, 0, z1), "lib_marble", r=0.0065, seg=2)
    cuvette(k, trou, 0, yv, z1 + 0.0005, 0.125, e0=0.007)
    vidage(k, 0, yv, z1 - 0.1235, or_)
    a = w / 2 + 0.025                                        # dosseret chantourné
    k.prism([(-a, 0), (a, 0), (a, 0.05), (a - 0.012, 0.058), (a - 0.034, 0.062), (a - 0.05, 0.078), (a - 0.054, 0.1), (0.054 - a, 0.1), (0.05 - a, 0.078), (0.034 - a, 0.062), (0.012 - a, 0.058), (-a, 0.05)],
            0.018, (0, ar + 0.0125, haut), "lib_marble", r=0.003, rot=(90, 0, 0))
    yr = ar - 0.05
    k.lathe([(0, 0), (0.024, 0), (0.024, 0.004), (0.016, 0.01), (0.0145, 0.03), (0, 0.03)], (0, yr, haut), or_, 18)
    k.taper([(0, yr, haut + 0.02), (0, yr, haut + 0.075), (0, yr - 0.014, haut + 0.112), (0, yr - 0.05, haut + 0.132), (0, yr - 0.09, haut + 0.118), (0, yr - 0.105, haut + 0.088)], 0.0128, 0.0098, or_, step=0.02, seg=11)
    for s in (-1, 1):
        croisillon(k, (s * 0.105, yr, haut), cap=20 * s)
    k.disc(0.115, 0.08, 0.01, (0.315, 0.05, haut), "lib_ceramic", r=0.004, n=22)
    savonnette(k, (0.315, 0.05, haut + 0.009), -8, "#d9c3a5")
    k.surface(haut)


# --------------------------------------------------------------------------- WC

def couvercle(k, z, forme, mat, charnieres, grain=None, x=0.078, yc=0.0):
    """Lunette et couvercle fermés de forme libre : forme(z, e) = contour rentré de e."""
    k.loft([forme(z, 0.005), forme(z + 0.003, 0.001), forme(z + 0.015, 0.001), forme(z + 0.018, 0.005)], mat, soft=True, grain=grain)
    k.loft([forme(z + 0.0205, 0.004), forme(z + 0.0235, -0.001), forme(z + 0.0335, -0.001), forme(z + 0.0385, 0.003), forme(z + 0.0415, 0.016), forme(z + 0.0435, 0.05), forme(z + 0.0445, 0.1)], mat, soft=True, grain=grain)
    for s in (-1, 1):
        k.cyl(0.0115, 0.0115, 0.034, (s * x, yc, z - 0.001), charnieres, seg=16, bevel=0.003)


def chaine(k, x, y, z0, z1, mat, pas=0.0135):
    """Chaînette à billes verticale, de z1 (haut) à z0."""
    n = round((z1 - z0) / pas)
    k.tube([(x, y, z1 - pas * i / 2) for i in range(2 * n + 1)], [0.0029 if i % 2 else 0.0011 for i in range(2 * n + 1)], mat, seg=4)


@piece("wc_retro", "WC à réservoir haut et chaînette", "bathroom", "toilet", variants=BOIS, styles=["retro", "classique"],
       tags=["wc", "toilettes", "cuvette", "réservoir haut", "chasse d'eau", "chaînette", "laiton", "ancien"])
def wc_retro(k):
    c, or_, mur, k.net = "lib_ceramic", "lib_brass", 0.3, True
    k.loft([tranche(z, w, av, ar, 0.06, p, pf, 38) for z, w, av, ar, p, pf in (
        (0, 0.262, -0.142, 0.236, 3.2, 2.3), (0.004, 0.27, -0.146, 0.24, 3.2, 2.3), (0.022, 0.27, -0.146, 0.24, 3.2, 2.3), (0.03, 0.26, -0.14, 0.235, 3.2, 2.3), (0.036, 0.238, -0.128, 0.224, 3.2, 2.3),
        (0.06, 0.216, -0.116, 0.212, 3, 2.3), (0.13, 0.196, -0.106, 0.204, 3, 2.2), (0.2, 0.208, -0.134, 0.206, 3, 2.2), (0.26, 0.262, -0.192, 0.212, 3, 2.1), (0.315, 0.32, -0.238, 0.219, 3, 2.05),
        (0.355, 0.35, -0.262, 0.224, 3, 2.05), (0.366, 0.355, -0.266, 0.226, 3, 2.05), (0.372, 0.368, -0.274, 0.232, 3, 2.05), (0.393, 0.37, -0.275, 0.233, 3, 2.05), (0.399, 0.362, -0.271, 0.229, 3, 2.05))], c, soft=True)
    couvercle(k, 0.4005, lambda z, e: tranche(z, 0.376 - 2 * e, -0.28 + e, 0.142 - e, -0.05, 3.4, 2.05), "tint_oak", or_, grain=1, yc=0.158)
    # réservoir haut, couvercle mouluré, sur deux consoles à volute
    z, yr = 1.8, mur - 0.105
    k.loft([at_z(rounded_rect(w, d, 0.028, 4), zz, 0, mur - d / 2) for w, d, zz in ((0.36, 0.14, z), (0.385, 0.155, z + 0.006), (0.43, 0.185, z + 0.04), (0.452, 0.197, z + 0.085), (0.46, 0.2, z + 0.27))], c, soft=True)
    k.loft([at_z(rounded_rect(w, d, 0.02, 4), zz, 0, mur - d / 2) for w, d, zz in ((0.462, 0.201, z + 0.271), (0.49, 0.214, z + 0.277), (0.492, 0.215, z + 0.296), (0.478, 0.208, z + 0.305), (0.44, 0.186, z + 0.311))], c, soft=True)
    for s in (-1, 1):
        x = s * 0.15
        k.box((0.02, 0.006, 0.24), (x, mur - 0.003, z - 0.225), or_, r=0.002, seg=1)
        k.box((0.02, 0.165, 0.008), (x, mur - 0.0825, z - 0.007), or_, r=0.002, seg=1)
        k.sweep([(x, mur - 0.008, z - 0.215), (x, mur - 0.03, z - 0.14), (x, mur - 0.085, z - 0.095), (x, mur - 0.125, z - 0.055), (x, mur - 0.13, z - 0.03), (x, mur - 0.112, z - 0.024), (x, mur - 0.104, z - 0.041)], (0.012, 0.007), or_,
                up=(1, 0, 0), smooth=0.02, corner=0.002, tip=0)
    # tube de chasse et colliers
    k.tube([(0, yr, z + 0.004), (0, yr, z - 0.05)], [0.024, 0.021], or_, seg=16)
    k.tube([(0, yr, z - 0.02), (0, yr, 1.2), (0, yr, 0.62), (0, yr + 0.004, 0.5), (0, yr + 0.016, 0.42), (0, yr + 0.016, 0.372), (0, yr + 0.004, 0.345)], 0.0155, or_, seg=12, smooth=0.09)
    k.lathe([(0, 0), (0.024, 0), (0.026, 0.004), (0.026, 0.026), (0.019, 0.034), (0, 0.034)], (0, yr + 0.016, 0.376), or_, 16)
    for zc in (1.28, 0.78):
        k.cyl(0.0195, 0.0195, 0.014, (0, yr, zc), or_, seg=16, bevel=0.002)
        k.tube([(0, yr + 0.012, zc + 0.007), (0, mur - 0.002, zc + 0.007)], 0.0055, or_, seg=8)
        k.cyl(0.019, 0.017, 0.005, (0, mur, zc + 0.007), or_, seg=16, rot=(90, 0, 0), bevel=0.0015)
    # levier, chaînette et poignée de porcelaine
    xl, yl = 0.272, mur - 0.13
    k.tube([(0.225, yl, z + 0.225), (xl, yl, z + 0.222)], [0.0075, 0.006], or_, seg=8)
    k.tube([(xl, yl + 0.024, z + 0.226), (xl, yl, z + 0.222), (xl, yl - 0.05, z + 0.212)], [0.0045, 0.006, 0.0042], or_, seg=8)
    chaine(k, xl, yl - 0.047, 1.235, z + 0.21, or_)
    k.lathe([(0, 0), (0.0085, 0.0015), (0.0155, 0.012), (0.0165, 0.022), (0.0125, 0.045), (0.0085, 0.07), (0.0095, 0.082), (0.0065, 0.09), (0, 0.092)], (xl, yl - 0.047, 1.14), c, 16)
    k.cyl(0.0072, 0.005, 0.009, (xl, yl - 0.047, 1.229), or_, seg=10, bevel=0.001)


@piece("wc_carre", "WC carré à réservoir", "bathroom", "toilet", variants=LUNETTES, styles=["contemporain", "industriel", "japandi"],
       tags=["wc", "toilettes", "cuvette", "carré", "réservoir", "moderne", "sanitaire"])
def wc_carre(k):
    c, mur, k.net = "lib_ceramic", 0.325, True

    def base(z, w, av, p=9, pf=4.4):
        return tranche(z, w, av, mur, 0.05, p, pf, 48)
    k.loft([base(0, 0.282, -0.21), base(0.004, 0.29, -0.214), base(0.03, 0.292, -0.216), base(0.17, 0.306, -0.246), base(0.29, 0.332, -0.296), base(0.35, 0.348, -0.32), base(0.385, 0.354, -0.327),
            base(0.4, 0.355, -0.328), base(0.4055, 0.352, -0.326), base(0.408, 0.344, -0.321)], c, soft=True)
    couvercle(k, 0.4095, lambda z, e: tranche(z, 0.356 - 2 * e, -0.331 + e, 0.132 - e, -0.05, 9, 4.4, 48), "tint_lacquer", "lib_chrome", x=0.1, yc=0.146)

    def bloc(z, w, d):
        return at_z(rounded_rect(w, d, 0.018, 4), z, 0, mur - d / 2)
    k.loft([bloc(0.4065, 0.344, 0.146), bloc(0.41, 0.35, 0.149), bloc(0.77, 0.355, 0.152)], c)
    k.loft([bloc(0.7725, 0.356, 0.1525), bloc(0.7755, 0.362, 0.156), bloc(0.797, 0.362, 0.156), bloc(0.8015, 0.358, 0.153), bloc(0.803, 0.348, 0.146)], c, soft=True)
    y = mur - 0.08                                           # double touche carrée, à fleur
    k.plate(0.066, 0.042, 0.003, (0, y, 0.8025), "lib_chrome", corner=0.006, r=0.001)
    for x, w in ((-0.0125, 0.036), (0.0195, 0.022)):
        k.plate(w, 0.034, 0.003, (x, y, 0.8045), "lib_chrome", corner=0.003, r=0.0009, n=3)
    for s in (-1, 1):
        k.cyl(0.0125, 0.011, 0.004, (s * 0.1505, 0.16, 0.055), c, seg=16, rot=(0, 90 * s, 0))


# --------------------------------------------------------------------------- miroirs

def cerclage(k, contour, profil, at, mat):
    """Cadre d'un seul tenant le long d'un contour : contour(e) = points (x, z) écartés de e ; profil = [(e, avancée depuis le mur), …]."""
    rangs = [[(x, z, p) for x, z in contour(e)] for e, p in [*profil, profil[0]]]
    return k.loft(rangs, mat, at, caps=(False, False), rot=(90, 0, 0))


def glace(k, contour, y, z=0.0):
    """Miroir plan face à -Y, en y."""
    o = k.prism(contour, 0.004, (0, y + 0.004, z), "lib_mirror", r=0, rot=(90, 0, 0))
    o["sans_reflet"] = True
    return o


@piece("miroir_ovale", "Miroir ovale à cadre fin", "bathroom", "mirror", mount="wall", mount_height=1.12, variants=METAUX, styles=["classique", "retro", "contemporain"],
       tags=["salle de bain", "miroir", "ovale", "laiton", "mur", "entrée"])
def miroir_ovale(k):
    w, h = 0.53, 0.78
    glace(k, oval(w, h, 72), -0.012, 0.4)
    cerclage(k, lambda e: oval(w + 2 * e, h + 2 * e, 72), [(0.0095, 0), (0.0095, 0.021), (0.0082, 0.0225), (0.0042, 0.0225), (0.003, 0.0212), (0.003, 0.0175), (0.0015, 0.0162), (-0.003, 0.0162), (-0.0042, 0.015), (-0.0042, 0.006)],
             (0, 0, 0.4), "tint_brass")


@piece("miroir_etagere", "Miroir à tablette garnie", "bathroom", "mirror", mount="wall", mount_height=1.1, variants=BOIS, styles=["scandinave", "japandi", "bord-de-mer"],
       tags=["salle de bain", "miroir", "tablette", "étagère", "bois", "mur", "rangement"])
def miroir_etagere(k):
    b, w, h, zt = "tint_oak", 0.6, 0.66, 0.056
    glace(k, panneau(w - 0.03, h - 0.03, (0.004, 0.085, 0.085, 0.004), 8), -0.013, zt + 0.015)
    dehors, dedans = panneau(w, h, (0.008, 0.1, 0.1, 0.008), 8), [(x, z + 0.018) for x, z in panneau(w - 0.036, h - 0.036, (0.004, 0.082, 0.082, 0.004), 8)]
    k.holes(dehors, [dedans], 0.024, (0, 0, zt), b, r=0.0025, seg=2, rot=(90, 0, 0))
    k.box((w, 0.13, 0.02), (0, -0.065, zt - 0.022), b, r=0.003, grain=0)
    for s in (-1, 1):                                        # équerres et garde-corps
        k.box((0.016, 0.105, 0.003), (s * 0.24, -0.0545, zt - 0.0255), "lib_metal_black", r=0.0008, seg=1)
        k.box((0.016, 0.003, 0.056), (s * 0.24, -0.0025, zt - 0.0785), "lib_metal_black", r=0.0008, seg=1)
        k.tube([(s * 0.292, -0.122, zt - 0.003), (s * 0.292, -0.122, zt + 0.03)], 0.0026, "lib_metal_black", seg=8)
        k.tube([(s * 0.292, -0.122, zt + 0.028), (s * 0.292, -0.004, zt + 0.028)], 0.0024, "lib_metal_black", seg=8)
    k.tube([(-0.292, -0.122, zt + 0.028), (0.292, -0.122, zt + 0.028)], 0.0024, "lib_metal_black", seg=8)
    z = zt - 0.0018
    pot_feuillu(k, (-0.225, -0.074, z), 0.034, 0.058, "#e7ddcb", long=0.056)
    k.lathe([(0, 0), (0.031, 0), (0.033, 0.003), (0.034, 0.092), (0.032, 0.092), (0.031, 0.006), (0, 0.005)], (0.235, -0.066, z), "lib_glass", 24)
    for dx, penche, c in ((-0.009, -13, "#7e8f9c"), (0.008, 12, "#c98f6c")):
        brosse_a_dents(k, (0.235 + dx, -0.066, z + 0.006), penche, c)
    pompe(k, (0.15, -0.066, z), 0.13, 0.027, "lib_accent", "lib_metal_black", "#a5694a", cap=-30)
    k.cyl(0.026, 0.026, 0.026, (0.085, -0.07, z), "lib_accent", seg=22, color="#eee7da")
    k.cyl(0.0268, 0.0268, 0.013, (0.085, -0.07, z + 0.0265), "lib_accent", seg=22, color="#b08f5a")


@piece("miroir_arche_60", "Miroir arche à cadre profond", "bathroom", "mirror", mount="wall", mount_height=1.08, styles=["industriel", "contemporain", "mediterraneen"],
       variants=[("noir", "Noir", "#26272a"), ("laiton", "Laiton", "#b99555"), ("blanc", "Blanc", "#f0eee8"), ("terracotta", "Terracotta", "#ad6a4c")], tags=["salle de bain", "miroir", "arche", "arrondi", "métal", "mur", "entrée"])
def miroir_arche_60(k):
    w, h = 0.6, 0.9

    def arche(e):
        q = w + 2 * e
        return [(x, z - e) for x, z in panneau(q, h + 2 * e, (0.006, q / 2 - 0.0002, q / 2 - 0.0002, 0.006), 18)]
    glace(k, arche(-0.006), -0.014)
    cerclage(k, arche, [(0, 0), (0, 0.0365), (-0.0015, 0.038), (-0.0085, 0.038), (-0.01, 0.0365), (-0.01, 0.008)], (0, 0, 0), "tint_metal_black")
