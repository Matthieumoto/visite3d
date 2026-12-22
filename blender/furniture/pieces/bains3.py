"""Salle de bains, le mobilier d'appoint et les objets : colonne, étagères, échelle, tabouret, linge pendu, bougies, feuillages.

Le linge posé sur une barre suit une ligne (y, z) : `linge`, avec `sur_barre` pour le passage sur la barre.
La suite est dans bains3_confort.py : tapis, chauffage, appliques, miroir double.
"""
import math

import bmesh
from mathutils import Vector

from kit import at_z, ellipse, oval, piece, rounded_rect, smooth_path
from pieces.bains import FACADES, LINGE, flacon, pastilles, serviette_pliee
from pieces.bains2 import pompe, pot_feuillu, savonnette, serviette_roulee
from pieces.bains2_eau import FERS
from pieces.cuisine_objets import melange
from pieces.deco import ROND
from pieces.entree import coupe, doux, manche_pendue, patere, teindre
from pieces.luminaires import METAUX, cercle, eclaircir
from pieces.plantes import GRES, OR, Feuillage, galbe, tiges
from pieces.rangements import BOIS, boite, cache_pot, lattes, panier, retombante
from pieces.repas import tourne
from pieces.salon import pieds
from pieces.textiles import regle

BAMBOUS = [("bambou", "Bambou", "#d9b67c"), *BOIS[1:]]
FEUILLES = [("argent", "Vert argenté", "#93a998"), ("olive", "Vert olive", "#7f8c5e"), ("bordeaux", "Bordeaux séché", "#8c524d"), ("sable", "Sable séché", "#cdb58d")]
RAYURE = "#c9bca4"


# --------------------------------------------------------------------------- éléments communs

def sur_barre(y, z, r, de=180, a=0, n=6):
    """Arc (y, z) autour d'une barre de centre (y, z) : 180 = devant, 90 = dessus, 0 = derrière."""
    return [(y + r * math.cos(t), z + r * math.sin(t)) for t in (math.radians(de + (a - de) * i / n) for i in range(n + 1))]


def arceau(demi, h, r, n=6, pied=0.0):
    """Ligne (y, z) d'un U renversé : pied devant, deux angles au rayon r, pied derrière ; pied = écartement des pieds."""
    devant = [(-demi - pied, 0.0)] + [(-demi + r - r * math.cos(a), h - r + r * math.sin(a)) for a in (math.pi / 2 * i / n for i in range(n + 1))]
    return devant + [(-y, z) for y, z in devant[::-1]]


def linge(k, w, ligne, mat, x=0.0, thick=0.0075, wave=0.006, color=None, nx=12, bands=(), appuis=(), pas=0.055):
    """Linge qui suit la ligne [(y, z), …], du bas de devant au bas de derrière, face visible dehors. Rend ses deux bords.
    bands = rayures (début, fin, couleur) comptées le long du linge depuis le bas de devant ; appuis = rangs des points tenus par une barre."""
    P, cumul = [Vector(p) for p in ligne], [0.0]
    for p, q in zip(P, P[1:]):
        cumul.append(cumul[-1] + (q - p).length)
    stations = regle(0, cumul[-1], pas, [*cumul, *(b for a0, a1, _ in bands for b in (a0, a1))])
    phase, freq, rangs = k.rng.uniform(0, 6), k.rng.uniform(1.6, 2.4) * math.pi / w, []
    for s in stations:
        j = next((j for j in range(1, len(P)) if s <= cumul[j] + 1e-9), len(P) - 1)
        p, d = P[j - 1].lerp(P[j], (s - cumul[j - 1]) / (cumul[j] - cumul[j - 1])), (P[j] - P[j - 1]).normalized()
        libre, rang = doux(min(abs(s - cumul[i]) for i in appuis) / 0.24), []
        for i in range(nx + 1):
            u = w * (i / nx - 0.5)
            pli = libre * wave * (0.8 + math.sin(2 * freq * u + phase) + 0.5 * math.sin(5.1 * freq * u + 2 * phase))
            rang.append((x + u * (1 - 0.03 * libre), p.x - d.y * pli, p.y + d.x * pli + 0.004 * libre * math.sin(freq * u + phase)))
        rangs.append(rang)
    o = k.sheet(rangs, mat, thick=thick, color=color)
    for a0, a1, c in bands:
        teindre(o, nx, [j for j, (s, t) in enumerate(zip(stations, stations[1:])) if a0 < (s + t) / 2 < a1], c)
    return rangs[0], rangs[-1]


def franges_linge(k, rang, long, r, mat, n=24, color=None):
    """Franges tordues sous le bord d'un linge pendu ; rang = points du bord."""
    lignes = []
    for i in range(n):
        t = (i + 0.5) / n * (len(rang) - 1)
        j = min(int(t), len(rang) - 2)
        p, e = Vector(rang[j]).lerp(Vector(rang[j + 1]), t - j), k.rng.uniform(-0.004, 0.004)
        lignes.append([p + Vector((0, 0.0016, 0.004)), p + Vector((e * 0.4, 0.0012, -long * 0.5)), p + Vector((e, 0.0006, -long * k.rng.uniform(0.9, 1.06)))])
    return k.strands(lignes, (r, r * 0.8), mat, 4, color, caps=True)


def papier(k, at, r=0.05, h=0.098, rot=(0, 0, 0), coeur="lib_oak"):
    """Rouleau de papier toilette léger, axe Z : le papier, et la paroi du mandrin vue de l'intérieur."""
    k.lathe([(0.021, 0.0008), (r - 0.002, 0), (r, 0.002), (r, h - 0.002), (r - 0.002, h), (0.021, h - 0.0008)], at, "lib_paper", 18, rot=rot)
    k.loft([cercle(0.0212, z, 14) for z in (0.0012, h - 0.0012)], coeur, at, caps=(False, False), flip=True, rot=rot)


def savon(k, at, w, d, h, cap, color, mat="lib_accent"):
    """Savon neuf : pain ovale aux bords ronds, dessus à peine creusé ; at = dessous."""
    tours = ((0.8, 0.72, 0), (0.94, 0.91, 0.1), (1, 1, 0.36), (1, 1, 0.62), (0.95, 0.92, 0.88), (0.84, 0.76, 0.985), (0.6, 0.5, 1.0), (0.3, 0.25, 0.97))
    return k.loft([at_z(oval(w * a, d * b, 30, 2.8), h * z) for a, b, z in tours], mat, at, rot=(0, 0, cap), color=color, soft=True)


def fleur_douche(k, at, r, color, n=7):
    """Fleur de douche : volants de filet froncés, piqués ensemble au centre et ouverts en boule."""
    for i in range(n):
        phase, sens = k.rng.uniform(0, 6), 26 * i / n
        tours = []
        for part, e in ((0.16, -0.0012), (0.62, -0.0009), (1.0, 0.0), (0.62, 0.0009), (0.16, 0.0012)):
            tour = []
            for t in (math.tau * j / 24 for j in range(24)):
                onde = math.sin(4 * t + phase) + 0.45 * math.sin(7 * t + 2 * phase)
                rr = r * part * (1 - 0.07 * part * math.cos(8 * t + phase))
                tour.append((rr * math.cos(t), rr * math.sin(t), e + 0.24 * r * part ** 1.5 * onde))
            tours.append(tour)
        o = k.loft(tours, "lib_accent", at, caps=(False, False), rot=(180 * i / n, 63 * math.sin(2.4 * i), sens), color=color, soft=True)
        eclaircir(o, 1.9)


