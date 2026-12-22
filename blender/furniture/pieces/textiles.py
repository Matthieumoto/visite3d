"""Textiles : tapis, rideaux et stores, coussins et plaids.

Tapis : une trame dont les lignes suivent le motif (pas d'image, donc des bords nets même de près), un poil d'épaisseur et un
contour à peine ondulé. Le fond est recolorable, les motifs gardent leur couleur. Rideaux : plis calculés, plus libres en bas.
"""
import math

import bmesh
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

from kit import linear, piece, smooth_path
from pieces.bains import serviette_pliee
from pieces.luminaires import eclaircir

ECRU, ENCRE = "#f1e9da", "#3b342d"
CLAIRS = [("ecru", "Écru", "#ece3d2"), ("sable", "Sable", "#d2bd9b"), ("gris", "Gris perle", "#c4c2bc"), ("rose", "Vieux rose", "#cda193")]


def doux(t):
    """Passage progressif de 0 à 1."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def teindre(o, couleurs):
    """Couleur facette par facette, dans l'ordre de création ; None = couleur de la matière."""
    tone, rgb = o.data.attributes["tone"].data, {c: (*linear(c), 1) for c in set(couleurs) if c}
    for p, c in zip(o.data.polygons, couleurs):
        for li in p.loop_indices if c else ():
            tone[li].color = rgb[c]


# --------------------------------------------------------------------------- tapis

def regle(a, b, pas, lignes=()):
    """Positions de a à b : une à chaque limite de motif, et d'autres régulières entre deux."""
    fixes = [a]
    for v in sorted([*lignes, b]):
        if a < v <= b and v - fixes[-1] > 0.0012:
            fixes.append(v)
    out = []
    for u, v in zip(fixes, fixes[1:]):
        n = max(1, round((v - u) / pas))
        out += [u + (v - u) * i / n for i in range(n)]
    return [*out, fixes[-1]]


def grille(xs, ys, glisse=None):
    """Trame plate ; glisse(x, y) -> décalage en y (bandes en zigzag ou en vagues)."""
    bm = bmesh.new()
    V = [[bm.verts.new((x, y + (glisse(x, y) if glisse else 0), 0)) for x in xs] for y in ys]
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
    return bm


def couper(bm, point, normale, jeter=False):
    """Coupe la trame le long d'une droite ; jeter = enlève ce qui est du côté de la normale."""
    bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], dist=1e-5, plane_co=(*point, 0), plane_no=(*normale, 0), clear_outer=jeter)


def nouer(k, bm, zone, hauteur, main=0.004, uv=None, z=0.0, ombre=None):
    """Donne au tapis plat son relief et ses couleurs. zone(x, y) -> (matière, couleur) ; hauteur(x, y) -> épaisseur ;
    main = irrégularité du travail à la main ; uv(x, y) = image entière au lieu de la fibre ; ombre(x, y) = 1 au jour, moins dans un sillon."""
    graine, lots = Vector([k.rng.uniform(-50, 50) for _ in range(3)]), {}
    bm.verts.index_update()

    def place(x, y):
        def n(e, s):
            return noise.noise(Vector((x / e, y / e, s)) + graine)
        return (x + main * (n(0.34, 0) + 0.35 * n(0.1, 9)), y + main * (n(0.34, 5) + 0.35 * n(0.1, 14)), hauteur(x, y) * (1 + 0.09 * n(0.12, 20)))
    for f in bm.faces:
        c = f.calc_center_median()
        mat, couleur = zone(c.x, c.y)
        lots.setdefault(mat, []).append((f, couleur))
    for mat, faces in lots.items():
        out, vus = bmesh.new(), {}
        couche = out.loops.layers.uv.new("UVMap")
        for f, _ in faces:
            for v in f.verts:
                if v.index not in vus:
                    vus[v.index] = out.verts.new(place(v.co.x, v.co.y))
            g = out.faces.new([vus[v.index] for v in f.verts])
            for loop, v in zip(g.loops, f.verts):
                loop[couche].uv = uv(v.co.x, v.co.y) if uv else (v.co.x, v.co.y)
        o = k.add(out, mat, (0, 0, z), keep_uv=True, soft=True)
        teindre(o, [c for _, c in faces])
        tone = o.data.attributes["tone"].data
        for p, (f, _) in zip(o.data.polygons, faces) if ombre else ():
            for li, v in zip(p.loop_indices, f.verts):
                q = ombre(v.co.x, v.co.y)
                tone[li].color = (*(c * q for c in tone[li].color[:3]), 1)
    bm.free()


def tapis(k, w, d, ep, zone, xs, ys, coupes=(), glisse=None, relief=None, rond=0.012, coin=0.0, **options):
    """Tapis rectangulaire centré, bords arrondis. coupes = droites (point, normale) du motif ; relief(x, y) = creux ou bosse ; coin = rayon des angles."""
    bm = grille(xs, ys, glisse)
    for p, n in coupes:
        couper(bm, p, n)
    for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        p = (x * w / 2, y * d / 2)
        couper(bm, p, (x, y), jeter=True)
        for e in (0.004, rond, 0.03):
            couper(bm, (p[0] - x * e, p[1] - y * e), (x, y))
    for v in bm.verts if coin else ():
        cx, cy = math.copysign(w / 2 - coin, v.co.x), math.copysign(d / 2 - coin, v.co.y)
        if abs(v.co.x) > abs(cx) and abs(v.co.y) > abs(cy):       # angle arrondi : le carré du coin est ramené dans un quart de cercle
            e = Vector((v.co.x - cx, v.co.y - cy))
            v.co.xy = Vector((cx, cy)) + e.normalized() * max(abs(e.x), abs(e.y))

    def bord(x, y):
        a, b = w / 2 - abs(x), d / 2 - abs(y)
        return coin - math.hypot(max(0, coin - a), max(0, coin - b)) if coin and a < coin and b < coin else min(a, b)

    def hauteur(x, y):
        b = bord(x, y)
        t = min(1.0, max(0.0, b / rond))
        return ep * math.sqrt(1 - (1 - t) ** 2) + (relief(x, y) * doux(b / 0.03) if relief else 0)
    nouer(k, bm, zone, hauteur, ombre=(lambda x, y: 1 + 72 * relief(x, y)) if relief else None, **options)


def franges(k, w, y, long, pas, r, mat, color=None, seg=3, epars=0.35):
    """Franges couchées au sol aux deux petits bouts ; y = demi-longueur du tapis ; epars = désordre."""
    lignes, n = [], round((w - 0.01) / pas)
    for s in (-1, 1):
        for i in range(n):
            x, e, fin = (i + 0.5) / n * (w - 0.01) - w / 2 + 0.005, k.rng.uniform(-epars, epars) * long, long * k.rng.uniform(0.86, 1.06)
            lignes.append([(x, s * (y - 0.007), r * 1.6), (x + 0.3 * e, s * (y + 0.45 * fin), r * 1.05), (x + e, s * (y + fin), r)])
    return k.strands(lignes, (r, r * 0.6), mat, seg, color)


@piece("tapis_berbere_200", "Tapis berbère à losanges", "textile", "rug", mount="rug", styles=["scandinave"],
       variants=[CLAIRS[0], CLAIRS[2], ("ocre", "Ocre", "#c99c5c"), CLAIRS[3]], tags=["tapis", "berbère", "losanges", "laine", "salon", "chambre"])
def tapis_berbere_200(k):
    w, d, lx, ly, trait = 2.0, 2.72, 0.5, 0.68, 0.03
    pente = math.hypot(1 / lx, 1 / ly)

    def ecart(x, y):                                          # distance au trait le plus proche
        return min(abs((x / lx + s * y / ly + 0.5) % 1 - 0.5) for s in (-1, 1)) / pente
    coupes = [((lx * (m + b * trait / 2 * pente), 0), (1 / lx, s / ly)) for s in (-1, 1) for m in range(-4, 5) for b in (-1, 1)]
    tapis(k, w, d, 0.014, lambda x, y: ("lib_fiber", ENCRE) if ecart(x, y) < trait / 2 else ("tint_pile", None),
          regle(-w / 2, w / 2, 0.125), regle(-d / 2, d / 2, 0.125), coupes, main=0.013)
    tresses = []
    for s in (-1, 1):                                         # tresses épaisses, nouées au bout
        for i in range(25):
            x, e, fin = (i + 0.5) / 25 * (w - 0.04) - w / 2 + 0.02, k.rng.uniform(-0.03, 0.03), k.rng.uniform(0.075, 0.095)
            tresses.append([(x, s * (d / 2 - 0.012), 0.006), (x + e * 0.2, s * (d / 2 + 0.3 * fin), 0.0065), (x + e * 0.7, s * (d / 2 + 0.72 * fin), 0.0055), (x + e, s * (d / 2 + fin), 0.004)])
    k.strands(tresses, (0.0058, 0.0036), "tint_pile", 5, caps=True)


