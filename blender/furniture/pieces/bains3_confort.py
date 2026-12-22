"""Salle de bains, la suite de bains3.py : tapis de bain en relief, chauffage, appliques, miroir double."""
import math

import bmesh
from mathutils import Vector, noise

from kit import oval, piece, rounded_rect
from pieces.bains2 import cerclage, glace
from pieces.bains2_eau import FERS
from pieces.bains3 import linge, sur_barre
from pieces.entree import doux
from pieces.luminaires import METAUX

COTONS = [("ecru", "Écru", "#f2eada"),("sauge", "Vert sauge", "#a2ae95"), ("terracotta", "Terracotta", "#c18a6d"), ("bleu", "Bleu gris", "#8a9cab")]
GALETS = [("gris", "Gris galet", "#b5b2aa"), ("sable", "Sable", "#d2bf9f"), ("sauge", "Vert sauge", "#9fac94"), ("bleu", "Bleu gris", "#8697a6")]
CHAUFFE = [("blanc", "Blanc", "#f1efe9"), ("anthracite", "Anthracite", "#45494d"), ("noir", "Noir mat", "#27282a"), ("sauge", "Vert sauge", "#97a38c")]


# --------------------------------------------------------------------------- tapis de bain

def cordon(k, tours, pas, ep, n, mat):
    """Tapis rond fait d'un gros cordon tressé roulé en spirale et cousu ; le bout s'amincit et rentre sous le bord."""
    graine, coupe = Vector([k.rng.uniform(-50, 50) for _ in range(3)]), ((0.0, 0.4), (0.27, 0.94), (0.73, 0.94))
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    def sommet(i, s, z, a):
        reste = 1 - doux((a / n - 0.8) / 0.2) if i == tours - 1 else 1.0
        r, t = pas * (i + a / n + s * reste), math.tau * a / n
        x, y = r * math.cos(t), r * math.sin(t)
        f = 1 + 0.014 * noise.noise(Vector((x / 0.22, y / 0.22, 3)) + graine)
        bosse = 0.0016 * noise.noise(Vector((x / 0.06, y / 0.06, 0)) + graine) if z else 0
        return bm.verts.new((x * f, y * f, ep * z * (0.4 + 0.6 * reste) + bosse))
    V = [[[sommet(i, s, z, a) for s, z in coupe] for a in range(n)] for i in range(tours)]
    bord = [[sommet(tours - 1, s, z, a) for s, z in ((0.95, 0.5), (1.0, 0.0))] for a in range(n)]
    fin = bord[0][1]

    def rang(i, a):                                          # du creux du tour i au creux suivant, à l'angle a
        if a < n:
            return [*V[i][a], *([V[i + 1][a][0]] if i + 1 < tours else bord[a])]
        if i + 1 == tours:
            return [fin] * 5
        return [*V[i + 1][0], V[i + 2][0][0] if i + 2 < tours else fin]

    def face(coins):                                         # coins = [(sommet, uv), …] ; les points confondus disparaissent
        utiles = [c for j, c in enumerate(coins) if c[0] is not coins[j - 1][0]]
        if len(utiles) > 2:
            for loop, (_, co) in zip(bm.faces.new([v for v, _ in utiles]).loops, utiles):
                loop[uv].uv = co
    parts = (0, 0.27, 0.73, 0.95, 1.0)
    for i in range(tours):
        largeurs = parts if i + 1 == tours else (0, 0.27, 0.73, 1.0)
        for a in range(n):
            A, B = rang(i, a), rang(i, a + 1)
            va, vb = (0.69 * math.pi * pas * (i + 0.5 + q / n) ** 2 for q in (a, a + 1))       # longueur de cordon déroulée
            for j in range(len(A) - 1):
                u0, u1 = 0.02 * (i + largeurs[j]), 0.02 * (i + largeurs[j + 1])                  # une maille de 20 mm par cordon
                face([(A[j], (u0, va)), (A[j + 1], (u1, va)), (B[j + 1], (u1, vb)), (B[j], (u0, vb))])
    face([(V[-1][0][2], (0, 0)), (fin, (0.02, 0)), (bord[0][0], (0.02, 0.01))])
    tour = [V[0][a][0] for a in range(n)] + [V[1][0][0], V[0][0][2], V[0][0][1]]                 # départ du cordon, au centre
    centre = bm.verts.new((*(sum((v.co for v in tour), Vector()) / len(tour)).xy, 0.92 * ep))
    for p, q in zip(tour, tour[1:] + tour[:1]):
        face([(v, tuple(0.7 * c for c in v.co.xy)) for v in (centre, p, q)])
    return k.add(bm, mat, keep_uv=True, soft=True)


