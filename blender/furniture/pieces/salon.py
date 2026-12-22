"""Salon : canapés, fauteuils, tables basses et bouts de canapé.

Tissus : assises et dossiers sont des coussins à plate-bande simulés (`k.boxed`), aux coutures passepoilées ; les coussins
décoratifs sont gonflés (`k.pillow`) et les plaids tombent vraiment sur l'accotoir (`k.drape`).
Dossiers enveloppants : une section (écart, hauteur) promenée le long d'un U vu de dessus (`chemin_u`, `peau`).
"""
import math

import bmesh
from mathutils import Euler, Vector, noise

from kit import at_z, bm_lathe, bm_prism, oval, piece, rounded_rect, smooth_path
from pieces.bains import serviette_pliee

TISSUS = [("lin", "Lin naturel", "#d9cfbc"), ("gris", "Gris perle", "#a9a8a3"), ("sauge", "Vert sauge", "#93a08a"), ("terracotta", "Terracotta", "#b77b5c")]
VELOURS = [("sapin", "Vert sapin", "#40594a"), ("bleu", "Bleu nuit", "#3b4c63"), ("ocre", "Ocre", "#b5853f"), ("rose", "Vieux rose", "#b98a80")]
CUIRS = [("cognac", "Cognac", "#a5663a"), ("brun", "Brun foncé", "#57392a"), ("noir", "Noir", "#2d2a28")]
BOUCLES = [("ecru", "Écru", "#f3ebdd"), ("gris", "Gris chiné", "#a8a59f"), ("camel", "Camel", "#b78d62"), ("olive", "Vert olive", "#8b8a66")]


# --------------------------------------------------------------------------- éléments communs

