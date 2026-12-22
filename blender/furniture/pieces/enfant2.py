"""Chambre d'enfant, suite : petits sièges et table, chaise haute, commode, étagères nuages, veilleuse, toise, lit au sol et lit mezzanine.

Formes découpées (`silhouette` : réunion d'ovales) et formes rembourrées fondues en une seule peau (`fondre`) ; les jouets sont dans enfant3.py.
"""
import math

import bmesh
import bpy
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

from kit import Kit, at_z, piece, rounded_rect
from pieces.beds import Couchage, couette, matelas, oreiller
from pieces.chambre import BOIS, caisse, panneau, pile_livres, rangee_livres
from pieces.enfant import DOUCEURS, STYLES, VIVES, boudin, boule, crayons, cube, dessin, etoile
from pieces.loisirs import adoucir, aplats, pave, rond as pastille
from pieces.repas import cintre, rond
from pieces.salon import chemin_u, coussin, doux

Contour = list[tuple[float, float]]
ENCRE, CREME = "#3b332d", "#f6efe0"
PEINTS = [("blanc", "Blanc", "#f0ede6"), ("sauge", "Vert sauge", "#a7b49a"), ("bleu", "Bleu gris", "#93a8b8"), ("rose", "Rose poudré", "#dcb6a8")]
TENDRES = [("sauge", "Vert sauge", "#a5b197"), ("rose", "Rose poudré", "#dcb3a5"), ("moutarde", "Moutarde", "#d3a95c"), ("bleu", "Bleu gris", "#93a9b8")]


# --------------------------------------------------------------------------- formes communes

def silhouette(ovales: list[tuple], pas: float = 0.008, centre: tuple[float, float] = (0.0, 0.0), bas: float | None = None) -> Contour:
    """Contour (x, y) de la réunion d'ovales (cx, cy, rx, ry[, angle]), vue de `centre` : tête d'ours ou de lapin, nuage.
    bas = hauteur où le contour est coupé droit ; pas = longueur des segments."""
    tour = []
    for i in range(720):
        dx, dy, loin = math.cos(math.tau * i / 720), math.sin(math.tau * i / 720), 0.0
        for cx, cy, rx, ry, *angle in ovales:
            t = math.radians(angle[0]) if angle else 0.0
            c, s = math.cos(t), math.sin(t)
            px, py = centre[0] - cx, centre[1] - cy
            ux, uy, vx, vy = (px * c + py * s) / rx, (py * c - px * s) / ry, (dx * c + dy * s) / rx, (dy * c - dx * s) / ry
            a, b, q = vx * vx + vy * vy, ux * vx + uy * vy, ux * ux + uy * uy - 1
            if b * b >= a * q:
                loin = max(loin, (math.sqrt(b * b - a * q) - b) / a)
        x, y = centre[0] + dx * loin, centre[1] + dy * loin
        tour.append((x, y if bas is None else max(y, bas)))
    lon = [0.0]
    for p, q in zip(tour, tour[1:] + tour[:1]):
        lon.append(lon[-1] + math.dist(p, q))
    n, pts, j = round(lon[-1] / pas), [], 0
    for i in range(n):
        s = lon[-1] * i / n
        while lon[j + 1] < s:
            j += 1
        t = (s - lon[j]) / max(1e-9, lon[j + 1] - lon[j])
        (x0, y0), (x1, y1) = tour[j], tour[(j + 1) % 720]
        pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))

    def plie(i: int) -> bool:                                # les points au milieu d'un bord droit ne servent à rien
        (ax, ay), (bx, by), (cx, cy) = pts[i - 1], pts[i], pts[(i + 1) % n]
        return abs((bx - ax) * (cy - ay) - (by - ay) * (cx - ax)) > 1e-7
    return [pts[i] for i in range(n) if plie(i)]


def fondre(k: Kit, debut: int, mat: str, maille: float = 0.007, lissage: int = 8, budget: int = 2600, color: str | None = None) -> object:
    """Réunit les formes pleines posées depuis `debut` en une seule peau aux jonctions douces, comme une housse tendue sur la mousse."""
    bm = bmesh.new()
    for o in k.parts[debut:]:
        me = o.data.copy()
        me.transform(o.matrix_world)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        bpy.data.objects.remove(o)
    del k.parts[debut:]
    masse = bpy.data.meshes.new("masse")
    bm.to_mesh(masse)
    bm.free()
    o = bpy.data.objects.new("masse", masse)
    bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new("v", "REMESH")
    md.mode, md.voxel_size = "VOXEL", maille
    md = o.modifiers.new("s", "SMOOTH")
    md.factor, md.iterations = 0.5, lissage
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    n = sum(len(p.vertices) - 2 for p in ev.data.polygons)
    if n > budget:
        o.modifiers.new("d", "DECIMATE").ratio = budget / n
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = bpy.data.meshes.new_from_object(ev)
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(masse)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    return k.add(bm, mat, color=color, soft=True)


def matelassee(k: Kit, contour: Contour, ep: float, mat: str, color: str | None = None, n: int = 4) -> object:
    """Forme de tissu rembourrée, à plat, renflée au milieu et pincée sur la couture (oreille, étoile, nuage). ep = demi-épaisseur."""
    rangs = []
    for i in range(-n, n + 1):
        a = math.radians(88 * i / n)
        rangs.append(at_z(contour, ep * math.sin(a), k=max(0.03, math.cos(a) ** 0.7)))
    return k.loft(rangs, mat, soft=True, color=color)


def planche(k: Kit, contour: Contour, ep: float, mat: str, at: tuple, r: float = 0.0055, color: str | None = None, rot: tuple = (90, 0, 0), grain: int | None = None) -> object:
    """Planche découpée (contour autour de l'origine), debout contre le mur par défaut : chant adouci, belle face en anneaux pour que les ombres de coin s'y
    fondent sans rayures. rot = (0, 0, 0) : à plat, belle face dessus ; grain = axe du fil du bois."""
    large = max(abs(x) for x, _ in contour)
    rangs = [(0, 1 - 0.5 * r / large), (0.5 * r, 1), (ep - r, 1), (ep - 0.3 * r, 1 - 0.3 * r / large), (ep, 1 - r / large), (ep, 0.84), (ep, 0.6), (ep, 0.3)]
    return k.loft([at_z(contour, z, k=q) for z, q in rangs], mat, at, rot=rot, color=color, grain=grain)


def couture(k: Kit, o: object, points: list[tuple], mat: str, r: float = 0.0026, color: str | None = None) -> object:
    """Couture en relief posée sur une forme molle : chaque (x, y) descend sur la peau de `o`."""
    me = o.data
    arbre = BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    ligne = [arbre.ray_cast(Vector((x, y, 3)), Vector((0, 0, -1)))[0] for x, y in points]
    return k.tube([p for p in ligne if p], r, mat, seg=5, color=color)


def froisser(k: Kit, o: object, demi: tuple[float, float], amp: float = 0.02, pas: float = 0.17, cap: float = 28) -> None:
    """Plis vifs d'une toile froissée : crêtes sinueuses en deux sens, effacées par endroits, nulles sur l'ourlet. demi = demi-dimensions du tissu à plat (UV)."""
    me, graines = o.data, [Vector([k.rng.uniform(-50, 50) for _ in range(3)]) for _ in range(4)]
    plat = {lo.vertex_index: me.uv_layers[0].data[lo.index].uv.copy() for lo in me.loops}
    for v, n in [(v, v.normal.copy()) for v in me.vertices]:
        q, haut = Vector((*plat[v.index], 0)), 0.0
        bord = min(1.0, max(0.0, min(demi[0] - abs(q.x), demi[1] - abs(q.y))) / 0.09)
        for i, (a, part) in enumerate(((cap, 1.0), (cap + 63, 0.75))):
            t = (q.x * math.cos(math.radians(a)) + q.y * math.sin(math.radians(a))) / pas + 1.5 * noise.noise(q / 0.36 + graines[i])
            haut += part * (1 - abs(2 * (t % 1) - 1)) ** 1.6 * max(0.0, 0.45 + 1.3 * noise.noise(q / 0.42 + graines[i + 2]))
        v.co += n * amp * bord * haut
    me.update()