def flamme(k, x, y, z):
    """Mèche noircie et petite flamme, z = dessus de la cire."""
    k.tube([(x, y, z - 0.003), (x + 0.0006, y, z + 0.004), (x + 0.0016, y, z + 0.0095)], 0.0009, "lib_metal_black", seg=5)
    feu = k.lathe([(0, 0), (0.0026, 0.0018), (0.0043, 0.0062), (0.0044, 0.0105), (0.0034, 0.0165), (0.0017, 0.0235), (0, 0.031)], (x + 0.0014, y, z + 0.0062), "lib_flame", seg=10)
    k.paint(feu, lambda _x, _y, zz: melange("#fff6cf", "#ffb45c", max(0.0, zz / 0.031) ** 1.4))


def livre_ouvert(k, w, h, couverture="#7f95a0", image="#c3cfc4"):
    """Livre ouvert à plat, tête vers +Y, au centre de l'origine : pages bombées, lignes grises sans texte. w = largeur d'une page."""
    dessus = [(0, 0.0045), (0.005, 0.0115), (0.016, 0.0158), (0.42 * w, 0.0155), (0.75 * w, 0.0118), (w - 0.001, 0.0075)]

    def z(x):
        x = abs(x)
        (x0, z0), (x1, z1) = next(((p, q) for p, q in zip(dessus, dessus[1:]) if x <= q[0]), dessus[-2:])
        return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
    k.box((2 * w + 0.007, h + 0.007, 0.0024), (0, 0, 0), "lib_paper", r=0.0006, seg=1, color=couverture)
    for s in (-1, 1):
        k.extrude([(-s * x, zz) for x, zz in dessus] + [(-s * w, 0.0026), (0, 0.0026)], h, (0, 0, 0), "lib_paper", rot=(0, 0, 90))
    encre = {"#a9a59d": [], image: [(-0.88 * w, -0.14 * w, 0.06 * h, 0.4 * h)]}
    for s in (-1, 1):
        for i in range(16 if s > 0 else 7):
            y = (0.4 if s > 0 else -0.02) * h - 0.05 * h * i
            fin = k.rng.uniform(0.4, 0.7) if i % 5 == 4 else 0.88
            encre["#a9a59d"].append((0.14 * w, fin * w, y, y + 0.018 * h) if s > 0 else (-0.88 * w, (fin - 1.02) * w, y, y + 0.018 * h))
    for couleur, blocs in encre.items():
        bm = bmesh.new()
        for x0, x1, y0, y1 in blocs:
            xs = [x0 + (x1 - x0) * i / 3 for i in range(4)]
            for a, b in zip(xs, xs[1:]):
                bm.faces.new([bm.verts.new((x, y, z(x) + 0.0005)) for x, y in ((a, y0), (b, y0), (b, y1), (a, y1))])
        k.add(bm, "lib_paper", color=couleur)


def rameau(vert, axe, taille, tons, debut=0.2, penche=(8, 42), fin=0.5):
    """Eucalyptus d'une couleur libre : feuilles rondes par paires croisées, plus petites au bout ; tons = deux limbes et le cœur ; penche = angle des feuilles."""
    rng, n = vert.k.rng, len(axe) - 1
    cap0 = rng.uniform(0, 90)
    for i in range(int(debut * n), n + 1):
        t = (i / n - debut) / (1 - debut)
        for s in (-1, 1):
            vert.eventail(axe[i], cap0 + 90 * (i % 2) + 90 * s + rng.uniform(-16, 16), rng.uniform(*penche), taille * (1 - fin * t) * rng.uniform(0.88, 1.12), ROND,
                          tons[0] if i % 3 else tons[1], tons[2], tombe=0.3, creux=0.3, centre=(0.45, 0))


# --------------------------------------------------------------------------- meubles d'appoint

@piece("colonne_salle_de_bains", "Colonne cannelée à niches", "bathroom", "bath_accessory", styles=["contemporain", "scandinave", "japandi"], variants=FACADES,
       tags=["salle de bain", "colonne", "meuble haut", "rangement", "niches", "cannelé", "serviettes", "armoire étroite"])
def colonne_salle_de_bains(k):
    c, b, w, d, h, z0, e = "tint_lacquer", "lib_oak", 0.35, 0.32, 1.75, 0.09, 0.018
    zp, zn, xi, av = 0.79, 0.94, w / 2 - e, -d / 2             # haut de la porte, bas des niches, intérieur, façade
    for s in (-1, 1):
        k.box((e, d, h - z0 - e - 0.0003), (s * (w - e) / 2, 0, z0), c, r=0.0018, seg=2)
        k.box((0.004, d - 0.012, h - zn - 2 * e), (s * (xi - 0.002), 0.003, zn + e), b, r=0, grain=2)
        for y in (-1, 1):
            k.lathe([(0, 0), (0.0125, 0), (0.0135, 0.0015), (0.0135, 0.012), (0.0095, 0.016), (0.0095, z0 - 0.006), (0.02, z0 - 0.0035), (0.02, z0), (0, z0)], (s * (w / 2 - 0.035), y * (d / 2 - 0.04), 0), "lib_brass", seg=12)
    k.box((w, d, e), (0, 0, h - e), c, r=0.002)
    k.box((2 * xi, d - 0.004, e), (0, 0.001, z0), c, r=0.001, seg=1)
    k.box((2 * xi, 0.005, zn - z0 - e), (0, d / 2 - 0.009, z0 + e), c, r=0)
    k.box((2 * xi, 0.005, h - zn - 2 * e), (0, d / 2 - 0.011, zn + e), b, r=0, grain=2)
    lattes(k, -xi + 0.0025, xi - 0.0025, z0 + e + 0.0025, zp, av + 0.002, c, pas=0.0194, creux=0.0045, ep=0.018, jour=0.3)
    k.front(2 * xi - 0.005, zn - zp - 0.005, (0, av + 0.002, zp + 0.0025), c, t=0.018)
    k.handle((xi - 0.03, av + 0.003, zp - 0.13), "lib_brass", length=0.13, vertical=True, r=0.0042, stand=0.022)
    k.handle((0, av + 0.002, (zp + zn) / 2), "lib_brass", length=0.11, r=0.0042, stand=0.022)
    pas = (h - zn - e) / 3
    for i in range(3):
        k.box((2 * xi - 0.0085, d - 0.022, e), (0, 0.0045, zn + pas * i + 0.0003), b, r=0.0015, seg=1, grain=0)
    z = [zn + pas * i + e for i in range(3)]
    for i, (coul, lg) in enumerate((("#f3eee3", 0.262), ("#cdbb9d", 0.258), ("#a9b39c", 0.25))):
        serviette_pliee(k, lg, 0.235, 0.056, (0.003 * (-1) ** i, 0.002, z[0] + 0.0565 * i), "lib_terry", coul, nx=3, rot=1.3 * (-1) ** i)
    panier(k, (0, 0.004, z[1]), 0.262, 0.215, 0.12, coin=0.045, anses=False)
    for x, y, r, coul in ((-0.066, 0.012, 0.054, "#f3eee3"), (0.05, -0.028, 0.052, "#c98f72"), (0.048, 0.066, 0.044, "#e3d6bf")):
        serviette_roulee(k, (x, y, z[1] + 0.012), r, 0.165, (0, 0, 900 * x), coul, n=18)
    pompe(k, (-0.092, 0.0, z[2]), 0.15, 0.031, "lib_accent", "lib_brass", "#b5876a", cap=24)
    flacon(k, (-0.02, 0.045, z[2]), 0.155, 0.027, "#e8dfce", teinte="#4d4a45")
    flacon(k, (0.04, -0.015, z[2]), 0.1, 0.0255, "#93a08c")
    k.cyl(0.032, 0.032, 0.036, (0.1, 0.03, z[2]), "lib_accent", seg=24, color="#efe9dc")
    k.cyl(0.0328, 0.0328, 0.012, (0.1, 0.03, z[2] + 0.0365), b, seg=24)
    k.surface(h)