@piece("tapis_boucle_200", "Tapis bouclé à vagues", "textile", "rug", mount="rug", styles=["scandinave"],
       variants=[("ecru", "Écru", "#efe8db"), ("sable", "Sable", "#cfbb9c"), ("sauge", "Vert sauge", "#a3ad95"), ("terracotta", "Terracotta", "#bd8165")], tags=["tapis", "bouclette", "relief", "laine", "salon", "chambre"])
def tapis_boucle_200(k):
    w, d, pas = 2.0, 2.9, 0.138
    n = round(d / pas) + 2

    def vague(x, _y):
        return 0.06 * math.sin(math.tau * x / 0.95 + 0.6)

    def relief(x, y):
        return -0.0055 * (1 - abs(math.sin(math.pi * (y - vague(x, y)) / pas)) ** 0.75)
    ys = [(-n / 2 + (j + q) / 1) * pas for j in range(n) for q in (0, 0.22, 0.5, 0.78)] + [n / 2 * pas]
    tapis(k, w, d, 0.0145, lambda x, y: ("tint_boucle", None), regle(-w / 2, w / 2, 0.09), ys, glisse=vague, relief=relief, coin=0.09, main=0.003)


@piece("tapis_raye_160", "Tapis rayé à franges", "textile", "rug", mount="rug", styles=["scandinave", "classique"],
       variants=[("lin", "Lin naturel", "#d8c7a9"), ("bleu", "Bleu gris", "#7f94a5"), ("terracotta", "Terracotta", "#bb7a5c"), ("sauge", "Vert sauge", "#94a189")], tags=["tapis", "rayures", "coton", "franges", "salon", "chambre", "entrée"])
def tapis_raye_160(k):
    w, d = 1.6, 2.18
    demi = ((0.05, None), (0.03, ECRU), (0.012, None), (0.012, ENCRE), (0.012, None), (0.03, ECRU), (0.2, None), (0.07, ECRU), (0.012, None), (0.012, ENCRE), (0.012, None), (0.07, ECRU),
            (0.2, None), (0.02, ECRU), (0.02, None), (0.02, ECRU), (0.02, None), (0.02, ECRU))
    bandes, y = [], -d / 2
    for large, c in demi:
        bandes.append((y, y + large, c))
        y += large

    def zone(_x, y):
        c = next((c for a, b, c in bandes if a < -abs(y) < b), None)
        return ("lib_weave", c) if c else ("tint_linen", None)
    tapis(k, w, d, 0.0085, zone, regle(-w / 2, w / 2, 0.13), regle(-d / 2, d / 2, 0.13, [s * b for a, b, _ in bandes for s in (-1, 1)]), rond=0.008, main=0.005)
    franges(k, w, d / 2, 0.06, 0.0175, 0.0021, "lib_weave", ECRU)


@piece("tapis_persan_200", "Tapis persan à médaillon", "textile", "rug", mount="rug", styles=["classique"],
       variants=[("rouge", "Rouge brique", "#9a3d31"), ("bleu", "Bleu nuit", "#38506d"), ("vert", "Vert sapin", "#4c6350"), ("sable", "Sable", "#c9b391")], tags=["tapis", "persan", "oriental", "médaillon", "salon", "salle à manger"])
def tapis_persan_200(k):
    image_et_fond(k, 2.0, 2.78, 0.0095, "lib_rug_persian", lambda w, d: lambda x, y: (abs(x) / (w / 2), abs(y) / (d / 2)))
    franges(k, 2.0, 1.39, 0.058, 0.0165, 0.0019, "lib_weave", "#e6dcc6")


def image_et_fond(k, w, d, ep, image, uv, coin=0.0):
    """Fond recolorable, puis le motif : une image à fond transparent posée 0,9 mm plus haut."""
    trame = regle(-w / 2, w / 2, 0.125, [0]), regle(-d / 2, d / 2, 0.125, [0])
    graine = k.rng.getstate()
    for mat, z, f in (("tint_pile", 0, None), (image, 0.0009, uv(w, d))):
        k.rng.setstate(graine)                                # mêmes bosses pour les deux couches
        tapis(k, w, d, ep, lambda x, y, m=mat: (m, None), *trame, coin=coin, main=0.004, uv=f, z=z)


@piece("tapis_circuit", "Tapis de jeu circuit", "textile", "rug", mount="rug", styles=[],
       variants=[("vert", "Vert pré", "#a9bf8b"), ("sable", "Sable", "#dcc8a2"), ("bleu", "Bleu ciel", "#a9c3d3"), ("rose", "Rose poudré", "#dfb8ad")], tags=["tapis", "enfant", "circuit", "voitures", "route", "jeu", "chambre"])
def tapis_circuit(k):
    image_et_fond(k, 1.1, 1.65, 0.009, "lib_rug_circuit", lambda w, d: lambda x, y: (x / w + 0.5, 0.5 - y / d), coin=0.05)


@piece("tapis_jute_rond_160", "Tapis rond en jute tressé", "textile", "rug", mount="rug", styles=["scandinave", "industriel"],
       variants=[("naturel", "Naturel", "#c3a679"), ("miel", "Miel", "#a87f4c"), ("ecru", "Écru", "#ded0b5"), ("anthracite", "Anthracite", "#5a564f")], tags=["tapis", "rond", "jute", "tressé", "fibre naturelle", "salon", "chambre"])
def tapis_jute_rond_160(k):
    pas, tours = 0.0445, 17.5
    R, ligne, t = (tours - 0.5) * pas, [], 0.4
    while t < tours - 0.02:                                   # spirale : points tous les 8 cm au bord, serrés au centre
        ligne.append(t)
        t += min(0.11, (0.028 + 0.05 * doux(t / 6)) / (math.tau * t * pas))
    rows = []
    for t in [*ligne, tours - 0.02]:                          # au dernier tour la tresse s'amincit : le bord reste rond
        a, dedans_, dehors = math.tau * t, max(0.0, (t - 0.5) * pas - 0.004), min((t + 0.5) * pas, R)
        plein = min(1.0, (dehors - dedans_) / pas)
        rows.append([((dedans_ + (dehors - dedans_) * q) * math.cos(a), (dedans_ + (dehors - dedans_) * q) * math.sin(a), 0.003 + z * plein + k.rng.uniform(-0.0004, 0.0004)) for q, z in ((0, 0), (0.24, 0.0075), (0.5, 0.0098), (0.76, 0.0075), (1, 0.001))])
    k.paint(k.sheet(rows, "tint_jute"), lambda _x, _y, z: (0.5 + 0.5 * doux((z - 0.003) / 0.0065),) * 3)
    k.disc(0.052, 0.052, 0.0108, (0, 0, 0), "tint_jute", r=0.004, n=14)
    boucles, n = [], 40
    for i in range(n):                                        # bord crocheté en petites boucles
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        boucles.append([((R + e) * math.cos(a0 + (a1 - a0) * q), (R + e) * math.sin(a0 + (a1 - a0) * q), 0.0045) for q, e in ((0.02, 0.004), (0.2, 0.028), (0.5, 0.036), (0.8, 0.028), (0.98, 0.004))])
    k.strands(boucles, 0.0052, "tint_jute", 4)


@piece("tapis_rond_uni_160", "Tapis rond épais", "textile", "rug", mount="rug", styles=["scandinave", "classique"],
       variants=[("sauge", "Vert sauge", "#9fab92"), ("ecru", "Écru", "#ece4d5"), ("ocre", "Ocre", "#c8995a"), ("bleu", "Bleu gris", "#8397a8")], tags=["tapis", "rond", "uni", "laine", "chambre", "salon", "enfant"])