@piece("tapis_bain_rond", "Tapis de bain rond tressé", "bathroom", "rug", mount="rug", styles=["scandinave", "japandi", "bord-de-mer", "mediterraneen"], variants=[COTONS[1], COTONS[0], *COTONS[2:]],
       tags=["salle de bain", "tapis", "tapis de bain", "rond", "tressé", "coton", "douche", "lavabo"])
def tapis_bain_rond(k):
    pas = 0.029
    o = cordon(k, 14, pas, 0.018, 56, "tint_wool")
    # deux tours plus foncés ; au-delà de 1, on rattrape l'ombre cuite dans les creux
    k.paint(o, lambda x, y, z: (0.74 if 10 <= math.hypot(x, y) / pas - math.atan2(y, x) % math.tau / math.tau < 12 else 1.35,) * 3)


def rogner(poly, m, u):
    """Partie d'un polygone convexe située avant la droite qui passe par m, de normale u."""
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = (a - m).dot(u), (b - m).dot(u)
        if da <= 0:
            out.append(a)
        if da * db < 0:
            out.append(a.lerp(b, da / (da - db)))
    return out


def milieu(poly):
    """Centre de gravité d'un polygone."""
    aire, c = 0.0, Vector((0, 0))
    for a, b in zip(poly, poly[1:] + poly[:1]):
        s = a.x * b.y - b.x * a.y
        aire, c = aire + s, c + (a + b) * s
    return c / (3 * aire)


def arrondir(poly, n):
    """Coins adoucis, puis n points régulièrement espacés."""
    for _ in range(2):
        poly = [a.lerp(b, t) for a, b in zip(poly, poly[1:] + poly[:1]) for t in (0.25, 0.75)]
    cotes = [(b - a).length for a, b in zip(poly, poly[1:] + poly[:1])]
    out, pas, j, avant = [], sum(cotes) / n, 0, 0.0
    for i in range(n):
        while j < len(cotes) - 1 and avant + cotes[j] < i * pas:
            avant, j = avant + cotes[j], j + 1
        out.append(poly[j].lerp(poly[(j + 1) % len(poly)], (i * pas - avant) / max(cotes[j], 1e-9)))
    return out


def dalles(rng, w, d, colonnes, rangees, rayon, jeu):
    """Pavage de galets : cellules inégales, espacées de `jeu`, rondes vers le dehors. Rend [(centre, contour de 14 points), …]."""
    cadre = [Vector(p) for p in rounded_rect(w, d, 0.05, 4)]
    pts = [Vector(((i + 0.5 * (j % 2) + 0.25 + rng.uniform(-0.42, 0.42)) / colonnes - 0.5, (j + 0.5 + rng.uniform(-0.38, 0.38)) / rangees - 0.5)) * 0.96 for j in range(rangees) for i in range(colonnes)]
    pts = [Vector((p.x * w, p.y * d)) for p in pts]

    def cellule(p, poly, marge):
        for q in pts:
            if q is not p and (q - p).length < 0.3:
                u = (q - p).normalized()
                poly = rogner(poly, (p + q) / 2 - u * marge, u)
        return poly
    for _ in range(3):
        pts = [milieu(cellule(p, cadre, 0)) for p in pts]
    return [(p, arrondir(cellule(p, [p + Vector((math.cos(t), math.sin(t))) * rayon for t in (math.tau * i / 24 for i in range(24))], jeu / 2), 14)) for p in pts]


@piece("tapis_bain_galets", "Tapis de bain galets", "bathroom", "rug", mount="rug", styles=["japandi", "contemporain", "bord-de-mer"], variants=GALETS,
       tags=["salle de bain", "tapis", "tapis de bain", "galets", "mousse", "douche", "baignoire"])
