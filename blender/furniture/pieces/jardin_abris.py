"""Clôtures et abris de jardin : panneau, barrière, claustra, portillon, treillis, coffre, abri à bûches, cabanon, serre, composteur, tonneau.

Pin traité (tint_oak) ou bois peint (tint_wood_painted) : le coloris va à toute la menuiserie, les ferrures restent noires ou galvanisées.
Les deux clôtures finissent par un demi-poteau coupé net à 1,00 m du milieu : posées tous les 2,00 m, elles se raccordent, fil du bois compris.
"""
import math

import bmesh
from mathutils import Vector

from kit import at_z, bm_lathe, bm_loft, bm_prism, linear, piece, rounded_rect, smooth_path, uv_box
from pieces.exterieur import nuance
from pieces.jardin_jeux import mur
from pieces.plantations import bac, le_long, rond, terre
from pieces.plantes import OR
from pieces.salon import semis
from pieces.vegetation import AMANDE, DELTA, HAUT, LOSANGE, TRILOBEE, Houppe, hasard
from pieces.vegetation import nuance as verdure

PINS = [("miel", "Pin miel", "#cf9f63"), ("brun", "Brun", "#7b5638"), ("gris", "Gris argenté", "#a8a296"), ("noir", "Noir", "#35322f")]
PEINTS = [("blanc", "Blanc", "#f0ede4"), ("sauge", "Vert sauge", "#93a58a"), ("bleu", "Bleu gris", "#6f8ea3"), ("noir", "Noir", "#35383a")]
MELES = [PINS[0], ("sauge", "Vert sauge", "#93a58a"), PINS[2], PINS[3]]
FER, ZINC = "lib_metal_black", "lib_zinc"
Y, AVANT = (0, 1, 0), Vector((0, -1, 0))


# --------------------------------------------------------------------------- planches, poteaux, ferrures

def lame(k, a, b, large, ep, mat, up=Y, color=None, bas=None, coin=0.0025, coupes=()):
    """Planche de a à b aux chants adoucis (28 triangles) : `large` en travers, `ep` d'épaisseur vers `up`. bas = clarté du bout a, près du sol.
    coupes = points intermédiaires (0 à 1) : l'ombre cuite d'un poteau reste près du poteau au lieu de s'étaler sur toute la planche."""
    a, b, ton = Vector(a), Vector(b), color or nuance(k)
    o = k.sweep([a, *(a.lerp(b, t) for t in coupes), b], (large, ep), mat, up=up, corner=coin, tip=0, n=1, color=ton)
    if bas:
        z0, z1, c = a[2], b[2], linear(ton)
        k.paint(o, lambda x, y, z: [v * (bas + (1 - bas) * (z - z0) / (z1 - z0)) for v in c])
    return o


def inegales(k, x0, x1, n, jeu, force=0.13):
    """Milieu et largeur de n lames inégales entre x0 et x1, `jeu` entre elles et aux deux bouts."""
    poids = [k.rng.uniform(1 - force, 1 + force) for _ in range(n)]
    u, q = x0 + jeu, (x1 - x0 - (n + 1) * jeu) / sum(poids)
    for p in poids:
        yield u + p * q / 2, p * q
        u += p * q + jeu


def coiffe(c, bord=0.012, pointe=0.028):
    """Chapeau de poteau en pointe de diamant, de côté c."""
    r = rounded_rect(c, c, 0.003, 1)
    return bm_loft([at_z(r, 0), at_z(r, bord), [(0, 0, bord + pointe)]])


