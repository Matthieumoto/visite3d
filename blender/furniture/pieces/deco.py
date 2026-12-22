"""Décoration : cadres et tableaux, macramé, horloge, étagère garnie, vases, livres, objets à poser, paniers.

Au mur, le dos est à y = 0, la face vers -Y, le bas à z = 0. Les images viennent de images.py (matières lib_art_*, v = 0 en haut).
"""
import math

import bmesh
from mathutils import Vector, noise

from kit import piece, rounded_rect, smooth_path
from pieces.cuisine import assiette
from pieces.cuisine_objets import melange
from pieces.luminaires import cercle, eclaircir
from pieces.plantes import COEUR, GRES, OR, Feuillage, cannelures, couronne, forme, galbe, liane, terreau, tiges
from pieces.rangements import pile, rangee

BOIS = [("chene", "Chêne", "#c8a06f"), ("noyer", "Noyer", "#74492d"), ("noir", "Noir", "#322f2d"), ("blanc", "Blanc", "#efece5")]

ATLAS = 512
IMAGES = {                                                    # matière, cadrage (u0, v0, u1, v1), largeur / hauteur
    "paysage": ("lib_art_paysage", (0, 0, 1, 1), 366 / 512), "botanique": ("lib_art_botanique", (0, 0, 1, 1), 366 / 512),
    "formes": ("lib_art_formes", (0, 0, 1, 1), 366 / 512), "lignes": ("lib_art_lignes", (0, 0, 1, 1), 366 / 512),
    "tableau": ("lib_art_tableau", (0, 0, 1, 1), 512 / 358), "abstrait": ("lib_art_abstrait", (0, 0, 1, 1), 512 / 341), "affiche": ("lib_art_affiche", (0, 0, 1, 1), 340 / 476),
    **{f"lac{i}": ("lib_art_triptyque", (i / 3, 0, (i + 1) / 3, 1), 512 / 3 / 228) for i in range(3)},
    **{nom: ("lib_art_mur", tuple(q / ATLAS for q in (x0 + 1, y0 + 1, x1 - 1, y1 - 1)), (x1 - x0) / (y1 - y0)) for nom, x0, y0, x1, y1 in (
        ("feuille", 0, 0, 204, 256), ("dunes", 204, 0, 396, 256), ("brin", 396, 0, 512, 144), ("lunes", 396, 144, 508, 256), ("plage", 0, 256, 320, 496), ("arches", 320, 256, 512, 512))},
}

# moulures : (retrait vers le centre, avancée) du dehors vers le dedans ; le dernier point reçoit le passe-partout
BAGUETTE = [(0, 0), (0, 0.0208), (0.0012, 0.022), (0.0138, 0.022), (0.015, 0.0208), (0.015, 0.0125)]
ARRONDIE = [(0, 0), (0, 0.0095), (0.0016, 0.0145), (0.0055, 0.0188), (0.0105, 0.0202), (0.0155, 0.0185), (0.0185, 0.0142), (0.019, 0.0105)]
PENTE = [(0, 0), (0, 0.0268), (0.0012, 0.028), (0.0035, 0.028), (0.0215, 0.0148), (0.022, 0.0135), (0.022, 0.0105)]
FINE = [(0, 0), (0, 0.0142), (0.0008, 0.015), (0.0052, 0.015), (0.006, 0.0142), (0.006, 0.0095)]
CAISSE = [(0, 0), (0, 0.0335), (0.0012, 0.035), (0.0098, 0.035), (0.011, 0.0335), (0.011, 0.006)]


# --------------------------------------------------------------------------- cadres

def moulure(k, w, h, profil, mat, z=0.0, color=None):
    """Cadre w × h coupé d'onglet, bas à `z`, dos à y = 0 ; le fil du bois suit chaque côté."""
    for q in range(4):
        long, large = (w, h) if q % 2 == 0 else (h, w)
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[q]
        bm, rangs = bmesh.new(), []
        for d, p in profil:
            rangs.append([bm.verts.new((c * t - s * (d - large / 2), -p, z + h / 2 + s * t + c * (d - large / 2))) for t in (d - long / 2, long / 2 - d)])
        for (a0, b0), (a1, b1) in zip(rangs, rangs[1:]):
            bm.faces.new((a0, b0, b1, a1))
        k.add(bm, mat, color=color, grain=0 if q % 2 == 0 else 2)


def image(k, nom, w, h, at, pli=None, nx=1, nz=1):
    """Image recadrée sans déformation, face à -Y, milieu du bas en `at`. pli(u, v) = avancée de la feuille, u de gauche à droite, v de haut en bas."""
    mat, (u0, v0, u1, v1), prop = IMAGES[nom]
    r = w / h / prop
    mu, mv = (u1 - u0) * max(0.0, 1 - r) / 2, (v1 - v0) * max(0.0, 1 - 1 / r) / 2
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    v = [[bm.verts.new((at[0] + w * (i / nx - 0.5), at[1] - (pli(i / nx, j / nz) if pli else 0), at[2] + h * (1 - j / nz))) for i in range(nx + 1)] for j in range(nz + 1)]
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((v[j + 1][i], v[j + 1][i + 1], v[j][i + 1], v[j][i]))
            for loop, (a, b) in zip(f.loops, ((i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j))):
                loop[uv].uv = (u0 + mu + (u1 - u0 - 2 * mu) * a / nx, v0 + mv + (v1 - v0 - 2 * mv) * b / nz)
    o = k.add(bm, mat, keep_uv=True)
    eclaircir(o, 2.2)                                         # l'ombre du cadre, cuite aux quatre coins, voilerait toute l'image
    return o


def cadre(k, nom, w, h, at=(0, 0, 0), profil=BAGUETTE, marge=0.06, bois="tint_oak", filet=None):
    """Cadre complet : moulure, passe-partout biseauté (marge 0 = image bord à bord), image. at = milieu du bas, au dos."""
    debut = len(k.parts)
    moulure(k, w, h, profil, bois)
    d, p = profil[-1]
    li, hi, m = w - 2 * d, h - 2 * d, marge
    if marge:
        moulure(k, li, hi, [(0, p), (0.009, p), (m, p), (m + 0.0016, p - 0.0016)], "lib_paper", z=d)
        m, p = m + 0.0016, p - 0.0016
        if filet:                                             # deuxième passe-partout, de couleur, qui dépasse de quelques millimètres
            moulure(k, li, hi, [(m - 0.001, p), (m + 0.0045, p), (m + 0.0057, p - 0.0012)], "lib_paper", z=d, color=filet)
            m, p = m + 0.0057, p - 0.0012
    image(k, nom, li - 2 * m, hi - 2 * m, (0, -p, d + m))
    k.group(debut, at)


@piece("cadre_paysage", "Cadre collines au soleil", "decor", "wall_art", mount="wall", mount_height=1.15, variants=BOIS, styles=["scandinave", "classique"],
       tags=["cadre", "affiche", "paysage", "collines", "soleil", "salon", "chambre", "couloir"])
def cadre_paysage(k):
    cadre(k, "paysage", 0.5, 0.7, marge=0.058)


@piece("cadre_botanique", "Cadre branche au trait", "decor", "wall_art", mount="wall", mount_height=1.15, variants=BOIS, styles=["scandinave", "classique"],
       tags=["cadre", "affiche", "botanique", "feuilles", "dessin", "chambre", "entrée", "salon"])
def cadre_botanique(k):
    cadre(k, "botanique", 0.5, 0.7, profil=ARRONDIE, marge=0.07, filet="#aab59b")


@piece("cadre_formes", "Cadre formes découpées", "decor", "wall_art", mount="wall", mount_height=1.15, variants=BOIS, styles=["scandinave", "industriel"],
       tags=["cadre", "affiche", "formes", "abstrait", "coloré", "bureau", "chambre", "salon"])
def cadre_formes(k):
    w, h, d, p = 0.5, 0.7, 0.011, 0.006                       # boîte profonde : le tirage flotte devant un fond clair
    moulure(k, w, h, CAISSE, "tint_oak")
    moulure(k, w - 2 * d, h - 2 * d, [(0, p), (0.03, p), (0.05, p)], "lib_paper", z=d)
    li, hi = w - 2 * d - 0.076, h - 2 * d - 0.076
    k.box((li, 0.0095, hi), (0, -p - 0.0048, d + 0.038), "lib_paper", r=0.0006, seg=1)
    image(k, "formes", li - 0.0016, hi - 0.0016, (0, -p - 0.01, d + 0.0388))


@piece("cadre_lignes", "Cadre courbes de niveau", "decor", "wall_art", mount="wall", mount_height=1.15, variants=BOIS, styles=["scandinave", "industriel"],
       tags=["cadre", "affiche", "lignes", "carte", "montagne", "bureau", "couloir", "salon"])
def cadre_lignes(k):
    cadre(k, "lignes", 0.5, 0.7, profil=PENTE, marge=0.034)


@piece("trio_cadres", "Trio de cadres montagnes", "decor", "wall_art", mount="wall", mount_height=1.3, variants=BOIS, styles=["scandinave", "industriel"],
       tags=["cadre", "trio", "triptyque", "montagne", "lune", "canapé", "tête de lit", "salon", "chambre"])
def trio_cadres(k):
    for i in range(3):
        cadre(k, f"lac{i}", 0.35, 0.46, ((i - 1) * 0.385, 0, 0), profil=FINE, marge=0)


@piece("mur_de_cadres", "Mur de six cadres", "decor", "wall_art", mount="wall", mount_height=1.05, variants=BOIS, styles=["scandinave", "classique"],
       tags=["cadres", "mur", "galerie", "composition", "canapé", "escalier", "salon", "couloir"])
def mur_de_cadres(k):
    for nom, w, h, x, z, profil, marge, bois in (
            ("feuille", 0.4, 0.5, 0.0, 0.34, BAGUETTE, 0.042, "tint_oak"), ("plage", 0.4, 0.3, 0.0, 0.0, FINE, 0.032, "lib_brass"),
            ("dunes", 0.3, 0.4, 0.39, 0.44, ARRONDIE, 0.036, "tint_oak"), ("arches", 0.3, 0.4, 0.39, 0.0, BAGUETTE, 0, "tint_oak"),
            ("brin", 0.22, 0.28, -0.35, 0.41, FINE, 0.026, "lib_metal_black"), ("lunes", 0.22, 0.22, -0.35, 0.15, BAGUETTE, 0.02, "tint_oak")):
        cadre(k, nom, w, h, (x, 0, z), profil, marge, bois)


