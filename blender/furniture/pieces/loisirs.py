"""Jeux : baby-foot, billard, fléchettes, échecs, boîtes de jeux, puzzle, borne d'arcade, console, table de poker.

Avant vers -Y. Le puzzle suit la découpe de loisirs_textures.py, qui dessine aussi son image. Le sport est dans loisirs_sport.py, la
musique et la création dans loisirs_musique.py.
"""
import math

import bmesh
from mathutils import Matrix, Vector

from kit import at_z, bm_holes, linear, piece, rounded_rect
from pieces.bains import pastilles
from pieces.deco import moulure
from pieces.enfant import bariole, boule
from pieces.loisirs_textures import COLONNES, RANGEES, contour_piece, contours
from pieces.rangements import BOIS
from pieces.salon import semis
from pieces.tableaux import image                          # les grandes images (jungle…) y sont déclarées
from pieces.technique import vers

DRAPS = [("vert", "Vert", "#2f6b4d"), ("bleu", "Bleu", "#2f5b80"), ("bordeaux", "Bordeaux", "#7f2d37"), ("gris", "Gris ardoise", "#5f6468")]
IVOIRE, BRIQUE, OCRE, NUIT, SAPIN, ENCRE = "#f2ecdc", "#a83a30", "#dba63f", "#2c4f78", "#2f6b4d", "#232427"


# --------------------------------------------------------------------------- formes communes aux loisirs

def adoucir(points, r: float, n: int = 4) -> list[tuple[float, float]]:
    """Contour aux angles arrondis : points (x, y), ou (x, y, rayon) pour un angle à part."""
    out = []
    for i, p in enumerate(points):
        a, b, c = Vector(points[i - 1][:2]), Vector(p[:2]), Vector(points[(i + 1) % len(points)][:2])
        q = min(p[2] if len(p) > 2 else r, 0.49 * (a - b).length, 0.49 * (c - b).length)
        if q < 1e-4:
            out.append(tuple(b))
            continue
        s, t = b + (a - b).normalized() * q, b + (c - b).normalized() * q
        out += [tuple(s * (1 - w) ** 2 + b * 2 * w * (1 - w) + t * w * w) for w in (j / n for j in range(n + 1))]
    return out


def aplats(k, formes, at, rot=(0, 0, 0), mat="lib_accent"):
    """Décor imprimé : polygones [(contour (x, y), couleur[, rang]), …] tournés vers +Z, en une seule pièce, à poser un demi-millimètre au-dessus du
    support ; chaque rang passe un demi-millimètre devant le précédent."""
    bm = bmesh.new()
    for contour, _, *rang in formes:
        f = bm.faces.new([bm.verts.new((x, y, 0.0005 * sum(rang))) for x, y in contour])
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    o = k.add(bm, mat, at, rot)
    tons = o.data.attributes["tone"].data
    for face, (_, couleur, *_) in zip(o.data.polygons, formes):
        for i in face.loop_indices:
            tons[i].color = (*linear(couleur or "#ffffff"), 1)
    return o


def rond(x: float, y: float, r: float, n: int = 12, tour: float = 0.0) -> list[tuple[float, float]]:
    return [(x + r * math.cos(tour + math.tau * i / n), y + r * math.sin(tour + math.tau * i / n)) for i in range(n)]


def pave(x0: float, y0: float, x1: float, y1: float) -> list[tuple[float, float]]:
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def pivote(o, degres: float, axe: str, at=(0, 0, 0)):
    """Tourne une pièce déjà posée autour d'un axe du repère, puis la déplace de `at`."""
    o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(degres), 4, axe) @ o.matrix_world
    return o


# --------------------------------------------------------------------------- baby-foot

BARRES = [(1, 1), (2, 1), (3, -1), (5, 1), (5, -1), (3, 1), (2, -1), (1, -1)]    # joueurs par barre, de gauche à droite ; +1 = les rouges, tournés vers +X
ECARTS = {1: 0.0, 2: 0.24, 3: 0.185, 5: 0.118}


def joueur(k, x, y, z, sens, penche):
    """Joueur enfilé sur sa barre en (x, y, z) : pieds joints, maillot de son équipe."""
    maillot, bas, short = (BRIQUE, BRIQUE, IVOIRE) if sens > 0 else (NUIT, IVOIRE, NUIT)
    tranches = ((0.003, 0.0108, 0.0115, -0.071), (0.002, 0.0096, 0.0115, -0.052), (0, 0.0062, 0.0085, -0.043), (0, 0.0094, 0.0124, -0.022), (0, 0.0088, 0.0118, -0.006),
                (0, 0.0108, 0.016, 0.009), (0, 0.0078, 0.0125, 0.0165), (0, 0.0046, 0.005, 0.0195), (0.0008, 0.0086, 0.0078, 0.0262), (0.0002, 0.0078, 0.0072, 0.034))
    tours = [[(c + a * math.cos(math.tau * i / 7), b * math.sin(math.tau * i / 7), h) for i in range(7)] for c, a, b, h in tranches]
    o = k.loft([*tours, [(0, 0, 0.0395)]], "lib_accent", (x, y, z), rot=(0, penche, 0 if sens > 0 else 180), soft=True)
    tons = ((-0.05, "#2b2a2b"), (-0.025, bas), (-0.008, short), (0.0155, maillot), (0.033, "#d8a482"), (1, "#3d2b22"))
    bariole(k, o, lambda a, b, h: next(c for seuil, c in tons if h < seuil))


@piece("babyfoot", "Baby-foot de bistrot", "leisure", "toy", variants=BOIS, styles=["retro", "industriel", "classique"], budget=8000,
       tags=["baby-foot", "babyfoot", "foot de table", "jeu", "café", "bistrot", "salle de jeux", "salon", "garage"])
def babyfoot(k):
    b, l, p, ep, bas, sol, axe = "tint_oak", 1.45, 0.75, 0.024, 0.6, 0.788, 0.86
    for s in (-1, 1):
        k.box((l, ep, 0.284), (0, s * (p - ep) / 2, bas), b, r=0.003, seg=1)
        k.box((l + 0.01, 0.034, 0.018), (0, s * (p / 2 - 0.012), 0.882), b, r=0.006)                 # main courante
        k.box((ep, p - 2 * ep - 0.002, 0.284), (s * (l - ep) / 2, 0, bas), b, r=0.002, seg=1)
        k.box((0.154, 0.689, 0.018), (s * 0.653, 0, 0.8815), b, r=0.004, seg=1, grain=1)             # dessus du fronton
        for y, w, z in ((-0.2255, 0.251, sol), (0.2255, 0.251, sol), (0, 0.2, sol + 0.078)):         # mur du but
            k.box((0.018, w, 0.882 - z), (s * 0.594, y, z), b, r=0, grain=1)
        k.box((0.1, 0.24, 0.086), (s * 0.654, 0, sol - 0.004), "lib_plastic_dark", r=0)
        k.box((0.006, 0.2, 0.05), (s * (l / 2 + 0.0005), 0, 0.655), "lib_plastic_dark", r=0.002, seg=1)   # retour des balles et sa gouttière
        k.box((0.034, 0.23, 0.014), (s * (l / 2 + 0.012), 0, 0.64), b, r=0.004, seg=1, grain=1)
        for y in (-1, 1):
            k.loft([at_z(rounded_rect(a, a, 0.009, 2), z, s * x, y * q) for a, z, x, q in ((0.05, 0.03, 0.695, 0.34), (0.054, 0.036, 0.6945, 0.3395), (0.086, 0.606, 0.676, 0.324), (0.086, 0.611, 0.676, 0.324))], b, grain=2)
            k.lathe([(0.026, 0), (0.028, 0.003), (0.028, 0.009), (0.017, 0.013), (0.017, 0.031)], (s * 0.695, y * 0.34, 0), "lib_chrome", 10)
        k.tube([(s * 0.655, -0.155, 0.922), (s * 0.655, 0.155, 0.922)], 0.003, "lib_chrome", seg=6)  # boulier des scores
        score = k.rng.randint(3, 7)
        for y in (-0.155, 0.155):
            k.box((0.018, 0.008, 0.032), (s * 0.655, y, 0.8985), "lib_chrome", r=0.003, seg=1)
        for j in range(10):
            k.lathe([(0.0032, 0), (0.0092, 0.0015), (0.0092, 0.0135), (0.0032, 0.015)], (s * 0.655, -0.147 + 0.0157 * j + (0.121 if j >= score else 0.0), 0.922), "lib_accent", 6, rot=(-90, 0, 0), color=BRIQUE if s < 0 else NUIT)
    k.box((l - 2 * ep, p - 2 * ep, 0.012), (0, 0, bas + 0.01), b, r=0)
    k.box((1.17, p - 2 * ep, 0.012), (0, 0, sol - 0.012), "lib_accent", r=0, color="#4d7f5f")
    trait, lignes = "#e4e3d2", [pave(-0.003, -0.35, 0.003, 0.35), rond(-0.0001, 0, 0.011)]
    for s in (-1, 1):
        for x, y in ((0.4, 0.19), (0.5, 0.115)):                                                      # surfaces de réparation
            lignes += [pave(s * x - 0.0025, -y, s * x + 0.0025, y), *(pave(s * x, q * y - 0.0025, s * 0.584, q * y + 0.0025) for q in (-1, 1))]
    aplats(k, [(c, trait) for c in lignes], (0, 0, sol + 0.001))
    k.ring(0.092, 0.097, (0, 0, sol + 0.001), "lib_accent", 36, trait)
    k.sphere(0.0172, (0.115, -0.13, sol), "lib_accent", sub=2, color="#f4f0e4")
    for i, (n, sens) in enumerate(BARRES):
        x, c, g = -0.525 + 0.15 * i, -sens, k.rng.uniform(-0.03, 0.03)                                # c = côté de la poignée, g = barre plus ou moins tirée
        dehors = p / 2 + 0.045 + g
        k.tube([(x, c * (dehors + 0.02), axe), (x, -c * (p / 2 - 0.012), axe)], 0.008, "lib_chrome", seg=8)
        k.lathe([(0.0095, 0), (0.0145, 0.003), (0.0165, 0.03), (0.0145, 0.078), (0.0165, 0.114), (0.013, 0.126), (0, 0.128)], (x, c * dehors, axe), "lib_oak", 9, rot=(-90 * c, 0, 0), color="#e8c9a0")
        for s in (-1, 1):
            k.lathe([(0.019, 0), (0.019, 0.003), (0.0125, 0.0065), (0.0082, 0.0065)], (x, s * p / 2, axe), "lib_chrome", 8, rot=(-90 * s, 0, 0))
            k.lathe([(0.0135, 0), (0.0135, 0.013), (0.0082, 0.013)], (x, s * (p / 2 - ep), axe), "lib_plastic_dark", 8, rot=(90 * s, 0, 0))
        penche = k.rng.uniform(-24, 24)
        for j in range(n):
            joueur(k, x, c * g + ECARTS[n] * (j - (n - 1) / 2), axe, sens, penche)


