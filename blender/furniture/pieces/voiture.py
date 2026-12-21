"""Voiture citadine générique, sans marque. Avant vers -Y."""
import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from kit import bm_loft, oval, piece, smooth_path


# --------------------------------------------------------------------------- voiture : formes

DL, DW, CARRURE = 1.80, 0.80, 6.2                            # demi-longueur, demi-largeur, exposant du plan (2 = ovale, 10 = carré)
ESSIEUX, RAYON_ROUE, PASSAGE = (-1.13, 1.22), 0.296, 0.342
JUPE = 0.1                                                   # part du flanc en plastique noir, en bas


def courbe(points):
    """Fonction lisse passant par des points (x, y) rangés par x croissant."""
    fin = smooth_path([(x, y, 0) for x, y in points], 0.03)

    def f(x):
        for a, b in zip(fin, fin[1:]):
            if x <= b.x:
                return a.y + (b.y - a.y) * max(0, x - a.x) / max(1e-9, b.x - a.x)
        return fin[-1].y
    return f


HAUT = courbe([(-1.80, 0.70), (-1.72, 0.752), (-1.55, 0.815), (-1.25, 0.87), (-0.85, 0.912), (-0.4, 0.93), (0.3, 0.946), (1.0, 0.965), (1.5, 0.972), (1.80, 0.95)])
BAS = courbe([(-1.80, 0.285), (-1.62, 0.245), (-1.3, 0.222), (0, 0.22), (1.3, 0.222), (1.62, 0.265), (1.80, 0.32)])