def doudou(k: Kit, at: tuple, genre: str = "ours", echelle: float = 1.0, cap: float = 0.0, mat: str = "lib_fiber", color: str | None = "#c69a63", clair: str = "#f3e9d6",
           noeud: str | None = None, penche: tuple[float, float] = (0, 0), budget: int = 1050, buste: bool = False) -> None:
    """Peluche assise d'une seule peau, face à -Y, 26 cm (ours, lapin, éléphant ou renard) : deux fois plus légère que `ours`. penche = degrés autour de x puis y ;
    buste = sans les jambes (rangée dans un panier)."""
    debut = len(k.parts)
    boule(k, 1, (0, 0, 0.082), mat, 0.062, 0.055, 0.08, 20, 12)
    boule(k, 1, (0, -0.012, 0.186), mat, 0.058, 0.053, 0.051, 20, 12)
    for s in (-1, 1):
        boudin(k, [(s * 0.045, -0.006, 0.128), (s * 0.072, -0.03, 0.1), (s * 0.08, -0.064, 0.07)], 0.021, 0.0195, mat)
        if not buste:
            boudin(k, [(s * 0.032, -0.02, 0.029), (s * 0.05, -0.075, 0.026), (s * 0.062, -0.122, 0.027)], 0.027, 0.025, mat)
            boule(k, 1, (s * 0.063, -0.124, 0.034), mat, 0.024, 0.0195, 0.033, 14, 8)
        if genre == "ours":
            boule(k, 1, (s * 0.043, -0.004, 0.227), mat, 0.0205, 0.0125, 0.0205, 14, 8)
        elif genre == "lapin":
            boudin(k, [(s * 0.02, -0.004, 0.222), (s * 0.03, 0.006, 0.268), (s * (0.036 if s < 0 else 0.064), 0.0, 0.316 if s < 0 else 0.283)], 0.0165, 0.0155, mat)
        elif genre == "éléphant":
            boule(k, 1, (s * 0.074, 0.0, 0.19), mat, 0.041, 0.0115, 0.046, 16, 8, rot=(0, 0, s * 24))
        else:
            k.taper([(s * 0.034, -0.004, 0.215), (s * 0.044, -0.003, 0.262)], 0.024, 0.005, mat, step=0.01, seg=12)
    if genre == "éléphant":
        k.taper([(0, -0.05, 0.182), (0, -0.083, 0.166), (0, -0.092, 0.128), (0, -0.103, 0.1), (0, -0.122, 0.1)], 0.021, 0.0115, mat, seg=12)
    elif genre == "renard":
        k.taper([(0, -0.045, 0.178), (0, -0.088, 0.17)], 0.027, 0.008, mat, seg=12)
        boudin(k, [(0.03, 0.04, 0.03), (0.095, 0.035, 0.035), (0.118, -0.02, 0.045)], 0.022, 0.028, mat)
    fondre(k, debut, mat, 0.0056, 6, budget, color)
    for s in (-1, 1):
        boule(k, 0.0056, (s * 0.0225, -0.0605, 0.196), "lib_accent", 1, 0.75, 1.1, 7, 4, ENCRE)
        if not buste:
            boule(k, 1, (s * 0.0635, -0.1405, 0.034), mat, 0.0155, 0.004, 0.022, 9, 4, clair)
        if genre == "éléphant":
            boule(k, 1, (s * 0.0765, -0.0085, 0.189), mat, 0.029, 0.006, 0.034, 12, 5, clair, rot=(0, 0, s * 24))
        elif genre == "renard":
            boule(k, 1, (s * 0.0175, -0.0605, 0.1635), mat, 0.0205, 0.0125, 0.0145, 10, 6, clair, rot=(0, 0, s * 20))
    if genre in ("ours", "lapin"):
        boule(k, 1, (0, -0.0575, 0.172), mat, 0.026, 0.0185, 0.0195, 12, 6, clair)
        boule(k, 0.0068, (0, -0.0755, 0.179), "lib_accent", 1.3, 0.75, 0.9, 7, 4, "#c98a7c" if genre == "lapin" else ENCRE)
    elif genre == "renard":
        boule(k, 0.0085, (0, -0.0885, 0.1725), "lib_accent", 1, 0.9, 0.95, 8, 5, ENCRE)
    if noeud:                                                # nœud papillon
        for s in (-1, 1):
            boule(k, 1, (s * 0.0175, -0.0555, 0.138), "lib_accent", 0.0165, 0.0065, 0.0125, 8, 4, noeud, rot=(0, -12 * s, 0))
        boule(k, 0.0062, (0, -0.0605, 0.138), "lib_accent", seg=7, n=4, color=noeud)
    k.group(debut, (0, 0, 0), (penche[0], penche[1], 0))
    k.group(debut, at, (0, 0, cap), echelle)


# --------------------------------------------------------------------------- papier et crayons

def papier(k: Kit, x: float, y: float, z: float, cap: float = 0.0, w: float = 0.297, d: float = 0.21, color: str = "#fbf8f0", corne: float = 0.007) -> None:
    """Feuille à dessin posée, deux coins opposés un peu relevés."""
    def point(u: float, v: float) -> tuple[float, float, float]:
        return u * w / 2, v * d / 2, 0.0007 + corne * max(0.0, u * v) ** 5
    debut = len(k.parts)
    k.sheet([[point(i / 2 - 1, j / 1.5 - 1) for i in range(5)] for j in range(4)], "lib_accent", thick=0.0005, color=color)
    k.group(debut, (x, y, z), (0, 0, cap))


def crayon(k: Kit, x: float, y: float, z: float, cap: float, color: str, long: float = 0.15) -> None:
    """Crayon de couleur à six pans, couché."""
    debut, a, b = len(k.parts), long / 2 - 0.019, long / 2 - 0.0045
    k.tube([(-long / 2, 0, 0), (a, 0, 0)], 0.0037, "lib_accent", seg=6, color=color)
    k.tube([(a, 0, 0), (b, 0, 0)], [0.0037, 0.0013], "lib_accent", seg=6, color="#e8cba0")
    k.tube([(b, 0, 0), (long / 2, 0, 0)], [0.0013, 0.0003], "lib_accent", seg=6, color=color)
    k.group(debut, (x, y, z + 0.0034), (0, 0, cap))


def arc_en_ciel(k: Kit, x: float, y: float, z: float, cap: float = 0.0) -> None:
    """Arc-en-ciel et deux nuages, au feutre."""
    debut = len(k.parts)
    for i, c in enumerate(("#c9674f", "#dfa84a", "#8fa37c", "#6f9aa8")):
        r = 0.082 - 0.0085 * i
        k.strands([[(r * math.cos(a), -0.045 + r * math.sin(a) * 1.05, 0) for a in (math.pi * (0.03 + 0.94 * j / 10) for j in range(11))]], 0.0022, "lib_accent", seg=4, color=c)
    for s in (-1, 1):
        k.strands([[(s * 0.07 + 0.03 * math.cos(t) + 0.004 * math.sin(5 * t), -0.052 + 0.014 * math.sin(t) + 0.003 * math.cos(6 * t), 0) for t in (math.tau * j / 13 for j in range(14))]], 0.0011, "lib_accent", seg=4, color="#8a97a0")
    k.group(debut, (x, y, z), (0, 0, cap))


# --------------------------------------------------------------------------- table et chaises

def chaise_animal(k: Kit, m: str, bois: str, at: tuple, cap: float, lapin: bool) -> None:
    """Petite chaise, assise à 28 cm, dossier découpé en tête d'ours ou de lapin vers -Y ; museau peint au dos."""
    debut = len(k.parts)
    k.plate(0.29, 0.27, 0.016, (0, 0, 0.264), m, corner=0.08, r=0.0055, n=5)
    k.legs(0.29, 0.27, 0.266, bois, 0.0145, 0.0105, splay=9, inset=0.052, seg=12)
    for s in (-1, 1):
        k.tube([(s * 0.062, -0.098, 0.262), (s * 0.062, -0.1325, 0.44)], [0.0105, 0.0095], bois, seg=10)
    tete = len(k.parts)
    oreilles = [(s * 0.05, 0.106, 0.0265, 0.07, -8 * s) for s in (-1, 1)] if lapin else [(s * 0.09, 0.068, 0.038, 0.038) for s in (-1, 1)]
    k.prism(silhouette([(0, 0, 0.122, 0.085), *oreilles], 0.0175), 0.014, (0, 0, 0), m, r=0.0045)
    yeux = [[(s * 0.05 + 0.0125 * math.cos(a), 0.006 + 0.0085 * math.sin(a), 0.0143) for a in (math.pi * (1 + j / 5) for j in range(6))] for s in (-1, 1)]
    k.strands(yeux, 0.0013, "lib_accent", seg=4, color=ENCRE)
    boule(k, 0.0085, (0, -0.012, 0.0135), "lib_accent", 1.25, 0.8, 0.45, 12, 5, "#c98a7c" if lapin else ENCRE)
    k.group(tete, (0, -0.1155, 0.445), (101, 0, 0))
    k.group(debut, at, (0, 0, cap))