def tapis_rond_uni_160(k):
    R, n, ep = 0.8, 60, 0.016
    graine = Vector([k.rng.uniform(-50, 50) for _ in range(3)])
    rayons = [0.0, 0.05, 0.12, 0.2, 0.28, 0.36, 0.44, 0.52, 0.59, 0.638, 0.65, 0.662, 0.678, 0.69, 0.702, 0.75, 0.784, 0.7955, R]

    def point(r, i):
        a = math.tau * i / n
        x, y = r * math.cos(a), r * math.sin(a)
        b = min(1.0, (R - r) / 0.014)
        sillon = 0.0055 * max(0.0, 1 - min(abs(r - 0.65), abs(r - 0.69)) / 0.012)       # double sillon taillé dans le poil
        z = ep * math.sqrt(max(0.0, 1 - (1 - b) ** 2)) - sillon + (0.0016 * noise.noise(Vector((x / 0.07, y / 0.07, 0)) + graine) if b else 0)
        f = 1 + 0.004 * noise.noise(Vector((x / 0.3, y / 0.3, 7)) + graine)
        return (x * f, y * f, z)
    rows = [[point(r, i) for i in range(n + 1)] for r in rayons]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    centre = bm.verts.new((0, 0, ep))
    V = [[centre] * n] + [[bm.verts.new(p) for p in row[:n]] for row in rows[1:]]
    for j in range(len(V) - 1):
        for i in range(n):
            q = (i + 1) % n
            f = bm.faces.new((centre, V[1][i], V[1][q]) if j == 0 else (V[j][i], V[j + 1][i], V[j + 1][q], V[j][q]))
            for loop in f.loops:
                loop[uv].uv = loop.vert.co.xy
    o = k.add(bm, "tint_pile", keep_uv=True, soft=True)
    k.paint(o, lambda x, y, _z: (0.55 + 0.45 * doux(min(abs(math.hypot(x, y) - r) for r in (0.65, 0.69)) / 0.011),) * 3)


@piece("tapis_couloir_80", "Tapis de couloir à chevrons", "textile", "rug", mount="rug", styles=["scandinave", "industriel"],
       variants=[("gris", "Gris ardoise", "#7b8188"), ("sable", "Sable", "#cbb48e"), ("sauge", "Vert sauge", "#8f9c84"), ("brique", "Brique", "#a9614a")], tags=["tapis", "couloir", "chevrons", "entrée", "passage", "palier"])
def tapis_couloir_80(k):
    w, d, m, pas = 0.8, 2.1, 0.2, 0.06

    def zigzag(x, _y=0):
        return 0.1 * (2 * abs((x / m) % 1 - 0.5) - 0.5) * 2

    def zone(x, y):
        t = (y - zigzag(x)) / pas
        i = math.floor(t)
        return ("lib_weave", ECRU) if i % 2 else ("tint_linen", None)
    ys = [j * pas for j in range(-20, 21)]
    tapis(k, w, d, 0.008, zone, regle(-w / 2, w / 2, 0.1, [i * m / 2 for i in range(-4, 5)]), ys, glisse=zigzag, rond=0.007, main=0.003)
    franges(k, w, d / 2, 0.05, 0.016, 0.002, "lib_weave", ECRU)


@piece("tapis_damier_160", "Tapis damier", "textile", "rug", mount="rug", styles=["scandinave", "industriel"],
       variants=[("terracotta", "Terracotta", "#c07f62"), ("sauge", "Vert sauge", "#93a188"), ("sable", "Sable", "#cdb48d"), ("noir", "Noir", "#3a3836")], tags=["tapis", "damier", "carreaux", "laine", "salon", "chambre", "bureau"])
def tapis_damier_160(k):
    w, d, nx, ny = 1.6, 2.3, 7, 10
    px, py = w / nx, d / ny

    def ecart(v, p, n):
        return abs((v / p + n / 2 + 0.5) % 1 - 0.5) * p

    def zone(x, y):
        return ("lib_fiber", "#f0e8d9") if (math.floor(x / px + nx / 2) + math.floor(y / py + ny / 2)) % 2 else ("tint_pile", None)

    def relief(x, y):
        return -0.0048 * (1 - doux(min(ecart(x, px, nx), ecart(y, py, ny)) / 0.012))
    xs = regle(-w / 2, w / 2, 0.11, [(i - nx / 2) * px + e for i in range(1, nx) for e in (-0.011, 0, 0.011)])
    ys = regle(-d / 2, d / 2, 0.11, [(j - ny / 2) * py + e for j in range(1, ny) for e in (-0.011, 0, 0.011)])
    tapis(k, w, d, 0.0145, zone, xs, ys, relief=relief, coin=0.02, main=0.007)


def dedans(poly, x, y):
    """Le point est-il dans le polygone ?"""
    pair = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            pair = not pair
    return pair


def distance(poly, x, y):
    """Distance du point au bord du polygone."""
    best = 1e9
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = x1 - x0, y1 - y0
        t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy + 1e-12)))
        best = min(best, math.hypot(x - x0 - t * dx, y - y0 - t * dy))
    return best


def galet(points, pas=0.07):
    """Contour souple fermé passant par quelques points."""
    return [(p.x, p.y) for p in smooth_path([(x, y, 0) for x, y in points], pas, closed=True)]


def decouper(contour, formes, pas, bande):
    """Triangule l'intérieur d'un contour en suivant les limites des formes, avec des points serrés de part et d'autre."""
    pts, aretes, serres = [], [], []
    for poly in (contour, *formes):
        n = len(poly)
        aretes += [(len(pts) + i, len(pts) + (i + 1) % n) for i in range(n)]
        pts += poly
        for i, (x, y) in enumerate(poly):
            tx, ty = poly[(i + 1) % n][0] - poly[i - 1][0], poly[(i + 1) % n][1] - poly[i - 1][1]
            lg = math.hypot(tx, ty) or 1
            serres += [(x + s * bande * ty / lg, y - s * bande * tx / lg) for s in (-1, 1)]
    xs, ys = [p[0] for p in contour], [p[1] for p in contour]
    libres = [(x + (0.5 * pas if j % 2 else 0), y) for j, y in enumerate(regle(min(ys), max(ys), pas)) for x in regle(min(xs), max(xs), pas)]
    libres = [p for p in libres if dedans(contour, *p) and min(distance(f, *p) for f in (contour, *formes)) > 0.7 * pas]
    serres = [p for p in serres if dedans(contour, *p) and min(distance(f, *p) for f in (contour, *formes)) > 0.8 * bande]
    V, _, F, *_ = delaunay_2d_cdt([Vector(p) for p in pts + serres + libres], aretes, [], 0, 1e-5)
    bm = bmesh.new()
    verts = [bm.verts.new((v.x, v.y, 0)) for v in V]
    for f in F:
        c = sum((V[i] for i in f), Vector((0, 0))) / len(f)
        if dedans(contour, c.x, c.y):
            face = bm.faces.new([verts[i] for i in f])
            face.normal_update()
            if face.normal.z < 0:
                face.normal_flip()
    return bm


@piece("tapis_organique_200", "Tapis galet à grandes formes", "textile", "rug", mount="rug", styles=["scandinave"],
       variants=[("ecru", "Écru", "#eae1d0"), ("sable", "Sable", "#d6c3a3"), ("sauge", "Vert sauge", "#aab49c"), ("bleu", "Bleu gris", "#9fb0bc")], tags=["tapis", "forme libre", "galet", "organique", "laine", "salon", "chambre"])
def tapis_organique_200(k):
    def debout(points, *pas):
        """Dessiné couché : tourné d'un quart de tour, le tapis fait 2 m de large et 2,7 m de long comme les autres."""
        return galet([(-y, x) for x, y in points], *pas)
    contour = debout([(-0.93, 0.62), (-0.5, 0.96), (0.1, 0.9), (0.62, 0.99), (1.12, 0.78), (1.35, 0.25), (1.18, -0.28), (1.24, -0.72), (0.78, -0.97), (0.2, -0.86), (-0.38, -0.98), (-0.98, -0.88), (-1.33, -0.42), (-1.2, 0.12)])
    formes = [(debout([(-1.6, 0.75), (-0.75, 0.55), (-0.28, 0.3), (-0.2, -0.1), (-0.55, -0.32), (-1.0, -0.2), (-1.6, -0.35)]), "#c9835f"),
              (debout([(0.35, 1.2), (0.3, 0.72), (0.55, 0.42), (0.95, 0.4), (1.3, 0.18), (1.7, 0.5), (1.4, 1.2)]), "#7f8f7a"),
              (debout([(-0.62, -1.2), (-0.5, -0.72), (-0.12, -0.52), (0.38, -0.56), (0.62, -0.3), (1.0, -0.34), (1.6, -0.5), (1.4, -1.3)]), "#d9b98c"),
              (debout([(0.12, 0.2), (0.38, 0.3), (0.6, 0.12), (0.52, -0.12), (0.24, -0.16), (0.06, 0.0)], 0.05), "#403a35")]
    bords = [f for f, _ in formes]

    def zone(x, y):
        c = next((c for f, c in formes[::-1] if dedans(f, x, y)), None)
        return ("lib_fiber", c) if c else ("tint_pile", None)

    def hauteur(x, y):
        t = min(1.0, distance(contour, x, y) / 0.014)
        return 0.0155 * math.sqrt(1 - (1 - t) ** 2) - 0.0055 * (1 - doux(min(distance(f, x, y) for f in bords) / 0.012)) * t
    nouer(k, decouper(contour, bords, 0.115, 0.013), zone, hauteur, main=0.002, ombre=lambda x, y: 0.62 + 0.38 * doux(min(distance(f, x, y) for f in bords) / 0.012))