@piece("tableau_100x70", "Tableau bord de mer", "decor", "wall_art", mount="wall", mount_height=1.1, styles=["classique"],
       variants=[("dore", "Doré", "#c09a56"), ("bronze", "Bronze", "#7d6142"), ("argent", "Argenté", "#bdbfbf"), ("noir", "Noir", "#2b2b2d")],
       tags=["tableau", "peinture", "mer", "plage", "moulure", "doré", "salon", "salle à manger", "classique"])
def tableau_100x70(k):
    gorge = [(0, 0), (0, 0.012), (0.003, 0.0152), (0.0075, 0.0162), (0.0085, 0.0192), (0.013, 0.0235), (0.02, 0.0315), (0.027, 0.0356), (0.033, 0.0352), (0.0365, 0.0322), (0.0375, 0.0275),
             (0.045, 0.0205), (0.0535, 0.0165), (0.0545, 0.0186), (0.0575, 0.0204), (0.0605, 0.0198), (0.0625, 0.0172), (0.0635, 0.0122)]
    moulure(k, 1.127, 0.827, gorge, "tint_brass")
    for z in (0.0135, 0.8135):                                # rang de perles dans la gorge, en haut et en bas
        k.strands([[(-0.545 + 1.09 * i / 96, -0.0156, z) for i in range(97)]], 0.0021, "tint_brass", 5)
    for x in (-0.55, 0.55):
        k.strands([[(x, -0.0156, 0.0185 + 0.79 * i / 60) for i in range(61)]], 0.0021, "tint_brass", 5)
    image(k, "tableau", 1.0, 0.7, (0, -0.0122, 0.0635))


@piece("tableau_abstrait_120x80", "Grand tableau abstrait", "decor", "wall_art", mount="wall", mount_height=1.05, variants=BOIS, styles=["industriel", "scandinave"],
       tags=["tableau", "peinture", "abstrait", "grand", "caisse américaine", "canapé", "salon", "chambre"])
def tableau_abstrait_120x80(k):
    w, h, e, jeu, p = 1.2, 0.8, 0.009, 0.008, 0.038           # toile sur châssis, dans une caisse américaine : un joint creux la sépare du bois
    moulure(k, w + 2 * (e + jeu), h + 2 * (e + jeu), [(0, 0), (0, 0.0445), (0.0012, 0.046), (e - 0.0012, 0.046), (e, 0.0445), (e, 0.003), (e + jeu + 0.004, 0.003)], "tint_oak")
    moulure(k, w, h, [(0, 0.002), (0, p - 0.0015), (0.0018, p)], "lib_cotton", z=e + jeu, color="#d9cfbd")
    image(k, "abstrait", w - 0.0036, h - 0.0036, (0, -p, e + jeu + 0.0018))


@piece("affiche_suspendue", "Affiche suspendue aux vases", "decor", "wall_art", mount="wall", mount_height=1.0, variants=BOIS, styles=["scandinave"],
       tags=["affiche", "baguettes", "bois", "vases", "nature morte", "cuisine", "chambre", "entrée"])
def affiche_suspendue(k):
    w, h, z = 0.5, 0.7, 0.012

    def pli(u, v):                                            # le papier garde un peu le souvenir du rouleau
        return 0.0072 + 0.0055 * math.sin(math.pi * v) ** 2 * (0.7 + 0.3 * math.cos(math.pi * (u - 0.4))) + 0.0016 * math.sin(math.tau * u + 2) * math.sin(math.pi * v)
    image(k, "affiche", w, h, (0, 0, z), pli, 6, 14)
    for zz in (0.0, z + h - 0.011):
        k.box((w + 0.012, 0.0062, 0.023), (0, -0.0034, zz), "tint_oak", r=0.0014, seg=1)
        k.box((w + 0.012, 0.0072, 0.023), (0, -0.0113, zz), "tint_oak", r=0.0018)
    haut, clou = z + h + 0.012, z + h + 0.15
    k.strands([[(s * 0.205, -0.007, haut - 0.004), (s * 0.2, -0.007, haut + 0.004), (0, -0.0085, clou)] for s in (-1, 1)], 0.0012, "lib_cotton", 5, color="#d9cbb0")
    k.cyl(0.0032, 0.0032, 0.014, (0, 0, clou), "lib_brass", seg=12, rot=(90, 0, 0))
    k.cyl(0.0056, 0.0056, 0.0025, (0, -0.0135, clou), "lib_brass", seg=14, bevel=0.0008, rot=(90, 0, 0))


# --------------------------------------------------------------------------- autres objets au mur

@piece("macrame", "Macramé à franges", "decor", "wall_art", mount="wall", mount_height=1.0, styles=["scandinave"],
       variants=[("ecru", "Écru", "#ece2cf"), ("terracotta", "Terracotta", "#c07a58"), ("sauge", "Vert sauge", "#9aa78d"), ("ocre", "Ocre", "#cc9c4d")],
       tags=["macramé", "coton", "franges", "bohème", "tissage", "tête de lit", "chambre", "salon"])
def macrame(k):
    z0, pas, etage = 0.86, 0.1, 0.082
    tige = smooth_path([(-0.37, -0.02, z0 + 0.004), (-0.2, -0.021, z0 - 0.004), (0.0, -0.019, z0 + 0.003), (0.2, -0.021, z0 - 0.002), (0.37, -0.02, z0 + 0.007)], 0.045)
    n = len(tige) - 1
    k.tube(tige, [0.0115 - 0.0035 * i / n + 0.0011 * math.sin(2.3 * i) for i in range(n + 1)], "lib_pine", seg=9, color="#c7ab84")
    brins, franges, noeuds = [], [], []
    for r in range(6):                                       # filet en triangle : 6 nœuds, puis 5, 4…
        for i in range(6 - r):
            x, z = (i - (5 - r) / 2) * pas, z0 - 0.085 - r * etage
            noeuds.append((x, z))
            if r == 0:
                for e in (-0.021, -0.011, 0.011, 0.021):
                    brins.append([(x + e, -0.022, z0 - 0.008), (x + 0.85 * e, -0.02, z + 0.045), (x + 0.2 * e, -0.02, z)])
            for s in (-1, 1):
                j = i + (s - 1) // 2
                if r < 5 and 0 <= j < 5 - r:                  # deux brins par maille, un peu ventrus
                    xb, zb = x + s * pas / 2, z - etage
                    for e in (-0.0045, 0.0045):
                        brins.append([(x + 0.4 * e, -0.02, z), (x + s * pas * 0.18 + 1.5 * e, -0.018, z - 0.3 * etage), (x + s * pas * 0.36 + 1.4 * e, -0.018, z - 0.68 * etage), (xb + 0.4 * e, -0.02, zb)])
                else:                                         # au bord du filet, les brins tombent en frange
                    for q in range(5 if r < 5 else 4):
                        xf = x + s * (0.003 + 0.0098 * q)
                        bas = 0.015 + 0.62 * abs(xf) + k.rng.uniform(-0.004, 0.004)
                        f = k.rng.uniform(-0.005, 0.005)
                        franges.append([(x, -0.02, z), (xf - s * 0.002, -0.017 - 0.002 * (q % 2), z - 0.045), (xf + f, -0.014 - 0.004 * (q % 2), (z + bas) / 2), (xf - f, -0.014 - 0.003 * (q % 3), bas)])
    eclaircir(k.strands(brins, 0.0032, "tint_fiber", 4), 1.45)
    eclaircir(k.strands(franges, 0.0036, "tint_fiber", 3), 1.5)
    for x, z in noeuds:
        eclaircir(k.lathe([(0.004, -0.019), (0.009, -0.0135), (0.0066, -0.007), (0.0108, 0.0), (0.0066, 0.007), (0.009, 0.0135), (0.004, 0.019)], (x, -0.02, z), "tint_fiber", seg=7), 1.35)
    tetes = [[(x + e + 0.0016 * math.sin(a), -0.02 - 0.0142 * math.sin(a), z0 + 0.0142 * math.cos(a)) for a in (math.tau * q / 8 for q in range(8))] for x in ((i - 2.5) * pas for i in range(6)) for e in (-0.016, 0.016)]
    eclaircir(k.strands(tetes, 0.0046, "tint_fiber", 4, closed=True), 1.35)
    k.strands([[(s * 0.33, -0.032, z0 + 0.002), (s * 0.325, -0.024, z0 + 0.014), (0, -0.012, z0 + 0.19)] for s in (-1, 1)], 0.0026, "tint_fiber", 5)
    k.cyl(0.0045, 0.0045, 0.016, (0, 0, z0 + 0.19), "lib_brass", seg=12, rot=(90, 0, 0))


def assiette_murale(k, r, x, z, mat="lib_ceramic", color=None):
    """Assiette accrochée face à -Y ; rend le repère de sa face pour y poser un motif."""
    k.lathe([(0, 0.004), (r * 0.5, 0.004), (r * 0.6, 0.006), (r * 0.74, 0.0145), (r * 0.985, 0.0215), (r, 0.0228), (r, 0.0242), (r * 0.985, 0.0248), (r * 0.74, 0.0184), (r * 0.62, 0.0102), (r * 0.56, 0.0086), (0, 0.0086)],
            (x, -0.002, z), mat, seg=36, rot=(90, 0, 0), color=color)


def motif(k, formes, x, z, leve=0.0092):
    """Aplats émaillés sur le fond plat d'une assiette : formes = [[(u, v), …], …], u vers la droite, v vers le haut."""
    bm = bmesh.new()
    for f in formes:
        bm.faces.new([bm.verts.new((x + u, -0.002 - leve, z + v)) for u, v in f])
    k.add(bm, "tint_ceramic")