# --------------------------------------------------------------------------- billard

BILLES = ("#e2b13a", NUIT, "#b8362c", "#5c4a84", "#d9742e", SAPIN, "#7a2b2e", ENCRE)


def blouses(a: float, b: float, coin, cote, dehors: bool, n: int = 7) -> list[tuple[float, float]]:
    """Rectangle ±a × ±b, sens trigo, dont le bord contourne les six blouses par l'extérieur (bois) ou par l'intérieur (drap). coin = (x, y, rayon), cote = (y, rayon)."""
    (cx, cy, r), (my, m) = coin, cote
    u, v, w = math.sqrt(r * r - (a - cx) ** 2), math.sqrt(r * r - (b - cy) ** 2), math.sqrt(m * m - (b - my) ** 2)

    def arc(x, y, rayon, p, q):
        t0, t1 = (math.atan2(e[1] - y, e[0] - x) for e in (p, q))
        t1 += math.tau if t1 <= t0 else 0
        t1 -= 0 if dehors else math.tau
        return [(x + rayon * math.cos(t0 + (t1 - t0) * i / n), y + rayon * math.sin(t0 + (t1 - t0) * i / n)) for i in range(n + 1)]
    return [*arc(cx, cy, r, (a, cy - u), (cx - v, b)), *arc(0, my, m, (w, b), (-w, b)), *arc(-cx, cy, r, (v - cx, b), (-a, cy - u)),
            *arc(-cx, -cy, r, (-a, u - cy), (v - cx, -b)), *arc(0, -my, m, (-w, -b), (w, -b)), *arc(cx, -cy, r, (cx - v, -b), (a, u - cy))]


def queue(k, talon, procede):
    """Queue de billard, du talon au procédé : fût sombre, flèche claire, virole blanche."""
    a, b = Vector(talon), Vector(procede)

    def troncon(t0, t1, r0, r1, mat, color=None):
        k.tube([a.lerp(b, t0), a.lerp(b, t1)], [r0, r1], mat, seg=8, color=color)
    troncon(0, 0.012, 0.0125, 0.0148, "lib_plastic_dark")
    troncon(0.012, 0.21, 0.0148, 0.0128, "lib_walnut")
    troncon(0.21, 0.4, 0.0131, 0.0116, "lib_plastic_dark")
    troncon(0.4, 0.5, 0.0116, 0.0108, "lib_walnut")
    troncon(0.5, 0.978, 0.0108, 0.0062, "lib_pine")
    troncon(0.978, 0.994, 0.0063, 0.0062, "lib_ceramic")
    troncon(0.994, 1, 0.0062, 0.005, "lib_ceramic", NUIT)


def billes_en_place(k, bed: float):
    """Quinze billes serrées dans leur triangle de bois, la blanche en face."""
    r = 0.0286
    ordre = [0, 8, 1, 9, 7, 2, 3, 10, 4, 11, 12, 5, 13, 6, 14]
    places = [(0.36 + i * 0.0497, (j - i / 2) * 0.0574) for i in range(5) for j in range(i + 1)] + [(-0.45, 0.05)]
    for (x, y), n in zip(places, [*ordre, None]):
        couleur = IVOIRE if n is None else BILLES[n % 8]
        o = boule(k, r, (x, y, bed + r), "lib_ceramic", seg=11, n=6, rot=tuple(k.rng.uniform(-90, 90) for _ in range(3)), color=couleur)
        if n is not None and n > 7:
            bariole(k, o, lambda a, b, c, t=couleur: t if abs(c) < 0.5 * r else IVOIRE)
    sommets = [Vector((places[i][0], places[i][1])) for i in (0, 14, 10)]

    def triangle(e):
        """Contour à la distance e des centres des trois billes de coin."""
        return [(v.x + e * math.cos(t), v.y + e * math.sin(t)) for v, t0 in zip(sommets, (120, 0, -120)) for t in (math.radians(t0 + 30 * i) for i in range(5))]
    k.holes(triangle(0.0425), [triangle(0.0308)], 0.034, (0, 0, bed + 0.0006), "lib_walnut", r=0.0025)


@piece("billard_210", "Billard à six blouses", "leisure", "toy", variants=DRAPS, styles=["classique", "retro", "industriel"],
       tags=["billard", "table de billard", "pool", "queue", "billes", "jeu", "salle de jeux", "salon", "sous-sol"])