@piece("tapis_kilim_160", "Tapis kilim", "textile", "rug", mount="rug", styles=["classique", "scandinave", "industriel"],
       variants=[("terracotta", "Terracotta", "#b4603f"), ("ocre", "Ocre", "#c4924a"), ("bleu", "Bleu canard", "#4f7280"), ("sable", "Sable", "#d3bd99")], tags=["tapis", "kilim", "géométrique", "laine", "salon", "bureau", "entrée"])
def tapis_kilim_160(k):
    nx, ny, w, d = 40, 54, 1.6, 2.16
    NUIT, OCRE, SAUGE = "#2f3338", "#d0a051", "#8a9a86"

    def couleur(i, j):
        """Case du métier : losanges à gradins, dents sur les côtés, bandes aux bouts."""
        x, y = abs(i + 0.5 - nx / 2), j + 0.5 - ny / 2
        bout, cote = ny / 2 - abs(y), nx / 2 - x
        if bout < 1:
            return NUIT
        if bout < 4:
            return ECRU if (int(i / 2) + int(bout)) % 2 else OCRE
        if bout < 5:
            return NUIT
        if cote < 1:
            return NUIT
        if cote < 5:                                          # dents : triangles à gradins
            return ECRU if cote - 1 < 4 - abs((j - 5) % 8 - 3.5) else NUIT
        yy = (y + 22) % 44 - 22 if abs(y) < 22 else y
        m = 15.5                                              # trois losanges le long de l'axe
        q = min(abs(yy - c) for c in (-m, 0, m))
        r = x / 1.75 + q
        for seuil, c in ((1.2, ECRU), (2.4, NUIT), (3.8, None), (5.0, OCRE), (6.2, NUIT), (7.4, ECRU)):
            if r < seuil:
                return c
        p = abs(abs(yy) - m / 2) + abs(x - 11.5) / 1.4        # petits losanges entre les grands
        return NUIT if p < 1.1 else SAUGE if p < 2.3 else ECRU if p < 3.4 else None
    cases = [[couleur(i, j) for i in range(nx)] for j in range(ny)]
    libre, lots = [[True] * nx for _ in range(ny)], {"tint_linen": [], "lib_weave": []}
    for j in range(ny):                                       # rectangles de même couleur, les plus grands possible
        for i in range(nx):
            if not libre[j][i]:
                continue
            c, i1, j1 = cases[j][i], i, j
            while i1 < nx and libre[j][i1] and cases[j][i1] == c:
                i1 += 1
            while j1 < ny and all(libre[j1][q] and cases[j1][q] == c for q in range(i, i1)):
                j1 += 1
            for q in range(j, j1):
                libre[q][i:i1] = [False] * (i1 - i)
            lots["lib_weave" if c else "tint_linen"].append((i, i1, j, j1, c))
    ep = 0.008
    for mat, rects in lots.items():
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        for i0, i1, j0, j1, _ in rects:
            f = bm.faces.new([bm.verts.new(((i / nx - 0.5) * w, (j / ny - 0.5) * d, ep)) for i, j in ((i0, j0), (i1, j0), (i1, j1), (i0, j1))])
            for loop in f.loops:
                loop[uv].uv = loop.vert.co.xy
        teindre(k.add(bm, mat, keep_uv=True), [r[4] for r in rects])
    k.plate(w + 0.004, d + 0.004, ep - 0.0006, (0, 0, 0), "lib_weave", corner=0.004, r=0.003, n=2, color=NUIT)
    noeuds, brins = [], []
    for s in (-1, 1):                                         # franges nouées par paquets
        for i in range(40):
            x = (i + 0.5) / 40 * (w - 0.02) - w / 2 + 0.01
            noeuds.append([(x, s * (d / 2 - 0.004), 0.005), (x, s * (d / 2 + 0.008), 0.0055), (x, s * (d / 2 + 0.018), 0.004)])
            for q in (-1, 1):
                e = q * k.rng.uniform(0.003, 0.012)
                brins.append([(x, s * (d / 2 + 0.012), 0.004), (x + e, s * (d / 2 + k.rng.uniform(0.06, 0.072)), 0.0022)])
    k.strands(noeuds, 0.0042, "lib_weave", 5, "#e9dfc9")
    k.strands(brins, (0.0028, 0.0018), "lib_weave", 3, "#e9dfc9")


# --------------------------------------------------------------------------- rideaux et stores
# La tringle est l'axe y = 0, le mur est à y = MUR. Un pan est une nappe plissée : les plis viennent d'un cosinus, un peu déréglé vers le bas.

MUR = 0.078
TEINTES = [("lin", "Lin naturel", "#dccdb3"), ("blanc", "Blanc cassé", "#f2ede2"), ("sauge", "Vert sauge", "#9aa88f"), ("terracotta", "Terracotta", "#bd7d5f")]
ETAGES = (0, 0.035, 0.17, 0.34, 0.52, 0.7, 0.85, 0.945, 0.98, 1)


def pan(k, mat, h, plis, place, ampl, cols=7, z=0.0, y=0.0, etages=ETAGES, epais=0.0026, libre=1.0, couleur=None, ondule=0.0):
    """Pan de rideau. Selon la hauteur t (0 en bas, 1 en haut) : place(t) -> (x gauche, x droite), ampl(t) -> profondeur des plis,
    couleur(t) -> teinte de la bande de tissu ; ondule = bord haut festonné entre deux attaches."""
    force, derive = ([k.rng.uniform(-1, 1) for _ in range(plis + 1)] for _ in range(2))
    rangs = []
    for t in etages:
        (x0, x1), mou, rang = place(t), libre * (1 - t) ** 0.8, []
        for i in range(plis * cols + 1):
            s = i / cols
            p = min(int(s), plis - 1)
            f, d = (v[p] + (v[p + 1] - v[p]) * (s - p) for v in (force, derive))
            phi = math.tau * s + 0.75 * mou * d
            x = x0 + (x1 - x0) / plis * (s + 0.06 * mou * f * min(1, 3 * s, 3 * (plis - s)) - 0.035 * math.sin(2 * phi))
            rang.append((x, y - ampl(t) * (1 + (0.06 + 0.2 * mou) * f) * math.cos(phi), z + h * t - ondule * t ** 30 * (0.5 + 0.5 * math.cos(phi))))
        rangs.append(rang)
    me = k.sheet(rangs, mat, thick=epais, soft=True).data
    for f in me.polygons:                                     # le tissu laisse passer du jour : l'ombre cuite au fond des plis est à moitié rattrapée
        t = (f.center.z - z) / h
        base, creux = linear(couleur(t)) if couleur and couleur(t) else (1, 1, 1), max(ampl(min(1, max(0, t))), 1e-3)
        for li, vi in zip(f.loop_indices, f.vertices):
            q = 1.22 + 0.55 * doux(0.5 + 0.55 * (me.vertices[vi].co.y - y) / creux)
            me.attributes["tone"].data[li].color = (*(c * q for c in base), 1)


def anneaux(k, xs, z, r, gros, mat):
    """Anneaux enfilés sur la tringle."""
    k.strands([[(x, r * math.cos(a), z + r * math.sin(a)) for a in (math.tau * i / 9 for i in range(9))] for x in xs], gros, mat, 4, closed=True)


def tringle(k, long, z, r, mat, embout="boule", supports=(-0.86, 0.86)):
    """Barre ronde, embouts et supports fixés au mur."""
    k.cyl(r, r, long, (-long / 2, 0, z), mat, seg=14, bevel=0.001, rot=(0, 90, 0))
    for s in (-1, 1):
        if embout == "boule":
            k.lathe([(0, 0), (r * 1.15, 0.001), (r * 1.15, 0.007), (r * 0.7, 0.011), (r * 1.35, 0.018), (r * 1.85, 0.029), (r * 1.6, 0.042), (r * 0.8, 0.049), (0, 0.051)], (s * long / 2, 0, z), mat, seg=16, rot=(0, s * 90, 0))
        else:
            k.lathe([(0, 0), (r * 1.25, 0.0005), (r * 1.3, 0.003), (r * 1.3, 0.02), (r * 1.1, 0.023), (0, 0.0235)], (s * long / 2, 0, z), mat, seg=16, rot=(0, s * 90, 0))
    for x in supports:
        k.cyl(0.017, 0.017, 0.006, (x, MUR, z), mat, seg=16, bevel=0.0015, rot=(90, 0, 0))
        k.cyl(0.0052, 0.0052, MUR - 0.004, (x, MUR - 0.003, z), mat, seg=10, bevel=0, rot=(90, 0, 0))
        k.cyl(r + 0.0035, r + 0.0035, 0.012, (x - 0.006, 0, z), mat, seg=14, bevel=0.001, rot=(0, 90, 0))