@piece("etagere_bambou", "Étagère en bambou", "bathroom", "bath_accessory", styles=["japandi", "scandinave", "bord-de-mer"], variants=BAMBOUS,
       tags=["salle de bain", "étagère", "bambou", "bois", "rangement", "serviettes", "claire-voie", "trois niveaux"])
def etagere_bambou(k):
    b, L = "tint_oak", 0.48
    niveaux = (0.135, 0.42, 0.705)
    ligne = arceau(0.139, 0.853, 0.075, 6, pied=0.012)
    for s in (-1, 1):
        x = s * (L / 2 - 0.0095)
        k.sweep([(x, y, z) for y, z in ligne], (0.023, 0.019), b, up=(1, 0, 0), corner=0.006, tip=0.0025, n=1)
        for z in niveaux:                                    # traverse sous les lattes, barreau de garde au-dessus
            k.box((0.017, 0.266, 0.02), (x - s * 0.0182, 0, z - 0.0295), b, r=0.003, seg=1, grain=1)
            k.tube([(x, -0.141, z + 0.058), (x, 0.141, z + 0.058)], 0.0058, b, seg=8)
        pastilles(k, [(-s * (z - 0.02), c * (0.139 + 0.012 * (1 - (z - 0.02) / 0.778))) for z in niveaux for c in (-1, 1)], 0.0036, "lib_accent", (x + s * 0.0098, 0, 0), (0, s * 90, 0), "#8d6f45", 8)   # têtes de vis
    for z in niveaux:
        for i in range(5):
            k.box((L - 0.041, 0.0475, 0.0095), (0, -0.1085 + 0.05425 * i, z - 0.0095), b, r=0.0022, seg=1, grain=0)
    z1, z2, z3 = niveaux
    panier(k, (-0.075, 0.0, z1), 0.25, 0.22, 0.15, coin=0.06, anses=False)
    for x, y, r, coul in ((-0.132, 0.02, 0.055, "#f3eee3"), (-0.022, -0.012, 0.053, "#a9b39c")):
        serviette_roulee(k, (x, y, z1 + 0.014), r, 0.185, (0, 0, 700 * x), coul, n=15)
    for x, y, z in ((0.135, -0.025, 0), (0.131, -0.021, 0.0985)):
        papier(k, (x, y, z1 + z), coeur=b)
    for i, (coul, lg) in enumerate((("#c9b597", 0.27), ("#f3eee3", 0.262))):
        serviette_pliee(k, lg, 0.23, 0.066, (-0.07 + 0.003 * (-1) ** i, 0.002, z2 + 0.0665 * i), "lib_terry", coul, nx=3, rot=1.2 * (-1) ** i)
    pompe(k, (0.125, -0.035, z2), 0.155, 0.033, "lib_accent", "lib_accent", "#5e6b5c", cap=-22)
    flacon(k, (0.15, 0.06, z2), 0.18, 0.029, "#e9dfcb", teinte="#c7a273")
    pot_feuillu(k, (-0.125, 0.0, z3), 0.056, 0.092, "#efe7d8", n=14, long=0.11)
    k.loft([at_z(ellipse(a, q, 18), z3 + zz) for a, q, zz in ((0.07, 0.05, 0), (0.1, 0.074, 0.006), (0.116, 0.088, 0.017), (0.113, 0.085, 0.0175), (0.094, 0.068, 0.008), (0.06, 0.04, 0.005))], "lib_accent", color="#f4f1ea")
    savonnette(k, (0.0, 0.0, z3 + 0.0062), 8, "#d9c39a")
    k.cyl(0.034, 0.034, 0.05, (0.135, 0.02, z3), "lib_accent", seg=20, color="#c08f74")
    k.cyl(0.0348, 0.0348, 0.011, (0.135, 0.02, z3 + 0.0505), b, seg=20)
    k.surface(z3)


@piece("echelle_serviettes", "Échelle à serviettes", "bathroom", "bath_accessory", styles=["scandinave", "japandi", "bord-de-mer"], variants=BOIS,
       tags=["salle de bain", "échelle", "porte-serviettes", "serviettes", "bois", "appuyée au mur", "chambre", "plaid"])
def echelle_serviettes(k):
    b, L, h, a = "tint_oak", 0.47, 1.8, math.radians(9.5)
    axe = Vector((0, math.sin(a), math.cos(a)))              # direction des montants : le haut va vers le mur
    for s in (-1, 1):
        x = s * (L / 2 - 0.0125)
        o = k.sweep([(x, 0, 0), tuple(Vector((x, 0, 0)) + axe * (h / math.cos(a)))], (0.042, 0.025), b, up=(1, 0, 0), corner=0.009, tip=0.008, n=3)
        for v in o.data.vertices:                            # pied coupé à plat sur le sol
            t = v.co.dot(axe)
            if t < 0.02:
                v.co += axe * (0.005 + t - v.co.z) / axe.z
        k.box((0.022, 0.039, 0.0052), (x, 0.0015, 0), "lib_rubber", r=0.001, seg=1)
    pas = [axe * t for t in (0.3, 0.635, 0.97, 1.305, 1.64)]
    for p in pas:                                            # barreaux tournés, tenons traversants
        k.tube([(-L / 2 - 0.0022, p.y, p.z), (L / 2 + 0.0022, p.y, p.z)], 0.0128, b, seg=14)
    r = 0.0128 + 0.0008
    for haut, bas, lg, x, av, ar, ep, coul, bandes in (
            (4, 3, 0.36, 0.0, 0.26, 0.42, 0.0085, "#f3eee3", ((0.05, 0.06, RAYURE), (0.072, 0.096, RAYURE), (0.108, 0.118, RAYURE))),
            (2, 1, 0.3, -0.035, 0.1, 0.3, 0.0075, "#9fac93", ((0.04, 0.047, "#e9e4d2"), (0.057, 0.064, "#e9e4d2")))):
        (yh, zh), (yb, zb), q = (pas[haut].y, pas[haut].z), (pas[bas].y, pas[bas].z), r + ep
        ligne = [(yb - q, zb - av), (yb - q, zb - 0.004), (yb - q * 0.96, zb + 0.012)] + sur_barre(yh, zh, q, 170, 0) + [(yh + q, zh - ar)]
        linge(k, lg, ligne, "lib_terry", x, ep, 0.0065, coul, nx=12, bands=bandes, appuis=(1, 6))


@piece("tabouret_bain", "Tabouret de bain garni", "bathroom", "bath_accessory", styles=["japandi", "scandinave", "bord-de-mer"], variants=[BAMBOUS[0], *BOIS[1:]],
       tags=["salle de bain", "tabouret", "bois", "bambou", "baignoire", "douche", "serviette", "bout de baignoire"])