def billard_210(k):
    bois, drap, bed, haut = "lib_walnut", "tint_velvet", 0.762, 0.8
    A, B, a, b, coin, cote = 1.05, 0.6, 0.95, 0.5, (0.93, 0.48, 0.062), (0.515, 0.055)
    # bandes de bois : le contour des blouses, coupé aux six joints ; coins en laiton
    tour = blouses(a, b, coin, cote, True)
    x1, y1, m = max(x for x, y in tour if abs(y - b) < 1e-6 and x < cote[1] * 4 + 1 and x < 0.9), coin[1] - math.sqrt(coin[2] ** 2 - (a - coin[0]) ** 2), 8
    for s in (-1, 1):
        milieu = [(x, s * y) for x, y in tour[m:2 * m]]                                               # arc de la blouse du milieu
        k.prism([(-x1 + 0.0008, s * B), (x1 - 0.0008, s * B), (x1 - 0.0008, s * b), *milieu, (-x1 + 0.0008, s * b)], 0.046, (0, 0, haut - 0.046), bois, r=0.004)
        k.prism([(s * a, -y1 + 0.0008), (s * A, -y1 + 0.0008), (s * A, y1 - 0.0008), (s * a, y1 - 0.0008)], 0.046, (0, 0, haut - 0.046), bois, r=0.004)
        for q in (-1, 1):
            angle = [(A - 0.07 + 0.07 * math.cos(t), B - 0.07 + 0.07 * math.sin(t)) for t in (math.pi / 2 * i / 5 for i in range(6))]
            k.prism([(s * x, q * y) for x, y in [(a, y1), (A, y1), *angle, (x1, B), (x1, b), *tour[:m][::-1][1:-1]]], 0.049, (0, 0, haut - 0.047), "lib_brass", r=0.004)
    k.prism(blouses(a + 0.004, b + 0.004, (0.93, 0.48, 0.06), (0.515, 0.053), False), 0.025, (0, 0, bed - 0.025), drap, r=0)
    # bandes de drap : nez arrondi, bouts en biais devant les blouses
    section = [(-0.002, bed - 0.002), (-0.002, haut - 0.003), (0.03, haut - 0.0022), (0.045, haut - 0.004), (0.05, haut - 0.0075), (0.047, haut - 0.013), (0.031, bed - 0.002)]
    w = math.sqrt(cote[1] ** 2 - (b - cote[0]) ** 2)
    for s in (-1, 1):
        for q in (-1, 1):
            k.loft([[(q * x, s * (b - e), z) for (e, z), x in zip(section, xs)] for xs in ([w + 0.004 + 0.3 * e for e, _ in section], [x1 - 0.004 - 0.95 * e for e, _ in section])], drap)
        k.loft([[(s * (a - e), q * (y1 - 0.004 - 0.95 * e), z) for e, z in section] for q in (-1, 1)], drap)
    # blouses : fond de cuir noir, bourrelet du côté du bois
    for x, y, r, t in [(sx * coin[0], sy * coin[1], coin[2], 118) for sx in (-1, 1) for sy in (-1, 1)] + [(0, sy * cote[0], cote[1], 100) for sy in (-1, 1)]:
        c = math.degrees(math.atan2(y, x)) if x else 90 * y / abs(y)
        ux, uy = math.cos(math.radians(c)), math.sin(math.radians(c))
        k.loft([at_z(rond(x - e * ux, y - e * uy, q, 11), z) for q, e, z in ((r - 0.003, 0, bed - 0.001), (r - 0.008, 0.022, bed - 0.05), (r - 0.025, 0.036, bed - 0.085))] + [[(x - 0.036 * ux, y - 0.036 * uy, bed - 0.092)]],
               "lib_plastic_dark", caps=(False, False))
        arc = [math.radians(c + t * (2 * i / 9 - 1)) for i in range(10)]
        k.sheet([[(x + (r - 0.0008) * math.cos(t), y + (r - 0.0008) * math.sin(t), z) for t in arc] for z in (bed - 0.004, haut - 0.001)], "lib_plastic_dark", thick=0.004)
    # caisse évasée et pieds
    k.loft([at_z(rounded_rect(x, y, 0.02, 2), z) for x, y, z in ((1.86, 0.96, 0.6), (1.872, 0.972, 0.604), (2.02, 1.12, 0.75), (2.02, 1.12, 0.7545))], bois, caps=(True, False))   # ouverte : on voit le fond des blouses
    k.loft([at_z(rounded_rect(x, y, 0.02, 2), z) for x, y, z in ((1.878, 0.978, 0.596), (1.892, 0.992, 0.6), (1.899, 0.999, 0.612), (1.892, 0.992, 0.62))], "lib_brass", caps=(False, False))
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.loft([at_z(rounded_rect(q, q, 0.014, 2), z, sx * 0.83, sy * 0.38) for q, z in ((0.078, 0.045), (0.082, 0.05), (0.112, 0.46), (0.112, 0.47), (0.128, 0.478), (0.128, 0.5), (0.118, 0.508), (0.126, 0.602))], bois, grain=2)
            k.loft([at_z(rounded_rect(q, q, 0.016, 2), z, sx * 0.83, sy * 0.38) for q, z in ((0.078, 0), (0.083, 0.004), (0.085, 0.047), (0.081, 0.05))], "lib_brass")
    mouche = [(0.0062, 0), (0, 0.0035), (-0.0062, 0), (0, -0.0035)]
    reperes = [(sx * q, sy * 0.551, 0) for q in (0.225, 0.45, 0.675) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 1.001, q, 1) for q in (-0.225, 0, 0.225) for sx in (-1, 1)]
    aplats(k, [([(x + (v if t else u), y + (u if t else v)) for u, v in mouche], IVOIRE) for x, y, t in reperes], (0, 0, haut + 0.001), mat="lib_ceramic")
    billes_en_place(k, bed)
    queue(k, (-0.86, -0.27, bed + 0.0149), (0.56, -0.375, bed + 0.0063))
    queue(k, (-0.8, -0.17, bed + 0.0149), (0.62, -0.31, bed + 0.0063))
    k.box((0.022, 0.022, 0.021), (-0.33, -0.553, haut), "lib_ceramic", r=0.002, seg=1, rot=(0, 0, 24), color="#3f7196")


# --------------------------------------------------------------------------- fléchettes

def flechette(k, pointe, sens, roulis, couleur):
    """Fléchette plantée en `pointe`, l'empennage du côté `sens`."""
    debut = len(k.parts)
    k.lathe([(0.0011, -0.008), (0.0012, 0.024), (0.0034, 0.031), (0.0036, 0.036), (0.0031, 0.044), (0.0036, 0.052), (0.0036, 0.07), (0.0026, 0.079)], (0, 0, 0), "lib_brass", 8)
    k.lathe([(0.0024, 0.079), (0.0019, 0.09), (0.0024, 0.118), (0, 0.122)], (0, 0, 0), "lib_accent", 7, color=ENCRE)
    aile = [(0, 0.104), (0.006, 0.107), (0.0185, 0.121), (0.0185, 0.141), (0.013, 0.149), (0, 0.147)]
    for q in (0, 90):
        k.prism(aile + [(-x, z) for x, z in aile[-2:0:-1]], 0.0008, (0, 0.0004, 0), "lib_accent", r=0, rot=(90, 0, 0), color=couleur)
        pivote(k.parts[-1], q + roulis, "Z")
    k.group(debut, pointe, vers(sens))


@piece("flechettes", "Cible de fléchettes encadrée", "leisure", "toy", mount="wall", mount_height=1.38, variants=BOIS, styles=["retro", "industriel", "classique"],
       tags=["fléchettes", "cible", "darts", "jeu", "pub", "bar", "mur", "salle de jeux", "garage", "bureau"])
