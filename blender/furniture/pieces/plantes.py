"""Plantes : feuillage dense réuni en une seule pièce, couleur par point (nervure claire, jeunes pousses tendres), pot recolorable, terreau.

Une feuille est une surface souple f(a, b) : a le long de la nervure, b en travers, les deux en fraction de sa longueur.
"""
import math

import bmesh
from mathutils import Vector

from kit import linear, piece, smooth_path
from pieces.luminaires import eclaircir

GRES = [("blanc", "Blanc cassé", "#efeae0"), ("terracotta", "Terracotta", "#bd7253"), ("sauge", "Vert sauge", "#98a58c"), ("noir", "Noir mat", "#38393a")]
TERRES = [("terracotta", "Terracotta", "#c07654"), ("blanc", "Blanc chaulé", "#ece5d8"), ("gris", "Gris pierre", "#a39d94"), ("bleu", "Bleu ardoise", "#5f7180")]
OSIERS = [("naturel", "Naturel", "#c69c62"), ("miel", "Miel foncé", "#8f6438"), ("noir", "Noir", "#35322e"), ("blanchi", "Blanchi", "#e6dcc8")]
OR = math.radians(137.508)                                    # angle d'or : deux feuilles ne poussent jamais l'une sur l'autre


def forme(*points):
    """Largeur d'une feuille selon a : ligne brisée adoucie passant par (a, demi-largeur)."""
    def f(a):
        for (a0, w0), (a1, w1) in zip(points, points[1:]):
            if a <= a1 + 1e-9:
                t = (a - a0) / (a1 - a0)
                return w0 + (w1 - w0) * (t * 0.45 + 0.55 * t * t * (3 - 2 * t))
        return points[-1][1]
    return f


OVALE = forme((0, 0.04), (0.12, 0.62), (0.35, 1), (0.6, 0.86), (0.85, 0.42), (1, 0))
LANCE = forme((0, 0.12), (0.3, 1), (0.65, 0.78), (1, 0))
COEUR = forme((0, 0.55), (0.1, 0.92), (0.24, 1), (0.5, 0.8), (0.78, 0.36), (1, 0))
LYRE = forme((0, 0.1), (0.12, 0.5), (0.3, 0.66), (0.45, 0.62), (0.68, 0.98), (0.84, 0.94), (0.95, 0.55), (1, 0))


class Feuillage:
    """Accumule les feuilles d'une plante. vert, clair = couleur du limbe et de la nervure."""

    def __init__(self, k):
        self.k, self.bm, self.tons = k, bmesh.new(), []

    def point(self, p, ton):
        self.tons.append(ton)
        return self.bm.verts.new(p)

    def teintes(self, *couleurs, ecart=0.13):
        """Mêmes couleurs, toutes un peu plus claires ou plus sombres : aucune feuille n'est tout à fait la même."""
        g = 1 + self.k.rng.uniform(-ecart, ecart)
        return [tuple(c * g for c in linear(h)) for h in couleurs]

    def souple(self, base, cap, monte, long, tombe=0.6, creux=0.5, vrille=0.0):
        """f(a, b, leve) → point : part dans la direction cap (degrés), monte de `monte` degrés, retombe, se creuse en gouttière."""
        c, m, base = math.radians(cap), math.radians(monte), Vector(base)
        u, s = Vector((math.cos(c) * math.cos(m), math.sin(c) * math.cos(m), math.sin(m))), Vector((-math.sin(c), math.cos(c), 0))
        h = u.cross(s)

        def f(a, b, leve=0.0):
            n, t = (h + u * tombe * a).normalized(), vrille * a
            cote, dessus = s * math.cos(t) + n * math.sin(t), n * math.cos(t) - s * math.sin(t)
            return base + (u * a - h * (tombe * a * a / 2) + cote * b + dessus * (leve - creux * abs(b) ** 1.4)) * long
        return f

    def nappe(self, rangs):
        """Relie des rangées de points (de la gauche vers la droite de la feuille), même réduites à un seul point."""
        for A, B in zip(rangs, rangs[1:]):
            n = max(len(A), len(B))
            for j in range(n - 1):
                f = [A[min(j, len(A) - 1)], B[min(j, len(B) - 1)], B[min(j + 1, len(B) - 1)], A[min(j + 1, len(A) - 1)]]
                f = [v for i, v in enumerate(f) if v not in f[:i]]
                if len(f) > 2:
                    self.bm.faces.new(f)

    def feuille(self, base, cap, monte, long, large, profil=OVALE, vert="#3d6b3f", clair="#6d9a5c", n=6, travers=1, tombe=0.6, creux=0.5, vrille=0.0, onde=0.0, pointe=None):
        """Feuille simple. travers = bandes de chaque côté de la nervure (0 = ruban plat) ; onde = bord qui ondule ; pointe = couleur du bout."""
        f, (v, c, p) = self.souple(base, cap, monte, long, tombe, creux, vrille), self.teintes(vert, clair, pointe or vert)
        phase, rangs = self.k.rng.uniform(0, 6), []
        for i in range(n + 1):
            a = i / n
            w = large / long / 2 * profil(a)
            bout = max(0.0, (a - 0.6) / 0.4) if pointe else 0
            if w < 1e-3:
                rangs.append([self.point(f(a, 0), p if pointe else c)])
                continue
            bs = [-1, 1] if travers == 0 else [q / travers for q in range(-travers, travers + 1)]
            rang = []
            for b in bs:
                t = abs(b) if travers else 0.7
                ton = tuple(x + (y - x) * bout for x, y in zip((cc + (vv - cc) * min(1, t * 1.5) for vv, cc in zip(v, c)), p))
                rang.append(self.point(f(a, b * w, onde * abs(b) * math.sin(phase + 9 * a + 2 * (b > 0))), ton))
            rangs.append(rang)
        self.nappe(rangs)

    def losange(self, base, cap, monte, long, large, vert, clair, creux=0.9, ventre=0.42):
        """Petite feuille en deux triangles pliés sur la nervure, pour les feuillages très serrés (olivier, bonsaï, fougère)."""
        f, (v, c), w = self.souple(base, cap, monte, long, 0.3, creux), self.teintes(vert, clair), large / long / 2
        pied, bout, gauche, droite = self.point(f(0, 0), c), self.point(f(1, 0), v), self.point(f(ventre, -w), v), self.point(f(ventre, w), v)
        self.bm.faces.new((pied, gauche, bout))
        self.bm.faces.new((pied, bout, droite))

    def brin(self, p, q, large, ton, bout=None):
        """Brin plat d'un seul triangle, de p à q : duvet de pampa, barbe de blé."""
        hasard = Vector([self.k.rng.gauss(0, 1) for _ in range(3)])
        cote = (q - p).cross(hasard).normalized() * large / 2
        self.bm.faces.new((self.point(p - cote, ton), self.point(p + cote, ton), self.point(q, bout or ton)))

    def eventail(self, base, cap, monte, long, contour, vert, clair, tombe=0.4, creux=0.35, centre=(0.0, 0.0), leve=0.0):
        """Feuille découpée : contour [(a, b), …] relié à un centre clair (lierre, feuille ronde)."""
        f, (v, c) = self.souple(base, cap, monte, long, tombe, creux), self.teintes(vert, clair)
        coeur = self.point(f(*centre, leve), c)
        tour = [self.point(f(a, b), v) for a, b in contour]
        for p, q in zip(tour, tour[1:] + tour[:1]):
            self.bm.faces.new((coeur, p, q))

    def monstera(self, base, cap, monte, long, vert="#2f5a38", clair="#6a9560", tombe=0.55, creux=0.42, doigts=5):
        """Grande feuille ajourée : une âme pleine le long de la nervure, puis des doigts séparés par des entailles."""
        f, (v, c, sombre) = self.souple(base, cap, monte, long, tombe, creux), self.teintes(vert, clair, "#24482e")
        bord = forme((-0.2, 0.2), (-0.12, 0.37), (0.02, 0.47), (0.2, 0.5), (0.42, 0.47), (0.62, 0.38), (0.8, 0.24), (0.93, 0.09), (1, 0))
        pas = [-0.03 + 0.93 * (i / doigts) ** 0.94 for i in range(doigts + 1)]
        nerf = [self.point(f(max(0.0, a), 0), c) for a in pas]
        bout = self.point(f(1, 0), v)
        for s in (-1, 1):
            ame = [self.point(f(a, s * 0.34 * bord(a)), tuple((x + 2 * y) / 3 for x, y in zip(c, v))) for a in pas]
            for i in range(doigts):
                a0, a1, jeu = pas[i], pas[i + 1], 0.034
                ext = []
                for q, r in ((a0 + jeu, 0.84), (a0 + 0.36 * (a1 - a0), 1.0), (a0 + 0.68 * (a1 - a0), 1.0), (a1 - jeu, 0.8)):
                    w = bord(q) * r
                    ext.append(self.point(f(q + 0.13 * w, s * w, 0.014 * math.sin(7 * i + 9 * q)), sombre if r < 0.9 else v))
                faces = [(ame[i], ext[0], ext[1]), (ame[i], ext[1], ext[2], ame[i + 1]), (ame[i + 1], ext[2], ext[3]), (nerf[i], ame[i], ame[i + 1], nerf[i + 1])]
                for q in faces:
                    self.bm.faces.new(q[::-1] if s > 0 else q)
            fin = self.point(f(0.95, s * 0.045), v)
            for q in ((nerf[-1], ame[-1], fin), (nerf[-1], fin, bout)):
                self.bm.faces.new(q[::-1] if s > 0 else q)
            lobe = [self.point(f(a, s * b), v) for a, b in ((-0.035, 0.4), (-0.13, 0.36), (-0.2, 0.21), (-0.15, 0.07))]   # talon en cœur
            for q in ((ame[0], lobe[1], lobe[0]), (ame[0], lobe[2], lobe[1]), (ame[0], lobe[3], lobe[2]), (nerf[0], lobe[3], ame[0])):
                self.bm.faces.new(q[::-1] if s > 0 else q)

    def poser(self, clarte=1.3, mat="lib_foliage"):
        """Crée la pièce. clarte rattrape l'ombre cuite, forte dans un feuillage serré."""
        o = self.k.add(self.bm, mat, soft=True)
        for loop, d in zip(o.data.loops, o.data.attributes["tone"].data):
            d.color = (*self.tons[loop.vertex_index], 1)
        eclaircir(o, clarte)
        return o