def tabouret_bain(k):
    b, w, d, h = "tint_oak", 0.42, 0.3, 0.45
    k.holes(rounded_rect(w, d, 0.055, 7), [rounded_rect(w - 0.086, d - 0.086, 0.014, 3)], 0.027, (0, 0, h - 0.027), b, r=0.004, seg=2)
    for i in range(4):
        k.box((w - 0.089, 0.0468, 0.018), (0, -0.0783 + 0.0522 * i, h - 0.0205), b, r=0.003, seg=1, grain=0)
    for x in (-0.115, 0.115):
        k.box((0.032, d - 0.05, 0.016), (x, 0, h - 0.0368), b, r=0.002, seg=1, grain=1)
    pieds(k, (-0.155, 0.155), (-0.1, 0.1), h - 0.036, b, 0.0175, 0.0122, 0.026, seg=14)
    zb = 0.155
    f = 0.026 * (1 - zb / (h - 0.036))
    for s in (-1, 1):
        k.tube([(s * (0.155 + f), -0.1 - f, zb), (s * (0.155 + f), 0.1 + f, zb)], 0.0095, b, seg=10)
    for i in range(4):                                       # tablette basse à claire-voie, posée sur les deux traverses
        k.box((2 * (0.155 + f) + 0.022, 0.036, 0.0095), (0, -0.0705 + 0.047 * i, zb + 0.0088), b, r=0.0022, seg=1, grain=0)
    serviette_roulee(k, (-0.125, 0.0, zb + 0.0183 + 0.052), 0.052, 0.25, (0, 90, 0), "#a9b39c", n=30)
    for i, (coul, lg, p) in enumerate((("#f3eee3", 0.235, 0.215), ("#d8c4a5", 0.2, 0.17))):
        serviette_pliee(k, lg, p, (0.052, 0.036)[i], (-0.055, 0.012, h + 0.0525 * i), "lib_terry", coul, nx=4, rot=(4, -3)[i])
    pompe(k, (0.13, -0.03, h), 0.155, 0.033, cap=-24)
    savonnette(k, (-0.052, 0.012, h + 0.089), 20, "#e7dcc3")
    k.surface(h)


# Murale mais posée au sol : deux meubles « floor » se bloquent, elle ne pourrait jamais enjamber un WC.
@piece("pont_wc", "Étagère au-dessus des WC", "bathroom", "bath_accessory", mount="wall", mount_height=0, styles=["contemporain", "industriel", "scandinave"],
       variants=[("noir", "Noir", "#2a2b2d"), ("blanc", "Blanc", "#efede7"), ("sauge", "Vert sauge", "#95a28c"), ("sable", "Sable", "#cdbb9f")],
       tags=["wc", "toilettes", "salle de bain", "étagère", "rangement", "gain de place", "papier toilette", "métal"])
def pont_wc(k):
    c, b, w, p, h, r = "tint_lacquer", "lib_oak", 0.65, 0.25, 1.70, 0.0105
    xm, ym, niveaux = w / 2 - 0.0135, p / 2 - 0.0135, (0.97, 1.265, 1.56)
    ligne = arceau(ym, h - r, 0.055, 6)
    for s in (-1, 1):
        k.tube([(s * xm, y, max(z, 0.004)) for y, z in ligne], r, c, seg=10)
        for y in (-ym, ym):
            k.cyl(0.0135, 0.0125, 0.016, (s * xm, y, 0), c, seg=10)
        for z in niveaux:
            k.tube([(s * xm, -ym, z + 0.05), (s * xm, ym, z + 0.05)], 0.0052, c, seg=8)
    for z in niveaux:
        for y in (-ym, ym):
            k.tube([(-xm, y, z - 0.0255), (xm, y, z - 0.0255)], 0.0072, c, seg=8)
        k.tube([(-xm, ym, z + 0.05), (xm, ym, z + 0.05)], 0.0052, c, seg=8)
        k.box((2 * (xm - r) - 0.005, p - 0.012, 0.018), (0, 0, z - 0.018), b, r=0.002, seg=1, grain=0)
    z1, z2, z3 = niveaux
    panier(k, (-0.14, 0.0, z1), 0.27, 0.19, 0.105, coin=0.045)
    for x, y in ((-0.198, 0.004), (-0.09, 0.0)):
        papier(k, (x, y, z1 + 0.012), h=0.1, coeur=b)
    papier(k, (-0.143, 0.047, z1 + 0.1615), rot=(90, 0, 0), coeur=b)
    for i, (coul, lg) in enumerate((("#f3eee3", 0.225), ("#b7a88f", 0.22), ("#f3eee3", 0.216))):
        serviette_pliee(k, lg, 0.185, 0.05, (0.158 + 0.003 * (-1) ** i, 0.002, z1 + 0.0505 * i), "lib_terry", coul, nx=3, rot=1.5 * (-1) ** i)
    for x, coul in ((-0.215, "#f3eee3"), (-0.11, "#c98f72")):
        serviette_roulee(k, (x, 0.088, z2 + 0.05), 0.05, 0.18, (90, 0, 0), coul, n=15)
    serviette_roulee(k, (-0.163, 0.086, z2 + 0.1355), 0.05, 0.176, (90, 40, 0), "#dccdb2", n=15)
    flacon(k, (0.075, 0.02, z2), 0.17, 0.03, "#8d9b87", "lib_paper", "lib_paper", "#efe9dc")
    k.lathe([(0, 0), (0.036, 0), (0.0385, 0.002), (0.0385, 0.076), (0.036, 0.0775), (0.0352, 0.066), (0, 0.065)], (0.17, -0.015, z2), "lib_paper", 18, color="#d6b48f")
    k.tube([(0.17, -0.015, z2 + 0.064), (0.171, -0.015, z2 + 0.074)], 0.001, "lib_paper", seg=5, color="#3a322c")
    cache_pot(k, (-0.17, 0.0, z3), 0.064, 0.112, "lib_paper", "#e4d8c4", 20, terre="lib_paper")
    retombante(k, (-0.17, 0.0, z3 + 0.1), 6, 0.25, "lib_leaf", 0.05, bord=-p / 2 + 0.004, taille=0.064)
    boite(k, (0.15, 0.0, z3), 0.24, 0.18, 0.1, "#b9a68a", etiquette=False)
    k.group(0, (0, -p / 2, 0))                               # dos au mur
    k.surface(z3)


# --------------------------------------------------------------------------- au mur

@piece("etagere_angle_douche", "Étagère d'angle de douche", "bathroom", "bath_accessory", mount="wall", mount_height=1.1, styles=["contemporain", "industriel"], variants=FERS,
       tags=["salle de bain", "douche", "étagère", "angle", "shampoing", "savon", "métal", "mur"])
