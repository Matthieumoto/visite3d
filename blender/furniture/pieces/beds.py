"""Lits habillés : cadres en chêne, noyer, velours, métal ou cannage, et de vraies literies toutes différentes.

Le linge s'appuie sur un `Couchage` (le matelas) : couettes et plaids sont des tissus simulés, regonflés ensuite ; les bords
repliés, draps et édredons sont des nappes pliées autour du matelas par `travers` (dessus plat, arrondi, puis retombée).
Banquette, cabane et lits superposés ont leur long côté contre le mur (+Y) ; les autres, leur tête.
"""
import math
from typing import NamedTuple

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

from kit import _finish_soft, _grid_mesh, _run_cloth, piece
from pieces.chambre import facade, linge_plie, pile_livres, rangee_livres, ton
from pieces.enfant import boule, ours

FABRICS = [("lin", "Lin naturel", "#dccfb8"), ("sauge", "Vert sauge", "#a3ad93"), ("bleu", "Bleu gris", "#8c9bab"), ("terracotta", "Terracotta", "#c08463")]
VELOURS = [("sapin", "Vert sapin", "#46604f"), ("rose", "Rose poudré", "#c59a8c"), ("ocre", "Ocre", "#b98a4a"), ("nuit", "Bleu nuit", "#3f4e64")]
BOUTIS = [("rose", "Rose poudré", "#d4ada0"), ("ecru", "Écru", "#e8dfcd"), ("sauge", "Vert sauge", "#abb59d"), ("bleu", "Bleu gris", "#97a8b6")]
RAYURES = [("bleu", "Rayé bleu", "#b4c4d0"), ("gris", "Rayé gris", "#d2cfc7"), ("terracotta", "Rayé terracotta", "#dcb09a"), ("olive", "Rayé olive", "#b5b795")]
LAINES = [("moutarde", "Moutarde", "#c79c4c"), ("gris", "Gris chiné", "#a9a59d"), ("bleu", "Bleu gris", "#7f91a1"), ("terracotta", "Terracotta", "#b87559")]


# --------------------------------------------------------------------------- literie

class Couchage(NamedTuple):
    """Matelas posé : largeur, longueur, y du bord côté tête, z du dessus, pièces sur lesquelles le linge retombe."""
    w: float
    l: float
    tete: float
    haut: float
    durs: tuple


def doux(t):
    """Passage progressif de 0 à 1."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def travers(c, s, e, r=0.055):
    """Point (x, z) à la distance s du milieu du lit, mesurée le long du linge, et à e au-dessus du matelas."""
    plat, d = c.w / 2 - r, abs(s)
    if d <= plat:
        x, z = d, c.haut + e
    elif d <= plat + r * math.pi / 2:
        a = (d - plat) / r
        x, z = plat + (r + e) * math.sin(a), c.haut - r + (r + e) * math.cos(a)
    else:
        x, z = c.w / 2 + e, c.haut - r - (d - plat - r * math.pi / 2)
    return math.copysign(x, s), z


def stations(c, chute, n=14, r=0.055):
    """Abscisses le long du linge, d'un ourlet à l'autre : régulières sur le dessus, serrées dans l'arrondi."""
    plat, arc = c.w / 2 - r, r * math.pi / 2
    cote = [plat + arc * t for t in (0.33, 0.67, 1)] + [plat + arc + chute * t for t in ((0.5, 1) if chute > 0.12 else (1,))]
    return [-s for s in cote[::-1]] + [plat * (2 * i / n - 1) for i in range(n + 1)] + cote


def matelas(k, w, l, z, tete, ep=0.2, durs=(), color=None):
    """Matelas à bords ronds ; durs = pièces du cadre que le linge peut toucher."""
    m = k.cushion(w, l, ep, (0, tete - l / 2, z), "lib_cotton", r=0.05, crown=0.006, res=0.3, color=color)
    return Couchage(w, l, tete, z + ep, (m, *durs))


def _peau(points, cases, sommet, uv_de):
    """Maillage des cases (i, j) d'une grille : sommet(i, j) rend la position, uv_de(i, j) les coordonnées du tissu à plat."""
    bm, tenus = bmesh.new(), {}
    uv = bm.loops.layers.uv.new("UVMap")
    for coins in cases:
        for q in coins:
            if q not in tenus:
                tenus[q] = bm.verts.new(sommet(*q))
        f = bm.faces.new([tenus[q] for q in coins])
        for lo, q in zip(f.loops, coins):
            lo[uv].uv = uv_de(*q)
    me = bpy.data.meshes.new("couette")
    bm.to_mesh(me)
    bm.free()
    return me


def couette(k, c, mat, recul=0.42, retombe=0.3, pied=0.24, ep=0.045, bosse=0.4, taille=0.17, coin=0.13, res=0.05, raide=6.0, color=None, revers=0.0, pli=None, envers="lib_cotton",
            envers_color=None, sur=(), dx=0.0, tenue=False):
    """Couette lâchée sur le lit puis regonflée, ourlet rond. recul = distance de la tête au bord (ou au pli), retombe et pied = ce qui dépasse.
    revers = largeur du haut rabattu, qui montre l'envers ; pli = (angle, distance) : seulement un coin rabattu le long d'une droite.
    dx = décalage vers un côté ; tenue = coincée contre le mur (+X), pour une couette qui tombe surtout devant. Rend la couette."""
    y1, y0 = c.tete - recul + revers, c.tete - c.l - pied
    w, d = c.w + 2 * retombe, y1 - y0
    pli = (90, d / 2 - revers) if revers else pli
    nx, ny = round(w / res), round(d / res)
    cs, sn = (math.cos(math.radians(pli[0])), math.sin(math.radians(pli[0]))) if pli else (0, 0)
    dela = {}                                                # distance au pli des points rabattus

    def a_plat(i, j):
        u, v = 2 * i / nx - 1, 2 * j / ny - 1
        p = coin * (u * v) ** 4
        return u * w / 2 - math.copysign(p, u), v * d / 2 - math.copysign(p, v)

    def depart(i, j):
        (x, y), z = a_plat(i, j), k.rng.uniform(-0.02, 0.02)
        t = x * cs + y * sn - pli[1] if pli else 0
        if t > 0:
            dela[j * (nx + 1) + i] = t
            x, y, z = x - 2 * t * cs, y - 2 * t * sn, z * 0.3 + 0.07 * min(1, t / 0.05)
        return Vector((x + dx, y + (y0 + y1) / 2, c.haut + (0.02 + z / 2 if tenue else 0.1 + z)))

    cases = [((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)) for j in range(ny) for i in range(nx)]
    bm = bmesh.new()
    V = [bm.verts.new(depart(i, j)) for j in range(ny + 1) for i in range(nx + 1)]
    for coins in cases:
        bm.faces.new([V[j * (nx + 1) + i] for i, j in coins])
    toile = bpy.data.meshes.new("toile")
    bm.to_mesh(toile)
    bm.free()
    o = bpy.data.objects.new("toile", toile)
    bpy.context.scene.collection.objects.link(o)
    if tenue:
        o.vertex_groups.new(name="tenu").add([v.index for v in toile.vertices if v.co.x > c.w / 2 - 0.12 and v.index not in dela], 1.0, "REPLACE")
    me = _run_cloth(o, 60, [*c.durs, *sur], mass=0.35, tension_stiffness=raide, compression_stiffness=raide, shear_stiffness=raide * 0.6, bending_stiffness=0.35,
                    air_damping=2.0, self_collision=True, **({"vertex_group_mass": "tenu"} if tenue else {}))
    me = _finish_soft(me, 10 ** 6, 0, 2)
    P, N, graine = [v.co.copy() for v in me.vertices], [v.normal.copy() for v in me.vertices], Vector([k.rng.uniform(-50, 50) for _ in range(3)])
    bpy.data.meshes.remove(me)
    for n, t in dela.items():                                # le pan rabattu repose sur la couette gonflée, son ourlet s'y enfonce un peu
        i, j = n % (nx + 1), n // (nx + 1)
        ourlet = min(1.0, min(i, nx - i, j, ny - j) * res / 0.075)
        P[n] -= N[n] * ep * doux(t / 0.1) * (1 + ourlet)

    def dessus(i, j):
        n = j * (nx + 1) + i
        bord = min(1.0, min(i * res, (nx - i) * res, j * res, (ny - j) * res) / 0.075)
        e = ep * (0.3 + 0.7 * math.sqrt(1 - (1 - bord) ** 2)) * (1 + bosse * noise.noise(P[n] / taille + graine))
        return P[n] + N[n] * e

    def dessous(i, j):
        return dessus(i, j) if i in (0, nx) or j in (0, ny) else P[j * (nx + 1) + i]
    haut = k.add_mesh(_peau(P, cases, dessus, a_plat), mat, color=color, name="couette")
    verso = [q[::-1] for q in cases if min(q[0][0], nx - 1 - q[0][0], q[0][1], ny - 1 - q[0][1]) < 2 or any(j * (nx + 1) + i in dela for i, j in q)]
    k.add_mesh(_peau(P, verso, dessous, a_plat), envers if pli else mat, color=envers_color if pli else color, name="envers")
    return haut