def pan(a, w, l0, l1, p, cy=0.0):
    """Point du contour en plan à l'angle a : demi-largeur w, demi-longueurs l0 vers l'avant et l1 vers l'arrière."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return math.copysign(abs(c) ** (2 / p), c) * w, cy + math.copysign(abs(s) ** (2 / p), s) * (l0 if s < 0 else l1)


def angles(n, w, l, p, poids):
    """n angles symétriques, resserrés là où poids(x, y) est fort."""
    fin = [-90 + 180 * i / 3000 for i in range(3001)]
    pts = [pan(a, w, l, l, p) for a in fin]
    cumul = [0.0]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cumul.append(cumul[-1] + math.hypot(x1 - x0, y1 - y0) * poids((x0 + x1) / 2, (y0 + y1) / 2))
    demi, out, j = n // 2, [], 0
    for i in range(demi + 1):
        while j < len(fin) - 1 and cumul[j] < cumul[-1] * i / demi - 1e-9:
            j += 1
        out.append(fin[j])
    out[0], out[-1] = -90, 90
    return out + [180 - a for a in out[demi - 1:0:-1]]


def nez(x, y):
    """Avant légèrement bombé en plan."""
    return y + 0.1 * (abs(x) / DW) ** 2.4 * max(0, (-y - 1.2) / 0.6)


def bas_de_caisse():
    A = angles(88, DW, DL, CARRURE, lambda x, y: 1 + 0.9 * (x > 0.6 and any(abs(y - e) < 0.45 for e in ESSIEUX)) + 0.8 * (x > 0.45 and abs(y) > 1.45))
    rings = []
    for f, ix, i0, i1 in ((0.0, 0.11, 0.17, 0.17), (0.012, 0.045, 0.08, 0.085), (JUPE, 0.02, 0.028, 0.034), (0.24, 0.009, 0.005, 0.009), (0.42, 0.002, 0.0, 0.0), (0.58, 0.0, 0.008, 0.005),
                          (0.72, 0.003, 0.03, 0.016), (0.84, 0.012, 0.068, 0.032), (0.925, 0.03, 0.115, 0.052), (0.975, 0.056, 0.168, 0.08), (1.0, 0.092, 0.235, 0.12)):
        ring = []
        for a in A:
            x, y = pan(a, DW - ix, DL - i0, DL - i1, CARRURE)
            y = nez(x, y)
            z = BAS(y) + f * (HAUT(y) - BAS(y))
            for e in ESSIEUX:                                # ailes légèrement bombées
                d = math.hypot(y - e, z - RAYON_ROUE)
                x += math.copysign(0.021 * math.exp(-((d - 0.33) / 0.11) ** 2), x) * min(1, abs(x) / 0.7) ** 6
            ring.append((x, y, z))
        rings.append(ring)
    for ix, i0, i1 in ((0.16, 0.31, 0.18), (0.27, 0.4, 0.27), (0.42, 0.5, 0.38), (0.6, 0.6, 0.5), (DW, 0.7, 0.62)):
        rings.append([(x, nez(x, y), HAUT(y) + 0.05 * (1 - (x / (DW - 0.092)) ** 2)) for x, y in (pan(a, max(1e-7, DW - ix), DL - i0, DL - i1, CARRURE) for a in A)])
    return rings


def coupe_cabine(z):
    """Habitacle à la hauteur z : demi-largeur, demi-longueur, centre."""
    t = (z - 0.9) / 0.5
    y0, y1 = -0.87 + 0.6 * t + 0.08 * t * t, 1.61 - 0.09 * t - 0.17 * t * t
    return 0.742 - 0.055 * t - 0.07 * t * t, (y1 - y0) / 2, (y0 + y1) / 2


def habitacle():
    A = angles(60, 0.7, 1.1, 3.6, lambda x, y: 1 + 0.9 * (x > 0.35 and abs(y) > 0.75))
    rings = []
    for z in (0.88, 0.98, 1.08, 1.18, 1.27, 1.34, 1.38, 1.41):
        w, l, c = coupe_cabine(z)
        rings.append([(*pan(a, w, l, l, 3.6, c), z) for a in A])
    c = Vector((0, 0.52, 0))
    for s, z in ((0.982, 1.434), (0.945, 1.453), (0.86, 1.469), (0.66, 1.485), (0.36, 1.495), (0.0, 1.498)):
        ring = [Vector((x, y, 0)) for x, y, _ in rings[7]]
        rings.append([(*(c + (p - c) * s).xy, z) for p in ring] if s else [(c.x, c.y, z)])
    return rings


# --------------------------------------------------------------------------- voiture : découpe et pose sur la tôle

VUES = {"droite": ((0, 1, 0), (0, 0, 1), (1, 0, 0)), "avant": ((1, 0, 0), (0, 0, 1), (0, -1, 0)), "arriere": ((1, 0, 0), (0, 0, 1), (0, 1, 0)), "dessus": ((1, 0, 0), (0, 1, 0), (0, 0, 1))}


def situer(vue, a, b, c):
    """Point du dessin (a, b) d'une vue, à la profondeur c comptée vers l'extérieur."""
    x, y, z = (Vector(v) for v in VUES[vue])
    return x * a + y * b + z * c


def emporte_piece(vue, contour, debut, fin=3.0):
    return bm_loft([[situer(vue, a, b, c) for a, b in contour] for c in (debut, fin)])


def booleen(source, outils, operation):
    """source (bmesh, conservé) taillé par des bmesh fermés ; rend un bmesh neuf."""
    objets = []
    for bm in (source, *outils):
        me = bpy.data.meshes.new("outil")
        bm.to_mesh(me)
        objets.append(bpy.data.objects.new("outil", me))
        bpy.context.scene.collection.objects.link(objets[-1])
    for o in objets[1:]:
        md = objets[0].modifiers.new("b", "BOOLEAN")
        md.operation, md.object, md.solver = operation, o, "MANIFOLD"
    out = bmesh.new()
    out.from_mesh(bpy.data.meshes.new_from_object(objets[0].evaluated_get(bpy.context.evaluated_depsgraph_get())))
    for o in objets:
        bpy.data.objects.remove(o)
    return out


class Tole:
    """Carrosserie triangulée une fois pour toutes : ce qu'on y découpe l'épouse exactement."""

    def __init__(self, rings):
        self.bm = bm_loft(rings)
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces)
        self.arbre = BVHTree.FromBMesh(self.bm)

    def peau(self, f):
        return self.arbre.find_nearest(f.calc_center_median())[3] < 2e-4

    def decoupe(self, k, outils, mat, saillie, sauf=(), color=None):
        """Morceau de tôle pris dans tous les `outils` à la fois mais hors des `sauf`, décollé de `saillie`."""
        b = self.bm
        for o in outils:
            b = booleen(b, [o], "INTERSECT")
        b = booleen(b, sauf, "DIFFERENCE") if sauf else b
        bmesh.ops.delete(b, geom=[f for f in b.faces if not self.peau(f)], context="FACES")
        b.normal_update()
        for v, p in [(v, v.co + v.normal * saillie) for v in b.verts]:
            v.co = p
        return k.add(b, mat, color=color, soft=True)

    def poser(self, vue, points, saillie=0.0):
        """Projette des points du dessin sur la tôle ; rend (point, normale)."""
        d = -Vector(VUES[vue][2])
        hits = [self.arbre.ray_cast(situer(vue, a, b, 4), d)[:2] for a, b in points]
        return [(p + n * saillie, n) for p, n in hits]

    def ruban(self, k, vue, chemin, large=0.005, mat="lib_rubber", saillie=0.0012, pas=0.045, color=None):
        """Bande étroite plaquée sur la tôle : joint de porte, balai d'essuie-glace."""
        P = self.poser(vue, [(p.x, p.y) for p in smooth_path([(a, b, 0) for a, b in chemin], pas)], saillie)
        bords = []
        for i, (p, n) in enumerate(P):
            c = n.cross((P[min(i + 1, len(P) - 1)][0] - P[max(i - 1, 0)][0]).normalized()).normalized() * large / 2
            bords.append((p + c, p - c))
        bm = bmesh.new()
        V = [(bm.verts.new(a), bm.verts.new(b)) for a, b in bords]
        for (a, b), (c, d) in zip(V, V[1:]):
            bm.faces.new((b, d, c, a))
        bm.normal_update()
        return k.add(bm, mat, color=color, soft=True)