def etagere_angle_douche(k):
    m, R, x0, niveaux = "tint_metal_black", 0.232, -0.12, (0.066, 0.286)
    arc = [(R * math.cos(t), R * math.sin(t)) for t in (math.radians(-86 + 82 * i / 14) for i in range(15))]
    contour = [(0.004, -0.004), (0.004, arc[0][1]), *arc[1:-1], (arc[-1][0], -0.004)]
    fentes = []
    for t in (0.072, 0.1, 0.128, 0.156, 0.184):              # fentes d'écoulement, en biais dans l'angle
        q = min(t - 0.022, math.sqrt((R - 0.02) ** 2 - t * t))
        u, v = Vector((math.sqrt(0.5), math.sqrt(0.5))), Vector((math.sqrt(0.5), -math.sqrt(0.5))) * t
        n = Vector((-u.y, u.x)) * 0.0045
        fentes.append([tuple(v + g) for g in (-u * q - n, u * q - n, u * (q + 0.004), u * q + n, -u * q + n, -u * (q + 0.004))])
    for z in niveaux:
        k.holes(contour, fentes, 0.0026, (x0, 0, z - 0.0026), m, r=0)
        k.tube([(x0 + x, y, z - 0.001) for x, y in contour], 0.0036, m, seg=6, closed=True)
        k.tube([(x0 + x, y, z + 0.044) for x, y in arc], 0.0036, m, seg=6)
        for i in (4, 10):
            k.tube([(x0 + arc[i][0], arc[i][1], z - 0.001), (x0 + arc[i][0], arc[i][1], z + 0.044)], 0.0028, m, seg=6)
    for x, y in ((0.0085, -0.0085), (R - 0.006, -0.0085), (0.0085, -R + 0.006)):
        k.tube([(x0 + x, y, 0.036), (x0 + x, y, 0.392)], 0.0046, m, seg=8)
        k.sphere(0.0066, (x0 + x, y, 0.388), m, sub=1)
    for z in (0.11, 0.35):                                   # platines vissées sur les deux murs, reliées à la tige de l'angle
        k.cyl(0.0155, 0.0145, 0.0052, (x0 + 0.1, 0, z), m, seg=16, rot=(90, 0, 0))
        k.cyl(0.0155, 0.0145, 0.0052, (x0, -0.1, z), m, seg=16, rot=(0, 90, 0))
        k.tube([(x0 + 0.1, -0.003, z), (x0 + 0.1, -0.0085, z), (x0 + 0.0085, -0.0085, z), (x0 + 0.0085, -0.1, z), (x0 + 0.003, -0.1, z)], 0.003, m, seg=6)
    for i in (5, 11):                                        # crochets sous le premier niveau
        (x, y), q = arc[i], Vector((*arc[i], 0)).normalized()
        k.tube([Vector((x0 + x, y, niveaux[0] - 0.003)) + q * a + Vector((0, 0, c)) for a, c in ((0, 0), (0.001, -0.016), (0.008, -0.026), (0.018, -0.022), (0.02, -0.012))], 0.0024, m, seg=6, smooth=0.007)
    bas, haut = niveaux
    pompe(k, (x0 + 0.062, -0.13, bas), 0.17, 0.033, "lib_accent", "lib_accent", "#b9785a", cap=30)
    flacon(k, (x0 + 0.135, -0.06, bas), 0.19, 0.031, "#e5dac6", teinte="#6d7a6b")
    flacon(k, (x0 + 0.06, -0.055, bas), 0.15, 0.028, "#7f9184")
    savonnette(k, (x0 + 0.062, -0.125, haut), 62, "#dccb9f")
    flacon(k, (x0 + 0.14, -0.05, haut), 0.085, 0.024, "#f2ede2", teinte="#c7a273")
    k.cyl(0.03, 0.03, 0.04, (x0 + 0.07, -0.052, haut), "lib_accent", seg=22, color="#d6c1a0")
    k.cyl(0.0308, 0.0308, 0.012, (x0 + 0.07, -0.052, haut + 0.0405), "lib_accent", seg=22, color="#4c4a46")
    x, y = arc[5]                                            # fleur de douche pendue au crochet
    p = Vector((x0 + x, y, 0)) * 1.0 + Vector((*arc[5], 0)).normalized() * 0.014
    k.strands([[(p.x - 0.001, p.y, 0.04), (p.x - 0.004, p.y, 0.012), (p.x, p.y, -0.018)], [(p.x + 0.001, p.y, 0.04), (p.x + 0.004, p.y, 0.012), (p.x, p.y, -0.018)]], 0.0012, "lib_accent", 4, "#e6d3c6")
    fleur_douche(k, (p.x, p.y, -0.062), 0.046, "#e0b9aa")
    k.surface(haut)


@piece("porte_savon_mural", "Porte-savon mural", "bathroom", "bath_accessory", mount="wall", mount_height=1.0, styles=["classique", "retro", "contemporain"], variants=METAUX,
       tags=["salle de bain", "porte-savon", "savon", "lavabo", "douche", "laiton", "porcelaine", "mur"])
def porte_savon_mural(k):
    m, y = "tint_brass", -0.082
    k.lathe([(0, 0), (0.0265, 0), (0.0275, 0.0015), (0.0275, 0.0045), (0.024, 0.0078), (0.0135, 0.0102), (0.0098, 0.014), (0.0085, 0.02), (0, 0.02)], (0, 0, 0), m, seg=36, rot=(90, 0, 0))
    k.tube([(0, -0.012, 0), (0, y + 0.049, 0)], 0.0062, m, seg=14)
    k.sphere(0.0088, (0, y + 0.047, -0.0088), m, sub=2)
    k.tube([(px, py + y, 0) for px, py in ellipse(0.128, 0.096, 44)], 0.0042, m, seg=10, closed=True)
    k.loft([at_z(ellipse(a, q, 40), z) for a, q, z in ((0.05, 0.03, -0.0148), (0.078, 0.052, -0.013), (0.106, 0.076, -0.0062), (0.126, 0.094, 0.0045), (0.1395, 0.1075, 0.0118), (0.1405, 0.1085, 0.0134), (0.138, 0.106, 0.0142),
                                                        (0.128, 0.096, 0.0088), (0.108, 0.078, -0.0012), (0.08, 0.054, -0.0072), (0.046, 0.028, -0.0088))], "lib_ceramic", (0, y, 0), soft=True)
    for x in (-0.026, 0, 0.026):                             # côtes qui tiennent le savon au sec
        k.box((0.0055, 0.05, 0.005), (x, y, -0.0092), "lib_ceramic", r=0.0024, seg=2)
    savon(k, (0.002, y + 0.001, -0.0046), 0.088, 0.057, 0.028, 7, "#d6c58f")


@piece("barre_serviette_mur", "Barre en bois et fouta", "bathroom", "bath_accessory", mount="wall", mount_height=0.75, styles=["scandinave", "bord-de-mer", "mediterraneen", "japandi"], variants=LINGE,
       tags=["salle de bain", "barre", "porte-serviettes", "serviette", "fouta", "franges", "bois", "cuir", "mur"])
def barre_serviette_mur(k):
    b, L, r, y, z, fin = "lib_oak", 0.62, 0.0135, -0.046, 0.64, 0.0035
    tourne(k, [(0, 0), (r - 0.003, 0), (r - 0.0008, 0.001), (r, 0.0032), (r, L - 0.0032), (r - 0.0008, L - 0.001), (r - 0.003, L), (0, L)], (-L / 2, y, z), b, 20, (0, 90, 0))
    q = r + 0.0014
    boucle = [(-0.0046, z + 0.082), (-0.0058, z + 0.056), (-0.0225, z + 0.028), (y - q * 0.94, z + 0.006)] + sur_barre(y, z, q, 180, 360, 8) + [(y + q * 0.92, z + 0.008), (-0.0042, z + 0.05), (-0.0015, z + 0.066), (-0.0015, z + 0.082)]
    for x in (-0.262, 0.262):                                # lanière de cuir, vis en laiton
        k.sweep([(x, py, pz) for py, pz in boucle], (0.0028, 0.024), "lib_leather", up=(1, 0, 0), corner=0.0009, tip=0.0006, n=1)
        k.lathe([(0, 0), (0.0078, 0), (0.0078, 0.0016), (0.0062, 0.0032), (0, 0.0038)], (x, -0.0058, z + 0.071), "lib_brass", 18, rot=(90, 0, 0))
        k.box((0.0105, 0.0008, 0.0014), (x, -0.0096, z + 0.0703), "lib_accent", r=0, rot=(0, 35, 0), color="#6d5228")
    t = r + 0.001 + fin
    ligne = [(y - t, 0.075)] + sur_barre(y, z, t) + [(y + t, 0.16)]
    motif = ((0.022, 0.028, 1), (0.036, 0.05, 1), (0.058, 0.064, 1), (0.13, 0.136, 1), (0.144, 0.158, 1), (0.166, 0.172, 1))
    bords = linge(k, 0.41, ligne, "tint_linen", 0.0, fin, 0.0075, nx=18, bands=[(a0, a1, "#aeb4ae") for a0, a1, _ in motif], appuis=(4,), pas=0.05)
    for bord, n in zip(bords, (30, 22)):
        franges_linge(k, bord, 0.066, 0.0019, "tint_linen", n)