# --------------------------------------------------------------------------- pots

def galbe(points, pas=0.028):
    """Profil de pot adouci : passe par les points (rayon, z) sans facettes."""
    return [(p.x, p.z) for p in smooth_path([(r, 0, z) for r, z in points], pas)]


def rayon(profil, z):
    """Rayon extérieur du pot à la hauteur z."""
    for (a0, z0), (a1, z1) in zip(profil, profil[1:]):
        if z0 <= z <= z1 and z1 > z0:
            return a0 + (a1 - a0) * (z - z0) / (z1 - z0)
    return profil[-1][0]


def terreau(k, r, z):
    """Terre bombée de rayon r. Rend la hauteur où piquer les tiges."""
    k.lathe([(0, z - 0.012), (r, z - 0.012), (r, z - 0.002), (r * 0.7, z + 0.004), (r * 0.3, z + 0.007), (0, z + 0.008)], (0, 0, 0), "lib_soil", seg=20)
    return z + 0.004


def pot(k, profil, mat, ep=0.009, terre=0.03, seg=40, color=None):
    """Pot tourné : profil extérieur [(rayon, z), …] du fond au bord. Rend la hauteur du terreau."""
    r, h = profil[-1]
    dedans = [(max(0.004, a - ep), z) for a, z in profil[::-1] if z > h * 0.35 and z < h - 0.004]
    k.lathe([(0, 0), *profil, (r - 0.0025, h + 0.0022), (r - ep + 0.0015, h + 0.001), *dedans, (0, h * 0.3)], (0, 0, 0), mat, seg=seg, color=color)
    return terreau(k, min(rayon(profil, h - terre), rayon(profil, h - terre - 0.012)) - ep + 0.003, h - terre)


def cannelures(k, anneaux, cotes, creux, mat, color=None):
    """Pot ou vase cannelé : anneaux = [(rayon, z, part du creux), …], quatre points par cannelure (creux arrondi, arête vive)."""
    n, rangs = cotes * 4, []
    for r, z, c in anneaux:
        rayons = [r - c * creux * (0, 0.73, 1, 0.73)[i % 4] for i in range(n)]
        rangs.append([(q * math.cos(math.tau * i / n), q * math.sin(math.tau * i / n), z) for i, q in enumerate(rayons)])
    return k.loft(rangs, mat, caps=(True, False), color=color)


def soucoupe(k, r, mat, color=None):
    k.lathe([(0, 0), (r * 0.9, 0), (r, 0.004), (r * 1.08, 0.02), (r * 1.08 - 0.003, 0.0215), (r * 1.05 - 0.004, 0.02), (r * 0.94, 0.008), (0, 0.008)], (0, 0, 0), mat, seg=40, color=color)


def tiges(k, lignes, r, couleur="#6f8f4f", seg=5, saut=1, mat="lib_foliage"):
    """Tiges le long de lignes déjà lissées ; saut = on ne garde qu'un point sur `saut`, pour alléger."""
    return eclaircir(k.strands([[*ligne[:-1:saut], ligne[-1]] for ligne in lignes], r, mat, seg, color=couleur), 1.2)


def tronc(k, axe, r0, r1, seg=8, mat="lib_bark_pale", color=None, noeuds=0.0):
    """Tronc ou tige ligneuse, qui s'affine de r0 à r1 ; noeuds = petites bosses."""
    n = len(axe) - 1
    return eclaircir(k.tube(axe, [r0 + (r1 - r0) * (i / n) ** 0.85 + noeuds * math.sin(1.9 * i) for i in range(n + 1)], mat, seg=seg, color=color), 1.35)


def couronne(k, r, z, e, mat, n=40):
    k.tube([(r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), z) for i in range(n)], e, mat, seg=6, closed=True)


# --------------------------------------------------------------------------- grandes plantes, au sol

@piece("plante_monstera", "Monstera en pot rond", "plant", "plant", styles=["scandinave", "industriel", "classique"], variants=GRES,
       tags=["plante", "monstera", "feuilles ajourées", "verte", "salon", "bureau", "chambre"])
def plante_monstera(k):
    z = pot(k, galbe([(0.1, 0), (0.12, 0.006), (0.152, 0.05), (0.172, 0.12), (0.168, 0.19), (0.148, 0.245), (0.142, 0.268)], 0.03), "tint_stoneware")
    vert, queues, n = Feuillage(k), [], 16
    for i in range(n):
        t, a = i / (n - 1), OR * i + 0.4
        r, h, long = 0.3 - 0.19 * t ** 1.2 + k.rng.uniform(-0.025, 0.025), z + 0.24 + 0.56 * t ** 0.8, 0.33 - 0.09 * t
        c, s = math.cos(a), math.sin(a)
        bout = (r * c, r * s, h)
        queues.append(smooth_path([(0.03 * c, 0.03 * s, z - 0.01), (0.1 * r / 0.3 * c, 0.1 * r / 0.3 * s, z + 0.55 * (h - z)), (0.66 * r * c, 0.66 * r * s, z + 0.95 * (h - z)), bout], 0.06))
        jeune = t > 0.85
        vert.monstera(bout, math.degrees(a) + k.rng.uniform(-22, 22), -16 - 40 * (1 - t) ** 0.8 + k.rng.uniform(-9, 9), long, "#5d8f45" if jeune else "#33633c", "#9cbd6d" if jeune else "#7ba86c", tombe=0.35, doigts=4 if jeune else 5)
    vert.poser()
    tiges(k, queues, (0.0056, 0.0036), "#7d9f58")