def tapis_bain_galets(k):
    m = "tint_velvet"
    k.prism(rounded_rect(0.75, 0.45, 0.05, 6), 0.0045, (0, 0, 0), m, r=0.0015, color="#a8a49c")
    for p, contour in dalles(k.rng, 0.765, 0.465, 8, 6, 0.057, 0.0055):
        h = k.rng.uniform(0.0165, 0.0215)
        c = milieu(contour)
        tours = [[(*(c + (q - c) * f), z * h) for q in contour] for f, z in ((0.965, 0.06), (1.0, 0.42), (0.9, 0.8), (0.58, 0.97))]
        k.loft([*tours, [(*c, h)]], m, caps=(False, False), color=k.rng.choice(("#ffffff", "#ffffff", "#ece8e0", "#d9d4ca", "#c6c0b4")), soft=True, grain=0)


@piece("tapis_bain_touffes", "Tapis de bain à touffes", "bathroom", "rug", mount="rug", styles=["scandinave", "mediterraneen", "bord-de-mer"], variants=[COTONS[2], COTONS[1], COTONS[3], COTONS[0]],
       tags=["salle de bain", "tapis", "tapis de bain", "touffes", "losanges", "coton", "franges", "berbère"])
def tapis_bain_touffes(k):
    w, d, lx, ly, n = 0.76, 0.5, 0.244, 0.226, 8
    graine = Vector([k.rng.uniform(-50, 50) for _ in range(3)])

    def flou(x, y, f=0.005):                                 # le tissu n'est jamais tout à fait droit
        return x + f * noise.noise(Vector((y / 0.09, 1, 0)) + graine), y + f * noise.noise(Vector((x / 0.11, 5, 0)) + graine)
    k.sheet([[(*flou(w * (i / 12 - 0.5), d * (j / 8 - 0.5)), 0.0062 - 0.0035 * (j in (0, 8) or i in (0, 12))) for i in range(13)] for j in range(9)], "lib_cotton", thick=0.0026, color="#e9e0cf")
    points = [(s * (w / 2 - 0.026), d * ((i + 0.5) / 22 - 0.5) * 0.96, 1.0) for s in (-1, 1) for i in range(22)]
    for a in range(-4, 5):                                   # croisillons : 8 touffes par côté de losange
        for b in range(-4, 5):
            x, y = lx * (a + b + 1) / 2, ly * (a - b) / 2
            points.append((x, y, 1.12))
            points += [(x + lx / 2 * i / n, y + s * ly / 2 * i / n, 1.0) for s in (-1, 1) for i in range(1, n)]
            points += [(x + lx / 2, y, 1.3)]                 # une touffe au cœur du losange
    bm = bmesh.new()
    for x, y, f in points:
        if abs(x) > w / 2 - (0.02 if f == 1.0 and abs(x) > w / 2 - 0.03 else 0.045) or abs(y) > d / 2 - 0.012:
            continue
        (x, y), r, h, cap = flou(x, y), 0.0128 * f * k.rng.uniform(0.9, 1.12), 0.0155 * k.rng.uniform(0.85, 1.15), k.rng.uniform(0, 60)
        tours = []
        for part, z in ((0.82, 0.004), (1.08, 0.55 * h + 0.003)):
            tours.append([bm.verts.new((x + r * part * g * math.cos(t), y + r * part * g * math.sin(t), z)) for g, t in ((k.rng.uniform(0.82, 1.14), math.radians(60 * i + cap)) for i in range(6))])
        haut = bm.verts.new((x + 0.1 * r * math.cos(cap), y + 0.1 * r * math.sin(cap), h + 0.004))
        for i in range(6):
            q = (i + 1) % 6
            bm.faces.new((tours[0][i], tours[0][q], tours[1][q], tours[1][i]))
            bm.faces.new((tours[1][i], tours[1][q], haut))
    o = k.add(bm, "tint_pile", soft=True, grain=0)
    k.paint(o, lambda _x, _y, z: (0.95 + 0.6 * doux(z / 0.015),) * 3)
    brins = []
    for s in (-1, 1):
        for i in range(26):
            y, e, fin = d * ((i + 0.5) / 26 - 0.5) * 0.97, k.rng.uniform(-0.007, 0.007), k.rng.uniform(0.036, 0.046)
            brins.append([(s * (w / 2 - 0.008), y, 0.0045), (s * (w / 2 + 0.45 * fin), y + 0.3 * e, 0.0034), (s * (w / 2 + fin), y + e, 0.0022)])
    k.strands(brins, (0.0024, 0.0017), "lib_cotton", 4, "#e9e0cf", caps=True)