def petale(a, r0, r1, large, n=5):
    """Contour de pétale ou de feuille, de r0 à r1 dans la direction a (sens direct, vu de face)."""
    bords = [(r0 + (r1 - r0) * t, -large / 2 * math.sin(math.pi * t ** 0.85)) for t in (i / n for i in range(n + 1))]
    pts = bords + [(r, -e) for r, e in bords[-2:0:-1]]
    return [(r * math.cos(a) - e * math.sin(a), r * math.sin(a) + e * math.cos(a)) for r, e in pts]


@piece("assiettes_murales", "Assiettes à accrocher", "decor", "wall_art", mount="wall", mount_height=1.25, styles=["classique", "scandinave"],
       variants=[("nuit", "Bleu nuit", "#2f4a68"), ("terracotta", "Terracotta", "#b9674a"), ("sauge", "Vert sauge", "#7d9379"), ("noir", "Noir", "#2e2f31")],
       tags=["assiettes", "céramique", "faïence", "composition", "cuisine", "salle à manger", "entrée"])
def assiettes_murales(k):
    creme = "#f4eee2"
    assiette_murale(k, 0.14, 0, 0.3, color=creme)             # grande fleur
    motif(k, [petale(math.tau * i / 10, 0.018, 0.08, 0.031) for i in range(10)] + [[(u, v) for u, v, _ in cercle(0.0125, 0, 14)]], 0, 0.3)
    assiette_murale(k, 0.11, 0.275, 0.39, "tint_ceramic")
    assiette_murale(k, 0.115, -0.28, 0.385, color=creme)      # filets au bord
    assiette_murale(k, 0.09, -0.225, 0.15, "tint_ceramic")
    assiette_murale(k, 0.125, 0.255, 0.125, color=creme)      # rameau
    assiette_murale(k, 0.075, 0.02, 0.068, color="#e4d3b6")
    for r, e in ((0.0985, 0.0024), (0.0895, 0.0012), (0.0605, 0.0012)):
        k.tube([(-0.28 + r * math.cos(a), -0.002 - (0.0086 if r < 0.07 else 0.0184 + (r - 0.0851) * 0.227) - 0.0002, 0.385 + r * math.sin(a)) for a in (math.tau * i / 44 for i in range(44))], e * 0.6, "tint_ceramic", seg=4, closed=True)
    tige = [(0.255 - 0.045 + 0.09 * t, -0.0112, 0.125 - 0.05 + 0.1 * t + 0.012 * math.sin(3 * t)) for t in (i / 8 for i in range(9))]
    k.strands([tige], 0.0011, "tint_ceramic", 4)
    feuilles = []
    for i in range(1, 8):
        (u, _, v), s = tige[i], 1 if i % 2 else -1
        feuilles.append([(u - 0.255 + a, v - 0.125 + b) for a, b in petale(math.radians(48 + 52 * s), 0.001, 0.036 - 0.0018 * i, 0.0145)])
    feuilles.append([(tige[8][0] - 0.255 + a, tige[8][2] - 0.125 + b) for a, b in petale(math.radians(50), 0, 0.03, 0.013)])
    motif(k, feuilles, 0.255, 0.125)


@piece("horloge", "Horloge ronde en bois", "decor", "decor", mount="wall", mount_height=1.65, variants=BOIS, styles=["scandinave", "industriel"],
       tags=["horloge", "pendule", "ronde", "bois", "cuisine", "salon", "bureau", "entrée"])
def horloge(k):
    r, c = 0.18, 0.18
    dos = len(k.parts)
    k.lathe([(0, 0.012), (r - 0.014, 0.012), (r - 0.0135, 0.0215)], (0, 0, 0), "lib_lacquer", seg=60, color="#f6f1e6")
    k.lathe([(r - 0.016, 0), (r - 0.003, 0), (r, 0.004), (r, 0.03), (r - 0.003, 0.0345), (r - 0.0105, 0.0345), (r - 0.0135, 0.032), (r - 0.0145, 0.0115)], (0, 0, 0), "tint_oak", seg=60)
    for i in range(12):                                       # index des heures : quatre longs, huit courts
        long, large = (0.026, 0.0046) if i % 3 == 0 else (0.015, 0.0028)
        a = math.tau * i / 12
        k.box((long, large, 0.0009), ((r - 0.021 - long / 2) * math.cos(a), (r - 0.021 - long / 2) * math.sin(a), 0.0121), "lib_metal_black", r=0, rot=(0, 0, math.degrees(a)))
    for heure, long, large, z, mat in ((10.17, 0.088, 0.0074, 0.0146, "lib_metal_black"), (2.0, 0.128, 0.0052, 0.0168, "lib_metal_black"), (7.0, 0.118, 0.0014, 0.0187, "lib_brass")):
        a = math.radians(90 - 30 * heure)
        k.prism([(-0.024, -large * 0.5), (long * 0.7, -large * 0.42), (long, -large * 0.12), (long, large * 0.12), (long * 0.7, large * 0.42), (-0.024, large * 0.5)], 0.0012, (0, 0, z), mat, r=0.0003, rot=(0, 0, math.degrees(a)))
    k.lathe([(0, 0.012), (0.0062, 0.012), (0.0062, 0.0205), (0.0048, 0.0222), (0, 0.0225)], (0, 0, 0), "lib_brass", seg=18)
    k.group(dos, (0, 0, c), (90, 0, 0))


@piece("miroir_soleil", "Miroir soleil en rotin", "decor", "mirror", mount="wall", mount_height=1.25, styles=["scandinave"],
       variants=[("naturel", "Naturel", "#c69c62"), ("miel", "Miel foncé", "#8f6438"), ("noir", "Noir", "#35322e"), ("blanchi", "Blanchi", "#e6dcc8")],
       tags=["miroir", "soleil", "rotin", "rond", "rétro", "bohème", "entrée", "chambre", "salon"])
def miroir_soleil(k):
    c, r = 0.35, 0.145
    k.lathe([(0, 0.0135), (r - 0.004, 0.0135)], (0, 0, c), "lib_mirror", seg=56, rot=(90, 0, 0))["sans_reflet"] = True
    k.disc(2 * r + 0.006, 2 * r + 0.006, 0.009, (0, -0.002, c), "lib_pine", r=0.001, n=40, rot=(90, 0, 0))
    petales, rayons, n = [], [], 18
    for i in range(n):
        a = math.tau * i / n
        petales.append([(rr * math.cos(a + e), -0.014 - 0.006 * (rr - r) / 0.2, c + rr * math.sin(a + e)) for rr, e in
                        ((0.142, -0.13), (0.2, -0.15), (0.26, -0.148), (0.305, -0.122), (0.332, -0.076), (0.345, 0.0), (0.332, 0.076), (0.305, 0.122), (0.26, 0.148), (0.2, 0.15), (0.142, 0.13))])
        rayons.append([(rr * math.cos(a), -0.012, c + rr * math.sin(a)) for rr in (0.142, 0.285)])
    eclaircir(k.strands([smooth_path(p, 0.021) for p in petales], 0.0046, "tint_rattan", 4), 1.3)
    k.strands(rayons, 0.0036, "tint_rattan", 5, caps=True)
    for rr, e, y in ((r, 0.0088, 0.0165), (r + 0.0155, 0.0066, 0.0135), (0.232, 0.0042, 0.0075)):
        k.tube([(rr * math.cos(a), -y, c + rr * math.sin(a)) for a in (math.tau * i / 44 for i in range(44))], e, "tint_rattan", seg=6, closed=True)
    ligatures = []
    for i in range(n):                                        # liens de rotin fendu autour du cercle, au creux des pétales
        a = math.tau * (i + 0.5) / n
        u, v = math.cos(a), math.sin(a)
        for d in (-0.0035, 0.0035):
            ligatures.append([((r + 0.0078 + 0.0185 * math.cos(b)) * u - d * v, -0.0155 - 0.0098 * math.sin(b), c + (r + 0.0078 + 0.0185 * math.cos(b)) * v + d * u) for b in (0.1, 1.0, 2.14, 3.04)])
    k.strands(ligatures, 0.0024, "tint_rattan", 3)


@piece("etagere_murale", "Étagère murale garnie", "storage", "shelf", mount="wall", mount_height=1.2, variants=BOIS, styles=["industriel", "scandinave"],
       tags=["étagère", "murale", "bois", "acier", "livres", "plante", "salon", "bureau", "chambre", "cuisine"])