def demi(k, bm, s, z, mat, color=None):
    """Moitié d'une forme centrée, au bout d'un panneau (s = -1 à gauche, 1 à droite) : coupée net à x = s, elle se complète avec celle du
    panneau voisin. Le dessin du bois est calé sur la coupe, il passe d'une moitié à l'autre."""
    coupe = bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], dist=1e-5, plane_co=(0, 0, 0), plane_no=(s, 0, 0), clear_outer=True)
    bmesh.ops.holes_fill(bm, edges=[e for e in coupe["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_box(bm, (0.37, 0.11), 2)
    return k.add(bm, mat, (s, 0, z), color=color, keep_uv=True)


def penture(k, x, y, z, long, s=1, haut=0.034):
    """Penture de fer sur une face avant (y) : gond en x, queue de `long` vers s, bout rond, trois clous."""
    a, b = haut / 2, 0.3 * haut
    bout = [(long + 0.0165 * math.cos(t), 0.0165 * math.sin(t)) for t in (math.radians(-140 + 35 * i) for i in range(9))]
    contour = [(0, -a), (0.16 * long, -a), (long - 0.017, -b), *bout, (long - 0.017, b), (0.16 * long, a), (0, a)]
    k.add(bm_prism([(x + s * u, z + v) for u, v in contour], 0.004, 0.001, 1), FER, (0, y, 0), (90, 0, 0))
    k.cyl(0.0085, 0.0085, haut + 0.016, (x, y - 0.003, z - haut / 2 - 0.008), FER, seg=8)
    semis(k, [(Vector((x + s * u, y - 0.004, z)), AVANT) for u in (0.12 * long, 0.55 * long, long)], 0.0062, 0.003, FER, 7)


def loquet(k, x, y, z, s=1, clenche=True):
    """Loquet de portillon sur une face avant : platine, poignée cintrée, poucier, clenche reçue par un mentonnet au-delà du battant (côté s).
    clenche = False : la poignée seule."""
    k.add(bm_prism(rounded_rect(0.04, 0.175, 0.012, 3), 0.003, 0.0008, 1), FER, (x, y, z), (90, 0, 0))
    k.tube([(x, y, z + 0.05), (x, y - 0.024, z + 0.046), (x, y - 0.037, z + 0.02), (x, y - 0.037, z - 0.03), (x, y - 0.024, z - 0.056), (x, y, z - 0.06)], 0.0052, FER, seg=7, smooth=0.018)
    k.plate(0.024, 0.03, 0.004, (x, y - 0.017, z + 0.066), FER, corner=0.009, r=0.001, n=2, rot=(-14, 0, 0))
    if clenche:
        lame(k, (x - s * 0.03, y - 0.0075, z + 0.074), (x + s * 0.115, y - 0.0075, z + 0.074), 0.017, 0.006, FER, coin=0.0015)
    for u in (-0.012, 0.035, 0.1) if clenche else ():         # guide, piton et mentonnet
        k.box((0.012, 0.015, 0.03), (x + s * u, y - 0.0075, z + 0.059), FER, r=0.0015, seg=1)
    semis(k, [(Vector((x, y - 0.003, z - 0.076)), AVANT)], 0.005, 0.0025, FER, 7)


# --------------------------------------------------------------------------- clôtures

@piece("cloture_bois_200", "Panneau de clôture en bois", "outdoor", "outdoor_decor", variants=PINS, styles=["jardin", "classique", "contemporain", "bord-de-mer"],
       tags=["jardin", "clôture", "palissade", "panneau", "brise-vue", "bois", "poteau", "voisins", "haut"])
def cloture_bois_200(k):
    m, c, rng, k.net = "tint_oak", 0.09, k.rng, True
    l, ton, lisses, clous, noeuds = 2 - c, "#ece6dc", (0.36, 0.95, 1.54), [], []
    for s in (-1, 1):
        demi(k, bm_prism(rounded_rect(c, c, 0.005, 1), 1.76, 0), s, 0, m, ton)
        demi(k, coiffe(c + 0.012), s, 1.76, FER)
    for z in lisses:
        lame(k, (-l / 2, 0.0185, z), (l / 2, 0.0185, z), 0.07, 0.035, m)
    lame(k, (-l / 2, -0.01, 0.105), (l / 2, -0.01, 0.105), 0.145, 0.028, m, color=nuance(k, "#d9cfc0"))                  # planche de soubassement
    for x, large in inegales(k, -l / 2, l / 2, 19, 0.0035):
        y, a, b = -0.0105 + rng.uniform(-0.001, 0.001), rng.uniform(-0.001, 0.001), rng.uniform(-0.001, 0.001)
        lame(k, (x + a, y, 0.182), (x + b, y, 1.7), large, 0.02, m, bas=0.84)
        clous += [(Vector((x + q * large + rng.uniform(-0.003, 0.003), y - 0.01, z + rng.uniform(-0.007, 0.007))), AVANT) for z in lisses for q in (-0.27, 0.27)]
        if rng.random() < 0.75:
            noeuds.append((Vector((x + rng.uniform(-0.24, 0.24) * large, y - 0.0098, rng.uniform(0.25, 1.6))), AVANT))
    lame(k, (-l / 2, -0.0285, 1.674), (l / 2, -0.0285, 1.674), 0.044, 0.016, m)                                          # couvre-joint sous le chapeau
    chapeau = [(-0.043, 0), (0.043, 0), (0.045, 0.002), (0.045, 0.012), (0.041, 0.0155), (0.004, 0.0275), (-0.004, 0.0275), (-0.041, 0.0155), (-0.045, 0.012), (-0.045, 0.002)]
    k.extrude(chapeau, l, (0, 0, 1.7), m, color=ton)
    semis(k, clous, 0.0046, 0.002, ZINC, 5)
    for r, h, ton in ((0.0145, 0.0006, "#c9a47c"), (0.0075, 0.0012, "#946f4e")):
        semis(k, noeuds, r, h, m, 8, color=ton)


@piece("cloture_basse_200", "Barrière à piquets", "outdoor", "outdoor_decor", variants=PEINTS, styles=["jardin", "classique", "bord-de-mer", "scandinave"],
       tags=["jardin", "clôture", "barrière", "piquets", "palissade", "bois", "peint", "basse", "potager", "devanture"])
def cloture_basse_200(k):
    m, c, n, large, vis = "tint_wood_painted", 0.07, 16, 0.072, []
    l, jeu, k.net = 2 - c, (2 - c - n * large) / (n + 1), True
    boule = [(0, 0), (0.026, 0), (0.026, 0.006), (0.019, 0.013), (0.021, 0.019), (0.034, 0.033), (0.038, 0.05), (0.034, 0.067), (0.02, 0.081), (0, 0.086)]
    for s in (-1, 1):
        demi(k, bm_prism(rounded_rect(c, c, 0.004, 1), 0.798, 0), s, 0, m)
        demi(k, bm_prism(rounded_rect(c + 0.018, c + 0.018, 0.003, 1), 0.016, 0.004, 1), s, 0.798, m)
        demi(k, bm_lathe(boule, 16), s, 0.814, m)
    for z in (0.23, 0.57):
        lame(k, (-l / 2, 0.0145, z), (l / 2, 0.0145, z), 0.058, 0.028, m, color=nuance(k, force=0.05))
    for i in range(n):
        x = -l / 2 + jeu + large / 2 + (large + jeu) * i
        h, a = 0.7 + 0.09 * (x / (l / 2)) ** 2, large / 2         # le haut des piquets descend entre deux poteaux
        tete = [(-a, 0.055), (a, 0.055), (a, h - 0.05), (0.6 * a, h - 0.019), (0, h), (-0.6 * a, h - 0.019), (-a, h - 0.05)]
        k.add(bm_prism(tete, 0.02, 0.003, 1), m, (x, 0, 0), (90, 0, 0), nuance(k, force=0.05))
        vis += [(Vector((x + q, -0.02, z + 1.2 * q)), AVANT) for z in (0.23, 0.57) for q in (-0.013, 0.013)]
    semis(k, vis, 0.0042, 0.0012, ZINC, 6)


@piece("claustra_100", "Claustra et son bac planté", "outdoor", "outdoor_decor", variants=PINS, styles=["contemporain", "japandi", "jardin"],
       tags=["jardin", "terrasse", "claustra", "brise-vue", "panneau", "lames", "bois", "jardinière", "bac", "graminées", "séparation"])
def claustra_100(k):
    m, vis, rng, k.net = "tint_oak", [], k.rng, True
    bord, y = bac(k, 1.0, 0.36, 0.4, 3), 0.149                # y = dos des poteaux, plantés dans les coins du bac
    for s in (-1, 1):
        lame(k, (s * 0.435, y - 0.03, 0.3), (s * 0.435, y - 0.03, 1.777), 0.06, 0.06, m, coin=0.004)
    z = bord + 0.03
    pas = (1.777 - z - 0.004 - 0.07 - 7 * 0.122) / 21         # vide entre deux lames : une large, deux fines, sept fois
    for i in range(22):
        large, ep = (0.026, 0.028) if i % 3 else (0.07, 0.02)
        lame(k, (-0.5, y + ep / 2, z + large / 2), (0.5, y + ep / 2, z + large / 2), large, ep, m, coupes=(0.14, 0.86))
        vis += [(Vector((s * 0.435, y + ep, z + large / 2 + q)), -AVANT) for s in (-1, 1) for q in ((0,) if i % 3 else (-0.018, 0.018))]
        z += large + pas
    lame(k, (-0.5, y - 0.025, 1.789), (0.5, y - 0.025, 1.789), 0.022, 0.11, m)
    semis(k, vis, 0.0045, 0.0015, ZINC, 6)

    z = bord - 0.05                                           # plantation : deux graminées, un tapis de feuillage, des gauras blancs
    terre(k, 0.946, 0.306, z)
    x, h, f, tiges = Houppe(k), Houppe(k, (0, 0, z)), Houppe(k), []
    for px, long in ((-0.27, 0.56), (0.28, 0.62)):
        x.gerbe((px, -0.01, z), 84, long, 0.0085, verdure(k, 0.2, 0.08, couleur="#9fb96a"), base=0.045, couche=30, segs=3, chute=0.4, bout=linear("#d9cf98"))
    for v in x.bm.verts:                                      # aucun brin ne traverse les lames
        v.co.y = max(-0.25, min(0.14, v.co.y))
    for px, py, r in ((-0.4, -0.05, 0.08), (-0.14, -0.06, 0.1), (0.02, 0.0, 0.12), (0.13, -0.07, 0.085), (0.4, -0.05, 0.08)):
        h.touffe((px, py, z + 0.045), (r, 0.085, 0.085))
    h.coeur(0.84, 0.55, 1, couleur="#7f9f62")
    h.feuiller(250, 0.062, 0.036, verdure(k, 0.15, couleur="#86a865"), rentre=0.2, bas=-0.2, ouvre=(10, 65), pend=0.25, vent=0.6, eclat=0.25)
    for i in range(20):
        a, t = OR * i, math.sqrt((i + 0.5) / 20)
        pied = Vector((0.01 + 0.09 * t * math.cos(a), -0.02 + 0.05 * t * math.sin(a), z + 0.04))
        bout = pied + Vector((0.13 * t * math.cos(a), 0.05 * t * math.sin(a) - 0.03, rng.uniform(0.24, 0.42)))
        tiges.append([pied, pied.lerp(bout, 0.5) + Vector((0.01 * math.cos(3 * i), 0, 0.02)), bout])
        for q in (1.0, 0.8, 0.64)[:1 + i % 3]:
            face = (Vector((rng.uniform(-0.5, 0.5), -1, rng.uniform(0.1, 0.8)))).normalized()
            f.corolle(pied.lerp(bout, q) + Vector((0, -0.006, 0.01)), face, rng.uniform(0.014, 0.018), 4, linear("#fbf1ee" if i % 4 else "#eec3cc"), 0.6, 0.15)
    contenir(0.498, h, x, f)
    h.poser("lib_leaves", 0.001)
    x.poser("lib_foliage", 0.001)
    f.poser("lib_petal", 0.001)
    k.strands(tiges, 0.0012, "lib_foliage", 3, color="#9aa565")


@piece("portillon_100", "Portillon de jardin", "outdoor", "outdoor_decor", variants=MELES, styles=["jardin", "classique", "bord-de-mer"],
       tags=["jardin", "portillon", "portail", "porte", "clôture", "entrée", "bois", "loquet", "ferrures"])
def portillon_100(k):
    m, y, r, l, k.net = "tint_oak", -0.045, 0.66, 0.393, True
    for s in (-1, 1):
        lame(k, (s * 0.447, 0, 0), (s * 0.447, 0, 1.16), 0.09, 0.09, m, bas=0.82, coin=0.005)
        k.add(coiffe(0.106), m, (s * 0.447, 0, 1.16), color=nuance(k))

    def arc(x):                                               # dessus du battant : 13 cm de flèche
        return 0.94 + math.sqrt(r * r - x * x) - (r - 0.13)
    mur(k, -l, l, arc, [], y, m, ep=0.022, pas=0.1, bas=0.055)
    k.sweep([(l * t / 6, y + 0.011, arc(l * t / 6) + 0.009) for t in range(-6, 7)], (0.05, 0.02), m, corner=0.004, tip=0, n=1, color=nuance(k))      # lisse cintrée
    for z in (0.2, 0.79):                                     # au dos : deux traverses et l'écharpe
        lame(k, (-0.377, y + 0.0355, z), (0.377, y + 0.0355, z), 0.1, 0.025, m)
    lame(k, (-0.327, y + 0.0345, 0.235), (0.327, y + 0.0345, 0.755), 0.085, 0.024, m)
    for z in (0.2, 0.79):
        penture(k, -0.399, y, z, 0.55)
    loquet(k, 0.324, y, 0.79)


def contenir(demi_largeur, *houppes):
    """Ramène les feuilles dans la largeur du panneau : deux panneaux se posent côte à côte sans se mêler."""
    for h in houppes:
        for v in h.bm.verts:
            v.co.x = max(-demi_largeur, min(demi_largeur, v.co.x))


# --------------------------------------------------------------------------- treillis

def losanges(k, x0, x1, z0, z1, pas, mat, large=0.03, ep=0.008):
    """Treillis à losanges : lattes à 45 degrés sur deux couches, bouts cachés dans le cadre. pas = écart le long de X."""
    h, bout = z1 - z0, 0.5 * large
    for s in (1, -1):
        c = -h + 0.35 * pas
        while c < x1 - x0:
            a, b = max(0, -c), min(h, x1 - x0 - c)
            if b - a > 0.05:
                u, v = a - bout, b + bout
                lame(k, *((x0 + c + t if s > 0 else x1 - c - t, -s * ep * 0.52, z0 + t) for t in (u, v)), large, ep, mat, coin=0.0015)
            c += pas


@piece("treillis_100", "Treillis et son jasmin", "outdoor", "outdoor_decor", variants=[PINS[0], PINS[2], ("blanc", "Blanc", "#f0ede4"), PINS[3]], styles=["jardin", "classique", "mediterraneen"],
       tags=["jardin", "terrasse", "treillis", "losanges", "jasmin", "grimpant", "fleurs", "brise-vue", "parfum", "bois"])
def treillis_100(k):
    m, rng, k.net = "tint_oak", k.rng, True
    for s in (-1, 1):
        lame(k, (s * 0.473, 0, 0.03), (s * 0.473, 0, 1.77), 0.045, 0.045, m, bas=0.85, coin=0.003)
        k.add(coiffe(0.054, 0.008, 0.02), m, (s * 0.473, 0, 1.77), color=nuance(k))
        for q in (-1, 1):                                     # ancrage galvanisé
            k.box((0.045, 0.003, 0.13), (s * 0.473, q * 0.0242, 0), ZINC, r=0.001, seg=1)
    for z in (0.19, 1.7):
        lame(k, (-0.45, 0, z), (0.45, 0, z), 0.045, 0.036, m)
    losanges(k, -0.4505, 0.4505, 0.2125, 1.6775, 0.165, m)

    lianes = [smooth_path([Vector(p) for p in ligne], 0.08) for ligne in (
        ((0.02, -0.05, 0), (-0.05, -0.03, 0.3), (-0.24, 0.0, 0.62), (-0.3, -0.02, 1.0), (-0.16, 0.0, 1.38), (-0.2, -0.02, 1.76)),
        ((0.035, -0.045, 0), (0.03, -0.02, 0.35), (-0.1, 0.01, 0.75), (0.02, -0.02, 1.12), (0.05, 0.01, 1.5), (-0.03, -0.02, 1.8)),
        ((0.05, -0.05, 0), (0.12, -0.02, 0.32), (0.26, 0.0, 0.66), (0.2, -0.02, 1.02), (0.31, 0.0, 1.36), (0.24, -0.02, 1.74)),
        ((0.03, -0.055, 0), (-0.13, -0.02, 0.26), (-0.34, 0.0, 0.45), (-0.39, -0.02, 0.74), (-0.4, 0, 1.1)),
        ((0.045, -0.055, 0), (0.18, -0.02, 0.28), (0.36, 0.0, 0.5), (0.4, -0.02, 0.86), (0.37, 0, 1.12)))]
    for ligne in lianes:
        pts = [*ligne[::3], ligne[-1]]
        rond(k.tube(pts, [0.0085 - 0.006 * i / (len(pts) - 1) for i in range(len(pts))], "lib_foliage", seg=5, color="#857a4e"))
    h, f, vert = Houppe(k), Houppe(k), verdure(k, 0.17, couleur="#86b05c")

    def autour(q, cote, ecart=0.056, loin=0.0):
        """Point au hasard près d'une liane, devant (cote = -1) ou derrière (1) le treillis ; sa lumière ; sa clarté, plus faible contre le bois."""
        ligne = rng.choice(lianes)
        p, o = le_long(ligne, q)[0], Vector((rng.gauss(0, ecart), rng.gauss(0, ecart)))
        saillie = loin + min(0.075, abs(rng.gauss(0, 0.03)))
        p = Vector((max(-0.47, min(0.47, p.x + o.x)), cote * (0.014 + saillie), max(0.05, min(1.83, p.z + o.y))))
        return p, Vector((4 * o.x, 0.55 * cote, 0.35 + 3 * o.y)).normalized(), min(1, 0.52 + 9 * saillie)
    for n, forme, ouvre, ton in ((1240, LOSANGE, (0, 50), 1.0), (900, DELTA, (0, 35), 0.7)):
        for i in range(n):
            p, n0, clair = autour(0.08 + 0.92 * rng.random() ** 0.85, 1 if i % 5 < 2 else -1)
            h.ecaille(p, n0, 0.066, 0.037, tuple(clair * ton * c for c in vert(n0)), forme, ouvre=ouvre, pend=0.7, vent=0.8, eclat=0.3)
    for i in range(26):                                       # étoiles blanches par bouquets, deux tiers devant, avec un bouton rose
        p, n0, _ = autour(0.3 + 0.7 * (i + 0.5) / 26, 1 if i % 3 == 2 else -1, 0.07, 0.05)
        for j in range(4):
            face, q = (n0 * 0.5 + Vector((0, math.copysign(1, p.y), 0.15)) + hasard(rng) * 0.35).normalized(), rng.uniform(0.92, 1)
            c = p + Vector((0.026 * math.cos(1.9 * j + i), 0.006 * math.copysign(j % 3, p.y), 0.024 * math.sin(1.9 * j + i)))
            if j:
                f.corolle(c, face, rng.uniform(0.023, 0.028), 5, (q, 0.99 * q, 0.95 * q), 0.66, 0.1)
            else:
                f.corolle(c, (face + HAUT * 0.5).normalized(), 0.02, 3, linear("#e6b3bd"), 0.3, 2.4, DELTA)
    contenir(0.499, h, f)
    h.poser("lib_leaves", 0.001)
    f.poser("lib_petal", 0.001)


# --------------------------------------------------------------------------- facettes : bûches, bardage, bardeaux

class Facettes:
    """Facettes réunies en une seule pièce, chacune de sa teinte. Un même point n'a qu'un sommet : les arrondis restent lisses."""

    def __init__(self, k):
        self.k, self.bm, self.vus, self.tons = k, bmesh.new(), {}, []
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    def face(self, points, uvs, ton, lot=0):
        """Points dans le sens trigo vus de dehors. ton = une couleur linéaire, ou une par point ; lot = à changer pour ne pas partager les sommets."""
        coins = []
        for p in points:
            cle = (lot, *(round(c, 5) for c in p))
            if cle not in self.vus:
                self.vus[cle] = self.bm.verts.new(p)
            coins.append(self.vus[cle])
        for loop, co in zip(self.bm.faces.new(coins).loops, uvs):
            loop[self.uv].uv = co
        self.tons += ton if isinstance(ton[0], (tuple, list)) else [ton] * len(points)

    def poser(self, mat):
        o = self.k.add(self.bm, mat, keep_uv=True)
        o.data.attributes["tone"].data.foreach_set("color", [c for t in self.tons for c in (*t, 1)])
        return o


def empiler(rng, x0, x1, z0, haut, rmin, rmax):
    """Cercles lâchés un par un entre deux parois : chacun roule jusqu'au creux le plus bas. Rend [(x, z, rayon), …], rien au-dessus de `haut`."""
    tas, niveau = [], z0
    while True:
        r = rng.uniform(rmin, rmax)
        pres, essais = [c for c in tas if c[1] > niveau - 4 * rmax], [(x0 + r, z0 + r), (x1 - r, z0 + r)]
        for x, z, q in pres:
            e = r + q
            essais += [(x + s * math.sqrt(e * e - (z0 + r - z) ** 2), z0 + r) for s in (-1, 1) if abs(z0 + r - z) < e]
            essais += [(b, z + math.sqrt(e * e - (b - x) ** 2)) for b in (x0 + r, x1 - r) if abs(b - x) < e]
        for i, (ax, az, aq) in enumerate(pres):               # posé sur deux bûches
            for bx, bz, bq in pres[:i]:
                dx, dz, a, b = bx - ax, bz - az, aq + r, bq + r
                e = math.hypot(dx, dz)
                if e < a + b:
                    t = (a * a - b * b + e * e) / (2 * e)
                    h = math.sqrt(max(0, a * a - t * t)) * (1 if dx > 0 else -1)
                    essais.append((ax + (t * dx - h * dz) / e, az + (t * dz + h * dx) / e))
        libres = [(z, x) for x, z in essais if x0 + r - 1e-6 <= x <= x1 - r + 1e-6 and z >= z0 + r - 1e-6
                  and all((x - a) ** 2 + (z - b) ** 2 > (r + q) ** 2 - 1e-6 for a, b, q in tas)]
        z, x = min(libres)
        if z + r > haut:
            return tas
        tas.append((x, z, r))
        niveau = z


def rogner(poly, n, d):
    """Coupe un polygone convexe : garde le côté où p·n <= d."""
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        a, b = p.dot(n) - d, q.dot(n) - d
        if a <= 0:
            out.append(p)
        if a * b < 0:
            out.append(p.lerp(q, a / (a - b)))
    return out


def quartier(rng, poly):
    """Bûche fendue taillée dans la place libre `poly` : cœur sur le bord, deux faces de fente, écorce arrondie en face. Rend cœur, points de l'écorce."""
    i = rng.randrange(len(poly))
    p, suite, avant = poly[i], poly[(i + 1) % len(poly)], poly[i - 1]
    if rng.random() < 0.45 or (suite - p).length < 0.03:      # quart de bûche : cœur sur un angle
        coeur, a, b = p, suite - p, avant - p
    else:                                                     # demi-bûche : cœur au milieu d'un côté
        coeur = p.lerp(suite, rng.uniform(0.35, 0.65))
        a, b = suite - coeur, p - coeur
    a0 = math.atan2(a.y, a.x)
    angle = (math.atan2(b.y, b.x) - a0) % math.tau
    n, rayons = 4 if angle < 2 else 6, []
    for j in range(n + 1):
        e, loin = Vector((math.cos(a0 + angle * j / n), math.sin(a0 + angle * j / n))), 9.0
        for u, v in zip(poly, poly[1:] + poly[:1]):
            nrm = Vector((v.y - u.y, u.x - v.x)).normalized()
            if (u - coeur).dot(nrm) > 1e-5 and e.dot(nrm) > 1e-4:
                loin = min(loin, (u - coeur).dot(nrm) / e.dot(nrm))
        rayons.append((e, loin if loin < 9 else (a if j == 0 else b).length))
    limite = 0.9 * max(t for _, t in rayons)
    return coeur, [coeur + e * min(t, limite) for e, t in rayons]


def tas_de_bois(k, x0, x1, z0, haut, y0, y1, rmin=0.052, rmax=0.08):
    """Bois de chauffage rangé entre deux parois, bouts vers l'avant : bûches fendues qui s'épousent et quelques rondins. Une trentaine de triangles chacune."""
    rng, ecorce, bois, cercles = k.rng, Facettes(k), Facettes(k), empiler(k.rng, x0, x1, z0, haut, rmin, rmax)
    for lot, (x, z, r) in enumerate(cercles):
        c, av, ar = Vector((x, z)), y0 + rng.uniform(0, 0.028), y1 - rng.uniform(0, 0.02)
        clair, brun = linear(nuance(k, rng.choice(("#e2c79c", "#d6b685", "#e6d4b2", "#cda678", "#c8ad86")), 0.08)), linear(nuance(k, rng.choice(("#d8cdbf", "#b3a595", "#ffffff")), 0.1))
        rond_ = rng.random() < 0.24
        if rond_:
            coeur, t0 = c, rng.uniform(0, math.tau)
            tour = [c + Vector((math.cos(t), math.sin(t))) * r * (0.97 + 0.05 * math.sin(3 * t + t0)) for t in (math.tau * i / 9 for i in range(9))]
            tour.append(tour[0])
        else:
            poly = [Vector((x + 1.32 * r * math.cos(math.tau * i / 12), z + 1.32 * r * math.sin(math.tau * i / 12))) for i in range(12)]
            for n, d in ((Vector((-1, 0)), -x0), (Vector((1, 0)), x1), (Vector((0, -1)), -z0)):
                poly = rogner(poly, n, d)
            for a, b, q in cercles:                           # la place de chacun, à 1,5 mm du voisin
                e = Vector((a, b)) - c
                if 1e-6 < e.length < 2.8 * rmax:
                    n = e.normalized()
                    poly = rogner(poly, n, c.dot(n) + (e.length + (r * r - q * q) / e.length) / 2 - 0.0015)
            coeur, tour = quartier(rng, [p for p, q in zip(poly, poly[1:] + poly[:1]) if (p - q).length > 0.004])
        dedans = [p + (coeur - p).normalized() * 0.0055 for p in tour]
        sombre, uv = [0.62 * v for v in clair], [(0, 0)] * 4

        def pt(p, y):
            return p.x, y, p.y
        for i, (p, q) in enumerate(zip(tour, tour[1:])):
            u = 0.07 * i + 0.37 * lot
            ecorce.face([pt(p, av), pt(p, ar), pt(q, ar), pt(q, av)], [(0, u), (0.45, u), (0.45, u + 0.05), (0, u + 0.05)], brun, lot)
            ecorce.face([pt(dedans[i], av), pt(p, av), pt(q, av), pt(dedans[i + 1], av)], uv, [0.55 * v for v in brun], lot)
            bois.face([pt(coeur, av), pt(dedans[i], av), pt(dedans[i + 1], av)], uv[:3], [sombre, clair, clair], lot)
        bois.face([pt(p, ar) for p in (tour[:-1] if rond_ else [coeur, *tour])[::-1]], [(0, 0)] * 9, clair, lot)
        for p, q in () if rond_ else ((coeur, tour[0]), (tour[-1], coeur)):       # faces de fente
            bois.face([pt(p, av), pt(p, ar), pt(q, ar), pt(q, av)], uv, [0.9 * v for v in clair], lot + 0.5)
        if rng.random() < 0.5:                                # gerce qui part du cœur
            p = rng.choice(dedans[1:-1])
            t = (p - coeur).normalized() * 0.002
            bois.face([pt(coeur + Vector((-t.y, t.x)), av - 0.0006), pt(coeur + Vector((t.y, -t.x)), av - 0.0006), pt(coeur.lerp(p, 0.85), av - 0.0006)], uv[:3], [0.3 * v for v in clair], lot)
    ecorce.poser("lib_bark")
    bois.poser("lib_paper")


# --------------------------------------------------------------------------- petits rangements du jardin

@piece("abri_buches", "Abri à bûches", "outdoor", "outdoor_decor", variants=PINS, styles=["jardin", "scandinave", "contemporain", "classique"],
       tags=["jardin", "terrasse", "abri", "bûches", "bûcher", "bois de chauffage", "appentis", "rangement", "cheminée", "poêle"])
def abri_buches(k):
    m, w, d, av, ar, k.net = "tint_oak", 0.66, 0.25, 1.4, 1.58, True        # demi-écarts des poteaux ; hauteurs devant et derrière
    pente = math.atan2(ar - av, 2 * d)
    monte, dehors = Vector((0, math.cos(pente), math.sin(pente))), Vector((0, -math.sin(pente), math.cos(pente)))
    egout = Vector((0, -d, av)) - monte * 0.13                # bas des chevrons
    for s in (-1, 1):
        x = s * (w - 0.035)
        for y, h in ((-d, av), (d, ar)):
            lame(k, (x, y, 0), (x, y, h), 0.07, 0.07, m, bas=0.8, coin=0.004)
        a = egout + Vector((x, 0, 0)) + dehors * 0.035
        lame(k, a, a + monte * 0.74, 0.045, 0.07, m, up=dehors)
        lame(k, (x, -d + 0.036, 0.055), (x, d - 0.036, 0.055), 0.045, 0.055, m, up=(0, 0, 1), color="#b9a88f")                # traverse sous le plancher
        for i in range(10):                                   # joues ajourées
            z = 0.165 + 0.128 * i
            lame(k, (s * (w - 0.079), -d - 0.03, z), (s * (w - 0.079), d + 0.03, z), 0.095, 0.018, m, up=(1, 0, 0), coupes=(0.2, 0.8))
    for i in range(5):
        lame(k, (-w + 0.09, -0.22 + 0.105 * i, 0.091), (w - 0.09, -0.22 + 0.105 * i, 0.091), 0.09, 0.02, m, up=(0, 0, 1), color="#c2b196")          # plancher
    for i in range(11):                                       # fond ajouré
        lame(k, (-w + 0.071, d - 0.024, 0.165 + 0.128 * i), (w - 0.071, d - 0.024, 0.165 + 0.128 * i), 0.1, 0.018, m, coupes=(0.12, 0.88))
    lame(k, (-w + 0.071, -d, av - 0.05), (w - 0.071, -d, av - 0.05), 0.09, 0.045, m, coupes=(0.08, 0.92))                    # sablière
    for i in range(7):                                        # toit de clins : chaque planche s'appuie sur celle d'en dessous
        p = egout + monte * (0.112 * i + 0.045) + dehors * 0.092
        lame(k, p - Vector((0.735, 0, 0)), p + Vector((0.735, 0, 0)), 0.135, 0.02, m, up=dehors - monte * 0.15)
    tas_de_bois(k, -w + 0.092, w - 0.092, 0.1012, 1.24, -d - 0.012, d - 0.04)


@piece("coffre_jardin_120", "Coffre à coussins", "outdoor", "outdoor_decor", variants=[PINS[0], PINS[2], ("blanc", "Blanc", "#f0ede4"), PINS[3]], styles=["jardin", "scandinave", "bord-de-mer", "contemporain"],
       tags=["jardin", "terrasse", "balcon", "coffre", "coussins", "rangement", "malle", "bois", "corde"])
def coffre_jardin_120(k):
    m, vis, w, d, z0, haut, k.net = "tint_oak", [], 0.572, 0.265, 0.045, 0.555, True         # demi-cotes de la caisse, bas et haut des planches
    k.box((2 * w - 0.08, 2 * d - 0.08, haut - z0 - 0.02), (0, 0, z0 + 0.01), m, r=0, color="#3b342c")                       # le noir du dedans, entre les planches
    for s in (-1, 1):
        for q in (-1, 1):
            lame(k, (s * (w - 0.03), q * (d - 0.03), 0), (s * (w - 0.03), q * (d - 0.03), haut), 0.06, 0.06, m, bas=0.86, coin=0.004)
    h = (haut - z0 - 0.009) / 4
    for i in range(4):
        z = z0 + (h + 0.003) * i + h / 2
        for s in (-1, 1):
            lame(k, (-w + 0.061, s * (d - 0.016), z), (w - 0.061, s * (d - 0.016), z), h, 0.02, m, coupes=(0.05, 0.95))
            lame(k, (s * (w - 0.016), -d + 0.061, z), (s * (w - 0.016), d - 0.061, z), h, 0.02, m, up=(1, 0, 0), coupes=(0.13, 0.87))
            vis += [(Vector((q * (w - 0.082), s * (d - 0.006), z + e * h / 4)), Vector((0, s, 0))) for q in (-1, 1) for e in (-1, 1)]
            vis += [(Vector((s * (w - 0.006), q * (d - 0.08), z + e * h / 4)), Vector((s, 0, 0))) for q in (-1, 1) for e in (-1, 1)]
    for s in (-1, 1):                                         # couvercle : un bandeau qui coiffe la caisse, cinq planches
        lame(k, (-w - 0.022, s * (d + 0.013), haut - 0.013), (w + 0.022, s * (d + 0.013), haut - 0.013), 0.042, 0.018, m)
        lame(k, (s * (w + 0.013), -d - 0.0035, haut - 0.013), (s * (w + 0.013), d + 0.0035, haut - 0.013), 0.042, 0.018, m, up=(1, 0, 0))
    for i in range(5):
        y = 0.1188 * (i - 2)
        lame(k, (-w - 0.028, y, haut + 0.02), (w + 0.028, y, haut + 0.02), 0.1158, 0.022, m, up=(0, 0, 1), coin=0.004)
        vis += [(Vector((s * (w - 0.01), y + e, haut + 0.031)), HAUT) for s in (-1, 1) for e in (-0.032, 0.032)]
    semis(k, vis, 0.0045, 0.0014, ZINC, 6)
    k.surface(haut + 0.031)

    y = -d - 0.022                                            # moraillon noir, charnières au dos
    k.add(bm_prism([(-0.03, 0.0), (-0.016, -0.018), (-0.016, -0.1), (-0.008, -0.108), (0.008, -0.108), (0.016, -0.1), (0.016, -0.018), (0.03, 0.0), (0.03, 0.022), (-0.03, 0.022)], 0.003, 0.0008, 1), FER, (0, y, haut - 0.018), (90, 0, 0))
    k.box((0.052, 0.017, 0.05), (0, -d - 0.0095, haut - 0.12), FER, r=0.002, seg=1)
    k.tube([(-0.008, y - 0.002, haut - 0.088), (-0.008, y - 0.014, haut - 0.09), (0.008, y - 0.014, haut - 0.09), (0.008, y - 0.002, haut - 0.088)], 0.0028, FER, seg=6)
    semis(k, [(Vector((s * 0.021, y - 0.003, haut - 0.007)), AVANT) for s in (-1, 1)], 0.0045, 0.002, FER, 7)
    debut = len(k.parts)
    for x in (-0.36, 0.36):
        k.box((0.05, 0.003, 0.1), (x, -d - 0.0235, haut - 0.092), FER, r=0.001, seg=1)
        k.cyl(0.0055, 0.0055, 0.056, (x - 0.028, -d - 0.026, haut + 0.012), FER, seg=8, rot=(0, 90, 0))
    k.group(debut, (0, 0, 0), (0, 0, 180))
    for s in (-1, 1):                                         # poignées de corde
        x, z = s * (w - 0.006), 0.4
        k.tube([(x - s * 0.01, -0.085, z), (x + s * 0.012, -0.084, z - 0.002), (x + s * 0.028, -0.068, z - 0.03), (x + s * 0.03, 0, z - 0.062), (x + s * 0.028, 0.068, z - 0.03), (x + s * 0.012, 0.084, z - 0.002), (x - s * 0.01, 0.085, z)],
               0.0085, "lib_jute", seg=7, smooth=0.018)
        for q in (-1, 1):
            k.cyl(0.016, 0.015, 0.0035, (x, q * 0.085, z), FER, seg=12, bevel=0.001, rot=(0, 90 * s, 0))


@piece("composteur", "Composteur en bois", "outdoor", "outdoor_decor", variants=PINS, styles=["jardin"],
       tags=["jardin", "potager", "composteur", "compost", "bac", "bois", "déchets verts", "épluchures", "lames"])
def composteur(k):
    m, c, h, pas, rng, k.net = "tint_oak", 0.4, 0.09, 0.124, k.rng, True
    for s in (-1, 1):                                         # lames croisées aux angles, à mi-hauteur l'une de l'autre
        niveaux = [(0.045 + pas * i, h) for i in range(6)]
        for z, large in (*niveaux, (0.751, 0.042)):
            lame(k, (-c, s * (c - 0.05), z), (c, s * (c - 0.05), z), large, 0.02, m, coupes=(0.16, 0.84), color=nuance(k, "#e4d8c6") if z < 0.1 else None)
        for z, large in ((0.019, 0.038), *((z + pas / 2, large) for z, large in niveaux)):
            lame(k, (s * (c - 0.05), -c, z), (s * (c - 0.05), c, z), large, 0.02, m, up=(1, 0, 0), coupes=(0.16, 0.84), color=nuance(k, "#e4d8c6") if z < 0.1 else None)
    z = 0.6                                                   # compost mûr dessous, déchets frais dessus
    k.box((0.67, 0.67, z - 0.03), (0, 0, 0.01), "lib_soil", r=0)
    terre(k, 0.67, 0.67, z, 0.05, 0.08)
    feuilles = Houppe(k)
    for i in range(130):
        p = Vector((rng.uniform(-0.3, 0.3), -0.02 - 0.29 * rng.random() ** 0.8, z + 0.04 + rng.uniform(0, 0.03)))
        teinte, long, q = rng.choice(("#8fb055", "#a9bd63", "#7a9a4a", "#c7b45c", "#a87843", "#8c5f38")), rng.uniform(0.05, 0.1), rng.uniform(0.75, 1)
        feuilles.ecaille(p, (HAUT + hasard(rng) * 0.5).normalized(), long, 0.62 * long, tuple(q * v for v in linear(teinte)), TRILOBEE if i % 3 else AMANDE,
                         ouvre=(-2, 38), pend=0.1, vent=1.6, eclat=0.3)
    feuilles.poser("lib_leaves", 0.001)
    for i, (teinte, long) in enumerate((("#e0883a", 0.12), ("#e0883a", 0.09), ("#d9b24c", 0.13), ("#d9b24c", 0.11), ("#c9583c", 0.1), ("#e39a48", 0.1), ("#b9c06a", 0.12))):
        debut, tour = len(k.parts), rng.uniform(0.5, 1.4)        # pelures enroulées
        k.sheet([[(0.4 * long * math.sin(3 * tour * t) + 0.013 * q, long * (t - 0.5), 0.018 + 0.012 * math.cos(5 * tour * t) - 0.004 * q * q + 0.006 * q * math.sin(4 * t)) for q in (-1, 0, 1)]
                 for t in (0, 0.25, 0.5, 0.75, 1)], "lib_accent", thick=0.0018, color=teinte)
        k.group(debut, (0.25 * math.cos(OR * i), -0.17 + 0.11 * math.sin(OR * i), z + 0.055), (0, 0, 70 * i))
    for x, y, rot in ((-0.12, -0.2, (24, 10, 0)), (0.02, -0.12, (150, 0, 30)), (0.19, -0.21, (-30, 25, 0))):                 # coquilles d'œufs
        k.lathe([(0, 0), (0.013, 0.003), (0.021, 0.014), (0.0225, 0.028), (0.0212, 0.028), (0.0196, 0.014), (0.012, 0.0045), (0, 0.0018)], (x, y, z + 0.062), "lib_accent", 9, rot=rot, color="#e9cfae" if x < 0.1 else "#f4ede0")

    def volet(y0, z0, tasseaux):                              # trois planches et deux tasseaux
        for i in range(3):
            lame(k, (-c, y0 + 0.066 + 0.1335 * i, z0), (c, y0 + 0.066 + 0.1335 * i, z0), 0.1305, 0.018, m, up=(0, 0, 1))
        for x in (-0.24, 0.24):
            lame(k, (x, y0 + 0.02, z0 + tasseaux), (x, y0 + 0.38, z0 + tasseaux), 0.05, 0.02, m, up=(0, 0, 1))
    volet(0.002, 0.7815, -0.0192)                             # moitié arrière en place, moitié avant rabattue dessus
    debut = len(k.parts)
    volet(0.004, 0, 0.0192)
    k.group(debut, (0, 0, 0.8035), (1.6, 0, 0))
    for x in (-0.24, 0.24):
        k.cyl(0.006, 0.006, 0.07, (x - 0.035, -0.004, 0.796), ZINC, seg=8, rot=(0, 90, 0))
        k.box((0.07, 0.05, 0.002), (x, 0.03, 0.8245), ZINC, r=0.0008, seg=1, rot=(1.6, 0, 0))


def robinet(k, x, y, z, mat="lib_brass"):
    """Robinet de puisage à papillon, sortant vers -Y de la paroi y."""
    k.cyl(0.024, 0.021, 0.007, (x, y, z), mat, seg=14, rot=(90, 0, 0))
    k.tube([(x, y + 0.01, z), (x, y - 0.042, z), (x, y - 0.066, z - 0.002), (x, y - 0.083, z - 0.014), (x, y - 0.088, z - 0.034), (x, y - 0.088, z - 0.05)], [0.0125, 0.0125, 0.0125, 0.0115, 0.0105, 0.012], mat, seg=12)
    k.lathe([(0.0155, 0), (0.0165, 0.012), (0.012, 0.016), (0.0095, 0.03), (0.0055, 0.032), (0.0055, 0.046), (0, 0.047)], (x, y - 0.034, z + 0.004), mat, 12)
    k.add(bm_prism([(0.03 * math.cos(t) * (0.75 + 0.35 * abs(math.cos(t))), 0.0125 * math.sin(t) * (0.45 + 0.9 * abs(math.cos(t)))) for t in (math.tau * i / 16 for i in range(16))], 0.005, 0.0014, 1), mat, (x, y - 0.0315, z + 0.052), (90, 0, 0))


@piece("recuperateur_eau", "Récupérateur d'eau", "outdoor", "outdoor_decor", variants=PINS, styles=["jardin", "classique", "retro"],
       tags=["jardin", "potager", "récupérateur", "eau de pluie", "tonneau", "barrique", "cuve", "arrosage", "robinet", "seau", "bois"])
def recuperateur_eau(k):
    m, n, z0, haut, k.net = "tint_oak", 20, 0.27, 0.86, True

    def ventre(z):                                            # rayon du tonneau, z compté depuis son fond
        return 0.262 + 0.05 * (1 - (2 * z / haut - 1) ** 2)

    def douves(r, z, creux=0.0035):                           # vingt planches plates, un trait creux entre elles, une planche en plein devant
        coins = [(18 * i + 9 + a, r - c) for i in range(n) for a, c in ((0.35, 0), (17.65, 0), (18, creux))]
        return [(q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), z0 + z) for a, q in coins]
    tons = [linear(nuance(k, "#ece2d2", 0.16)) for _ in range(n)]

    def douelle(x, y, z):                                     # une teinte par planche, sombre dans les traits
        t = (math.degrees(math.atan2(y, x)) - 9) % 360
        return [v * (1 if 0.2 < t % 18 < 17.8 else 0.45) for v in tons[int(t // 18) % n]]
    niveaux = [0, 0.1, 0.24, 0.43, 0.62, 0.76, haut]
    bord = [douves(ventre(haut) - e, z, 0) for e, z in ((0.004, haut + 0.003), (0.02, haut + 0.003), (0.024, haut - 0.03))]
    k.paint(k.loft([*(douves(ventre(z), z) for z in niveaux), *bord], m, caps=(True, False), grain=2), douelle)
    for a, b in ((0.02, 0.055), (0.2, 0.232), (0.628, 0.66), (0.805, 0.84)):                                                 # cercles galvanisés et leur rivet
        k.lathe([(ventre(a) - 0.001, a), (ventre(a) + 0.0025, a), (ventre(b) + 0.0025, b), (ventre(b) - 0.001, b)], (0, 0, z0), ZINC, 40)
        t = -1.2 - 3 * a
        semis(k, [(Vector((ventre((a + b) / 2) * math.cos(t + e), ventre((a + b) / 2) * math.sin(t + e), z0 + (a + b) / 2)), Vector((math.cos(t + e), math.sin(t + e), 0))) for e in (-0.03, 0.03)], 0.007, 0.007, ZINC, 7)
    z = z0 + haut - 0.028                                     # couvercle de quatre planches, poignée de bois
    r = ventre(haut) - 0.03
    for i in range(4):
        a, b = (max(0.14, min(math.pi - 0.14, math.acos(max(-1, min(1, 1 - i / 2 - e))))) for e in (0.005, 0.495))
        bas = [(-r * math.cos(a + (b - a) * t / 4), -r * math.sin(a + (b - a) * t / 4)) for t in range(5)]
        k.add(bm_prism(bas + [(x, -y) for x, y in bas[::-1]], 0.02, 0.002, 1), m, (0, 0, z), color=nuance(k), grain=1)
    lame(k, (-0.15, 0.0, z + 0.031), (0.15, 0.0, z + 0.031), 0.05, 0.022, m, up=(0, 0, 1), coin=0.005)
    for s in (-1, 1):                                         # chevalet
        for q in (-1, 1):
            lame(k, (s * 0.235, q * 0.235, 0), (s * 0.235, q * 0.235, z0 - 0.024), 0.07, 0.07, m, bas=0.8, coin=0.004)
        lame(k, (s * 0.235, -0.199, 0.17), (s * 0.235, 0.199, 0.17), 0.09, 0.03, m, up=(1, 0, 0))
        lame(k, (-0.199, s * 0.235, 0.17), (0.199, s * 0.235, 0.17), 0.09, 0.03, m)
    for i in range(5):
        lame(k, (-0.3, 0.121 * (i - 2), z0 - 0.0125), (0.3, 0.121 * (i - 2), z0 - 0.0125), 0.117, 0.022, m, up=(0, 0, 1), coin=0.004)
    robinet(k, 0, -ventre(0.105) - 0.0, z0 + 0.105)
    seau(k, 0.0, -0.46)


def seau(k, x, y):
    """Seau de zinc à demi plein, anse retombée."""
    k.lathe([(0, 0.008), (0.09, 0.008), (0.092, 0), (0.096, 0), (0.0965, 0.012), (0.133, 0.236), (0.137, 0.24), (0.137, 0.246), (0.133, 0.248), (0.129, 0.244), (0.112, 0.13)], (x, y, 0), ZINC, 26)
    k.disc(0.226, 0.226, 0.002, (x, y, 0.132), "lib_ceramic", r=0, n=26, color="#66817f")
    for s in (-1, 1):
        k.add(bm_prism(rounded_rect(0.03, 0.03, 0.01, 2), 0.004, 0.001, 1), ZINC, (x + s * 0.1355, y, 0.222), (90, 0, 90))
    k.tube([(x + 0.139 * math.cos(math.radians(a)), y - 0.139 * math.sin(math.radians(a)), 0.225 - 0.012 * math.sin(math.radians(a))) for a in range(0, 181, 15)], 0.0028, ZINC, seg=6)