@piece("peignoir_patere", "Peignoir sur patère", "bathroom", "bath_accessory", mount="wall", mount_height=0.55, styles=["classique", "scandinave", "contemporain"], variants=LINGE,
       tags=["salle de bain", "peignoir", "éponge", "patère", "crochet", "vêtement", "mur", "chambre"], budget=7000)
def peignoir_patere(k):
    mat, creux, long, ampleur, graine, z0, taille, ouv = "tint_terry", "#c9c2b6", 1.12, 0.93, 2.6, 1.16, 0.53, 0.4
    P0 = coupe((0, -0.002, z0), long, ampleur, graine)

    def P(d, g, e=0.0):                                      # serré par la ceinture, godets au-dessous
        p, s = P0(d, g, e), 0.17 * math.exp(-((d - taille) / 0.085) ** 2)
        p.x *= 1 - s
        if p.y < -0.02:
            p.y = -0.02 + (p.y + 0.02) * (1 - 0.8 * s)
        return p

    def largeur(d):                                          # demi-ouverture du décolleté, en degrés
        return 1 + 40 * max(0.0, 1 - d / ouv) ** 0.85

    def rang(d, e=0.0):
        g0, g1, dessus = (-104, 292, 0.009) if d >= ouv else (largeur(d) - 90, 270 - largeur(d), 0)
        degs = [g0 - g0 * i / 13 for i in range(13)] + [180 * i / 7 for i in range(7)] + [180 + (g1 - 180) * i / 13 for i in range(14)]
        return [P(d, g, e + dessus * doux((g - 236) / 26)) for g in degs] + [P(d, g1 - 3.5, e + (0.001 if dessus else -0.003))]
    bas = [long - 0.002, 1.01, 0.89, 0.77, 0.67, 0.6, taille, 0.46, ouv + 0.012]
    k.loft([rang(long - 0.05, -0.013), rang(long + 0.001, -0.006)] + [rang(d) for d in bas] + [rang(d) for d in (ouv - 0.012, 0.33, 0.26, 0.2, 0.15, 0.108, 0.07, 0.038, 0.012, 0)], mat, caps=(False, False), closed=False, soft=True)
    k.loft([rang(long - 0.048, -0.012)[:-1], [P(long - 0.048, 90, -0.05) + Vector((0, -0.02, 0.01))]], mat, caps=(False, False), flip=True, color=creux)
    k.loft([[P(d, g, -0.005) for g in range(-32, 213, 24)] for d in (0, 0.035, 0.08, 0.14, 0.21, 0.29, 0.37, ouv + 0.05)], mat, caps=(False, False), closed=False, color=creux, soft=True)
    k.loft([[P(ouv + 0.05, 30 * i - 90, -0.014) for i in range(12)], [P(ouv + 0.05, 90, -0.06)]], mat, caps=(False, False), color=creux)
    for s in (-1, 1):                                        # col châle : une bande épaisse, roulée, du cou à la ceinture
        lignes = [(0.0, 30), (0.035, 33), (0.075, 35), (0.115, 32), (0.17, 27), (0.24, 23), (0.32, 19), (ouv, 15), (0.45, 13), (0.5, 12)]
        k.sheet([[P(d, 270 + s * (largeur(d) - 1.5 + l * u), 0.006 + 0.016 * math.sin(math.pi * (0.12 + 0.76 * u)) + (0.01 if s > 0 else 0.0) * doux((d - ouv + 0.1) / 0.1)) for u in (0, 0.2, 0.5, 0.8, 1)] for d, l in lignes],
                mat, thick=0.008, flip=s > 0, soft=True)
        k.sheet([[P(d, 270 + s * g, e) for g in (34, 42, 50, 58, 66)] for d, e in ((0.8, 0.0065), (0.72, 0.0095), (0.655, 0.0095), (0.652, 0.0125), (0.622, 0.0125))][::-1], mat, thick=0.006, flip=s > 0, soft=True)   # poche plaquée, ourlet
        manche_pendue(k, (0, -0.002, z0), s, ampleur, 0.54, graine, mat, None, creux)
        k.loft([[(s * 0.1995 * ampleur + (0.0445 + e) * math.cos(t), -0.092 + (0.0375 + e) * math.sin(t), z0 - d) for t in (math.tau * i / 14 for i in range(14))] for d, e in ((0.546, 0.0), (0.545, 0.0095), (0.51, 0.011), (0.472, 0.0095), (0.47, 0.001))],
               mat, caps=(False, False), soft=True)          # revers de manche
    degs = [-50 + 280 * i / 16 for i in range(17)]
    k.loft([[P(d + 0.012 * doux((abs(g - 90) - 75) / 60) * (d > 0.03), g, e) for g in degs] for d, e in ((0.074, 0.013), (0.06, 0.02), (0.03, 0.0215), (0.0, 0.019), (-0.022, 0.011), (-0.028, 0.0), (-0.018, -0.008), (0.05, -0.012))],
           mat, caps=(False, False), closed=False, soft=True)
    tour = [12 * i - 90 for i in range(30)]                  # ceinture nouée devant, deux pans
    k.loft([[P(d, g, e) for g in tour] for d, e in ((taille + 0.021, 0.004), (taille + 0.0205, 0.014), (taille + 0.007, 0.018), (taille - 0.007, 0.018), (taille - 0.0205, 0.014), (taille - 0.021, 0.004))], mat, caps=(False, False), color="#eee9df", soft=True)
    noeud = P(taille, 262, 0.02)
    for cap, lg, da in ((-12, 0.3, -7), (13, 0.36, 9)):
        rangs = []
        for i in range(8):
            d = taille + 0.006 + lg * i / 7
            c = P(d, 262 + da * (i / 7) ** 0.7 + 1.5 * math.sin(i * 1.3 + cap), 0.022 + 0.003 * math.sin(i * 1.7 + cap))
            demi = 0.0115 + 0.0085 * min(1, i / 2)
            rangs.append([(c.x - demi, c.y + 0.002, c.z), (c.x, c.y - 0.003, c.z), (c.x + demi, c.y + 0.002, c.z)])
        k.sheet(rangs[::-1], mat, thick=0.006, color="#eee9df", soft=True)
    n = k.cushion(0.046, 0.032, 0.046, (noeud.x, noeud.y - 0.003, noeud.z - 0.024), mat, r=0.0155, crown=0.0, res=0.03, rot=(0, 14, 0), color="#eee9df")
    k.rumple(n, 0.004, 0.022)
    patere(k, 0, 0, z0 - 0.034, "lib_brass")


@piece("plante_douche", "Bouquet d'eucalyptus de douche", "bathroom", "bath_accessory", mount="wall", mount_height=1.45, styles=["japandi", "scandinave", "mediterraneen", "bord-de-mer"], variants=FEUILLES,
       tags=["salle de bain", "douche", "eucalyptus", "plante", "bouquet", "feuillage", "suspendu", "spa", "mur"])