def etagere_murale(k):
    l, p, e, h, f = 0.8, 0.2, 0.022, 0.332, 0.008              # f = section du fer carré
    for z in (0.0, h):
        k.box((l, p, e), (0, -p / 2 - 0.009, z + f), "tint_oak", r=0.0025)
    for x in (-0.335, 0.335):                                 # un cadre de fer fermé de chaque côté, les planches posées dedans
        for y in (-f / 2, -p - f * 1.5 - 0.002):
            k.box((f, f, h + f), (x, y, 0), "lib_metal_black", r=0.0008, seg=1)
        for z in (0.0, h):
            k.box((f, p + 0.0026, f - 0.0006), (x, -p / 2 - 0.0092, z), "lib_metal_black", r=0.0006, seg=1)
        for z in (0.07, 0.27):
            k.box((0.03, 0.003, 0.03), (x, -0.0015, z), "lib_metal_black", r=0.001, seg=1)
    bas, haut = f + e, h + f + e
    rangee(k, -0.324, 0.0, -0.186, bas, 0.255, 0.155, penche=1)
    jarre = galbe([(0.036, 0), (0.044, 0.004), (0.066, 0.055), (0.072, 0.1), (0.062, 0.145), (0.04, 0.17), (0.0375, 0.177), (0.046, 0.189)], 0.017)
    k.lathe([(0, 0), *jarre, (0.0435, 0.19), (0.034, 0.177), (0.036, 0.165), (0, 0.15)], (0.085, -0.105, bas), "lib_ceramic", seg=34, color="#dccdb4")
    dessus = pile(k, 0.235, -0.18, bas, [(0.19, 0.14, 0.024, "#59697a"), (0.17, 0.13, 0.019, "#e6dcc6"), (0.15, 0.12, 0.016, "#b56a4c")])
    k.lathe([(0, 0), (0.026, 0), (0.028, 0.002), (0.037, 0.026), (0.0385, 0.046), (0.0365, 0.0472), (0.0345, 0.03), (0, 0.02)], (0.24, -0.115, dessus), "lib_ceramic", seg=26, color="#8fa189")
    # plante retombante, les tiges passent devant la planche
    debut, vert, axes = len(k.parts), Feuillage(k), []
    eclaircir(k.lathe([(0, 0), (0.044, 0), (0.048, 0.002), (0.062, 0.085), (0.063, 0.092), (0.0605, 0.093), (0.057, 0.08), (0, 0.07)], (0, 0, 0), "lib_ceramic", seg=32, color="#f4ecdd"), 1.4)
    z = terreau(k, 0.0575, 0.078)

    def pousse(v, q, cap, cote, t):
        a = math.degrees(math.atan2(q.y, q.x)) if cap is None else cap
        v.feuille(q, a + cote * k.rng.uniform(35, 75), k.rng.uniform(-30, 5), 0.056 - 0.019 * t, 0.044 - 0.014 * t, COEUR, "#5b8c45" if t > 0.75 else "#3f7039", "#8db068", n=4, tombe=0.8, creux=0.6)
    for i, (a, chute) in enumerate(((-150, 0.2), (-122, 0.31), (-96, 0.16), (-74, 0.36), (-50, 0.24), (-24, 0.13), (18, 0.0), (70, 0.0), (120, 0.0), (165, 0.0))):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        ligne = [(0.02 * c, 0.02 * s, z), (0.045 * c, 0.045 * s, z + 0.04), (0.068 * c, 0.068 * s, z + 0.032)]
        if chute:                                             # le bord de la planche est à y = -0.115 du pot
            ligne += [(0.095 * c, min(0.1 * s, -0.075), 0.055), (0.1 * c, -0.13, 0.012), (0.105 * c, -0.128, -0.5 * chute), (0.1 * c + 0.008, -0.131, -chute)]
        axes.append(liane(k, vert, ligne, pousse, 0.034))
    for i in range(14):
        a, r = OR * i, 0.05 * math.sqrt((i + 1) / 14)
        q = Vector((r * math.cos(a), r * math.sin(a), z + 0.045 - 0.2 * r))
        axes.append([Vector((0.3 * q.x, 0.3 * q.y, z)), q])
        vert.feuille(q, math.degrees(a), k.rng.uniform(0, 45), 0.058, 0.046, COEUR, "#3f7039", "#8db068", n=4, tombe=0.7, creux=0.6)
    vert.poser(1.2)
    tiges(k, axes, 0.0014, "#7d9a54", seg=3, saut=2)
    k.group(debut, (-0.245, -0.094, haut))
    boule = galbe([(0.03, 0), (0.04, 0.003), (0.062, 0.032), (0.067, 0.058), (0.054, 0.092), (0.028, 0.111), (0.0255, 0.117), (0.0285, 0.126)], 0.015)
    k.lathe([(0, 0), *boule, (0.0265, 0.1265), (0.0225, 0.117), (0, 0.108)], (0.32, -0.108, haut), "lib_ceramic", seg=34, color="#b86f50")
    k.surface(haut)


# --------------------------------------------------------------------------- vases et fleurs

ROND = [(0.5 + 0.5 * math.cos(a), 0.47 * math.sin(a)) for a in (math.tau * i / 9 for i in range(9))]
CIRES = [("ivoire", "Ivoire", "#f1e7d3"), ("terracotta", "Terracotta", "#c47d5c"), ("sauge", "Vert sauge", "#a5af96"), ("nuit", "Bleu nuit", "#46576b")]
PETALES = [("poudre", "Rose poudré", "#eab9b3"), ("blanc", "Blanc crème", "#f6efe2"), ("corail", "Corail", "#e2745f"), ("jaune", "Jaune pâle", "#f0cf7c")]


def eucalyptus(k, vert, axe, taille, debut=0.3, couche=False):
    """Feuilles rondes par paires croisées le long d'une tige lissée, plus petites au bout. couche = rameau posé à plat."""
    n, cap0 = len(axe) - 1, k.rng.uniform(0, 90)
    for i in range(int(debut * n), n + 1):
        d, t = axe[min(n, i + 1)] - axe[max(0, i - 1)], (i / n - debut) / (1 - debut)
        sens = math.degrees(math.atan2(d.y, d.x))
        for s in (-1, 1):
            cap = sens + s * k.rng.uniform(38, 72) if couche else cap0 + 90 * (i % 2) + 90 * s + k.rng.uniform(-14, 14)
            vert.eventail(axe[i], cap, k.rng.uniform(8, 42), taille * (1 - 0.5 * t) * k.rng.uniform(0.9, 1.1), ROND, "#728f7d" if i % 3 else "#8fa892", "#adbfa8", tombe=0.3, creux=0.3, centre=(0.45, 0))


@piece("vase_branches", "Vase anneau et eucalyptus", "decor", "decor", mount="surface", styles=["scandinave"], variants=GRES,
       tags=["vase", "branches", "eucalyptus", "anneau", "grès", "console", "commode", "salon", "chambre", "entrée"])
def vase_branches(k):
    r, e, c = 0.076, 0.033, 0.114
    k.tube([(r * math.cos(a), 0, c + r * math.sin(a)) for a in (math.tau * i / 40 for i in range(40))], e, "tint_stoneware", seg=20, closed=True)
    k.lathe([(0, 0), (0.031, 0), (0.033, 0.002), (0.0285, 0.01), (0.026, 0.02), (0, 0.02)], (0, 0, 0), "tint_stoneware", seg=28)
    haut = c + r + e
    k.lathe([(0.013, haut - 0.012), (0.0175, haut - 0.004), (0.0148, haut + 0.006), (0.0145, haut + 0.02), (0.0185, haut + 0.031), (0.0172, haut + 0.0325), (0.0122, haut + 0.02), (0.012, haut + 0.004), (0, haut + 0.002)], (0, 0, 0), "tint_stoneware", seg=28)
    vert, axes = Feuillage(k), []
    for i, (cap, long, ouvre) in enumerate(((10, 0.42, 0.42), (150, 0.4, 0.5), (75, 0.47, 0.16), (-95, 0.36, 0.42), (205, 0.44, 0.22), (-40, 0.32, 0.62))):
        x, y = math.cos(math.radians(cap)), math.sin(math.radians(cap))
        axe = smooth_path([(0.004 * x, 0.004 * y, haut), (0.008 * x, 0.008 * y, haut + 0.04), (0.35 * ouvre * long * x, 0.35 * ouvre * long * y, haut + 0.55 * long), (ouvre * long * x, ouvre * long * y, haut + long * (1 - 0.35 * ouvre * ouvre))], 0.03)
        axes.append(axe)
        eucalyptus(k, vert, axe, 0.046 - 0.002 * i, 0.32)
    vert.poser(1.3)
    tiges(k, axes, (0.0021, 0.0009), "#8a6f5a", seg=4, saut=2)


def pivoine(k, at, rot, r, ouvert=1.0, n=27):
    """Pivoine : pétales serrés au cœur, étalés autour. ouvert = 0 bouton, 1 épanouie."""
    debut, fleur = len(k.parts), Feuillage(k)
    profil = forme((0, 0.3), (0.35, 0.82), (0.7, 1), (1, 0.62))
    for i in range(n):
        t = i / (n - 1)
        a = math.degrees(OR * i)
        base = (0.005 * math.cos(OR * i), 0.005 * math.sin(OR * i), -0.34 * r * t)
        fleur.feuille(base, a, 84 - 62 * ouvert * t ** 1.15 + k.rng.uniform(-6, 6), r * (0.62 + 0.42 * t), r * (0.62 + 0.4 * t), profil, "#ffffff", "#ececec", n=3, tombe=-1.1 + 0.8 * t * ouvert, creux=-0.55, onde=0.05)
    fleur.poser(2.3, "tint_petal")                            # l'ombre entre les pétales suffit : sans cela, la fleur vire au brun
    vert = Feuillage(k)
    for i in range(5):
        vert.feuille((0, 0, -0.36 * r), 72 * i + 20, 18, 0.72 * r, 0.3 * r, n=3, vert="#5d8a4b", clair="#86ab66", tombe=-0.6, creux=-0.4)
    vert.poser(1.2)
    k.group(debut, at, rot)


@piece("vase_fleurs", "Bouquet de pivoines", "decor", "decor", mount="surface", styles=["classique", "scandinave"], variants=PETALES,
       tags=["bouquet", "fleurs", "pivoines", "vase", "verre", "table", "console", "salon", "salle à manger", "chambre"])