# --------------------------------------------------------------------------- chauffage

def tete(k, at, rot):
    """Tête de robinet thermostatique : 55 mm le long de Z, bague de réglage cannelée."""
    k.lathe([(0, 0), (0.0125, 0), (0.0125, 0.008), (0.0205, 0.0115), (0.0228, 0.016), (0.0232, 0.03), (0.0215, 0.0315), (0.0215, 0.0335), (0.0232, 0.035), (0.0226, 0.047), (0.0205, 0.0525), (0.013, 0.0552), (0, 0.0556)], at, "lib_plastic", 22, rot=rot)


def rosette(k, x, z, r, mat, y=0.0):
    """Cache rond plaqué au mur."""
    k.cyl(r, r - 0.0015, 0.005, (x, y, z), mat, seg=18, rot=(90, 0, 0))


@piece("radiateur_fonte", "Radiateur en fonte à pieds", "bathroom", "radiator", styles=["classique", "retro", "industriel"],
       variants=[("ivoire", "Ivoire", "#ebe5d8"), ("fonte", "Gris fonte", "#65686a"), ("noir", "Noir mat", "#2d2e30"), ("sauge", "Vert sauge", "#97a38c")],
       tags=["radiateur", "fonte", "ancien", "chauffage", "salle de bain", "salon", "chambre", "entrée"])
def radiateur_fonte(k):
    c, n, pas, yc, zb, zt, R = "tint_lacquer", 10, 0.0585, 0.056, 0.098, 0.7, 0.046
    x0 = -(n - 1) * pas / 2

    def large(o, x, f):                                      # section aplatie : plus large que profonde
        for v in o.data.vertices:
            v.co.x = x + (v.co.x - x) * f
    for i in range(n):
        x = x0 + pas * i
        boucle, rayons = [], []
        for cy, cz, a0 in ((R - yc, zt - R, 180), (yc - R, zt - R, 90), (yc - R, zb + R, 0), (R - yc, zb + R, -90)):
            for j in range(4):
                a = math.radians(a0 - 30 * j)
                boucle.append((x, cy + R * math.cos(a), cz + R * math.sin(a)))
                rayons.append((0.0165, 0.0185, 0.0195, 0.0195)[j if a0 in (180, 0) else 3 - j])
        large(k.tube(boucle, rayons, c, seg=10, closed=True), x, 1.4)
        large(k.tube([(x, 0, zb + 0.008), (x, 0, zb + 0.06), (x, 0, zt - 0.06), (x, 0, zt - 0.008)], [0.019, 0.0145, 0.0145, 0.019], c, seg=8), x, 1.4)
        k.tube([(x, -yc - 0.0155, zb + 0.05), (x, -yc - 0.0155, zt - 0.05)], 0.0042, c, seg=6)   # nervure de fonderie
    bout = -x0 + 0.027
    for z in (zb, zt):
        k.tube([(-bout, 0, z), (bout, 0, z)], 0.0188, c, seg=12)
        for s in (-1, 1):
            k.cyl(0.0205, 0.019, 0.008, (s * (bout - 0.002), 0, z), c, seg=8, rot=(0, s * 90, 0))
    for x in (x0, -x0):                                      # pieds galbés sous les deux bouts
        for s in (-1, 1):
            k.tube([(x, s * yc * f, z) for f, z in ((1.0, zb + 0.03), (1.0, 0.075), (1.04, 0.048), (1.14, 0.024), (1.26, 0.009), (1.32, 0.0025))], [0.0175, 0.016, 0.0125, 0.0112, 0.0145, 0.0165], c, seg=8)
    for s, x in ((-1, -bout - 0.006), (1, bout + 0.006)):    # robinet à gauche, té de réglage à droite, tuyaux au sol
        k.cyl(0.0165, 0.0165, 0.014, (x, 0, zb), "lib_brass", seg=6, rot=(0, s * 90, 0))
        k.sphere(0.0165, (x + s * 0.028, 0, zb - 0.0165), "lib_brass", sub=2)
        k.tube([(x + s * 0.012, 0, zb), (x + s * 0.028, 0, zb)], 0.0105, "lib_brass", seg=12)
        k.tube([(x + s * 0.028, 0, zb), (x + s * 0.028, 0, 0)], 0.0085, "lib_brass", seg=12)
        k.cyl(0.0135, 0.0135, 0.013, (x + s * 0.028, 0, zb - 0.031), "lib_brass", seg=6)
        k.lathe([(0, 0), (0.021, 0), (0.022, 0.0015), (0.0205, 0.0045), (0.011, 0.007), (0, 0.007)], (x + s * 0.028, 0, 0), "lib_brass", 16)
    xr = -bout - 0.034
    k.lathe([(0, 0), (0.0112, 0), (0.0112, 0.014), (0.0068, 0.018), (0.0058, 0.034), (0, 0.034)], (xr, 0, zb + 0.008), "lib_brass", 12)
    k.lathe([(0, 0), (0.0135, 0), (0.0205, 0.0035), (0.0225, 0.009), (0.0215, 0.0155), (0.0165, 0.0195), (0, 0.021)], (xr, 0, zb + 0.04), "lib_ceramic", 20)
    k.cyl(0.0062, 0.0058, 0.012, (bout + 0.006, 0, zt), "lib_brass", seg=10, rot=(0, 90, 0))      # purgeur
    k.box((0.0055, 0.0045, 0.0045), (bout + 0.02, 0, zt - 0.0022), "lib_brass", r=0.0006, seg=1)