@piece("plante_ficus_lyre", "Ficus lyre sur pied", "plant", "plant", styles=["scandinave", "industriel"], variants=GRES,
       tags=["plante", "ficus", "grande", "arbre", "verte", "salon", "chambre", "entrée"])
def plante_ficus_lyre(k):
    pied = 0.17
    debut = len(k.parts)
    z = pot(k, [(0.12, 0), (0.132, 0.004), (0.138, 0.02), (0.146, 0.25), (0.146, 0.262)], "tint_stoneware")
    k.group(debut, (0, 0, pied))
    for a in (45, 135):                                       # piètement en croix
        k.box((0.29, 0.024, 0.026), (0, 0, pied - 0.0275 - (0.0004 if a > 90 else 0)), "lib_oak", r=0.002, rot=(0, 0, a))
    for i in range(4):
        a = math.radians(45 + 90 * i)
        k.sweep([(0.152 * math.cos(a), 0.152 * math.sin(a), 0.0), (0.158 * math.cos(a), 0.158 * math.sin(a), pied + 0.09)], (0.026, 0.026), "lib_oak", up=(math.cos(a), math.sin(a), 0), corner=0.008)
    z += pied
    vert, troncs = Feuillage(k), []
    for dx, dy, haut, n, a0 in ((-0.012, 0.01, 1.44, 19, 0.3), (0.028, -0.018, 1.02, 12, 2.0)):
        axe = smooth_path([(dx, dy, z - 0.01), (dx * 1.8 + 0.012, dy * 2, z + 0.3 * (haut - z)), (dx * 2.6 - 0.012, dy * 3, z + 0.68 * (haut - z)), (dx * 3.2 + 0.01, dy * 3.6, haut)], 0.05)
        troncs.append(axe)
        for i in range(n):
            t, a = i / (n - 1), OR * i + a0
            p = axe[int((0.3 + 0.7 * t) * (len(axe) - 1))]
            neuf = t > 0.86
            vert.feuille(p, math.degrees(a), 22 + 48 * t ** 1.6 + k.rng.uniform(-8, 8), 0.27 - 0.075 * t + k.rng.uniform(-0.02, 0.02), 0.185 - 0.05 * t, LYRE, "#6d9a48" if neuf else "#3d6b3a", "#a9c878" if neuf else "#83a866", n=8, travers=2, tombe=0.75 - 0.35 * t, creux=0.35, onde=0.022)
    vert.poser()
    for axe in troncs:
        tronc(k, [*axe[:-1:2], axe[-1]], 0.0125, 0.0052, noeuds=0.0006)


@piece("plante_caoutchouc", "Caoutchouc en pot de terre", "plant", "plant", styles=["classique", "industriel"], variants=TERRES,
       tags=["plante", "caoutchouc", "ficus", "feuilles brillantes", "verte", "salon", "bureau", "entrée"])
def plante_caoutchouc(k):
    debut = len(k.parts)
    z = pot(k, [(0.1, 0), (0.108, 0.003), (0.134, 0.19), (0.136, 0.195), (0.147, 0.197), (0.149, 0.201), (0.153, 0.242), (0.151, 0.246)], "tint_terracotta")
    k.group(debut, (0, 0, 0.0085))
    soucoupe(k, 0.125, "tint_terracotta")
    z += 0.0085
    vert, troncs, pousses = Feuillage(k), [], []
    for dx, dy, haut, n, a0 in ((0.0, 0.02, 1.2, 15, 0.0), (0.05, -0.02, 0.92, 11, 1.4), (-0.055, -0.015, 0.7, 8, 3.1)):
        axe = smooth_path([(dx * 0.5, dy * 0.5, z - 0.01), (dx * 1.3, dy * 1.3, z + 0.4 * (haut - z)), (dx * 1.9, dy * 1.9, haut)], 0.04)
        troncs.append(axe)
        for i in range(n):
            t, a = i / (n - 1), OR * i + a0
            p = axe[int((0.1 + 0.9 * t) * (len(axe) - 1))]
            vert.feuille(p, math.degrees(a), 24 + 40 * t ** 1.4 + k.rng.uniform(-7, 7), 0.235 - 0.05 * t + k.rng.uniform(-0.015, 0.015), 0.112 - 0.022 * t, OVALE, "#2b4d33" if i % 4 else "#4a3b33", "#7f9a62", n=7, travers=2, tombe=0.55 - 0.3 * t, creux=0.75)
        x, y, h = axe[-1]
        pousses.append([(x, y, h - 0.005), (x + 0.004, y, h + 0.045), (x + 0.012, y + 0.003, h + 0.085)])
    vert.poser(1.35)
    k.strands(pousses, (0.0062, 0.0012), "lib_foliage", 6, color="#b0483f")
    for axe in troncs:
        tronc(k, [*axe[:-1:2], axe[-1]], 0.0092, 0.0046, seg=7, mat="lib_foliage", color="#8a765a")


@piece("plante_sansevieria", "Sansevieria en pot cannelé", "plant", "plant", styles=["scandinave", "industriel"], variants=GRES,
       tags=["plante", "sansevieria", "langue de belle-mère", "droite", "chambre", "entrée", "bureau", "salle de bain"])
def plante_sansevieria(k):
    cannelures(k, [(0.108, 0, 0), (0.116, 0.003, 0.4), (0.121, 0.016, 1), (0.128, 0.212, 1), (0.1285, 0.222, 0.25), (0.1295, 0.226, 0), (0.1295, 0.24, 0), (0.127, 0.242, 0), (0.118, 0.241, 0), (0.1165, 0.15, 0)], 24, 0.0066, "tint_stoneware")
    z, vert = terreau(k, 0.1175, 0.206), Feuillage(k)
    profil = forme((0, 0.55), (0.15, 0.78), (0.45, 1), (0.75, 0.86), (0.92, 0.48), (1, 0))
    for i in range(17):
        t, a = i / 16, OR * i
        r = 0.012 + 0.068 * math.sqrt(t)
        long, large = 0.6 - 0.3 * t ** 1.4 + k.rng.uniform(-0.05, 0.05), 0.062 - 0.008 * t
        f = vert.souple((r * math.cos(a), r * math.sin(a), z - 0.012), math.degrees(a) + k.rng.uniform(-25, 25), 86 - 13 * t + k.rng.uniform(-3, 3), long, 0.12, 1.3, k.rng.uniform(-0.9, 0.9))
        jaune, fonce, pale = vert.teintes("#c8bb63", "#33543b", "#86a383")
        rows, m = [], 15
        for j in range(m + 1):
            q = j / m
            w = large / long / 2 * profil(q)
            if w < 1e-3:
                rows.append([vert.point(f(q, 0), jaune)])
                continue
            bande = pale if (j * 7 + i * 3) % 5 in (0, 2) else fonce
            rows.append([vert.point(f(q, b * w), jaune if abs(b) == 1 else bande) for b in (-1, -0.74, 0, 0.74, 1)])
        vert.nappe(rows)
    vert.poser(1.35)


@piece("plante_areca", "Palmier areca", "plant", "plant", styles=["scandinave", "classique"], variants=GRES,
       tags=["plante", "palmier", "areca", "grande", "tropicale", "salon", "salle de bain", "véranda"])