def vase_fleurs(k):
    col = 0.185
    k.lathe([(0, 0), (0.042, 0), (0.046, 0.003), (0.05, 0.03), (0.0445, 0.105), (0.0465, 0.15), (0.054, col), (0.0525, col + 0.0008), (0.0445, 0.15), (0.0425, 0.105), (0.048, 0.03), (0.044, 0.012), (0, 0.011)], (0, 0, 0), "lib_glass", seg=36)
    k.lathe([(0, 0.0115), (0.0435, 0.0125), (0.0475, 0.03), (0.042, 0.105), (0.042, 0.128), (0, 0.128)], (0, 0, 0), "lib_glass", seg=28, color="#c4ddda")
    centre, queues, vert = Vector((0, 0, col + 0.035)), [], Feuillage(k)
    for i, (cap, incline, r, ouvert) in enumerate(((40, 6, 0.056, 1), (15, 44, 0.054, 1), (135, 40, 0.056, 0.9), (255, 46, 0.055, 1), (75, 74, 0.05, 0.85), (195, 72, 0.052, 1), (318, 76, 0.052, 0.95), (-25, 30, 0.032, 0.15), (200, 24, 0.034, 0.2))):
        a, b = math.radians(cap), math.radians(incline)
        d = Vector((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b)))
        tete = centre + Vector((d.x * 0.105, d.y * 0.105, d.z * 0.118 + (0.03 if ouvert < 0.5 else 0)))
        pivoine(k, tuple(tete), (0, incline * 0.85, cap), r, ouvert, 27 if ouvert > 0.5 else 11)
        pied = tete - d * 0.36 * r
        queues.append(smooth_path([(-0.03 * math.cos(a), -0.03 * math.sin(a), 0.018), (0.012 * math.cos(a), 0.012 * math.sin(a), 0.13), (0.03 * math.cos(a) * math.sin(b), 0.03 * math.sin(a) * math.sin(b), col + 0.01), tuple(pied)], 0.035))
    for i in range(18):
        a, e = OR * i + 0.6, i % 3
        vert.feuille((0.034 * math.cos(a), 0.034 * math.sin(a), col - 0.004 + 0.022 * e), math.degrees(a), 34 + 9 * e, 0.1 + 0.01 * (i % 4), 0.05, vert="#3f6d3c", clair="#7da263", n=5, tombe=1.5 - 0.35 * e, creux=0.6)
    vert.poser(1.35)
    blanc, brins = Feuillage(k), []
    etoile = [(0.5 + (0.5 if i % 2 == 0 else 0.26) * math.cos(math.pi * i / 5), (0.5 if i % 2 == 0 else 0.26) * math.sin(math.pi * i / 5)) for i in range(10)]
    for i in range(7):                                        # gypsophile entre les pivoines
        a, b = OR * i + 1.9, math.radians(24 + 9 * i)
        d = Vector((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b)))
        noeud = centre + d * 0.135
        brins.append([centre + d * 0.02, noeud])
        for _ in range(8):
            q = noeud + (d + Vector((k.rng.gauss(0, 0.6), k.rng.gauss(0, 0.6), k.rng.gauss(0, 0.6)))).normalized() * k.rng.uniform(0.018, 0.048)
            brins.append([noeud, q])
            blanc.eventail(q - Vector((0.009, 0, 0)), 0, k.rng.uniform(-30, 30), 0.018, etoile, "#ffffff", "#efe6c4", centre=(0.5, 0), leve=-0.12)
    blanc.poser(1.6, "lib_petal")
    tiges(k, queues, 0.0026, "#5f8a4a", seg=5)
    tiges(k, brins, 0.0006, "#8fae74", seg=3)


@piece("vase_trio", "Trio de vases en grès", "decor", "decor", mount="surface", styles=["scandinave", "industriel"], variants=GRES,
       tags=["vase", "trio", "grès", "soliflore", "cannelé", "cheminée", "console", "étagère", "salon"])
def vase_trio(k):
    bouteille = galbe([(0.032, 0), (0.038, 0.004), (0.05, 0.04), (0.05, 0.085), (0.032, 0.135), (0.0165, 0.175), (0.0135, 0.22), (0.0165, 0.258)], 0.016)
    k.lathe([(0, 0), *bouteille, (0.015, 0.2592), (0.0115, 0.25), (0.0095, 0.215), (0, 0.21)], (-0.082, 0.02, 0), "tint_stoneware", seg=36)
    debut = len(k.parts)
    cannelures(k, [(0.036, 0, 0), (0.042, 0.003, 0.4), (0.046, 0.014, 1), (0.05, 0.07, 1), (0.047, 0.118, 1), (0.038, 0.142, 0.6), (0.032, 0.152, 0), (0.0335, 0.166, 0), (0.032, 0.1672, 0), (0.0285, 0.153, 0), (0.028, 0.12, 0)], 18, 0.0042, "tint_stoneware", "#d4cdc3")
    k.group(debut, (0.045, 0.036, 0))
    boule = galbe([(0.028, 0), (0.038, 0.004), (0.056, 0.028), (0.0585, 0.05), (0.047, 0.078), (0.026, 0.091), (0.0225, 0.095)], 0.0085)
    k.lathe([(0, 0), *boule, (0.0205, 0.0955), (0.0195, 0.086), (0.0195, 0.03), (0, 0.03)], (0.012, -0.062, 0), "tint_stoneware", seg=36, color="#a9a198")
    axes = []
    for cap, long, ouvre in ((20, 0.27, 0.3), (140, 0.2, 0.42), (-70, 0.235, 0.34), (230, 0.29, 0.16)):       # craspédias, petites boules jaunes
        x, y = math.cos(math.radians(cap)), math.sin(math.radians(cap))
        axe = smooth_path([(-0.082 + 0.003 * x, 0.02 + 0.003 * y, 0.215), (-0.082 + 0.0085 * x, 0.02 + 0.0085 * y, 0.262), (-0.082 + 0.5 * ouvre * long * x, 0.02 + 0.5 * ouvre * long * y, 0.262 + 0.55 * long), (-0.082 + ouvre * long * x, 0.02 + ouvre * long * y, 0.262 + 0.97 * long)], 0.025)
        axes.append(axe)
        o = k.sphere(0.0135, tuple(axe[-1] - Vector((0, 0, 0.006))), "lib_foliage", scale=(1, 1, 0.9), sub=2, color="#dcb13a")
        k.rumple(o, 0.0016, 0.004)
    tiges(k, axes, 0.0013, "#93a066", seg=4)


# --------------------------------------------------------------------------- objets à poser

@piece("bougies", "Bougies sur plateau de laiton", "decor", "decor", mount="surface", styles=["scandinave", "classique"], variants=CIRES,
       tags=["bougies", "bougie", "cire", "plateau", "laiton", "lumière", "table basse", "salon", "salle de bain", "chambre"])
def bougies(k):
    k.lathe([(0, 0), (0.116, 0), (0.123, 0.002), (0.128, 0.012), (0.1265, 0.0135), (0.1245, 0.0125), (0.12, 0.0048), (0, 0.004)], (0, 0, 0), "lib_brass", seg=48)
    for x, y, r, h in ((-0.045, 0.03, 0.036, 0.165), (0.044, 0.036, 0.036, 0.115), (0.006, -0.046, 0.036, 0.074)):
        cire = k.lathe([(0, 0), (r - 0.0008, 0), (r, 0.001), (r, h - 0.0045), (r - 0.001, h - 0.001), (r - 0.0032, h), (r - 0.0065, h - 0.0024), (r * 0.55, h - 0.0075), (0, h - 0.0085)], (x, y, 0.0044), "tint_wax", seg=36)
        k.rumple(cire, 0.0009, 0.03)
        k.tube([(x, y, h - 0.005), (x + 0.0004, y, h + 0.003), (x + 0.0014, y, h + 0.0095)], 0.0009, "lib_metal_black", seg=5)
        feu = k.lathe([(0, 0), (0.0026, 0.0018), (0.0043, 0.0062), (0.0044, 0.0105), (0.0034, 0.0165), (0.0017, 0.0235), (0, 0.031)], (x + 0.0012, y, h + 0.0062), "lib_flame", seg=12)
        k.paint(feu, lambda _x, _y, zz: melange("#fff6cf", "#ffb45c", max(0.0, zz / 0.031) ** 1.4))
        for a, chute in ((200 + 900 * x, 0.32), (285 - 700 * y, 0.2)):                                             # coulures
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            k.taper([(x + (r - 0.004) * c, y + (r - 0.004) * s, h + 0.0042), (x + (r + 0.0002) * c, y + (r + 0.0002) * s, h + 0.0005), (x + r * c, y + r * s, h - chute * h)], 0.0022, 0.0031, "tint_wax", step=0.012, seg=6)
    k.light((0, -0.13, 0.32), color="#ffc081", intensity=1.4, distance=2.6)       # une seule lumière, devant : elle éclaire aussi la cire
    vert = Feuillage(k)
    axe = smooth_path([(0.098 * math.cos(a), 0.098 * math.sin(a), 0.0085 + 0.004 * (i % 2)) for i, a in enumerate(math.radians(q) for q in (-150, -120, -92, -64, -38))], 0.017)
    eucalyptus(k, vert, axe, 0.026, 0.0, couche=True)
    vert.poser(1.3)
    tiges(k, [axe], 0.0011, "#8a6f5a", seg=4, saut=2)


def beau_livre(k, x, y, z, w, d, e, mat, color=None, cap=0.0, etiquette="#efe6d2"):
    """Grand livre relié toile, posé à plat, dos arrondi vers -Y, gorge le long du mors. Rend la hauteur du dessus."""
    debut, c = len(k.parts), 0.003
    for zz in (0, e - c):
        k.box((w, d - 0.011, c), (0, 0.0055, zz), mat, r=0.0008, seg=1, color=color)
    y0 = -d / 2
    dos = [(y0 + 0.0125, e - 0.0002), (y0 + 0.0095, e - 0.0016), (y0 + 0.0062, e - 0.0004), (y0 + 0.0025, e - 0.0002), (y0 - 0.0006, e * 0.86), (y0 - 0.0022, e * 0.5), (y0 - 0.0006, e * 0.14), (y0 + 0.0025, 0.0002), (y0 + 0.0062, 0.0004), (y0 + 0.0095, 0.0016), (y0 + 0.0125, 0.0002)]
    k.sheet([[(-w / 2, yy, zz), (w / 2, yy, zz)] for yy, zz in dos], mat, color=color, flip=True)
    k.box((w - 0.008, d - 0.012, e - 2 * c), (0, 0.0022, c), "lib_paper", r=0, color="#f7f2e6")
    if etiquette:
        k.box((w * 0.3, 0.0006, e * 0.42), (0, y0 - 0.0021, e * 0.29), "lib_paper", r=0, color=etiquette)
    k.group(debut, (x, y, z), (0, 0, cap))
    return z + e


@piece("livres_poses", "Beaux livres et lunettes", "decor", "decor", mount="surface", variants=[("sable", "Sable", "#d9c4a0"), ("terracotta", "Terracotta", "#bb6e50"), ("sauge", "Vert sauge", "#8d9c84"), ("nuit", "Bleu nuit", "#3f5269")],
       tags=["livres", "beaux livres", "lecture", "lunettes", "table basse", "console", "chevet", "salon", "bureau"])