@piece("rideaux_lin_150", "Rideaux en lin à anneaux", "textile", "curtain", mount="wall", mount_height=0.02, styles=["scandinave", "industriel"],
       variants=TEINTES, tags=["rideaux", "lin", "anneaux", "tringle", "fenêtre", "baie", "salon", "chambre"])
def rideaux_lin_150(k):
    haut, tete = 2.32, 2.292
    tringle(k, 2.06, haut, 0.0125, "lib_metal_black", "cylindre", (-0.66, 0.66))
    for s in (-1, 1):
        def place(t, s=s):
            a, b = 0.695 - 0.012 * (1 - t), 1.015 + 0.018 * (1 - t)
            return (a, b) if s > 0 else (-b, -a)
        pan(k, "tint_linen", tete, 6, place, lambda t: 0.013 + 0.026 * doux((1 - t) / 0.3) + 0.005 * (1 - t), ondule=0.013)
        x0, x1 = place(1)
        anneaux(k, [x0 + (x1 - x0) * (p + 0.5) / 6 for p in range(6)], haut - 0.0065, 0.0215, 0.0021, "lib_metal_black")


@piece("rideaux_velours_150", "Rideaux de velours à embrasses", "textile", "curtain", mount="wall", mount_height=0.02, styles=["classique"],
       variants=[("sapin", "Vert sapin", "#48604f"), ("nuit", "Bleu nuit", "#3a4a63"), ("ocre", "Ocre", "#b98a46"), ("rose", "Vieux rose", "#bb8b80")], tags=["rideaux", "velours", "œillets", "embrasse", "tringle", "salon", "chambre"])
def rideaux_velours_150(k):
    haut, noeud = 2.305, 0.41
    tringle(k, 2.02, haut, 0.014, "lib_brass", "boule", (-0.62, 0.62))
    etages, plis = (0, 0.035, 0.2, 0.36, 0.41, 0.46, 0.58, 0.75, 0.93, 1), 5

    def serre(t):                                             # 1 à hauteur de l'embrasse
        return (1 - min(1, (t - noeud) / (1 - noeud))) ** 2.4 if t > noeud else 1 - 0.62 * doux((noeud - t) / noeud)
    for s in (-1, 1):
        def place(t, s=s):
            a, b = 0.655 + 0.245 * serre(t), 1.0 + 0.028 * serre(t)
            return (a, b) if s > 0 else (-b, -a)
        pan(k, "tint_velvet", 2.342, plis, place, lambda t: 0.036 - 0.018 * serre(t) ** 3 + 0.006 * (1 - t), cols=6, etages=etages, libre=0.8)
        x0, x1 = place(1)
        anneaux(k, [x0 + (x1 - x0) * (p + q) / plis for p in range(plis) for q in (0.25, 0.75)], haut, 0.0205, 0.0034, "lib_brass")
        x0, x1 = place(noeud)
        c, r = (x0 + x1) / 2, (x1 - x0) / 2 + 0.008
        bande = []
        for e in (-0.03, -0.022, 0.022, 0.03):                # embrasse : bande de velours qui remonte vers le mur
            bande.append([(c + r * math.cos(a), 0.004 + (0.04 if abs(e) < 0.029 else 0.037) * math.sin(a), 2.342 * noeud + e + 0.03 * s * math.cos(a)) for a in (math.tau * i / 16 for i in range(17))])
        k.sheet(bande, "tint_velvet", thick=0.003, soft=True)
        k.tube([(s * 1.045, MUR, 2.342 * noeud + 0.035), (s * 1.045, 0.03, 2.342 * noeud + 0.035), (s * 1.045, 0.014, 2.342 * noeud + 0.045)], 0.0045, "lib_brass", seg=6)
        k.sphere(0.009, (s * 1.045, 0.012, 2.342 * noeud + 0.038), "lib_brass", sub=1)
        k.cyl(0.016, 0.016, 0.005, (s * 1.045, MUR, 2.342 * noeud + 0.035), "lib_brass", seg=12, bevel=0.001, rot=(90, 0, 0))


@piece("voilage_150", "Voilage clair", "textile", "curtain", mount="wall", mount_height=0.02, styles=[],
       variants=[("blanc", "Blanc", "#fbf9f4"), ("ecru", "Écru", "#eee3cc"), ("gris", "Gris perle", "#d3d5d6"), ("sauge", "Vert sauge", "#c0cbb8")], tags=["voilage", "voile", "transparent", "rideau", "fenêtre", "baie", "lumière"])
def voilage_150(k):
    haut = 2.325
    tringle(k, 2.0, haut, 0.009, "lib_plastic", "cylindre", (-0.97, 0, 0.97))
    pan(k, "tint_voile", 2.345, 21, lambda t: (-0.965, 0.965), lambda t: 0.012 + 0.018 * doux((1 - t) / 0.25) + 0.006 * (1 - t), cols=6, epais=0, libre=1.2)
    for z0, z1, y in ((0, 0.05, 0.0012), (2.302, 2.345, 0.0)):  # ourlet et fourreau : le tissu y est double
        etat = k.rng.getstate()
        pan(k, "tint_voile", z1 - z0, 21, lambda t: (-0.965, 0.965), lambda t, b=z0: 0.0355 if b < 1 else 0.0125, cols=6, z=z0, y=y, etages=(0, 1), epais=0, libre=0)
        k.rng.setstate(etat)


@piece("rideaux_lin_100", "Rideaux à pattes", "textile", "curtain", mount="wall", mount_height=0.02, styles=["scandinave", "classique"],
       variants=[("blanc", "Blanc cassé", "#f2ede2"), ("lin", "Lin naturel", "#dccdb3"), ("bleu", "Bleu gris", "#94a6b4"), ("rose", "Rose poudré", "#dcb7a9")], tags=["rideaux", "pattes", "lin", "tringle bois", "fenêtre", "chambre", "bureau"])
def rideaux_lin_100(k):
    haut, tete, plis = 2.272, 2.2, 5
    tringle(k, 1.4, haut, 0.0145, "lib_oak", "boule", (-0.425, 0.425))
    for s in (-1, 1):
        def place(t, s=s):
            a, b = 0.455 - 0.01 * (1 - t), 0.69 + 0.016 * (1 - t)
            return (a, b) if s > 0 else (-b, -a)

        def prof(t):
            return 0.021 + 0.017 * doux((1 - t) / 0.35)
        pan(k, "tint_linen", tete, plis, place, prof, etages=(0, 0.035, 0.13, 0.136, 0.3, 0.5, 0.7, 0.86, 0.96, 1), couleur=lambda t: "#cbb498" if t < 0.13 else "#a08768" if t < 0.136 else None)
        x0, x1 = place(1)
        for p in range(plis + 1):                             # pattes : boucles de tissu passées sur la tringle, cousues au sommet des plis
            x = x0 + (x1 - x0) * min(max(p / plis, 0.05), 0.95)
            tour = [(-0.0215, tete - 0.03), (-0.0225, tete), (-0.0185, haut - 0.012), *((0.0165 * math.cos(a), haut + 0.0165 * math.sin(a)) for a in (math.pi * (1 - q / 5) for q in range(6))), (0.0165, haut - 0.014), (0.004, tete + 0.012), (-0.017, tete - 0.02)]
            k.sheet([[(x + e, y, z) for e in (-0.016, 0.016)] for y, z in tour], "tint_linen", thick=0.0022, soft=True, color="#e9e6e0")


@piece("rideaux_courts_100", "Rideaux courts à volant", "textile", "curtain", mount="wall", mount_height=0.8, styles=["classique", "scandinave"],
       variants=[("ecru", "Écru", "#efe5d3"), ("ciel", "Bleu ciel", "#a8bfcd"), ("rose", "Rose poudré", "#e0bcb0"), ("moutarde", "Moutarde", "#d1a654")], tags=["rideaux", "courts", "volant", "coton", "fenêtre", "chambre", "enfant", "cuisine"])