def plante_areca(k):
    z = pot(k, [(0.105, 0), (0.12, 0.006), (0.142, 0.06), (0.158, 0.17), (0.163, 0.275), (0.168, 0.28), (0.169, 0.284), (0.169, 0.3)], "tint_stoneware")
    vert, palmes, m = Feuillage(k), [], 15
    for i in range(m):
        t, a = i / (m - 1), OR * i + 0.8
        c, s = math.cos(a), math.sin(a)
        haut, loin = 0.72 + 0.62 * t ** 0.8, 0.62 - 0.36 * t
        axe = smooth_path([(0.035 * c, 0.035 * s, z - 0.01), (0.07 * c, 0.07 * s, z + 0.42 * haut), (0.34 * loin * c, 0.34 * loin * s, z + 0.84 * haut), (0.72 * loin * c, 0.72 * loin * s, z + 0.97 * haut), (loin * c, loin * s, z + (0.82 + 0.1 * t) * haut)], 0.035)
        palmes.append(axe)
        n = len(axe) - 1
        for j in range(18):                                   # folioles en deux rangs, plus courtes aux deux bouts
            q = 0.4 + 0.6 * j / 17
            x = q * n
            p, d = axe[int(min(x, n - 1))].lerp(axe[int(min(x, n - 1)) + 1], x - int(min(x, n - 1))), axe[min(n, int(x) + 1)] - axe[max(0, int(x) - 1)]
            cap, monte = math.degrees(math.atan2(d.y, d.x)), math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
            long = (0.24 - 0.05 * t) * (0.45 + 0.55 * math.sin(math.pi * min(1, (j + 1.5) / 14)) if j < 9 else 1 - 0.55 * (j - 9) / 8)
            for cote in (-1, 1):
                vert.feuille(p, cap + cote * (56 - 28 * j / 17) + k.rng.uniform(-5, 5), 0.75 * monte + 16 + k.rng.uniform(-6, 6), long, 0.021, LANCE, "#4c7f3e" if j % 3 else "#5f9147", "#86ad5c", n=3, travers=0, tombe=1.0, creux=0.2)
        vert.feuille(axe[-1], math.degrees(a), -28, 0.16, 0.02, LANCE, "#5f9147", "#86ad5c", n=3, travers=0, tombe=0.8)
    vert.poser(1.35)
    tiges(k, palmes, (0.0064, 0.0014), "#b3b46a", saut=5)


@piece("plante_zamioculcas", "Zamioculcas en coupe", "plant", "plant", styles=["industriel", "scandinave"], variants=[GRES[3], GRES[0], GRES[2], GRES[1]],
       tags=["plante", "zamioculcas", "zz", "brillante", "bureau", "entrée", "chambre", "facile"])
def plante_zamioculcas(k):
    z = pot(k, galbe([(0.085, 0), (0.105, 0.005), (0.142, 0.038), (0.162, 0.085), (0.168, 0.14), (0.166, 0.182)], 0.025), "tint_stoneware", terre=0.025)
    vert, axes = Feuillage(k), []
    for i in range(13):
        t, a = i / 12, OR * i + 1.1
        c, s = math.cos(a), math.sin(a)
        haut, loin = 0.33 + 0.25 * t ** 0.7 + k.rng.uniform(-0.02, 0.02), 0.32 - 0.2 * t
        axe = smooth_path([(0.045 * c, 0.045 * s, z - 0.01), (0.075 * c, 0.075 * s, z + 0.45 * haut), (0.5 * loin * c, 0.5 * loin * s, z + 0.86 * haut), (loin * c, loin * s, z + haut)], 0.03)
        axes.append(axe)
        n = len(axe) - 1
        for j in range(9):
            x = (0.24 + 0.76 * j / 8) * n
            p, d = axe[int(min(x, n - 1))].lerp(axe[int(min(x, n - 1)) + 1], x - int(min(x, n - 1))), axe[min(n, int(x) + 1)] - axe[max(0, int(x) - 1)]
            cap, monte = math.degrees(math.atan2(d.y, d.x)), math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
            neuf = t > 0.85
            for cote in (-1, 1) if j < 8 else (0,):
                vert.feuille(p, cap + cote * (62 - 3 * j), 0.55 * monte + 12 + k.rng.uniform(-6, 6), 0.086 - 0.026 * abs(j - 4) / 4, 0.036, OVALE, "#7fae4a" if neuf else "#2f5f35", "#b4d17c" if neuf else "#5f9150", n=4, tombe=0.5, creux=0.9)
    vert.poser(1.35)
    tiges(k, axes, (0.0088, 0.0024), "#6f8f4c", seg=6, saut=3)


@piece("plante_olivier", "Olivier en jarre", "plant", "plant", styles=["classique", "scandinave"], variants=TERRES,
       tags=["plante", "olivier", "arbre", "méditerranée", "jarre", "entrée", "salon", "terrasse"])
def plante_olivier(k):
    z = pot(k, galbe([(0.105, 0), (0.12, 0.008), (0.152, 0.07), (0.182, 0.17), (0.189, 0.24), (0.176, 0.3), (0.151, 0.342), (0.152, 0.354), (0.168, 0.366), (0.17, 0.378)], 0.045), "tint_terracotta", ep=0.013, terre=0.045, seg=34)
    centre, vert = Vector((0.015, 0, 1.33)), Feuillage(k)
    axe = smooth_path([(0.0, 0.0, z - 0.02), (0.028, 0.01, z + 0.14), (-0.012, -0.012, z + 0.34), (0.018, 0.006, z + 0.55), (0.014, 0.0, z + 0.7)], 0.045)
    tronc(k, axe, 0.029, 0.017, seg=9, noeuds=0.0025)
    grosses, fines = [], []
    for i in range(9):
        a = OR * i
        e = Vector((math.cos(a), math.sin(a), 0))
        noeud = centre + e * 0.14 * (0.6 + 0.4 * (i % 3) / 2) + Vector((0, 0, -0.17 + 0.045 * i))
        grosses.append(smooth_path([axe[-1 - (i % 3)], (axe[-1] + noeud) / 2 + Vector((0, 0, -0.02)), noeud], 0.09))
        for _ in range(6):
            d = Vector((k.rng.gauss(0, 1), k.rng.gauss(0, 1), k.rng.gauss(0.2, 0.8))).normalized()
            d = (d + e * 0.7).normalized()
            fin = centre + (noeud + d * 0.25 - centre) * min(1.0, 0.33 / max(0.05, (noeud + d * 0.25 - centre).length))
            rameau = smooth_path([noeud, (noeud + fin) / 2 + Vector((0, 0, 0.022)), fin], 0.022)
            fines.append(rameau)
            sens = math.degrees(math.atan2(d.y, d.x))
            for p in rameau[1:]:
                for s in (-1, 1):
                    clair = k.rng.random() < 0.3                # revers argenté qui apparaît çà et là
                    vert.losange(p, sens + s * k.rng.uniform(25, 75), k.rng.uniform(-15, 60), k.rng.uniform(0.055, 0.08), 0.019, "#adb89c" if clair else "#6a8059", "#c6ceb4" if clair else "#94a57d")
            vert.losange(fin, sens, 30, 0.065, 0.017, "#8d9f78", "#b3bf9a")
    vert.poser(1.45)
    tiges(k, grosses, (0.0105, 0.005), None, seg=6, mat="lib_bark_pale")
    tiges(k, fines, (0.0032, 0.0014), None, seg=3, saut=5, mat="lib_bark_pale")


@piece("plante_grand_pot_rotin", "Strelitzia dans un panier", "plant", "plant", styles=["scandinave"], variants=OSIERS,
       tags=["plante", "strelitzia", "oiseau de paradis", "grande", "panier", "rotin", "bohème", "salon", "chambre"])