def livres_poses(k):
    z = beau_livre(k, 0, 0, 0, 0.3, 0.235, 0.034, "tint_linen", cap=-3)
    z = beau_livre(k, 0.006, 0.004, z, 0.27, 0.21, 0.027, "lib_paper", "#f2ece0", 5, "#3a3c3e")
    z = beau_livre(k, -0.008, 0.0, z, 0.235, 0.175, 0.022, "tint_linen", "#a49a8e", -7)
    debut = len(k.parts)
    for s in (-1, 1):                                         # lunettes rondes, branches repliées
        cx = s * 0.033
        k.tube([(cx + 0.0235 * math.cos(a), 0, 0.0245 + 0.0215 * math.sin(a)) for a in (math.tau * i / 26 for i in range(26))], 0.0014, "lib_metal_black", seg=6, closed=True)
        k.lathe([(0, 0), (0.0225, 0)], (cx, 0, 0.0245), "lib_glass", seg=22, rot=(90, 0, 0))
        k.tube([(cx + s * 0.0235, 0.0005, 0.03), (s * 0.0615, 0.003, 0.03), (s * 0.0622, 0.009, 0.0295), (s * 0.036, 0.014 + 0.004 * s, 0.027), (-s * 0.032, 0.017 + 0.004 * s, 0.021), (-s * 0.05, 0.018 + 0.004 * s, 0.009)], 0.0013, "lib_metal_black", seg=6, smooth=0.012)
    k.tube([(-0.0105, 0, 0.029), (-0.005, -0.001, 0.0335), (0.005, -0.001, 0.0335), (0.0105, 0, 0.029)], 0.0013, "lib_metal_black", seg=6, smooth=0.004)
    k.group(debut, (0.012, 0.0, z - 0.0014), (0, 0, 16))


@piece("plateau_the", "Plateau à thé", "decor", "decor", mount="surface", styles=["scandinave", "classique"], variants=[("blanc", "Blanc cassé", "#f3eee2"), ("celadon", "Céladon", "#a9bfae"), ("nuit", "Bleu nuit", "#34506e"), ("noir", "Noir", "#2d2e30")],
       tags=["thé", "théière", "tasses", "plateau", "biscuits", "table basse", "salon", "cuisine", "petit déjeuner"])
def plateau_the(k):
    w, d, h = 0.42, 0.28, 0.036
    contour = [(1, 0, 0), (0, 0.002, 0), (0, h - 0.002, 0), (0.002, h, 0), (0.0095, h, 0), (0.0115, h - 0.002, 0), (0.0125, 0.0098, 0)]
    k.loft([[(x, y, z) for x, y in rounded_rect(w - 2 * (q if q < 1 else 0.003), d - 2 * (q if q < 1 else 0.003), 0.035, 6)] for q, z, _ in contour], "lib_oak", caps=(True, True), grain=0)
    for s in (-1, 1):
        k.tube([(s * (w / 2 - 0.006), -0.05, h - 0.004), (s * (w / 2 + 0.001), -0.048, h + 0.017), (s * (w / 2 + 0.003), 0, h + 0.022), (s * (w / 2 + 0.001), 0.048, h + 0.017), (s * (w / 2 - 0.006), 0.05, h - 0.004)], 0.0036, "lib_brass", seg=8, smooth=0.006)
    z, debut = 0.0099, len(k.parts)
    corps = galbe([(0.036, 0), (0.046, 0.003), (0.066, 0.03), (0.069, 0.052), (0.058, 0.08), (0.038, 0.094)], 0.014)
    k.lathe([(0, 0.001), *corps, (0.036, 0.0935), (0, 0.09)], (0, 0, 0), "tint_ceramic", seg=36)
    k.lathe([(0.0395, 0.0925), (0.0402, 0.0955), (0.034, 0.1), (0.016, 0.1065), (0.006, 0.1085), (0.005, 0.112), (0.0105, 0.1175), (0.0108, 0.1215), (0.006, 0.1255), (0, 0.1262)], (0, 0, 0), "tint_ceramic", seg=28)
    k.taper([(0.052, 0, 0.034), (0.086, 0, 0.05), (0.102, 0, 0.078), (0.121, 0, 0.0945)], 0.0165, 0.0072, "tint_ceramic", step=0.012, seg=12)
    k.tube([(-0.05, 0, 0.082), (-0.078, 0, 0.0955), (-0.107, 0, 0.082), (-0.108, 0, 0.052), (-0.086, 0, 0.032), (-0.062, 0, 0.03)], 0.0052, "tint_ceramic", seg=8, smooth=0.006)
    k.group(debut, (-0.075, 0.03, z), (0, 0, -28))
    for x, y in ((0.062, -0.052), (0.138, 0.018)):            # gobelets sans anse, thé ambré
        k.lathe([(0, 0.001), (0.02, 0), (0.023, 0.002), (0.031, 0.02), (0.0335, 0.045), (0.034, 0.058), (0.0325, 0.0588), (0.031, 0.045), (0, 0.045)], (x, y, z), "tint_ceramic", seg=28)
        k.lathe([(0.0316, 0.0475), (0, 0.0475)], (x, y, z), "lib_lacquer", seg=22, color="#9c5a22")
    assiette(k, 0.056, (0.05, 0.072, z), "tint_ceramic", seg=30)
    for i, (x, y, t, a) in enumerate(((-0.017, 0.004, 0, 0), (0.017, 0.008, 0, 40), (0.001, -0.018, 0, 80), (0.002, 0.004, 0.0085, 20))):
        o = k.lathe([(0, 0), (0.0165, 0), (0.0185, 0.0025), (0.0182, 0.006), (0.014, 0.0085), (0, 0.0092)], (0.05 + x, 0.072 + y, z + 0.0062 + t), "lib_accent", seg=16, rot=(0, 0, a), color="#cf9a57")
        k.rumple(o, 0.0014, 0.009)
    k.rumple(k.box((0.115, 0.1, 0.0075), (-0.078, -0.078, z), "lib_linen", r=0.0032, seg=2, rot=(0, 0, 7)), 0.0014, 0.03)
    k.sweep([(-0.115, -0.07, z + 0.0102), (-0.075, -0.075, z + 0.0112), (-0.047, -0.0785, z + 0.0098)], (0.0044, 0.0016), "lib_brass", smooth=0.02)
    k.lathe([(0, 0), (0.0085, 0.0014), (0.0092, 0.0024), (0, 0.0012)], (-0.0385, -0.0796, z + 0.0088), "lib_brass", seg=16)


@piece("statuette", "Sculpture nœud", "decor", "decor", mount="surface", styles=["scandinave", "industriel"], variants=GRES,
       tags=["sculpture", "statuette", "nœud", "abstrait", "céramique", "étagère", "console", "cheminée", "bureau"])
def statuette(k):
    s, e, seg, n = 0.031, 0.0165, 20, 88

    def noeud(t):                                             # nœud de trèfle dressé sur deux de ses boucles
        return Vector((s * (math.sin(t) + 2 * math.sin(2 * t)), -0.62 * s * math.sin(3 * t), s * (2 * math.cos(2 * t) - math.cos(t))))
    bm, rangs = bmesh.new(), []
    for i in range(n):
        t = math.tau * i / n
        p, d = noeud(t), (noeud(t + 0.01) - noeud(t - 0.01)).normalized()
        u = (Vector((0, 1, 0)) - d * d.y).normalized()
        v = d.cross(u)
        rangs.append([bm.verts.new(p + (u * math.cos(math.tau * j / seg) + v * math.sin(math.tau * j / seg)) * e) for j in range(seg)])
    for i in range(n):
        for j in range(seg):
            bm.faces.new((rangs[i][j], rangs[i][(j + 1) % seg], rangs[(i + 1) % n][(j + 1) % seg], rangs[(i + 1) % n][j]))
    bas = min(v.co.z for v in bm.verts)
    k.add(bm, "tint_stoneware", (0, 0, 0.0285 - bas), soft=True)
    k.box((0.13, 0.07, 0.03), (0, 0, 0), "lib_oak", r=0.003)


@piece("radio_retro", "Radio rétro en bois", "decor", "decor", mount="surface", variants=BOIS,
       tags=["radio", "poste", "rétro", "bois", "musique", "cuisine", "commode", "étagère", "vintage"])
def radio_retro(k):
    w, d, h, zc = 0.28, 0.105, 0.165, 0.0905
    k.plate(w, h, d, (0, d / 2, zc), "tint_oak", corner=0.028, r=0.008, rot=(90, 0, 0), n=7)
    k.plate(w - 0.026, h - 0.026, 0.003, (0, -d / 2 + 0.0008, zc), "lib_lacquer", corner=0.017, r=0.001, rot=(90, 0, 0), color="#efe5d0")
    f = -d / 2 - 0.0022                                       # nu de la façade crème
    k.plate(0.136, 0.113, 0.0032, (-0.05, f, zc), "lib_linen", corner=0.012, r=0.0014, rot=(90, 0, 0), color="#a98a5c")
    k.tube([(-0.05 + x, f - 0.0012, zc + z) for x, z in rounded_rect(0.137, 0.114, 0.0125, 4)], 0.0016, "lib_brass", seg=6, closed=True)
    cadran = len(k.parts)
    k.lathe([(0.0295, 0), (0.0325, 0.0002), (0.0328, 0.0034), (0.0312, 0.0048), (0.0296, 0.0034), (0.0295, 0.0008)], (0, 0, 0), "lib_brass", seg=36)
    k.lathe([(0, 0.0008), (0.0296, 0.0008)], (0, 0, 0), "lib_lacquer", seg=30, color="#fbf6ea")
    for i in range(17):                                       # graduations, trois longueurs
        a, long = math.radians(200 - 13.75 * i), 0.0072 if i % 4 == 0 else 0.0042
        k.box((long, 0.0009 if i % 4 else 0.0014, 0.0004), ((0.0265 - long / 2) * math.cos(a), (0.0265 - long / 2) * math.sin(a), 0.00082), "lib_metal_black", r=0, rot=(0, 0, math.degrees(a)))
    k.box((0.0215, 0.0011, 0.0006), (0.0095 * math.cos(math.radians(62)), 0.0095 * math.sin(math.radians(62)), 0.0016), "lib_lacquer", r=0, rot=(0, 0, 62), color="#b8392c")
    k.lathe([(0, 0), (0.0046, 0), (0.0046, 0.0036), (0.003, 0.0046), (0, 0.0047)], (0, 0, 0), "lib_brass", seg=14)
    k.group(cadran, (0.078, f, zc + 0.019), (90, 0, 0))
    for x in (0.05, 0.078, 0.106):
        bouton = len(k.parts)
        k.lathe([(0, 0), (0.0098, 0), (0.0101, 0.002), (0.0092, 0.0112), (0.008, 0.0124), (0, 0.0126)], (0, 0, 0), "lib_brass", seg=20)
        k.box((0.0011, 0.0058, 0.0005), (0, 0.0044, 0.0125), "lib_metal_black", r=0)
        k.group(bouton, (x, f, zc - 0.041), (90, 0, 0))
        k.group(bouton, (0, 0, 0))
    haut = zc + h / 2
    k.sweep([(-0.104, 0, haut + 0.0012), (-0.088, 0, haut + 0.0055), (-0.06, 0, haut + 0.0235), (0, 0, haut + 0.0325), (0.06, 0, haut + 0.0235), (0.088, 0, haut + 0.0055), (0.104, 0, haut + 0.0012)], (0.019, 0.0032), "lib_leather", smooth=0.014)
    for x in (-0.099, 0.099):
        k.lathe([(0, 0), (0.0052, 0), (0.0046, 0.0018), (0, 0.0028)], (x, 0, haut + 0.0034), "lib_brass", seg=12)
    k.tube([(0.118, 0.036, haut - 0.006), (0.15, 0.039, haut + 0.07), (0.182, 0.042, haut + 0.146)], [0.0021, 0.0015, 0.0011], "lib_brass", seg=7)
    k.sphere(0.0026, (0.182, 0.042, haut + 0.1445), "lib_brass", sub=1)
    for x in (-0.105, 0.105):
        for y in (-0.034, 0.034):
            k.cyl(0.008, 0.009, 0.0092, (x, y, 0), "lib_metal_black", seg=12, bevel=0.001)