def plante_douche(k):
    zt, yt = 0.5, -0.046
    k.lathe([(0, 0), (0.0145, 0), (0.0155, 0.0015), (0.0155, 0.004), (0.012, 0.0062), (0.0058, 0.0076), (0.0052, 0.03), (0.0088, 0.0345), (0.0092, 0.0395), (0.006, 0.0425), (0, 0.043)], (0, 0, zt + 0.155), "lib_brass", 20, rot=(90, 0, 0))
    vert, axes = Feuillage(k), []
    tons = ("#d9ded9", "#ffffff", "#ffffff")
    for i, (dx, dy, lg) in enumerate(((0.0, -0.075, 0.47), (-0.075, -0.03, 0.44), (0.08, -0.035, 0.42), (-0.145, -0.05, 0.36), (0.15, -0.045, 0.37), (-0.04, -0.12, 0.39), (0.055, -0.115, 0.36), (-0.105, -0.1, 0.29), (0.11, -0.1, 0.3))):
        a = OR * i
        p = Vector((0.0085 * math.cos(a), yt + 0.0085 * math.sin(a), zt))
        q = Vector((-0.16 * dx, 0.1 * dy, k.rng.uniform(0.055, 0.085)))
        axe = smooth_path([p + q, p, p + Vector((0.32 * dx, 0.3 * dy, -0.45 * lg)), p + Vector((dx, dy, -lg))], 0.029)
        axes.append(axe)
        rameau(vert, axe, 0.05 - 0.001 * i, tons, 0.3, (-46, 6), 0.52)
    for v in vert.bm.verts:                                   # rien ne traverse le carrelage
        v.co.y = min(v.co.y, -0.0035)
    vert.poser(1.35, "tint_foliage")
    tiges(k, axes, (0.0024, 0.001), "#8a6b52", seg=5, saut=2, mat="lib_accent")
    for i in range(5):                                       # ficelle : tours serrés, boucle, nœud et deux bouts
        k.tube([(x, y + yt, zt - 0.012 + 0.0046 * i + 0.0012 * math.sin(3 * j)) for j, (x, y) in enumerate(ellipse(0.034, 0.032, 14))], 0.0023, "lib_jute", seg=5, closed=True)
    k.tube([(-0.006, yt - 0.013, zt + 0.008), (-0.017, yt - 0.012, zt + 0.06), (-0.0085, -0.03, zt + 0.15), (0.0, -0.026, zt + 0.1622), (0.0085, -0.03, zt + 0.15), (0.017, yt - 0.012, zt + 0.06), (0.006, yt - 0.013, zt + 0.008)], 0.0019, "lib_jute", seg=5, smooth=0.018)
    for s in (-1, 1):
        k.tube([(0, yt - 0.019, zt), (s * 0.02, yt - 0.026, zt + 0.012), (s * 0.034, yt - 0.024, zt + 0.002), (s * 0.022, yt - 0.022, zt - 0.007), (0, yt - 0.019, zt - 0.001)], 0.0018, "lib_jute", seg=5, smooth=0.01)
        k.tube([(0, yt - 0.02, zt), (s * 0.012, yt - 0.03, zt - 0.03), (s * 0.017, yt - 0.034, zt - 0.072)], 0.0018, "lib_jute", seg=5, smooth=0.02)


# --------------------------------------------------------------------------- à poser

@piece("plateau_baignoire", "Pont de baignoire", "bathroom", "bath_accessory", mount="surface", styles=["japandi", "scandinave", "classique"], variants=[BAMBOUS[0], *BOIS[1:]],
       tags=["salle de bain", "baignoire", "plateau", "pont", "bois", "livre", "bougie", "verre", "détente"])
def plateau_baignoire(k):
    b, w, d, z = "tint_oak", 0.75, 0.21, 0.004
    poignees = [[(x + s * 0.338, y) for x, y in rounded_rect(0.024, 0.1, 0.0118, 4)] for s in (-1, 1)]
    fentes = [[(x + 0.2, y - 0.06 + 0.024 * i) for x, y in rounded_rect(0.13, 0.0095, 0.0046, 2)] for i in range(6)]
    k.holes(rounded_rect(w, d, 0.034, 6), [*poignees, *fentes], 0.017, (0, 0, z), b, r=0.003, seg=2)
    for x in (-0.362, -0.31, 0.31, 0.362):                   # patins minces de part et d'autre des poignées : le pont touche le rebord, il ne flotte pas au-dessus
        k.box((0.014, 0.16, z + 0.0005), (x, 0, 0), "lib_metal_black", r=0.0012, seg=1)
    zp = z + 0.017
    debut = len(k.parts)
    livre_ouvert(k, 0.112, 0.168)
    k.group(debut, (-0.055, 0.0, zp + 0.0835), (64, 0, 0))
    for x in (-0.115, 0.005):                                # chevalet en fil de métal
        k.tube([(x, -0.062, zp + 0.018), (x, -0.063, zp + 0.0045), (x, -0.052, zp + 0.0025), (x, 0.052, zp + 0.0025), (x, 0.05, zp + 0.02), (x, 0.028, zp + 0.13)], 0.0021, "lib_metal_black", seg=6, smooth=0.012)
    k.tube([(-0.115, 0.028, zp + 0.13), (0.005, 0.028, zp + 0.13)], 0.0021, "lib_metal_black", seg=6)
    k.tube([(-0.115, -0.063, zp + 0.0095), (0.005, -0.063, zp + 0.0095)], 0.0021, "lib_metal_black", seg=6)
    r = 0.036                                                # bougie dans son verre
    x, y = -0.24, 0.0
    k.lathe([(0, 0), (r - 0.002, 0), (r, 0.002), (r, 0.082), (r - 0.0022, 0.082), (r - 0.0024, 0.006), (0, 0.005)], (x, y, zp), "lib_glass", 28)
    k.lathe([(0, 0.0052), (r - 0.0028, 0.0052), (r - 0.0028, 0.055), (r * 0.5, 0.0532), (0, 0.0526)], (x, y, zp), "lib_wax", 24)
    flamme(k, x, y, zp + 0.0526)
    x, y = 0.205, 0.022                                      # verre à pied
    k.lathe([(0, 0.0004), (0.033, 0), (0.034, 0.0012), (0.02, 0.003), (0.0055, 0.0065), (0.0036, 0.016), (0.0036, 0.07), (0.0075, 0.078), (0.024, 0.09), (0.036, 0.11), (0.0385, 0.13), (0.0345, 0.162), (0.0333, 0.162), (0.0372, 0.13), (0.0345, 0.111),
             (0.022, 0.0925), (0, 0.082)], (x, y, zp), "lib_glass", 28)
    k.lathe([(0, 0.0835), (0.0212, 0.0938), (0.0338, 0.1118), (0.0354, 0.119), (0, 0.119)], (x, y, zp), "lib_paper", 24, color="#8a2f38")
    savon(k, (0.2, -0.058, zp), 0.072, 0.046, 0.022, 5, "#dccb9f", "lib_paper")
    k.surface(zp)


@piece("bougies_bain", "Bougies en pots", "bathroom", "bath_accessory", mount="surface", styles=["japandi", "scandinave", "mediterraneen", "classique"], variants=[GRES[2], GRES[0], GRES[1], GRES[3]],
       tags=["salle de bain", "bougies", "bougie parfumée", "pot", "grès", "détente", "chambre", "déco", "spa"])