def plante_grand_pot_rotin(k):
    h = 0.33
    flanc = [(0.0, 0.004), (0.135, 0.0), (0.16, 0.008), (0.186, 0.07), (0.194, 0.15), (0.184, 0.24), (0.172, h)]
    k.lathe(flanc + [(0.164, h - 0.002), (0.176, 0.24), (0.17, 0.2), (0, 0.2)], (0, 0, 0), "tint_rattan", seg=40)
    for r, zz, e in ((0.172, h, 0.0105), (0.1735, h - 0.02, 0.0068), (0.158, 0.012, 0.0085)):
        couronne(k, r, zz, e, "tint_rattan")
    for s in (-1, 1):                                         # anses
        k.tube([(s * 0.176, -0.055, h - 0.03), (s * 0.186, -0.05, h + 0.03), (s * 0.19, 0, h + 0.062), (s * 0.186, 0.05, h + 0.03), (s * 0.176, 0.055, h - 0.03)], 0.0085, "tint_rattan", seg=7, smooth=0.02)
    z, vert, queues = terreau(k, 0.168, 0.272), Feuillage(k), []
    for i in range(10):
        t, a = i / 9, OR * i + 0.5
        c, s = math.cos(a), math.sin(a)
        haut, loin, long = 0.52 + 0.58 * t ** 0.75 + k.rng.uniform(-0.03, 0.03), 0.3 - 0.21 * t, 0.42 + 0.06 * math.sin(2.2 * i)
        bout = (loin * c, loin * s, z + haut)
        queues.append(smooth_path([(0.03 * c, 0.03 * s, z - 0.01), (0.055 * c + 0.1 * loin * c, 0.055 * s + 0.1 * loin * s, z + 0.5 * haut), bout], 0.09))
        dechire = {k.rng.randint(3, 10), k.rng.randint(4, 11)} if t < 0.8 else set()     # le vent fend les vieilles feuilles
        f = vert.souple(bout, math.degrees(a) + k.rng.uniform(-15, 15), 66 - 46 * (1 - t) ** 0.8 + k.rng.uniform(-6, 6), long, 0.75 - 0.35 * t, 0.7, k.rng.uniform(-0.25, 0.25))
        v, clair, bord = vert.teintes("#6fa24c" if t > 0.9 else "#457a42", "#b7cf8b", "#3a6a3b")
        profil, rows, m = forme((0, 0.16), (0.08, 0.66), (0.25, 1), (0.55, 0.94), (0.82, 0.56), (0.95, 0.2), (1, 0)), [], 13
        for j in range(m + 1):
            q = j / m
            w = 0.21 * profil(q)
            if w < 1e-3:
                rows.append([vert.point(f(q, 0), v)])
                continue
            e = 0.012 * math.sin(3.1 * j + i)
            rows.append([vert.point(f(q, b * w * (0.62 if j in dechire and abs(b) == 1 else 1), e * abs(b)), {0: clair, 1: bord}.get(abs(b), v)) for b in (-1, -0.5, 0, 0.5, 1)])
        vert.nappe(rows)
    vert.poser(1.3)
    tiges(k, queues, (0.0105, 0.0048), "#7fa05a", seg=6)


# --------------------------------------------------------------------------- petites plantes, à poser ou à suspendre

LIERRE = [(-0.12, 0.16), (-0.03, 0.42), (0.22, 0.27), (0.42, 0.5), (0.52, 0.22), (1.0, 0.0), (0.52, -0.22), (0.42, -0.5), (0.22, -0.27), (-0.03, -0.42), (-0.12, -0.16)]


def liane(k, vert, points, poser_feuille, pas=0.045):
    """Tige qui retombe, une feuille à chaque nœud, alternée. Rend la ligne lissée."""
    axe = smooth_path(points, pas)
    for i, p in enumerate(axe[1:], 1):
        d = p - axe[i - 1]
        poser_feuille(vert, p, math.degrees(math.atan2(d.y, d.x)) if math.hypot(d.x, d.y) > 0.004 else None, 1 if i % 2 else -1, i / len(axe))
    return axe


@piece("plante_suspendue", "Pothos suspendu", "plant", "plant", mount="ceiling", styles=["scandinave"], variants=GRES,
       tags=["plante", "suspendue", "pothos", "macramé", "retombante", "cuisine", "chambre", "salle de bain", "bohème"])
def plante_suspendue(k):
    fond = -0.62                                              # dessous du pot ; plafond à z = 0
    debut = len(k.parts)
    z = pot(k, [(0.055, 0), (0.066, 0.004), (0.088, 0.035), (0.1, 0.08), (0.1, 0.12), (0.094, 0.142)], "tint_stoneware", ep=0.007, terre=0.018, seg=36)
    vert, axes = Feuillage(k), []

    def feuille(v, p, cap, cote, t):
        a = math.degrees(math.atan2(p.y, p.x)) if cap is None else cap
        v.feuille(p, a + cote * k.rng.uniform(35, 75), k.rng.uniform(-35, 5), 0.078 - 0.028 * t, 0.058 - 0.02 * t, COEUR, "#5f9443" if t > 0.75 else "#4a8040", "#a6c873", n=5, tombe=0.8, creux=0.6)
    for i in range(11):
        a, l = math.tau * i / 11 + k.rng.uniform(-0.15, 0.15), (0.34, 0.2, 0.42, 0.14, 0.28, 0.38, 0.16, 0.3, 0.44, 0.22, 0.12)[i]
        c, s = math.cos(a), math.sin(a)
        axes.append(liane(k, vert, [(0.03 * c, 0.03 * s, z), (0.075 * c, 0.075 * s, z + 0.055), (0.112 * c, 0.112 * s, z + 0.03), (0.124 * c, 0.124 * s, z - 0.06), (0.118 * c + 0.012, 0.118 * s, z - 0.5 * l), (0.124 * c, 0.124 * s + 0.012, z - l)], feuille))
    for i in range(16):
        a, r = OR * i, 0.075 * math.sqrt((i + 1) / 16)
        p = (r * math.cos(a), r * math.sin(a), z + 0.075 - 0.02 * r / 0.075)
        axes.append([Vector((0.3 * p[0], 0.3 * p[1], z)), Vector(p)])
        vert.feuille(p, math.degrees(a) + k.rng.uniform(-30, 30), k.rng.uniform(0, 45), 0.082, 0.062, COEUR, "#4a8040", "#a6c873", n=5, tombe=0.7, creux=0.6)
    vert.poser(1.3)
    tiges(k, axes, 0.0019, "#86a457", seg=3, saut=2)
    k.group(debut, (0, 0, fond))
    cordes, noeud = [], -0.2
    for i in range(4):                                        # suspension en macramé
        a = math.radians(45 + 90 * i)
        c, s = math.cos(a), math.sin(a)
        for e in (-0.09, 0.09):
            cordes.append(smooth_path([(0.004 * c, 0.004 * s, noeud), (0.06 * math.cos(a + 0.5 * e), 0.06 * math.sin(a + 0.5 * e), noeud - 0.15), (0.1045 * math.cos(a + e), 0.1045 * math.sin(a + e), fond + 0.135), (0.1045 * math.cos(a + 0.4 * e), 0.1045 * math.sin(a + 0.4 * e), fond + 0.07), (0.062 * c, 0.062 * s, fond - 0.0035), (0.004 * c, 0.004 * s, fond - 0.012)], 0.045))
    k.strands(cordes, 0.0024, "lib_fiber", 4, color="#e9dfca")
    k.strands([[(0.0022 * math.cos(q), 0.0022 * math.sin(q), noeud + 0.004), (0.0022 * math.cos(q + 2), 0.0022 * math.sin(q + 2), -0.03)] for q in (0, 2.1, 4.2)], 0.0026, "lib_fiber", 5, color="#e9dfca")
    for zz, r in ((noeud, 0.0115), (fond - 0.012, 0.0125)):
        k.lathe([(0.004, -0.014), (r, -0.007), (r * 0.8, 0), (r, 0.007), (0.004, 0.014)], (0, 0, zz), "lib_fiber", seg=10, color="#e9dfca")
    k.strands([[(k.rng.uniform(-0.006, 0.006), k.rng.uniform(-0.006, 0.006), fond - 0.018), (k.rng.uniform(-0.02, 0.02), k.rng.uniform(-0.02, 0.02), fond - 0.12)] for _ in range(14)], 0.0019, "lib_fiber", 3, color="#e9dfca")
    k.tube([(0.0, 0, -0.034), (0.011, 0, -0.03), (0.0135, 0, -0.018), (0.004, 0, -0.008), (0, 0, 0)], 0.0022, "lib_brass", seg=6, smooth=0.005)
    k.lathe([(0, 0), (0.016, 0), (0.016, -0.003), (0.006, -0.006), (0, -0.006)], (0, 0, 0), "lib_brass", seg=18)