def flechettes(k):
    c, zc, fond = 0.7, 0.35, -0.014
    moulure(k, c, c, [(0, 0), (0, 0.043), (0.003, 0.046), (0.019, 0.046), (0.022, 0.043), (0.022, 0.012)], "tint_oak")
    k.box((c - 0.03, 0.012, c - 0.03), (0, -0.008, 0.015), "lib_cardboard", r=0)                      # liège
    seg = 40
    rayons = [(0.2235, 0), (0.2255, 0.002), (0.2255, 0.034), (0.2235, 0.0365), (0.17, 0.0365), (0.162, 0.0365), (0.107, 0.0365), (0.099, 0.0365), (0.0159, 0.0365), (0.0064, 0.0365)]
    o = k.loft([at_z(rond(0, 0, r, seg), z) for r, z in rayons] + [[(0, 0, 0.0365)]], "lib_accent", (0, fond, zc), rot=(90, 0, 0))

    def ton(x, y, z):
        r, pair = math.hypot(x, y), int((math.degrees(math.atan2(y, x)) - 81) % 360 // 18) % 2 == 0
        if r > 0.169 or z < 0.036:
            return ENCRE
        if r < 0.005:
            return "#b03a32"
        if r < 0.0159 or 0.0985 < r < 0.107 or r > 0.1615:
            return "#2f7350" if r < 0.0159 or not pair else "#b03a32"
        return "#26272a" if pair else "#e7d8b2"
    bariole(k, o, ton)
    y = fond - 0.0372
    for r in (0.0064, 0.0159, 0.099, 0.107, 0.162, 0.17):                                             # fils de la cible
        k.ring(r - 0.0006, r + 0.0006, (0, y, zc), "lib_steel", seg if r > 0.05 else 14, rot=(90, 0, 0))
    k.strands([[(q * math.cos(t), y, zc + q * math.sin(t)) for q in (0.0159, 0.172)] for t in (math.radians(9 + 18 * i) for i in range(20))], 0.0006, "lib_steel", seg=3)
    k.tube([(0.2 * math.cos(t), y - 0.001, zc + 0.2 * math.sin(t)) for t in (math.tau * i / seg for i in range(seg))], 0.0012, "lib_steel", seg=4, closed=True)
    k.strands([[(q * math.cos(t), y - 0.001, zc + q * math.sin(t)) for q in (0.19, 0.21)] for t in (math.radians(18 * i) for i in range(20))], 0.0011, "lib_steel", seg=4)
    for x, z, dx, dz, roulis, couleur in ((0.006, 0.103, 0.05, 0.13, 20, BRIQUE), (-0.017, 0.121, -0.07, 0.17, 55, BRIQUE), (0.031, -0.052, 0.1, 0.1, 5, BRIQUE)):
        flechette(k, (x, y + 0.001, zc + z), (dx, -1, dz), roulis, couleur)
    k.box((0.1, 0.03, 0.016), (0.255, fond - 0.0145, 0.085), "tint_oak", r=0.003, seg=1)             # porte-fléchettes
    for i in range(3):
        flechette(k, (0.225 + 0.03 * i, fond - 0.0175, 0.066), (0, -0.02, 1), 30 + 9 * i, NUIT)
    k.box((0.12, 0.006, 0.15), (-0.257, fond - 0.003, 0.05), "lib_accent", r=0.0015, seg=1, color="#3a3f41")   # ardoise des scores
    traits = [(pave(x0 + 0.011 * i, z0, x0 + 0.011 * i + 0.0022, z0 + 0.021), IVOIRE) for x0, z0, n in ((-0.047, 0.108, 4), (-0.047, 0.07, 4), (0.012, 0.108, 4), (0.012, 0.07, 2)) for i in range(n)]
    traits += [([(x0 - 0.004, z0 + 0.003), (x0 - 0.003, z0 + 0.0012), (x0 + 0.04, z0 + 0.018), (x0 + 0.039, z0 + 0.0198)], IVOIRE) for x0, z0 in ((-0.047, 0.108), (-0.047, 0.07), (0.012, 0.108))]
    aplats(k, traits + [(pave(-0.001, 0.03, 0.001, 0.136), IVOIRE)], (-0.257, fond - 0.0066, 0.05), (90, 0, 0))


# --------------------------------------------------------------------------- échecs

TOURNEES = {                                                                                          # pièces tournées : (rayon, hauteur) en millimètres
    "p": [(12.5, 0), (12.5, 3.5), (9, 7), (4.6, 20), (7.8, 24.5), (4.6, 27.5), (7.6, 34), (5.4, 39.5), (0, 41.5)],
    "r": [(14, 0), (14, 4), (10.5, 8), (8.2, 30), (11.5, 34), (11.5, 45), (8, 45), (8, 39), (0, 39)],
    "n": [(14, 0), (14, 4), (10.5, 8), (9.5, 13), (0, 14)],
    "b": [(13.5, 0), (13.5, 4), (10, 8), (5, 30), (9, 34), (5.4, 37), (8.8, 45), (5.2, 53), (2, 55), (3, 57.5), (0, 59.5)],
    "q": [(15.5, 0), (15.5, 4.5), (11, 9), (5.6, 38), (10, 43), (6.2, 46), (11, 62), (7.5, 62.5), (2.6, 65), (3.8, 68), (0, 70.5)],
    "k": [(16, 0), (16, 4.5), (11.5, 9), (6, 42), (10.6, 47), (6.8, 50), (10.2, 66), (7, 69), (0, 71)],
}
CHEVAL = [(-8.5, 0), (8.5, 0), (7.4, 6), (5, 11.5), (6.6, 15.5), (12.6, 17.5), (15, 21), (13.8, 25), (8.4, 28.6), (5.6, 33), (4.6, 39), (1.6, 41.5), (-0.4, 37.5), (-5.4, 33.5), (-9.2, 26.5), (-10.6, 17), (-10.2, 8)]
PARTIE = "1n1Rkb1r/p4ppp/4q3/4p1B1/4P3/8/PPP2PPP/2K5"                                                 # fin d'une partie célèbre, jouée à l'Opéra de Paris en 1858


def piece_echecs(k, lettre, x, y, z, cap=0.0):
    """Pièce d'échecs en notation anglaise ; majuscule = blancs."""
    nom, debut = lettre.lower(), len(k.parts)
    mat, color = ("lib_pine", "#fff3dc") if lettre.isupper() else ("tint_oak", None)
    o = k.lathe([(r / 1000, h / 1000) for r, h in TOURNEES[nom]], (0, 0, 0), mat, 12, color=color)
    for v in o.data.vertices if nom in "rq" else ():                                                  # créneaux de la tour, couronne de la dame
        rang = round(math.atan2(v.co.y, v.co.x) / math.tau * 12) % 12
        if nom == "r" and v.co.z > 0.044 and rang % 3 == 0 or nom == "q" and abs(v.co.z - 0.062) < 1e-4 and rang % 2:
            v.co.z -= 0.005 if nom == "r" else 0.004
    if nom == "n":
        k.prism([(a / 1000, b / 1000) for a, b in CHEVAL], 0.0125, (0, 0.00625, 0.0125), mat, r=0.0028, rot=(90, 0, 0), color=color)
    if nom == "k":
        k.box((0.0034, 0.0034, 0.0125), (0, 0, 0.0695), mat, r=0, color=color)
        k.box((0.0096, 0.0032, 0.0034), (0, 0, 0.0745), mat, r=0, color=color)
    k.group(debut, (x, y, z), (0, 0, cap))


@piece("jeu_echecs", "Jeu d'échecs en bois", "leisure", "toy", mount="surface", variants=[("noyer", "Noyer", "#6d442a"), ("noir", "Ébène", "#322f2d"), ("acajou", "Acajou", "#803c28"), ("vert", "Vert sapin", "#44604d")],
       styles=["classique", "retro", "scandinave"], tags=["échecs", "échiquier", "jeu", "stratégie", "bois", "salon", "bureau", "bibliothèque"])
def jeu_echecs(k):
    c, haut = 0.045, 0.0203
    k.box((0.42, 0.42, 0.0155), (0, 0, 0.003), "tint_oak", r=0.004)
    for x in (-0.18, 0.18):
        for y in (-0.18, 0.18):
            k.cyl(0.011, 0.011, 0.004, (x, y, 0), "lib_rubber", seg=10)
    k.box((0.364, 0.364, 0.002), (0, 0, 0.0178), "lib_pine", r=0, color="#fff3dc")
    noires = [(-0.1575 + c * i, -0.1575 + c * j) for i in range(8) for j in range(8) if (i + j) % 2 == 0]
    aplats(k, [(pave(x - c / 2, y - c / 2, x + c / 2, y + c / 2), None) for x, y in noires], (0, 0, haut - 0.0001), mat="tint_oak")
    for j, rangee in enumerate(PARTIE.split("/")):
        i = 0
        for lettre in rangee:
            if lettre.isdigit():
                i += int(lettre)
                continue
            dx, dy = (k.rng.uniform(-0.002, 0.002) for _ in range(2))
            piece_echecs(k, lettre, -0.1575 + c * i + dx, 0.1575 - c * j + dy, haut, (90 if lettre.isupper() else -90) + k.rng.uniform(-14, 14) if lettre in "nN" else k.rng.uniform(-12, 12))
            i += 1
    for s, prises in ((-1, "QNN"), (1, "rbn")):                                                       # pièces prises, au bord du plateau
        for n, lettre in enumerate(prises):
            piece_echecs(k, lettre, s * (0.234 + k.rng.uniform(0, 0.006)), s * (-0.12 + 0.04 * n), 0, 90 + s * 40)


# --------------------------------------------------------------------------- boîtes de jeux

def boite_jeu(k, z, w, d, h, cap, mat, color, cote, dx=0.0, dy=0.0, dessus=None):
    """Boîte de jeu à plat : couvercle qui recouvre le fond, décor sur les quatre côtés. cote(l, h) -> formes d'un côté, bas au milieu ; dessus = image du couvercle."""
    debut = len(k.parts)
    k.box((w - 0.005, d - 0.005, h - 0.004), (0, 0, 0), "lib_accent", r=0.0012, seg=1, color="#e6dfce")
    k.box((w, d, h - 0.011), (0, 0, 0.011), mat, r=0.0022, seg=1, color=color)
    for q, (l, e) in enumerate(((w, d), (d, w), (w, d), (d, w))):
        a = math.radians(90 * q)
        aplats(k, cote(l, h - 0.011), (math.sin(a) * (e / 2 + 0.0005), -math.cos(a) * (e / 2 + 0.0005), 0.011), (90, 0, 90 * q))
    if dessus:
        image(k, dessus, w - 0.012, d - 0.012, (0, 0, 0))
        pivote(k.parts[-1], -90, "X", (0, -(d - 0.012) / 2, h + 0.0006))
    k.group(debut, (dx, dy, z), (0, 0, cap))
    return z + h


def losanges(l, h):
    n, m = int(l / 0.034), 0.5 * h
    return [(pave(-l / 2 + 0.004, 0.2 * h, l / 2 - 0.004, 0.8 * h), "#efe4cc")] + [([(x, m - 0.24 * h), (x + 0.011, m), (x, m + 0.24 * h), (x - 0.011, m)], (BRIQUE, OCRE, "#3f6f73")[i % 3], 1) for i in range(n) for x in ((i - (n - 1) / 2) * 0.034,)]


def montagnes(l, h):
    n = int(l / 0.052)
    return [([(x - 0.036, 0.08 * h), (x + 0.036, 0.08 * h), (x + dx, 0.86 * h)], c, 1 + i % 2) for i in range(n) for x, dx, c in (((i - (n - 1) / 2) * 0.052, 0.006 * (i % 3 - 1), ("#3f6f73", "#7f9f8d", "#264a52")[i % 3]),)] + [(rond(l / 2 - 0.045, 0.72 * h, 0.17 * h), OCRE)]


def planetes(l, h):
    return [(rond(x * l, y * h, r * h, 14), c) for x, y, r, c in ((-0.33, 0.52, 0.34, OCRE), (-0.12, 0.44, 0.17, "#d9cdb4"), (0.06, 0.56, 0.25, "#b9573f"), (0.24, 0.42, 0.13, "#7f9f8d"), (0.38, 0.55, 0.3, "#4d7f93"))] + [
        (pave(x * l - 0.0012, y * h, x * l + 0.0012, y * h + 0.0024), IVOIRE) for x, y in ((-0.45, 0.8), (-0.2, 0.82), (-0.04, 0.2), (0.15, 0.8), (0.3, 0.2), (0.46, 0.25))]


def alveoles(l, h):
    n = int(l / 0.03)
    return [(rond((i - (n - 1) / 2) * 0.03, 0.5 * h, 0.4 * h if 0.4 * h < 0.0165 else 0.0165, 6), ("#efe4cc", OCRE, "#7f9f8d", "#d9cdb4")[(i * 3) % 4]) for i in range(n)]


def de_a_jouer(k, x, y, z, cap, cote=0.016):
    debut, q = len(k.parts), cote * 0.27
    k.box((cote, cote, cote), (0, 0, 0), "lib_accent", r=0.0022, color=IVOIRE)
    points = {1: [(0, 0)], 2: [(-q, -q), (q, q)], 3: [(-q, -q), (0, 0), (q, q)], 4: [(-q, -q), (q, q), (-q, q), (q, -q)], 5: [(-q, -q), (q, q), (-q, q), (q, -q), (0, 0)]}
    aplats(k, [(rond(a, b, 0.0016, 7), ENCRE) for a, b in points[5]], (0, 0, cote + 0.0002))
    for i, n in enumerate((3, 1, 4, 2)):
        a = math.radians(90 * i)
        aplats(k, [(rond(u, v, 0.0016, 7), ENCRE) for u, v in points[n]], (math.sin(a) * (cote / 2 + 0.0002), -math.cos(a) * (cote / 2 + 0.0002), cote / 2), (90, 0, 90 * i))
    k.group(debut, (x, y, z), (0, 0, cap))


def pion(k, x, y, z, color):
    k.lathe([(0.0085, 0), (0.0085, 0.0018), (0.0068, 0.0042), (0.0034, 0.0155), (0.0056, 0.0185), (0.0063, 0.0225), (0.0045, 0.027), (0, 0.0285)], (x, y, z), "lib_accent", 10, color=color)


@piece("jeux_societe", "Pile de jeux de société", "leisure", "toy", mount="surface", variants=[("brique", "Rouge brique", "#a8483a"), ("nuit", "Bleu nuit", "#31496a"), ("sapin", "Vert sapin", "#3f634f"), ("moutarde", "Moutarde", "#c4983f")],
       styles=["scandinave", "contemporain"], tags=["jeux de société", "jeu", "boîtes", "famille", "dés", "pions", "étagère", "salon", "chambre", "salle de jeux"])
def jeux_societe(k):
    z = boite_jeu(k, 0, 0.4, 0.275, 0.064, 1.5, "tint_accent", None, losanges)
    z = boite_jeu(k, z, 0.295, 0.295 - 0.03, 0.07, -3.5, "lib_accent", "#e4d5b5", montagnes, -0.018, 0.0)
    z = boite_jeu(k, z, 0.285, 0.25, 0.05, 4, "lib_accent", "#2d3440", planetes, 0.012, 0.003)
    z = boite_jeu(k, z, 0.27, 0.19, 0.045, -2, "tint_accent", None, alveoles, -0.006, 0.008)
    z = boite_jeu(k, z, 0.262, 0.18, 0.038, 6, "lib_accent", "#29483b", lambda l, h: [(pave(-l / 2 + 0.005, 0.1 * h, l / 2 - 0.005, 0.2 * h), OCRE), (pave(-l / 2 + 0.005, 0.8 * h, l / 2 - 0.005, 0.9 * h), OCRE)], 0.004, 0.002, "jungle")
    de_a_jouer(k, 0.066, -0.052, z + 0.0008, 24)
    de_a_jouer(k, 0.09, -0.034, z + 0.0008, -38)
    for x, y, c in ((-0.082, -0.05, BRIQUE), (-0.06, -0.06, OCRE), (-0.066, -0.034, NUIT)):
        pion(k, x, y, z + 0.0008, c)


# --------------------------------------------------------------------------- puzzle

@piece("puzzle", "Puzzle en cours", "leisure", "toy", mount="surface", variants=BOIS, styles=["scandinave", "classique"], tags=["puzzle", "jeu", "pièces", "montgolfières", "plateau", "table", "salon", "chambre", "chambre d'enfant"])
def puzzle(k):
    c, w, d, fond = 0.024, 0.74, 0.49, 0.0088
    k.holes(rounded_rect(w, d, 0.022, 5), [rounded_rect(w - 0.036, d - 0.036, 0.008, 3)], 0.021, (0, 0, 0), "tint_oak", r=0.003)
    k.box((w - 0.03, d - 0.03, 0.006), (0, 0, 0.002), "lib_velvet", r=0, color="#8d8f94")

    def morceau(tours, centre, at, cap=0.0, mat="lib_puzzle", color=None, dos=False):
        """Plaque de 2 mm taillée dans l'image : contours en cases, `centre` = case qui tombe en `at`. dos = retournée, côté carton."""
        s = -1 if dos else 1
        bm = bm_holes(*(lambda t: (t[0], t[1:]))([[(s * (x - centre[0]) * c, (centre[1] - y) * c) for x, y in tour] for tour in tours]), 0.002, 0)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.9], context="FACES_ONLY")
        uv = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for boucle in f.loops:
                boucle[uv].uv = ((boucle.vert.co.x / c + centre[0]) / COLONNES, (centre[1] - boucle.vert.co.y / c) / RANGEES)
        return k.add(bm, mat, at, (0, 0, cap), color, keep_uv=True)
    manque = {(i, j) for j, (a, b) in {1: (8, 14), 2: (7, 15), 3: (7, 16), 4: (8, 16), 5: (9, 14), 6: (10, 13)}.items() for i in range(a, b + 1)} | {(3, 9), (4, 9), (3, 10)}
    ox, oy, milieu = -0.082, 0.042, (COLONNES / 2, RANGEES / 2)
    morceau(contours({(i, j) for i in range(COLONNES) for j in range(RANGEES)} - manque), milieu, (ox, oy, fond))
    ilot = {(11, 2), (12, 2), (11, 3), (12, 3), (13, 3)}                                              # un bout déjà assemblé, posé de travers dans le trou
    morceau(contours(ilot), (12.5, 3), (ox + 0.058, oy + 0.093, fond), 9)
    libres = [(0.194 + 0.043 * (i % 4), 0.196 - 0.0445 * (i // 4)) for i in range(36)] + [(-0.33 + 0.047 * i, y) for y in (-0.158, -0.202) for i in range(11)]
    k.rng.shuffle(libres)
    for n, (case, (x, y)) in enumerate(zip(sorted(manque - ilot, key=lambda q: (q[0] * 7 + q[1] * 5) % 11), libres[:30])):
        at = (x + k.rng.uniform(-0.005, 0.005), y + k.rng.uniform(-0.005, 0.005), fond)
        dos = n % 6 == 5
        morceau([contour_piece(*case)], (case[0] + 0.5, case[1] + 0.5), at, k.rng.uniform(0, 360), *(("lib_paper", "#b3b7b4", True) if dos else ()))


# --------------------------------------------------------------------------- borne d'arcade

FLANC = [(0.38, 0, 0.004), (0.38, 1.58), (0.28, 1.73), (-0.19, 1.73), (-0.245, 1.5), (-0.045, 1.42, 0.06), (-0.155, 1.09, 0.06), (-0.385, 0.985), (-0.395, 0.9), (-0.29, 0.8, 0.04), (-0.262, 0.09, 0.02), (-0.225, 0, 0.004)]
ORANGE, LAGON = "#d0673e", "#3f8f8c"


def decale(contour, d: float) -> list[tuple[float, float]]:
    """Contour (sens trigo) repoussé de d vers l'extérieur."""
    out = []
    for i, p in enumerate(contour):
        a, b, c = Vector(contour[i - 1]), Vector(p), Vector(contour[(i + 1) % len(contour)])
        t = ((b - a).normalized() + (c - b).normalized()).normalized()
        out.append((b.x + t.y * d, b.y - t.x * d))
    return out


def dresser(k, bas, haut, faire):
    """Panneau construit à plat (x en largeur, y le long, z vers l'extérieur) par faire(longueur), puis dressé entre deux points (y, z) du profil."""
    debut = len(k.parts)
    faire(math.dist(bas, haut))
    k.group(debut, (0, *bas), (math.degrees(math.atan2(haut[1] - bas[1], haut[0] - bas[0])), 0, 0))


def scene_pixels(p: float):
    """Image du jeu, 56 × 42 carrés de côté p centrés sur l'origine : un vaisseau au-dessus des collines, trois pièces, une soucoupe."""
    carres = []

    def c(x0, y0, x1, y1, couleur, rang=0):
        carres.append((pave((x0 - 28) * p, (y0 - 21) * p, (x1 - 28) * p, (y1 - 21) * p), couleur, rang))
    for i, h in enumerate((5, 7, 9, 8, 6, 4, 5, 8, 11, 9, 6, 5, 7, 6)):                               # collines
        c(4 * i, 0, 4 * i + 4, h, "#1f6f66")
        c(4 * i, h, 4 * i + 4, h + 1, "#a8e6c4")
    for x, y in ((4, 33), (9, 14), (13, 36), (19, 32), (24, 16), (27, 37), (31, 19), (33, 33), (37, 29), (51, 22), (53, 16), (6, 27), (22, 29), (47, 36)):
        c(x, y, x + 1, y + 1, "#f4f0dc")
    for y, w in ((25, 4), (26, 6), (27, 8), (29, 8), (31, 6), (32, 4)):                               # lune
        c(46 - w / 2, y, 46 + w / 2, y + (2 if w == 8 else 1), "#f3dc9a")
    for forme in ((10, 21, 19, 25, "#f4f0dc"), (12, 25, 17, 27, "#7fb8e6"), (19, 22, 21, 24, "#e2664f"), (9, 25, 12, 28, "#e2664f"), (9, 18, 12, 21, "#e2664f"), (6, 22, 10, 24, "#f2b84b"), (3, 22, 6, 23, "#e2664f")):
        c(*forme)
    for x, y in ((26, 22), (33, 24), (40, 21)):                                                       # pièces d'or
        c(x, y, x + 3, y + 3, "#f2c14e")
        c(x + 1, y + 1, x + 2, y + 2, "#8a5a1c", 1)
    for forme in ((40, 13, 50, 15, "#c49be0"), (43, 15, 47, 17, "#efe0fa"), (42, 12, 43, 13, "#f2c14e"), (47, 12, 48, 13, "#f2c14e")):
        c(*forme)
    for x in (2, 5, 8):                                                                               # vies et jauge
        c(x, 38, x + 2, 40, "#e2664f")
    c(36, 38, 54, 40, "#31524f")
    c(36, 38, 48, 40, "#a8e6c4", 1)
    return carres


def pupitre_arcade(k, l):
    """Pupitre de commande : deux joueurs, une manette et trois boutons chacun."""
    noir = "lib_plastic_dark"
    k.box((0.611, l + 0.006, 0.018), (0, l / 2, -0.018), noir, r=0.004)
    aplats(k, [(pave(-0.3, y, 0.3, y + e), teinte) for y, e, teinte in ((0.016, 0.004, OCRE), (0.023, 0.004, ORANGE), (0.03, 0.004, LAGON))], (0, 0, 0.0008))
    for x, couleur in ((-0.215, "#b8362c"), (0.075, LAGON)):
        k.lathe([(0.026, 0), (0.024, 0.003), (0.007, 0.006), (0.005, 0.012), (0.0048, 0.045)], (x, l * 0.48, 0), noir, 10)
        boule(k, 0.018, (x, l * 0.48, 0.058), "lib_accent", seg=11, n=7, color=couleur)
        for i, (dx, dy, teinte) in enumerate(((0.075, -0.016, OCRE), (0.115, 0.006, couleur), (0.157, 0.01, IVOIRE))):
            k.lathe([(0.0175, 0), (0.0175, 0.004), (0.0155, 0.0055), (0.0132, 0.0055), (0.0128, 0.009), (0, 0.0105)], (x + dx, l * 0.48 + dy, 0), "lib_accent", 10, color=teinte)
        k.lathe([(0.0125, 0), (0.0125, 0.003), (0.0092, 0.004), (0.009, 0.0065), (0, 0.007)], (0.03 if x > 0 else -0.03, l - 0.035, 0), "lib_accent", 9, color=IVOIRE)


def monnayeur(k):
    """Porte du monnayeur : deux fentes rouges, deux trappes de retour, une serrure."""
    noir = "lib_plastic_dark"
    k.box((0.26, 0.31, 0.008), (0, 0.36, 0), noir, r=0.004)
    k.box((0.236, 0.286, 0.0025), (0, 0.36, 0.0075), noir, r=0.0012, seg=1)
    for x in (-0.055, 0.055):
        k.box((0.05, 0.062, 0.006), (x, 0.435, 0.0095), noir, r=0.002, seg=1)
        k.box((0.03, 0.036, 0.004), (x, 0.439, 0.0145), "lib_accent", r=0.0015, seg=1, color="#c8402f")
        k.box((0.0035, 0.022, 0.001), (x, 0.439, 0.0184), noir, r=0)
        k.box((0.058, 0.07, 0.004), (x, 0.275, 0.0095), "lib_screen", r=0.0015, seg=1)
    k.lathe([(0.011, 0), (0.011, 0.004), (0.008, 0.005), (0, 0.005)], (0, 0.355, 0.0095), "lib_accent", 10, color="#a9abac")


def enseigne_lumineuse(k, l):
    """Fronton éclairé : un soleil et ses rayons, sans un mot."""
    def bord(i):
        c, s = math.cos(math.pi * i / 26), math.sin(math.pi * i / 26)
        t = min(0.29 / max(abs(c), 1e-6), (l - 0.044) / max(s, 1e-6))                                 # le rayon s'arrête au bord de l'enseigne
        return t * c, 0.024 + t * s
    k.box((0.611, l - 0.018, 0.012), (0, l / 2, -0.014), "lib_opal", r=0.002, seg=1)
    for y in (0.006, l - 0.006):
        k.box((0.611, 0.012, 0.02), (0, y, -0.018), "lib_plastic_dark", r=0.002, seg=1)
    rayons = [([(0, 0.024), bord(i), bord(i + 1)], ORANGE if i % 4 else OCRE) for i in range(0, 26, 2)]
    soleil = [(0.07 * math.cos(math.pi * i / 14), 0.024 + 0.07 * math.sin(math.pi * i / 14)) for i in range(15)]
    aplats(k, [*rayons, (soleil, "#b8362c", 1), (pave(-0.29, 0.016, 0.29, 0.024), LAGON, 2)], (0, 0, -0.0014))


@piece("borne_arcade", "Borne d'arcade", "leisure", "toy", variants=[("nuit", "Bleu nuit", "#2b4468"), ("noir", "Noir", "#2c2d30"), ("rouge", "Rouge", "#97352e"), ("creme", "Crème", "#e6dcc6")],
       styles=["retro", "industriel", "contemporain"], tags=["borne d'arcade", "arcade", "jeu vidéo", "rétro", "années 80", "console", "joystick", "salle de jeux", "salon", "garage"])
def borne_arcade(k):
    c, noir = "tint_lacquer", "lib_plastic_dark"
    flanc = adoucir(FLANC, 0.03, 3)
    bandes = []
    for rang, couleur in enumerate((OCRE, ORANGE, LAGON)):                                            # trois bandes qui montent du pied vers le dos
        ligne = [(-0.252 + 0.624 * t, 0.26 + 0.066 * rang + 0.88 * t * t * (3 - 2 * t)) for t in (i / 9 for i in range(10))]
        bandes += [([(y0, z0), (y1, z1), (y1, z1 + 0.055), (y0, z0 + 0.055)], couleur) for (y0, z0), (y1, z1) in zip(ligne, ligne[1:])]
    for s in (-1, 1):
        k.prism(flanc, 0.019, (0.306 if s > 0 else -0.325, 0, 0), c, r=0.0015, rot=(90, 0, 90))
        k.prism(decale(flanc, 0.0014), 0.013, (0.309 if s > 0 else -0.322, 0, 0), noir, r=0, rot=(90, 0, 90))   # chant noir
        aplats(k, [([(s * y, z) for y, z in f], t) for f, t in bandes], (s * 0.3258, 0, 0), (90, 0, 90 * s))

    def panneau(bas, haut, mat=c):
        dresser(k, bas, haut, lambda l: k.box((0.611, l, 0.018), (0, l / 2, -0.018), mat, r=0.0015, seg=1, grain=1))

    def ecran(l):
        k.holes(pave(-0.3055, 0, 0.3055, l), [[(x, y + l / 2 + 0.004) for x, y in rounded_rect(0.474, 0.36, 0.022, 3)]], 0.014, (0, 0, -0.014), noir, r=0.005)
        k.box((0.5, 0.39, 0.01), (0, l / 2 + 0.004, -0.026), "lib_screen", r=0)
        aplats(k, scene_pixels(0.0082), (0, l / 2 + 0.004, -0.0152), mat="lib_pixel")

    k.box((0.611, 0.012, 0.075), (0, -0.21, 0), noir, r=0)
    dresser(k, (-0.248, 0.07), (-0.274, 0.795), lambda l: (k.box((0.611, l, 0.018), (0, l / 2, -0.018), c, r=0.0015, seg=1), monnayeur(k)))
    panneau((-0.276, 0.803), (-0.368, 0.93))
    dresser(k, (-0.372, 0.936), (-0.112, 1.036), lambda l: pupitre_arcade(k, l))
    dresser(k, (-0.1, 1.034), (0.06, 1.462), ecran)

    def haut_parleurs(l):
        k.box((0.611, l, 0.018), (0, l / 2, -0.018), noir, r=0.0015, seg=1)
        pastilles(k, [(s * 0.17 + 0.013 * (i - 3), l / 2 + 0.013 * (j - 2)) for s in (-1, 1) for i in range(7) for j in range(5) if (i - 3) ** 2 + (j - 2) ** 2 * 2 < 12], 0.0042, "lib_screen", (0, 0, 0.0008))
    dresser(k, (0.052, 1.464), (-0.232, 1.506), haut_parleurs)
    dresser(k, (-0.236, 1.508), (-0.184, 1.713), lambda l: enseigne_lumineuse(k, l))
    for bas, haut in (((-0.176, 1.716), (0.27, 1.716)), ((0.281, 1.71), (0.364, 1.586)), ((0.366, 1.574), (0.366, 0.03))):
        panneau(bas, haut)
    k.light((0, -0.33, 1.6), color="#ffe0b0", intensity=3.0, distance=2.4)


# --------------------------------------------------------------------------- console de jeu

COUPES = ((0, -0.014, 0.036, 0.024, 0.0165), (0.025, -0.016, 0.037, 0.024, 0.0165), (0.042, -0.026, 0.038, 0.0235, 0.017), (0.054, -0.044, 0.0375, 0.0225, 0.0175), (0.064, -0.056, 0.034, 0.0205, 0.017),
          (0.0725, -0.058, 0.027, 0.019, 0.0155), (0.078, -0.053, 0.014, 0.0175, 0.0125), (0.0805, -0.044, -0.002, 0.0165, 0.007))   # manette : (x, y du bas, y du haut, z du milieu, demi-épaisseur)


def peau(x: float, y: float) -> float:
    """Hauteur du dessus de la manette en (x, y)."""
    x = abs(x)
    i = max(j for j, c in enumerate(COUPES[:-1]) if c[0] <= x)
    a, b = COUPES[i], COUPES[i + 1]
    y0, y1, z, h = (p + (q - p) * (x - a[0]) / (b[0] - a[0]) for p, q in zip(a[1:], b[1:]))
    u = min(1.0, abs(2 * (y - y0) / (y1 - y0) - 1))
    return z + h * (1 - u ** 2.6) ** (1 / 2.6) + 0.12 * (y - 0.005)


def manette(k, at, cap, mat, sombre):
    """Manette de jeu posée à plat, les poignées vers le joueur ; sombre = matière des commandes."""
    debut, n = len(k.parts), 14
    tours = []
    for s, coupes in ((1, COUPES[::-1]), (-1, COUPES[1:])):
        for x, y0, y1, z, h in coupes:
            arc = [(math.cos(math.tau * i / n), math.sin(math.tau * i / n)) for i in range(n)]
            tours.append([(s * x, y, z + h * math.copysign(abs(q) ** 0.77, q) + 0.12 * (y - 0.005)) for p, q in arc for y in ((y0 + y1) / 2 + (y1 - y0) / 2 * math.copysign(abs(p) ** 0.77, p),)])
    k.loft([[(0.0812, -0.022, 0.0135)], *tours, [(-0.0812, -0.022, 0.0135)]], mat, soft=True)
    for s in (-1, 1):
        x, y = s * 0.0265, -0.001
        k.lathe([(0.0128, -0.002), (0.0128, 0.0006), (0.0098, 0.0011), (0.0052, 0.0006), (0.0048, 0.006), (0.0092, 0.0085), (0.0096, 0.0105), (0.0084, 0.0115), (0, 0.0098)], (x, y, peau(x, y)), sombre, 11)
        k.box((0.034, 0.013, 0.0085), (s * 0.05, 0.0335, 0.0275), sombre, r=0.003, rot=(-14, 0, -s * 6))     # gâchettes
        k.box((0.026, 0.015, 0.019), (s * 0.05, 0.036, 0.008), sombre, r=0.005, rot=(12, 0, -s * 6))
        k.prism(rounded_rect(0.003, 0.007, 0.0014, 2), 0.0022, (s * 0.0235, 0.0235, peau(0.0235, 0.0235) - 0.001), sombre, r=0, rot=(0, 0, s * 12))
    b, e = 0.0036, 0.0105
    croix = [(b, b), (e, b), (e, -b), (b, -b), (b, -e), (-b, -e), (-b, -b), (-e, -b), (-e, b), (-b, b), (-b, e), (b, e)]
    k.prism(croix[::-1], 0.0042, (-0.049, 0.0145, peau(0.049, 0.0145) - 0.0018), sombre, r=0.0008)
    for dx, dy, couleur in ((0, 0.0098, "#4a8a6e"), (0.0098, 0, "#b8453a"), (0, -0.0098, "#3f6c9c"), (-0.0098, 0, "#d3a03a")):
        k.lathe([(0.0044, 0), (0.0044, 0.0028), (0.0034, 0.0036), (0, 0.0039)], (0.049 + dx, 0.0145 + dy, peau(0.049 + dx, 0.0145 + dy) - 0.0012), "lib_accent", 8, color=couleur)
    k.prism(rounded_rect(0.034, 0.0135, 0.003, 2), 0.0016, (0, 0.0235, peau(0, 0.0235) - 0.0011), sombre, r=0.0004, rot=(4, 0, 0))
    k.box((0.022, 0.0012, 0.0016), (0, 0.0128, peau(0, 0.0128) - 0.0005), "lib_pixel", r=0, color="#dff5f0")
    k.group(debut, at, (0, 0, cap))


@piece("console_manettes", "Console et deux manettes", "leisure", "toy", mount="surface", variants=[("blanc", "Blanc", "#ebe9e4"), ("noir", "Noir", "#2b2c2f"), ("nuit", "Bleu nuit", "#31466a"), ("brique", "Rouge brique", "#a0483b")],
       styles=["contemporain", "scandinave"], tags=["console", "console de jeux", "jeu vidéo", "manette", "manettes", "télé", "meuble tv", "salon", "chambre", "salle de jeux"])
def console_manettes(k):
    noir, y = "lib_plastic_dark", 0.085
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl(0.011, 0.011, 0.004, (sx * 0.115, y + sy * 0.075, 0), "lib_rubber", seg=10)
    k.loft([at_z(rounded_rect(w, d, 0.03, 4), z, 0, y) for w, d, z in ((0.286, 0.206, 0.003), (0.294, 0.214, 0.006), (0.294, 0.214, 0.025), (0.286, 0.206, 0.026), (0.286, 0.206, 0.03))], noir)
    k.loft([at_z(rounded_rect(w, d, q, 4), z, 0, y) for w, d, q, z in ((0.29, 0.21, 0.028, 0.0296), (0.3, 0.22, 0.032, 0.0325), (0.3, 0.22, 0.032, 0.051), (0.296, 0.216, 0.03, 0.0555), (0.286, 0.206, 0.026, 0.0585))], "tint_plastic")
    k.box((0.11, 0.0014, 0.0016), (-0.06, y - 0.1037, 0.0272), "lib_pixel", r=0, color="#dff5f0")     # filet de lumière
    pastilles(k, [(0.068 + 0.0072 * j * math.cos(a), y + 0.012 + 0.0072 * j * math.sin(a)) for j in range(1, 6) for a in (math.tau * i / (6 * j) for i in range(6 * j))], 0.0021, "lib_screen", (0, 0, 0.0593))
    k.box((0.128, 0.004, 0.0032), (-0.06, y - 0.1085, 0.0415), "lib_screen", r=0)                     # fente du disque
    k.lathe([(0.0066, 0), (0.0066, 0.0012), (0.0052, 0.002), (0, 0.002)], (0.098, y - 0.1098, 0.042), noir, 12, rot=(90, 0, 0))
    for x in (0.064, 0.082):
        k.prism(rounded_rect(0.0105, 0.0042, 0.002, 2), 0.0012, (x, y - 0.1066, 0.0155), "lib_screen", r=0, rot=(90, 0, 0))
    manette(k, (-0.088, -0.098, 0), 10, "tint_plastic", noir)
    manette(k, (0.092, -0.108, 0), -16, noir, "lib_rubber")


# --------------------------------------------------------------------------- table de poker

COEUR = [(0, -0.5), (0.42, 0.02), (0.48, 0.25), (0.36, 0.45), (0.18, 0.46), (0, 0.28), (-0.18, 0.46), (-0.36, 0.45), (-0.48, 0.25), (-0.42, 0.02)]
SEMIS = {1: [(0, 0)], 2: [(0, 1), (0, -1)], 3: [(0, 1), (0, 0), (0, -1)], 4: [(1, 1), (1, -1), (-1, 1), (-1, -1)], 5: [(1, 1), (1, -1), (-1, 1), (-1, -1), (0, 0)], 6: [(1, 1), (1, 0), (1, -1), (-1, 1), (-1, 0), (-1, -1)]}


def enseigne(nom, x, y, t):
    """Cœur, carreau, pique ou trèfle de hauteur t autour de (x, y)."""
    pied = [(-0.17, -0.5), (0.17, -0.5), (0.04, -0.02), (-0.04, -0.02)]
    formes = {"coeur": [COEUR], "carreau": [[(0, -0.52), (0.36, 0), (0, 0.52), (-0.36, 0)]], "pique": [[(-a, 0.06 - b) for a, b in COEUR], pied],
              "trefle": [rond(0, 0.25, 0.24, 8), rond(-0.26, -0.08, 0.24, 8), rond(0.26, -0.08, 0.24, 8), pied]}[nom]
    return [([(x + t * a, y + t * b) for a, b in f], BRIQUE if nom in ("coeur", "carreau") else ENCRE) for f in formes]


def carte(k, x, y, z, cap, nom=None, n=1):
    """Carte à jouer posée à plat : dos rouge à losanges, ou n enseignes, sans chiffre ni lettre."""
    debut = len(k.parts)
    k.prism(rounded_rect(0.063, 0.088, 0.004, 1), 0.0007, (0, 0, 0), "lib_accent", r=0, color="#f7f3e8")
    if nom:
        formes = [f for a, b in SEMIS[n] for f in enseigne(nom, 0.0155 * a, 0.0265 * b, 0.03 if n == 1 else 0.0145)] + [f for s in (-1, 1) for f in enseigne(nom, -s * 0.0262, s * 0.037, 0.006)]
    else:
        formes = [(rounded_rect(0.055, 0.08, 0.003, 1), BRIQUE)] + [([(a, b - 0.006), (a + 0.0045, b), (a, b + 0.006), (a - 0.0045, b)], "#e9cdbd", 1) for i in range(4) for j in range(4) for a, b in ((0.0125 * (i - 1.5), 0.0185 * (j - 1.5)),)]
    aplats(k, formes, (0, 0, 0.0011))
    k.group(debut, (x, y, z), (0, 0, cap))


def jetons(k, x, y, z, n, couleur):
    """Pile de n jetons de 39 mm, pas tout à fait droite, la tranche marquée de crème."""
    h, tours = 0.0033, []
    for i in range(n):
        dx, dy = (k.rng.uniform(-0.0009, 0.0009) for _ in range(2))
        tours += [at_z(rond(dx, dy, 0.0195, 10), h * (i + e)) for e in (0.05, 0.95)]
    o = k.loft(tours, "lib_accent", (x, y, z), rot=(0, 0, k.rng.uniform(0, 90)))
    bariole(k, o, lambda a, b, c: IVOIRE if math.hypot(a, b) > 0.0165 and int(math.degrees(math.atan2(b, a)) % 360 // 36) % 2 else couleur)
    aplats(k, [(rond(0, 0, 0.013, 10), IVOIRE), (rond(0, 0, 0.0115, 10), couleur, 1)], (x, y, z + h * n + 0.0004))


@piece("table_jeu_ronde", "Table de poker ronde", "leisure", "toy", variants=DRAPS, styles=["classique", "retro"], tags=["table de jeu", "poker", "cartes", "jetons", "belote", "table ronde", "salle de jeux", "salon", "bureau"])
def table_jeu_ronde(k):
    bois, haut = "lib_walnut", 0.745
    k.prism(rond(0, 0, 0.4385, 36), 0.018, (0, 0, haut - 0.018), "tint_velvet", r=0)
    coupes = [(0.478 * math.cos(a), 0.478 * math.sin(a)) for a in (math.tau * (i + 0.5) / 6 for i in range(6))]
    k.holes(rond(0, 0, 0.53, 36), [rond(0, 0, 0.437, 36), *(rond(x, y, 0.039, 12) for x, y in coupes)], 0.022, (0, 0, haut - 0.018), bois, r=0)
    for x, y in coupes:                                                                               # porte-verres en laiton
        k.loft([at_z(rond(x, y, r, 12), haut + z) for r, z in ((0.0445, 0.0035), (0.0375, 0.0058), (0.036, -0.055))] + [[(x, y, haut - 0.057)]], "lib_brass", caps=(False, False))
    boudin = [(0.512, 0.002), (0.53, 0.025), (0.562, 0.031), (0.587, 0.026), (0.604, 0.01), (0.609, -0.012), (0.603, -0.034), (0.588, -0.045), (0.53, -0.045), (0.512, 0.002)]
    k.lathe([(r, haut + z) for r, z in boudin], (0, 0, 0), "lib_leather", 36, color="#6a605c")          # cuir brun foncé, plus sombre que le bois
    semis(k, [(Vector((0.6035 * d.x, 0.6035 * d.y, haut - 0.0345)), Vector((d.x, d.y, -0.25)).normalized()) for d in (Vector((math.cos(a), math.sin(a), 0)) for a in (math.tau * i / 48 for i in range(48)))], 0.0055, 0.0032, "lib_brass", n=5)
    k.lathe([(0.578, haut - 0.043), (0.578, haut - 0.098), (0.57, haut - 0.105), (0, haut - 0.105)], (0, 0, 0), bois, 36)
    k.lathe([(0.05, 0.135), (0.082, 0.15), (0.088, 0.215), (0.06, 0.24), (0.052, 0.28), (0.078, 0.37), (0.09, 0.45), (0.066, 0.54), (0.06, 0.575), (0.094, 0.6), (0.17, 0.645)], (0, 0, 0), bois, 16)
    for i in range(4):
        c, s = math.cos(math.pi / 4 + math.pi / 2 * i), math.sin(math.pi / 4 + math.pi / 2 * i)
        k.sweep([(r * c, r * s, z) for r, z in ((0.05, 0.172), (0.14, 0.185), (0.25, 0.135), (0.36, 0.055), (0.45, 0.033))], (0.062, 0.062), bois, corner=0.016, n=1, smooth=0.062, scale=[(1, 1.2), (1, 1.15), (0.95, 0.95), (0.85, 0.75), (0.8, 0.6)])
        k.cyl(0.02, 0.022, 0.018, (0.43 * c, 0.43 * s, 0), "lib_brass", seg=9, bevel=0)
    for i, (nom, n) in enumerate((("coeur", 5), ("trefle", 3), ("carreau", 6), ("pique", 1), ("coeur", 2))):   # le tableau, la pioche, les mains
        carte(k, -0.15 + 0.071 * i, 0.03 + k.rng.uniform(-0.002, 0.002), haut + 0.0004, k.rng.uniform(-2, 2), nom, n)
    k.box((0.063, 0.088, 0.013), (0.235, 0.035, haut), "lib_accent", r=0.0006, seg=1, color="#e9e2d2")
    carte(k, 0.235, 0.035, haut + 0.013, 0)
    for a, nom in ((-90, None), (30, None), (152, None)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        for j in (0, 1):
            carte(k, 0.335 * c - s * (0.018 * (2 * j - 1)), 0.335 * s + c * (0.018 * (2 * j - 1)), haut + 0.0004 + 0.0017 * j, a + 90 + 9 * (2 * j - 1) * -1, nom)
        for j, (n, couleur) in enumerate(((5, BRIQUE), (3, NUIT), (3, ENCRE))[: 2 if a == 30 else 3]):
            jetons(k, 0.325 * c + s * (0.085 + 0.045 * j), 0.325 * s - c * (0.085 + 0.045 * j), haut, n + k.rng.randint(-1, 1), couleur)
    for i in range(6):                                                                                # la mise, au milieu
        a = 1.1 * i
        jetons(k, 0.01 + (0.022 + 0.011 * i) * math.cos(a), -0.115 + 0.6 * (0.022 + 0.011 * i) * math.sin(a), haut + 0.0034 * (i % 2), 1, (BRIQUE, NUIT, OCRE)[i % 3])
    k.surface(haut)