@piece("table_enfant", "Table ronde et deux chaises", "leisure", "toy", variants=DOUCEURS, styles=STYLES,
       tags=["enfant", "chambre d'enfant", "table", "chaise", "petite table", "dessin", "coloriage", "crayons", "activités", "salon", "jardin"])
def table_enfant(k: Kit) -> None:
    m, bois, h, r = "tint_lacquer", "lib_pine", 0.48, 0.35
    rond(k, r, h - 0.018, 0.018, m, n=48, biseau=0.006)
    for i in range(4):
        c, s = math.cos(math.radians(45 + 90 * i)), math.sin(math.radians(45 + 90 * i))
        k.cyl(0.034, 0.036, 0.013, (0.225 * c, 0.225 * s, h - 0.0305), bois, seg=14, bevel=0.003)
        k.tube([(0.3 * c, 0.3 * s, 0), (0.225 * c, 0.225 * s, h - 0.028)], [0.0135, 0.0205], bois, seg=14)
    chaise_animal(k, m, bois, (-0.475, -0.03, 0), -84, True)
    chaise_animal(k, m, bois, (0.47, 0.05, 0), 98, False)
    debut = len(k.parts)                                     # le dessin en cours, un autre déjà fini, les crayons
    papier(k, 0, 0, 0)
    dessin(k, -0.005, 0, 0.0018)
    k.group(debut, (-0.135, -0.055, h), (0, 0, -78))
    debut = len(k.parts)
    papier(k, 0, 0, 0, color="#f4ecd9")
    arc_en_ciel(k, 0, -0.004, 0.0018)
    k.group(debut, (0.15, -0.03, h), (0, 0, 72))
    crayons(k, (0.02, 0.205, h))
    for x, y, cap, c in ((0.012, 0.03, 63, VIVES[0]), (0.035, -0.065, 104, VIVES[2]), (0.012, -0.215, 12, VIVES[1]), (0.155, 0.19, -24, VIVES[3])):
        crayon(k, x, y, h, cap, c)
    k.box((0.032, 0.018, 0.011), (-0.05, 0.14, h), "lib_accent", r=0.003, rot=(0, 0, 28), color="#e8c4b8")
    k.surface(h)


# --------------------------------------------------------------------------- petit club et pouf éléphant

@piece("fauteuil_enfant", "Petit fauteuil club", "seating", "armchair", variants=TENDRES, styles=["scandinave", "retro", "classique"],
       tags=["enfant", "chambre d'enfant", "fauteuil", "petit fauteuil", "velours", "lecture", "club"])
def fauteuil_enfant(k: Kit) -> None:
    m, zb, ep = "tint_velvet", 0.056, 0.084
    total, pos = chemin_u(0.186, -0.2, 0.128, 0.115)

    def section(s: float) -> Contour:
        """Coussin enveloppant : joue intérieure, gros bourrelet du dessus, dos un peu bombé ; il baisse vers l'avant et s'arrondit au bout."""
        bout = min(s, total - s)
        h = 0.345 + 0.125 * doux((bout - 0.1) / 0.36)
        e = 0.036 * (1 - math.sqrt(1 - (1 - min(1.0, bout / 0.036)) ** 2))
        pts = [(e - 0.006 * math.sin(math.pi * i / 4), zb + 0.01 + (h - 0.05 - zb) * i / 4) for i in range(5)]
        pts += [(ep / 2 + (ep / 2 + 0.004 - e) * math.cos(a), h - 0.04 + (0.04 - 0.7 * e) * math.sin(a)) for a in (2.75, 2.3, 1.85, 1.4, 0.95, 0.5)]
        return pts + [(ep - e + 0.004, h - 0.05), (ep - e + 0.009, (h + zb) / 2 + 0.03), (ep - e + 0.007, zb + 0.07), (ep - e, zb + 0.018), (ep - e - 0.008, zb + 0.002), (e + 0.008, zb + 0.002)]
    n = 34
    arrets = [0, 0.004, 0.013, 0.036] + [0.036 + (total - 0.072) * i / n for i in range(1, n)] + [total - 0.036, total - 0.013, total - 0.004, total]
    rangs = []
    for s in arrets:
        (x, y), (nx, ny) = pos(s)
        rangs.append([(x + nx * q, y + ny * q, z) for q, z in section(s)])
    k.rumple(k.loft(rangs, m, soft=True), 0.003, 0.12)
    k.tube([(x, y, z) for x, y, z in (rang[11] for rang in rangs[2:-2])], 0.0036, m, seg=5)          # passepoils : arête du dossier, bouts des accoudoirs
    for i in (2, -3):
        k.tube([Vector(p) + Vector((0, -0.002, 0)) for p in rangs[i]], 0.0034, m, seg=5, closed=True)
    k.cushion(0.38, 0.385, 0.135, (0, -0.028, zb), m, r=0.016, crown=0.0, res=0.3)
    k.boxed(0.37, 0.352, 0.1, (0, -0.046, zb + 0.118), m, soft=0.36, res=0.055, bow=0.05, corner=0.5, piping=0.0036)
    for x in (-0.195, 0.195):
        for y in (-0.155, 0.145):
            k.lathe([(0, 0), (0.0135, 0), (0.0155, 0.003), (0.022, 0.05), (0.022, 0.06), (0, 0.06)], (x, y, 0), "lib_pine", 18)
    coussin(k, 0.055, -0.015, 0.272, 0.215, "#f1e8d8", penche=64, cap=-9, roulis=4, puff=0.085)


@piece("pouf_animal", "Pouf éléphant", "leisure", "toy", variants=[("gris", "Gris perle", "#b4b5b2"), ("rose", "Rose poudré", "#dcb3a5"), ("sauge", "Vert sauge", "#a9b59b"), ("moutarde", "Moutarde", "#d6ad60")], styles=STYLES,
       tags=["enfant", "bébé", "chambre d'enfant", "pouf", "éléphant", "tabouret", "peluche", "siège", "salon"])