@piece("plante_retombante", "Lierre retombant", "plant", "plant", mount="surface", styles=["classique", "scandinave"], variants=TERRES,
       tags=["plante", "lierre", "retombante", "étagère", "commode", "cuisine", "salle de bain", "chambre"])
def plante_retombante(k):
    z = pot(k, [(0.05, 0), (0.055, 0.002), (0.071, 0.095), (0.0725, 0.098), (0.079, 0.099), (0.0805, 0.102), (0.083, 0.126), (0.0815, 0.129)], "tint_terracotta", ep=0.006, terre=0.018, seg=36)
    vert, axes = Feuillage(k), []

    def feuille(v, p, cap, cote, t):
        a = math.degrees(math.atan2(p.y, p.x)) if cap is None else cap
        long = 0.047 - 0.014 * t
        v.eventail((p.x, p.y, max(p.z, 0.013)), a + cote * k.rng.uniform(25, 70), k.rng.uniform(-14, 22) if p.z < 0.03 else k.rng.uniform(-45, -5), long, LIERRE, "#7da05c" if t > 0.8 else "#3b6a3a", "#a3c07c", centre=(0.18, 0))
    m = 17
    for i in range(m):                                        # chaque tige déborde, descend le long du pot, puis s'enroule à son pied
        a, l, tour = math.tau * i / m + k.rng.uniform(-0.12, 0.12), k.rng.uniform(0.0, 0.035), (-1 if i % 2 else 1) * k.rng.uniform(0.25, 0.75)
        c, s = math.cos(a), math.sin(a)
        ligne = [(0.025 * c, 0.025 * s, z), (0.06 * c, 0.06 * s, z + 0.045), (0.094 * c, 0.094 * s, z + 0.018), (0.104 * c, 0.104 * s, 0.055)]
        if i % 3:
            ligne += [(0.113 * c, 0.113 * s, 0.012), *(((0.122 + l * q) * math.cos(a + tour * q), (0.122 + l * q) * math.sin(a + tour * q), 0.006) for q in (0.5, 1.0))]
        axes.append(liane(k, vert, ligne, feuille, 0.026))
    for i in range(34):
        a, r = OR * i, 0.074 * math.sqrt((i + 1) / 34)
        p = (r * math.cos(a), r * math.sin(a), z + 0.04 + 0.035 * (1 - (r / 0.074) ** 2) + k.rng.uniform(-0.008, 0.01))
        axes.append([Vector((0.4 * p[0], 0.4 * p[1], z)), Vector(p)])
        vert.eventail(p, math.degrees(a) + k.rng.uniform(-40, 40), k.rng.uniform(-5, 45), 0.05, LIERRE, "#3b6a3a" if i % 4 else "#7da05c", "#a3c07c", centre=(0.18, 0))
    vert.poser(1.35)
    tiges(k, axes, 0.0014, "#7a6a4a", seg=3, saut=2)


@piece("petite_plante", "Pilea en petit pot", "plant", "plant", mount="surface", styles=["scandinave"], variants=GRES,
       tags=["plante", "pilea", "petite", "feuilles rondes", "chevet", "bureau", "étagère", "table"])
def petite_plante(k):
    z = pot(k, galbe([(0.038, 0), (0.045, 0.004), (0.054, 0.028), (0.0565, 0.055), (0.055, 0.084)], 0.014), "tint_stoneware", ep=0.005, terre=0.013, seg=36)
    vert, queues = Feuillage(k), []
    rond = [(0.42 + 0.5 * math.cos(a), 0.5 * math.sin(a)) for a in (math.tau * i / 13 for i in range(13))]
    for i in range(27):
        t, a = i / 26, OR * i
        r, h = 0.088 - 0.062 * t + k.rng.uniform(-0.008, 0.008), 0.03 + 0.105 * t ** 0.8
        c, s = math.cos(a), math.sin(a)
        d = 0.052 - 0.016 * t
        p = Vector((r * c, r * s, z + h))
        monte = -34 + 52 * t + k.rng.uniform(-8, 8)
        vert.eventail(p - Vector((c, s, 0)) * d * 0.4, math.degrees(a) + k.rng.uniform(-15, 15), monte, d, rond, "#4f8745" if t < 0.75 else "#79ad55", "#b4d08a", tombe=0.25, creux=0.28, centre=(0.4, 0), leve=-0.05)
        queues.append(smooth_path([(0.12 * r * c, 0.12 * r * s, z + 0.2 * h), (0.55 * r * c, 0.55 * r * s, z + 0.75 * h), tuple(p - Vector((c, s, 0)) * d * 0.02 - Vector((0, 0, 0.002)))], 0.02))
    vert.poser(1.25)
    tiges(k, queues, 0.0012, "#93a863", seg=3)
    k.tube([(0, 0, z - 0.004), (0.003, 0.001, z + 0.04), (0, 0, z + 0.075)], [0.0042, 0.0036, 0.0026], "lib_foliage", seg=6, color="#8d7450")


@piece("trio_plantes", "Trio de petites plantes", "plant", "plant", mount="surface", styles=["scandinave", "industriel"], variants=GRES,
       tags=["plante", "trio", "succulente", "aloe", "fougère", "étagère", "bureau", "rebord", "cuisine"])
def trio_plantes(k):
    # aloe
    debut = len(k.parts)
    z = pot(k, [(0.035, 0), (0.04, 0.002), (0.05, 0.07), (0.051, 0.078)], "tint_stoneware", ep=0.005, terre=0.01, seg=30)
    vert = Feuillage(k)
    pointu = forme((0, 0.8), (0.2, 1), (0.55, 0.72), (0.85, 0.3), (1, 0))
    for i in range(20):
        t, a = i / 19, OR * i
        vert.feuille((0.012 * math.cos(a), 0.012 * math.sin(a), z - 0.004), math.degrees(a), 24 + 60 * t, 0.098 + 0.03 * t, 0.021, pointu, "#6f9a78", "#54805f", n=5, tombe=-0.35, creux=-0.9, pointe="#a8b98a")
    vert.poser(1.35)
    k.group(debut, (-0.125, 0.012, 0))
    # echeveria
    debut = len(k.parts)
    z = pot(k, [(0.038, 0), (0.048, 0.004), (0.06, 0.025), (0.062, 0.042), (0.058, 0.055)], "tint_stoneware", ep=0.005, terre=0.008, seg=30, color="#d9d2c6")
    vert, cuillere = Feuillage(k), forme((0, 0.35), (0.35, 0.72), (0.7, 1), (0.9, 0.6), (1, 0))
    for i in range(34):
        t, a = i / 33, OR * i
        vert.feuille((0.004 * math.cos(a), 0.004 * math.sin(a), z + 0.006 + 0.016 * t), math.degrees(a), 6 + 72 * t ** 1.1, 0.058 - 0.034 * t, 0.027 - 0.011 * t, cuillere, "#9fbfa9", "#b9d2bd", n=4, tombe=-0.6, creux=-0.35, pointe="#cf9a8f")
    vert.poser(1.4)
    k.group(debut, (0.012, -0.035, 0))
    # fougère
    debut = len(k.parts)
    z = pot(k, galbe([(0.036, 0), (0.043, 0.004), (0.051, 0.035), (0.052, 0.07), (0.047, 0.098), (0.049, 0.106)], 0.022), "tint_stoneware", ep=0.005, terre=0.012, seg=28)
    vert, axes, m = Feuillage(k), [], 24
    for i in range(m):
        t, a = i / (m - 1), OR * i
        c, s, l, h = math.cos(a), math.sin(a), 0.128 - 0.075 * t, 0.05 + 0.085 * t
        axe = smooth_path([(0.008 * c, 0.008 * s, z), (0.4 * l * c, 0.4 * l * s, z + 0.85 * h), (0.8 * l * c, 0.8 * l * s, z + 0.92 * h), (1.05 * l * c, 1.05 * l * s, z + 0.5 * h)], 0.0085)
        axes.append(axe)
        for j in range(2, len(axe)):                          # pennes serrées, plus courtes vers la pointe
            q = j / (len(axe) - 1)
            for cote in (-1, 1):
                vert.losange(axe[j], math.degrees(a) + cote * (76 - 24 * q), 10 - 22 * q, 0.037 * (1 - 0.74 * q ** 1.7), 0.0125 * (1 - 0.35 * q), "#558a45" if i % 3 else "#74a655", "#96bd6c", ventre=0.3)
    vert.poser(1.4)
    tiges(k, axes, 0.0009, "#7b8f4f", seg=3, saut=5)
    k.group(debut, (0.145, 0.02, 0))