@piece("ordinateur_portable", "Ordinateur portable", "decor", "decor", mount="surface", styles=["scandinave", "industriel"],
       variants=[("argent", "Argent", "#b2b6b9"), ("sideral", "Gris sidéral", "#64676c"), ("dore", "Doré pâle", "#cbae93"), ("nuit", "Bleu nuit", "#38455a")],
       tags=["ordinateur", "portable", "bureau", "télétravail", "écran", "clavier", "table"])
def ordinateur_portable(k):
    w, d, e = 0.312, 0.218, 0.0102
    k.plate(w, d, e, (0, 0, 0.0016), "tint_lacquer", corner=0.012, r=0.0022, n=5)           # laque satinée : l'acier vire au noir dans une pièce sombre
    for x in (-0.12, 0.12):
        for y in (-0.085, 0.085):
            k.cyl(0.006, 0.006, 0.002, (x, y, 0), "lib_plastic_dark", seg=10, bevel=0)
    z = 0.0016 + e
    k.plate(0.274, 0.107, 0.0004, (0, 0.036, z), "lib_plastic_dark", corner=0.004, r=0, n=2, color="#6a6a6a")
    pas = 0.0192
    for r in range(6):                                        # rangée de fonctions basse, quatre rangées de lettres, barre d'espace
        y, prof = 0.036 + 0.0445 - r * 0.0178, 0.0105 if r == 0 else 0.0155
        larges = [0.0165] * 14 if r < 2 else [0.0245] + [0.0165] * 11 + [0.0275] if r == 2 else [0.029] + [0.0165] * 10 + [0.0422] if r == 3 else [0.0385] + [0.0165] * 9 + [0.052] if r == 4 else [0.0165, 0.0165, 0.0165, 0.021, 0.0945, 0.021, 0.0165, 0.0165, 0.0165, 0.0165]
        jeu = (0.2662 - sum(larges)) / (len(larges) - 1)
        x = -0.1331
        for large in larges:
            k.box((large, prof, 0.0012), (x + large / 2, y, z + 0.0003), "lib_plastic_dark", r=0)
            x += large + jeu
    k.plate(0.112, 0.066, 0.00035, (0, -0.06, z), "tint_lacquer", corner=0.005, r=0, n=3, color="#dedede")
    k.box((0.07, 0.004, 0.0006), (0, -d / 2 + 0.0024, z), "lib_plastic_dark", r=0, color="#8a8a8a")
    ecran = len(k.parts)
    k.plate(w, 0.208, 0.0046, (0, 0.0046, 0.104 + 0.003), "tint_lacquer", corner=0.012, r=0.0016, rot=(90, 0, 0), n=5)
    k.plate(w - 0.004, 0.204, 0.0005, (0, 0.0001, 0.107), "lib_plastic_dark", corner=0.0105, r=0, rot=(90, 0, 0), n=5)
    image(k, "paysage", 0.298, 0.186, (0, -0.0008, 0.0155))
    k.group(ecran, (0, d / 2 - 0.0085, z - 0.002), (-17, 0, 0))
    k.cyl(0.0043, 0.0043, 0.236, (-0.118, d / 2 - 0.006, z - 0.0005), "lib_plastic_dark", seg=12, bevel=0.0006, rot=(0, 90, 0))


@piece("reveil", "Réveil à cloches", "decor", "decor", mount="surface", styles=["classique", "industriel"],
       variants=[("rouge", "Rouge", "#b43a31"), ("noir", "Noir", "#2b2c2e"), ("ivoire", "Ivoire", "#efe6d2"), ("celadon", "Céladon", "#9cb7ab")],
       tags=["réveil", "horloge", "cloches", "chevet", "table de nuit", "chambre", "rétro"])
def reveil(k):
    zc, r, corps = 0.0705, 0.052, len(k.parts)
    k.lathe([(0, 0), (0.038, 0), (0.0475, 0.0045), (0.0515, 0.012), (r, 0.02), (r, 0.034), (0.0512, 0.0388), (0.0486, 0.0412), (0.0468, 0.0398), (0.0462, 0.0355)], (0, 0, 0), "tint_lacquer", seg=44)
    k.lathe([(0, 0.0355), (0.0463, 0.0355)], (0, 0, 0), "lib_lacquer", seg=36, color="#f7f2e6")
    for i in range(12):
        a, long = math.tau * i / 12, 0.0092 if i % 3 == 0 else 0.0055
        k.box((long, 0.0026 if i % 3 == 0 else 0.0014, 0.0004), ((0.0415 - long / 2) * math.cos(a), (0.0415 - long / 2) * math.sin(a), 0.03552), "lib_metal_black", r=0, rot=(0, 0, math.degrees(a)))
    for heure, long, large, z, mat in ((10.1, 0.0225, 0.0042, 0.0362, "lib_metal_black"), (2.0, 0.0335, 0.003, 0.0371, "lib_metal_black"), (6.5, 0.017, 0.0014, 0.038, "lib_brass")):
        a = math.radians(90 - 30 * heure)
        k.prism([(-0.006, -large * 0.3), (long * 0.6, -large * 0.5), (long, 0), (long * 0.6, large * 0.5), (-0.006, large * 0.3)], 0.0007, (0, 0, z), mat, r=0, rot=(0, 0, math.degrees(a)))
    k.lathe([(0, 0.0355), (0.0028, 0.0355), (0.0028, 0.0392), (0, 0.0398)], (0, 0, 0), "lib_brass", seg=12)
    for x, taille in ((-0.017, 0.0072), (0.017, 0.0072)):     # clés de remontage, au dos
        k.cyl(0.002, 0.002, 0.007, (x, -0.004, -0.007), "lib_brass", seg=8, bevel=0)
        k.box((2 * taille, 0.0016, 0.0068), (x, -0.004, -0.0135), "lib_brass", r=0.0006, seg=1)
    k.group(corps, (0, 0.0205, zc), (90, 0, 0))
    k.group(corps, (0, 0, 0))
    sommets = []
    for s in (-1, 1):
        a = math.radians(33 * s)
        u = Vector((math.sin(a), 0, math.cos(a)))
        k.tube([tuple(Vector((0, 0, zc)) + u * q) for q in (r - 0.002, r + 0.022)], 0.0019, "lib_brass", seg=8)
        k.lathe([(0, 0.0045), (0.0185, 0.0032), (0.0202, 0.0003), (0.0212, 0), (0.0218, 0.0006), (0.0212, 0.0062), (0.0175, 0.0142), (0.0105, 0.0195), (0, 0.0212)], tuple(Vector((0, 0, zc)) + u * (r + 0.0045)), "lib_brass", seg=28, rot=(0, 33 * s, 0))
        k.sphere(0.0031, tuple(Vector((0, 0, zc)) + u * (r + 0.0245)), "lib_brass", sub=2, rot=(0, 33 * s, 0))
        sommets.append(Vector((0, 0, zc)) + u * (r + 0.028))
        b = math.radians(180 - 37 * s)                        # pieds écartés, bille au bout
        v = Vector((math.sin(b), 0, math.cos(b)))
        k.taper([tuple(Vector((0, 0, zc)) + v * (r - 0.002)), tuple(Vector((0, 0, zc)) + v * (r + 0.0285))], 0.0042, 0.003, "lib_brass", step=0.02, seg=10)
        k.sphere(0.0046, tuple(Vector((0, 0, zc - 0.0046)) + v * (r + 0.0305)), "lib_brass", sub=2)
    k.tube([tuple(sommets[0]), (-0.032, 0, zc + 0.082), (0, 0, zc + 0.0895), (0.032, 0, zc + 0.082), tuple(sommets[1])], 0.0021, "lib_brass", seg=8, smooth=0.008)
    k.tube([(0, 0, zc + r - 0.002), (0, 0, zc + r + 0.0155)], 0.0014, "lib_brass", seg=6)           # marteau
    k.cyl(0.0036, 0.0036, 0.0135, (-0.00675, 0, zc + r + 0.0165), "lib_brass", seg=12, bevel=0.0008, rot=(0, 90, 0))


def cadre_pose(k, nom, w, h, at, cap, profil, marge, mat, penche=13):
    """Petit cadre debout : dos de carton, chevalet, incliné vers l'arrière ; at = milieu de l'arête d'appui."""
    debut = len(k.parts)
    cadre(k, nom, w, h, (0, 0, 0), profil, marge, mat)
    k.box((w - 0.008, 0.0026, h - 0.008), (0, 0.0012, 0.004), "lib_cardboard", r=0.0006, seg=1, color="#6f6152")
    k.group(debut, (0, 0, 0), (-penche, 0, 0))
    s, c = math.sin(math.radians(penche)), math.cos(math.radians(penche))
    haut = 0.68 * h
    k.sweep([(0, haut * s + 0.0045, haut * c), (0, haut * s + 0.42 * haut, 0.0016)], (0.3 * w, 0.0024), "lib_cardboard", up=(0, 0, 1), corner=0.0004, n=1, color="#6f6152")
    k.group(debut, at, (0, 0, cap))