@piece("radiateur_vertical", "Radiateur vertical à lames", "bathroom", "radiator", mount="wall", mount_height=0.15, styles=["contemporain", "industriel"],
       variants=[CHAUFFE[1], CHAUFFE[0], CHAUFFE[2], ("sable", "Sable", "#cbbca2")], tags=["radiateur", "vertical", "lames", "chauffage", "salle de bain", "entrée", "salon", "gain de place", "mur"])
def radiateur_vertical(k):
    c, h, n, lame, jour, y = "tint_lacquer", 1.8, 6, 0.069, 0.0075, -0.079
    w = n * lame + (n - 1) * jour
    for i in range(n):
        k.box((lame, 0.0115, h), (-w / 2 + lame / 2 + i * (lame + jour), y + 0.00575, 0), c, r=0.0036, seg=2)
    for z in (0.032, h - 0.074):                             # collecteurs soudés derrière les lames
        k.box((w - 0.012, 0.03, 0.042), (0, y + 0.0258, z), c, r=0.009, seg=2)
    for x in (-0.13, 0.13):
        for z in (0.3, h - 0.3):                             # fixations : patin sur la lame, entretoise, platine au mur
            k.box((0.05, 0.008, 0.07), (x, y + 0.0149, z - 0.035), c, r=0.002, seg=1)
            k.cyl(0.0085, 0.0085, 0.056, (x, -0.003, z), "lib_steel", seg=12, rot=(90, 0, 0))
            rosette(k, x, z, 0.019, c)
    yc, zr = y + 0.0258, -0.026
    k.box((0.082, 0.03, 0.03), (0, yc, zr), "lib_chrome", r=0.004, seg=2)
    for x in (-0.025, 0.025):
        k.cyl(0.0125, 0.0125, 0.03, (x, yc, zr + 0.029), "lib_chrome", seg=6)
        k.tube([(x, yc + 0.012, zr + 0.015), (x, -0.003, zr + 0.015)], 0.0078, "lib_chrome", seg=12)
        rosette(k, x, zr + 0.015, 0.017, "lib_chrome")
    tete(k, (0.0405, yc, zr + 0.015), (0, 90, 0))
    k.cyl(0.0062, 0.0058, 0.008, (w / 2 - 0.007, y + 0.0258, h - 0.053), "lib_chrome", seg=10, rot=(0, 90, 0))