def rabat(k, c, y, mat="lib_cotton", prof=0.3, ep=0.036, chute=0.26, sous=0.04, color=None, ondule=0.008):
    """Bord replié d'une couette ou d'un drap : pli rond en y (côté pieds), ourlet vers la tête, retombée des deux côtés. sous = épaisseur du linge dessous."""
    coupe = [(prof, 0.3), (prof * 0.66, 0.02), (ep * 0.6, 0.0), (ep * 0.16, 0.16), (0, 0.5), (ep * 0.16, 0.86), (ep * 0.6, 1.03), (prof * 0.36, 1.1), (prof * 0.7, 1.0), (prof - 0.012, 0.92), (prof + 0.001, 0.62)]
    ph = [k.rng.uniform(0, 6) for _ in range(4)]
    tours = []
    for s in stations(c, chute, 16):
        dy = ondule * (math.sin(4.1 * s + ph[0]) + 0.6 * math.sin(9.7 * s + ph[1]))
        tour = []
        for d, h in coupe:
            t = d / prof
            bosse = 0.007 * math.sin(7 * s + 9 * d + ph[2]) * h
            x, z = travers(c, s, sous + ep * h + bosse)
            tour.append((x, y + d + dy * (1 - t) + 0.5 * ondule * math.sin(5 * s + ph[3]) * t, z))
        tours.append(tour)
    return k.loft(tours, mat, color=color, soft=True)


def bordee(k, c, y1, mat, ep=0.016, base=0.02, color=None):
    """Couverture bordée : elle épouse le matelas et rentre dans le cadre ; y1 = bord côté tête, à cacher sous un rabat."""
    y0, z0 = c.tete - c.l - ep, c.haut - 0.2 + base
    o = k.cushion(c.w + 2 * ep, y1 - y0, c.haut + ep - z0, (0, (y0 + y1) / 2, z0), mat, r=0.058, crown=0.014, res=0.12, color=color)
    return k.rumple(o, 0.006, 0.17)


def edredon(k, c, y0, y1, mat, chute=0.1, ep=0.075, canaux=8, sous=0.02, color=None):
    """Édredon de plume : boudins en long séparés par des piqûres, bords ronds qui meurent sur le linge."""
    demi = c.w / 2 - 0.055 + 0.055 * math.pi / 2 + chute
    nx, ny, ph = canaux * 5, 18, k.rng.uniform(0, 6)
    rangs = []
    for j in range(ny + 1):
        v = j / ny
        bv = min(1.0, (min(v, 1 - v) * (y1 - y0) / 0.09)) ** 0.5
        rang = []
        for i in range(nx + 1):
            u = i / nx
            s = demi * (2 * u - 1)
            bu = min(1.0, (min(u, 1 - u) * 2 * demi / 0.06)) ** 0.5
            piqure = abs(math.sin(math.pi * canaux * u)) ** 0.55
            pli = 0.88 + 0.12 * math.sin(26 * v * (y1 - y0) + 1.7 * math.floor(canaux * u) + ph)
            x, z = travers(c, s, sous + ep * bu * bv * (0.3 + 0.7 * piqure * pli))
            rang.append((x, y0 + (y1 - y0) * v + 0.012 * math.sin(5 * s + ph) * (1 - 2 * v), z))
        rangs.append(rang)
    return k.sheet(rangs, mat, color=color, soft=True)