def rideaux_courts_100(k):
    haut, couture = 1.505, 0.175
    tringle(k, 1.32, haut, 0.0095, "lib_wood_painted", "boule", (-0.44, 0.44))
    for s in (-1, 1):
        def place(t, s=s):
            a, b = 0.4 - 0.02 * (1 - t), 0.645 + 0.015 * (1 - t)
            return (a, b) if s > 0 else (-b, -a)

        def prof(t):                                          # fronces serrées sur la tringle, tête en petit volant
            return 0.013 + 0.004 * doux((t - 0.975) / 0.02) + 0.021 * doux((0.955 - t) / 0.3)
        pan(k, "tint_cotton", 1.545 - couture, 6, place, prof, cols=6, z=couture, etages=(0, 0.15, 0.4, 0.65, 0.84, 0.945, 0.968, 0.985, 1))
        x0, x1 = place(0)
        pan(k, "tint_cotton", couture + 0.012, 10, lambda t, a=x0, b=x1: (a - 0.014 * (1 - t), b + 0.014 * (1 - t)), lambda t: 0.007 + 0.032 * doux((1 - t) / 0.75), cols=5, y=-0.012, etages=(0, 0.09, 0.45, 0.85, 1), libre=0.7)


@piece("store_bateau_90", "Store bateau", "textile", "curtain", mount="wall", mount_height=1.72, styles=["scandinave", "classique"],
       variants=[("lin", "Lin naturel", "#d8c9ae"), ("blanc", "Blanc cassé", "#f2ede2"), ("sauge", "Vert sauge", "#9aa88f"), ("marine", "Bleu marine", "#4a5b75")], tags=["store", "bateau", "lin", "fenêtre", "cuisine", "chambre", "bureau"])
def store_bateau_90(k):
    w, h, y0, plis = 0.95, 0.55, -0.026, 4
    k.box((w - 0.01, 0.03, 0.028), (0, 0.004, h - 0.031), "lib_pine", r=0.002)
    profil = [(0.012, h - 0.0015), (y0 + 0.006, h - 0.0005), (y0, h - 0.006), (y0 - 0.001, h - 0.09), (y0 - 0.003, h - 0.18), (y0 - 0.006, h - 0.27)]
    z = h - 0.27
    for p in range(plis):                                     # chaque pli pend devant le précédent, plus bas et plus en avant
        f = 0.012 * p
        profil += [(y0 - 0.026 - f, z - 0.03), (y0 - 0.036 - f, z - 0.067), (y0 - 0.031 - f, z - 0.09), (y0 - 0.019 - f, z - 0.097), (y0 - 0.008 - f, z - 0.082), (y0 - 0.006 - f, z - 0.056)]
        z -= 0.043
    profil = profil[:-2] + [(y0 - 0.012 - f, z - 0.045 + 0.006)]
    bas = min(q[1] for q in profil)
    profil = [(y, zz + (0 - bas) * doux((h - 0.27 - zz) / 0.08) * (0.0 if zz > h - 0.27 else 1.0)) for y, zz in profil]
    xs = [-w / 2, -w / 2 + 0.05, -w / 2 + 0.0505, -w / 2 + 0.075, -w / 2 + 0.0755, -w / 4, 0, w / 4, w / 2 - 0.0755, w / 2 - 0.075, w / 2 - 0.0505, w / 2 - 0.05, w / 2]
    graine = Vector((k.rng.uniform(-9, 9), k.rng.uniform(-9, 9), 0))

    def point(x, y, zz, j):
        bas = doux((h - 0.3 - zz) / 0.15)                     # le tissu creuse entre les cordons, surtout dans les plis
        return (x, y - bas * 0.006 * noise.noise(Vector((x / 0.2, j * 0.4, 1)) + graine), zz - 0.009 * bas * (1 - (2 * abs(abs(x) - w / 4) / (w / 2)) ** 2 if abs(x) < w / 2 else 0) + 0.004 * bas * noise.noise(Vector((x / 0.25, j * 0.35, 5)) + graine))
    rangs = [[point(x, y, zz, j) for x in xs] for j, (y, zz) in enumerate(profil)]
    o = k.sheet(rangs[::-1], "tint_linen", thick=0.0022, soft=True)
    k.paint(o, lambda x, y, zz: linear("#a98f6e") if w / 2 - 0.0752 < abs(x) < w / 2 - 0.0503 else (1, 1, 1))
    for x in (-w / 2 + 0.16, 0, w / 2 - 0.16):                # cordons de levage, au dos
        k.tube([(x, 0.003, h - 0.03), (x, 0.002, 0.2)], 0.0012, "lib_cotton", seg=5)
    x = w / 2 - 0.02
    k.tube([(x, y0 + 0.012, h - 0.034), (x + 0.004, y0 + 0.014, h - 0.2), (x + 0.002, y0 + 0.012, 0.075)], 0.0016, "lib_cotton", seg=5, smooth=0.05)
    k.lathe([(0, 0), (0.007, 0.002), (0.0085, 0.012), (0.004, 0.03), (0.0022, 0.036), (0, 0.037)], (x + 0.002, y0 + 0.012, 0.04), "lib_oak", seg=12)


@piece("store_venitien_90", "Store vénitien en bois", "textile", "curtain", mount="wall", mount_height=0.9, styles=["scandinave", "industriel", "classique"],
       variants=[("chene", "Chêne", "#c8a06f"), ("noyer", "Noyer", "#74492d"), ("blanc", "Blanc", "#efece5"), ("noir", "Noir", "#322f2d")], tags=["store", "vénitien", "bois", "lames", "fenêtre", "bureau", "cuisine", "salle de bain"])
def store_venitien_90(k):
    w, h, lame, pas, incline = 0.95, 1.3, 0.05, 0.0425, math.radians(24)
    k.box((w, 0.056, 0.052), (0, 0, h - 0.052), "tint_oak", r=0.002, grain=0)
    n = int((h - 0.052 - 0.05) / pas)
    for i in range(n):                                        # lames bombées, à peine ouvertes
        z, a, rangs = h - 0.052 - 0.032 - i * pas, incline + math.radians(k.rng.uniform(-0.8, 0.8)), []
        for q in (-0.5, -0.17, 0.17, 0.5):
            u, v = q * lame, 0.0028 * (1 - (2 * q) ** 2)
            rangs.append([(x, u * math.cos(a) - v * math.sin(a), z + u * math.sin(a) + v * math.cos(a)) for x in (-w / 2 + 0.004, w / 2 - 0.004)])
        o = k.sheet(rangs, "tint_oak", thick=0.0028)
        decale = k.rng.uniform(0, 3), k.rng.uniform(0, 3)
        for d in o.data.uv_layers[0].data:
            d.uv = (d.uv[0] + decale[0], d.uv[1] + decale[1])
    bas = h - 0.052 - 0.032 - n * pas
    k.box((w - 0.004, 0.05, 0.018), (0, 0, bas - 0.009), "tint_oak", r=0.003, grain=0)
    for x in (-0.33, 0.33):                                   # échelles : rubans devant et derrière
        for y in (-0.0262, 0.0262):
            k.box((0.022, 0.0007, h - 0.05 - bas), (x, y, bas), "lib_weave", r=0, color="#d8ccb6")
        k.box((0.024, 0.0555, 0.0012), (x, 0, bas - 0.0102), "lib_weave", r=0, color="#d8ccb6")
    for x, long in ((w / 2 - 0.07, 0.72), (w / 2 - 0.055, 0.66)):  # cordons de réglage et glands tournés
        k.tube([(x, -0.03, h - 0.05), (x, -0.032, h - 0.05 - long)], 0.0013, "lib_cotton", seg=5)
        k.lathe([(0, 0), (0.0065, 0.002), (0.0075, 0.012), (0.0035, 0.03), (0.002, 0.036), (0, 0.037)], (x, -0.032, h - 0.05 - long - 0.034), "tint_oak", seg=10)


# --------------------------------------------------------------------------- coussins et plaids
# Un coussin est gonflé à plat (face avant vers le haut), décoré, puis dressé : il penche vers l'arrière, comme contre un dossier.

def gonfler(k, w, h, mat, puff, bow=0.28, res=0.036, color=None):
    """Coussin à plat, centré. Rend la pièce, son nombre de mailles en largeur et la ligne de sa couture."""
    o = k.pillow(w, h, (0, 0, 0), mat, puff=puff, color=color, res=res, budget=4000, bow=bow)
    nx, ny = max(6, round(w / res)), max(6, round(h / res))
    tour = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
    return o, nx, [o.matrix_world @ o.data.vertices[j * (nx + 1) + i].co for i, j in tour]


def dresser(k, debut, h, penche=68, cap=0.0, at=(0, 0, 0), enfonce=0.012):
    """Dresse ce qui a été fait à plat depuis `debut`, penché vers l'arrière ; le bord du bas s'écrase un peu sous le poids."""
    k.group(debut, (0, 0, h / 2), (90, 0, 0))
    k.group(debut, at, (penche - 90, 0, cap))
    for o in k.parts[debut:]:
        retour = o.matrix_world.inverted()
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            v.co = retour @ Vector((p.x, p.y, max(p.z - enfonce, at[2])))