@piece("radiateur_colonne_horizontal", "Radiateur à colonnes", "bathroom", "radiator", mount="wall", mount_height=0.12, styles=["contemporain", "classique", "scandinave", "industriel"], variants=CHAUFFE,
       tags=["radiateur", "colonnes", "tubes", "chauffage", "salle de bain", "chambre", "salon", "sous la fenêtre", "mur"])
def radiateur_colonne_horizontal(k):
    c, n, pas, h, yc = "tint_lacquer", 15, 0.046, 0.6, -0.088
    x0, coupe = -n * pas / 2 - 0.026, oval(0.103, 0.043, 12, 3.0)
    for z in (0.0215, h - 0.0215):                           # têtes embouties, une gorge entre deux éléments
        tours = []
        for i in range(n):
            tours += [[(x0 + pas * i + dx, yc + u * f, z + v * f) for u, v in coupe] for dx, f in ((0.0004, 0.9), (0.005, 1.0), (pas - 0.0046, 1.0))]
        tours.append([(x0 + pas * n, yc + u * 0.9, z + v * 0.9) for u, v in coupe])
        k.loft(tours, c)
    for i in range(n):
        for y in (-0.0355, 0, 0.0355):
            k.tube([(x0 + pas * (i + 0.5), yc + y, 0.03), (x0 + pas * (i + 0.5), yc + y, h - 0.03)], 0.0125, c, seg=10)
    x1 = x0 + pas * n
    for x in (x0 + pas * 2, x1 - pas * 2):                   # consoles entre deux éléments
        for z in (0.1, h - 0.1):
            k.box((0.016, -yc + 0.01, 0.024), (x, yc / 2 - 0.007, z - 0.012), c, r=0.002, seg=1)
            k.box((0.034, 0.005, 0.07), (x, -0.0025, z - 0.035), c, r=0.0012, seg=1)
    for s, x in ((-1, x0), (1, x1)):
        k.cyl(0.0165, 0.0165, 0.013, (x - s * 0.001, yc, 0.0215), "lib_chrome", seg=6, rot=(0, s * 90, 0))
        k.tube([(x + s * 0.011, yc, 0.0215), (x + s * 0.026, yc, 0.0215)], 0.0115, "lib_chrome", seg=12)
        k.tube([(x + s * 0.022, yc + 0.004, 0.0215), (x + s * 0.022, -0.003, 0.0215)], 0.0078, "lib_chrome", seg=12)
        rosette(k, x + s * 0.022, 0.0215, 0.017, "lib_chrome")
    tete(k, (x1 + 0.0255, yc, 0.0215), (0, 90, 0))
    k.cyl(0.0125, 0.0115, 0.008, (x0 - 0.0255, yc, 0.0215), "lib_chrome", seg=12, rot=(0, -90, 0))
    k.cyl(0.0062, 0.0058, 0.009, (x1, yc, h - 0.0215), "lib_chrome", seg=10, rot=(0, 90, 0))


@piece("seche_serviettes_noir", "Sèche-serviettes à lames", "bathroom", "radiator", mount="wall", mount_height=0.45, styles=["contemporain", "industriel"],
       variants=[CHAUFFE[2], CHAUFFE[1], CHAUFFE[0], ("bronze", "Bronze", "#5f4a38")], tags=["salle de bain", "sèche-serviettes", "radiateur", "échelle", "lames", "noir", "serviette", "chauffage", "mur"])