def pouf_animal(k: Kit) -> None:
    m = "tint_boucle"
    debut = len(k.parts)                                     # masse de mousse : corps, pattes, tête et trompe, tournés vers -X
    k.loft([[(x, b * math.copysign(abs(math.cos(t)) ** 0.88, math.cos(t)), zc + h * math.copysign(abs(math.sin(t)) ** 0.88, math.sin(t))) for t in (math.tau * i / 28 for i in range(28))]
            for x, b, h, zc in ((-0.16, 0.05, 0.05, 0.225), (-0.145, 0.1, 0.095, 0.225), (-0.1, 0.142, 0.125, 0.222), (-0.03, 0.16, 0.137, 0.22), (0.05, 0.165, 0.14, 0.218), (0.12, 0.156, 0.135, 0.214), (0.18, 0.128, 0.116, 0.208), (0.216, 0.086, 0.08, 0.202), (0.23, 0.04, 0.04, 0.2))], m)
    for x in (-0.085, 0.13):
        for y in (-0.092, 0.092):
            k.lathe([(0, 0), (0.054, 0), (0.062, 0.007), (0.064, 0.022), (0.059, 0.09), (0.06, 0.19), (0, 0.2)], (x, y, 0), m, 24)
    boule(k, 1, (-0.205, 0, 0.29), m, 0.132, 0.137, 0.13, 28, 16)
    k.taper([(-0.275, 0, 0.275), (-0.338, 0, 0.225), (-0.362, 0, 0.16), (-0.362, 0, 0.1), (-0.382, 0, 0.052), (-0.422, 0, 0.044), (-0.448, 0, 0.078)], 0.07, 0.028, m, seg=18)
    corps = fondre(k, debut, m, 0.0078, 12, 2400)
    # oreilles : deux toiles rembourrées, l'intérieur en coton clair
    forme = silhouette([(0.09, 0.016, 0.1, 0.103), (0.052, -0.062, 0.058, 0.062), (0.02, 0.03, 0.05, 0.055)], 0.03, centre=(0.07, 0.0))
    forme = [(x - 0.07, y) for x, y in forme]
    for mat, q, ep, dz, color in ((m, 1.0, 0.018, 0.0, None), ("lib_weave", 0.76, 0.008, 0.0125, "#f3e6d8")):
        o = matelassee(k, [(x * q, y * q) for x, y in forme], ep, mat, color, n=3)
        cintre(o, lambda x, y, z, dz=dz: (x + 0.07, y, z + dz + 1.1 * x * x + 0.008 * math.sin(16 * y)))
        k.group(len(k.parts) - 1, (-0.176, -0.118, 0.284), (90, 4, -27))
        k.mirror(o, axis=1)
    for s in (-1, 1):
        boule(k, 0.0115, (-0.3105, s * 0.0745, 0.318), "lib_plastic_dark", 1, 1, 1, 12, 6)
        for x in (-0.085, 0.13):                            # ongles
            for a in (150, 180, 210):
                c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
                boule(k, 0.0135, (x + 0.0565 * c, s * 0.092 + 0.0565 * d, 0.018), "lib_weave", 0.62, 1, 1.05, 8, 4, "#f3e6d8", rot=(0, 0, a))
    couture(k, corps, [(-0.3 + 0.51 * i / 18, 0) for i in range(19)], m)                             # couture du front au dos
    k.tube([(0.222, 0, 0.235), (0.252, 0, 0.224), (0.265, 0, 0.18), (0.264, 0, 0.14)], 0.0065, m, seg=7, smooth=0.015)
    k.strands([[(0.264 + 0.003 * math.cos(a), 0.003 * math.sin(a), 0.146), (0.265 + 0.013 * math.cos(a), 0.013 * math.sin(a), 0.116), (0.264 + 0.006 * math.cos(a), 0.006 * math.sin(a), 0.09)] for a in (math.tau * i / 9 for i in range(9))], (0.0042, 0.0018), m, seg=4, caps=True)


# --------------------------------------------------------------------------- chaise haute évolutive

def longeron(k: Kit, a: tuple[float, float], b: tuple[float, float], large: float, ep: float, x: float, mat: str) -> None:
    """Planche inclinée dans le plan (y, z), de a (au sol, coupée à plat) à b (bout rond), fil du bois dans sa longueur ; x = milieu de l'épaisseur."""
    long, dy, dz = math.dist(a, b), b[0] - a[0], b[1] - a[1]
    r, q = large / 2, large / 2 * dy / dz
    bout = [(long - r + r * math.cos(t), r * math.sin(t)) for t in (math.radians(-90 + 22.5 * i) for i in range(9))]
    debut = len(k.parts)
    k.prism([(q, -r), *bout, (-q, r)], ep, (0, 0, 0), mat, r=0.0045, rot=(90, 0, 90))
    k.group(debut, (x - ep / 2, a[0], a[1]), (math.degrees(math.atan2(dz, dy)), 0, 0))


@piece("chaise_haute", "Chaise haute évolutive", "seating", "chair", variants=BOIS, styles=["scandinave", "contemporain"],
       tags=["enfant", "bébé", "chaise haute", "chaise", "repas", "évolutive", "réglable", "bois", "cuisine", "salle à manger"])
def chaise_haute(k: Kit) -> None:
    b, acier, xb, ep = "tint_oak", "lib_steel", 0.219, 0.022
    pied, haut = (-0.215, 0.0), (0.14, 0.8)

    def axe(z: float) -> float:
        """Profondeur du milieu du montant à la hauteur z."""
        return pied[0] + (haut[0] - pied[0]) * z / haut[1]
    for s in (-1, 1):
        longeron(k, pied, haut, 0.056, ep, s * xb, b)
        longeron(k, (0.232, 0.0), (axe(0.43) + 0.012, 0.43), 0.044, ep - 0.004, s * (xb - 0.021), b)
        for i in range(17):                                  # crans tous les 35 mm : assise et marchepied s'y glissent
            z = 0.115 + 0.035 * i
            k.box((0.0012, 0.05, 0.006), (s * (xb - ep / 2 - 0.0002), axe(z + 0.003), z), b, r=0, color="#5d554c")
    large = 2 * xb - ep
    for z, y0, p, coin in ((0.5, -0.185, 0.268, 0.06), (0.255, -0.232, 0.2, 0.045)):
        contour = [(x, p / 2 - v) for x, v in panneau(large - 0.004, p, (0.004, coin, coin, 0.004), 6)][::-1]
        planche(k, contour, 0.017, b, (0, y0 + p / 2, z), rot=(0, 0, 0), grain=0)
        k.tube([(-xb, axe(z - 0.02), z - 0.02), (xb, axe(z - 0.02), z - 0.02)], 0.004, acier, seg=8)
        for s in (-1, 1):
            k.lathe([(0, 0), (0.0095, 0), (0.0095, 0.002), (0.007, 0.0034), (0, 0.0036)], (s * (xb + ep / 2), axe(z - 0.02), z - 0.02), acier, 14, rot=(0, 90 * s, 0))
    k.cyl(0.0105, 0.0105, large, (-large / 2, 0.17, 0.12), b, seg=14, rot=(0, 90, 0))
    for z, h in ((0.628, 0.06), (0.727, 0.066)):             # dossier : deux lattes cintrées
        y = axe(z + h / 2)
        k.sweep([(x, y + 0.03 * (1 - (x / 0.21) ** 2), z + h / 2) for x in (0.209 * (i / 6 - 1) for i in range(13))], (h, 0.012), b, up=(0, 1, -0.42), corner=0.005, tip=0.001)
    y = axe(0.66)                                            # arceau de sécurité et sa sangle d'entrejambe
    demi = [(-0.207, y, 0.66), (-0.206, y - 0.1, 0.66), (-0.178, y - 0.178, 0.66), (-0.1, y - 0.213, 0.66), (0, y - 0.222, 0.66)]
    k.sweep(demi + [(-x, yy, z) for x, yy, z in demi[-2::-1]], (0.017, 0.03), b, smooth=0.03, corner=0.007)
    ya = y - 0.222
    k.box((0.034, 0.026, 0.039), (0, ya, 0.6405), "lib_leather", r=0.005)
    k.sweep([(0, ya - 0.004, 0.645), (0, ya + 0.004, 0.6), (0, ya + 0.022, 0.555), (0, ya + 0.03, 0.512)], (0.027, 0.0032), "lib_leather", up=(0, -1, 0), corner=0.001, tip=0, smooth=0.02)
    k.boxed(0.375, 0.232, 0.034, (0, -0.052, 0.5165), "lib_stars", soft=0.45, res=0.05, bow=0.05, piping=0.0028, corner=0.5)
    k.boxed(0.335, 0.2, 0.032, (0, axe(0.665) - 0.009, 0.65), "lib_stars", soft=0.5, res=0.05, bow=0.06, piping=0.0028, rot=(67, 0, 0), corner=0.6)


# --------------------------------------------------------------------------- commode arrondie, poignées étoiles

@piece("commode_enfant", "Commode étoile", "storage", "dresser", variants=DOUCEURS, styles=["scandinave", "retro"],
       tags=["enfant", "bébé", "chambre d'enfant", "commode", "tiroirs", "étoile", "arrondie", "rangement linge", "laqué"])