def arrondir(points, r, n=3):
    """Polygone 2D aux coins arrondis."""
    P = [Vector(p) for p in points]
    out = []
    for i, v in enumerate(P):
        rr = r[i] if isinstance(r, (list, tuple)) else r
        p0, p2 = (v + (q - v).normalized() * rr for q in (P[i - 1], P[(i + 1) % len(P)]))
        out += [(1 - t) ** 2 * p0 + 2 * t * (1 - t) * v + t * t * p2 for t in [j / n for j in range(n + 1)]]
    return [tuple(p) for p in out]


def elargir(points, e):
    """Contour (sens trigo) décalé de e vers l'extérieur."""
    P = [Vector(p) for p in points]
    T = [(P[(i + 1) % len(P)] - P[i - 1]).normalized() for i in range(len(P))]
    return [(p.x + t.y * e, p.y - t.x * e) for p, t in zip(P, T)]


# --------------------------------------------------------------------------- voiture : organes

def roue_voiture(k, x, y, s):
    """Pneu, jante à cinq branches, disque de frein ; s = côté extérieur."""
    rot, at, R = (0, 90 * s, 0), (x, y, RAYON_ROUE), RAYON_ROUE
    k.lathe([(0.19, -0.085), (0.264, -0.09), (R - 0.004, -0.074), (R, -0.058), (R, 0.058), (R - 0.004, 0.074), (0.264, 0.091), (0.222, 0.09), (0.202, 0.083)], at, "lib_rubber", 28, rot=rot)
    k.lathe([(0.184, -0.03), (0.184, 0.045), (0.193, 0.074), (0.203, 0.088), (0.208, 0.088), (0.206, 0.08)], at, "lib_chrome", 28, rot=rot, color="#aeb1b4")
    k.lathe([(0.184, -0.03), (0, -0.03)], at, "lib_rubber", 14, rot=rot)
    trous = []
    for i in range(5):
        c = 90 + 72 * i
        trous.append([(r * math.cos(math.radians(c + d)), r * math.sin(math.radians(c + d))) for r, d in ((0.072, -14), (0.135, -24.5), (0.171, -23), (0.179, 0), (0.171, 23), (0.135, 24.5), (0.072, 14))])
    k.holes([(0.192 * math.cos(math.tau * i / 28), 0.192 * math.sin(math.tau * i / 28)) for i in range(28)], trous, 0.022, (x + s * 0.05, y, R), "lib_chrome", r=0.004, rot=rot, color="#c9ccce")
    k.lathe([(0.03, 0), (0.03, 0.006), (0.024, 0.01), (0, 0.011)], (x + s * 0.071, y, R), "lib_rubber", 12, rot=rot)
    k.lathe([(0.135, 0.02), (0.06, 0.022), (0.06, 0.036), (0, 0.036)], (x + s * 0.002, y, R), "lib_chrome", 18, rot=rot, color="#6d7073")