@piece("cactus", "Cactus en pot de terre", "plant", "plant", mount="surface", styles=["industriel", "scandinave"], variants=TERRES,
       tags=["plante", "cactus", "désert", "bureau", "étagère", "rebord", "chambre"])
def cactus(k):
    debut = len(k.parts)
    z = pot(k, [(0.047, 0), (0.051, 0.002), (0.066, 0.082), (0.0675, 0.085), (0.0735, 0.086), (0.075, 0.089), (0.0775, 0.112), (0.076, 0.115)], "tint_terracotta", ep=0.006, terre=0.014, seg=36)
    k.group(debut, (0, 0, 0.0085))
    soucoupe(k, 0.062, "tint_terracotta")
    z += 0.0085
    galets = k.rng
    for _ in range(26):                                       # gravillons
        a, r, g = galets.uniform(0, 6.28), 0.062 * math.sqrt(galets.uniform(0.15, 1)), galets.uniform(0.0035, 0.0062)
        k.sphere(g, (r * math.cos(a), r * math.sin(a), z - 0.0035), "lib_gravel", scale=(1.2, 1, 0.7), sub=1, rot=(0, 0, galets.uniform(0, 180)))
    aiguilles, cotes = [], 10

    def colonne(axe, rayon, vert="#4f7f55"):
        """Fût côtelé le long d'une ligne, dôme au bout, aiguilles en étoile sur chaque arête."""
        pts = smooth_path(axe, 0.017)
        n, rangs, tons = len(pts) - 1, [], []
        for i, p in enumerate(pts):
            t = (pts[min(n, i + 1)] - pts[max(0, i - 1)]).normalized()
            u = t.cross(Vector((0, 1, 0))).normalized()
            v = t.cross(u)
            reste = (n - i) * 0.017
            r = rayon * (0.86 + 0.14 * min(1, i / 3)) * (math.sqrt(max(0.0, 1 - (1 - reste / (1.3 * rayon)) ** 2)) if reste < 1.3 * rayon else 1)
            r = max(r, 0.0016)
            rang = []
            for j in range(cotes * 3):
                a = math.tau * j / (cotes * 3)
                q = r * (1 if j % 3 == 0 else 0.835)
                rang.append(p + (u * math.cos(a) + v * math.sin(a)) * q)
                if j % 3 == 0 and i % 2 == 1 and i < n - 1:
                    d = (u * math.cos(a) + v * math.sin(a))
                    lat = t.cross(d)
                    for e, f in ((0.9, 0.15), (-0.8, 0.35), (0.05, 1.0)):
                        aiguilles.append([p + d * (q - 0.0008), p + d * (q + 0.009) + lat * 0.0065 * e + t * 0.0065 * f])
            rangs.append(rang)
        o = k.loft(rangs, "lib_foliage", soft=True)
        cre, sombre = linear("#8db07f"), linear(vert)
        crete = {o.data.vertices[i * cotes * 3 + j].index for i in range(n + 1) for j in range(0, cotes * 3, 3)}
        for loop, d in zip(o.data.loops, o.data.attributes["tone"].data):
            d.color = (*(cre if loop.vertex_index in crete else sombre), 1)
        eclaircir(o, 1.25)
        return pts[-1]
    haut = colonne([(0, 0, z - 0.006), (0.002, 0, z + 0.12), (0, 0, z + 0.235)], 0.034)
    colonne([(0.026, 0.002, z + 0.085), (0.056, 0.004, z + 0.092), (0.069, 0.005, z + 0.12), (0.07, 0.005, z + 0.175)], 0.0185)
    colonne([(-0.026, -0.003, z + 0.115), (-0.05, -0.006, z + 0.12), (-0.061, -0.007, z + 0.145), (-0.061, -0.007, z + 0.18)], 0.0165)
    k.strands(aiguilles, (0.00055, 0.0002), "lib_foliage", 3, color="#eadfc0")
    fleur = Feuillage(k)
    for i in range(14):
        t = i / 13
        fleur.feuille(haut + Vector((0, 0, -0.002)), math.degrees(OR * i), 28 + 45 * t, 0.024 - 0.005 * t, 0.0105, OVALE, "#d9708a", "#f0b3bd", n=3, tombe=-0.5, creux=0.4)
    fleur.poser(1.3, "lib_petal")
    k.sphere(0.0036, tuple(haut + Vector((0, 0, 0.0035))), "lib_petal", sub=1, color="#f2cf6a")


@piece("bouquet_sec", "Bouquet séché dans un vase", "plant", "plant", mount="surface", styles=["scandinave", "classique"], variants=[GRES[0], GRES[1], ("sable", "Sable", "#cbb596"), GRES[3]],
       tags=["bouquet", "fleurs séchées", "pampa", "blé", "vase", "console", "commode", "salon", "chambre"])