def bougies_bain(k):
    k.loft([at_z(oval(a, q, 44, 2.5), z) for a, q, z in ((0.3, 0.142, 0), (0.306, 0.148, 0.002), (0.306, 0.148, 0.0105), (0.302, 0.144, 0.0125))], "lib_marble")
    zt = 0.0125

    def pot(x, y, r, h, meches, mat="tint_stoneware", pied=1.0, cire=0.72):
        """Pot à paroi épaisse rempli de cire ; pied = part du rayon en bas ; meches = décalages en x."""
        k.lathe([(0, 0), (r * pied - 0.003, 0), (r * pied, 0.003), (r * (0.35 + 0.65 * pied), h * 0.35), (r, h * 0.72), (r, h - 0.002), (r - 0.0014, h), (r - 0.0032, h - 0.001), (r - 0.0042, h * 0.7), (r - 0.005, h * (cire - 0.04)), (0, h * (cire - 0.05))], (x, y, zt), mat, 32)
        k.lathe([(r - 0.0042, h * cire + 0.0015), (r - 0.007, h * cire), (r * 0.4, h * cire - 0.0016), (0, h * cire - 0.0022)][::-1], (x, y, zt), "lib_wax", 28)
        for dx in meches:
            flamme(k, x + dx, y, zt + h * cire - 0.002)
    pot(-0.092, 0.012, 0.043, 0.102, (0,), cire=0.8)
    for z in (0.03, 0.0365, 0.043):                          # filets creusés dans le grès
        k.ring(0.0432, 0.0434, (-0.092, 0.012, zt + z), "tint_stoneware", 32)
    pot(0.016, -0.012, 0.056, 0.05, (-0.02, 0.02), pied=0.62, cire=0.74)
    r = 0.032                                                # pot de verre ambré
    k.lathe([(0, 0), (r - 0.002, 0), (r, 0.002), (r, 0.066), (r * 0.94, 0.072), (r * 0.94, 0.08), (r * 0.94 - 0.002, 0.08), (r * 0.94 - 0.002, 0.072), (r - 0.0022, 0.065), (r - 0.0024, 0.005), (0, 0.004)], (0.105, 0.02, zt), "lib_glass_amber", 28)
    k.lathe([(0, 0.0042), (r - 0.0028, 0.0042), (r - 0.0028, 0.048), (r * 0.4, 0.0464), (0, 0.046)], (0.105, 0.02, zt), "lib_wax", 24)
    flamme(k, 0.105, 0.02, zt + 0.046)
    for x, y, a, q, g, c in ((0.078, -0.04, 0.022, 0.017, 0.011, 20), (0.104, -0.036, 0.018, 0.014, 0.009, -30), (-0.034, 0.045, 0.02, 0.015, 0.01, 50)):
        g = k.sphere(1, (x, y, zt - 0.0008), "tint_stoneware", scale=(a / 2, q / 2, g / 2), sub=2, rot=(0, 0, c), color="#c9c4ba")
        k.rumple(g, 0.0006, 0.012)
    k.light((0, -0.13, 0.24), color="#ffc081", intensity=1.4, distance=2.6)


@piece("vase_eucalyptus", "Cruche et eucalyptus", "bathroom", "bath_accessory", mount="surface", styles=["mediterraneen", "japandi", "scandinave", "classique"], variants=[GRES[1], GRES[0], GRES[2], GRES[3]],
       tags=["salle de bain", "vase", "eucalyptus", "cruche", "grès", "branches", "feuillage", "plante", "déco", "chambre"])
def vase_eucalyptus(k):
    g = "tint_stoneware"
    profil = galbe([(0.05, 0), (0.058, 0.004), (0.082, 0.05), (0.094, 0.1), (0.088, 0.15), (0.062, 0.192), (0.04, 0.214), (0.0345, 0.236), (0.0365, 0.262), (0.045, 0.276)], 0.012)
    dedans = [(0.0432, 0.2775), (0.0405, 0.2755), (0.0322, 0.26), (0.0305, 0.236), (0.034, 0.214), (0, 0.2)]
    v = k.lathe([(0, 0.0015), (0.047, 0.0015), *profil, *dedans], (0, 0, 0), g, 36)
    for s in v.data.vertices:                                # bec pincé vers l'avant
        f = doux((s.co.z - 0.236) / 0.04) * max(0.0, -s.co.y / 0.045) ** 2
        s.co.y -= 0.017 * f
        s.co.x *= 1 - 0.28 * f
    k.sweep([(0, 0.033, 0.258), (0, 0.062, 0.272), (0, 0.098, 0.256), (0, 0.112, 0.212), (0, 0.103, 0.165), (0, 0.084, 0.136)], (0.0135, 0.021), g, up=(1, 0, 0), corner=0.006, scale=[(1.15, 1.2), (0.95, 1), (0.9, 0.9), (0.9, 0.9), (0.95, 1), (1.25, 1.3)], tip=0.001, smooth=0.016)
    for z in (0.112, 0.1185):                                # filets gravés à la main
        k.ring(0.0934, 0.0938, (0, 0, z), g, 36, color="#b9b2a6")
    vert, axes, haut = Feuillage(k), [], 0.24
    for i, (cap, long, ouvre) in enumerate(((-20, 0.46, 0.5), (205, 0.42, 0.62), (80, 0.5, 0.2), (-95, 0.38, 0.55), (150, 0.36, 0.45), (30, 0.36, 0.72), (-60, 0.3, 0.85), (238, 0.3, 0.4))):
        x, y = math.cos(math.radians(cap)), math.sin(math.radians(cap))
        axe = smooth_path([(0.006 * x, 0.006 * y, haut), (0.022 * x, 0.022 * y, haut + 0.05), (0.42 * ouvre * long * x, 0.42 * ouvre * long * y, haut + 0.62 * long), (ouvre * long * x, ouvre * long * y, haut + long * (1 - 0.5 * ouvre * ouvre))], 0.03)
        axes.append(axe)
        rameau(vert, axe, 0.061 - 0.0018 * i, ("#728f7d", "#8fa892", "#adbfa8"), 0.22, fin=0.4)
    vert.poser(1.3)
    tiges(k, axes, (0.0024, 0.001), "#8a6f5a", seg=4, saut=2)


@piece("balance_personne", "Pèse-personne", "bathroom", "bath_accessory", mount="rug", styles=["contemporain", "scandinave"],
       variants=[("blanc", "Blanc", "#f0efea"), ("noir", "Noir", "#2a2c2e"), ("sauge", "Vert sauge", "#a5b09a"), ("sable", "Sable", "#d3c2a6")], tags=["salle de bain", "balance", "pèse-personne", "poids", "électronique"])
def balance_personne(k):
    w, zt = 0.3, 0.0265
    for x in (-0.105, 0.105):
        for y in (-0.105, 0.105):
            k.cyl(0.017, 0.0155, 0.0062, (x, y, 0), "lib_rubber", seg=18)
    k.plate(w - 0.026, w - 0.026, 0.0135, (0, 0, 0.0045), "lib_plastic_dark", corner=0.045, r=0.004, n=7)
    k.plate(w, w, 0.0085, (0, 0, 0.018), "tint_lacquer", corner=0.052, r=0.003, n=9)
    for s in (-1, 1):                                        # électrodes : deux par pied, bords fins
        for y, p in ((-0.066, 0.082), (0.03, 0.082)):
            k.plate(0.062, p, 0.0011, (s * 0.083, y, zt - 0.0002), "lib_steel", corner=0.03, r=0.0004, n=8)
            k.ring(0.0135, 0.0145, (s * 0.083, y, zt + 0.0013), "lib_plastic_dark", 24)
    k.plate(0.088, 0.036, 0.0009, (0, 0.108, zt - 0.0002), "lib_screen", corner=0.007, r=0.0003, n=4)
    k.ring(0.0048, 0.0058, (0, 0.079, zt + 0.0003), "lib_plastic_dark", 18)