def commode_enfant(k: Kit) -> None:
    m, bois, w, d, zb, h, e, jeu = "tint_lacquer", "lib_pine", 0.8, 0.42, 0.15, 0.65, 0.02, 0.003
    dehors, dedans = [[(x, z + h / 2) for x, z in rounded_rect(w - 2 * q, h - 2 * q, 0.085 - q, 9)] for q in (0, e)]
    k.holes(dehors, [dedans], d, (0, d / 2, zb), m, r=0.006, seg=2, rot=(90, 0, 0))
    k.prism([(x, z + h / 2) for x, z in rounded_rect(w - 1.4 * e, h - 1.4 * e, 0.07, 6)], 0.006, (0, d / 2 - 0.006, zb), m, r=0, rot=(90, 0, 0))
    ht, coin = (h - 2 * e - 4 * jeu) / 3, 0.062
    k.box((w - 2 * e - 0.01, 0.004, h - 2 * e - 0.06), (0, -d / 2 + 0.03, zb + e + 0.03), m, r=0, color="#8d8980")      # l'ombre derrière les jeux
    for i, coins in enumerate(((coin, 0, 0, coin), (0, 0, 0, 0), (0, coin, coin, 0))):
        z = zb + e + jeu + i * (ht + jeu)
        k.prism(panneau(w - 2 * e - 2 * jeu, ht, coins, 8), 0.018, (0, -d / 2 + 0.022, z), m, r=0.0025, rot=(90, 0, 0))
        for s in (-1, 1):
            x, zz, y = s * 0.2, z + ht / 2, -d / 2 + 0.004
            k.cyl(0.0075, 0.0085, 0.017, (x, y, zz), bois, seg=12, rot=(90, 0, 0))
            k.prism(adoucir(etoile(0.0315, 0.56), 0.007, 2), 0.014, (x, y - 0.015, zz - 0.002), bois, r=0.0045, rot=(90, 0, 0))
    for y in (-0.125, 0.125):
        k.box((w - 0.17, 0.034, 0.024), (0, y, zb - 0.0235), bois, r=0.004)
        for s in (-1, 1):
            k.tube([(s * 0.355, y * 1.24, 0), (s * 0.29, y * 1.0, zb - 0.002)], [0.0135, 0.0215], bois, seg=16)
    k.surface(zb + h)


# --------------------------------------------------------------------------- étagères nuages

def goutte(k: Kit, x: float, y: float, haut: float, long: float, color: str, r: float = 0.0145) -> None:
    """Goutte de feutrine au bout de son fil."""
    z = haut - long
    k.strands([[(x, y, haut), (x, y, z)]], 0.0009, "lib_accent", seg=3, color="#d9cfbe")
    k.lathe([(0, 0), (r * 0.62, r * 0.18), (r, r * 0.85), (r * 0.86, r * 1.5), (r * 0.42, r * 2.4), (0, r * 3.1)], (x, y, z - r * 2.9), "lib_fiber", 9, color=color)


@piece("etagere_nuages", "Étagères nuages", "storage", "shelf", mount="wall", mount_height=1.05, variants=[DOUCEURS[0], DOUCEURS[3], DOUCEURS[2], DOUCEURS[1]], styles=["scandinave"],
       tags=["enfant", "bébé", "chambre d'enfant", "étagère", "murale", "nuage", "livres", "lot de 2"])
def etagere_nuages(k: Kit) -> None:
    m, bois = "tint_lacquer", "lib_pine"

    def nuage(x: float, z: float, formes: list[tuple], bas: float, w: float, dx: float = 0.0, p: float = 0.13) -> float:
        """Fond en nuage et sa tablette de pin ; rend la hauteur du dessus."""
        planche(k, silhouette(formes, 0.021, bas=bas), 0.018, m, (x, 0, z))
        k.prism([(x + dx + a, -0.0175 - b) for a, b in panneau(w, p, (0, 0.05, 0.05, 0), 7)], 0.018, (0, 0, z + bas + 0.014), bois, r=0.0045)
        for s in (-1, 1):                                    # deux tourillons cachés dessous
            k.cyl(0.006, 0.006, 0.06, (x + dx + s * w * 0.32, -0.018, z + bas + 0.008), bois, seg=10, rot=(90, 0, 0))
        return z + bas + 0.032
    z1 = nuage(-0.18, 0.135, [(-0.165, -0.045, 0.092, 0.092), (-0.055, 0.035, 0.115, 0.115), (0.075, 0.015, 0.1, 0.1), (0.175, -0.055, 0.08, 0.08), (0, -0.07, 0.2, 0.065)], -0.135, 0.42)
    z2 = nuage(0.27, 0.46, [(-0.115, -0.03, 0.07, 0.07), (0.0, 0.03, 0.092, 0.092), (0.105, -0.025, 0.075, 0.075), (0, -0.05, 0.15, 0.05)], -0.1, 0.27)
    fin = rangee_livres(k, -0.36, -0.135, z1, 5, 0.165, 0.112, decalage=3)
    doudou(k, (max(fin + 0.09, -0.065), -0.062, z1), "lapin", 0.58, 14, color="#cbb49a", noeud="#7f9aa6")
    cube(k, 0.215, -0.085, z2, 0.045, VIVES[2], 9, motif=lambda r: etoile(r * 1.2))
    cube(k, 0.265, -0.083, z2, 0.045, VIVES[5], -7)
    cube(k, 0.238, -0.084, z2 + 0.0452, 0.045, VIVES[0], 21, motif=lambda r: pastille(0, 0, r, 14))
    k.lathe([(0, 0), (0.017, 0), (0.0185, 0.003), (0.0165, 0.035), (0.0105, 0.045), (0, 0.045)], (0.33, -0.08, z2), bois, 16)                # petit personnage tourné
    boule(k, 0.0155, (0.33, -0.08, z2 + 0.055), "lib_accent", seg=14, n=8, color="#f0d9bf")
    k.lathe([(0.0162, 0), (0.0165, 0.004), (0.0125, 0.013), (0.004, 0.0185), (0, 0.021)], (0.33, -0.08, z2 + 0.057), "lib_accent", 14, color=VIVES[0])
    for x, long, c in ((0.17, 0.075, "#a9bfcc"), (0.22, 0.12, "#e3c489"), (0.27, 0.06, "#dcb3a5"), (0.32, 0.135, "#a9bfcc"), (0.37, 0.085, "#b3bfa5")):
        goutte(k, x, -0.009, 0.362, long, c)
    k.surface(z1)
    k.surface(z2)


# --------------------------------------------------------------------------- veilleuse lapin

@piece("lampe_lapin", "Veilleuse lapin", "lighting", "lamp_table", mount="surface", variants=[("blanc", "Blanc opale", "#ece2d2"), ("rose", "Rose poudré", "#efc9bb"), ("bleu", "Bleu ciel", "#c3d6e0"), ("sauge", "Vert sauge", "#c8d3b8")],
       styles=["scandinave", "japandi", "contemporain"], tags=["enfant", "bébé", "chambre d'enfant", "veilleuse", "lapin", "lampe", "chevet", "nuit", "douce"])
def lampe_lapin(k: Kit) -> None:
    m, z = "tint_washi", 0.018
    debut = len(k.parts)
    boule(k, 1, (0, 0.012, z + 0.066), m, 0.064, 0.068, 0.072, 28, 16)
    boule(k, 1, (0, -0.012, z + 0.158), m, 0.0535, 0.051, 0.047, 28, 16)
    boudin(k, [(-0.02, 0.0, z + 0.18), (-0.03, 0.008, z + 0.225), (-0.0365, 0.016, z + 0.285)], 0.0185, 0.0165, m, seg=16)
    boudin(k, [(0.02, 0.0, z + 0.18), (0.033, 0.006, z + 0.23), (0.051, -0.004, z + 0.262), (0.068, -0.022, z + 0.247)], 0.0185, 0.0165, m, seg=16)       # l'autre oreille retombe
    for s in (-1, 1):
        boule(k, 1, (s * 0.036, -0.046, z + 0.014), m, 0.02, 0.036, 0.0165, 18, 10)
        boule(k, 1, (s * 0.021, -0.05, z + 0.082), m, 0.0145, 0.02, 0.0175, 16, 10)
    boule(k, 1, (0, 0.08, z + 0.034), m, 0.021, 0.021, 0.021, 16, 10)
    fondre(k, debut, m, 0.0034, 7, 2900)
    for s in (-1, 1):
        boule(k, 0.0044, (s * 0.0215, -0.0572, z + 0.1645), "lib_accent", 1, 0.7, 1.1, 10, 6, ENCRE)
        boule(k, 0.0076, (s * 0.0335, -0.049, z + 0.149), "lib_accent", 1, 0.3, 0.72, 12, 6, "#eab7a6", rot=(0, 0, s * 34))
    boule(k, 0.0044, (0, -0.0625, z + 0.1535), "lib_accent", 1.3, 0.7, 0.85, 10, 6, "#d18f80")
    k.lathe([(0, 0), (0.074, 0), (0.0765, 0.002), (0.078, 0.006), (0.078, 0.0125), (0.0755, 0.0165), (0.071, 0.018), (0, 0.018)], (0, 0.002, 0), "lib_oak", 44)
    k.lathe([(0, 0), (0.0055, 0), (0.0055, 0.0016), (0.004, 0.0026), (0, 0.0028)], (0, -0.0755, 0.0095), "lib_brass", 14, rot=(90, 0, 0))
    k.light((0, -0.02, 0.17), "#ffdcb4", 1.5, 2.4)