def reflecteur(k, tole, x, z, r, color="#e4e7e9", seg=20):
    """Cuvette de phare calée juste derrière la glace, avec sa lentille."""
    y = max(p.y for p, _ in tole.poser("avant", [(x + r * math.cos(a), z + r * math.sin(a)) for a in (0, 0.8, 1.57, 2.4, 3.14, 4.7)])) + 0.012
    k.lathe([(r + 0.006, -0.004), (r + 0.006, 0.004), (r, 0.004), (r * 0.94, -r * 0.2), (r * 0.7, -r * 0.62), (r * 0.36, -r * 0.8), (0, -r * 0.84)], (x, y, z), "lib_chrome", seg, rot=(90, 0, 0), color=color)
    k.lathe([(r * 0.42, -r * 0.8), (r * 0.4, -r * 0.4), (r * 0.24, -r * 0.24), (0, -r * 0.18)], (x, y, z), "lib_glass", 12, rot=(90, 0, 0))


def retroviseur(k, tole):
    debut = len(k.parts)
    for tranches, mat in ((((-0.085, 0.3), (-0.074, 0.6), (-0.048, 0.86), (-0.01, 1.0), (0.026, 0.98)), "tint_ceramic"), (((0.0265, 0.92), (0.0275, 0.88)), "lib_chrome")):
        k.loft([[(u, y, v) for u, v in oval(0.19 * f, 0.13 * f, 16, 2.7)] for y, f in tranches], mat)
    k.group(debut, (0.822, -0.45, 1.015), (0, 4, -6))
    k.tube([(0.67, -0.42, 0.925), (0.75, -0.435, 0.95), (0.82, -0.45, 0.965)], 0.017, "lib_rubber", seg=8)


def plaque(k, y, z, s):
    """Plaque d'immatriculation vierge ; s = sens de l'extérieur (-1 avant, 1 arrière)."""
    k.box((0.534, 0.016, 0.122), (0, y, z - 0.006), "lib_rubber", r=0.003, seg=1)
    k.box((0.52, 0.004, 0.11), (0, y + s * 0.0085, z), "lib_ceramic", r=0.001, seg=1, color="#f0efe9")
    for x in (-0.239, 0.239):
        k.box((0.042, 0.002, 0.11), (x, y + s * 0.0108, z), "lib_ceramic", r=0.0003, seg=1, color="#2f4c8c")


