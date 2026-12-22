"""Chambre d'enfant : peluches, coffre garni, tipi, jouets de bois, petits meubles, mobile et fanions.

Les peluches (`ours`, `lapin`) servent aussi aux lits cabane et bébé.
"""
import math

from mathutils import Vector

from kit import ellipse, piece, rounded_rect, smooth_path
from pieces.chambre import BOIS, caisse, linge_plie, panneau

DOUCEURS = [("blanc", "Blanc", "#f2f0ea"), ("sauge", "Vert sauge", "#a9b59c"), ("rose", "Rose poudré", "#dcb6a8"), ("bleu", "Bleu ciel", "#a3bac9")]
PELUCHES = [("miel", "Miel", "#c69a63"), ("ecru", "Écru", "#e9dfcc"), ("chocolat", "Chocolat", "#7c5842"), ("gris", "Gris", "#aaa7a1")]
VIVES = ("#d9775a", "#e3b04f", "#6f9aa8", "#8fa37c", "#c98f9a", "#efe6d2")
STYLES = ["scandinave", "classique"]


# --------------------------------------------------------------------------- formes rembourrées et couleurs

def boule(k, r, centre, mat, sx=1.0, sy=1.0, sz=1.0, seg=16, n=8, color=None, rot=(0, 0, 0)):
    """Boule plus ou moins aplatie, placée par son centre."""
    tours = [[(0, 0, -r * sz)]]
    for j in range(1, n):
        a = math.pi * j / n
        tours.append([(sx * r * math.sin(a) * math.cos(math.tau * i / seg), sy * r * math.sin(a) * math.sin(math.tau * i / seg), -sz * r * math.cos(a)) for i in range(seg)])
    return k.loft([*tours, [(0, 0, r * sz)]], mat, centre, rot=rot, color=color, soft=True)


def boudin(k, points, r0, r1, mat, color=None, seg=12):
    """Bras ou jambe rembourré : tube courbe aux deux bouts ronds, de rayon r0 puis r1."""
    ligne = smooth_path(points, 0.004)
    n, rayons, pts = len(ligne) - 1, [], []
    for t in (0, 0.03, 0.1, 0.24, 0.5, 0.76, 0.9, 0.97, 1):
        bout = min(t, 1 - t)
        r = r0 + (r1 - r0) * t
        rayons.append(r * (0.3 if bout == 0 else 0.62 if bout < 0.05 else 0.9 if bout < 0.15 else 1))
        pts.append(ligne[round(t * n)])
    return k.tube(pts, rayons, mat, seg=seg, color=color)


def bariole(k, o, fn):
    """Peint une pièce face par face, sans dégradé : fn(x, y, z) du centre de la face -> "#rrggbb"."""
    from kit import linear
    tone = o.data.attributes["tone"].data
    for p in o.data.polygons:
        rgb = (*linear(fn(*p.center)), 1)
        for i in p.loop_indices:
            tone[i].color = rgb
    return o


def etoile(r, creux=0.45, n=5):
    """Contour (x, y) d'une étoile un peu ronde, pointe en haut."""
    return [(q * math.cos(a), q * math.sin(a)) for i in range(2 * n) for q, a in ((r if i % 2 == 0 else r * creux, math.pi / 2 + math.pi * i / n),)]


# --------------------------------------------------------------------------- peluches

def ours(k, at=(0, 0, 0), echelle=1.0, cap=0.0, mat="tint_pile", color=None, clair="#f1e7d4", echarpe="#c0704f", oeil="lib_plastic_dark", laine="lib_wool", buste=False):
    """Ours en peluche assis, face à -Y, 29 cm : museau, oreilles et plantes claires, écharpe. buste = sans les jambes (caché dans un coffre)."""
    debut = len(k.parts)
    boule(k, 0.083, (0, 0.014, 0.088), mat, 1.0, 0.9, 1.08, 18, 9, color)
    boule(k, 0.069, (0, -0.004, 0.214), mat, 1.06, 0.95, 0.95, 18 if buste else 24, 9 if buste else 12, color)
    for s in (-1, 1):
        boule(k, 0.0245, (s * 0.054, 0.006, 0.271), mat, 1, 0.5, 1, 12, 6, color, rot=(0, s * 18, 0))
        boule(k, 0.0165, (s * 0.0535, -0.0045, 0.2695), "lib_fiber", 1, 0.3, 1, 10, 5, clair)
        boule(k, 0.0056, (s * 0.0262, -0.0655, 0.229), oeil, 1, 0.8, 1, 8, 5)
        boudin(k, [(s * 0.064, 0.006, 0.156), (s * 0.106, -0.022, 0.128), (s * 0.108, -0.064, 0.084)], 0.026, 0.029, mat, color)
        if buste:
            continue
        boudin(k, [(s * 0.042, -0.018, 0.041), (s * 0.077, -0.084, 0.039), (s * 0.094, -0.146, 0.045)], 0.037, 0.038, mat, color)
        boule(k, 0.0265, (s * 0.0945, -0.147, 0.0455), "lib_fiber", 1, 0.32, 1, 10, 5, clair, rot=(4, 0, s * 14))
    boule(k, 0.0315, (0, -0.063, 0.2015), "lib_fiber", 1.08, 0.82, 0.84, 12, 7, clair)
    boule(k, 0.0092, (0, -0.0885, 0.2115), oeil, 1.3, 0.7, 0.85, 10, 5)
    k.strands([[(0, -0.0898, 0.203), (0, -0.0895, 0.194)], [(-0.0085, -0.0868, 0.1895), (0, -0.0897, 0.1935), (0.0085, -0.0868, 0.1895)]], 0.0011, oeil)
    if echarpe:
        k.tube([(0.0555 * math.cos(a), 0.004 + 0.0525 * math.sin(a), 0.1595 + 0.004 * math.sin(a)) for a in (math.tau * i / 18 for i in range(18))], 0.0125, laine, closed=True, seg=8, color=echarpe)
        for x, dx, l in ((0.018, 0.012, 0.062), (0.026, 0.028, 0.05)):
            k.sheet([[(x + dx * t + u * (0.0095 + 0.004 * t), -0.056 - 0.026 * math.sin(math.pi * 0.62 * t) - 0.003 * (1 - u * u), 0.163 - l * t) for u in (-1, 0, 1)] for t in (1, 0.66, 0.33, 0)], laine, thick=0.0045, color=echarpe)
    k.group(debut, at, (0, 0, cap), echelle)


def lapin(k, at=(0, 0, 0), echelle=1.0, cap=0.0, mat="tint_boucle", color=None, pull="#d2a24c", rose="#e2b7a8", oeil="lib_plastic_dark", laine="lib_wool"):
    """Lapin à longues oreilles, assis, en petit pull de laine : une oreille droite, l'autre qui retombe."""
    debut = len(k.parts)
    boule(k, 0.068, (0, 0.01, 0.083), laine, 0.98, 0.86, 1.12, 18, 9, pull)
    k.tube([(0.04 * math.cos(a), 0.003 + 0.0375 * math.sin(a), 0.1515) for a in (math.tau * i / 16 for i in range(16))], 0.0105, laine, closed=True, seg=8, color=pull)
    boule(k, 0.057, (0, -0.002, 0.2), mat, 1.0, 0.96, 0.98, 18, 9, color)
    boule(k, 0.022, (0, -0.0485, 0.1865), mat, 1.15, 0.75, 0.85, 12, 6, color)
    boule(k, 0.0055, (0, -0.0655, 0.193), "lib_fiber", 1.35, 0.7, 0.9, 8, 5, rose)
    oreilles = {-1: [(-0.024, 0.004, 0.246), (-0.031, 0.006, 0.283), (-0.036, 0.007, 0.32), (-0.038, 0.005, 0.352), (-0.038, 0.003, 0.376)],
                1: [(0.026, 0.004, 0.244), (0.036, 0.004, 0.276), (0.053, 0.0, 0.296), (0.073, -0.008, 0.29), (0.084, -0.015, 0.265), (0.088, -0.02, 0.236)]}
    for s, ligne in oreilles.items():
        largeur = [(0.55, 0.9), (0.95, 1), (1, 1), (0.95, 0.9), (0.75, 0.75), (0.16, 0.4)] if s > 0 else [(0.55, 0.9), (1, 1), (0.98, 0.9), (0.7, 0.75), (0.14, 0.4)]
        k.sweep(ligne, ellipse(0.043, 0.015, 12), mat, up=(0, -1, 0.25), scale=largeur, tip=0.003, smooth=0.0115, color=color, soft=True)
        interieur = [Vector(p) + Vector((0, -0.0052, 0.0016)) for p in ligne[:-1]] + [Vector(ligne[-1]).lerp(Vector(ligne[-2]), 0.35) + Vector((0, -0.0042, 0.0013))]
        k.sweep(interieur, ellipse(0.0235, 0.0075, 10), "lib_fiber", up=(0, -1, 0.25), scale=largeur, tip=0.002, smooth=0.0125, color=rose, soft=True)
        boule(k, 0.0052, (s * 0.0235, -0.0485, 0.2115), oeil, 1, 0.8, 1, 8, 5)
        boudin(k, [(s * 0.052, 0.004, 0.137), (s * 0.086, -0.016, 0.108), (s * 0.08, -0.05, 0.078)], 0.0215, 0.0215, laine, pull, 10)
        boule(k, 0.0195, (s * 0.077, -0.0635, 0.07), mat, 1, 1, 1, 12, 6, color)
        boudin(k, [(s * 0.036, -0.012, 0.03), (s * 0.055, -0.076, 0.028), (s * 0.066, -0.132, 0.03)], 0.027, 0.025, mat, color)
        boule(k, 0.0265, (s * 0.067, -0.14, 0.039), mat, 0.86, 0.72, 1.35, 12, 6, color)
    boule(k, 0.021, (0, 0.069, 0.034), "lib_fiber", 1, 1, 1, 12, 6, "#f4eee2")
    k.group(debut, at, (0, 0, cap), echelle)