# --------------------------------------------------------------------------- toise

def coeur(x: float, y: float, r: float, n: int = 16) -> Contour:
    """Petit cœur peint."""
    return [(x + r * 0.0625 * 16 * math.sin(t) ** 3, y + r * 0.0625 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in (math.tau * i / n for i in range(n))]


@piece("toise_murale", "Toise crayon", "leisure", "toy", mount="wall", mount_height=0.45, variants=[("moutarde", "Moutarde", "#dcb263"), ("sauge", "Vert sauge", "#a5b498"), ("bleu", "Bleu gris", "#8fa9ba"), ("rose", "Rose poudré", "#dcaea0")],
       styles=["scandinave", "retro", "classique"], tags=["enfant", "bébé", "chambre d'enfant", "toise", "taille", "mesure", "crayon", "mur", "décoration murale"])
def toise_murale(k: Kit) -> None:
    m, bois, peint, a, c = "tint_lacquer", "lib_pine", "lib_accent", 0.07, 0.034      # demi-largeur, demi-largeur du pan du milieu
    z0, z1, zp = 0.135, 1.125, 1.3

    def pan(xa: float, ya: float, xb: float, yb: float, bas: float, haut: float, feston: float, mat: str, color: str | None = None) -> None:
        """Un des trois pans du crayon ; le bord du haut fait un feston là où la mine a été taillée."""
        n = 8 if feston else 1
        ligne = [(xa + (xb - xa) * i / n, ya + (yb - ya) * i / n, haut + feston * math.sin(math.pi * i / n) ** 0.8) for i in range(n + 1)]
        k.sheet([[(x, y, bas + (z - bas) * t) for x, y, z in ligne] for t in (0, 0.02, 0.34, 0.67, 1)], mat, thick=0.0075, color=color)

    def corps(bas: float, haut: float, feston: float, mat: str, color: str | None = None, e: float = 0.0) -> None:
        for xa, ya, xb, yb in ((-a - e, -0.008, -c, -0.0215 - e), (-c, -0.0215 - e, c, -0.0215 - e), (c, -0.0215 - e, a + e, -0.008)):
            pan(xa, ya, xb, yb, bas, haut, feston, mat, color)
    corps(z0 - 0.012, z1, 0.026, m)
    corps(0.066, z0, 0, "lib_brass", e=0.0012)               # bague sertie, gomme
    for z in (0.078, 0.086, 0.115, 0.123):
        k.tube([(-a - 0.001, -0.0085, z), (-c, -0.0232, z), (c, -0.0232, z), (a + 0.001, -0.0085, z)], 0.0015, "lib_brass", seg=6)
    k.loft([[(q * x, 0.0 if y > 0 else y * p, z) for x, y in ((-a, 0.001), (-a, -0.008), (-c, -0.0205), (c, -0.0205), (a, -0.008), (a, 0.001))] for q, p, z in ((0.8, 0.55, 0), (0.93, 0.85, 0.005), (0.985, 0.97, 0.016), (0.99, 1, 0.07))], peint, color="#dba79a")
    for mat, zs, color in ((bois, (z1 - 0.02, z1 + 0.012, z1 + 0.05, z1 + 0.09, z1 + 0.125), None), (peint, (z1 + 0.122, z1 + 0.14, z1 + 0.158, zp - 0.012, zp), ENCRE)):
        rangs = []                                           # bois taillé, puis mine
        for z in zs:
            q = 1.0 if z < z1 + 0.011 else max(0.05, 1 - 0.95 * (z - z1 - 0.01) / (zp - z1 - 0.008))
            rangs.append([(0.989 * a * q * math.sin(t), -0.0205 * max(0.24, q) * math.cos(t) ** 0.9 if abs(t) < 1.5 else 0.0, z) for t in (math.radians(-90 + 15 * i) for i in range(13))])
        k.sheet(rangs, mat, color=color, soft=True)
    formes, face = [], []
    for i in range(98):                                      # un trait par centimètre, de 59 à 156 cm du sol
        z = 0.14 + 0.01 * i
        long = 0.031 if i % 10 == 1 else 0.02 if i % 10 == 6 else 0.0115
        formes.append((pave(-c + 0.001, z - 0.0007, -c + 0.001 + long, z + 0.0007), ENCRE))
    motifs = (lambda z: [(x + 0.0145, y + z) for x, y in etoile(0.0125, 0.5)], lambda z: coeur(0.0145, z + 0.001, 0.0115), lambda z: pastille(0.0145, z, 0.0095, 16),
              lambda z: [(x + 0.0145, y + z) for x, y in silhouette([(-0.007, 0, 0.0065, 0.0065), (0.001, 0.003, 0.0085, 0.0085), (0.009, -0.001, 0.006, 0.006)], 0.003, bas=-0.0055)])
    for i in range(10):                                      # un petit dessin tous les dix centimètres
        face.append((motifs[i % 4](0.15 + 0.1 * i), CREME))
    for z, x in ((0.306, -0.004), (0.437, 0.002), (0.523, -0.002)):                              # marques au crayon, une par anniversaire
        formes += [(pave(x + 0.002, z - 0.0009, x + 0.027, z + 0.0009), "#8c4a3a"), (coeur(x + 0.0315, z, 0.0042, 12), "#8c4a3a")]
    aplats(k, formes + face, (0, -0.0221, 0), (90, 0, 0))
    k.box((2 * a + 0.022, 0.011, 0.024), (0, -0.0285, 0.69), bois, r=0.0045)                          # curseur de bois
    boule(k, 0.012, (0, -0.0385, 0.702), bois, 1, 0.8, 1, 14, 8)


# --------------------------------------------------------------------------- lits (long côté contre le mur, tête à gauche : construits le long de Y puis tournés)

@piece("lit_cabane_sol_90", "Lit au sol maison", "bed", "bed", variants=PEINTS, styles=["scandinave", "contemporain"],
       tags=["chambre", "chambre d'enfant", "enfant", "bébé", "lit simple", "90", "lit au sol", "montessori", "cabane", "maison", "barrière"], budget=9000)
def lit_cabane_sol_90(k: Kit) -> None:
    w, l, m, bois, s = 0.9, 1.9, "tint_wood_painted", "lib_pine", 0.045
    X, Y, zr, pente, long = w / 2 + 0.008 + s / 2, l / 2 + 0.008 + s / 2, 1.5, 0.95, l + 0.016
    q = math.hypot(1, pente)

    def toit(x: float) -> float:
        return zr - pente * x

    def piquet(at: tuple, h: float, rot: tuple) -> None:
        """Lisse à bout rond, vissée devant sa traverse."""
        k.holes(panneau(0.068, h, (0, 0.0335, 0.0335, 0), 3), [], 0.018, at, m, r=0.003, seg=1, rot=rot)
    bords = [k.box((0.022, long, 0.075), (c * X, 0, 0.03), m, r=0.004, seg=1) for c in (-1, 1)]
    for y in (-Y, Y):                                        # pignons : poteaux coupés sous les chevrons, lisses entre eux
        for c in (-1, 1):
            poteau = [(X - s / 2, 0), (X + s / 2, 0), (X + s / 2, toit(X + s / 2) - s * q), (X - s / 2, toit(X - s / 2) - s * q)]
            chevron = [(0, zr - s * q), (X + 0.07, toit(X + 0.07) - s * q), (X + 0.07, toit(X + 0.07)), (0, zr)]
            for pts in (poteau, chevron):
                k.prism([(c * a, b) for a, b in pts][::c], s, (0, y + s / 2, 0), m, r=0.0035, rot=(90, 0, 0))
        for z, h in ((0.03, 0.075), (0.31, 0.05)):
            bords.append(k.box((2 * X - s, 0.022, h), (0, y, z), m, r=0.004, seg=1))
        for i in range(6):
            piquet((-0.35 + 0.14 * i, y + (0.029 if y > 0 else -0.011), 0.035), 0.46 if y > 0 else 0.38, (90, 0, 0))
    k.box((s, long, s), (0, 0, zr - 0.034 - s), m, r=0.0035, seg=1)
    for c in (-1, 1):
        k.box((s, long, s), (c * X, 0, 0.908), m, r=0.0035, seg=1)
    bords += [k.box((0.022, long, 0.06), (X, 0, z), m, r=0.004, seg=1) for z in (0.2, 0.36)]                 # côté mur : deux lisses
    ya, yb = 0.35, l / 2 + 0.008                                                                     # devant : barrière à la tête seulement
    bords += [k.box((0.022, yb - ya, 0.05), (-X, (ya + yb) / 2, 0.31), m, r=0.004, seg=1), k.box((s, s, 0.46), (-X, ya, 0), m, r=0.008, seg=3)]
    for i in range(4):
        piquet((-X - 0.029, ya + 0.09 + 0.1435 * i, 0.035), 0.38, (90, 0, 90))
    vis = [(pastille(-(ya + 0.09 + 0.1435 * i), z, 0.0045, 8), "#9b958a") for i in range(4) for z in (0.065, 0.335)]
    aplats(k, vis, (-X - 0.0294, 0, 0), (90, 0, -90))
    # pignon plein percé d'un cœur, toit de planches qui se recouvrent, cheminée
    zp = 1.04
    k.box((2 * X - s, 0.03, s), (0, Y, zp - s), m, r=0.0035, seg=1)
    demi = (zr - s * q - zp) / pente + 0.004
    k.holes([(-demi, zp - 0.002), (demi, zp - 0.002), (0, zp + demi * pente)], [coeur(0, zp + 0.155, 0.058, 20)], 0.012, (0, Y + 0.006, 0), m, r=0.0025, rot=(90, 0, 0))
    for x in (-0.3, -0.2, -0.1, 0.1, 0.2, 0.3):
        for y in (Y + 0.0062, Y - 0.0062):
            k.box((0.0024, 0.0008, (demi - abs(x)) * pente - 0.004), (x, y, zp), m, r=0, color="#8f897e")
    for c in (-1, 1):
        for i in range(4):
            coins = [(0.004 + 0.092 * i, 0.0004), (0.108 + 0.092 * i, 0.0125), (0.108 + 0.092 * i, 0.0235), (0.004 + 0.092 * i, 0.0114)]
            k.prism([(c * (d + e * pente) / q, zr + (e - d * pente) / q) for d, e in coins], 0.72, (0, Y + 0.06, 0), bois, r=0.0025, rot=(90, 0, 0))
    k.tube([(0, Y + 0.064, zr + 0.016), (0, Y - 0.664, zr + 0.016)], 0.0125, bois, seg=10)
    k.prism([(-0.27, toit(0.27) + 0.012), (-0.17, toit(0.17) + 0.012), (-0.17, 1.6), (-0.27, 1.6)], 0.1, (0, Y - 0.2, 0), m, r=0.003, rot=(90, 0, 0))
    k.box((0.126, 0.126, 0.02), (-0.22, Y - 0.25, 1.6), m, r=0.004)
    # la literie : couette de gaze froissée qui glisse au sol, un coin rabattu
    k.box((w, l, 0.014), (0, 0, 0.05), bois, r=0, grain=0)
    sol = k.box((3, 3, 0.05), (0, 0, -0.051), m, r=0)
    c = matelas(k, w, l, 0.066, l / 2, ep=0.13, durs=(*bords, sol))
    co = couette(k, c, "lib_weave", recul=0.64, retombe=0.12, pied=-0.03, ep=0.03, bosse=0.7, taille=0.11, coin=0.03, res=0.043, raide=4.5, color="#ecd2a6", pli=(131, 0.6), envers_color="#fbf5e8", dx=-0.14)
    froisser(k, co, (0.57, 0.63))
    k.parts.remove(sol)
    bpy.data.objects.remove(sol)
    oreiller(k, 0.03, c.tete - 0.02, c.haut, 0.6, 0.4, 27, cap=-6, budget=560)
    debut = len(k.parts)                                     # coussin nuage contre le mur, lapin réveillé
    matelassee(k, silhouette([(-0.095, -0.02, 0.07, 0.066), (0.0, 0.025, 0.09, 0.09), (0.095, -0.015, 0.075, 0.07), (0, -0.045, 0.14, 0.045)], 0.03), 0.05, "lib_weave", "#c5d1d6", n=3)
    k.group(debut, (0.3, 0.42, c.haut + 0.105), (68, 0, -72))
    doudou(k, (0.02, 0.4, c.haut - 0.004), "lapin", 1.0, -62, color="#cdb79d", noeud="#c07f68", budget=900)
    for y, long_fil, couleur in ((-0.2, 0.2, "#dcb263"), (-0.44, 0.31, "#f4ecdc"), (-0.68, 0.24, "#d3a596")):          # étoiles de feutrine sous la faîtière
        k.strands([[(0, y, zr - 0.08), (0, y, zr - 0.08 - long_fil)]], 0.0011, "lib_accent", seg=3, color="#d9cfbe")
        k.holes(etoile(0.044, 0.52), [], 0.009, (-0.0045, y, zr - 0.118 - long_fil), "lib_fiber", r=0.0025, seg=1, rot=(90, 0, 90), color=couleur)
    k.group(0, rot=(0, 0, 90))


@piece("lit_mezzanine_90", "Lit mezzanine et bureau", "bed", "bed", variants=PEINTS, styles=["scandinave", "contemporain"],
       tags=["chambre", "chambre d'enfant", "chambre d'ado", "enfant", "ado", "lit simple", "90", "mezzanine", "lit haut", "bureau", "échelle", "étagère", "gain de place"], budget=10000)
def lit_mezzanine_90(k: Kit) -> None:
    w, l, m, bois, s, h, zl = 0.9, 1.9, "tint_wood_painted", "lib_pine", 0.07, 1.86, 1.36
    X, Y = w / 2 + 0.01 + s / 2, l / 2 + 0.01 + s / 2
    for x in (-X, X):
        for y in (-Y, Y):
            k.box((s, s, h), (x, y, 0), m, r=0.006, seg=1, grain=2)
    bords = [k.box((0.026, 2 * Y - s, 0.14), (c * (X + s / 2 - 0.014), 0, zl), m, r=0.004, seg=1) for c in (-1, 1)]
    bords += [k.box((2 * X - s, 0.026, 0.14), (0, c * (Y + s / 2 - 0.014), zl), m, r=0.004, seg=1) for c in (-1, 1)]
    for i in range(11):
        k.box((2 * X + s - 0.056, 0.08, 0.018), (0, 0.173 * (i - 5), zl + 0.029), bois, r=0, grain=0)
    ye = -0.505                                              # le garde-corps s'arrête où commence l'échelle
    for z in (1.6, 1.735):
        bords.append(k.box((0.022, 2 * Y - s, 0.085), (X + 0.012, 0, z), m, r=0.004, seg=1))
        bords.append(k.box((0.022, Y - s / 2 - ye, 0.085), (-X - 0.012, (Y - s / 2 + ye) / 2, z), m, r=0.004, seg=1))
        bords += [k.box((2 * X - s, 0.022, 0.085), (0, c * (Y + 0.012), z), m, r=0.004, seg=1) for c in (-1, 1)]
    k.box((0.024, 0.058, 0.33), (-X + 0.0115, ye + 0.029, zl + 0.139), m, r=0.004, seg=1, grain=2)
    z = zl + 0.048
    c = Couchage(w, l, l / 2, z + 0.13, (k.cushion(w, l, 0.13, (0, 0, z), "lib_cotton", r=0.045, crown=0.004, res=0.9), *bords))
    froisser(k, couette(k, c, "lib_cotton", recul=0.5, retombe=-0.01, pied=-0.04, ep=0.036, bosse=0.6, taille=0.12, coin=0.05, res=0.073, color="#b9c6cb", revers=0.24, envers_color="#fdfaf3"),
             (0.44, 0.83), 0.016, 0.22)
    oreiller(k, 0, c.tete + 0.005, c.haut, 0.62, 0.44, 48, cap=3, budget=440)
    k.group(0, rot=(0, 0, 90))
    # échelle inclinée à marches plates : elle s'appuie sur le haut du longeron
    xe, demi, pente = 0.73, 0.2, 0.12

    def axe(z: float) -> float:
        return -X - s / 2 - 0.0365 - pente * (zl + 0.14 - z)
    for c in (-1, 1):
        longeron(k, (axe(0), 0.0), (axe(1.84), 1.84), 0.07, 0.026, xe + c * demi, m)
    for i in range(5):
        k.box((2 * demi - 0.0265, 0.088, 0.022), (xe, axe(0.24 + 0.25 * i) - 0.003, 0.229 + 0.25 * i), bois, r=0.005, seg=1)
    # bibliothèque derrière l'échelle
    xb, wb, yb, db = 0.72, 0.47, 0.375, 0.3
    caisse(k, wb, db, 1.28, (xb, yb, 0), m, dos=m)
    niveaux = (0.019, 0.36, 0.68, 0.99)
    for z in niveaux[1:]:
        k.box((wb - 0.0365, db - 0.02, 0.018), (xb, yb - 0.004, z - 0.018), m, r=0.002, seg=1)
    for c, couleur in ((-1, "#d9c7a6"), (1, "#a9b8ae")):      # deux bacs de toile
        k.boxed(0.2, 0.25, 0.22, (xb + c * 0.106, yb - 0.008, niveaux[0]), "lib_cotton", soft=0.12, res=0.11, bow=0.02, piping=0.003, both=False, color=couleur)
        k.strands([[(xb + c * 0.106 + 0.028 * math.cos(a), yb - 0.137 - 0.009 * abs(math.sin(a)), niveaux[0] + 0.15 + 0.02 * math.sin(a)) for a in (math.pi * j / 6 for j in range(7))]], 0.0035, "lib_cotton", seg=5, color="#8c6a48")
    rangee_livres(k, xb - wb / 2 + 0.022, yb - 0.11, niveaux[1], 7, 0.24, 0.17, decalage=2)
    fin = rangee_livres(k, xb + wb / 2 - 0.022, yb - 0.11, niveaux[2], 4, 0.21, 0.16, sens=-1, decalage=5)
    cube(k, min(fin - 0.06, xb - 0.12), yb - 0.05, niveaux[2], 0.07, VIVES[1], 14, motif=lambda r: etoile(r * 1.2))
    doudou(k, (xb - 0.06, yb - 0.02, niveaux[3]), "ours", 0.92, 12, "lib_cotton", "#c79f74", budget=520)
    # bureau : plateau de pin, caisson à trois tiroirs, panneau perforé
    xg, xd, zb, yp = -Y + s / 2 + 0.002, xb - wb / 2 - 0.001, 0.74, X + s / 2
    k.box((xd - xg, 0.56, 0.022), ((xg + xd) / 2, yp - 0.28, zb - 0.022), bois, r=0.004, seg=1, grain=0)
    k.box((xd - xg - 0.36, 0.018, 0.09), ((xg + 0.36 + xd) / 2, yp - 0.07, zb - 0.1125), m, r=0.002, seg=1)
    xc = xg + 0.182
    k.box((0.36, 0.47, zb - 0.0225), (xc, yp - 0.255, 0), m, r=0.0025, seg=1)
    k.box((0.354, 0.004, zb - 0.045), (xc, yp - 0.491, 0.016), m, r=0, color="#8d8980")
    for i in range(3):
        z = 0.022 + i * 0.2315
        k.box((0.354, 0.018, 0.2285), (xc, yp - 0.503, z), m, r=0.0025, seg=1, grain=0)
        k.lathe([(0.006, 0), (0.006, 0.01), (0.0155, 0.017), (0.0155, 0.022), (0, 0.027)], (xc, yp - 0.512, z + 0.15), bois, 12, rot=(90, 0, 0))
    xp, wp, hp, z0 = (xg + xd) / 2, xd - xg - 0.02, 0.46, zb + 0.06
    k.box((wp, 0.012, hp), (xp, yp - 0.012, z0), m, r=0.002, seg=1, grain=0)
    trous = [(pastille(xp - wp / 2 + 0.066 + 0.1 * i, z0 + 0.055 + 0.117 * j, 0.007, 6), "#6f6a62") for i in range(14) for j in range(4)]
    aplats(k, trous, (0, yp - 0.0183, 0), (90, 0, 0))
    k.box((0.36, 0.1, 0.016), (xp - 0.18, yp - 0.068, z0 + 0.22), bois, r=0.004, seg=1)                      # tablette et chevilles
    for x, z in ((xp - 0.32, z0 + 0.211), (xp - 0.04, z0 + 0.211), (xp + 0.27, z0 + 0.415), (xp + 0.42, z0 + 0.415)):
        k.tube([(x, yp - 0.017, z), (x, yp - 0.092, z)], 0.0075, bois, seg=8)
    rangee_livres(k, xp - 0.345, yp - 0.112, z0 + 0.236, 3, 0.15, 0.09, decalage=1)
    k.lathe([(0, 0), (0.028, 0), (0.033, 0.05), (0.0305, 0.05), (0.028, 0.042), (0, 0.042)], (xp - 0.07, yp - 0.066, z0 + 0.236), "lib_accent", 16, color="#c98a72")
    for i in range(7):                                       # petite plante grasse
        a, q = 2.4 * i, 0.35 + 0.095 * i
        k.taper([(xp - 0.07, yp - 0.066, z0 + 0.275), (xp - 0.07 + 0.022 * q * math.cos(a), yp - 0.066 + 0.022 * q * math.sin(a), z0 + 0.3), (xp - 0.07 + 0.045 * q * math.cos(a), yp - 0.066 + 0.045 * q * math.sin(a), z0 + 0.325 - 0.016 * q)], 0.0085, 0.0015, "lib_accent", step=0.05, seg=5, color="#7f9a72")
    debut = len(k.parts)                                     # dessin pendu à deux chevilles
    papier(k, 0, 0, 0, corne=0)
    dessin(k, 0, 0, 0.0018)
    k.group(debut, (xp + 0.345, yp - 0.03, z0 + 0.3), (90, 0, 0))
    debut = len(k.parts)                                     # sur le plateau : dessin en cours, crayons, livres, lampe
    papier(k, 0, 0, 0, color="#f4ecd9")
    arc_en_ciel(k, 0, -0.004, 0.0018)
    k.group(debut, (-0.12, yp - 0.33, zb), (0, 0, 7))
    crayons(k, (0.17, yp - 0.2, zb))
    for x, y, cap, i in ((0.09, 0.32, 78, 0), (0.125, 0.36, 55, 3), (-0.31, 0.38, 101, 2)):
        crayon(k, x, yp - y, zb, cap, VIVES[i])
    pile_livres(k, 0.36, yp - 0.2, zb, 2, 0.2, 0.145, cap=-12, decalage=1)
    xl, yl, vert = -0.72, yp - 0.2, "#8fa58d"
    k.lathe([(0, 0), (0.066, 0), (0.068, 0.004), (0.066, 0.013), (0.055, 0.017), (0, 0.018)], (xl, yl, zb), "lib_accent", 18, color=vert)
    k.tube([(xl, yl, zb + 0.015), (xl - 0.02, yl + 0.01, zb + 0.2), (xl + 0.09, yl - 0.01, zb + 0.36)], 0.0055, "lib_accent", seg=7, smooth=0.05, color=vert)
    debut = len(k.parts)
    k.lathe([(0, 0.084), (0.026, 0.075), (0.043, 0.049), (0.0605, 0), (0.0625, 0), (0.0605, 0.012), (0.0455, 0.05), (0.0285, 0.078), (0.014, 0.0865), (0, 0.087)], (0, 0, 0), "lib_accent", 16, color=vert)
    boule(k, 0.024, (0, 0, 0.034), "lib_bulb", seg=10, n=6)
    k.group(debut, (xl + 0.125, yl - 0.02, zb + 0.292), (0, -28, 0))
    k.light((xl + 0.12, yl - 0.03, zb + 0.27), "#ffd8a8", 1.6, 2.4)
    k.surface(zb)