def bouquet_sec(k):
    k.lathe([(0, 0), *galbe([(0.045, 0), (0.052, 0.005), (0.069, 0.04), (0.076, 0.085), (0.069, 0.13), (0.047, 0.168), (0.03, 0.192), (0.0265, 0.215), (0.031, 0.232)], 0.018), (0.029, 0.2335), (0.0225, 0.215), (0.026, 0.19), (0.02, 0.16), (0, 0.16)], (0, 0, 0), "tint_stoneware", seg=36)
    z, axes, sec = 0.2, [], Feuillage(k)
    ble, barbe, creme, ivoire = linear("#cfa65c"), linear("#e0c388"), linear("#dcc9a4"), linear("#f3e8d0")
    for i in range(7):                                        # plumeaux de pampa
        a, t = OR * i + 0.3, i / 6
        c, s = math.cos(a), math.sin(a)
        l, h = 0.17 - 0.12 * t, 0.42 + 0.12 * t + k.rng.uniform(-0.02, 0.02)
        axe = smooth_path([(0.006 * c, 0.006 * s, z - 0.03), (0.25 * l * c, 0.25 * l * s, z + 0.45 * h), (0.75 * l * c, 0.75 * l * s, z + 0.85 * h), (1.25 * l * c, 1.25 * l * s, z + h)], 0.02)
        axes.append(axe)
        n = len(axe) - 1
        debut = int(0.5 * n)
        for q in range(debut, n + 1):
            f = (q - debut) / (n - debut)
            gros = 0.036 * math.sin(math.pi * (0.12 + 0.83 * f)) ** 0.7
            d = (axe[min(n, q + 1)] - axe[q - 1]).normalized()
            for _ in range(20):
                b = Vector((k.rng.gauss(0, 1), k.rng.gauss(0, 1), k.rng.gauss(0, 1)))
                b = (b - d * b.dot(d)).normalized()
                p = axe[q] + d * k.rng.uniform(-0.01, 0.01) + b * gros * k.rng.uniform(0, 0.3)
                sec.brin(p, p + b * gros * k.rng.uniform(0.55, 0.95) + d * 0.036 - Vector((0, 0, k.rng.uniform(0, 0.014))), 0.0058, creme, ivoire)
    for i in range(6):                                        # épis de blé
        a, t = OR * i + 2.0, i / 5
        c, s, l, h = math.cos(a), math.sin(a), 0.16 - 0.06 * t, 0.27 + 0.1 * t
        axe = smooth_path([(0.004 * c, 0.004 * s, z - 0.03), (0.4 * l * c, 0.4 * l * s, z + 0.6 * h), (l * c, l * s, z + h)], 0.02)
        axes.append(axe)
        d = (axe[-1] - axe[-2]).normalized()
        cote = d.cross(Vector((0, 0, 1))).normalized()
        for j in range(9):                                    # grains en chevrons, sur deux plans croisés, et leurs barbes
            for e, u in ((-1, cote), (1, cote), (-1, d.cross(cote)), (1, d.cross(cote))):
                p = axe[-1] + d * 0.0085 * j
                sec.brin(p, p + d * 0.02 + u * e * 0.0065, 0.0085, ble)
                sec.brin(p + d * 0.016 + u * e * 0.005, p + d * 0.056 + u * e * 0.014, 0.0014, barbe)
    disque = [(0.5 + 0.5 * math.cos(q), 0.42 * math.sin(q)) for q in (math.tau * j / 10 for j in range(10))]
    for i in range(5):                                        # monnaie-du-pape
        a = OR * i + 1.1
        c, s, l, h = math.cos(a), math.sin(a), 0.11 + 0.03 * (i % 2), 0.3 + 0.035 * i
        axe = smooth_path([(0.004 * c, 0.004 * s, z - 0.03), (0.35 * l * c, 0.35 * l * s, z + 0.55 * h), (l * c, l * s, z + h)], 0.025)
        axes.append(axe)
        for j in range(len(axe) // 2, len(axe)):
            sec.eventail(axe[j], math.degrees(a) + (70 if j % 2 else -70) + k.rng.uniform(-25, 25), k.rng.uniform(-10, 50), 0.034, disque, "#e8dfc8", "#d6c9aa", creux=0.1, tombe=0.1, centre=(0.5, 0))
    sec.poser(1.5, "lib_petal")
    tiges(k, axes, 0.0013, "#b99c68", seg=3, saut=4, mat="lib_petal")


@piece("bonsai", "Bonsaï en coupe", "plant", "plant", mount="surface", styles=["scandinave", "classique"], variants=[("bleu", "Bleu ardoise", "#4f6474"), ("terre", "Terre brune", "#7a5241"), ("celadon", "Céladon", "#a3b5a0"), ("noir", "Noir mat", "#38393a")],
       tags=["plante", "bonsaï", "arbre miniature", "japonais", "bureau", "console", "salon"])
def bonsai(k):
    from kit import rounded_rect
    tour = [rounded_rect(w, d, c, 5) for w, d, c in ((0.215, 0.145, 0.03), (0.222, 0.152, 0.033), (0.25, 0.178, 0.04), (0.262, 0.19, 0.042), (0.262, 0.19, 0.042), (0.246, 0.174, 0.036), (0.242, 0.17, 0.035))]
    k.loft([[(x, y, z) for x, y in t] for t, z in zip(tour, (0.012, 0.0125, 0.045, 0.047, 0.0545, 0.0545, 0.046))], "tint_stoneware", caps=(True, False))
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((0.034, 0.024, 0.016), (sx * 0.078, sy * 0.048, 0), "tint_stoneware", r=0.004)
    dessus = [[(0.985 * q * x, 0.985 * q * y, z) for x, y in tour[-1]] for q, z in ((1.0, 0.047), (0.82, 0.0535), (0.6, 0.057), (0.36, 0.061), (0.12, 0.064))]
    eclaircir(k.rumple(k.loft(dessus, "lib_fiber", caps=(False, True), color="#7d9350", soft=True), 0.003, 0.04), 1.2)      # mousse
    for x, y, r in ((0.072, -0.034, 0.0135), (0.094, -0.022, 0.0085), (-0.082, 0.036, 0.0105)):
        k.sphere(r, (x, y, 0.051), "lib_gravel", scale=(1.25, 0.95, 0.75), sub=2, rot=(8, -6, 700 * x))
    z = 0.058
    axe = smooth_path([(-0.03, 0.0, z - 0.012), (-0.016, 0.004, z + 0.035), (0.026, -0.004, z + 0.075), (0.012, 0.004, z + 0.12), (-0.022, 0.0, z + 0.155), (-0.012, 0.0, z + 0.2)], 0.014)
    tronc(k, axe, 0.0165, 0.005, seg=9, mat="lib_bark", noeuds=0.0011)
    racines = [[(-0.03 + 0.012 * c, 0.012 * s, z + 0.004), (-0.03 + 0.03 * c, 0.027 * s, z + 0.002), (-0.03 + 0.05 * c, 0.042 * s, z - 0.006)] for c, s in ((math.cos(a), math.sin(a)) for a in (0.4, 1.7, 2.9, 4.1, 5.3))]
    eclaircir(k.strands(racines, (0.0065, 0.002), "lib_bark", 6), 1.3)
    vert, branches = Feuillage(k), []
    for i0, x, y, h, rx, ry, rz in ((0.45, 0.095, -0.012, 0.115, 0.054, 0.045, 0.02), (0.62, -0.09, 0.012, 0.15, 0.052, 0.044, 0.02), (0.72, 0.045, 0.045, 0.178, 0.045, 0.039, 0.018), (0.85, 0.06, -0.03, 0.2, 0.041, 0.036, 0.017), (1.0, -0.016, 0.0, 0.24, 0.053, 0.046, 0.028)):
        p, c = axe[int(i0 * (len(axe) - 1))], Vector((x, y, z + h))
        branches.append(smooth_path([p, (p + c) / 2 + Vector((0, 0, 0.004)), c + Vector((0, 0, -0.3 * rz))], 0.025))
        k.sphere(1, tuple(c - Vector((0, 0, 0.55 * rz))), "lib_foliage", scale=(0.86 * rx, 0.86 * ry, 0.72 * rz), sub=2, color="#3f6636")   # cœur sombre du coussin
        m = 225 if rx > 0.05 else 165
        for i in range(m):                                    # petites feuilles couchées sur le coussin, relevées au bord
            q = 1 - 1.4 * (i + 0.5) / m
            a, r = OR * i, math.sqrt(max(0.0, 1 - q * q))
            pt = c + Vector((r * math.cos(a) * rx, r * math.sin(a) * ry, q * rz * (1 if q > 0 else 0.5)))
            neuf = k.rng.random() < 0.3
            vert.losange(pt, math.degrees(a) + k.rng.uniform(-70, 70), k.rng.uniform(-8, 38), k.rng.uniform(0.015, 0.02), 0.0125, "#86ab55" if neuf else "#54823f", "#a5c26f" if neuf else "#769c58")
    vert.poser(1.45)
    eclaircir(k.strands(branches, (0.0046, 0.0022), "lib_bark", 5), 1.3)