@piece("peluche_ours", "Ours en peluche", "leisure", "toy", mount="surface", variants=PELUCHES, styles=STYLES, tags=["enfant", "bébé", "chambre d'enfant", "peluche", "doudou", "ours", "jouet"])
def peluche_ours(k):
    ours(k)


@piece("peluche_lapin", "Lapin en peluche", "leisure", "toy", mount="surface", variants=[("creme", "Crème", "#efe6d6"), ("gris", "Gris", "#b1aea8"), ("rose", "Rose poudré", "#dcb8aa"), ("noisette", "Noisette", "#b48d6b")], styles=STYLES,
       tags=["enfant", "bébé", "chambre d'enfant", "peluche", "doudou", "lapin", "jouet"])
def peluche_lapin(k):
    lapin(k)


# --------------------------------------------------------------------------- petits jouets

def ballon(k, at, r, couleurs=("#d9775a", "#f3ead8", "#6f9aa8", "#f3ead8", "#e3b04f", "#f3ead8")):
    """Ballon à six quartiers, deux pastilles aux pôles."""
    o = boule(k, r, (at[0], at[1], at[2] + r), "lib_accent", seg=18, n=10, rot=(28, 18, 0))
    return bariole(k, o, lambda x, y, z: "#d9775a" if abs(z) > 0.95 * r else couleurs[int((math.atan2(y, x) + math.pi) / math.tau * 6) % 6])


def cube(k, x, y, z, a, color, cap=0.0, mat="lib_accent", motif=None):
    """Cube de bois aux arêtes rondes, avec une pastille claire sur la face avant."""
    debut = len(k.parts)
    k.box((a, a, a), (0, 0, 0), mat, r=a * 0.07, color=color)
    if motif:
        k.prism(motif(a * 0.3), 0.0006, (0, -a / 2 + 0.0002, a / 2), "lib_accent", r=0, rot=(90, 0, 0), color="#f6efe0")
    k.group(debut, (x, y, z), (0, 0, cap))


def auto(k, at, cap=0.0, echelle=1.0, mat="tint_lacquer", color=None, roue="lib_pine"):
    """Petite voiture de bois ronde, 17 cm, qui roule vers -X."""
    debut = len(k.parts)
    profil = smooth_path([(-0.082, 0.024), (-0.086, 0.042), (-0.072, 0.053), (-0.042, 0.0575), (-0.024, 0.077), (-0.003, 0.0865), (0.03, 0.085), (0.052, 0.074), (0.066, 0.057), (0.082, 0.05), (0.085, 0.034), (0.08, 0.022), (0.03, 0.0195), (-0.04, 0.0195)], 0.009, closed=True)
    k.prism([(p.x, p.y) for p in profil], 0.062, (0, 0.031, 0), mat, r=0.009, rot=(90, 0, 0), color=color)
    for x, w, h in ((-0.013, 0.024, 0.0165), (0.021, 0.032, 0.0165)):  # vitres peintes, un rien en relief
        for s in (-1, 1):
            k.prism(panneau(w, h, (0.003, 0.0065, 0.0065, 0.003), 3), 0.0008, (x, 0.0004 + s * 0.0311, 0.0585), "lib_paper", r=0, rot=(90, 0, 0), color="#e9eef0")
    for x in (-0.049, 0.05):
        k.cyl(0.0035, 0.0035, 0.078, (x, 0.039, 0.0215), roue, seg=8, rot=(90, 0, 0))
        for s in (-1, 1):
            y = s * 0.0325 + (0.0065 if s > 0 else -0.0065)
            k.lathe([(0, -0.0065), (0.018, -0.0065), (0.0212, -0.0045), (0.0212, 0.0045), (0.018, 0.0065), (0.0075, 0.0065), (0.006, 0.0085), (0, 0.0085)], (x, y, 0.0215), roue, 22, rot=(90 * -s, 0, 0))
    k.group(debut, at, (0, 0, cap), echelle)


@piece("voiture_bois", "Petite voiture en bois", "leisure", "toy", mount="surface", variants=[("rouge", "Rouge brique", "#c4604a"), ("bleu", "Bleu", "#6d95a8"), ("vert", "Vert sauge", "#94a585"), ("jaune", "Jaune", "#dfb04f")], styles=STYLES,
       tags=["enfant", "chambre d'enfant", "jouet", "voiture", "bois"])
def voiture_bois(k):
    auto(k, (0, 0, 0))


@piece("cubes_bois", "Cubes en bois empilés", "leisure", "toy", mount="surface", variants=[("sauge", "Vert sauge", "#a3b294"), ("terracotta", "Terracotta", "#cf8263"), ("bleu", "Bleu", "#7fa0b2"), ("jaune", "Jaune", "#e0b45c")], styles=STYLES,
       tags=["enfant", "chambre d'enfant", "jouet", "cubes", "bois", "construction"])
def cubes_bois(k):
    m, a, bois = "tint_lacquer", 0.045, "lib_pine"
    disque, astre = (lambda r: ellipse(2 * r, 2 * r, 18)), (lambda r: etoile(r * 1.2))

    def bloc(x, z, mat, color=None, cap=0.0, y=0.0):
        k.box((a, a, a), (x, y, z), mat, r=0.0032, rot=(0, 0, cap), color=color)
        return z + a
    z1 = [bloc(-0.05, 0, m, None, 3), bloc(0.0, 0, bois, None, -4), bloc(0.052, 0, m, "#c9c2b5", 5)]
    k.prism(disque(0.0125), 0.0006, (0.0, -0.0225, 0.0225), m, r=0, rot=(90, 0, -4))
    z2 = [bloc(-0.024, z1[0], m, "#a49c8f", -6), bloc(0.027, z1[1], bois, None, 8)]
    k.prism(astre(0.0125), 0.0006, (0.0303, -0.0224, z1[1] + a / 2), m, r=0, rot=(90, 0, 8))
    z3 = bloc(0.003, z2[0], m, None, 14)
    k.prism([(-0.0255, 0), (0.0255, 0), (0, 0.031)], a, (0.003 + a / 2 * math.sin(math.radians(-10)), a / 2 * math.cos(math.radians(-10)), z3), bois, r=0.0025, rot=(90, 0, -10))
    arc = [(-0.045, 0), (-0.0225, 0), *[(-0.0225 * math.cos(math.pi * i / 10), 0.0225 * math.sin(math.pi * i / 10)) for i in range(11)][1:-1], (0.0225, 0), (0.045, 0), (0.045, 0.045), (-0.045, 0.045)]
    k.prism(arc, a, (0.128, 0.034, 0), bois, r=0.0025, rot=(90, 0, 22))
    k.cyl(0.0155, 0.0155, 0.052, (0.131, 0.013, 0.0455), m, seg=24, bevel=0.0025, color="#c9c2b5")
    k.cyl(0.0225, 0.0225, a, (-0.125, 0.0225, 0.0225), m, seg=28, bevel=0.0028, rot=(90, 0, -28), color="#dcd5c8")
    bloc(-0.112, 0, bois, None, 33, y=-0.055)
    k.prism([(-0.0225, 0), (0.0225, 0), (-0.0225, 0.0445)], a, (0.075, -0.035, 0), m, r=0.0025, rot=(90, 0, -24), color="#b0a89a")


# --------------------------------------------------------------------------- coffre et bibliothèque

def planche_ondulee(k, w, t, hauteur, at, mat, r=0.004, n=20):
    """Planche debout dont le chant du haut suit hauteur(x), arêtes rondes ; assez de points pour des ombres régulières. at = milieu du bas, face avant."""
    tours = []
    for x, e in [(-w / 2, r), (-w / 2 + r * 0.3, r * 0.3), *((-w / 2 + r + (w - 2 * r) * i / n, 0) for i in range(n + 1)), (w / 2 - r * 0.3, r * 0.3), (w / 2, r)]:
        h = hauteur(x) - e
        avant = [(e + r * 0.7, e), (e, e + r * 0.7), (e, h * 0.22), (e, h * 0.5), (e, h * 0.8), (e, h - r), (e + r * 0.3, h - r * 0.3), (e + r, h)]
        tours.append([(x, y, z) for y, z in avant] + [(x, t - y, z) for y, z in avant[::-1]])
    return k.loft(tours, mat, at, grain=0)