def oreiller(k, x, dos, z, w, h, angle, mat="lib_cotton", puff=0.17, color=None, cap=0.0, budget=700, res=0.036, enfonce=0.012):
    """Oreiller incliné de `angle` degrés : son dos touche le plan y = dos, son bas s'enfonce un peu à la hauteur z."""
    o = k.pillow(w, h, (0, 0, 0), mat, puff=puff, rot=(angle, 0, cap), color=color, res=res, budget=budget)
    co = [o.matrix_world @ v.co for v in o.data.vertices]
    bas = sorted(p.z for p in co)[len(co) // 25]
    o.matrix_world = Matrix.Translation((x, dos - max(p.y for p in co), z - enfonce - bas)) @ o.matrix_world
    return o


def franges(k, o, d, mat, color=None, n=34, long=0.055, r=0.0022):
    """Franges aux deux petits bords d'un tissu lâché par k.drape (d = longueur de la toile à plat), dans le prolongement du tissu."""
    uv, me, brins = o.data.uv_layers[0].data, o.data, []
    pts = [(uv[lo.index].uv.x, uv[lo.index].uv.y, me.vertices[lo.vertex_index].co) for lo in me.loops]
    for cote in (-1, 1):
        bord = sorted(((u, p) for u, v, p in pts if cote * v > d / 2 - 0.006), key=lambda e: e[0])
        dedans = [(u, p) for u, v, p in pts if d / 2 - 0.13 < cote * v < d / 2 - 0.04]
        if len(bord) < 4 or not dedans:
            continue
        u0, u1 = bord[0][0], bord[-1][0]
        for i in range(n):
            u = u0 + (u1 - u0) * (i + 0.5) / n
            j = next((j for j in range(1, len(bord)) if bord[j][0] >= u), len(bord) - 1)
            (ua, a), (ub, b) = bord[j - 1], bord[j]
            p = a.lerp(b, (u - ua) / max(1e-6, ub - ua))
            q = min(dedans, key=lambda e: abs(e[0] - u))[1]
            sens = (p - q).normalized()
            lat = Vector((-sens.y, sens.x, 0)) * k.rng.uniform(-0.1, 0.1)
            brins.append([p - sens * 0.004, p + (sens + lat) * long * 0.5, p + (sens + lat * 1.6 + Vector((0, 0, -0.05))) * long * k.rng.uniform(0.9, 1.08)])
    return k.strands(brins, (r, r * 0.55), mat, seg=3, color=color)


def plaid(k, c, sur, w, d, x, y, rot, mat="lib_wool", color=None, frange=34, budget=2000, res=0.05, thick=0.011, haut=0.2):
    """Plaid jeté sur la couette (sur = pièces du dessous), à franges si frange > 0."""
    o = k.drape(w, d, (x, y, c.haut + haut), mat, [*sur, *c.durs], res=res, frames=58, thick=thick, stiffness=5, rot=rot, budget=budget, color=color)
    if frange:
        franges(k, o, d, mat, color, frange)
    return o


def jete(k, c, sur, w, d, x, y, rot, mat="lib_wool", color=None, frange=24, budget=1300, res=0.05, thick=0.011, haut=0.03):
    """Plaid qui tombe d'un seul côté : comme `plaid`, mais son petit bord du fond (+Y avant rotation) est retenu, sinon il glisserait à terre."""
    me = _grid_mesh(w, d, res, 0.012, k.rng.randint(0, 9999))
    fond = [v.index for v in me.vertices if v.co.y > d / 2 - 1.5 * res]
    o = bpy.data.objects.new("jete", me)
    o.vertex_groups.new(name="tenu").add(fond, 1.0, "REPLACE")
    o.matrix_world = Matrix.Translation((x, y, c.haut + haut)) @ Matrix.Rotation(math.radians(rot), 4, "Z")
    bpy.context.scene.collection.objects.link(o)
    pose = o.matrix_world.copy()
    out = _run_cloth(o, 58, [*sur, *c.durs], mass=0.35, tension_stiffness=5, compression_stiffness=5, shear_stiffness=3, bending_stiffness=0.35, air_damping=2.0,
                     self_collision=True, vertex_group_mass="tenu")
    out.transform(pose)
    o = k.add_mesh(_finish_soft(out, budget, thick, 2), mat, color=color, name="jete")
    if frange:
        franges(k, o, d, mat, color, frange)
    return o


# --------------------------------------------------------------------------- cadres

def cadre(k, w, l, z, h, mat, ep=0.028, r=0.006, fond="lib_pine", tete=True):
    """Longerons, traverse de pied et de tête autour d'un matelas w × l centré ; z = bas des planches. Rend les pièces."""
    X, Y = w / 2 + 0.012 + ep / 2, l / 2 + 0.012 + ep / 2
    pieces = [k.box((ep, 2 * Y - ep, h), (s * X, 0, z), mat, r=r) for s in (-1, 1)]
    pieces += [k.box((2 * X + ep, ep, h), (0, s * Y, z), mat, r=r) for s in ((-1, 1) if tete else (-1,))]
    k.box((w + 0.02, l + 0.02, 0.014), (0, 0, z + h * 0.32), fond, r=0, grain=0)
    return pieces


def arche(w, h, rh, rb=0.01, n=8):
    """Contour (x, z) d'un panneau posé en z = 0 : coins du haut de rayon rh, coins du bas de rayon rb."""
    pts = []
    for cx, cz, r, a0 in ((w / 2 - rb, rb, rb, -90), (w / 2 - rh, h - rh, rh, 0), (-w / 2 + rh, h - rh, rh, 90), (-w / 2 + rb, rb, rb, 180)):
        pts += [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), cz + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    return pts


def tete_cannelee(k, w, h, z0, dos, ep, n, mat, r=0.05):
    """Tête de lit capitonnée à n canaux verticaux, d'une seule peau, sommet arrondi. dos = plan arrière."""
    pas = w / n

    def tour(z, e):
        avant = []
        for i in range(n):
            for t in (0.03, 0.2, 0.5, 0.8, 0.97):
                x = -w / 2 + pas * (i + t)
                bombe = ep * (0.56 + 0.44 * math.sin(math.pi * t) ** 0.6)
                avant.append((max(-w / 2 + e, min(w / 2 - e, x)), dos - max(0.02, bombe - e), z))
        return [*avant, (w / 2 - e, dos, z), (-w / 2 + e, dos, z)]
    haut = z0 + h - r
    k.loft([tour(z0, 0.004), tour(z0 + 0.01, 0), tour(z0 + h * 0.5, 0), tour(haut, 0)] + [tour(haut + r * math.sin(a), r * (1 - math.cos(a))) for a in (0.4, 0.8, 1.15, 1.45)], mat, soft=False)


@piece("lit_double_tete_lin", "Lit 140 tête rembourrée", "bed", "bed", variants=FABRICS, styles=["scandinave", "classique"], tags=["chambre", "lit double", "couette"], budget=12000)
def lit_double_tete_lin(k):
    w, l = 1.4, 1.9
    k.box((1.5, 1.96, 0.17), (0, 0, 0.12), "tint_linen", r=0.025, seg=3)
    for sx in (-1, 1):
        for y in (-0.85, 0.85):
            k.cyl(0.018, 0.024, 0.12, (sx * (w / 2 - 0.08), y, 0), "lib_oak")
    k.cushion(1.54, 0.11, 0.98, (0, 1.02, 0.12), "tint_linen", r=0.045, crown=0, res=0.4)
    for i in range(4):
        k.cushion(1.46 / 4, 0.07, 0.56, (-1.46 * 3 / 8 + i * 1.46 / 4, 0.95, 0.5), "tint_linen", r=0.032, crown=0.006, res=0.16)
    c = matelas(k, w, l, 0.27, 0.945)
    co = couette(k, c, "tint_linen", recul=0.56, retombe=0.26, pied=0.22, revers=0.3)
    for s in (-1, 1):
        oreiller(k, s * 0.35, c.tete - 0.02, c.haut, 0.63, 0.48, 56, cap=k.rng.uniform(-3, 3), budget=600)
        oreiller(k, s * 0.335, c.tete - 0.19, c.haut, 0.6, 0.42, 45, "tint_linen", puff=0.15, cap=-5 * s, budget=600)
    plaid(k, c, [co], 0.72, 1.86, 0, -0.62, 93, color=ton("lib_wool", "#d9ccb4"), frange=30, budget=1800)


@piece("lit_140_lattes", "Lit 140 tête à lattes", "bed", "bed", variants=[FABRICS[1], FABRICS[0], FABRICS[2], FABRICS[3]], styles=["scandinave"],
       tags=["chambre", "lit double", "140", "chêne", "couette", "plaid"], budget=12000)
def lit_140_lattes(k):
    w, l, bois = 1.4, 1.9, "lib_oak"
    bords = cadre(k, w, l, 0.2, 0.13, bois)
    yt = l / 2 + 0.05
    for s in (-1, 1):                                        # pieds avant tournés ; montants de tête d'une pièce, qui partent en arrière
        k.tube([(s * 0.715, -l / 2 + 0.03, 0), (s * 0.705, -l / 2 + 0.045, 0.2)], [0.0145, 0.023], bois, seg=16)
        k.sweep([(s * 0.71, yt, 0), (s * 0.71, yt, 0.42), (s * 0.71, yt + 0.022, 0.7), (s * 0.71, yt + 0.075, 1.03)], (0.045, 0.034), bois, up=(0, 1, 0), smooth=0.08, corner=0.013)
    for i in range(5):
        z = 0.5 + i * 0.099
        t = (z + 0.037 - 0.42) / 0.61
        k.box((1.4, 0.017, 0.074), (0, yt - 0.0205 + 0.075 * t ** 1.7, z), bois, r=0.005, rot=(-(4 + 9 * t), 0, 0))
    c = matelas(k, w, l, 0.255, l / 2, durs=bords)
    co = couette(k, c, "tint_linen", recul=0.54, revers=0.32)
    for s in (-1, 1):
        oreiller(k, s * 0.35, c.tete + 0.035, c.haut, 0.63, 0.5, 58, cap=k.rng.uniform(-3, 3))
        oreiller(k, s * 0.34, c.tete - 0.13, c.haut, 0.6, 0.44, 47, "tint_linen", puff=0.15, cap=-4 * s)
    plaid(k, c, [co], 0.86, 1.3, 0.3, -0.58, 62, color=ton("lib_wool", "#b98a4e"))


@piece("lit_140_cannage", "Lit 140 tête cannée", "bed", "bed", variants=BOUTIS, styles=["scandinave", "classique"],
       tags=["chambre", "lit double", "140", "cannage", "rotin", "boutis", "matelassé"], budget=12000)
def lit_140_cannage(k):
    w, l, bois = 1.4, 1.9, "lib_oak"
    bords = cadre(k, w, l, 0.17, 0.12, bois, ep=0.032, r=0.013)
    y, z0, h = l / 2 + 0.066, 0.42, 0.68
    tour = arche(1.47, h, 0.2, 0.05)
    k.tube([(x, y, z0 + z) for x, z in tour], 0.0195, bois, closed=True, seg=12)
    k.prism(tour, 0.006, (0, y + 0.003, z0), "lib_cane", r=0, rot=(90, 0, 0))
    for x in (-0.245, 0.245):
        k.tube([(x, y, z0), (x, y, z0 + h)], 0.0125, bois, seg=10)
    for s in (-1, 1):
        k.tube([(s * 0.63, y, 0), (s * 0.63, y, z0 + 0.01)], [0.015, 0.019], bois, seg=14)
        k.tube([(s * 0.69, -l / 2 + 0.05, 0), (s * 0.65, -l / 2 + 0.09, 0.18)], [0.0125, 0.024], bois, seg=16)
    c = matelas(k, w, l, 0.225, l / 2, durs=bords)
    couette(k, c, "tint_quilt", recul=0.5, retombe=0.34, pied=0.3, ep=0.016, bosse=0.15, coin=0.18, raide=9, revers=0.26, envers_color="#fbf7ee")
    for s in (-1, 1):
        oreiller(k, s * 0.35, c.tete + 0.035, c.haut, 0.62, 0.6, 62, "tint_quilt", puff=0.15, cap=2 * s)
        oreiller(k, s * 0.345, c.tete - 0.15, c.haut, 0.64, 0.44, 48, cap=-4 * s)
    oreiller(k, 0.03, c.tete - 0.33, c.haut + 0.01, 0.46, 0.3, 58, "lib_weave", puff=0.13, color="#b5714f", cap=4, budget=500)


@piece("lit_160_noyer", "Lit bas 160 en noyer", "bed", "bed", variants=[FABRICS[0], ("craie", "Blanc craie", "#ece6da"), ("olive", "Vert olive", "#8b8f72"), FABRICS[3]], styles=["scandinave", "industriel"],
       tags=["chambre", "lit double", "160", "noyer", "plateforme", "lit bas"], budget=12000)
def lit_160_noyer(k):
    w, l, bois, z, e, bande = 1.6, 2.0, "lib_walnut", 0.13, 0.075, 0.125
    x1, y0, y1 = 0.935, -1.135, 1.05
    bords = [k.box((bande, y1 - y0, e), (s * (x1 - bande / 2), (y0 + y1) / 2, z), bois, r=0.014, seg=3) for s in (-1, 1)]
    bords.append(k.box((2 * (x1 - bande) - 0.002, bande, e), (0, y0 + bande / 2, z), bois, r=0.014, seg=3))
    k.box((2 * (x1 - bande), y1 - y0 - bande, 0.02), (0, (y0 + bande + y1) / 2, z + 0.012), "lib_pine", r=0, grain=0)
    for sx in (-1, 1):
        for y in (-0.82, 0.86):
            k.box((0.075, 0.075, z + 0.002), (sx * 0.7, y, 0), bois, r=0.008, grain=2)
        k.prism(arche(0.93, 0.6, 0.055, 0.012), 0.03, (sx * 0.4665, 1.05, z + e - 0.01), bois, r=0.007, rot=(78, 0, 0))
        k.box((0.05, 0.022, 0.5), (sx * 0.55, 1.078, z + 0.03), bois, r=0.004, rot=(-12, 0, 0), grain=2)
    c = matelas(k, w, l, z + 0.035, 1.0, ep=0.22, durs=bords)
    couette(k, c, "tint_linen", recul=0.36, retombe=0.27, pied=0.25, ep=0.055, bosse=0.5, pli=(48, 0.98), dx=-0.03)
    for s in (-1, 1):
        oreiller(k, s * 0.41, c.tete + 0.05, c.haut, 0.7, 0.5, 47, cap=k.rng.uniform(-4, 4))
        oreiller(k, s * 0.4, c.tete - 0.14, c.haut, 0.66, 0.44, 36, "tint_linen" if s < 0 else "lib_cotton", puff=0.15, cap=6 * s)


@piece("lit_160_velours", "Lit 160 tête velours", "bed", "bed", variants=VELOURS, styles=["classique"],
       tags=["chambre", "lit double", "160", "velours", "tête haute", "cannelé", "capitonné"], budget=12000)
def lit_160_velours(k):
    w, l, m = 1.6, 2.0, "tint_velvet"
    base = k.box((1.67, 2.05, 0.21), (0, -0.005, 0.09), m, r=0.03, seg=3)
    for sx in (-1, 1):
        for y in (-0.92, 0.9):
            k.cyl(0.013, 0.02, 0.092, (sx * 0.74, y, 0), "lib_brass", seg=16)
    tete_cannelee(k, 1.76, 1.2, 0.05, 1.12, 0.105, 12, m)
    c = matelas(k, w, l, 0.26, 1.01, ep=0.22, durs=[base])
    co = couette(k, c, "lib_cotton", recul=0.62, retombe=0.27, pied=0.25, color="#fbf8f1", revers=0.36, envers_color="#e9e0cf")
    for s in (-1, 1):
        oreiller(k, s * 0.41, c.tete, c.haut, 0.7, 0.64, 68, cap=1.5 * s, puff=0.16, budget=620)
        oreiller(k, s * 0.4, c.tete - 0.15, c.haut, 0.7, 0.48, 58, cap=-2 * s, puff=0.16, budget=620)
        oreiller(k, s * 0.33, c.tete - 0.31, c.haut + 0.02, 0.46, 0.46, 60, m, puff=0.13, cap=-6 * s, budget=560)
    plaid(k, c, [co], 0.6, 2.0, 0.0, -0.6, 90, mat="lib_boucle", color="#d9cbb4", frange=0, budget=1400)


# --------------------------------------------------------------------------- lits en métal, à tiroirs, futon

def arceau(w, h, r, y, bombe=0.0, n=5):
    """Ligne d'un arceau de tube : deux montants, coins ronds de rayon r, traverse haute relevée de `bombe` au milieu."""
    gauche = [(-w / 2, 0)] + [(-w / 2 + r - r * math.cos(a), h - r + r * math.sin(a)) for a in (math.pi / 2 * i / n for i in range(n + 1))]
    haut = [(-w / 2 + r + (w - 2 * r) * i / 8, h + bombe * math.sin(math.pi * i / 8)) for i in range(1, 8)] if bombe else []
    return [(x, y, z) for x, z in [*gauche, *haut, *[(-x, z) for x, z in gauche[::-1]]]]


@piece("lit_160_metal", "Lit 160 en métal noir", "bed", "bed", variants=RAYURES, styles=["industriel"],
       tags=["chambre", "lit double", "160", "métal", "acier", "barreaux", "rayures"], budget=12000)
def lit_160_metal(k):
    w, l, fer = 1.6, 2.0, "lib_metal_black"
    larg = w + 0.055
    for y, h in ((l / 2 + 0.03, 1.12), (-l / 2 - 0.04, 0.62)):
        k.tube(arceau(larg, h, 0.12, y), 0.0155, fer, seg=12)
        zb, zh = 0.262, h - 0.13
        for z in (zb, zh):
            k.tube([(-larg / 2, y, z), (larg / 2, y, z)], 0.0095, fer, seg=8)
        k.strands([[(larg * (i / 12 - 0.5), y, zb), (larg * (i / 12 - 0.5), y, zh)] for i in range(1, 12)], 0.0058, fer, seg=8)
        for s in (-1, 1):
            k.cyl(0.021, 0.019, 0.012, (s * larg / 2, y, 0), "lib_rubber", seg=16)
    bords = [k.box((0.03, l + 0.05, 0.05), (s * (larg / 2 - 0.003), -0.005, 0.262), fer, r=0.004) for s in (-1, 1)]
    k.box((w, l, 0.016), (0, 0, 0.286), "lib_pine", r=0, grain=0)
    k.tube([(0, -0.1, 0), (0, -0.1, 0.287)], 0.0135, fer, seg=10)
    c = matelas(k, w, l, 0.302, l / 2, ep=0.21, durs=bords)
    co = couette(k, c, "tint_stripe", recul=0.55, retombe=0.29, pied=-0.035, coin=0.05, revers=0.3, envers_color="#fbf8f1")
    for s in (-1, 1):
        oreiller(k, s * 0.41, c.tete + 0.012, c.haut, 0.7, 0.52, 62, cap=2.5 * s, budget=620)
        oreiller(k, s * 0.4, c.tete - 0.15, c.haut, 0.68, 0.46, 50, "tint_stripe", puff=0.15, cap=-5 * s, budget=620)
    plaid(k, c, [co], 0.62, 2.05, 0.02, -0.55, 91, color=ton("lib_wool", "#6a6d70"), frange=28, budget=1600)


@piece("lit_140_coffre", "Lit 140 à tiroirs", "bed", "bed", variants=LAINES, styles=["scandinave"],
       tags=["chambre", "lit double", "140", "tiroirs", "rangement", "chêne", "niche", "couverture"], budget=12000)
def lit_140_coffre(k):
    w, l, bois, z0, hb = 1.4, 1.9, "lib_oak", 0.05, 0.33
    larg, y0, y1 = w + 0.07, -l / 2 - 0.036, l / 2 + 0.014
    L, ym = y1 - y0, (y0 + y1) / 2
    k.box((larg - 0.08, L + 0.2, z0 + 0.002), (0, ym + 0.13, 0), "lib_metal_black", r=0)
    bords = [k.box((larg, 0.022, hb), (0, y0 + 0.011, z0), bois, r=0.004)]
    lt = (L - 0.022 - 3 * 0.02) / 2
    for s in (-1, 1):
        x = s * (larg / 2 - 0.011)
        bords.append(k.box((0.022, L - 0.0222, 0.036), (x, ym + 0.011, z0 + hb - 0.036), bois, r=0.004))
        k.box((0.022, L - 0.0222, 0.02), (x, ym + 0.011, z0), bois, r=0.002)
        k.box((0.01, L - 0.03, hb - 0.05), (s * (larg / 2 - 0.045), ym + 0.011, z0 + 0.016), "lib_pine", r=0, color="#8d8172")
        for i in range(3):
            k.box((0.021, 0.0205, hb - 0.0562), (x, y0 + 0.0325 + i * (lt + 0.02), z0 + 0.0201), bois, r=0.0015, grain=2)
        for i in range(2):                                   # façades de tiroir à prise creusée
            y = y0 + 0.0425 + lt / 2 + i * (lt + 0.02)
            facade(k, lt - 0.006, hb - 0.0625, (s * (larg / 2 - 0.0015), y, z0 + 0.0232), bois, rot=(0, 0, 90 * s), nx=4, creux=(0.1, 0.03))
    k.box((larg - 0.05, L - 0.03, 0.016), (0, ym, z0 + hb - 0.075), "lib_pine", r=0)
    pt, ht, yt, e = 0.25, 0.96, y1 + 0.127, 0.022              # tête à niches : trois cases garnies au-dessus des oreillers
    k.box((larg, pt, e), (0, yt, ht - e), bois, r=0.004)
    for s in (-1, 1):
        k.box((e, pt - 0.001, ht - e - z0 - 0.0002), (s * (larg - e) / 2, yt, z0), bois, r=0.004, grain=2)
    k.box((larg - 2 * e, 0.018, 0.6 - z0), (0, y1 + 0.0115, z0), bois, r=0.001)
    k.box((larg - 2 * e, pt - 0.012, e), (0, yt - 0.002, 0.6), bois, r=0.002)
    k.box((larg - 2 * e, 0.006, ht - z0 - e), (0, yt + pt / 2 - 0.009, z0), bois, r=0)
    for s in (-1, 1):
        k.box((0.018, pt - 0.016, ht - 0.6 - 2 * e - 0.0002), (s * 0.25, yt - 0.003, 0.6 + e + 0.0001), bois, r=0.0015, grain=2)
    zn = 0.6 + e + 0.0003
    rangee_livres(k, -0.69, yt - 0.09, zn, 7, 0.2, 0.14, decalage=2)
    pile_livres(k, 0.5, yt - 0.02, zn, 3, 0.2, 0.15, cap=-5, decalage=1)
    k.lathe([(0, 0), (0.028, 0), (0.043, 0.02), (0.05, 0.05), (0.047, 0.05), (0.04, 0.021), (0, 0.006)], (0.02, yt - 0.03, zn), "lib_paper", 22, color="#cfa58e")
    k.surface(ht)
    c = matelas(k, w, l, z0 + hb - 0.058, l / 2, durs=bords)
    couverture = bordee(k, c, c.tete - 0.5, "tint_wool", ep=0.018, base=0.045)
    rabat(k, c, c.tete - 0.77, prof=0.31, ep=0.026, chute=0.14, sous=0.022, color="#fffdf8")
    for s in (-1, 1):
        oreiller(k, s * 0.35, c.tete - 0.01, c.haut, 0.64, 0.5, 60, cap=2 * s)
        oreiller(k, s * 0.34, c.tete - 0.17, c.haut, 0.6, 0.44, 48, "tint_wool" if s > 0 else "lib_cotton", puff=0.15, cap=-5 * s)
    plaid(k, c, [couverture], 0.56, 1.78, 0.03, -0.62, 88, mat="lib_cotton", color="#efe3cc", frange=30, budget=1500, thick=0.02)


@piece("lit_simple_90", "Lit simple 90 en pin", "bed", "bed", variants=[("canard", "Bleu canard", "#54818a"), ("moutarde", "Moutarde", "#d0a14e"), ("gris", "Gris perle", "#bcbdb9"), ("corail", "Corail", "#cf8069")], styles=["scandinave"],
       tags=["chambre", "chambre d'ado", "lit simple", "90", "pin", "ado", "couette"], budget=12000)
def lit_simple_90(k):
    w, l, bois = 0.9, 2.0, "lib_pine"
    X, yt, yp = w / 2 + 0.036, l / 2 + 0.036, -l / 2 - 0.036
    for y, h, barres in ((yt, 0.86, (0.44, 0.8)), (yp, 0.46, (0.4,))):   # poteaux ronds et barres de bois tourné
        for s in (-1, 1):
            k.tube([(s * X, y, z) for z in (0, 0.004, h - 0.012, h - 0.003, h)], [0.0195, 0.024, 0.024, 0.02, 0.012], bois, seg=18)
        for z in barres:
            k.tube([(-X, y, z), (X, y, z)], 0.0145, bois, seg=14)
    bords = [k.box((0.022, l + 0.03, 0.125), (s * (w / 2 + 0.021), 0, 0.215), bois, r=0.005) for s in (-1, 1)]
    bords += [k.box((w + 0.03, 0.022, 0.125), (0, y, 0.215), bois, r=0.005) for y in (yt - 0.004, yp + 0.004)]
    k.box((w + 0.02, l + 0.04, 0.014), (0, 0, 0.255), bois, r=0, grain=0)
    lin = ton("lib_linen", "#d9cdb8")                          # dossier suspendu à la barre par deux sangles
    k.boxed(0.8, 0.4, 0.09, (0, yt - 0.027, 0.605), "lib_linen", soft=0.45, res=0.075, bow=0.05, rot=(90, 0, 0), color=lin)
    for x in (-0.24, 0.24):
        boucle = [(yt - 0.032, 0.745), (yt - 0.0305, 0.79), (yt - 0.0165, 0.8155), (yt, 0.8185), (yt + 0.0165, 0.8155), (yt + 0.019, 0.79), (yt + 0.003, 0.745)]
        k.sheet([[(x + u, y, z) for u in (-0.024, 0.024)] for y, z in boucle], "lib_linen", thick=0.0028, flip=True, color=lin)
    c = matelas(k, w, l, 0.27, l / 2, durs=bords)
    co = couette(k, c, "tint_cotton", recul=0.55, retombe=0.29, pied=-0.035, coin=0.05, revers=0.3, envers="lib_stripe")
    oreiller(k, 0, c.tete - 0.07, c.haut, 0.66, 0.5, 52, "lib_stripe", cap=2)
    oreiller(k, 0.03, c.tete - 0.24, c.haut, 0.6, 0.42, 42, "tint_cotton", puff=0.15, cap=-6)
    plaid(k, c, [co], 0.72, 1.42, 0.03, -0.62, 82, color=ton("lib_wool", "#cdbb9c"), frange=30, budget=1800)


@piece("lit_simple_metal", "Lit simple en fer forgé", "bed", "bed", variants=[("rose", "Rose poudré", "#d6aa9b"), ("sauge", "Vert sauge", "#a5b096"), ("bleu", "Bleu gris", "#8ea2b3"), ("ocre", "Ocre", "#cda35c")], styles=["classique"],
       tags=["chambre", "lit simple", "90", "métal", "fer forgé", "laiton", "édredon"], budget=12000)
def lit_simple_metal(k):
    w, l, fer, laiton = 0.9, 1.9, "lib_metal_black", "lib_brass"
    X = w / 2 + 0.03
    for y, h0, h1 in ((l / 2 + 0.026, 0.84, 1.1), (-l / 2 - 0.032, 0.5, 0.68)):
        for s in (-1, 1):                                    # montants à boule de laiton
            k.tube([(s * X, y, 0), (s * X, y, h0)], 0.0145, fer, seg=12)
            k.lathe([(0.0125, 0), (0.0125, 0.004), (0.0085, 0.009), (0.017, 0.016), (0.0215, 0.03), (0.0175, 0.0445), (0, 0.0525)], (s * X, y, h0), laiton, 14)
            k.cyl(0.0185, 0.0165, 0.008, (s * X, y, 0), fer, seg=12)

        def arc(u, z0, z1):
            return (X * u, y, z0 + (z1 - z0) * (1 - u * u) ** 0.62)
        us = [-1 + 2 * i / 24 for i in range(25)]
        dehors, dedans = [arc(u, h0 - 0.06, h1) for u in us], [arc(u, h0 - 0.16, h1 - 0.1) for u in us]
        k.tube(dehors, 0.011, fer, seg=10)
        k.tube(dedans, 0.0075, fer, seg=8)
        k.tube([(-X, y, 0.335), (X, y, 0.335)], 0.0095, fer, seg=8)
        k.strands([[(X * u, y, 0.335), arc(u, h0 - 0.16, h1 - 0.1)] for u in (-0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75)], 0.0055, fer, seg=8)
        for u in (-0.62, -0.375, -0.125, 0.125, 0.375, 0.62):  # anneaux pris entre les deux arcs
            a, b = Vector(arc(u, h0 - 0.06, h1)), Vector(arc(u, h0 - 0.16, h1 - 0.1))
            m, r = (a + b) / 2, (a - b).length / 2 - 0.006
            k.tube([m + Vector((r * 0.92 * math.cos(t), 0, r * math.sin(t))) for t in (math.tau * i / 12 for i in range(12))], 0.0045, fer, closed=True, seg=5)
        k.cyl(0.0125, 0.0125, 0.026, (0, y, h1 - 0.1 - 0.013), laiton, seg=14)
    bords = [k.box((0.026, l + 0.05, 0.045), (s * X, -0.003, 0.3), fer, r=0.004) for s in (-1, 1)]
    k.box((w, l, 0.014), (0, 0, 0.322), "lib_pine", r=0, grain=0)
    c = matelas(k, w, l, 0.336, l / 2, durs=bords)
    couette(k, c, "lib_quilt", recul=0.42, retombe=0.33, pied=-0.03, ep=0.014, bosse=0.12, coin=0.05, raide=9, color="#fffaf0")
    edredon(k, c, c.tete - c.l + 0.09, c.tete - 1.0, "tint_cotton", chute=0.12, ep=0.085, canaux=9, sous=0.04)
    oreiller(k, 0, c.tete - 0.012, c.haut, 0.66, 0.6, 66, puff=0.16, cap=-1.5)
    oreiller(k, 0.01, c.tete - 0.19, c.haut, 0.62, 0.44, 50, "tint_cotton", puff=0.16, cap=4)


@piece("futon_140", "Futon 140 sur sommier bas", "bed", "bed", variants=[("terracotta", "Terracotta", "#b97a5c"), FABRICS[0], ("indigo", "Indigo", "#54657c"), FABRICS[1]], styles=["scandinave", "industriel"],
       tags=["chambre", "lit double", "140", "futon", "japonais", "lattes", "lit bas"], budget=12000)
def futon_140(k):
    w, l, bois = 1.4, 2.0, "lib_oak"
    for x in (-0.6, 0, 0.6):
        k.box((0.06, l + 0.12, 0.07), (x, 0, 0), bois, r=0.004)
    n = 15
    for i in range(n):
        k.box((w + 0.16, 0.098, 0.022), (0, (l + 0.1) * (i / (n - 1) - 0.5), 0.0702), bois, r=0.004, seg=1)
    m = k.boxed(w, l, 0.14, (0, 0, 0.093), "lib_weave", soft=0.3, res=0.13, bow=0.015, piping=0.007, color="#efe7d8")
    c = Couchage(w, l, l / 2, 0.093 + 0.15, (m,))
    couette(k, c, "tint_linen", recul=0.62, retombe=0.13, pied=0.03, ep=0.034, bosse=0.6, coin=0.1, raide=5, pli=(28, 0.76), envers="lib_weave", envers_color="#e9decb", dx=-0.04)
    k.cushion(1.24, 0.2, 0.19, (0, c.tete - 0.13, c.haut - 0.012), "tint_linen", r=0.094, crown=0.0, res=0.16)
    for s in (-1, 1):
        oreiller(k, s * 0.34, c.tete - 0.1, c.haut, 0.58, 0.42, 34, "lib_weave", puff=0.13, cap=-5 * s, color="#fbf6ec")
    oreiller(k, 0.05, c.tete - 0.34, c.haut + 0.01, 0.42, 0.28, 38, "lib_boucle", puff=0.12, cap=7, color="#d8c8ad", budget=500)


# --------------------------------------------------------------------------- lits le long du mur : banquette, cabane, bébé, superposés

@piece("lit_banquette_90", "Lit banquette à tiroirs", "bed", "bed", variants=FABRICS, styles=["classique", "scandinave"],
       tags=["chambre", "chambre d'amis", "lit simple", "90", "banquette", "tiroirs", "rangement", "coussins"], budget=12000)
def lit_banquette_90(k):
    w, l, m, e = 0.9, 2.0, "lib_wood_painted", 0.028          # le couchage suit X, dossier contre le mur
    X, Y, h, hb, zm = l / 2 + 0.004 + e / 2, 0.478, 0.86, 0.6, 0.33
    galbe = [(0.31 - 0.6 * t, h - (h - hb) * doux(t)) for t in (i / 10 for i in range(11))]
    tour = [(-Y, 0), (Y, 0), (Y, h), *galbe, (-Y, hb)]
    dedans = [(-Y + 0.065, 0.4), (Y - 0.065, 0.4), (Y - 0.065, h - 0.065), *[(y - 0.012, z - 0.065) for y, z in galbe], (-Y + 0.065, hb - 0.065)]
    for s in (-1, 1):                                        # joues en col de cygne, panneau en retrait et main courante
        k.holes(tour, [dedans], e, (s * X - e / 2, 0, 0), m, r=0.004, rot=(90, 0, 90))
        k.prism([(y * 1.012, z + (0.004 if z > 0.41 else -0.004)) for y, z in dedans], 0.01, (s * X - 0.005, 0, 0), m, r=0, rot=(90, 0, 90))
        k.sweep([(s * X, Y - 0.002, h + 0.006), *[(s * X, y, z + 0.006) for y, z in galbe], (s * X, -Y - 0.006, hb + 0.006)], (0.05, 0.018), m, up=(0, 0, 1), corner=0.006, n=2)
    cases = [[(x0, 0.4), (x0 + 0.44, 0.4), (x0 + 0.44, h - 0.065), (x0, h - 0.065)] for x0 in (-0.945 + i * 0.4835 for i in range(4))]
    k.holes([(-l / 2 - 0.003, 0.06), (l / 2 + 0.003, 0.06), (l / 2 + 0.003, h), (-l / 2 - 0.003, h)], cases, 0.022, (0, Y - 0.004, 0), m, r=0.003, rot=(90, 0, 0))
    k.box((l, 0.006, h - 0.1), (0, Y - 0.013, 0.06), m, r=0)
    k.box((2 * X - 0.05, 0.046, 0.018), (0, Y - 0.018, h - 0.003), m, r=0.006)
    lt, yf = (l - 0.06) / 2, -Y + 0.012                       # deux grands tiroirs sous le matelas
    durs = [k.box((l, 0.03, 0.034), (0, yf + 0.015, zm - 0.034), m, r=0.004)]
    k.box((l, 0.03, 0.045), (0, yf + 0.015, 0.03), m, r=0.004)
    for x in (-1, 0, 1):
        k.box((0.0202, 0.029, zm - 0.079), (x * (l / 2 - 0.01), yf + 0.0155, 0.075), m, r=0.002, grain=2)
    k.box((l, 0.01, zm - 0.07), (0, yf + 0.045, 0.05), m, r=0, color="#77716a")
    for s in (-1, 1):
        k.front(lt - 0.006, zm - 0.085, (s * (lt / 2 + 0.01), yf - 0.002, 0.078), m, t=0.019, frame=0.034, depth=0.005, r=0.0025)
        for q in (-1, 1):
            k.knob((s * (lt / 2 + 0.01) + q * 0.29, yf + 0.003, 0.2), r=0.0135)
    k.box((l, w, 0.012), (0, 0, zm - 0.014), m, r=0)
    assise = k.boxed(l - 0.012, w - 0.02, 0.17, (0, 0.012, zm), "tint_linen", soft=0.25, res=0.12, bow=0.008, piping=0.006)
    c = Couchage(w, l, Y, zm + 0.178, (assise, *durs))
    dossier = [oreiller(k, x, Y - 0.03, c.haut, 0.66, 0.5, 74, "tint_linen", puff=0.2, cap=1.5 * i, budget=900) for i, x in ((-1, -0.655), (0, 0), (1, 0.655))]
    for s in (-1, 1):
        k.cushion(0.19, 0.74, 0.185, (s * (l / 2 - 0.1), -0.05, c.haut - 0.012), "tint_linen", r=0.09, crown=0.0, res=0.16)
    oreiller(k, -0.5, Y - 0.23, c.haut, 0.46, 0.46, 64, "lib_stripe", puff=0.15, cap=9, budget=600)
    oreiller(k, -0.18, Y - 0.27, c.haut, 0.5, 0.3, 62, "lib_boucle", puff=0.14, cap=-7, color=ton("lib_boucle", "#c88f5e"), budget=520)
    jete(k, c, dossier, 0.6, 1.02, 0.47, -0.32, 5, mat="lib_boucle", color=ton("lib_boucle", "#e3d8c4"))


def fanions(k, a, b, fleche, n, x, mat="lib_cotton"):
    """Guirlande de fanions tendue de a à b, points (y, z) du plan x ; fleche = creux au milieu."""
    couleurs = ("#d9a94f", "#c97c5e", "#93a78f", "#f4ecdc", "#7f97ab")

    def fil(t):
        return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - 4 * fleche * t * (1 - t)
    k.strands([[(x, *fil(i / 16)) for i in range(17)]], 0.0022, mat, seg=5, color="#e8dfcc")
    for i in range(n):
        t, d = (i + 0.5) / n, 0.36 / n
        (ya, za), (yb, zb) = fil(t - d), fil(t + d)
        k.prism([(ya, za), ((ya + yb) / 2 + 0.006 * (-1) ** i, (za + zb) / 2 - 0.135), (yb, zb)], 0.003, (x - 0.0015, 0, 0), mat, r=0, rot=(90 + 2.5 * (-1) ** i, 0, 90), color=couleurs[i % 5])


@piece("lit_cabane_90", "Lit cabane en pin", "bed", "bed", variants=[("nuit", "Ciel de nuit", "#71859b"), ("rose", "Rose poudré", "#dfbaad"), ("sauge", "Vert sauge", "#aebaa1"), ("miel", "Miel", "#dfb771")], styles=["scandinave"],
       tags=["chambre", "chambre d'enfant", "enfant", "lit simple", "90", "cabane", "maison", "pin", "guirlande"], budget=12000)
def lit_cabane_90(k):
    w, l, bois, s = 0.9, 1.9, "lib_pine", 0.045
    X, Y, zr, pente = w / 2 + 0.006 + s / 2, l / 2 + 0.006 + s / 2, 1.76, 1.02
    ht, debut, bords = s * math.hypot(1, pente), len(k.parts), []

    def toit(x):
        return zr - pente * x
    for y in (-Y, Y):                                        # deux pignons : poteaux coupés en biais sous les chevrons
        for c in (-1, 1):
            poteau = [(X - s / 2, 0), (X + s / 2, 0), (X + s / 2, toit(X + s / 2) - ht), (X - s / 2, toit(X - s / 2) - ht)]
            chevron = [(0, zr - ht), (X + 0.085, toit(X + 0.085) - ht), (X + 0.085, toit(X + 0.085)), (0, zr)]
            for pts in (poteau, chevron):
                k.prism([(c * a, b) for a, b in pts][::c], s, (0, y + s / 2, 0), bois, r=0.0035, rot=(90, 0, 0))
        bords.append(k.box((2 * X - s, 0.022, 0.115), (0, y, 0.19), bois, r=0.004))
        k.box((2 * X - s, 0.022, 0.075), (0, y, 0.52), bois, r=0.004)
    long = 2 * Y - s
    k.box((s, long, s), (0, 0, zr - 0.034 - s), bois, r=0.0035)
    for c in (-1, 1):
        k.box((s, long, s), (c * X, 0, 1.128), bois, r=0.0035)
        bords.append(k.box((0.022, long, 0.115), (c * X, 0, 0.19), bois, r=0.004))
    bords.append(k.box((0.022, long, 0.075), (X, 0, 0.52), bois, r=0.004))
    k.box((w, l, 0.014), (0, 0, 0.234), bois, r=0, grain=0)
    c = matelas(k, w, l, 0.25, l / 2, ep=0.16, durs=bords)
    couette(k, c, "tint_stars", recul=0.52, retombe=0.13, pied=-0.03, coin=0.05, revers=0.27, envers_color="#fdfaf3", dx=-0.12, tenue=True)
    oreiller(k, 0.02, c.tete - 0.005, c.haut, 0.64, 0.46, 52, cap=2, budget=620)
    oreiller(k, 0.05, c.tete - 0.17, c.haut, 0.5, 0.34, 44, "tint_stars", puff=0.13, cap=-7, budget=520)
    ours(k, (0.1, c.tete - 0.66, c.haut + 0.052), 1.0, -58, "lib_fiber", "#c79d68", clair="#f3e9d6", echarpe="#b9654a", laine="lib_fiber")
    fanions(k, (-Y, 1.142), (Y, 1.142), 0.1, 12, -X - s / 2 - 0.006)
    brin = [(-0.032, Y - 2 * Y * t, zr - 0.088 - 0.075 * abs(math.sin(math.pi * 3 * t)) ** 0.8) for t in (i / 36 for i in range(37))]
    k.strands([brin], 0.0016, "lib_plastic_dark", seg=4)       # guirlande lumineuse sous la faîtière
    for p in brin[2:36:2]:
        boule(k, 0.0125, (p[0], p[1], p[2] - 0.014), "lib_bulb", 0.85, 0.85, 1.15, 6, 4)
    k.group(debut, rot=(0, 0, 90))
    k.light((0, -0.1, 1.5), intensity=0.9, distance=3.0)


@piece("lit_bebe_60", "Lit bébé à barreaux", "bed", "bed", variants=[("blanc", "Blanc", "#f2f1ec"), ("sauge", "Vert sauge", "#a9b49c"), ("bleu", "Bleu gris", "#93a5b4"), ("argile", "Argile", "#cfa48c")], styles=["scandinave", "classique"],
       tags=["chambre", "chambre d'enfant", "enfant", "bébé", "naissance", "barreaux", "60"], budget=12000)
def lit_bebe_60(k):
    w, l, m, e = 0.6, 1.2, "tint_lacquer", 0.024
    X, Y, z0, zh = l / 2 + 0.006 + e / 2, w / 2 + 0.016, 0.27, 0.84
    for s in (-1, 1):
        k.prism(arche(2 * Y + 0.03, 0.72, 0.14, 0.05, 7), e, (s * X - e / 2, 0, 0.19), m, r=0.008, rot=(90, 0, 90))
        for q in (-1, 1):
            k.tube([(s * (X + 0.012), q * 0.255, 0), (s * X, q * 0.235, 0.2)], [0.0115, 0.0185], "lib_pine", seg=14)
        k.box((2 * X - e, 0.028, 0.044), (0, s * Y, zh), m, r=0.012, seg=3)
        k.box((2 * X - e, 0.024, 0.05), (0, s * Y, z0), m, r=0.006)
        k.strands([[(1.19 * (i / 16 - 0.5), s * Y, z0 + 0.045), (1.19 * (i / 16 - 0.5), s * Y, zh + 0.006)] for i in range(1, 16)], 0.0072, m, seg=8)
    k.box((l, w, 0.014), (0, 0, 0.335), "lib_pine", r=0)
    k.cushion(l - 0.012, w - 0.01, 0.12, (0, 0, 0.35), "lib_stars", r=0.036, crown=0.005, res=0.14)
    ours(k, (-0.4, 0.09, 0.472), 0.95, 48, "lib_fiber", "#cda673", clair="#f3e9d6", echarpe="#8fa58d", laine="lib_fiber")
    k.hung(0.5, 0.33, 0.29, (0.24, -Y, zh + 0.024), "lib_wool", bar=0.019, thick=0.009, wave=0.006, color=ton("lib_wool", "#c9b08a"))
    linge = linge_plie(k, 0.36, 0.1, 0.468, 0.32, 0.3, ("#f4ecdd", "#d7b98f"), 0.034, mat="lib_fiber")
    boule(k, 0.045, (0.31, 0.06, linge + 0.043), "lib_fiber", 1, 1, 0.98, 16, 8, "#b9654a")


@piece("lits_superposes_90", "Lits superposés avec échelle", "bed", "bed", variants=[("blanc", "Blanc", "#efece5"), ("sauge", "Vert sauge", "#9dab92"), ("bleu", "Bleu gris", "#8497a8"), ("terracotta", "Terracotta", "#bd8468")], styles=["scandinave", "classique"],
       tags=["chambre", "chambre d'enfant", "chambre d'ado", "enfant", "lit simple", "90", "superposés", "échelle"], budget=12000)
def lits_superposes_90(k):
    w, l, m, s, h = 0.9, 1.9, "tint_wood_painted", 0.056, 1.68
    X, Y, debut, couchages = w / 2 + s / 2, l / 2 + s / 2, len(k.parts), []
    for x in (-X, X):
        for y in (-Y, Y):
            k.box((s, s, h), (x, y, 0), m, r=0.007, seg=2, grain=2)
    for z, ep in ((0.2, 0.17), (1.07, 0.14)):                 # deux cadres, leurs sommiers et leurs matelas
        bords = [k.box((0.024, 2 * Y - s, 0.125), (c * (X + 0.016), 0, z), m, r=0.004) for c in (-1, 1)]
        bords += [k.box((2 * X - s, 0.024, 0.125), (0, c * (Y + 0.016), z), m, r=0.004) for c in (-1, 1)]
        k.box((w, l, 0.014), (0, 0, z + 0.03), "lib_pine", r=0, grain=0)
        couchages.append(matelas(k, w, l, z + 0.045, l / 2, ep=ep, durs=bords))
    ye, yb = -0.4, -0.78                                     # échelle, côté pied
    barres = []
    for z in (0.5, 0.64, 1.33, 1.49):
        for c in (-1, 1):
            k.box((2 * X - s, 0.022, 0.085), (0, c * (Y + 0.012), z), m, r=0.004)
        barres.append(k.box((0.022, 2 * Y - s, 0.085), (X + 0.012, 0, z), m, r=0.004))
        if z > 1:                                            # garde-corps, de la tête à l'échelle
            y1 = Y - s / 2
            barres.append(k.box((0.022, y1 - ye, 0.085), (-X - 0.012, (y1 + ye) / 2, z), m, r=0.004))
    k.box((0.022, 0.06, 0.52), (-X + 0.0105, ye + 0.03, 1.07), m, r=0.004, grain=2)
    xe = -X - s / 2 - 0.013
    for y in (ye - 0.013, yb):
        k.box((0.026, 0.06, 1.55), (xe, y, 0), m, r=0.006, grain=2)
    for i in range(5):
        k.tube([(xe, yb, 0.27 + 0.247 * i), (xe, ye - 0.013, 0.27 + 0.247 * i)], 0.0145, "lib_pine", seg=12)
    c = couchages[0]
    dessous = [bordee(k, c, c.tete - 0.42, "lib_wool", ep=0.018, base=0.05, color=ton("lib_wool", "#cba05c")), rabat(k, c, c.tete - 0.66, prof=0.29, ep=0.026, chute=0.12, sous=0.022, color="#fffdf8")]
    oreiller(k, 0, c.tete + 0.005, c.haut, 0.64, 0.46, 50, cap=-2, budget=600)
    oreiller(k, 0.06, c.tete - 0.17, c.haut, 0.44, 0.44, 48, "lib_wool", puff=0.15, cap=9, color=ton("lib_wool", "#b36f55"), budget=560)
    jete(k, c, dessous, 0.56, 0.92, -0.24, -0.06, -93, mat="lib_weave", color="#8ba0ad", frange=20, budget=1000, haut=0.05)
    c = couchages[1]
    couette(k, c._replace(durs=(*c.durs, *barres)), "lib_stars", recul=0.46, retombe=-0.01, pied=-0.04, coin=0.05, revers=0.27, envers_color="#fdfaf3")
    oreiller(k, 0, c.tete + 0.005, c.haut, 0.64, 0.46, 46, "lib_stars", cap=3, budget=600)
    k.group(debut, rot=(0, 0, 90))