def seche_serviettes_noir(k):
    c, w, h, y = "tint_lacquer", 0.5, 1.18, -0.0905
    for s in (-1, 1):
        x = s * (w / 2 - 0.02)
        k.box((0.03, 0.028, h), (x, y + 0.0185, 0), c, r=0.0028, seg=1)
        for z in (0.16, h - 0.16):
            k.cyl(0.0095, 0.0095, 0.058, (x, -0.002, z), c, seg=12, rot=(90, 0, 0))
            rosette(k, x, z, 0.0195, c)
    lames = [0.022 + 0.057 * i for i in range(5)] + [0.4 + 0.057 * i for i in range(4)] + [0.725 + 0.057 * i for i in range(4)] + [1.05 + 0.057 * i for i in range(2)]
    for z in lames:
        k.box((w, 0.0085, 0.046), (0, y, z), c, r=0.0022, seg=1)
    x = w / 2 - 0.036                                        # boîtier de commande sous le montant droit
    k.box((0.062, 0.034, 0.1), (x, y + 0.012, -0.106), c, r=0.006, seg=2)
    k.box((0.042, 0.0012, 0.026), (x, y - 0.0054, -0.045), "lib_screen", r=0.0004, seg=1)
    for i in (-1, 0, 1):
        k.cyl(0.0042, 0.004, 0.0012, (x + 0.0135 * i, y - 0.0049, -0.064), "lib_steel", seg=10, rot=(90, 0, 0))
    k.tube([(x, y + 0.02, -0.103), (x, y + 0.024, -0.13), (x, -0.03, -0.142), (x, -0.006, -0.142)], 0.0032, "lib_plastic_dark", seg=7, smooth=0.012)
    k.box((0.062, 0.009, 0.062), (x, -0.0045, -0.173), "lib_plastic_dark", r=0.0025, seg=1)
    zt, ep = lames[12] + 0.046, 0.0085                       # serviette pliée en deux sur la dernière lame du groupe
    q = 0.0055 + ep
    ligne = [(y - q, zt - 0.47)] + sur_barre(y, zt - 0.0042, q) + [(y + q, zt - 0.36)]
    linge(k, 0.37, ligne, "lib_terry", -0.022, ep, 0.0085, "#d9c6a7", nx=18, bands=((0.05, 0.06, "#f3ecdd"), (0.072, 0.096, "#f3ecdd"), (0.108, 0.118, "#f3ecdd")), appuis=(4,))


# --------------------------------------------------------------------------- lumière et miroir

@piece("applique_bain", "Applique tube de miroir", "lighting", "lamp_wall", mount="wall", mount_height=1.9, styles=["classique", "retro", "contemporain"], variants=METAUX,
       tags=["salle de bain", "applique", "lampe", "miroir", "tube", "opale", "laiton", "éclairage", "mur"])
def applique_bain(k):
    m, y, L = "tint_brass", -0.084, 0.48
    k.prism(rounded_rect(0.15, 0.056, 0.0135, 5), 0.012, (0, 0, 0), m, r=0.0028, rot=(90, 0, 0))
    k.prism(rounded_rect(0.134, 0.04, 0.0095, 4), 0.005, (0, -0.0118, 0), m, r=0.0016, rot=(90, 0, 0))
    k.lathe([(0, -L / 2 + 0.014), (0.021, -L / 2 + 0.014), (0.021, L / 2 - 0.014), (0, L / 2 - 0.014)], (0, y, 0), "lib_opal", 28, rot=(0, 90, 0))
    for s in (-1, 1):
        x = s * 0.052
        k.lathe([(0, 0), (0.0105, 0), (0.0105, 0.003), (0.0068, 0.0055), (0.0058, 0.012), (0.0058, 0.05), (0, 0.05)], (x, -0.0165, 0), m, 16, rot=(90, 0, 0))
        k.lathe([(0.0212, -0.0075), (0.0248, -0.0075), (0.0256, -0.006), (0.0256, 0.006), (0.0248, 0.0075), (0.0212, 0.0075)], (x, y, 0), m, 28, rot=(0, 90, 0))
        k.lathe([(0, 0), (0.017, 0), (0.0222, 0.0018), (0.0238, 0.0052), (0.0238, 0.012), (0.0224, 0.0135), (0.0224, 0.0165), (0.0238, 0.018), (0.0238, 0.033), (0.0228, 0.0345), (0.0208, 0.0345)],
                (s * L / 2, y, 0), m, 28, rot=(0, -s * 90, 0))
    k.lathe([(0, 0), (0.0072, 0), (0.0072, 0.0028), (0.0055, 0.0046), (0, 0.005)], (0, -0.0166, 0), m, 16, rot=(90, 0, 0))        # bouton
    k.light((0, y - 0.03, -0.03), "#ffe3bd", 3.4, 3.2)