@piece("cadre_photo", "Cadres photo à poser", "decor", "decor", mount="surface", variants=BOIS,
       tags=["cadre", "photo", "souvenir", "commode", "étagère", "console", "chevet", "bureau", "salon", "chambre"])
def cadre_photo(k):
    cadre_pose(k, "plage", 0.23, 0.18, (-0.055, 0.0, 0.0002), 9, [(0, 0), (0, 0.0142), (0.0012, 0.0155), (0.0118, 0.0155), (0.013, 0.0142), (0.013, 0.009)], 0.017, "tint_oak")
    cadre_pose(k, "dunes", 0.115, 0.15, (0.118, -0.045, 0.0002), -13, FINE, 0.012, "lib_brass")


@piece("coupe_deco", "Coupe et perles de bois", "decor", "decor", mount="surface", styles=["scandinave", "classique"], variants=GRES,
       tags=["coupe", "vide-poche", "perles", "bois", "grès", "table basse", "console", "salle à manger", "centre de table"])
def coupe_deco(k):
    dehors = galbe([(0.052, 0), (0.054, 0.004), (0.037, 0.018), (0.034, 0.03), (0.06, 0.044), (0.107, 0.066), (0.137, 0.104)], 0.014)
    dedans = galbe([(0.133, 0.105), (0.102, 0.0715), (0.058, 0.0545), (0.0, 0.05)], 0.018)
    k.lathe([(0, 0.002), *dehors, (0.1355, 0.1056), *dedans], (0, 0, 0), "tint_stoneware", seg=48)
    ligne = [(0.03, -30, 0.0615), (0.055, 10, 0.0635), (0.078, 60, 0.07), (0.088, 110, 0.0755), (0.09, 165, 0.0765), (0.095, 205, 0.08), (0.112, 232, 0.092), (0.1355, 247, 0.1155), (0.149, 254, 0.106), (0.1475, 258, 0.08), (0.146, 261, 0.055), (0.1475, 263, 0.03)]
    axe = smooth_path([(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z) for r, a, z in ligne], 0.004)
    e, reste, n = 0.0092, 0.0, 0
    for a, b in zip(axe, axe[1:]):                            # perles enfilées tous les deux rayons
        reste += (b - a).length
        if reste >= 2 * e:
            reste -= 2 * e
            n += 1
            k.sphere(e, (b.x, b.y, b.z - e), "lib_oak", sub=2, color="#f3e3cb" if n % 5 else "#8d6a48", rot=(0, 0, 40 * n))
    k.strands([axe[::4]], 0.0011, "lib_cotton", 4, color="#e4d8c0")
    p = axe[-1]
    k.strands([[(p.x, p.y, p.z), (p.x + 0.004 * math.cos(q), p.y + 0.004 * math.sin(q), p.z - 0.007), (p.x + 0.0062 * math.cos(q), p.y + 0.0062 * math.sin(q), 0.0015)] for q in (OR * i for i in range(16))], 0.0012, "lib_cotton", 3, color="#e4d8c0")
    k.lathe([(0.0014, -0.004), (0.0042, -0.0025), (0.0046, 0.0015), (0.0014, 0.004)], (p.x, p.y, p.z - 0.004), "lib_cotton", seg=10, color="#c9b894")
    for x, y, r in ((-0.012, 0.028, 0.034), (0.038, -0.036, 0.029), (-0.043, -0.032, 0.026)):               # boules de rotin
        eclaircir(k.sphere(r, (x, y, 0.0545 + 0.05 * math.hypot(x, y)), "lib_rattan", sub=3, rot=(20, 35, 900 * x)), 1.6)


# --------------------------------------------------------------------------- au sol

LAINES = [("ecru", "Écru", "#e9dfcb"), ("terracotta", "Terracotta", "#bb6e50"), ("sauge", "Vert sauge", "#94a287"), ("gris", "Gris chiné", "#97979a")]


def plaid_roule(k, at, r, h, rot, color=None, mat="tint_wool"):
    """Plaid roulé debout : la spirale se lit sur le dessus."""
    n, tours = 46, 3.0
    ligne = [((0.011 + (r - 0.011) * (i / n) ** 0.88), math.tau * tours * i / n) for i in range(n + 1)]
    rangs = [[(q * math.cos(a) * f, q * math.sin(a) * f, z + (0.005 * math.sin(1.3 * a) if z else 0)) for q, a in ligne] for z, f in ((0, 0.98), (h * 0.55, 1.0), (h, 1.02))]
    eclaircir(k.sheet(rangs, mat, at, thick=0.0145, rot=rot, color=color, soft=True), 1.5)


@piece("panier_plaids", "Panier de plaids", "decor", "decor", styles=["scandinave", "classique"], variants=LAINES,
       tags=["panier", "plaids", "couvertures", "osier", "laine", "cocooning", "salon", "chambre", "canapé"])
def panier_plaids(k):
    h = 0.33
    dehors = galbe([(0.152, 0), (0.166, 0.006), (0.19, 0.09), (0.199, 0.19), (0.2, h)], 0.05)
    k.lathe([(0, 0.002), *dehors, (0.189, h), (0.187, 0.2), (0.16, 0.03), (0, 0.022)], (0, 0, 0), "lib_rattan", seg=44)
    for r, z, e in ((0.197, h, 0.0105), (0.2, h - 0.021, 0.0065), (0.166, 0.009, 0.008)):
        couronne(k, r, z, e, "lib_rattan", 36)
    for s in (-1, 1):
        k.tube([(s * 0.203, -0.062, h - 0.05), (s * 0.211, -0.056, h + 0.02), (s * 0.217, 0, h + 0.062), (s * 0.211, 0.056, h + 0.02), (s * 0.203, 0.062, h - 0.05)], 0.0088, "lib_rattan", seg=7, smooth=0.022)
    plaid_roule(k, (-0.082, 0.05, 0.03), 0.076, 0.47, (-4, -7, 20))
    plaid_roule(k, (0.086, 0.058, 0.03), 0.071, 0.435, (-5, 6, 130), "#d9d4cc")
    plaid_roule(k, (0.018, 0.115, 0.03), 0.052, 0.5, (3, 1, 220), "#a99474", "lib_fiber")
    # plaid jeté sur le bord, franges dehors
    chemin = [(0.09, 0.285), (0.15, 0.335), (0.186, 0.361), (0.209, 0.358), (0.2215, 0.335), (0.2235, 0.28), (0.225, 0.21), (0.2265, 0.135)]
    m, rangs, bouts = 22, [], []
    for j, (r, z) in enumerate(chemin):
        rang = []
        for i in range(m + 1):
            a = math.radians(-137 + 86 * i / m)
            pli = 0.0065 * math.sin(0.95 * i + 0.4) * min(1.0, j / 4)
            rang.append(((r + pli) * math.cos(a), (r + pli) * math.sin(a), z + 0.004 * math.sin(0.6 * i) * (j > 4) + 0.012 * (i / m) * (j > 5)))
        rangs.append(rang)
    eclaircir(k.sheet(rangs, "lib_fiber", thick=0.006, color="#e2d0b0", soft=True), 1.12)
    for i in range(2 * m + 1):
        x, y, z = (Vector(rangs[-1][i // 2]) + Vector(rangs[-1][(i + 1) // 2])) / 2
        bouts.append([(x, y, z + 0.004), (x * 1.005, y * 1.005, z - 0.02), (x * 1.008 + k.rng.uniform(-0.004, 0.004), y * 1.008, z - k.rng.uniform(0.04, 0.05))])
    eclaircir(k.strands(bouts, (0.0026, 0.0017), "lib_fiber", 3, color="#e2d0b0"), 1.3)


@piece("corbeille_papier", "Corbeille à papier en fil", "decor", "decor", styles=["industriel", "scandinave"],
       variants=[("noir", "Noir", "#28292b"), ("laiton", "Laiton", "#b5924f"), ("blanc", "Blanc", "#ecebe6"), ("terracotta", "Terracotta", "#b4654a")],
       tags=["corbeille", "papier", "poubelle", "métal", "fil", "bureau", "chambre"])
def corbeille_papier(k):
    h, r0, r1, n = 0.31, 0.104, 0.142, 22

    def au(t, a):
        r = r0 + (r1 - r0) * t ** 0.9
        return (r * math.cos(a), r * math.sin(a), 0.006 + (h - 0.006) * t)
    fils = [[au(t, math.tau * i / n + s * 0.62 * t) for t in (j / 5 for j in range(6))] for i in range(n) for s in (-1, 1)]
    k.strands(fils, 0.0016, "tint_metal_black", 4)
    for t, e in ((0.0, 0.003), (0.5, 0.0018), (1.0, 0.0042)):
        couronne(k, au(t, 0)[0], au(t, 0)[2], e, "tint_metal_black", 40)
    k.lathe([(0, 0.004), (r0, 0.004), (r0, 0.0065), (0, 0.0065)], (0, 0, 0), "tint_metal_black", seg=36)
    for x, y, z, r in ((-0.045, 0.02, 0.007, 0.049), (0.05, 0.03, 0.007, 0.045), (0.01, -0.052, 0.007, 0.046), (0.012, 0.022, 0.078, 0.048), (-0.045, -0.035, 0.076, 0.041), (0.06, -0.022, 0.08, 0.039)):
        bm, graine = bmesh.new(), Vector([k.rng.uniform(-40, 40) for _ in range(3)])
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r)
        for v in bm.verts:                                    # feuille froissée en boule : plis en creux, arêtes vives
            u = v.co.normalized()
            v.co = v.co * (1.08 - 0.62 * abs(noise.noise(u * 1.9 + graine)) - 0.4 * abs(noise.noise(u * 4.3 + graine)))
        o = eclaircir(k.add(bm, "lib_paper", (x, y, z + 0.86 * r)), 1.25)
        o.data.set_sharp_from_angle(angle=math.radians(20))