def doux(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def pieds(k, xs, ys, h, mat="lib_oak", r0=0.021, r1=0.0125, ecart=0.02, seg=14):
    """Pieds fuselés tournés, un peu écartés vers l'extérieur ; h = hauteur sous le meuble."""
    for x in xs:
        for y in ys:
            sx, sy = math.copysign(ecart, x) if abs(x) > 0.05 else 0, math.copysign(ecart, y)
            k.tube([(x + sx, y + sy, 0), (x + sx * 0.96, y + sy * 0.96, 0.006), (x, y, h + 0.012)], [r1 * 0.8, r1, r0], mat, seg=seg)


def coussin(k, x, y, z, cote, color, mat="lib_cotton", penche=62, cap=0.0, roulis=0.0, puff=0.13, haut=None):
    """Coussin décoratif posé contre le dossier. (x, y, z) = milieu du bord bas ; penche = 90 debout ; haut = hauteur si différente du côté."""
    debut, h = len(k.parts), haut or cote
    k.pillow(cote, h, (0, 0, 0), mat, puff=puff, color=color, budget=640, bow=0.3, res=0.036)
    k.group(debut, (0, 0, h / 2), (90, 0, 0))
    k.group(debut, (0, 0, 0), (0, roulis, 0))
    k.group(debut, (x, y, z), (penche - 90, 0, cap))


def semis(k, points, r, h, mat, n=7, color=None):
    """Boutons ou clous de tapissier : petits dômes posés en (point, normale), en une seule pièce."""
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    for p, nrm in points:
        t = nrm.orthogonal().normalized()
        b = nrm.cross(t)
        bord = [bm.verts.new(p + (t * math.cos(math.tau * i / n) + b * math.sin(math.tau * i / n)) * r) for i in range(n)]
        haut = bm.verts.new(p + nrm * h)
        for i in range(n):
            bm.faces.new((bord[i], bord[(i + 1) % n], haut))
    return k.add(bm, mat, keep_uv=True, soft=True, color=color)


def capiton(k, P, ni, nj, mat, creux=0.028, bouton=0.0105, color=None):
    """Capitonnage : P(i, j) = surface tendue, visible du côté i × j ; un bouton tous les 4 pas, en quinconce, plis en losange entre les boutons."""
    Q = [[Vector(P(i, j)) for j in range(nj + 1)] for i in range(ni + 1)]
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    U, V, S, points = [0.0], [0.0], [], []
    for i in range(ni):
        U.append(U[-1] + (Q[i + 1][nj // 2] - Q[i][nj // 2]).length)
    for j in range(nj):
        V.append(V[-1] + (Q[ni // 2][j + 1] - Q[ni // 2][j]).length)
    for i in range(ni + 1):
        for j in range(nj + 1):
            n = (Q[min(i + 1, ni)][j] - Q[max(i - 1, 0)][j]).cross(Q[i][min(j + 1, nj)] - Q[i][max(j - 1, 0)]).normalized()
            bombe = math.sqrt(abs(math.sin(math.pi * (i + j) / 4) * math.sin(math.pi * (i - j) / 4)))
            noeud = i % 2 == 0 and i % 4 == j % 4
            p = Q[i][j] - n * creux * (1 - bombe) * (1 if noeud else 0.62) * min(1, j / 2, (nj - j) / 2)
            S.append(bm.verts.new(p))
            if noeud and 0 < j < nj and 0 < i < ni:
                points.append((p + n * 0.001, n))
    for i in range(ni):
        for j in range(nj):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if (i // 2 + j // 2) % 2:
                q = q[1:] + q[:1]
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                f = bm.faces.new([S[a * (nj + 1) + b] for a, b in tri])
                for loop, (a, b) in zip(f.loops, tri):
                    loop[uv].uv = (U[a], V[b])
    o = k.add(bm, mat, keep_uv=True, soft=True, color=color)
    if bouton:
        semis(k, points, bouton, bouton * 0.55, mat, 8, color)
    return o


def chemin_u(demi, av, ar, r):
    """U vu de dessus, de l'avant gauche à l'avant droit en passant par le fond : (longueur, position(s) -> (x, y), (nx, ny) sortante)."""
    droit, arc = ar - r - av, r * math.pi / 2
    total = 2 * (droit + arc + demi - r)

    def pos(s):
        if s > total / 2:
            (x, y), (nx, ny) = pos(total - s)
            return (-x, y), (-nx, ny)
        if s < droit:
            return (-demi, av + s), (-1, 0)
        if s < droit + arc:
            a = (s - droit) / r
            return (-demi + r - r * math.cos(a), ar - r + r * math.sin(a)), (-math.cos(a), math.sin(a))
        return (-demi + r + s - droit - arc, ar), (0, 1)
    return total, pos


def peau(k, pos, stations, section, mat, caps=(True, True), color=None, closed=True, penche=None, lisere=None):
    """Section(s) -> [(écart vers l'extérieur, hauteur), …] promenée le long d'un chemin vu de dessus.
    penche(x, y, z) -> point déplacé (dossier incliné) ; lisere = numéro du point de la section que suit un passepoil."""
    rangs = []
    for s in stations:
        (x, y), (nx, ny) = pos(s)
        rang = [(x + nx * e, y + ny * e, z) for e, z in section(s)]
        rangs.append([penche(*p) for p in rang] if penche else rang)
    o = k.loft(rangs, mat, caps=caps, closed=closed, soft=True, color=color)
    if lisere is not None:
        k.tube([r[lisere] for r in rangs], 0.005, mat, seg=5, color=color)
    return o


def boudin(k, ligne, haut, bas, ep, mat, bout=0.15, nv=20, bosses=0.007, grain=None):
    """Dossier rond et plein qui suit une ligne vue de dessus (bord extérieur) : haut(p) = hauteur du sommet, ep = demi-épaisseur, bouts arrondis."""
    lon, rangs, fin = [0.0], [], len(ligne) - 1
    for p, q in zip(ligne, ligne[1:]):
        lon.append(lon[-1] + (q - p).length)
    for i, p in enumerate(ligne):
        d = (ligne[min(i + 1, fin)] - ligne[max(i - 1, 0)]).normalized()
        dehors = Vector((d.y, -d.x, 0))
        f = max(0.05, math.sqrt(1 - (1 - min(1, min(lon[i], lon[-1] - lon[i]) / bout)) ** 2))
        zc, hh = (haut(p) + bas) / 2, (haut(p) - bas) / 2 * (0.55 + 0.45 * f)
        rang = []
        for j in range(nv):
            c, s = math.cos(math.tau * j / nv), math.sin(math.tau * j / nv)
            q = 3.4 if s < 0 else 2.6
            e = ep * f * math.copysign(abs(c) ** (2 / q), c) * (1 - 0.16 * max(0, s))
            rang.append(p - dehors * ep + dehors * e + Vector((0, 0, zc + hh * math.copysign(abs(s) ** (2 / q), s))))
        rangs.append(rang)
    return k.rumple(k.loft(rangs, mat, soft=True, grain=grain), bosses, 0.16)


def galette(k, contour, z, h, mat, r=0.03, creme=0.012, dx=0.0, dy=0.0, color=None, passepoil=True, bosses=0.004):
    """Coussin d'assise de contour libre (rond, en demi-lune), dessus bombé, passepoil en haut et en bas."""
    q = 1 - r * 0.28 / max(x for x, _ in contour)
    rangs = [(z, q - 0.12), (z + r * 0.25, q), (z + r, 1), (z + h - r, 1), (z + h - r * 0.25, q), (z + h, q - 0.07), (z + h + creme * 0.55, 0.62), (z + h + creme, 0.28)]
    o = k.rumple(k.loft([at_z(contour, zz, dx, dy, s) for zz, s in rangs], mat, soft=True, grain=0, color=color), bosses, 0.14)
    for zz in (z + h - r * 0.35, z + r * 0.35) if passepoil else ():
        k.tube(at_z(contour, zz, dx, dy, q + 0.012), 0.0045, mat, seg=5, closed=True, color=color)
    return o


def patine(k, o, force=0.16, taille=0.16):
    """Cuir vivant : la teinte varie doucement d'un endroit à l'autre."""
    d = Vector([k.rng.uniform(-9, 9) for _ in range(3)])

    def ton(x, y, z):
        v = 1 - force * (0.5 + 0.5 * noise.noise(Vector((x, y, z)) / taille + d))
        return v, v, v
    return k.paint(o, ton)


def pied_galbe(k, x, y, h, mat, cap, r=0.026, galbe=0.03):
    """Pied Louis XV : genou, cheville fine, bout roulé. cap = direction (degrés) vers laquelle il s'arque ; (x, y, h) = haut du pied."""
    c, s = math.cos(math.radians(cap)), math.sin(math.radians(cap))
    pts = [(0.0, h), (0.35, h * 0.9), (0.55, h * 0.74), (0.2, h * 0.5), (-0.12, h * 0.28), (0.05, h * 0.12), (0.5, h * 0.035), (0.75, 0.004)]
    chemin = smooth_path([(x + c * galbe * e, y + s * galbe * e, z) for e, z in pts], h / 14)
    table = ((1, 1.0), (0.8, 1.12), (0.5, 0.72), (0.22, 0.5), (0.1, 0.55), (0.045, 0.85), (0, 0.6))

    def rayon(z):
        t = z / h
        for (t1, r1), (t0, r0) in zip(table, table[1:]):
            if t >= t0:
                return r * (r0 + (r1 - r0) * doux((t - t0) / (t1 - t0)))
        return r * table[-1][1]
    return k.tube(chemin, [rayon(p.z) for p in chemin], mat, seg=12)


def patin(k, x, y, h=0.05, r=0.02, mat="lib_plastic_dark"):
    k.cyl(r * 0.85, r, h, (x, y, 0), mat, seg=12)


def traversin(k, at, rot, r, long, mat, color=None):
    """Traversin rond à joues passepoilées, axe Z tourné par `rot` : at = centre d'un bout."""
    n = 5
    corps = [(r * (1 + 0.035 * math.sin(math.pi * i / n)), 0.012 + (long - 0.024) * i / n) for i in range(n + 1)]
    o = k.add(bm_lathe([(0, 0.004), (r * 0.5, -0.002), (r * 0.88, 0.0), *corps, (r * 0.88, long), (r * 0.5, long + 0.002), (0, long - 0.004)], 24), mat, at, rot, color, keep_uv=True, soft=True)
    for z in (0.006, long - 0.006):
        k.tube([(r * math.cos(math.tau * i / 26), r * math.sin(math.tau * i / 26), z) for i in range(26)], 0.0045, mat, at, 5, True, rot=rot, color=color)
    for z, s in ((0.003, -1), (long - 0.003, 1)):
        base = Euler([math.radians(a) for a in rot]).to_matrix()
        semis(k, [(Vector(at) + base @ Vector((0, 0, z)), base @ Vector((0, 0, s)))], 0.013, 0.007, mat, 10, color)
    return o


# --------------------------------------------------------------------------- canapés

@piece("canape_3p_tissu", "Canapé 3 places tissu", "seating", "sofa", variants=TISSUS, styles=["scandinave"],
       tags=["salon", "canapé", "3 places", "tissu", "pieds bois"], budget=12000)
def canape_3p_tissu(k):
    m, zb = "tint_linen", 0.15
    pieds(k, (-0.9, 0.9), (-0.34, 0.34), zb)
    k.cushion(1.8, 0.8, 0.17, (0, 0.02, zb), m, r=0.02, crown=0.0, res=0.3)
    bras = [k.boxed(0.16, 0.45, 0.89, (s * 0.97, 0.445, zb + 0.225), m, soft=0.13, bow=0.03, res=0.08, rot=(90, 0, 0), corner=0.4) for s in (-1, 1)]
    k.boxed(1.78, 0.56, 0.14, (0, 0.44, zb + 0.28), m, soft=0.12, bow=0.0, res=0.12, both=False, rot=(84, 0, 0))
    for x in (-0.592, 0, 0.592):
        k.boxed(0.594, 0.74, 0.15, (x, -0.075, 0.305), m, soft=0.34, res=0.075, corner=0.5)
        k.boxed(0.586, 0.34, 0.16, (x * 0.995, 0.31, 0.59), m, soft=0.5, res=0.07, both=False, rot=(77, 0, k.rng.uniform(-1, 1)), corner=0.6)
    coussin(k, -0.68, 0.0, 0.45, 0.39, "#b98f6c", cap=-12, roulis=3, penche=55)
    coussin(k, 0.64, 0.0, 0.45, 0.37, "#ece6da", cap=14, roulis=-5, penche=55)
    k.drape(0.44, 1.0, (0.93, -0.2, 0.72), "lib_wool", bras, res=0.045, frames=55, thick=0.008, stiffness=6, rot=90, budget=1300)
    k.fit(2.10, 0.90, 0.80)


@piece("canape_2p_tissu", "Canapé 2 places cannelé", "seating", "sofa", variants=[TISSUS[2], TISSUS[0], TISSUS[1], TISSUS[3]], styles=["scandinave"],
       tags=["salon", "canapé", "2 places", "tissu", "arrondi", "cannelé"], budget=12000)
def canape_2p_tissu(k):
    m, zb = "tint_linen", 0.2
    total, pos = chemin_u(0.665, -0.35, 0.28, 0.24)
    pas, sous = total / 24, 4
    socle = [(x + nx * 0.045, y + ny * 0.045) for (x, y), (nx, ny) in (pos(total * i / 60) for i in range(61))]
    k.prism(socle[::-1], 0.03, (0, 0, zb - 0.027), "lib_walnut", r=0.005)
    pieds(k, (-0.6, 0.6), (-0.25, 0.2), zb - 0.03, "lib_walnut", r0=0.019, r1=0.011, ecart=0.035)

    def section(s):                                          # cannelures en dedans et sur le dessus, dos lisse ; l'accotoir descend vers l'avant
        bout = min(s, total - s)
        h = 0.555 + 0.245 * doux((bout - 0.18) / 0.62)
        b = 0.024 * abs(math.cos(math.pi * s / pas)) ** 0.6 - 0.024
        e = 0.030 * (1 - math.sqrt(1 - (1 - min(1, bout / 0.03)) ** 2))
        ep = 0.095
        pts = [(b * -1 + e, zb + 0.005 + (h - 0.05 - zb) * i / 4) for i in range(5)]
        pts += [(ep / 2 + (ep / 2 + b - e) * math.cos(a), h - 0.05 + (0.05 + b - e) * math.sin(a)) for a in (2.5, 2.0, 1.4, 0.8, 0.3)]
        return pts + [(ep - e, h - 0.09), (ep - e, (h + zb) / 2), (ep - e, zb + 0.03), (ep - e - 0.004, zb + 0.01), (ep - e - 0.02, zb + 0.005)]
    n = 24 * sous
    stations = [0, 0.012] + [total * i / n for i in range(1, n)] + [total - 0.012, total]
    peau(k, pos, stations, section, m)
    k.cushion(1.33, 0.62, 0.11, (0, -0.04, zb), m, r=0.02, crown=0, res=0.3)
    k.boxed(1.31, 0.655, 0.15, (0, -0.058, zb + 0.108), m, soft=0.3, bow=0.05, res=0.08, corner=0.5)
    coussin(k, -0.4, 0.0, 0.46, 0.4, "#d8b98f", cap=-22, roulis=5, penche=60)
    coussin(k, 0.33, 0.02, 0.46, 0.46, "#efe9dd", cap=10, penche=62, haut=0.3)


def canape_angle(k, s):
    """Canapé d'angle, méridienne du côté s (1 = à droite vu de face)."""
    m, zb = "tint_linen", 0.05
    for x, y in ((-1.1, -0.38), (-1.1, 0.38), (0.15, -0.38), (0.15, -1.0), (0.95, -1.0), (1.1, 0.38)):
        patin(k, s * x, y)
    for s2 in (-1, 1):
        k.boxed(0.2, 0.52, 0.915, (s2 * 1.125, 0.46, zb + 0.26), m, soft=0.24, bow=0.04, res=0.09, rot=(90, 0, 0), corner=0.4)
    k.boxed(2.06, 0.6, 0.17, (0, 0.455, zb + 0.3), m, soft=0.1, bow=0.0, res=0.13, both=False, rot=(87, 0, 0))
    k.cushion(1.14, 0.82, 0.21, (s * -0.46, 0.0, zb), m, r=0.018, crown=0, res=0.4)
    k.cushion(0.915, 1.49, 0.21, (s * 0.565, -0.345, zb), m, r=0.018, crown=0, res=0.4)
    for x in (-0.7425, -0.1775):
        k.boxed(0.566, 0.73, 0.17, (s * x, -0.1, 0.255), m, soft=0.38, res=0.085, corner=0.5)
    long = k.boxed(0.922, 1.39, 0.17, (s * 0.565, -0.425, 0.255), m, soft=0.3, res=0.1, bow=0.04, corner=0.5)
    for x, w in ((-0.74, 0.56), (-0.177, 0.56), (0.563, 0.9)):
        k.boxed(w, 0.42, 0.19, (s * x, 0.3, 0.6), m, soft=0.62, res=0.085, both=False, rot=(73, 0, k.rng.uniform(-2, 2)), corner=0.6)
    coussin(k, s * -0.86, -0.03, 0.44, 0.43, "#c2a27e", cap=-14 * s, roulis=4, penche=60)
    coussin(k, s * 0.86, -0.02, 0.44, 0.45, "#e9e2d4", cap=16 * s, roulis=-4, penche=60)
    coussin(k, s * 0.5, -0.07, 0.44, 0.5, "#8e8a80", cap=4 * s, penche=56, haut=0.3, puff=0.12)
    k.drape(0.62, 1.25, (s * 0.6, -0.8, 0.62), "lib_wool", [long], res=0.05, frames=60, thick=0.01, stiffness=6, rot=90 + 5 * s, budget=1500, color="#efe7d8")


@piece("canape_angle_droit", "Canapé d'angle droit", "seating", "sofa", variants=TISSUS, styles=["scandinave", "industriel"],
       tags=["salon", "canapé", "angle", "méridienne à droite", "grand canapé", "tissu"], budget=12000)
def canape_angle_droit(k):
    canape_angle(k, 1)


@piece("canape_angle_gauche", "Canapé d'angle gauche", "seating", "sofa", variants=TISSUS, styles=["scandinave", "industriel"],
       tags=["salon", "canapé", "angle", "méridienne à gauche", "grand canapé", "tissu"], budget=12000)
def canape_angle_gauche(k):
    canape_angle(k, -1)


@piece("canape_boucle_arrondi", "Canapé arrondi bouclette", "seating", "sofa", variants=BOUCLES, styles=["scandinave"],
       tags=["salon", "canapé", "arrondi", "bouclette", "organique", "3 places"], budget=12000)
def canape_boucle_arrondi(k):
    m, a, b = "tint_curl", 1.06, 0.47

    def contour(t, k1=1.0, p=2.5):
        c, s = math.cos(t), math.sin(t)
        return Vector((a * k1 * math.copysign(abs(c) ** (2 / p), c), b * k1 * math.copysign(abs(s) ** (2 / p), s), 0))
    k.loft([at_z(oval(2 * a * q, 2 * b * q, 56, 2.5), z) for q, z in ((0.84, 0), (0.86, 0.05))], "lib_plastic_dark")
    n, m2 = 64, 72
    assise = k.loft([[contour(math.tau * i / n, q) * 1 + Vector((0, 0, z)) for i in range(n)] for q, z in ((0.9, 0.045), (0.955, 0.055), (0.985, 0.1), (0.995, 0.19), (0.99, 0.29), (0.975, 0.355), (0.94, 0.4), (0.87, 0.424), (0.7, 0.434), (0.4, 0.438))],
                    m, soft=True)
    k.rumple(assise, 0.006, 0.18)
    ligne = [contour(math.radians(-26 + 232 * i / m2)) for i in range(m2 + 1)]
    boudin(k, ligne, lambda p: 0.535 + 0.205 * doux((p.y + 0.1) / 0.42), 0.055, 0.135, m)
    k.rumple(k.sphere(0.135, (-0.62, 0.06, 0.425), m, sub=3), 0.006, 0.1)
    coussin(k, 0.52, 0.0, 0.42, 0.5, "#b89a7a", cap=9, penche=58, haut=0.34, puff=0.15)
    k.fit(2.10, 0.95, 0.74)


@piece("canape_chesterfield", "Canapé capitonné velours", "seating", "sofa", variants=VELOURS, styles=["classique"],
       tags=["salon", "canapé", "3 places", "velours", "capitonné", "boutons", "clous"], budget=12000)
def canape_chesterfield(k):
    m, zb = "tint_velvet", 0.1
    for x in (-0.86, 0.86):
        for y in (-0.36, 0.36):
            k.lathe([(0, 0), (0.018, 0), (0.024, 0.006), (0.034, 0.03), (0.037, 0.05), (0.031, 0.07), (0.024, 0.078), (0.036, 0.086), (0.036, 0.102)], (x, y, 0), "lib_walnut", 20)
    total, pos = chemin_u(0.8, -0.43, 0.27, 0.1)
    droit, rayon, tour = 0.24, 0.09, math.radians(232)

    def coupe(t):                                            # du bas du dossier au rouleau, longueur 0 à 1
        s = t * (droit + rayon * tour)
        if s < droit:
            return 0.028 * s / droit, 0.40 + s
        a = math.pi - (s - droit) / rayon
        return 0.028 + rayon + rayon * math.cos(a), 0.40 + droit + rayon * math.sin(a)

    def P(i, j):
        (x, y), (nx, ny) = pos(total * i / 84)
        e, z = coupe(j / 16)
        return x + nx * e, y + ny * e, z
    capiton(k, P, 84, 16, m, creux=0.03, bouton=0.011)
    arrets = [0, 0.3, 0.6] + [0.6 + 0.157 * i / 6 for i in range(1, 7)]
    arrets += [1.1, total / 2] + [total - s for s in reversed(arrets + [1.1])]
    peau(k, pos, arrets, lambda s: [(0, 0.41), (0, zb), (0.165, zb), (0.174, zb + 0.01), (0.174, 0.35), (0.166, 0.6)], m)
    k.cushion(1.62, 0.72, 0.185, (0, -0.075, zb), m, r=0.02, crown=0, res=0.4)
    for s in (-1, 1):
        bord = [(0, zb), (0, 0.3)] + [coupe(i / 18) for i in range(19)] + [(0.172, 0.55), (0.172, 0.33), (0.172, zb)]
        k.add(bm_prism([(s * (0.8 + e), z) for e, z in bord], 0.026, 0.008, 2), m, (0, -0.426, 0), (90, 0, 0), soft=False)
        clous, reste = [], 0.0
        serre = [(0.013, zb + 0.012)] + [(e + (0.012 if j < 8 else 0) * 1, z) for j, (e, z) in enumerate(coupe(i / 18) for i in range(8))]
        serre += [(0.118 + 0.077 * math.cos(math.pi - math.radians(12 * i)), 0.64 + 0.077 * math.sin(math.pi - math.radians(12 * i))) for i in range(1, 19)] + [(0.158, 0.56), (0.159, zb + 0.012)]
        for (e0, z0), (e1, z1) in zip(serre, serre[1:]):
            d, t = math.hypot(e1 - e0, z1 - z0), reste
            while t < d:
                clous.append((Vector((s * (0.8 + e0 + (e1 - e0) * t / d), -0.4525, z0 + (z1 - z0) * t / d)), Vector((0, -1, 0))))
                t += 0.027
            reste = t - d
        semis(k, clous, 0.0065, 0.004, "lib_brass", 6)
    semis(k, [(Vector((x * 0.0272, -0.4355, zb + 0.022)), Vector((0, -1, 0))) for x in range(-28, 29)], 0.0065, 0.004, "lib_brass", 6)
    for s in (-1, 1):
        k.boxed(0.795, 0.7, 0.165, (s * 0.398, -0.09, zb + 0.178), m, soft=0.3, res=0.085, bow=0.05)
    coussin(k, -0.6, 0.0, 0.445, 0.46, "#d9c39c", cap=-16, roulis=3, penche=60, haut=0.32)


@piece("canape_cuir_indus", "Canapé cuir et acier", "seating", "sofa", variants=CUIRS + [("vert", "Vert bouteille", "#3f4a3b")], styles=["industriel"],
       tags=["salon", "canapé", "2 places", "cuir", "acier", "métal", "loft"], budget=12000)
def canape_cuir_indus(k):
    m, acier = "tint_leather", "lib_metal_black"
    for s in (-1, 1):                                        # cadres d'accotoir en fer plat, accoudoir de noyer
        x = s * 0.972
        for y in (-0.39, 0.37):
            k.box((0.05, 0.01, 0.57), (x, y, 0), acier, r=0.0015, seg=1)
        for z in (0, 0.56):
            k.box((0.05, 0.75, 0.01), (x, -0.01, z), acier, r=0.0015, seg=1)
        k.box((0.075, 0.72, 0.022), (x, -0.01, 0.571), "lib_walnut", r=0.006)
    for y in (-0.36, 0.33):
        k.box((1.9, 0.03, 0.05), (0, y, 0.215), acier, r=0.002, seg=1)
    for x in (-0.93, 0, 0.93):
        k.box((0.03, 0.66, 0.03), (x, -0.015, 0.235), acier, r=0.002, seg=1)
        k.sweep([(x, 0.325, 0.25), (x, 0.345, 0.5), (x, 0.405, 0.74)], (0.03, 0.012), acier, up=(0, 1, 0), smooth=0.08)
    for y, z in ((0.352, 0.5), (0.402, 0.725)):
        k.box((1.88, 0.012, 0.04), (0, y, z - 0.02), acier, r=0.002, seg=1, rot=(-14, 0, 0))
    for i in range(6):                                       # sangles de cuir vues de dos, tendues d'une traverse à l'autre
        x = -0.75 + 0.3 * i
        k.sweep([(x, 0.351, 0.235), (x, 0.354, 0.37), (x, 0.367, 0.5), (x, 0.394, 0.63), (x, 0.418, 0.735)], (0.055, 0.004), m, up=(0, 1, 0), tip=0)
    for s in (-1, 1):
        k.boxed(0.935, 0.76, 0.18, (s * 0.47, -0.03, 0.262), m, soft=0.24, res=0.085, bow=0.04, piping=0.005, corner=0.5)
        k.boxed(0.92, 0.37, 0.165, (s * 0.466, 0.235, 0.59), m, soft=0.42, res=0.085, bow=0.06, piping=0.005, rot=(74, 0, 0), corner=0.6)
        traversin(k, (s * 0.862, -0.35, 0.52), (-90, 0, 0), 0.082, 0.56, m)


@piece("canape_rotin", "Canapé en rotin", "seating", "sofa", variants=[("ecru", "Écru", "#ebe3d3"), ("sauge", "Vert sauge", "#93a08a"), ("terracotta", "Terracotta", "#b77b5c"), ("bleu", "Bleu gris", "#8093a3")],
       styles=["scandinave"], tags=["salon", "canapé", "2 places", "rotin", "véranda", "naturel", "bohème"], budget=12000)
def canape_rotin(k):
    m, canne, miel, r = "tint_linen", "lib_pine", "#e6bf88", 0.0155
    for s in (-1, 1):
        x = s * 0.76
        k.tube([(x, -0.37, 0), (x, -0.375, 0.3), (x, -0.355, 0.53), (x, -0.27, 0.605), (x, 0, 0.615), (x, 0.22, 0.665), (x * 0.985, 0.37, 0.79)], r, canne, seg=10, smooth=0.05, color=miel)
        k.tube([(x, 0.35, 0), (x, 0.31, 0.3), (x * 0.985, 0.37, 0.79)], r, canne, seg=10, smooth=0.08, color=miel)
        for q in (0.72, 0.44):                               # arceaux concentriques sous l'accotoir
            k.tube([(x, -0.03 - 0.31 * q, 0.31), (x, -0.03 - 0.30 * q, 0.31 + 0.2 * q), (x, -0.03 - 0.2 * q, 0.31 + 0.285 * q), (x, -0.03, 0.31 + 0.3 * q), (x, -0.03 + 0.2 * q, 0.31 + 0.285 * q), (x, -0.03 + 0.30 * q, 0.31 + 0.2 * q), (x, -0.03 + 0.31 * q, 0.31)],
                   0.0095, canne, seg=8, smooth=0.05, color=miel)
        k.tube([(x, -0.375, 0.3), (x, 0.31, 0.3)], r * 0.9, canne, seg=10, color=miel)
        k.tube([(x, -0.37, 0.09), (x, 0.337, 0.09)], r * 0.7, canne, seg=8, color=miel)
        for p, h in (((x, -0.375, 0.3), 0.05), ((x, 0.31, 0.3), 0.05), ((x * 0.985, 0.367, 0.775), 0.045), ((x, -0.371, 0.09), 0.035), ((x, 0.337, 0.09), 0.035)):
            k.cyl(r + 0.005, r + 0.005, h, (p[0], p[1], p[2] - h / 2), "lib_rattan", seg=12, bevel=0.004)
    for y, z in ((-0.375, 0.3), (0.31, 0.3), (-0.371, 0.255)):
        k.tube([(-0.76, y, z), (0.76, y, z)], r if z == 0.3 else 0.0095, canne, seg=10, color=miel)
    haut = [(-0.749, 0.37, 0.79), (-0.5, 0.385, 0.812), (0, 0.39, 0.82), (0.5, 0.385, 0.812), (0.749, 0.37, 0.79)]
    k.tube(haut, r, canne, seg=10, smooth=0.1, color=miel)
    lignes = []
    for i in range(17):                                      # dossier : brins croisés deux à deux
        x = -0.68 + 0.085 * i
        for d in (-0.075, 0.075):
            z1 = 0.806 + 0.012 * (1 - (x / 0.7) ** 2)
            lignes.append([(x + d * u, 0.317 + 0.066 * u ** 1.6, 0.3 + (z1 - 0.3) * u) for u in (0, 0.35, 0.7, 1)])
    k.strands(lignes, 0.0055, canne, 5, color=miel)
    for i in range(9):
        k.tube([(-0.68 + 0.17 * i, -0.37, 0.303), (-0.68 + 0.17 * i, 0.3, 0.303)], 0.008, canne, seg=6, color=miel)
    k.boxed(1.46, 0.68, 0.13, (0, -0.045, 0.314), m, soft=0.4, res=0.085, bow=0.03, corner=0.5)
    for x in (-0.485, 0, 0.485):
        k.boxed(0.48, 0.345, 0.15, (x, 0.245, 0.628), m, soft=0.55, res=0.075, both=False, rot=(76, 0, k.rng.uniform(-3, 3)), corner=0.6)
    coussin(k, -0.5, 0.0, 0.43, 0.4, "#c58f64", cap=-18, roulis=5, penche=58)


def modules_cotele(k, places, dossiers):
    """Modules bas à deux bourrelets, séparés par une couture pincée ; dossiers et accoudoir en boudin posés dessus (largeur, x, y, cap)."""
    m = "tint_cord"
    contour = oval(0.836, 0.92, 48, 3.7)
    ventre = ((0.9, 0.045), (0.955, 0.052), (0.988, 0.075), (1, 0.11), (0.993, 0.144), (0.976, 0.161), (0.966, 0.1665), (0.976, 0.172), (0.993, 0.19), (1.004, 0.225), (1.004, 0.28), (0.985, 0.325), (0.94, 0.358), (0.87, 0.38), (0.74, 0.394), (0.5, 0.403), (0.2, 0.406))
    for x in places:
        k.box((0.52, 0.56, 0.05), (x, 0, 0), "lib_plastic_dark", r=0.01, seg=1)
        k.rumple(k.loft([at_z(contour, z, x, 0, q) for q, z in ventre], m, soft=True, grain=0), 0.012, 0.19)
    for w, x, y, cap in dossiers:
        debut = len(k.parts)
        lon = [0, 0.006, 0.02, 0.045, 0.08, *(0.12 + (w - 0.24) * i / 8 for i in range(9)), w - 0.08, w - 0.045, w - 0.02, w - 0.006, w]
        boudin(k, [Vector((w / 2 - e, 0, 0)) for e in lon], lambda p: 0.365 - 0.018 * (1 - (2 * p.x / w) ** 2), 0, 0.12, m, bout=0.105, nv=24, bosses=0.012, grain=0)
        k.group(debut, (x, y, 0.385), (-8, 0, cap))


COTELE = [("camel", "Camel", "#b8895a"), ("ecru", "Écru", "#e6dcc9"), ("olive", "Vert olive", "#84825c"), ("rouille", "Rouille", "#a65b3c")]


@piece("canape_modulable_bas", "Canapé modulable velours côtelé", "seating", "sofa", variants=COTELE,
       tags=["salon", "canapé", "modulable", "bas", "velours côtelé", "pouf", "3 modules"], budget=12000)
def canape_modulable_bas(k):
    modules_cotele(k, (-0.84, 0, 0.84), ((0.79, -0.84, 0.39, 0), (0.79, 0, 0.39, 0), (0.6, -1.19, -0.125, 90)))
    serviette_pliee(k, 0.56, 0.36, 0.05, (0.86, 0.04, 0.4), "lib_wool", rot=8, color="#f3ecdf")
    coussin(k, -0.6, -0.05, 0.4, 0.36, "#efe6d6", cap=-20, roulis=4, penche=50)


@piece("canape_modulable_2p", "Canapé velours côtelé 2 modules", "seating", "sofa", variants=COTELE,
       tags=["salon", "canapé", "modulable", "bas", "velours côtelé", "2 modules", "petit salon"], budget=9000)
def canape_modulable_2p(k):
    modules_cotele(k, (-0.42, 0.42), ((0.79, -0.42, 0.39, 0), (0.79, 0.42, 0.39, 0), (0.6, -0.77, -0.125, 90)))
    coussin(k, -0.2, -0.05, 0.4, 0.36, "#efe6d6", cap=-20, roulis=4, penche=50)
    coussin(k, 0.52, 0.0, 0.38, 0.34, "#7f8f7a", cap=14, roulis=-4, penche=55)


@piece("banquette_lit", "Banquette-lit futon", "seating", "sofa", variants=[("naturel", "Coton naturel", "#e8dfcd"), ("gris", "Gris anthracite", "#6d6d6c"), ("bleu", "Bleu jean", "#66798c"), ("moutarde", "Moutarde", "#c39a4c")],
       styles=["scandinave"], tags=["salon", "bureau", "canapé", "convertible", "lit d'appoint", "futon", "pin"], budget=12000)
def banquette_lit(k):
    m, bois = "tint_cotton", "lib_pine"
    for s in (-1, 1):                                        # côtés à lattes, accoudoir large
        x = s * 0.965
        for y in (-0.4, 0.36):
            k.box((0.045, 0.06, 0.55), (x, y, 0), bois, r=0.004)
        k.box((0.075, 0.9, 0.028), (x, -0.02, 0.55), bois, r=0.007)
        for z in (0.12, 0.47):
            k.box((0.026, 0.71, 0.055), (x, -0.02, z), bois, r=0.003, seg=1)
        for i in range(7):
            k.box((0.016, 0.045, 0.31), (x, -0.32 + 0.1 * i, 0.168), bois, r=0.002, seg=1)
    k.box((1.88, 0.024, 0.09), (0, -0.405, 0.17), bois, r=0.004)
    k.box((1.88, 0.024, 0.09), (0, 0.3, 0.17), bois, r=0.004)
    for i in range(9):
        k.box((1.88, 0.06, 0.018), (0, -0.36 + 0.076 * i, 0.262), bois, r=0.002, seg=1)
    for i in range(12):                                      # dossier à lattes vu de dos
        k.box((0.05, 0.018, 0.45), (-0.85 + 0.1545 * i, 0.395, 0.29), bois, r=0.002, seg=1, rot=(-14, 0, 0))
    for z in (0.33, 0.7):
        k.box((1.88, 0.026, 0.06), (0, 0.362 + 0.25 * (z - 0.29), z), bois, r=0.004, rot=(-14, 0, 0))
    assise = k.boxed(1.875, 0.79, 0.15, (0, -0.035, 0.282), m, soft=0.3, res=0.062, bow=0.03, piping=0, corner=0.6)
    dossier = k.boxed(1.875, 0.45, 0.145, (0, 0.262, 0.6), m, soft=0.34, res=0.062, bow=0.03, piping=0, rot=(76, 0, 0), corner=0.6)
    for o, pas_y in ((assise, 0.3), (dossier, 0.22)):        # piqûres : touffes de coton, le matelas se creuse autour
        pts, me = [], o.data
        haut = [v for v in me.vertices if v.co.z > 0.09]
        cibles = [min(haut, key=lambda v: (v.co.x - a) ** 2 + (v.co.y - b) ** 2).co.copy() for a in (-0.75, -0.45, -0.15, 0.15, 0.45, 0.75) for b in (-pas_y / 2, pas_y / 2)]
        for v in haut:
            v.co.z -= 0.036 * max(math.exp(-((v.co.x - c.x) ** 2 + (v.co.y - c.y) ** 2) / 0.0042) for c in cibles)
        for c in cibles:
            pts.append((o.matrix_world @ Vector((c.x, c.y, c.z - 0.0345)), (o.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()))
        semis(k, pts, 0.014, 0.01, m, 8, "#d8cfc0")
    for s in (-1, 1):
        traversin(k, (s * 0.84, -0.37, 0.52), (-90, 0, 0), 0.09, 0.6, "lib_cotton", "#c9b79a")


@piece("meridienne", "Méridienne en velours", "seating", "sofa", variants=[VELOURS[3], VELOURS[0], VELOURS[1], VELOURS[2]], styles=["classique"],
       tags=["salon", "chambre", "méridienne", "velours", "chaise longue", "lecture"], budget=12000)
def meridienne(k):
    m, zb = "tint_velvet", 0.2
    for x, y in ((-0.62, -0.27), (-0.62, 0.27), (0.68, -0.27), (0.68, 0.27)):
        k.lathe([(0, 0.036), (0.012, 0.036), (0.013, 0.05), (0.019, 0.06), (0.013, 0.07), (0.018, 0.1), (0.026, 0.15), (0.024, 0.165), (0.03, 0.175), (0.03, 0.215)], (x, y, 0), "lib_walnut", 18)
        k.cyl(0.018, 0.018, 0.014, (x + 0.004, y + 0.007, 0.018), "lib_brass", seg=16, rot=(90, 0, 0))
        k.lathe([(0, 0.03), (0.01, 0.032), (0.014, 0.036), (0.014, 0.05), (0.0125, 0.052)], (x, y, 0), "lib_brass", 14)
    k.cushion(1.5, 0.66, 0.13, (0.02, 0, zb), m, r=0.022, crown=0, res=0.3)
    k.box((1.46, 0.63, 0.022), (0.02, 0, zb - 0.012), "lib_walnut", r=0.006)
    k.boxed(1.4, 0.64, 0.12, (0.07, 0, zb + 0.125), m, soft=0.34, res=0.085, bow=0.05)
    chevet = [(-0.64, 0, 0.3), (-0.655, 0, 0.42), (-0.7, 0, 0.55), (-0.755, 0, 0.66), (-0.815, 0, 0.735)]
    k.sweep(chevet, rounded_rect(0.655, 0.1, 0.045, 4), m, up=(1, 0, 0.6), smooth=0.035, tip=0.03, soft=True)
    k.add(bm_lathe([(0, 0), (0.05, 0), (0.072, 0.012), (0.078, 0.03), (0.078, 0.33), (0.078, 0.63), (0.072, 0.648), (0.05, 0.66), (0, 0.66)], 26), m, (-0.835, 0.33, 0.715), (90, 0, 0), keep_uv=True, soft=True)
    for y in (-0.3315, 0.3315):
        semis(k, [(Vector((-0.835, y, 0.715)), Vector((0, math.copysign(1, y), 0)))], 0.02, 0.008, m, 12)
        k.tube([(-0.835 + 0.058 * math.cos(math.tau * i / 24), y, 0.715 + 0.058 * math.sin(math.tau * i / 24)) for i in range(24)], 0.0045, m, seg=5, closed=True)
    haut = [(-0.74, 0.62), (-0.68, 0.7), (-0.6, 0.735), (-0.48, 0.735), (-0.32, 0.705), (-0.12, 0.64), (0.08, 0.57), (0.26, 0.53), (0.4, 0.515), (0.5, 0.49), (0.545, 0.44), (0.55, 0.3)]
    haut = [(p.x, p.y) for p in smooth_path([(x, z, 0) for x, z in haut], 0.05)]
    k.add(bm_prism([(-0.7, 0.3)] + haut, 0.1, 0.03, 3), m, (0, 0.345, 0), (90, 0, 0), soft=True)
    k.tube([(x, 0.245, z - 0.012) for x, z in haut[1:-2]], 0.0045, m, seg=5)
    traversin(k, (-0.545, -0.27, 0.53), (-90, 0, 0), 0.085, 0.5, m)
    k.drape(0.55, 1.0, (0.55, -0.12, 0.62), "lib_wool", [k.parts[-1]] + k.parts[12:15], res=0.05, frames=55, thick=0.009, stiffness=6, rot=8, budget=1300, color="#f0e8da")


# --------------------------------------------------------------------------- fauteuils

@piece("fauteuil_bois_scandi", "Fauteuil bois et tissu", "seating", "armchair", variants=[("bleu", "Bleu gris", "#7f92a0"), TISSUS[0], ("moutarde", "Moutarde", "#c39a4c"), TISSUS[2]],
       styles=["scandinave"], tags=["salon", "fauteuil", "bois", "tissu", "accoudoirs", "lecture"])
def fauteuil_bois_scandi(k):
    m, b = "tint_linen", "lib_oak"
    for s in (-1, 1):
        x = s * 0.318
        k.sweep([(x + s * 0.014, -0.34, 0), (x + s * 0.004, -0.318, 0.28), (x, -0.3, 0.545)], (0.03, 0.042), b, up=(0, 1, 0), scale=[(0.75, 0.62), (1, 1), (0.9, 0.85)], smooth=0.1)
        k.sweep([(x + s * 0.014, 0.375, 0), (x + s * 0.004, 0.318, 0.25), (x, 0.292, 0.515)], (0.03, 0.042), b, up=(0, 1, 0), scale=[(0.75, 0.62), (1, 1), (0.9, 0.85)], smooth=0.1)
        k.sweep([(x, -0.39, 0.553), (x, -0.3, 0.56), (x + s * 0.014, -0.05, 0.556), (x, 0.2, 0.532), (x - s * 0.008, 0.35, 0.516)], (0.064, 0.024), b, scale=[(0.9, 0.7), (1.05, 1), (0.8, 1), (0.6, 1), (0.52, 0.8)], corner=0.011, tip=0.006, smooth=0.07)
        k.sweep([(x, -0.3, 0.315), (x, 0, 0.275), (x, 0.3, 0.243)], (0.022, 0.052), b, smooth=0.16, n=1)
        k.sweep([(s * 0.235, 0.262, 0.2), (s * 0.235, 0.325, 0.45), (s * 0.222, 0.43, 0.81)], (0.028, 0.034), b, up=(0, 1, 0), scale=[(1, 1), (1, 1), (0.8, 0.7)], smooth=0.1, n=1)
    k.box((0.622, 0.022, 0.058), (0, -0.302, 0.284), b, r=0.004)
    k.box((0.622, 0.022, 0.05), (0, 0.296, 0.218), b, r=0.004)
    for z in (0.33, 0.45, 0.57, 0.69, 0.785):
        y = 0.264 + (z - 0.21) * 0.272
        k.sweep([(-0.228, y, z), (0, y + 0.016, z), (0.228, y, z)], (0.012, 0.045), b, up=(0, 0.27, 0.96), smooth=0.12, n=1)
    k.boxed(0.585, 0.61, 0.115, (0, -0.012, 0.312), m, soft=0.24, res=0.066, bow=0.12, rot=(-6.5, 0, 0), corner=0.5)
    k.boxed(0.55, 0.45, 0.115, (0, 0.358, 0.61), m, soft=0.3, res=0.066, bow=0.12, rot=(74, 0, 0), corner=0.6)


@piece("fauteuil_bergere", "Bergère à oreilles", "seating", "armchair", variants=[TISSUS[0], ("bleu", "Bleu gris", "#7f92a0"), ("bordeaux", "Bordeaux", "#7d4043"), TISSUS[2]],
       styles=["classique"], tags=["salon", "chambre", "fauteuil", "bergère", "oreilles", "lecture", "cheminée"], budget=7000)
def fauteuil_bergere(k):
    m, zb = "tint_linen", 0.17
    total, pos = chemin_u(0.27, -0.3, 0.2, 0.09)

    def section(s):                                          # accotoir à rouleau, puis oreille qui monte d'un trait, puis dossier
        b = min(s, total - s)
        aile = doux((b - 0.24) / 0.13)
        h, ep = 0.6 + 0.36 * aile + 0.055 * doux((b - 0.42) / 0.3), 0.118 - 0.046 * aile
        e, tuck, r = 0.03 * (1 - math.sqrt(1 - (1 - min(1, b / 0.03)) ** 2)), 0.03 * (1 - aile), ep / 2
        pts = [(e, zb), (e, 0.33), (e - 0.004, (h + 0.3) / 2), (e, h - r * 1.3)]
        pts += [(r + (r + 0.004 - e) * math.cos(a), h - r + (r - e) * math.sin(a)) for a in (2.7, 2.2, 1.75, 1.3, 0.85, 0.35)]
        return pts + [(ep - e, h - r * 1.25), (ep - tuck - e, h - r * 2.3), (ep - tuck - e, (h + zb) / 2 - 0.03), (ep - tuck - e, zb + 0.02), (ep - tuck - e - 0.012, zb)]

    def penche(x, y, z):
        return x + math.copysign(0.028 * doux((z - 0.62) / 0.35), x) * min(1, abs(x) / 0.2), y + 0.17 * max(0, z - 0.42), z
    peau(k, pos, [0, 0.008, 0.018] + [0.03 + (total - 0.06) * i / 64 for i in range(65)] + [total - 0.018, total - 0.008, total], section, m, penche=penche, lisere=5)
    k.cushion(0.55, 0.49, 0.135, (0, -0.05, zb), m, r=0.014, crown=0, res=0.3)
    k.tube([(-0.268, -0.294, zb + 0.012), (0.268, -0.294, zb + 0.012)], 0.005, m, seg=6)
    k.boxed(0.533, 0.545, 0.14, (0, -0.045, 0.3), m, soft=0.3, res=0.075, bow=0.05, corner=0.45)
    boutons = [(x, z) for z, xs in ((0.6, (-0.085, 0.085)), (0.71, (-0.16, 0, 0.16)), (0.82, (-0.085, 0.085))) for x in xs]
    semis(k, [(Vector((x, 0.2 + 0.17 * (z - 0.42) - 0.003, z)), Vector((0, -0.985, 0.168)).normalized()) for x, z in boutons], 0.0125, 0.007, m, 9)
    for s in (-1, 1):
        pied_galbe(k, s * 0.262, -0.262, zb + 0.01, "lib_walnut", -90 + s * 38, r=0.028, galbe=0.034)
        k.sweep([(s * 0.265, 0.25, zb + 0.005), (s * 0.27, 0.268, 0.09), (s * 0.28, 0.318, 0)], (0.036, 0.036), "lib_walnut", up=(0, 1, 0), scale=[(1, 1), (0.85, 0.85), (0.62, 0.62)], smooth=0.04)
    coussin(k, 0.02, 0.0, 0.445, 0.42, "#b9a184", penche=66, haut=0.27, puff=0.12)


@piece("fauteuil_coquille", "Fauteuil coquille velours", "seating", "armchair", variants=[VELOURS[0], VELOURS[3], VELOURS[2], VELOURS[1]], styles=["classique"],
       tags=["salon", "chambre", "fauteuil", "coquille", "velours", "laiton", "art déco"], budget=7000)
def fauteuil_coquille(k):
    m, cotes, bord = "tint_velvet", 9, math.radians(99)

    def point(a, q, o):                                      # éventail (angle, part du rayon) enroulé autour de l'assise ; o = recul vers le dos
        lobe = abs(math.cos(math.pi * cotes * a / (2 * bord))) ** 0.55
        r = (0.44 - 0.04 * (a / bord) ** 2 + 0.02 * lobe) * min(q, 1) + max(0, q - 1)
        u, v = r * math.sin(a), r * math.cos(a)
        t, creux = u / 0.33, 0.03 * lobe * min(1, q) ** 0.7
        n = Vector((math.sin(t), math.cos(t), 0.18)).normalized()
        base = Vector((0.33 * math.sin(t) * (1 + 0.1 * max(0, v) / 0.47), -0.075 + 0.33 * math.cos(t) + 0.24 * max(0, v) * max(0.25, math.cos(t)), 0.375 + v))
        return base + n * (o - creux if o < 0.03 else o + 0.008 * lobe * min(1, q))
    coupe = [(0, 0), (0.3, 0), (0.5, 0), (0.7, 0), (0.86, 0), (0.96, 0.002), (1.012, 0.014), (1.022, 0.032), (1.008, 0.05), (0.95, 0.06), (0.75, 0.062), (0.45, 0.062), (0.15, 0.061), (0, 0.06)]
    pas = cotes * 6
    k.loft([[point(bord * (2 * i / pas - 1), q, o) for q, o in coupe] for i in range(pas + 1)], m, soft=True)
    galette(k, oval(0.66, 0.62, 48, 2.5), 0.2, 0.13, m, r=0.03, creme=0, dy=-0.055, passepoil=False)
    galette(k, oval(0.645, 0.62, 48, 2.5), 0.327, 0.13, m, r=0.045, creme=0.018, dy=-0.07)
    for x in (-1, 1):
        for y, yb in ((-0.24, -0.3), (0.13, 0.22)):
            k.tube([(x * 0.27, yb, 0), (x * 0.27, yb, 0.004), (x * 0.215, y, 0.215)], [0.0075, 0.0085, 0.0135], "lib_brass", seg=12)
            k.cyl(0.024, 0.024, 0.008, (x * 0.214, y, 0.194), "lib_brass", seg=16)


@piece("fauteuil_rotin", "Fauteuil rond en rotin", "seating", "armchair", variants=[("ecru", "Écru", "#ebe3d3"), TISSUS[2], TISSUS[3], ("bleu", "Bleu gris", "#8093a3")], styles=["scandinave"],
       tags=["salon", "chambre", "fauteuil", "rotin", "corbeille", "bohème", "naturel"], budget=8000)
def fauteuil_rotin(k):
    canne, miel = "lib_pine", "#e6bf88"
    profil = ((0, 0.3), (0.1, 0.275), (0.2, 0.272), (0.32, 0.305), (0.45, 0.345), (0.6, 0.372), (0.8, 0.392))

    def haut(a):
        return 0.415 + 0.375 * doux((math.sin(a) + 0.5) / 1.25)

    def P(a, z, e=0.0):
        for (z0, r0), (z1, r1) in zip(profil, profil[1:]):
            if z <= z1 or z1 == 0.8:
                r = r0 + (r1 - r0) * (z - z0) / (z1 - z0) + e
                return Vector((r * math.cos(a), r * math.sin(a) + 0.055 * max(0, z - 0.3) * (1 + math.sin(a)), z))
    n, brins = 34, []
    for i in range(n):
        for s in (-1, 1):                                    # brins croisés, du sol au bord
            fin = haut(math.tau * i / n + s * 0.3)
            brins.append([P(math.tau * i / n + s * 0.3 * t, max(0.012, fin * t)) for t in (0, 0.22, 0.45, 0.72, 1)])
    k.strands(brins, 0.0056, canne, 4, color=miel)
    tour = [math.tau * i / 36 for i in range(36)]
    for z, r in ((0.014, 0.014), (0.165, 0.0105), (0.3, 0.0105)):
        k.tube([P(a, z) for a in tour], r, canne, seg=6, closed=True, color=miel)
    k.tube([P(a, haut(a), 0.002) for a in tour], 0.019, "lib_rattan", seg=8, closed=True)
    k.tube([P(a, haut(a) - 0.034, 0.002) for a in tour], 0.0085, canne, seg=6, closed=True, color=miel)
    k.loft([[P(a, z, e) for a in tour] for z, e in ((0.172, 0.009), (0.232, 0.0085), (0.292, 0.009), (0.292, -0.004), (0.172, -0.004), (0.172, 0.009))], "lib_rattan", caps=(False, False))
    galette(k, oval(0.6, 0.6, 36), 0.29, 0.135, "tint_linen", r=0.05, creme=0.02)
    coussin(k, 0, 0.13, 0.4, 0.44, None, "tint_linen", penche=70, haut=0.38, puff=0.15)


@piece("fauteuil_club", "Fauteuil club en cuir", "seating", "armchair", variants=CUIRS + [("vert", "Vert bouteille", "#3f4a3b")], styles=["industriel", "classique"],
       tags=["salon", "bureau", "fauteuil", "club", "cuir", "clous", "vintage"], budget=8000)
def fauteuil_club(k):
    m, ep = "tint_leather", 0.158
    total, pos = chemin_u(0.262, -0.375, 0.21, 0.13)

    def section(s):
        b = min(s, total - s)
        h, r = 0.565 + 0.185 * doux((b - 0.4) / 0.36), 0.074
        e = 0.066 * (1 - math.sqrt(1 - (1 - min(1, b / 0.066)) ** 2))
        pts = [(e, 0.075), (e, 0.3), (e - 0.007, (h + 0.27) / 2), (e, h - r - 0.02)]
        pts += [(ep / 2 + (ep / 2 - e) * math.cos(a), h - r + (r - e * 0.55) * math.sin(a)) for a in (2.8, 2.35, 1.95, 1.57, 1.2, 0.8, 0.35)]
        return pts + [(ep - e + 0.005, h - r - 0.03), (ep - e + 0.009, (h + 0.075) / 2), (ep - e + 0.004, 0.14), (ep - e, 0.085), (ep - e - 0.012, 0.075)]
    bouts = [0, 0.004, 0.013, 0.028, 0.047, 0.066]
    o = peau(k, pos, bouts + [0.066 + (total - 0.132) * i / 54 for i in range(1, 54)] + [total - b for b in reversed(bouts)], section, m)
    patine(k, o)
    for s in (0.022, total - 0.022):                         # jonc de cuir sur le nez de l'accotoir
        (x, y), (nx, ny) = pos(s)
        k.tube([(x + nx * e, y + ny * e - 0.004, z) for e, z in section(s)[1:-1]], 0.005, m, seg=5)
    patine(k, k.cushion(0.54, 0.56, 0.21, (0, -0.075, 0.075), m, r=0.018, crown=0, res=0.3))
    patine(k, k.boxed(0.52, 0.62, 0.175, (0, -0.078, 0.282), m, soft=0.36, res=0.075, bow=0.05, piping=0.005, corner=0.5))
    patine(k, k.boxed(0.46, 0.27, 0.12, (0, 0.2, 0.572), m, soft=0.6, res=0.066, bow=0.14, piping=0.005, both=False, rot=(76, 0, 0), corner=0.6))
    clous = [(Vector((-0.245 + 0.0245 * i, -0.356, 0.092)), Vector((0, -1, 0))) for i in range(21)]
    suivant = 0.0                                            # au dos : un clou tous les 25 mm, mesurés sur le contour extérieur
    for i in range(601):
        (x, y), (nx, ny) = pos(0.075 + (total - 0.15) * i / 600)
        p = Vector((x + nx * (ep + 0.001), y + ny * (ep + 0.001), 0.1))
        suivant += (p - avant).length if i else 0.0
        if suivant >= 0.0245 or not i:
            clous.append((p, Vector((nx, ny, 0))))
            suivant = 0.0
        avant = p
    semis(k, clous, 0.0065, 0.004, "lib_brass", 6)
    for x in (-0.33, 0.33):
        for y in (-0.31, 0.28):
            k.cyl(0.021, 0.029, 0.078, (x, y, 0), "lib_walnut", seg=16)
    k.group(0, scale=0.99)                                   # 0,85 m de large, pas un centimètre de plus


def assise_moulee(k, profil, largeur, coussins, cuir, bois, y0=0.0, ep=0.06):
    """Coque de contreplaqué cintrée le long d'un profil (y, z), garnie de coussins capitonnés en travers. largeur(t) ; coussins = [(t0, t1, plis), …]."""
    P = [Vector((0, p.x + y0, p.y)) for p in smooth_path([(y, z, 0) for y, z in profil], 0.03)]
    n = len(P) - 1
    N = []
    for i in range(n + 1):
        d = (P[min(i + 1, n)] - P[max(i - 1, 0)]).normalized()
        N.append(Vector((0, -d.z, d.y)))

    def surface(t, u, e=0.0):
        i = min(int(t * n), n - 1)
        f = t * n - i
        p, nrm, w = P[i].lerp(P[i + 1], f), N[i].lerp(N[i + 1], f).normalized(), largeur(t)
        return p + Vector((u * w / 2, 0, 0)) + nrm * (0.06 * abs(u) ** 2.6 + e)
    long, pas, r = sum((q - p).length for p, q in zip(P, P[1:])), round(n * 0.55), 0.055
    coins = [(r * (1 - math.sin(a)) / long, r * (1 - math.cos(a))) for a in (math.radians(90 - 18 * i) for i in range(6))]      # coins arrondis : (part de la longueur, retrait du bord)
    ts = coins + [(r / long + (1 - 2 * r / long) * i / pas, 0.0) for i in range(1, pas)] + [(1 - t, e) for t, e in reversed(coins)]
    k.sheet([[surface(t, u) - Vector((u * e, 0, 0)) for t, e in ts] for u in (1, 0.8, 0.55, 0.28, 0, -0.28, -0.55, -0.8, -1)], bois, thick=0.013)
    for t0, t1, plis in coussins:
        us, vs = ([0, 0.3 / q, *[i / q for i in range(1, q)], 1 - 0.3 / q, 1] for q in (12, 6 * plis))      # bords resserrés : les coins restent pleins
        rangs = []
        for v in vs:
            pli = 1 - 0.3 * math.exp(-((v * plis - round(v * plis)) / 0.13) ** 2) if 0.5 / plis < v < 1 - 0.5 / plis else 1
            fv = (1 - abs(2 * v - 1) ** 9) ** 0.5
            rangs.append([surface(t0 + (t1 - t0) * v, 0.9 * (2 * u - 1), 0.004 + ep * fv * (1 - abs(2 * u - 1) ** 8) ** 0.5 * pli) for u in us])
        patine(k, k.sheet(rangs, cuir, soft=True), 0.12)
        tour = [surface(t0 + (t1 - t0) * v, u, 0.006) for u, v in rounded_rect_uv()]
        k.tube(tour, 0.0055, cuir, seg=5, closed=True)
    return surface


def rounded_rect_uv(n=7):
    """Tour d'un coussin en coordonnées (u de -0.9 à 0.9, v de 0 à 1)."""
    bas, cote = [(-0.9 + 1.8 * i / n, 0.0) for i in range(n)], [(0.9, i / n) for i in range(n)]
    return bas + cote + [(-u, 1.0) for u, _ in bas] + [(-0.9, 1 - v) for _, v in cote]


def etoile(k, x, y, h, bras, long, mat, tour=0.0):
    """Piètement central : fût et branches fuselées à patins."""
    k.cyl(0.03, 0.026, h - 0.055, (x, y, 0.055), mat, seg=20)
    k.cyl(0.085, 0.085, 0.01, (x, y, h - 0.012), mat, seg=24)
    k.cyl(0.044, 0.036, 0.03, (x, y, 0.045), mat, seg=20)
    for i in range(bras):
        a = math.radians(tour + 360 * i / bras)
        c, s = math.cos(a), math.sin(a)
        k.sweep([(x + c * 0.02, y + s * 0.02, 0.062), (x + c * long * 0.55, y + s * long * 0.55, 0.043), (x + c * long, y + s * long, 0.017)], (0.036, 0.026), mat, scale=[(1, 1), (0.85, 0.75), (0.7, 0.45)], corner=0.009, smooth=0.1, n=1)
        k.cyl(0.012, 0.012, 0.012, (x + c * long * 0.95, y + s * long * 0.95, 0), "lib_rubber", seg=8, bevel=0)


@piece("fauteuil_lounge", "Fauteuil lounge et repose-pieds", "seating", "armchair", variants=[CUIRS[2], CUIRS[0], ("creme", "Crème", "#e4dac6"), CUIRS[1]], styles=["scandinave", "industriel"],
       tags=["salon", "bureau", "fauteuil", "cuir", "repose-pieds", "pivotant", "noyer", "lecture"], budget=9000)
def fauteuil_lounge(k):
    m, bois, metal = "tint_leather", "lib_walnut", "lib_steel"

    def large(t):
        return 0.6 + 0.035 * math.sin(math.pi * min(1, t / 0.75)) - 0.15 * doux((t - 0.62) / 0.36)
    surface = assise_moulee(k, [(-0.36, 0.392), (-0.29, 0.37), (-0.1, 0.33), (0.06, 0.332), (0.17, 0.375), (0.265, 0.49), (0.335, 0.66), (0.395, 0.84), (0.44, 0.985)],
                            large, [(0.02, 0.455, 3), (0.48, 0.79, 2), (0.812, 0.985, 1)], m, bois, y0=0.12)
    etoile(k, 0, 0.14, 0.312, 5, 0.31, metal, 90)
    for s in (-1, 1):                                        # accoudoirs de bois cintré, portés par une patte d'acier
        arriere, avant = surface(0.62, s, -0.004), surface(0.3, s, -0.006)
        k.sweep([arriere, (s * 0.352, 0.27, 0.565), (s * 0.36, 0.1, 0.58), (s * 0.355, -0.1, 0.572), (s * 0.345, -0.17, 0.562)], (0.052, 0.018), bois, scale=[(0.5, 1), (0.9, 1), (1, 1), (1, 1), (0.7, 0.7)], corner=0.008, tip=0.0045, smooth=0.05)
        k.sweep([avant, (s * 0.345, 0.03, 0.47), (s * 0.356, 0.02, 0.572)], (0.03, 0.007), metal, up=(s, 0, 0.3), smooth=0.05)
    assise_moulee(k, [(-0.205, 0.388), (-0.11, 0.405), (0, 0.41), (0.11, 0.405), (0.205, 0.388)], lambda t: 0.56, [(0.05, 0.95, 3)], m, bois, y0=-0.6)
    etoile(k, 0, -0.6, 0.4, 4, 0.235, metal, 45)


@piece("fauteuil_bascule", "Fauteuil à bascule", "seating", "armchair", variants=[("chene", "Chêne", "#c8a06f"), ("noyer", "Noyer", "#74492d"), ("noir", "Noir", "#322f2d"), ("blanc", "Blanc", "#efece5")],
       styles=["scandinave", "classique"], tags=["salon", "chambre bébé", "chambre", "fauteuil", "bascule", "rocking-chair", "bois"], budget=7000)
def fauteuil_bascule(k):
    b = "tint_oak"

    def patin_z(y):
        return 0.017 + (y - 0.02) ** 2 / 2.1
    for s in (-1, 1):
        k.sweep([(s * 0.252, -0.4 + 0.84 * i / 12, patin_z(-0.4 + 0.84 * i / 12)) for i in range(13)], (0.03, 0.034), b, scale=[(0.8, 0.7)] + [(1, 1)] * 11 + [(0.8, 0.7)], tip=0.01)
        for (x0, y0), (x1, y1) in (((0.2, -0.165), (0.252, -0.235)), ((0.17, 0.15), (0.252, 0.225))):
            bas = Vector((s * x1, y1, patin_z(y1) + 0.012))
            sommet = Vector((s * x0, y0, 0.425))
            k.tube([bas.lerp(sommet, t) for t in (0, 0.12, 0.5, 0.88, 1)], [0.0105, 0.012, 0.0185, 0.013, 0.011], b, seg=12)
        k.tube([(s * 0.234, -0.209, 0.2), (s * 0.234, 0, 0.196), (s * 0.224, 0.199, 0.192)], [0.008, 0.012, 0.008], b, seg=10)
        k.tube([(s * 0.213, 0.2, 0.44), (s * 0.236, 0.262, 0.68), (s * 0.27, 0.352, 0.99)], [0.0135, 0.0165, 0.012], b, seg=12)
        k.sweep([(s * 0.236, 0.268, 0.655), (s * 0.275, 0.16, 0.672), (s * 0.297, -0.04, 0.672), (s * 0.295, -0.2, 0.662), (s * 0.282, -0.255, 0.655)], (0.056, 0.02), b, scale=[(0.45, 1), (0.7, 1), (0.95, 1), (1.05, 1), (0.8, 0.7)], corner=0.009, tip=0.005, smooth=0.05)
        for y, yh in ((-0.12, -0.17), (0.03, 0.01)):
            k.tube([(s * 0.222, y, 0.44), (s * 0.262, (y + yh) / 2, 0.55), (s * 0.292, yh, 0.665)], [0.009, 0.0135, 0.0085], b, seg=10)
    k.tube([(-0.231, -0.205, 0.235), (0, -0.21, 0.235), (0.231, -0.205, 0.235)], [0.008, 0.0125, 0.008], b, seg=10)
    k.tube([(-0.21, 0.19, 0.23), (0, 0.19, 0.23), (0.21, 0.19, 0.23)], [0.008, 0.0125, 0.008], b, seg=10)
    k.add(bm_prism([(x * (1 + 0.09 * (-y / 0.24)), y) for x, y in rounded_rect(0.49, 0.47, 0.075, 6)], 0.036, 0.01, 3), b, (0, 0, 0.419), (-3, 0, 0), grain=0)
    k.strands([[(x, 0.2 - 0.12 * x * x, 0.44), (x * 1.12, 0.268, 0.7), (x * 1.24, 0.366 - 0.35 * x * x, 0.995)] for x in (-0.165 + 0.055 * i for i in range(7))], (0.0085, 0.0065), b, 8)
    k.sweep([(-0.3, 0.342, 0.985), (-0.16, 0.378, 1.0), (0, 0.39, 1.004), (0.16, 0.378, 1.0), (0.3, 0.342, 0.985)], (0.019, 0.088), b, up=(0, 0.27, 0.96), scale=[(0.8, 0.62), (1, 0.95), (1, 1.1), (1, 0.95), (0.8, 0.62)], corner=0.008, tip=0.005, smooth=0.05)
    galette(k, rounded_rect(0.42, 0.4, 0.07, 5), 0.452, 0.045, "lib_linen", r=0.02, creme=0.012, dy=-0.01)
    for s in (-1, 1):                                        # liens du coussin noués aux barreaux
        k.tube([(s * 0.17, 0.18, 0.485), (s * 0.2, 0.215, 0.48), (s * 0.215, 0.232, 0.45), (s * 0.206, 0.236, 0.39)], 0.0035, "lib_linen", seg=5, smooth=0.02)
        k.tube([(s * 0.2, 0.215, 0.48), (s * 0.186, 0.236, 0.46), (s * 0.18, 0.238, 0.405)], 0.0035, "lib_linen", seg=5, smooth=0.02)


@piece("fauteuil_boucle_rond", "Fauteuil rond bouclette", "seating", "armchair", variants=BOUCLES, styles=["scandinave"],
       tags=["salon", "chambre", "fauteuil", "rond", "bouclette", "pivotant", "organique"], budget=6000)
def fauteuil_boucle_rond(k):
    m = "tint_curl"
    k.cyl(0.25, 0.25, 0.022, (0, 0, 0), "lib_oak", seg=44, bevel=0.004)
    k.cyl(0.21, 0.21, 0.035, (0, 0, 0.02), "lib_plastic_dark", seg=36)
    galette(k, oval(0.7, 0.68, 52, 2.15), 0.052, 0.36, m, r=0.075, creme=0.02, dy=-0.055, passepoil=False)
    ligne = [Vector((0.4 * math.cos(math.radians(a)), 0.39 * math.sin(math.radians(a)), 0)) for a in range(-30, 211, 5)]
    boudin(k, ligne, lambda p: 0.5 + 0.185 * doux((p.y + 0.1) / 0.42), 0.055, 0.085, m, bout=0.12, bosses=0.005)
    k.tube(at_z(oval(0.7, 0.68, 52, 2.15), 0.3, 0, -0.055, 1.004), 0.0042, m, seg=5, closed=True)
    coussin(k, 0.03, 0.02, 0.425, 0.42, "#b1865c", penche=62, cap=6, haut=0.26, puff=0.13)