@piece("applique_boule_bain", "Applique boule opale", "lighting", "lamp_wall", mount="wall", mount_height=1.6, styles=["retro", "classique", "contemporain", "scandinave"], variants=METAUX,
       tags=["salle de bain", "applique", "lampe", "boule", "globe", "opale", "laiton", "éclairage", "mur", "couloir", "chambre"])
def applique_boule_bain(k):
    m, R, c, bas = "tint_brass", 0.078, 0.1256, math.asin(0.038 / 0.078)
    k.lathe([(0, 0), (0.0575, 0), (0.06, 0.0022), (0.06, 0.0065), (0.057, 0.0095), (0.0505, 0.0112), (0.0485, 0.0145), (0.0475, 0.019), (0.043, 0.0222), (0.034, 0.0238), (0.0305, 0.028), (0.0305, 0.036), (0.034, 0.0395), (0.0425, 0.0415),
             (0.0445, 0.0435), (0.0445, 0.0585), (0.043, 0.06), (0.0408, 0.06), (0.0404, 0.05), (0, 0.048)], (0, 0, 0), m, 40, rot=(90, 0, 0))
    k.lathe([(0, 0.052), (0.0372, 0.052), (0.038, 0.0575)] + [(R * math.sin(t), c - R * math.cos(t)) for t in (bas + (math.pi - bas) * i / 17 for i in range(1, 17))] + [(0, c + R)], (0, 0, 0), "lib_opal", 48, rot=(90, 0, 0))
    for a in (90, 210, 330):                                 # trois vis moletées tiennent le globe
        co, si = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.lathe([(0, 0), (0.0022, 0), (0.0022, 0.004), (0.0048, 0.0046), (0.0052, 0.0056), (0.0052, 0.0094), (0.0046, 0.0104), (0, 0.0108)], (0.044 * co, -0.051, 0.044 * si), m, 10, rot=(0, 90 - a, 0))
    k.light((0, -c, 0), "#ffe0b8", 3.2, 3.0)


@piece("miroir_double_80", "Miroir double sur rail", "bathroom", "mirror", mount="wall", mount_height=1.05, styles=["industriel", "contemporain", "scandinave"], variants=FERS,
       tags=["salle de bain", "miroir", "double", "rail", "deux miroirs", "double vasque", "noir", "mur", "entrée"])
def miroir_double_80(k):
    m, w, h, coin, y, zr, r = "tint_metal_black", 0.368, 0.74, 0.055, -0.018, 0.806, 0.0062
    contours = [lambda e, s=s: [(x + s * 0.208, z + h / 2) for x, z in rounded_rect(w + 2 * e, h + 2 * e, coin + e, 8)] for s in (-1, 1)]
    for contour in contours:                                 # les deux glaces dans le même plan : un seul reflet
        glace(k, contour(-0.005), y)
    for contour in contours:
        cerclage(k, contour, [(0, 0.008), (0, 0.0265), (-0.0015, 0.028), (-0.0075, 0.028), (-0.009, 0.0265), (-0.009, 0.01)], (0, 0, 0), m)
    k.tube([(-0.396, y, zr), (0.396, y, zr)], r, m, seg=12)
    for x in (-0.396, 0.396):
        k.sphere(0.0088, (x, y, zr - 0.0088), m, sub=2)
    for x in (-0.34, 0, 0.34):
        k.lathe([(0, 0), (0.0165, 0), (0.0175, 0.0012), (0.0175, 0.0032), (0.015, 0.005), (0.0062, 0.0062), (0.0055, 0.008), (0.0055, 0.018), (0, 0.018)], (x, 0, zr), m, 20, rot=(90, 0, 0))
    q = r + 0.002
    for s in (-1, 1):
        for dx in (-0.105, 0.105):                           # brides passées sur le rail, prises dans le haut du cadre
            k.sweep([(s * 0.208 + dx, py, pz) for py, pz in [(y - q, h - 0.005)] + sur_barre(y, zr, q, n=8) + [(y + q, h - 0.005)]], (0.0024, 0.018), m, up=(1, 0, 0), corner=0.0008, tip=0.0005, n=1)