def broder(k, support, tiges, feuilles, vert, mat="lib_weave"):
    """Broderie en relief qui épouse le dessus d'un coussin. tiges = (points, rayon, couleur) ; feuilles = (x, y, angle, longueur, largeur, couleur)."""
    me = support.data
    arbre = BVHTree.FromPolygons([support.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])

    def pose(x, y, e):
        return (arbre.ray_cast(Vector((x, y, 1)), Vector((0, 0, -1)))[0] or arbre.find_nearest(Vector((x, y, 0.1)))[0]) + Vector((0, 0, e))
    for points, r, couleur in tiges:
        k.strands([[pose(x, y, r * 0.55) for x, y in (q[:2] for q in smooth_path([(*p, 0) for p in points], 0.018))]], r, mat, 5, couleur or vert)
    for couleur in dict.fromkeys(f[5] for f in feuilles):
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        for x, y, angle, long, large, c in feuilles:
            if c != couleur:
                continue
            a, rangs = math.radians(angle), []
            for i in range(6):
                t = i / 5
                m = large / 2 * math.sin(math.pi * min(0.985, 0.03 + t)) ** 0.75
                rangs.append([bm.verts.new(pose(x + t * long * math.cos(a) - s * m * math.sin(a), y + t * long * math.sin(a) + s * m * math.cos(a), 0.0022 if s == 0 else 0.0004)) for s in (-1, 0, 1)])
            for i in range(5):
                for s in range(2):
                    f = bm.faces.new((rangs[i][s], rangs[i + 1][s], rangs[i + 1][s + 1], rangs[i][s + 1]))
                    for lo, (u, v) in zip(f.loops, ((i, s), (i + 1, s), (i + 1, s + 1), (i, s + 1))):
                        lo[uv].uv = (u * long / 5, v * large / 2)
        k.add(bm, mat, color=couleur or vert, keep_uv=True, soft=True)


@piece("coussin_uni", "Coussin en velours à passepoil", "textile", "cushion", mount="surface", styles=["classique", "scandinave"],
       variants=[("ocre", "Ocre", "#c39347"), ("sauge", "Vert sauge", "#8d9c80"), ("terracotta", "Terracotta", "#b96f51"), ("nuit", "Bleu nuit", "#465873")], tags=["coussin", "velours", "passepoil", "canapé", "lit"])
def coussin_uni(k):
    _, _, couture = gonfler(k, 0.45, 0.45, "tint_velvet", 0.155, res=0.03)
    k.tube(couture, 0.0042, "tint_velvet", seg=6, closed=True, color="#cfcfcf")
    dresser(k, 0, 0.45)


@piece("coussin_raye", "Coussin rayé à franges", "textile", "cushion", mount="surface", styles=["scandinave", "classique"],
       variants=[("ecru", "Écru", "#ece3d2"), ("sable", "Sable", "#d2bd9b"), ("sauge", "Vert sauge", "#a9b59d"), ("rose", "Vieux rose", "#cda193")], tags=["coussin", "rayé", "rayures", "franges", "lin", "lombaire", "canapé", "lit"])