@piece("coffre_jouets", "Coffre à jouets", "storage", "toy", variants=DOUCEURS, styles=STYLES, tags=["enfant", "chambre d'enfant", "coffre", "jouets", "rangement"])
def coffre_jouets(k):
    m, bois, w, d, h, z, t = "tint_lacquer", "lib_pine", 0.8, 0.42, 0.4, 0.035, 0.017
    planche_ondulee(k, w, t, lambda x: h - 0.03 * (1 + math.cos(math.pi * x / 0.27)) if abs(x) < 0.27 else h, (0, -d / 2, z), m)
    k.box((w, t, h), (0, d / 2 - t / 2, z), m, r=0.004)
    for s in (-1, 1):                                        # côtés percés d'une prise de main
        prise = [(x, y + h - 0.085) for x, y in rounded_rect(0.095, 0.03, 0.0149, 6)]
        k.holes(panneau(d - 2 * t, h), [prise], t, (s * (w / 2) - (t if s > 0 else 0), 0, z), m, r=0.003, rot=(90, 0, 90))
        for y in (-0.14, 0.14):
            k.cyl(0.021, 0.024, z + 0.001, (s * 0.33, y, 0), bois, seg=20, bevel=0.004)
    k.box((w - 2 * t, d - 2 * t, 0.012), (0, 0, z + 0.004), bois, r=0)
    debut = len(k.parts)                                     # couvercle ouvert, charnière en haut du dos
    k.plate(w + 0.02, d + 0.012, 0.018, (0, -d / 2 - 0.004, 0), bois, corner=0.03, r=0.005)
    k.group(debut, (0, d / 2 - 0.02, z + h + 0.003), (-84, 0, 0))
    for s in (-1, 1):
        k.tube([(s * 0.372, 0.03, z + h - 0.03), (s * 0.372, 0.1, z + h + 0.075), (s * 0.372, 0.166, z + h + 0.17)], 0.0042, "lib_brass", seg=8)
    fond = z + 0.016                                         # ce qui dépasse : ours, ballon, cubes, albums, auto
    ours(k, (-0.21, 0.02, fond + 0.17), 1.0, -12, "lib_fiber", "#c69a63", echarpe="#7f9aa6", oeil="lib_accent", laine="lib_fiber", buste=True)
    for s in (-1, 1):                                        # yeux et truffe sombres, peints : la peluche n'a que deux matières ici
        boule(k, 0.0062, (-0.21 + s * 0.0262 * 0.978 - 0.0655 * 0.208, 0.02 - 0.0655 * 0.978 - s * 0.0262 * 0.208 - 0.0008, fond + 0.399), "lib_accent", 1, 0.8, 1, 8, 5, "#26221f")
    boule(k, 0.0098, (-0.21 - 0.0885 * 0.208, 0.02 - 0.0885 * 0.978 - 0.0006, fond + 0.3815), "lib_accent", 1.3, 0.7, 0.85, 10, 5, "#26221f")
    ballon(k, (0.02, 0.045, fond + 0.15), 0.105)
    for i, (x, y, zz, c) in enumerate(((0.19, -0.1, 0.255, VIVES[1]), (0.25, -0.085, 0.262, VIVES[2]), (0.212, -0.078, 0.31, VIVES[0]), (0.105, -0.13, 0.245, VIVES[3]))):
        cube(k, x, y, fond + zz, 0.055, c, 14 * i - 12, motif=(lambda r: etoile(r * 1.2)) if i % 2 else (lambda r: ellipse(2 * r, 2 * r, 16)))
    for x, c, a in ((0.29, VIVES[4], -8), (0.262, VIVES[5], -5), (0.236, "#7d92a0", -3)):
        k.box((0.012, 0.2, 0.27), (x, 0.08, fond + 0.14), "lib_accent", r=0.0015, seg=1, rot=(-6, a, 0), color=c)
    k.box((w - 2 * t - 0.002, d - 2 * t - 0.002, 0.004), (0, 0, fond + 0.2), bois, r=0, color="#5e554a")


def album(k, x, y, z, w, h, color, motif, teinte, penche, ep=0.011):
    """Album illustré vu de face, posé debout et penché en arrière : plats, tranche crème, un motif simple."""
    debut = len(k.parts)
    k.box((w, 0.002, h), (0, 0.001, 0), "lib_accent", r=0, color=color)
    k.box((w, 0.002, h), (0, ep - 0.001, 0), "lib_accent", r=0, color=color)
    k.box((0.0022, ep, h), (-w / 2 + 0.0011, ep / 2, 0), "lib_accent", r=0, color=color)
    k.box((w - 0.006, ep - 0.004, h - 0.007), (-0.0015, ep / 2, 0.0035), "lib_accent", r=0, color="#f5efe1")
    k.box((w * 0.56, 0.0008, h * 0.075), (0, -0.0002, h * 0.83), "lib_accent", r=0, color=teinte)
    if motif == "lune":
        k.prism(ellipse(w * 0.5, w * 0.5, 20), 0.0008, (0, 0.0002, h * 0.44), "lib_accent", r=0, rot=(90, 0, 0), color=teinte)
        k.prism(ellipse(w * 0.4, w * 0.4, 18), 0.0008, (w * 0.09, -0.0004, h * 0.47), "lib_accent", r=0, rot=(90, 0, 0), color=color)
    elif motif == "mont":
        k.prism([(-w * 0.46, 0), (w * 0.46, 0), (w * 0.12, h * 0.42), (-w * 0.06, h * 0.26), (-w * 0.2, h * 0.34)], 0.0008, (0, 0.0002, 0.006), "lib_accent", r=0, rot=(90, 0, 0), color=teinte)
        k.prism(ellipse(w * 0.2, w * 0.2, 14), 0.0008, (-w * 0.2, 0.0002, h * 0.62), "lib_accent", r=0, rot=(90, 0, 0), color=teinte)
    elif motif == "etoile":
        k.prism(etoile(w * 0.27), 0.0008, (0, 0.0002, h * 0.43), "lib_accent", r=0, rot=(90, 0, 0), color=teinte)
    else:                                                    # maison
        k.prism([(-w * 0.24, 0), (w * 0.24, 0), (w * 0.24, h * 0.3), (0, h * 0.5), (-w * 0.24, h * 0.3)], 0.0008, (0, 0.0002, h * 0.14), "lib_accent", r=0, rot=(90, 0, 0), color=teinte)
    k.group(debut, (x, y, z), (-penche, 0, 0))


@piece("etagere_livres_enfant", "Bibliothèque enfant à albums", "storage", "shelf", variants=[BOIS[0], BOIS[3], BOIS[1], ("sauge", "Vert sauge", "#a9b59c")], styles=STYLES,
       tags=["enfant", "chambre d'enfant", "bibliothèque", "étagère", "livres", "albums", "présentoir"])
def etagere_livres_enfant(k):
    m, w, h, d, e, pas_z = "tint_oak", 0.72, 1.0, 0.3, 0.018, 0.234
    cote = [(-d / 2, 0), (d / 2, 0), (d / 2, h - 0.03), (d / 2 - 0.03, h), (0.075, h), (0.05, h - 0.018), (-d / 2, 0.17)]
    for s in (-1, 1):
        k.prism(cote, e, (s * w / 2 - (e if s > 0 else 0), 0, 0), m, r=0.004, rot=(90, 0, 90))
    li, penche = w - 2 * e, 13
    k.box((li, 0.012, h - 0.1), (0, d / 2 - 0.016, 0.05), m, r=0, grain=0)
    livres = [("#e3b04f", "lune", "#fbf3df"), ("#6f9aa8", "mont", "#f3ead8"), ("#efe6d2", "maison", "#d9775a"), ("#d9775a", "etoile", "#f7e3b0"), ("#8fa37c", "maison", "#f3ead8"), ("#3f5566", "lune", "#f0d58e"),
              ("#c98f9a", "mont", "#fbf0e2"), ("#efe6d2", "etoile", "#6f9aa8"), ("#7a9a94", "lune", "#f6ecd6"), ("#e8c9a8", "mont", "#a0563f"), ("#5d7f8f", "maison", "#f2dfb2"), ("#d8a08d", "etoile", "#fdf5e6")]
    for i in range(4):
        z, y = 0.055 + pas_z * i, -d / 2 + 0.018 + 0.052 * i
        k.box((li, 0.058, 0.013), (0, y + 0.032, z), m, r=0.0015)
        k.box((li, 0.012, 0.042), (0, y + 0.006, z - 0.004), m, r=0.003)
        k.box((li, 0.008, 0.215), (0, y + 0.0505, z + 0.0135), m, r=0, rot=(-penche, 0, 0), grain=0)
        x = -li / 2 + 0.012
        for j in range(3):
            c, motif, t = livres[(i * 3 + j) % 12]
            lb, hb = (0.19, 0.2, 0.2)[(i + j) % 3], (0.213, 0.19, 0.203)[(i * 2 + j) % 3]
            pas = (li - 0.024) / 3
            album(k, x + pas * (j + 0.5), y + 0.021, z + 0.0135, min(lb, pas - 0.012), hb, c, motif, t, penche)


# --------------------------------------------------------------------------- tipi

@piece("tipi", "Tipi d'enfant", "leisure", "toy", variants=[("ecru", "Écru", "#ebe2d0"), ("sauge", "Vert sauge", "#aab69d"), ("rose", "Rose poudré", "#dcb7a9"), ("moutarde", "Moutarde", "#d3a653")], styles=STYLES,
       tags=["enfant", "chambre d'enfant", "tipi", "tente", "cabane", "jeu", "lecture", "jardin"])