def carrosserie(k, bas, optique):
    """Bas de caisse évidé : passages de roue, phares, calandre."""
    roues = [[(e + PASSAGE * math.cos(math.tau * i / 40), RAYON_ROUE + 0.006 + PASSAGE * math.sin(math.tau * i / 40)) for i in range(40)] for e in ESSIEUX]
    trous = [emporte_piece("droite", c, *b) for c in roues for b in ((0.54, 3), (-3, -0.54))]
    trous += [emporte_piece("avant", c, d) for c, d in ((optique, 1.4), ([(-a, b) for a, b in optique], 1.4), (arrondir([(-0.41, 0.345), (0.41, 0.345), (0.47, 0.452), (-0.47, 0.452)], 0.04), 1.7),
                                                         (arrondir([(-0.27, 0.628), (0.27, 0.628), (0.285, 0.662), (-0.285, 0.662)], 0.015), 1.6))]
    caisse = booleen(bas.bm, trous, "DIFFERENCE")
    w, l, cy = coupe_cabine(0.95)

    def zone(f):
        c = f.calc_center_median()
        if not bas.peau(f):
            return "phare" if c.y < -1.35 and c.z > 0.59 and abs(c.x) > 0.33 else "creux"
        if all((abs(v.co.x) / (w - 0.03)) ** 3.6 + (abs(v.co.y - cy) / (l - 0.04)) ** 3.6 < 1 and v.co.z > 0.85 for v in f.verts):
            return "cachee"                                  # tôle sous l'habitacle
        return "jupe" if c.z < BAS(c.y) + JUPE * (HAUT(c.y) - BAS(c.y)) + 1e-3 else "tole"
    for nom, mat, color in (("tole", "tint_ceramic", None), ("jupe", "lib_rubber", None), ("creux", "lib_rubber", None), ("phare", "lib_chrome", "#8d9296")):
        b = caisse.copy()
        bmesh.ops.delete(b, geom=[f for f in b.faces if zone(f) != nom], context="FACES")
        k.add(b, mat, color=color)


@piece("voiture", "Voiture citadine", "utility", "utility", variants=[("ardoise", "Bleu ardoise", "#4a6076"), ("creme", "Crème", "#e4dac4"), ("gris", "Gris perle", "#a9adaf"), ("sauge", "Vert sauge", "#8b9a86")],
       tags=["voiture", "auto", "garage", "allée", "parking", "extérieur"], budget=15000)