def coussin_raye(k):
    w, h = 0.52, 0.32
    o, nx, couture = gonfler(k, w, h, "tint_linen", 0.115, bow=0.41, res=0.0163)
    dessin = "....a.a....bbb.a.bbb....a.a...."                  # une lettre par rangée de mailles
    teintes = {"a": "#3f3a35", "b": "#b9825c"}
    teindre(o, [teintes.get(dessin[i * len(dessin) // nx]) for _ in range(len(o.data.polygons) // nx) for i in range(nx)])
    bouts = [p for p in couture if abs(p.x) > w / 2 - 0.02]
    brins = []
    for s in (-1, 1):
        bord = sorted((p for p in bouts if s * p.x > 0), key=lambda p: p.y)
        for i in range(26):
            q = (i + 0.5) / 26 * (len(bord) - 1)
            p, e = bord[int(q)].lerp(bord[min(int(q) + 1, len(bord) - 1)], q % 1), k.rng.uniform(-0.007, 0.007)
            brins.append([(p.x - s * 0.004, p.y, p.z), (p.x + s * 0.016, p.y + e * 0.5, p.z + e), (p.x + s * k.rng.uniform(0.03, 0.037), p.y + e - 0.004, p.z - 0.004 + e)])
    k.strands(brins, (0.0023, 0.0014), "lib_weave", 3, ECRU)
    dresser(k, 0, h, 64)


@piece("coussin_brode", "Coussin brodé d'une branche", "textile", "cushion", mount="surface", styles=["scandinave", "classique"],
       variants=[("ecru", "Écru", "#f0e8d9"), ("rose", "Rose poudré", "#e2c3b6"), ("ciel", "Bleu gris", "#a9b9c4"), ("moutarde", "Moutarde", "#d4ab5d")], tags=["coussin", "brodé", "broderie", "feuilles", "branche", "coton", "canapé", "lit", "chambre"])
def coussin_brode(k):
    o, _, couture = gonfler(k, 0.4, 0.4, "tint_cotton", 0.12, bow=0.2, res=0.031)
    volant, ph = [], k.rng.uniform(0, 6)                      # bord plat de 3 cm, comme une taie à volant
    for q in (-0.004, 0.012, 0.03):
        rang = []
        for i, p in enumerate([*couture, couture[0]]):
            m = max(abs(p.x), abs(p.y))
            rang.append((p.x + q * max(-1, min(1, p.x / m * 1.04)), p.y + q * max(-1, min(1, p.y / m * 1.04)), p.z + q / 0.03 * 0.0035 * math.sin(i * 0.9 + ph)))
        volant.append(rang)
    k.sheet(volant[::-1], "tint_cotton", thick=0.0022, soft=True)
    tige = [(-0.055, -0.15), (-0.03, -0.09), (0.0, -0.02), (0.012, 0.05), (0.0, 0.12), (-0.012, 0.15)]
    ligne = [(p.x, p.y) for p in smooth_path([(*p, 0) for p in tige], 0.0085)]
    vert, clair, ocre = "#6f7d5c", "#98a383", "#b9824f"
    feuilles, tiges = [(*ligne[-1], 96, 0.05, 0.02, clair)], [(tige, 0.0019, "#5d6a4d")]
    for n, i in enumerate(range(6, len(ligne) - 3, 4)):       # feuilles alternées, plus petites vers le haut
        s, t = (-1) ** n, i / len(ligne)
        (x, y), (a, b) = ligne[i], ligne[i + 2]
        cap, long = math.degrees(math.atan2(b - y, a - x)) + s * (52 - 14 * t), 0.082 - 0.032 * t
        feuilles.append((x, y, cap, long, long * 0.36, vert if n % 3 else clair))
    for s, i in ((1, 4), (-1, 12), (1, 22)):                  # brins à baies
        x, y = ligne[i]
        bout = (x + s * 0.055, y + 0.075)
        tiges.append(([(x, y), (x + s * 0.03, y + 0.03), bout], 0.0011, "#5d6a4d"))
        for dx, dy in ((0, 0), (s * 0.014, -0.014), (-s * 0.012, 0.012)):
            feuilles.append((bout[0] + dx - 0.006, bout[1] + dy, 0, 0.013, 0.014, ocre))
    broder(k, o, tiges, feuilles, vert)
    dresser(k, 0, 0.45, 66)


@piece("coussin_rond", "Coussin rond plissé", "textile", "cushion", mount="surface", styles=["classique", "scandinave"],
       variants=[("rose", "Vieux rose", "#c08e82"), ("sapin", "Vert sapin", "#5b7462"), ("ocre", "Ocre", "#c39347"), ("creme", "Crème", "#e9dfcc")], tags=["coussin", "rond", "plissé", "velours", "bouton", "canapé", "lit"])
def coussin_rond(k):
    r, ep, plis = 0.2, 0.135, 34
    for s in (1, -1):                                         # deux disques froncés autour d'un bouton, en léger tourbillon
        rangs = []
        for q in (1, 0.95, 0.82, 0.62, 0.42, 0.24, 0.1, 0.05):
            haut = ep / 2 * (1 - q ** 3) ** 0.55 * (1 - 0.42 * math.exp(-(q / 0.24) ** 2))
            creux = min(0.0075, 0.34 * math.tau * r * q / plis) * min(1, (1 - q) * 7)
            rangs.append([(r * q * math.cos(a), r * q * math.sin(a), ep / 2 + s * (haut - creux * (0, 1, 0.45)[i % 3]))
                          for i in range(plis * 3) for a in (s * (math.tau * i / (plis * 3) + 0.42 * (1 - q)),)])
        k.loft(rangs, "tint_velvet", caps=(False, True), closed=True, soft=True)
        k.lathe([(0, 0), (0.013, 0), (0.0165, 0.003), (0.0155, 0.0075), (0.009, 0.0105), (0, 0.0115)], (0, 0, ep / 2 + s * (ep * 0.27)), "tint_velvet", seg=16, rot=(0 if s > 0 else 180, 0, 0), color="#d5d5d5")
    k.tube([(r * math.cos(a), r * math.sin(a), ep / 2) for a in (math.tau * i / 48 for i in range(48))], 0.0045, "tint_velvet", seg=6, closed=True, color="#cfcfcf")
    dresser(k, 0, 2 * r, 68, enfonce=0.016)


@piece("duo_coussins", "Duo de coussins lin et bouclette", "textile", "cushion", mount="surface", styles=["scandinave", "classique", "industriel"],
       variants=[("sauge", "Vert sauge", "#97a58b"), ("terracotta", "Terracotta", "#b9775a"), ("sable", "Sable", "#cdb693"), ("nuit", "Bleu gris", "#74889a")], tags=["coussins", "duo", "lin", "bouclette", "canapé", "lit"])
def duo_coussins(k):
    _, _, couture = gonfler(k, 0.5, 0.5, "tint_linen", 0.16, res=0.034)
    k.tube(couture, 0.0032, "tint_linen", seg=5, closed=True, color="#d6d6d6")
    dresser(k, 0, 0.5, 72, cap=-3, at=(-0.075, 0.06, 0))
    debut = len(k.parts)
    gonfler(k, 0.4, 0.4, "lib_curl", 0.145, res=0.033, color="#f4eee2")
    dresser(k, debut, 0.4, 63, cap=9, at=(0.13, -0.105, 0))


@piece("plaid_plie", "Plaid plié à franges", "textile", "throw", mount="surface", styles=["scandinave", "classique"],
       variants=[("ecru", "Écru", "#ebe1cf"), ("camel", "Camel", "#bf9263"), ("sauge", "Vert sauge", "#9dab93"), ("gris", "Gris chiné", "#a3a19c")], tags=["plaid", "couverture", "plié", "laine", "franges", "rayures", "lit", "canapé"])
def plaid_plie(k):
    w, d, ep, nx = 0.42, 0.35, 0.088, 14
    o = serviette_pliee(k, w, d, ep, (0.02, 0, 0), "tint_linen", nx=nx)
    rayures = {2: "#6d5642", 4: "#8f7357", 5: "#8f7357", 7: "#6d5642"}   # rayures tissées près des franges ; bm_sheet alterne dessus et dessous
    teindre(o, [rayures.get(i) for _ in range(len(o.data.vertices) // (2 * (nx + 1)) - 1) for i in range(nx) for _ in range(2)])
    brins = []
    for c in range(4):
        z = ep * (c + 0.5) / 4
        for i in range(34):
            y, e = d * ((i + 0.5 + k.rng.uniform(-0.3, 0.3)) / 34 - 0.5) * 0.95, k.rng.uniform(-0.008, 0.008)
            loin, bas = k.rng.uniform(0.012, 0.024), max(0.002, z - k.rng.uniform(0.026, 0.04))
            brins.append([(0.024 - w / 2 + dx, y + dy, zz) for dx, dy, zz in ((0, 0, z), (-loin * 0.7, e * 0.2, z), (-loin * 1.25, e * 0.6, z - 0.3 * (z - bas)), (-loin * 1.4, e, bas))])
    k.strands(brins, (0.0017, 0.0012), "tint_linen", 3)


@piece("plaid_tricot", "Plaid en grosse maille", "textile", "throw", mount="surface", styles=["scandinave"],
       variants=[("ecru", "Écru", "#ece3d3"), ("moutarde", "Moutarde", "#cda04c"), ("rose", "Vieux rose", "#c99c8d"), ("gris", "Gris chiné", "#a5a39d")], tags=["plaid", "couverture", "tricot", "grosse maille", "laine", "jeté", "lit", "canapé"])
def plaid_tricot(k):
    """Tricot géant : chaque maille est un vrai V de laine de 7 cm, posé sur une étoffe qui fait de grands plis."""
    cols, rangs, cw, rp, n = 8, 16, 0.078, 0.061, 90
    large, long, profils, bm = cols * cw, rangs * rp, {}, bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    def coupe(t):
        """Coupe en travers : plis hauts et serrés d'un côté, ouverts de l'autre, à largeur de tissu constante."""
        if t not in profils:
            haut = 0.094 - 0.05 * t
            zs = [haut * (0.5 - 0.5 * math.cos(math.tau * 1.9 * i / n + 0.5 + 0.8 * t)) for i in range(n + 1)]
            ys = [0.0]
            for a, b in zip(zs, zs[1:]):
                ys.append(ys[-1] + math.sqrt((large / n) ** 2 - (b - a) ** 2))
            profils[t] = [(y - ys[-1] / 2, z) for y, z in zip(ys, zs)]
        return profils[t]

    def repere(u, s, leve):
        """Point du plaid et sa normale : u le long des rangs, s en travers, leve au-dessus de l'étoffe (m)."""
        t, q = u / long, s / large * n
        profil, i = coupe(round(t, 4)), min(max(int(q), 0), n - 1)
        (y0, z0), (y1, z1) = profil[i], profil[i + 1]
        normale = Vector((0, z0 - z1, y1 - y0)).normalized()
        centre = Vector((u - long / 2 + 0.035 * math.sin(4.5 * s / large + 1), y0 + (y1 - y0) * (q - i) + 0.045 * math.sin(3.2 * t + 0.3), 0.014 + z0 + (z1 - z0) * (q - i)))
        return centre + normale * leve, normale

    def brin(axe, ferme):
        """Brin de laine : le dessus bombé seulement (le dessous est caché), ou tout le tour sur les bords. axe = [(u, s, leve, rayon)]."""
        reperes, angles, anneaux = [repere(*q[:3]) for q in axe], [60 * i for i in range(6)] if ferme else [-34, 48, 132, 214], []
        for j, (c, normale) in enumerate(reperes):
            sens = (reperes[min(j + 1, len(axe) - 1)][0] - reperes[max(j - 1, 0)][0]).normalized()
            cote = sens.cross(normale).normalized()
            haut = cote.cross(sens)
            anneaux.append([bm.verts.new(c + (cote * math.cos(math.radians(a)) + haut * math.sin(math.radians(a))) * axe[j][3]) for a in angles])
        m, x, y = len(angles), k.rng.random(), k.rng.random()
        for j, (a, b) in enumerate(zip(anneaux, anneaux[1:])):
            for i in range(m if ferme else m - 1):            # texture à plat le long du brin, décalée de l'un à l'autre
                f = bm.faces.new((a[i], b[i], b[(i + 1) % m], a[(i + 1) % m]))
                for lo, (dj, di) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                    lo[uv].uv = (x + 0.03 * (j + dj), y + 0.026 * (i + di))
        if axe[0][1] < 0:                                     # bouts de la chaînette, aux quatre coins du plaid
            bm.faces.new(anneaux[0])
        if axe[-1][1] > large:
            bm.faces.new(anneaux[-1][::-1])

    for r in range(rangs):
        for c in range(cols):
            for cote in (-1, 1):                              # les deux jambes du V, glissées sous les mailles voisines aux deux bouts
                g = cw * k.rng.uniform(0.94, 1.07)
                brin([(rp * (r - 0.5 + 1.5 * t), cw * (c + 0.5 + cote * ecart), leve, g * rayon) for t, ecart, leve, rayon in ((0, 0.05, -0.006, 0.11), (0.34, 0.17, 0.008, 0.215), (0.7, 0.3, 0.009, 0.235), (1, 0.39, -0.007, 0.15))], (c, cote) in ((0, -1), (cols - 1, 1)))
    for u in (-0.2 * rp, long - 0.02 * rp):                   # chaînette des deux bords
        for c in range(cols):
            brin([(u + 0.1 * rp * (t - 0.5), cw * (c - 0.08 + 1.16 * t), leve, cw * rayon) for t, leve, rayon in ((0, -0.003, 0.13), (0.33, 0.007, 0.21), (0.67, 0.007, 0.21), (1, -0.003, 0.13))], True)
    eclaircir(k.add(bm, "tint_boucle", keep_uv=True, soft=True), 1.25)
    k.sheet([[tuple(repere(long * i / 6, large * (0.03 + 0.94 * j / cols), -0.004)[0]) for j in range(cols + 1)] for i in range(7)], "tint_boucle", color="#d2d2d2")
    k.group(0, rot=(0, 0, -7))