def tipi(k):
    m, bois, b, zc = "tint_cotton", "lib_pine", 0.56, 1.36       # demi-côté au sol, hauteur du croisement
    coins = [Vector((sx * b, sy * b, 0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    noeud = Vector((0, 0, zc + 0.05))
    for i, c in enumerate(coins):
        sens = (noeud + Vector((0.016 * (-1) ** i, 0.016 * (-1) ** (i // 2), 0)) - c).normalized()
        k.tube([c, c + sens * 1.72], [0.0125, 0.0115], bois, seg=12)
    k.tube([(0.034 * math.cos(math.tau * i / 14), 0.034 * math.sin(math.tau * i / 14), zc + 0.045 + 0.006 * math.sin(math.tau * i / 7)) for i in range(14)], 0.007, "lib_jute", closed=True, seg=7)

    def bord(c, z):                                          # point de la toile sur une perche, à la hauteur z
        q = c.lerp(noeud, z / noeud.z)
        return q * 1.0 + Vector((c.x, c.y, 0)).normalized() * 0.014
    hauteurs = [0.012, 0.1, 0.24, 0.4, 0.58, 0.78, 1.0, 1.2, zc - 0.005]
    for a, bb in ((coins[1], coins[2]), (coins[2], coins[3]), (coins[3], coins[0])):
        dehors = ((a + bb) / 2).normalized()
        rangs = []
        for z in hauteurs:
            p, q = bord(a, z), bord(bb, z)
            rangs.append([p.lerp(q, u) - dehors * (0.035 * math.sin(math.pi * u) * math.sin(math.pi * min(1, z / zc)) - 0.008 * math.sin(3 * math.pi * u) * (1 - z / zc)) for u in (i / 8 for i in range(9))])
        k.sheet(rangs, m, thick=0.0035)
    ouverture = [(0.012, 0.42), (0.1, 0.36), (0.24, 0.27), (0.4, 0.16), (0.52, 0.11), (0.6, 0.17), (0.74, 0.44), (0.88, 0.7), (1.02, 0.9), (1.14, 0.985), (zc - 0.005, 0.99)]
    for s, c in ((-1, coins[0]), (1, coins[1])):                 # deux pans de façade, retenus sur les côtés par une embrasse
        rangs = []
        for z, f in ouverture:
            p = bord(c, z)
            pli = (1 - f) * 0.03
            ligne = [Vector((p.x * (1 - f * u), p.y - pli * (0.35 + math.sin(math.pi * 3.5 * u)) - 0.004, z)) for u in (i / 8 for i in range(9))]
            rangs.append(ligne if s < 0 else ligne[::-1])
        k.sheet(rangs, m, thick=0.0035)
        p = bord(c, 0.52)
        k.tube([(p.x * 0.945 + 0.036 * math.cos(math.tau * i / 14), p.y - 0.012 + 0.032 * math.sin(math.tau * i / 14), 0.52) for i in range(14)], 0.0062, "lib_jute", closed=True, seg=7)
    k.cushion(0.98, 0.98, 0.045, (0, 0.04, 0.001), "lib_fiber", r=0.021, crown=0.006, res=0.2, color="#f1eadc")
    coussins = ((-0.17, 0.15, 0.38, "#d3a08d", 64, 12), (0.16, 0.16, 0.4, "#8ea1ab", 68, -9), (0.03, 0.0, 0.3, "#e2c078", 46, 6))
    for x, y, c, teinte, pente, cap in coussins:
        debut = len(k.parts)
        k.pillow(c, c, (0, 0, 0), "lib_weave", puff=0.13, color=teinte, budget=500)
        k.group(debut, (0, 0, c / 2), (90, 0, 0))
        k.group(debut, (x, y, 0.05), (pente - 90, 0, cap))
    fil = [(-0.2 + 0.4 * i / 8, -0.335 - 0.006, 0.86 - 0.05 * math.sin(math.pi * i / 8)) for i in range(9)]
    for i, (x, y, z) in enumerate(fil[1:-1]):                    # petits pompons au-dessus de l'entrée
        boule(k, 0.017, (x, y - 0.012, z - 0.012), "lib_fiber", seg=10, n=6, color=VIVES[i % 5])
    k.tube(fil, 0.0022, "lib_jute", seg=5)


# --------------------------------------------------------------------------- petit bureau, table à langer

def crayons(k, at, r=0.024, h=0.07, mat="lib_accent", color="#f1e8d6"):
    """Pot de crayons de couleur, mines en l'air."""
    x, y, z = at
    k.lathe([(0, 0), (r * 0.94, 0), (r, 0.003), (r, h), (r * 0.9, h), (r * 0.88, 0.006), (0, 0.006)], at, mat, 20, color=color)
    for i in range(7):
        a = math.tau * i / 7 + 0.3
        q, haut = r * 0.6, h + 0.03 + 0.012 * ((i * 3) % 4)
        pied, bout = Vector((x - 0.3 * q * math.cos(a), y - 0.3 * q * math.sin(a), z + 0.008)), Vector((x + 1.25 * q * math.cos(a), y + 1.25 * q * math.sin(a), z + haut))
        k.tube([pied, pied.lerp(bout, 0.9), bout], [0.0034, 0.0034, 0.0007], mat, seg=6, color=VIVES[i % 5] if i % 6 else "#3f5566")


def dessin(k, x, y, z):
    """Dessin d'enfant au crayon, à plat à la hauteur z : maison, soleil, arbre et herbe."""
    def trait(color, *lignes):
        k.strands([[(x + a, y + b, z) for a, b in li] for li in lignes], 0.0012, "lib_accent", seg=4, color=color)
    rond = [(0.075 + 0.0165 * math.cos(math.tau * i / 12), 0.072 + 0.016 * math.sin(math.tau * i / 12)) for i in range(13)]
    trait("#c9573f", [(-0.062, -0.045), (-0.064, 0.012), (-0.021, 0.05), (0.02, 0.012), (0.018, -0.045), (-0.062, -0.045)], [(-0.064, 0.012), (0.02, 0.012)])
    trait("#4f7f96", [(-0.031, -0.045), (-0.03, -0.014), (-0.011, -0.015), (-0.011, -0.045)], [(-0.052, -0.012), (-0.052, 0.002), (-0.038, 0.002), (-0.038, -0.012), (-0.052, -0.012)])
    trait("#e0a52c", rond, *[[(0.075 + 0.021 * math.cos(a), 0.072 + 0.021 * math.sin(a)), (0.075 + 0.032 * math.cos(a), 0.072 + 0.032 * math.sin(a))] for a in (math.tau * i / 8 for i in range(8))])
    trait("#5f8a58", [(-0.115 + 0.0105 * i, -0.055 + (0.011 if i % 2 else 0)) for i in range(23)], [(0.068 + 0.024 * math.cos(math.tau * i / 9), 0.006 + 0.021 * math.sin(math.tau * i / 9) + 0.004 * (i % 2)) for i in range(10)])
    trait("#8a5a3c", [(0.063, -0.05), (0.064, -0.015)], [(0.073, -0.05), (0.072, -0.015)])


def chaise_enfant(k, m, bois, at, cap=0.0):
    """Petite chaise d'école, assise à 30 cm, dossier percé d'une prise de main vers -Y."""
    debut = len(k.parts)
    k.plate(0.3, 0.28, 0.016, (0, 0, 0.288), m, corner=0.065, r=0.0055)
    k.legs(0.3, 0.28, 0.29, bois, 0.0145, 0.0105, splay=9, inset=0.05)
    for s in (-1, 1):
        k.tube([(s * 0.1, -0.106, 0.29), (s * 0.1, -0.152, 0.52)], [0.0105, 0.009], bois, seg=12)
    prise = [(x, y + 0.105) for x, y in rounded_rect(0.085, 0.024, 0.0119, 5)]
    k.holes(panneau(0.3, 0.15, (0.05, 0.065, 0.065, 0.05), 6), [prise], 0.013, (0, -0.105, 0.402), m, r=0.0045, seg=2, rot=(101, 0, 0))
    k.group(debut, at, (0, 0, cap))


@piece("bureau_enfant", "Petit bureau et sa chaise", "table", "desk", variants=DOUCEURS, styles=STYLES, tags=["enfant", "chambre d'enfant", "bureau", "chaise", "dessin", "école"])
def bureau_enfant(k):
    m, bois, w, d, h = "tint_lacquer", "lib_pine", 0.8, 0.5, 0.54
    k.plate(w, d, 0.018, (0, 0, h - 0.018), m, corner=0.04, r=0.0055)
    zc, lc = h - 0.018 - 0.098, w - 0.09                      # case ouverte sous le plateau
    k.box((lc, d - 0.1, 0.012), (0, 0.02, zc), m, r=0.002)
    for x in (-lc / 2 + 0.006, 0.09, lc / 2 - 0.006):
        k.box((0.012, d - 0.102, 0.0865), (x, 0.02, zc + 0.0118), m, r=0.002)
    k.box((lc - 0.02, 0.008, 0.0865), (0, d / 2 - 0.038, zc + 0.0118), m, r=0)
    for i, c in enumerate((VIVES[2], VIVES[5], VIVES[0])):
        k.box((0.25 - 0.02 * i, 0.19 - 0.01 * i, 0.011), (-0.16 + 0.006 * i, -0.055, zc + 0.0125 + 0.0112 * i), "lib_accent", r=0.0015, seg=1, rot=(0, 0, 3 - 4 * i), color=c)
    k.box((0.17, 0.12, 0.05), (0.225, -0.075, zc + 0.0125), "lib_accent", r=0.006, rot=(0, 0, 4), color=VIVES[1])
    k.legs(w, d, zc + 0.003, bois, 0.019, 0.0125, splay=8, inset=0.075)
    yr, zr = d / 2 - 0.052, h + 0.052                         # rouleau de papier à dessin
    for s in (-1, 1):
        k.prism(panneau(0.05, 0.08, (0.002, 0.0245, 0.0245, 0.002), 5), 0.014, (s * 0.197 - 0.007, yr, h - 0.0005), bois, r=0.003, rot=(90, 0, 90))
    k.cyl(0.0075, 0.0075, 0.42, (-0.21, yr, zr), bois, seg=14, rot=(0, 90, 0))
    k.cyl(0.0265, 0.0265, 0.34, (-0.17, yr, zr), "lib_paper", seg=24, rot=(0, 90, 0), color="#f7f1e4")
    coupe = [(yr, zr + 0.0272), (yr - 0.0185, zr + 0.0195), (yr - 0.0275, zr), (yr - 0.033, zr - 0.024), (yr - 0.046, h + 0.0085), (yr - 0.07, h + 0.0022), (0, h + 0.0016), (-d / 2 + 0.012, h + 0.0016), (-d / 2 - 0.0035, h - 0.003), (-d / 2 - 0.0075, h - 0.022), (-d / 2 - 0.006, h - 0.048)]
    k.sheet([[(x, y, z) for x in (0.165, 0, -0.165)] for y, z in coupe], "lib_paper", thick=0.0006, color="#fbf7ee")
    dessin(k, 0.0, -0.06, h + 0.0018)
    crayons(k, (0.29, 0.1, h))
    k.tube([(0.2, -0.13, h + 0.0036), (0.262, -0.075, h + 0.0036), (0.272, -0.066, h + 0.0036)], [0.0034, 0.0034, 0.0007], "lib_accent", seg=6, color=VIVES[0])
    chaise_enfant(k, m, bois, (-0.03, -0.35, 0), 9)
    k.surface(h)


@piece("table_a_langer", "Commode à langer", "storage", "dresser", variants=DOUCEURS, styles=STYLES, tags=["enfant", "bébé", "chambre d'enfant", "table à langer", "commode", "matelas à langer", "tiroirs"])
def table_a_langer(k):
    m, bois, w, d, z, h, e = "tint_lacquer", "lib_pine", 0.86, 0.52, 0.15, 0.73, 0.018
    caisse(k, w, d, h, (0, 0, z), m, ep=e, r=0.003, dos=m)
    k.box((w - 2 * e, d - 0.03, 0.016), (0, 0.004, z + 0.485), m, r=0.002)
    for i in range(2):                                       # deux grands tiroirs sous la niche
        k.front(w - 2 * e - 0.006, 0.2292, (0, -d / 2 + 0.002, z + e + 0.003 + 0.2322 * i), m, t=0.018, r=0.0025)
        for s in (-1, 1):
            k.lathe([(0, 0), (0.0085, 0), (0.0085, 0.008), (0.0175, 0.0135), (0.0195, 0.02), (0.0165, 0.0265), (0, 0.028)], (s * 0.2, -d / 2 + 0.0022, z + e + 0.127 + 0.2322 * i), bois, 22, rot=(90, 0, 0))
    k.legs(w, d, z + 0.003, bois, 0.021, 0.014, splay=8, inset=0.07)
    zt, th = z + h, 0.105                                     # rebords du plan à langer
    for s in (-1, 1):
        k.prism(panneau(d, th, (0.002, 0.004, 0.075, 0.002), 7), 0.016, (s * (w / 2 - 0.008) - 0.008, 0, zt - 0.0005), m, r=0.004, rot=(90, 0, 90))
    k.box((w - 0.0325, 0.016, th - 0.001), (0, d / 2 - 0.008, zt - 0.0005), m, r=0.004)
    ls, demi, tours = 0.79, 0.225, []                         # matelas à langer aux bords relevés
    for x, q in ((-ls / 2, 0.5), (-ls / 2 + 0.008, 0.8), (-ls / 2 + 0.03, 1), *((-ls / 2 + 0.03 + (ls - 0.06) * i / 7, 1) for i in range(1, 7)), (ls / 2 - 0.03, 1), (ls / 2 - 0.008, 0.8), (ls / 2, 0.5)):
        dessus = [(-1, 0.03), (-0.965, 0.062), (-0.87, 0.078), (-0.76, 0.07), (-0.62, 0.046), (-0.4, 0.036), (0, 0.033), (0.4, 0.036), (0.62, 0.046), (0.76, 0.07), (0.87, 0.078), (0.965, 0.062), (1, 0.03)]
        tours.append([(x, v * demi * (0.94 + 0.06 * q), 0.018 + (zz - 0.018) * q) for v, zz in dessus] + [(x, v * demi * 0.94, 0.018 * (1 - q)) for v in (0.96, 0, -0.96)])
    k.rumple(k.loft(tours, "lib_weave", (0, -0.012, zt + 0.001), soft=True, color="#fbf6ec"), 0.004, 0.12)
    linge_plie(k, 0.19, -0.02, zt + 0.0365, 0.2, 0.19, ("#e9d9c3", "#cfd8cd"), ep=0.02, cap=8)
    zn = z + 0.485 + 0.0165                                    # niche : couches, linge et panier
    for i in range(5):
        k.box((0.125, 0.23, 0.024), (-0.31 + 0.001 * (i % 2), -0.06 + 0.004 * (i % 3), zn + 0.0232 * i), "lib_weave", r=0.0105, seg=2, color="#fdfbf5")
    linge_plie(k, -0.1, -0.06, zn, 0.23, 0.24, ("#d8b8a6", "#efe5d3", "#a9bcc4", "#efe5d3"), ep=0.027)
    bx, bw, bd, bh = 0.225, 0.3, 0.3, 0.115                    # panier de rotin et ses rouleaux de lange
    tour = rounded_rect(bw, bd, 0.05, 5)
    k.loft([[(x * q, y * q, zc) for x, y in tour] for q, zc in ((0.9, 0), (0.93, 0.004), (1, bh), (0.965, bh), (0.9, 0.012))], "lib_rattan", (bx, -0.055, zn), caps=(True, True))
    k.tube([(x * 0.985, y * 0.985, bh) for x, y in tour], 0.0065, "lib_rattan", (bx, -0.055, zn), seg=7, closed=True)
    for i, c in enumerate(("#f3ecdf", "#b9c6b6", "#f3ecdf", "#e0b9a7")):
        k.cyl(0.031, 0.031, 0.22, (bx - 0.099 + 0.066 * i, -0.165, zn + 0.092 + 0.004 * (i % 2)), "lib_weave", seg=14, bevel=0.009, rot=(-90, 0, 0), color=c)


# --------------------------------------------------------------------------- train, maison de poupée, cheval

def piste(s, a=0.36, r=0.3):
    """Point (x, y) et cap en degrés à la distance s d'un ovale : deux lignes droites de longueur a, deux demi-tours de rayon r."""
    s %= 2 * a + math.tau * r
    if s < a:
        return -a / 2 + s, -r, 0.0
    if s < a + math.pi * r:
        t = (s - a) / r
        return a / 2 + r * math.sin(t), -r * math.cos(t), math.degrees(t)
    if s < 2 * a + math.pi * r:
        return a / 2 - (s - a - math.pi * r), r, 180.0
    t = (s - 2 * a - math.pi * r) / r
    return -a / 2 - r * math.sin(t), r * math.cos(t), 180 + math.degrees(t)


def rail(k, s0, s1, n):
    """Voie de bois à deux gorges, de la distance s0 à s1."""
    coupe = [(-0.0205, 0), (-0.0205, 0.0108), (-0.0192, 0.012), (-0.0126, 0.012), (-0.0122, 0.0085), (-0.0078, 0.0085), (-0.0074, 0.012), (0.0074, 0.012), (0.0078, 0.0085), (0.0122, 0.0085), (0.0126, 0.012), (0.0192, 0.012), (0.0205, 0.0108), (0.0205, 0)]
    tours = []
    for i in range(n + 1):
        x, y, cap = piste(s0 + (s1 - s0) * i / n)
        c, s = math.cos(math.radians(cap)), math.sin(math.radians(cap))
        tours.append([(x - s * u, y + c * u, z) for u, z in coupe])
    k.loft(tours, "lib_pine", grain=0)
    x, y, cap = piste(s1 + 0.0075)                            # tenon rond emboîté dans la voie suivante
    k.disc(0.0124, 0.0124, 0.0012, (x, y, 0.0111), "lib_pine", r=0, n=12, color="#a5835a")


def wagon(k, s, corps):
    """Châssis à quatre roues posé dans les gorges à la distance s ; corps(k) dessine la caisse, avant vers +X."""
    debut = len(k.parts)
    k.box((0.072, 0.03, 0.009), (0, 0, 0.0265), "lib_pine", r=0.002)
    for x in (-0.022, 0.022):
        for y in (-0.01, 0.01):
            k.disc(0.0216, 0.0216, 0.0038, (x, y + 0.0019, 0.0195), "lib_accent", r=0, n=12, rot=(90, 0, 0), color="#4b4540")
    for x in (-0.0365, 0.0365):
        k.disc(0.0104, 0.0104, 0.005, (x - 0.0025, 0, 0.031), "lib_steel", r=0, n=10, rot=(0, 90, 0))
    corps(k)
    x, y, cap = piste(s)
    k.group(debut, (x, y, 0), (0, 0, cap))


@piece("train_bois", "Petit train et son circuit", "leisure", "toy", mount="rug", variants=[("rouge", "Rouge brique", "#c4604a"), ("bleu", "Bleu", "#6d95a8"), ("vert", "Vert sauge", "#94a585"), ("jaune", "Jaune", "#dfb04f")], styles=STYLES,
       tags=["enfant", "chambre d'enfant", "jouet", "train", "bois", "circuit", "tapis de jeu"])
def train_bois(k):
    m, a, r = "tint_lacquer", 0.36, 0.3
    bornes = [0, a / 2, a] + [a + math.pi * r * i / 4 for i in range(1, 5)] + [a * 1.5 + math.pi * r, 2 * a + math.pi * r] + [2 * a + math.pi * r + math.pi * r * i / 4 for i in range(1, 5)]
    for s0, s1 in zip(bornes, bornes[1:]):
        rail(k, s0 + 0.0008, s1 - 0.0008, 1 if s1 - s0 < 0.2 else 5)

    def loco(k):
        k.box((0.026, 0.034, 0.03), (-0.019, 0, 0.0355), m, r=0.0025)
        k.box((0.0345, 0.04, 0.0055), (-0.019, 0, 0.0655), "lib_accent", r=0.002, color="#efe2c4")
        k.cyl(0.0145, 0.0145, 0.045, (-0.007, 0, 0.0495), m, seg=16, bevel=0.0025, rot=(0, 90, 0))
        k.lathe([(0, 0), (0.0052, 0), (0.0052, 0.009), (0.0082, 0.0165), (0.0082, 0.019), (0, 0.019)], (0.025, 0, 0.0615), "lib_accent", 10, color="#4b4540")
        boule(k, 0.0055, (0.009, 0, 0.065), "lib_accent", seg=10, n=6, color="#efe2c4")
        for s in (-1, 1):
            k.box((0.0125, 0.0008, 0.0125), (-0.019, s * 0.0172, 0.0495), "lib_accent", r=0, color="#efe2c4")

    def grumes(k):
        for y, z in ((-0.0105, 0.0355), (0.0105, 0.0355), (0, 0.0525)):
            k.disc(0.0196, 0.0196, 0.058, (-0.029, y, z + 0.0098), "lib_pine", r=0.001, n=12, rot=(0, 90, 0), color="#d6b48c")
        for x in (-0.0322, 0.0322):
            for y in (-0.0135, 0.0135):
                k.box((0.004, 0.004, 0.026), (x, y, 0.0355), m, r=0)

    def benne(k):
        k.box((0.066, 0.034, 0.003), (0, 0, 0.0355), m, r=0.0005)
        for s in (-1, 1):
            k.box((0.068, 0.004, 0.02), (0, s * 0.016, 0.0355), m, r=0.0012)
            k.box((0.004, 0.028, 0.02), (s * 0.032, 0, 0.0355), m, r=0.0012)
        for i, (x, c) in enumerate(((-0.018, VIVES[1]), (0.001, VIVES[2]), (0.019, VIVES[3]))):
            k.box((0.016, 0.016, 0.016), (x, 0.002 * (-1) ** i, 0.0388), "lib_accent", r=0.0015, seg=1, rot=(0, 0, 13 * (-1) ** i), color=c)
    wagon(k, 0.31, loco)
    wagon(k, 0.31 - 0.0775, grumes)
    wagon(k, 0.31 - 0.155, benne)
    arc = [(0.034 * math.cos(math.pi * i / 12), 0.03 + 0.036 * math.sin(math.pi * i / 12)) for i in range(13)]
    tunnel = [(-0.058, 0), (-0.034, 0), *arc[::-1], (0.034, 0), (0.058, 0), (0.058, 0.05), (0.047, 0.076), (0.022, 0.09), (-0.022, 0.09), (-0.047, 0.076), (-0.058, 0.05)]
    k.prism(tunnel, 0.12, (0.02 - 0.06, r, 0), "lib_accent", r=0.003, rot=(90, 0, 90), color="#9caf8f")
    k.box((0.1, 0.05, 0.012), (-0.02, -0.02, 0), "lib_pine", r=0.002, rot=(0, 0, 12))       # gare et arbres au milieu
    debut = len(k.parts)
    k.box((0.066, 0.036, 0.045), (0, 0, 0.012), "lib_accent", r=0.002, color="#f1e6d2")
    k.prism([(-0.044, 0), (0.044, 0), (0, 0.032)], 0.048, (0, 0.024, 0.057), "lib_accent", r=0.0018, rot=(90, 0, 0), color="#7d97a3")
    for x, w, z, h in ((0, 0.013, 0.0125, 0.027), (-0.021, 0.011, 0.028, 0.013), (0.021, 0.011, 0.028, 0.013)):
        k.box((w, 0.0008, h), (x, -0.0183, z), "lib_accent", r=0, color="#7d5b45")
    k.group(debut, (-0.02, -0.02, 0), (0, 0, 12))
    for x, y, h, c in ((0.13, 0.07, 0.085, "#7f9a78"), (0.175, 0.01, 0.065, "#a3b48a"), (-0.16, 0.09, 0.075, "#7f9a78"), (0.4, -0.27, 0.07, "#a3b48a")):
        k.disc(0.009, 0.009, h * 0.3, (x, y, 0), "lib_pine", r=0, n=8)
        k.disc(0.027, 0.027, 0.004, (x, y, 0), "lib_pine", r=0, n=12)
        k.lathe([(0, 0), (h * 0.24, 0), (h * 0.25, 0.003), (0.0035, h * 0.76), (0, h * 0.78)], (x, y, h * 0.24), "lib_accent", 14, color=c)


@piece("maison_poupee", "Maison de poupée meublée", "leisure", "toy", variants=[("rose", "Rose poudré", "#dcb0a0"), ("blanc", "Blanc", "#f2f0ea"), ("sauge", "Vert sauge", "#a4b196"), ("bleu", "Bleu gris", "#8fa6b5")], styles=STYLES,
       tags=["enfant", "chambre d'enfant", "jouet", "maison de poupée", "poupée", "bois"])
def maison_poupee(k):
    m, bois, w, d, e, z1, z2, zt = "tint_lacquer", "lib_pine", 0.62, 0.28, 0.012, 0.262, 0.5, 0.765
    dos = d / 2 - 0.006

    def meuble(size, at, color=None, r=0.0015, mat="lib_accent", rot=(0, 0, 0)):
        return k.box(size, at, mat, r=r, seg=1, rot=rot, color=color)
    k.box((w + 0.03, d + 0.03, 0.022), (0, 0, 0), bois, r=0.004)
    fenetre = [(x, y) for x, y in rounded_rect(0.075, 0.09, 0.006, 2)]
    for s in (-1, 1):                                        # murs de côté percés de deux fenêtres, puis toit à deux pentes
        trous = [[(x + dx, y + dz) for x, y in fenetre] for dx, dz in ((0.0, 0.118), (0.0, 0.352))]
        k.holes([(-d / 2, 0), (d / 2, 0), (d / 2, 0.49), (-d / 2, 0.49)], trous, e, (s * w / 2 - (e if s > 0 else 0), 0, 0.022), m, r=0.0015, rot=(90, 0, 90))
        for dz in (0.118, 0.352):
            k.box((0.004, 0.005, 0.09), (s * (w / 2 - e / 2), 0, 0.022 + dz - 0.045), "lib_accent", r=0, color="#fbf7ee")
            k.box((0.004, 0.075, 0.005), (s * (w / 2 - e / 2), 0, 0.022 + dz - 0.0025), "lib_accent", r=0, color="#fbf7ee")
        pente = math.atan2(zt - z2, w / 2)
        L = math.hypot(zt - z2, w / 2) + 0.04
        k.prism([(0, 0), (L, 0), (L, 0.014), (-0.014 * math.tan(pente), 0.014)] if s > 0 else [(0, 0), (0.014 * math.tan(pente), 0.014), (-L, 0.014), (-L, 0)], d + 0.036, (0, d / 2 + 0.018 - 0.006, zt), m, r=0.003, rot=(90, math.degrees(pente) * s, 0))
    k.prism([(-w / 2 + e, 0.022), (w / 2 - e, 0.022), (w / 2 - e, z2 + 0.016), (0, zt + 0.004), (-w / 2 + e, z2 + 0.016)], 0.006, (0, d / 2 - 0.0005, 0), m, r=0, rot=(90, 0, 0))
    for z in (z1, z2):
        k.box((w - 2 * e, d - 0.01, 0.01), (0, -0.003, z - 0.01), bois, r=0.0015)
    porte = [(-0.05, 0), (-0.05, 0.15), (0.035, 0.15), (0.035, 0)]
    for x, z, h in ((0.055, 0.022, z1 - 0.0325), (-0.045, z1, z2 - z1 - 0.0105)):
        k.prism([(-d / 2 + 0.006, 0), *porte, (dos, 0), (dos, h), (-d / 2 + 0.006, h)], 0.008, (x - 0.004, 0, z), "lib_accent", r=0, rot=(90, 0, 90), color="#fbf7ee")
    for x0, x1, z, h, c in ((-w / 2 + e, 0.051, 0.022, z1 - 0.033, "#fff0d6"), (0.059, w / 2 - e, 0.022, z1 - 0.033, "#d9ecdc"), (-w / 2 + e, -0.049, z1, z2 - z1 - 0.011, "#ffdfd2"), (-0.041, w / 2 - e, z1, z2 - z1 - 0.011, "#d6ebf5")):
        meuble((x1 - x0, 0.0012, h), ((x0 + x1) / 2, dos - 0.0008, z), c, 0)      # papiers peints, très clairs : la maison est sombre au fond
    k.prism([(-w / 2 + 0.018, 0), (w / 2 - 0.018, 0), (0, zt - z2 - 0.014)], 0.0012, (0, dos - 0.0002, z2 + 0.001), "lib_accent", r=0, rot=(90, 0, 0), color="#fff3cc")
    k.box((0.045, 0.045, 0.1), (0.17, 0.04, zt - 0.125), m, r=0.002)
    k.box((0.055, 0.055, 0.012), (0.17, 0.04, zt - 0.026), bois, r=0.002)
    # salle à manger : table ronde, tabourets, buffet, suspension
    z = 0.022
    k.cyl(0.05, 0.05, 0.007, (-0.14, -0.03, z + 0.056), bois, seg=24)
    k.cyl(0.006, 0.008, 0.056, (-0.14, -0.03, z), bois, seg=10)
    k.cyl(0.024, 0.024, 0.005, (-0.14, -0.03, z), bois, seg=18)
    for x, y in ((-0.205, -0.05), (-0.075, -0.045), (-0.14, 0.035)):
        k.cyl(0.0185, 0.0185, 0.006, (x, y, z + 0.032), "lib_accent", seg=16, color="#7f9aa6")
        k.strands([[(x + 0.013 * a, y + 0.013 * b, z), (x + 0.009 * a, y + 0.009 * b, z + 0.033)] for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1))], 0.0024, bois, seg=5)
    k.lathe([(0, 0), (0.0085, 0), (0.0105, 0.009), (0.009, 0.009), (0.007, 0.0025), (0, 0.0025)], (-0.14, -0.03, z + 0.063), "lib_accent", 12, color="#e3b04f")
    k.lathe([(0.022, 0), (0.016, 0.014), (0.004, 0.022), (0.0025, 0.026), (0, 0.026)], (-0.14, -0.03, z1 - 0.075), "lib_accent", 16, color="#d9775a")
    k.cyl(0.001, 0.001, 0.04, (-0.14, -0.03, z1 - 0.05), "lib_accent", seg=5, bevel=0, color="#4b4540")
    meuble((0.11, 0.032, 0.062), (-0.236, dos - 0.018, z), "#8fa58b")
    for x in (-0.263, -0.209):
        meuble((0.049, 0.002, 0.052), (x, dos - 0.0355, z + 0.005), "#9db399", 0.0006)
    # salon : canapé, tapis, lampadaire, cadre
    k.disc(0.15, 0.1, 0.0025, (0.18, -0.05, z), "lib_wool", r=0.0008, n=26, color="#e6d3b3")
    meuble((0.125, 0.052, 0.024), (0.19, 0.075, z + 0.006), "#d08a6c", 0.005)
    meuble((0.125, 0.017, 0.05), (0.19, 0.099, z + 0.012), "#d08a6c", 0.006)
    for x in (0.1295, 0.2505):
        meuble((0.015, 0.054, 0.038), (x, 0.075, z + 0.004), "#d08a6c", 0.005)
    for x, c in ((0.158, "#f3ead8"), (0.222, "#e3b04f")):
        meuble((0.027, 0.011, 0.027), (x, 0.083, z + 0.03), c, 0.005, rot=(-14, 0, 8))
    meuble((0.05, 0.032, 0.005), (0.175, -0.035, z + 0.022), None, 0.0015, bois)
    k.strands([[(0.175 + sx * 0.019, -0.035 + sy * 0.011, z), (0.175 + sx * 0.018, -0.035 + sy * 0.01, z + 0.023)] for sx in (-1, 1) for sy in (-1, 1)], 0.0022, bois, seg=5)
    meuble((0.055, 0.003, 0.04), (0.2, dos - 0.0028, z + 0.125), "#fbf7ee", 0.0008)
    meuble((0.041, 0.001, 0.028), (0.2, dos - 0.0047, z + 0.131), "#6f9aa8", 0)
    # chambre : lit et sa couverture, chevet ; salle de bain : baignoire et miroir
    z = z1
    meuble((0.09, 0.165, 0.018), (-0.23, 0.045, z + 0.008), None, 0.003, bois)
    meuble((0.094, 0.009, 0.062), (-0.23, 0.127, z), None, 0.003, bois)
    meuble((0.084, 0.152, 0.018), (-0.23, 0.043, z + 0.024), "#fbf7ee", 0.006)
    meuble((0.091, 0.1, 0.0155), (-0.23, 0.014, z + 0.0315), "#8fa6b1", 0.006)
    meuble((0.057, 0.032, 0.015), (-0.23, 0.103, z + 0.0405), "#fdfbf5", 0.0065)
    meuble((0.034, 0.032, 0.04), (-0.153, 0.11, z), None, 0.002, bois)
    k.lathe([(0.0125, 0.016), (0.008, 0.032), (0, 0.032)], (-0.153, 0.11, z + 0.04), "lib_accent", 14, color="#f0d58e")
    k.cyl(0.0024, 0.0035, 0.017, (-0.153, 0.11, z + 0.04), "lib_accent", seg=8, color="#4b4540")
    k.loft([[(x * q, y * q, zz) for x, y in rounded_rect(0.145, 0.066, 0.032, 4)] for q, zz in ((0.72, 0), (0.94, 0.02), (1, 0.047), (0.93, 0.047), (0.86, 0.02), (0.66, 0.009))], "lib_accent", (0.175, 0.07, z + 0.003), color="#fbfaf6", soft=True)
    k.disc(0.09, 0.055, 0.003, (0.165, -0.03, z), "lib_wool", r=0.0008, n=22, color="#e3b8a6")
    k.prism(ellipse(0.05, 0.066, 24), 0.003, (0.03, dos - 0.0008, z + 0.125), bois, r=0.0008, rot=(90, 0, 0))
    k.prism(ellipse(0.04, 0.056, 24), 0.001, (0.03, dos - 0.0042, z + 0.125), "lib_accent", r=0, rot=(90, 0, 0), color="#e8f0f2")
    meuble((0.066, 0.034, 0.055), (0.03, dos - 0.02, z), "#7f9aa6")
    k.loft([[(x * q, y * q, zz) for x, y in ellipse(0.046, 0.028, 16)] for q, zz in ((0.6, 0), (1, 0.011), (0.88, 0.011), (0.55, 0.003))], "lib_accent", (0.03, dos - 0.02, z + 0.055), color="#fbfaf6")
    # grenier : coffre, tapis et étoile
    z = z2
    meuble((0.075, 0.042, 0.034), (0.09, 0.075, z), None, 0.003, bois)
    k.disc(0.13, 0.1, 0.003, (-0.02, -0.03, z), "lib_wool", r=0.0008, n=24, color="#c98f9a")
    for x, y, c in ((-0.045, -0.02, VIVES[1]), (-0.022, -0.028, VIVES[2]), (-0.034, -0.024, VIVES[0])):
        meuble((0.018, 0.018, 0.018), (x, y, z + (0.0185 if c == VIVES[0] else 0.003)), c, 0.0015, rot=(0, 0, 20 if c == VIVES[0] else 5))
    k.prism(etoile(0.026), 0.003, (0, dos - 0.002, z + 0.13), "lib_accent", r=0.0008, rot=(90, 0, 0), color="#d9a441")
    echelle = [[(x, 0.0, 0), (x, 0.055, z2 - z1 + 0.022)] for x in (-0.012, 0.012)] + [[(-0.012, 0.055 * t, (z2 - z1 + 0.022) * t), (0.012, 0.055 * t, (z2 - z1 + 0.022) * t)] for t in (i / 8 for i in range(1, 8))]
    k.strands([[(p[0] - 0.09, p[1] - 0.075, p[2] + z1) for p in li] for li in echelle], 0.0026, bois, seg=5)


@piece("cheval_bascule", "Cheval à bascule", "leisure", "toy", variants=[("ecru", "Écru", "#ebe3d3"), ("camel", "Camel", "#b98a5e"), ("gris", "Gris chiné", "#a7a49d"), ("sauge", "Vert sauge", "#a5af96")], styles=STYLES,
       tags=["enfant", "bébé", "chambre d'enfant", "jouet", "cheval", "bascule", "bouclette"])
def cheval_bascule(k):
    m, bois, cuir, laine = "tint_boucle", "lib_pine", "lib_leather", "lib_wool"

    def patin(x):
        return 0.02 + 0.98 - math.sqrt(0.98 ** 2 - x * x)
    for s in (-1, 1):
        k.sweep([(x, s * 0.128, patin(x)) for x in (0.43 - 0.86 * i / 12 for i in range(13))], (0.026, 0.038), bois, up=(0, 0, 1), corner=0.009, tip=0.008, n=1)
    for x in (-0.3, 0.3):
        k.box((0.05, 0.29, 0.014), (x, 0, patin(x) + 0.0175), bois, r=0.004, rot=(0, -math.degrees(math.asin(x / 0.98)), 0))

    def tranche(x, z, ry, rz, n=16):
        return [(x, ry * math.sin(math.tau * i / n), z - rz * math.cos(math.tau * i / n)) for i in range(n)]
    k.loft([[(0.228, 0, 0.425)], tranche(0.222, 0.425, 0.034, 0.036), tranche(0.203, 0.422, 0.066, 0.068), tranche(0.165, 0.418, 0.086, 0.089), tranche(0.1, 0.413, 0.092, 0.095), tranche(0.02, 0.41, 0.088, 0.09), tranche(-0.06, 0.413, 0.087, 0.092),
            tranche(-0.13, 0.42, 0.087, 0.097), tranche(-0.18, 0.43, 0.075, 0.09), tranche(-0.212, 0.44, 0.048, 0.062), [(-0.227, 0, 0.445)]], m, soft=True)
    k.sweep([(-0.115, 0, 0.44), (-0.17, 0, 0.51), (-0.212, 0, 0.58), (-0.235, 0, 0.65)], ellipse(0.1, 0.125, 16), m, up=(-1, 0, 0.6), scale=[(1.1, 1.15), (0.98, 1.0), (0.82, 0.82), (0.7, 0.68)], smooth=0.045, soft=True)
    k.sweep([(-0.195, 0, 0.668), (-0.24, 0, 0.655), (-0.3, 0, 0.614), (-0.345, 0, 0.578)], ellipse(0.088, 0.1, 16), m, up=(0, 0, 1), scale=[(0.55, 0.55), (0.98, 1.0), (0.86, 0.86), (0.7, 0.66)], smooth=0.03, tip=0.004, soft=True)
    boule(k, 0.0345, (-0.347, 0, 0.576), m, 1.12, 0.98, 1.0, 14, 7, rot=(0, -38, 0))         # bout du nez rond, naseaux brodés
    for s in (-1, 1):
        boule(k, 0.0042, (-0.3775, s * 0.0145, 0.5695), "lib_plastic_dark", 0.7, 1, 1, 6, 4)
        k.sweep([(-0.215, s * 0.026, 0.695), (-0.212, s * 0.034, 0.728), (-0.215, s * 0.037, 0.757)], ellipse(0.03, 0.013, 10), m, up=(-1, 0, 0.1), scale=[(0.8, 1), (1, 0.9), (0.15, 0.4)], smooth=0.017, tip=0.002, soft=True)
        boule(k, 0.0085, (-0.272, s * 0.0405, 0.652), "lib_plastic_dark", 1, 0.7, 1, 10, 6)
        for haut, genou, bas in (((-0.13, 0.05, 0.4), (-0.172, 0.088, 0.24), (-0.205, 0.126, 0.083)), ((0.15, 0.052, 0.4), (0.205, 0.09, 0.24), (0.212, 0.126, 0.083))):
            p = [Vector((a, s * b, c)) for a, b, c in (haut, genou, bas)]
            ligne = smooth_path(p, 0.05)
            k.tube(ligne, [0.052 - 0.027 * (i / (len(ligne) - 1)) ** 0.7 for i in range(len(ligne))], m, seg=11)
            sens = (p[2] - p[1]).normalized()
            k.tube([p[2] - sens * 0.004, p[2] + sens * 0.004, p[2] + sens * 0.042], [0.0245, 0.0275, 0.0305], cuir, seg=11)
    k.cyl(0.0105, 0.0105, 0.27, (-0.232, 0.135, 0.6), bois, seg=12, bevel=0.003, rot=(90, 0, 0))          # poignée au travers de l'encolure
    k.cyl(0.0105, 0.0105, 0.36, (-0.179, 0.18, 0.205), bois, seg=12, bevel=0.003, rot=(90, 0, 0))        # repose-pieds, au travers des jambes avant

    def nappe(x0, x1, angle, ecart, mat, color, releve=0.0, ep=0.005):
        rangs = []
        for i in range(7):
            x = x0 + (x1 - x0) * i / 6
            t = abs(2 * i / 6 - 1)
            rang = []
            for j in range(11):
                b = math.radians(angle * (2 * j / 10 - 1)) * (1 - 0.1 * t ** 3)
                q = 0.094 + ecart
                rang.append((x, q * 0.95 * math.sin(b), 0.412 + q * 1.0 * math.cos(b) + releve * t ** 3 * math.cos(b) ** 2))
            rangs.append(rang)
        k.sheet(rangs, mat, thick=ep, flip=True, color=color, soft=True)
    nappe(0.105, -0.085, 92, 0.006, laine, "#c0705a")
    nappe(0.085, -0.065, 58, 0.014, cuir, "#c08a5c", 0.032, 0.007)
    k.tube([(0.005, 0.1015 * 0.95 * math.sin(a), 0.412 - 0.1005 * math.cos(a)) for a in (math.radians(-98 + 196 * i / 14) for i in range(15))], 0.0045, cuir, seg=6)
    k.tube([(-0.315 + 0.018 * math.cos(a), 0.0395 * math.sin(a), 0.603 + 0.0455 * math.cos(a)) for a in (math.tau * i / 16 for i in range(16))], 0.0036, cuir, closed=True, seg=6)
    k.tube([(-0.232 + 0.034 * -math.cos(a), 0.0465 * math.sin(a), 0.652 + 0.053 * math.cos(a)) for a in (math.radians(-125 + 250 * i / 14) for i in range(15))], 0.0036, cuir, seg=6)
    for s in (-1, 1):
        k.tube([(-0.314, s * 0.0405, 0.602), (-0.275, s * 0.046, 0.62), (-0.2, s * 0.0415, 0.622)], 0.0034, cuir, seg=6)
    meches = []                                              # crinière et queue en grosse laine
    for i in range(28):
        t = i / 27
        x, z = -0.216 + 0.128 * t ** 1.15, 0.705 - 0.19 * t
        s = -1 if i % 3 else 1
        l = 0.075 * k.rng.uniform(0.85, 1.1)
        meches.append([(x, 0, z - 0.004), (x + 0.012, s * 0.02, z + 0.012), (x + 0.01, s * 0.047, z - l * 0.35), (x + 0.002, s * 0.054, z - l)])
    for i in range(7):
        y = 0.011 * (i - 3)
        meches.append([(-0.215, y * 0.5, 0.708), (-0.248, y, 0.717), (-0.283, y * 1.3, 0.69), (-0.3, y * 1.4, 0.664)])
    k.strands(meches, (0.0075, 0.0048), laine, seg=4, caps=True)
    queue = []
    for i in range(12):
        a, r = math.tau * i / 12, 0.012 if i % 2 else 0.005
        y, dx = r * math.cos(a), r * math.sin(a)
        l = k.rng.uniform(0.9, 1.05)
        queue.append([(0.218, y * 0.6, 0.455 + dx * 0.5), (0.258, y, 0.462 + dx), (0.291 + dx, y * 1.5, 0.41), (0.3 + dx * 1.6, y * 2, 0.41 - 0.09 * l), (0.293 + dx * 1.8, y * 2.2, 0.41 - 0.19 * l)])
    k.strands(queue, (0.007, 0.0045), laine, seg=4, caps=True)


# --------------------------------------------------------------------------- mobile et fanions

def nuage(w, n=30):
    """Contour (x, y) d'un nuage à fond plat, centré."""
    pts = []
    for cx, cy, r, a0, a1 in ((0.28, -0.09, 0.17, -90, 60), (0.12, 0.1, 0.19, 10, 120), (-0.13, 0.06, 0.17, 60, 165), (-0.31, -0.11, 0.15, 95, 270)):
        pts += [((cx + r * math.cos(a)) * w, (cy + r * math.sin(a)) * w) for a in (math.radians(a0 + (a1 - a0) * i / 7) for i in range(8))]
    return pts


@piece("mobile_bebe", "Mobile nuages et étoiles", "leisure", "toy", mount="ceiling", variants=[("ecru", "Écru", "#f0e8d8"), ("bleu", "Bleu ciel", "#a9bfcc"), ("rose", "Rose poudré", "#e0bcae"), ("sauge", "Vert sauge", "#adb9a0")], styles=STYLES,
       tags=["enfant", "bébé", "chambre d'enfant", "mobile", "nuage", "étoile", "plafond", "feutrine"])
def mobile_bebe(k):
    m, z, r, haut = "tint_cotton", 0.42, 0.16, 0.92              # hauteur et rayon du cercle de bois
    k.tube([(r * math.cos(math.tau * i / 40), r * math.sin(math.tau * i / 40), z) for i in range(40)], 0.0065, "lib_pine", closed=True, seg=10)
    fils = [[(0, 0, z + 0.17), (0, 0, haut - 0.01)]]
    fils += [[(r * math.cos(a), r * math.sin(a), z), (0, 0, z + 0.17)] for a in (math.radians(45 + 90 * i) for i in range(4))]
    k.cyl(0.024, 0.03, 0.012, (0, 0, haut - 0.012), "lib_pine", seg=24, bevel=0.003)
    boule(k, 0.011, (0, 0, z + 0.172), "lib_pine", seg=12, n=6)
    lune = [(0.034 * math.cos(a), 0.034 * math.sin(a)) for a in (math.radians(50 + 260 * i / 14) for i in range(15))]
    lune += [(0.015 + 0.0285 * math.cos(a), 0.0285 * math.sin(a)) for a in (math.radians(292 - 224 * i / 12) for i in range(13))]
    pendus = [(0, 0.13, "nuage", None), (45, 0.21, "etoile", "#e3b95f"), (90, 0.15, "lune", "#e9d3a0"), (135, 0.24, "nuage", None), (180, 0.12, "etoile", "#c98f7b"), (225, 0.2, "nuage", None), (270, 0.17, "etoile", "#8fa6b1"), (315, 0.25, "pompon", "#d9b9a8")]
    for a, l, forme, c in pendus:
        x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
        zz, cap = z - l, a * 0.7 + 20
        if forme == "nuage":
            k.prism(nuage(0.1), 0.02, (x + 0.01 * math.sin(math.radians(cap)), y - 0.01 * -math.cos(math.radians(cap)), zz), m, r=0.0075, rot=(90, 0, cap))
        elif forme == "etoile":
            k.prism(etoile(0.034, 0.5), 0.015, (x, y, zz), "lib_weave", r=0.005, rot=(90, 0, cap), color=c)
        elif forme == "lune":
            k.prism(lune, 0.015, (x, y, zz), "lib_weave", r=0.005, rot=(90, 0, cap), color=c)
        else:
            boule(k, 0.02, (x, y, zz), "lib_fiber", seg=14, n=8, color=c)
        fils.append([(x, y, zz + 0.012), (x, y, z)])
        boule(k, 0.0055, (x, y, z - 0.045 - 0.01 * (a % 4)), "lib_pine", seg=8, n=5)
    k.strands(fils, 0.0011, "lib_weave", seg=4, color="#e6dcc8")
    couronne = [(0, 0.09, 0.1), (180, 0.06, 0.07)]
    for a, q, l in couronne:                                     # deux petites étoiles plus près du centre
        x, y = q * math.cos(math.radians(a + 60)), q * math.sin(math.radians(a + 60))
        k.strands([[(x, y, z - l), (0, 0, z + 0.17)]], 0.0011, "lib_weave", seg=4, color="#e6dcc8")
        k.prism(etoile(0.024, 0.5), 0.012, (x, y, z - l - 0.012), m, r=0.004, rot=(90, 0, a * 0.3 + 15))


@piece("guirlande_fanions", "Guirlande de fanions", "decor", "decor", mount="wall", mount_height=1.72, variants=[("sauge", "Vert sauge", "#a3b093"), ("terracotta", "Terracotta", "#c98a6c"), ("bleu", "Bleu gris", "#8ea4b2"), ("moutarde", "Moutarde", "#d6a953")],
       styles=STYLES, tags=["enfant", "chambre d'enfant", "fanions", "guirlande", "fête", "mur", "tissu"])
def guirlande_fanions(k):
    w, n = 1.72, 9

    def corde(x):
        return 0.36 - 0.15 * (1 - (2 * x / w) ** 2)
    xs = [-w / 2 + w * i / 24 for i in range(25)]
    k.tube([(x, 0, corde(x)) for x in xs], 0.0034, "lib_jute", seg=6)
    pas = (w - 0.12) / n
    for i in range(n):
        xc, l, h = -w / 2 + 0.06 + pas * (i + 0.5), pas * 0.86, 0.2
        mat, c = [("tint_cotton", None), ("lib_weave", "#f3ecdc"), ("tint_cotton", "#c7c0b3"), ("lib_weave", "#e6cfa9")][i % 4]
        ph = k.rng.uniform(0, 6)
        rangs = []
        for t in (1, 0.75, 0.5, 0.25, 0.04, 0):                  # triangle souple, pointe un peu relevée
            q = max(0.012, 1 - t)
            rangs.append([(xc + u * l / 2 * q, -0.006 - 0.012 * math.sin(math.pi * t) - 0.006 * math.sin(3 * u * q + ph) * (0.3 + t), corde(xc + u * l / 2 * q) - h * t + 0.005) for u in (-1, -0.5, 0, 0.5, 1)])
        k.sheet(rangs, mat, thick=0.0022, color=c)
        k.tube([(xc + u * l / 2, -0.0045, corde(xc + u * l / 2) + 0.0005) for u in (-1, -0.5, 0, 0.5, 1)], 0.0058, mat, seg=7, color=c)
    for s in (-1, 1):                                            # nœuds et bouts de corde sur deux petits clous
        x, z = s * w / 2, corde(w / 2)
        k.cyl(0.006, 0.0045, 0.014, (x, 0.008, z), "lib_brass", seg=12, rot=(90, 0, 0))
        boule(k, 0.0085, (x - s * 0.004, -0.001, z - 0.004), "lib_jute", seg=10, n=6)
        for dx, l in ((0.004, 0.11), (0.014, 0.075)):
            k.tube([(x, -0.002, z - 0.004), (x + s * dx, -0.004, z - l * 0.5), (x + s * dx * 1.8, -0.001, z - l)], 0.003, "lib_jute", seg=6, smooth=0.03)