def voiture(k):
    bas, haut = Tole(bas_de_caisse()), Tole(habitacle())
    optique = arrondir([(0.365, 0.668), (0.53, 0.612), (0.70, 0.612), (0.772, 0.69), (0.755, 0.792), (0.63, 0.806), (0.45, 0.76)], [0.03, 0.06, 0.05, 0.05, 0.04, 0.06, 0.06])
    carrosserie(k, bas, optique)
    toit = haut.bm.copy()
    bmesh.ops.delete(toit, geom=[f for f in toit.faces if f.calc_center_median().z < 0.8801], context="FACES")
    k.add(toit, "tint_ceramic")
    # vitrages : verre sombre et joint noir
    porte = arrondir([(-0.475, 0.992), (0.40, 1.002), (0.42, 1.372), (0.03, 1.368), (-0.11, 1.31)], [0.04, 0.03, 0.03, 0.06, 0.05])
    custode = arrondir([(0.5, 1.004), (1.2, 1.022), (1.15, 1.2), (1.02, 1.35), (0.52, 1.372)], [0.03, 0.05, 0.06, 0.06, 0.03])
    pare_brise = arrondir([(-0.58, 0.992), (0, 0.978), (0.58, 0.992), (0.485, 1.375), (0, 1.398), (-0.485, 1.375)], [0.05, 0.2, 0.05, 0.06, 0.2, 0.06])
    lunette = arrondir([(-0.55, 1.045), (0, 1.035), (0.55, 1.045), (0.475, 1.35), (0, 1.368), (-0.475, 1.35)], [0.05, 0.2, 0.05, 0.06, 0.2, 0.06])
    for vue, contour, d in (("droite", porte, 0.2), ("droite", custode, 0.2), ("avant", pare_brise, 0.02), ("arriere", lunette, 0.7)):
        pieces = [haut.decoupe(k, [emporte_piece(vue, contour, d)], "lib_screen", 0.0022),
                  haut.decoupe(k, [emporte_piece(vue, elargir(contour, 0.014), d)], "lib_rubber", 0.0012, [emporte_piece(vue, elargir(contour, -0.008), d - 0.05)])]
        if vue == "droite":
            [k.mirror(p) for p in pieces]
    # un flanc, puis son symétrique
    debut = len(k.parts)
    haut.decoupe(k, [emporte_piece("droite", [(0.4, 0.995), (0.51, 0.997), (0.53, 1.38), (0.41, 1.38)], 0.2)], "lib_rubber", 0.0008)
    haut.ruban(k, "dessus", [(0.49, -0.1), (0.52, 0.5), (0.5, 1.2)], 0.013, pas=0.12)
    bas.ruban(k, "droite", [(-0.655, 0.885), (-0.665, 0.7), (-0.66, 0.5), (-0.62, 0.375), (-0.52, 0.335), (-0.1, 0.33), (0.3, 0.33), (0.42, 0.36), (0.475, 0.47), (0.475, 0.7), (0.47, 0.89)])
    bas.decoupe(k, [emporte_piece("avant", optique, 1.0)], "lib_glass", 0.001)
    bas.decoupe(k, [emporte_piece("droite", arrondir([(-0.86, 0.7), (-0.79, 0.705), (-0.79, 0.732), (-0.86, 0.728)], 0.012), 0.3)], "lib_ceramic", 0.002, color="#d8863a")
    for z0, z1, color in ((0.742, 0.9, "#9a1d1a"), (0.665, 0.736, "#e6d8c8")):
        bas.decoupe(k, [emporte_piece("arriere", arrondir([(0.56, z0), (0.95, z0), (0.95, z1), (0.585, z1)], 0.03), 1.2), emporte_piece("droite", arrondir([(1.55, z0), (2.2, z0), (2.2, z1), (1.58, z1)], 0.03), 0.3)], "lib_ceramic", 0.002, color=color)
    reflecteur(k, bas, 0.59, 0.702, 0.068)
    reflecteur(k, bas, 0.465, 0.69, 0.04, seg=16)
    reflecteur(k, bas, 0.695, 0.71, 0.03, "#e0923f", 14)
    k.box((0.02, 0.15, 0.024), (0.802, 0.34, 0.8), "lib_chrome", r=0.006, seg=1)
    retroviseur(k, haut)
    for p in k.parts[debut:]:
        k.mirror(p)
    # face avant, hayon, plaques
    bas.ruban(k, "dessus", [(0.655, -0.86), (0.635, -1.2), (0.58, -1.4), (0.4, -1.505), (0, -1.54), (-0.4, -1.505), (-0.58, -1.4), (-0.635, -1.2), (-0.655, -0.86)])
    bas.ruban(k, "arriere", [(-0.52, 0.93), (-0.515, 0.7), (-0.46, 0.575), (0, 0.565), (0.46, 0.575), (0.515, 0.7), (0.52, 0.93)])
    bas.ruban(k, "droite", [(1.42 + 0.062 * math.cos(math.tau * i / 14), 0.8 + 0.062 * math.sin(math.tau * i / 14)) for i in range(15)], 0.004)
    for chemin in ([(-0.5, 1.004), (-0.02, 1.036)], [(0.03, 0.998), (0.5, 1.03)]):
        haut.ruban(k, "avant", chemin, 0.012, saillie=0.007, pas=0.08)
    for i in range(3):
        k.box((0.84, 0.012, 0.007), (0, -1.735, 0.37 + 0.028 * i), "lib_chrome", r=0.002, seg=1, color="#55585b")
    plaque(k, -1.812, 0.482, -1)
    plaque(k, 1.808, 0.6, 1)
    k.box((0.36, 0.022, 0.02), (0, 1.798, 0.745), "lib_chrome", r=0.006, seg=1)
    k.tube([(-0.46, 1.6, 0.262), (-0.46, 1.765, 0.258)], 0.024, "lib_chrome", seg=14)
    for e in ESSIEUX:
        for s in (-1, 1):
            roue_voiture(k, s * 0.703, e, s)
