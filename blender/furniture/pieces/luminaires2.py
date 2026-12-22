"""Luminaires, suite : suspensions et lampadaires (toile et papier plissés, verre soufflé, bambou, perles de bois, potences).

Même convention que luminaires.py : ce qui pend se dessine avec le plafond à z = 0. Ici les deux peaux d'une toile ou d'un verre sont une
seule nappe : elle descend par le dedans, tourne au bord du bas, remonte par le dehors. (Appliques et lampes à poser : luminaires3.py.)
"""
import math

import bmesh
from mathutils import Matrix, Vector

from kit import ellipse, piece, smooth_path
from pieces.luminaires import LAQUES, METAUX, TOILES, ampoule, cache, cercle, coque, eclaircir, fil, peau
from pieces.rangements import BOIS
from pieces.repas import tourne

BAMBOUS = [("naturel", "Naturel", "#dcb87e"), ("miel", "Miel foncé", "#9a6a3b"), ("noir", "Noir", "#35322e"), ("blanchi", "Blanchi", "#ece3d1")]
VERRES = [("ambre", "Ambre", "#c5842f"), ("fume", "Fumé", "#6b645c"), ("vert", "Vert bouteille", "#5f8a66"), ("rose", "Rose thé", "#cf9583")]
PAPIERS = [("blanc", "Blanc", "#f8f3e8"), ("sable", "Sable", "#e6d3b1"), ("terracotta", "Terracotta clair", "#dba083"), ("sauge", "Vert sauge", "#bcc6ac")]


# --------------------------------------------------------------------------- éléments communs

def plisser(k, profil, n, creux, mat, couche=0.0, ep=0.0016, vrille=(), bord=None, color=None, dedans=True, ourlet=None):
    """Toile plissée : profil [(rayon, z), …] de bas en haut, n plis, creux = profondeur d'un pli au plus large. La toile garde sa largeur :
    plus le tour rétrécit, plus le pli se creuse. couche = 0 accordéon, 0.5 plis couchés ; vrille = angle ajouté à chaque rang ;
    bord = hauteur ajoutée au bord du bas selon l'angle (festons), ourlet = couleur du biais qui le suit ; dedans = False quand l'intérieur
    ne se voit pas."""
    pas = math.pi / n
    facette = math.hypot(max(r for r, _ in profil) * pas, creux)

    def rang(j, e):
        r, z = profil[j]
        fond, tour = min(0.36 * r, math.sqrt(max(0.25 * creux ** 2, facette ** 2 - (r * pas) ** 2))), []
        for i in range(2 * n):
            a, q = pas * (i + couche * (i % 2)) + (vrille[j] if vrille else 0), r - e - fond * (i % 2)
            tour.append((q * math.cos(a), q * math.sin(a), z + (bord(a) if bord and not j else 0)))
        return tour
    fin = len(profil) - 1
    if ourlet:
        k.tube(rang(0, ep / 2), 0.0015, mat, seg=4, closed=True, color=ourlet)
    peau2 = [rang(j, ep) for j in [fin, *range((fin - 1) // 2 * 2, -1, -2)]] if dedans else []       # dedans, un rang sur deux suffit
    o = k.loft(peau2 + [rang(j, 0) for j in range(fin + 1)], mat, caps=(False, False), color=color)
    for loop, d in zip(o.data.loops, o.data.attributes["tone"].data):
        if loop.vertex_index % 2:                            # fond des plis plus sombre : ils se lisent encore quand la lampe est allumée
            d.color = (*(0.7 * c for c in d.color[:3]), 1)
    return o


def ruban(k, a, b, mat="lib_shade", color="#dfcfb0", seg=48, e=0.0013):
    """Galon cousu à plat sur la toile, entre deux points (rayon, z) de son profil, le plus bas d'abord."""
    (r0, z0), (r1, z1) = a, b
    n = math.hypot(r1 - r0, z1 - z0)
    u, w = (z1 - z0) / n, (r0 - r1) / n                      # vers le dehors
    return peau(k, [(r + q * u, z + q * w) for r, z, q in ((r0, z0, -0.003), (r0, z0, e), (r1, z1, e), (r1, z1, -0.003))], mat, seg, color=color)


def enfiler(chemin, n):
    """n perles bout à bout le long d'une ligne : [(centre, direction du fil), …]."""
    P = [Vector(p) for p in chemin]
    bouts = [(a, b, (b - a).length) for a, b in zip(P, P[1:])]
    pas, out, fait = sum(long for *_, long in bouts) / n, [], 0.0
    for a, b, long in bouts:
        while len(out) < n and (len(out) + 0.5) * pas <= fait + long:
            out.append((a.lerp(b, ((len(out) + 0.5) * pas - fait) / long), b - a))
        fait += long
    return out


def perles(k, rang, r, mat, color=None):
    """Perles enfilées, réunies en une seule pièce : 20 faces chacune, l'axe dans le fil."""
    bm = bmesh.new()
    for c, sens in rang:
        tour = sens.to_track_quat("Z", "X").to_matrix().to_4x4() @ Matrix.Rotation(k.rng.uniform(0, 1.3), 4, "Z")
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.1 * r, matrix=Matrix.Translation(c) @ tour)
    return k.add(bm, mat, color=color, soft=True)


def lamelles(k, lignes, mat, ep=0.0012):
    """Éclisses plates vues des deux côtés : lignes [[(point, demi-largeur), …], …], la demi-largeur est un vecteur en travers. UV : U dans le fil."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    for ligne in lignes:
        du, dv = 3 * k.rng.random(), 3 * k.rng.random()
        P, W = [Vector(p) for p, _ in ligne], [Vector(w) for _, w in ligne]
        fin = len(P) - 1
        N = [w.cross(P[min(i + 1, fin)] - P[max(i - 1, 0)]).normalized() * ep / 2 for i, w in enumerate(W)]
        for s in (1, -1):
            A, B = ([bm.verts.new(p + n * s + w * q) for p, w, n in zip(P, W, N)] for q in (-1, 1))
            long = 0.0
            for i in range(fin):
                suite = long + (P[i + 1] - P[i]).length
                coins = [(A[i], long, 0), (B[i], long, 2 * W[i].length), (B[i + 1], suite, 2 * W[i + 1].length), (A[i + 1], suite, 0)][::s]
                for loop, (_, u, v) in zip(bm.faces.new([c[0] for c in coins]).loops, coins):
                    loop[uv].uv = (u + du, v + dv)
                long = suite
    return k.add(bm, mat, keep_uv=True, soft=True)


# --------------------------------------------------------------------------- suspensions

@piece("suspension_plissee", "Suspension lanterne plissée", "lighting", "lamp_ceiling", mount="ceiling", styles=["japandi", "scandinave", "contemporain", "retro"], variants=TOILES,
       tags=["suspension", "plissée", "plissé", "lanterne", "tissu", "abat-jour", "chambre", "salon", "salle à manger", "entrée"])
def suspension_plissee(k):
    z, m, l = -0.74, "tint_shade", "lib_brass"
    galbe = smooth_path([(r, 0, z + h) for r, h in ((0.15, 0), (0.212, 0.04), (0.252, 0.098), (0.258, 0.165), (0.226, 0.235), (0.16, 0.295), (0.083, 0.333))], 0.033)
    plisser(k, [(p.x, p.z) for p in galbe], 46, 0.0095, m)
    ruban(k, (0.1505, z), (0.1685, z + 0.0116), m, "#e6d8bc", 44)
    ruban(k, (0.099, z + 0.3258), (0.0835, z + 0.333), m, "#e6d8bc", 36)
    k.lathe([(0, -0.006), (0.0815, -0.006), (0.0865, -0.003), (0.0865, 0.001), (0.083, 0.004), (0.045, 0.0115), (0.019, 0.0175), (0.0125, 0.024), (0.0125, 0.041), (0.006, 0.05), (0, 0.05)], (0, 0, z + 0.333), l, seg=28)
    ampoule(k, 0, 0, z + 0.327, 0.045)
    fil(k, z + 0.38, -0.02, mat="lib_cotton", r=0.0032)
    cache(k, 0.055, 0.028, l)
    k.light((0, 0, z - 0.03), intensity=6.5, distance=4.5)


@piece("suspension_verre_ambre", "Suspension cloche en verre soufflé", "lighting", "lamp_ceiling", mount="ceiling", styles=["retro", "industriel", "contemporain"], variants=VERRES,
       tags=["suspension", "verre", "soufflé", "ambre", "côtelé", "cloche", "cuisine", "îlot", "salle à manger", "chambre"])
def suspension_verre_ambre(k):
    z, m, l, n = -0.74, "tint_glass_blown", "lib_brass", 20
    # 20 côtes arrondies : (rayon, hauteur, part du relief) ; elles meurent au bord et au col
    profil = ((0.1475, 0, 0), (0.1505, 0.006, 0.3), (0.1515, 0.024, 1), (0.1495, 0.064, 1), (0.1425, 0.109, 1), (0.1275, 0.152, 1), (0.1035, 0.19, 0.9), (0.0745, 0.22, 0.6), (0.049, 0.241, 0.2), (0.038, 0.254, 0), (0.0355, 0.272, 0))

    def rang(r, h, f, e):
        return [(q * math.cos(a), q * math.sin(a), z + h) for a, q in ((a, r - e + 0.0042 * f * math.cos(n * a)) for a in (math.tau * i / (4 * n) for i in range(4 * n)))]
    k.loft([rang(*p, 0.0032) for p in profil[::-1]] + [rang(*p, 0) for p in profil], m, caps=(False, False), soft=True)
    k.tube(cercle(0.1462, z, 48), 0.0031, m, seg=6, closed=True)
    k.lathe([(0, 0.258), (0.0385, 0.258), (0.041, 0.2605), (0.041, 0.29), (0.037, 0.2965), (0.017, 0.302), (0.0125, 0.308), (0.0125, 0.325), (0.006, 0.335), (0, 0.335)], (0, 0, z), l, seg=32)
    for h in (0.266, 0.2845):
        k.tube(cercle(0.0412, z + h, 28), 0.0014, l, seg=5, closed=True)
    ampoule(k, 0, 0, z + 0.26, 0.042, seg=20)
    fil(k, z + 0.33, -0.02, mat="lib_cotton", r=0.0032)
    cache(k, 0.055, 0.028, l)
    k.light((0, 0, z + 0.02), "#ffc688", 6.0, 4.4)


@piece("suspension_tissu_ovale", "Suspension ovale en tissu", "lighting", "lamp_ceiling", mount="ceiling", styles=["contemporain", "scandinave", "classique", "japandi"], variants=TOILES,
       tags=["suspension", "ovale", "tissu", "lin", "abat-jour", "table", "salle à manger", "îlot", "salon", "longue"])
def suspension_tissu_ovale(k):
    z, h, m, l, n = -0.74, 0.23, "tint_shade", "lib_brass", 72

    def tour(t, e=0.0):                                      # t = 0 en bas, 1 en haut ; la toile tendue se creuse à peine au milieu
        creux = 0.012 * t * (1 - t)
        return [(x, y, z + h * t) for x, y in ellipse(0.92 - 0.05 * t - 2 * (e + creux), 0.42 - 0.05 * t - 2 * (e + creux), n)]
    pas = (0, 0.25, 0.5, 0.75, 1)
    k.loft([tour(t, 0.0016) for t in pas[::-1]] + [tour(t) for t in pas], m, caps=(False, False))
    for t0, t1 in ((0, 0.052), (0.948, 1)):
        k.loft([tour(t0, 0.003), tour(t0, -0.0013), tour(t1, -0.0013), tour(t1, 0.003)], m, caps=(False, False), color="#dfcfb2")
    k.disc(0.902, 0.402, 0.004, (0, 0, z + 0.016), "lib_opal", r=0.001, n=n)
    zt = z + h - 0.016
    k.box((0.868, 0.014, 0.004), (0, 0, zt), l, r=0.001, seg=1)
    for x in (-0.25, 0.25):
        k.box((0.014, 0.3, 0.004), (x, 0, zt - 0.0005), l, r=0.001, seg=1)
        k.cyl(0.0045, 0.0045, h - 0.03, (x, 0, z + 0.012), l, seg=12, bevel=0.0005)
        k.lathe([(0, -0.02), (0.0055, -0.018), (0.0085, -0.011), (0.005, -0.0045), (0.014, -0.0015), (0.014, 0), (0, 0)], (x, 0, z + 0.016), l, seg=16)
        k.lathe([(0, 0), (0.0105, 0), (0.0105, 0.01), (0.007, 0.0135), (0.006, 0.026), (0.0042, 0.034), (0, 0.034)], (x, 0, zt + 0.004), l, seg=16)
        fil(k, zt + 0.032, -0.02, x=x, mat="lib_cotton", r=0.003)
        k.lathe([(0, -0.036), (0.0055, -0.036), (0.007, -0.03), (0.007, -0.024), (0, -0.024)], (x, 0, 0), l, seg=14)
        ampoule(k, x * 0.52, 0, zt, 0.034, seg=14)
    k.plate(0.62, 0.075, 0.026, (0, 0, -0.026), l, corner=0.037, r=0.004, n=8)
    k.light((0, 0, z - 0.04), intensity=7.5, distance=4.8)


@piece("suspension_ligne_120", "Suspension barre en bois", "lighting", "lamp_ceiling", mount="ceiling", styles=["contemporain", "scandinave", "japandi"], variants=BOIS,
       tags=["suspension", "barre", "ligne", "led", "bois", "chêne", "table", "salle à manger", "îlot", "bureau", "longue", "fine"])
def suspension_ligne_120(k):
    z, b, l, axe = -0.74, "tint_oak", "lib_brass", -0.74 + 0.03
    k.sweep([(x, 0, axe) for x in (-0.597, -0.5, -0.41, -0.2, 0, 0.2, 0.41, 0.5, 0.597)], (0.036, 0.05), b, corner=0.014, tip=0, n=4)
    k.sweep([(x, 0, z + 0.0055) for x in (-0.572, -0.3, 0, 0.3, 0.572)], (0.021, 0.011), "lib_opal", corner=0.005, tip=0.003, n=3)
    for s in (-1, 1):
        k.sweep([(s * 0.5965, 0, axe), (s * 0.6, 0, axe)], (0.0345, 0.0485), l, corner=0.0135, tip=0.001, n=4)
        x = s * 0.41                                         # collier, serre-câble penché dans l'axe du câble
        k.sweep([(x - 0.008, 0, axe), (x + 0.008, 0, axe)], (0.0392, 0.0532), l, corner=0.0155, tip=0.0012, n=4)
        haut = Vector((s * 0.02, 0, -0.03)) - Vector((x, 0, axe + 0.026))
        penche = math.degrees(math.atan2(haut.x, haut.z))
        k.lathe([(0, -0.002), (0.0068, -0.002), (0.0072, 0), (0.0072, 0.016), (0.0055, 0.02), (0.0032, 0.028), (0, 0.028)], (x, 0, axe + 0.026), l, seg=16, rot=(0, penche, 0))
        k.tube([(x + 0.02 * haut.x, 0, axe + 0.026 + 0.02 * haut.z), (s * 0.02, 0, -0.026)], 0.0014, "lib_steel", seg=6)
        k.lathe([(0, 0), (0.004, 0), (0.0055, 0.004), (0.0055, 0.012), (0, 0.012)], (s * 0.02, 0, -0.037), l, seg=12)
    cache(k, 0.068, 0.03, l)
    k.light((0, 0, z - 0.05), "#ffdcb4", 7.5, 4.8)


@piece("suspension_bambou_large", "Grande suspension en bambou", "lighting", "lamp_ceiling", mount="ceiling", styles=["japandi", "mediterraneen", "bord-de-mer", "scandinave"], variants=BAMBOUS,
       tags=["suspension", "bambou", "grande", "large", "éclisses", "naturel", "bohème", "salon", "salle à manger", "chambre", "véranda"])
def suspension_bambou_large(k):
    z, m, n = -0.72, "tint_oak", 64

    def nappe(profil, nb, large, decal):
        """Éclisses rayonnantes le long d'un profil (rayon, hauteur), plus fines là où elles se serrent."""
        pts, out = smooth_path([(r, 0, h) for r, h in profil], 0.055), []
        for i in range(nb):
            a = math.tau * (i + decal + k.rng.uniform(-0.06, 0.06)) / nb
            c, s, f = math.cos(a), math.sin(a), k.rng.uniform(0.86, 1.1)
            out.append([((p.x * c, p.x * s, z + p.z), Vector((-s, c, 0)) * min(large * f, 0.46 * math.tau * p.x / nb)) for p in pts])
        return lamelles(k, out, m)
    dehors = [(0.262, 0), (0.316, 0.013), (0.345, 0.045), (0.347, 0.086), (0.32, 0.138), (0.262, 0.187), (0.18, 0.229), (0.1, 0.253), (0.052, 0.262)]
    dedans = [(0.205, 0.022), (0.222, 0.05), (0.216, 0.095), (0.18, 0.15), (0.12, 0.2), (0.055, 0.236)]
    tons = [k.rng.uniform(1.4, 1.95) for _ in range(n)]
    for o, nb in ((nappe(dehors, n, 0.0042, 0), n), (nappe(dedans, 32, 0.0065, 0.5), 32)):
        k.paint(o, lambda x, y, _z, nb=nb: (tons[round(math.atan2(y, x) / math.tau * nb) % n],) * 3)
    for r, h, e in ((0.262, 0, 0.0056), (0.3485, 0.064, 0.0052), (0.292, 0.1645, 0.003), (0.182, 0.2295, 0.003), (0.205, 0.022, 0.0042)):
        eclaircir(k.tube(cercle(r, z + h, 48), e, m, seg=5, closed=True), 1.35)
    k.lathe([(0, 0), (0.056, 0), (0.058, 0.003), (0.058, 0.012), (0.053, 0.016), (0, 0.016)], (0, 0, z + 0.254), m, seg=28)
    ampoule(k, 0, 0, z + 0.254, 0.046)
    k.lathe([(0, 0), (0.0125, 0), (0.0125, 0.014), (0.0055, 0.024), (0, 0.024)], (0, 0, z + 0.27), "lib_brass", seg=14)
    fil(k, z + 0.29, -0.02, mat="lib_cotton", r=0.0034)
    cache(k, 0.055, 0.026, "lib_brass")
    k.light((0, 0, z + 0.03), "#ffd2a1", 7.0, 4.8)


@piece("lustre_perles_bois", "Lustre en perles de bois", "lighting", "lamp_ceiling", mount="ceiling", styles=["mediterraneen", "bord-de-mer", "classique", "scandinave"],
       variants=BOIS, tags=["lustre", "perles", "bois", "bohème", "suspension", "chambre", "salon", "salle à manger", "entrée"])
def lustre_perles_bois(k):
    m, f, n = "tint_oak", "lib_metal_black", 13
    haut, milieu, bas = (0.066, -0.37), (0.236, -0.575), (0.062, -0.735)
    rangs = ([], [], [])
    for i in range(n):                                       # deux rideaux de perles : du col au grand cercle, puis en corbeille dessous
        c, s = math.cos(math.tau * i / n), math.sin(math.tau * i / n)
        for (r0, z0), (r1, z1), creux, nb in ((haut, milieu, 0.036, 9), (milieu, bas, 0.034, 8)):
            ligne = [(c * (r0 + (r1 - r0) * t), s * (r0 + (r1 - r0) * t), z0 + (z1 - z0) * t - creux * 4 * t * (1 - t)) for t in (j / 14 for j in range(15))]
            for j, perle in enumerate(enfiler(ligne, nb)):
                rangs[(3 * i + 2 * j) % 3].append(perle)
    for rang, ton in zip(rangs, ("#ffffff", "#f0e4d3", "#dfcdb4")):
        perles(k, rang, 0.0142, m, ton)
    for (q, zz), e, seg in ((haut, 0.0042, 22), (milieu, 0.005, 40), (bas, 0.0036, 20)):
        k.tube(cercle(q, zz, seg), e, f, seg=4, closed=True)
    k.sphere(0.024, (0, 0, bas[1] - 0.066), m, sub=2)
    k.strands([[(0, 0, bas[1] - 0.02), (0, 0, bas[1] + 0.004)], *([(bas[0] * math.cos(a), bas[0] * math.sin(a), bas[1]), (0, 0, bas[1] - 0.012)] for a in (math.tau * i / 3 for i in range(3)))], 0.0022, f, 4)
    k.strands([[(milieu[0] * math.cos(a), milieu[0] * math.sin(a), milieu[1]), (0, 0, milieu[1])] for a in (math.tau * i / 3 + 0.2 for i in range(3))], 0.0032, f, 5)
    k.tube([(0, 0, -0.03), (0, 0, milieu[1] - 0.008)], 0.0048, f, seg=8)
    for i in range(3):
        a = math.tau * (i + 0.5) / 3 + 0.2
        x, y = 0.062 * math.cos(a), 0.062 * math.sin(a)
        k.strands([[(0, 0, milieu[1]), (x, y, milieu[1] - 0.004), (x, y, milieu[1] + 0.012)]], 0.0036, f, 5)
        k.cyl(0.0105, 0.0105, 0.05, (x, y, milieu[1] + 0.008), "lib_paper", seg=8, bevel=0)
        k.lathe([(0.008, 0), (0.0135, 0.012), (0.013, 0.026), (0.0045, 0.046), (0, 0.052)], (x, y, milieu[1] + 0.057), "lib_bulb", seg=8)
    k.lathe([(0, -0.004), (0.069, -0.004), (0.071, 0.001), (0.032, 0.012), (0.0085, 0.02), (0, 0.02)], (0, 0, haut[1]), f, seg=20)
    k.lathe([(0, -0.03), (0.038, -0.03), (0.053, -0.018), (0.056, -0.004), (0.056, 0), (0, 0)], (0, 0, 0), f, seg=20)
    k.light((0, 0, milieu[1] - 0.06), "#ffd2a1", 7.0, 4.8)


# --------------------------------------------------------------------------- lampadaires

def abat_plisse(k, r0, r1, z, h, n, creux=0.009, mat="lib_shade", couche=0.3, galon="#dccba8"):
    """Abat-jour plissé tendu entre deux cercles : galons cousus, étoile de laiton et son bouton. La tige arrive à z + h - 0.02."""
    plisser(k, [(r0, z), (r1, z + h)], n, creux, mat, couche)
    pente = (r0 - r1) / h
    ruban(k, (r0, z), (r0 - 0.011 * pente, z + 0.011), mat, galon)
    ruban(k, (r1 + 0.011 * pente, z + h - 0.011), (r1, z + h), mat, galon, 40)
    zz = z + h - 0.02
    k.strands([[(0.01 * math.cos(a), 0.01 * math.sin(a), zz), ((r1 - 0.004) * math.cos(a), (r1 - 0.004) * math.sin(a), zz + 0.014)] for a in (math.tau * i / 3 + 0.5 for i in range(3))], 0.0018, "lib_brass", 5)
    k.lathe([(0, -0.004), (0.012, -0.004), (0.013, 0), (0.012, 0.004), (0.005, 0.006), (0.0045, 0.012), (0.0085, 0.017), (0.0085, 0.022), (0.004, 0.027), (0, 0.028)], (0, 0, zz), "lib_brass", seg=14)


@piece("lampadaire_boule", "Lampadaire boule opale", "lighting", "lamp_floor", styles=["contemporain", "retro", "classique"], variants=METAUX,
       tags=["lampadaire", "boule", "globe", "opale", "verre", "marbre", "laiton", "salon", "chambre", "bureau"])
def lampadaire_boule(k):
    m, r, z = "tint_brass", 0.15, 1.18                       # z = bas du globe
    k.lathe([(0, 0), (0.118, 0), (0.122, 0.003), (0.122, 0.041), (0.1195, 0.0455), (0.115, 0.047), (0, 0.047)], (0, 0, 0), "lib_marble", seg=48)
    k.lathe([(0, 0), (0.031, 0), (0.032, 0.0015), (0.0315, 0.004), (0.016, 0.0065), (0.011, 0.012), (0.0095, 0.022), (0, 0.022)], (0, 0, 0.0468), m, seg=28)
    k.cyl(0.0072, 0.0072, z - 0.1, (0, 0, 0.06), m, seg=16, bevel=0)
    k.lathe([(0, 0), (0.0085, 0), (0.0115, 0.0025), (0.0115, 0.0275), (0.0085, 0.03), (0, 0.03)], (0, 0, 0.7), m, seg=20)           # variateur moleté
    k.strands([[(0.0116 * math.cos(a), 0.0116 * math.sin(a), 0.704), (0.0116 * math.cos(a), 0.0116 * math.sin(a), 0.726)] for a in (math.tau * i / 20 for i in range(20))], 0.0009, m, 3)
    k.lathe([(0, -0.056), (0.009, -0.056), (0.0115, -0.052), (0.0115, -0.036), (0.017, -0.028), (0.045, -0.011), (0.069, 0.007), (0.0785, 0.019), (0.0793, 0.0235), (0.077, 0.0245), (0.07, 0.016)], (0, 0, z), m, seg=36)
    peau(k, [(r * math.sin(a), z + r - r * math.cos(a)) for a in (math.radians(20 + 8 * i) for i in range(21))], "lib_opal", 44)
    k.light((0, 0, z + r), "#ffe0b8", 5.0, 4.0)


@piece("lampadaire_plisse", "Lampadaire en bois tourné", "lighting", "lamp_floor", styles=["classique", "retro", "mediterraneen"], variants=BOIS,
       tags=["lampadaire", "bois tourné", "plissé", "abat-jour", "ancien", "colonne", "salon", "chambre", "fauteuil", "lecture"])
def lampadaire_plisse(k):
    for i in range(3):
        a = math.tau * i / 3 + 0.5
        k.lathe([(0, 0), (0.012, 0), (0.019, 0.007), (0.02, 0.014), (0.015, 0.022), (0, 0.022)], (0.112 * math.cos(a), 0.112 * math.sin(a), 0), "tint_oak", seg=14)
    fut = [(0, 0.02), (0.14, 0.02), (0.147, 0.024), (0.149, 0.031), (0.147, 0.038), (0.138, 0.043), (0.126, 0.045), (0.122, 0.05), (0.119, 0.057), (0.105, 0.066), (0.07, 0.077), (0.045, 0.089), (0.034, 0.103), (0.0325, 0.114),
           (0.039, 0.119), (0.0425, 0.128), (0.039, 0.137), (0.029, 0.142), (0.0235, 0.153), (0.022, 0.18), (0.0245, 0.24), (0.0305, 0.32), (0.0365, 0.4), (0.038, 0.46), (0.035, 0.53), (0.027, 0.6), (0.021, 0.645), (0.0195, 0.665),
           (0.029, 0.671), (0.032, 0.68), (0.029, 0.689), (0.0205, 0.694), (0.0205, 0.704), (0.0255, 0.708), (0.0275, 0.7145), (0.0255, 0.721), (0.018, 0.725), (0.0165, 0.74), (0.0175, 0.82), (0.0205, 0.9), (0.0215, 0.96), (0.019, 1.03), (0.0155, 1.07),
           (0.0235, 1.078), (0.0265, 1.087), (0.0245, 1.096), (0.017, 1.101), (0, 1.102)]
    tourne(k, fut, (0, 0, 0), "tint_oak", seg=26)
    k.lathe([(0, 0), (0.0145, 0), (0.0145, 0.004), (0.007, 0.007), (0.0062, 0.05), (0, 0.05)], (0, 0, 1.101), "lib_brass", seg=16)
    ampoule(k, 0, 0, 1.15, 0.036, vers=1)
    k.tube([(0.0, 0.0165, 1.148), (0, 0.04, 1.17), (0, 0.052, 1.24), (0, 0.045, 1.33), (0, 0.018, 1.385), (0, 0, 1.392)], 0.0018, "lib_brass", seg=5, smooth=0.03)
    k.tube([(0.0, -0.0165, 1.148), (0, -0.04, 1.17), (0, -0.052, 1.24), (0, -0.045, 1.33), (0, -0.018, 1.385), (0, 0, 1.392)], 0.0018, "lib_brass", seg=5, smooth=0.03)
    abat_plisse(k, 0.23, 0.145, 1.13, 0.28, 54)
    k.light((0, 0, 1.27), intensity=5.5, distance=4.2)


@piece("lampadaire_colonne", "Colonne en papier plissé", "lighting", "lamp_floor", styles=["japandi", "scandinave", "contemporain"], variants=PAPIERS,
       tags=["lampadaire", "colonne", "papier", "plissé", "cylindre", "japonais", "torsadé", "salon", "chambre", "bureau", "entrée"])
def lampadaire_colonne(k):
    m, b, r, bas, haut = "tint_pleat", "lib_oak", 0.126, 0.034, 1.188
    for i in range(3):
        a = math.tau * i / 3 + 0.5
        k.cyl(0.011, 0.012, 0.008, (0.095 * math.cos(a), 0.095 * math.sin(a), 0), "lib_rubber", seg=12, bevel=0)
    k.disc(0.272, 0.272, 0.022, (0, 0, 0.007), b, r=0.003, n=48)
    rangs = 9                                                # les plis tournent d'un huitième de tour en montant
    plisser(k, [(r, bas + (haut - bas) * j / rangs) for j in range(rangs + 1)], 48, 0.013, m, vrille=[0.8 * j / rangs for j in range(rangs + 1)], dedans=False)
    for z, h in ((bas - 0.006, 0.02), (haut - 0.012, 0.024)):          # cercles de bois cintré, chacun fermé par son rivet
        k.loft([cercle(q, zz, 48) for q, zz in ((r - 0.004, z), (r + 0.0035, z), (r + 0.0045, z + 0.001), (r + 0.0045, z + h - 0.001), (r + 0.0035, z + h), (r - 0.004, z + h))], b, caps=(False, False))
        peau(k, [(r - 0.004, z), (r - 0.004, z + h)], b, 48, dedans=True)
        k.lathe([(0, 0), (0.0036, 0), (0.0034, 0.0012), (0, 0.002)], (0.006, -r - 0.0043, z + h / 2), "lib_brass", seg=10, rot=(90, 0, 0))
    k.disc(2 * r - 0.007, 2 * r - 0.007, 0.002, (0, 0, haut - 0.008), m, r=0, n=40)
    k.light((0, 0, 0.8), "#ffd9ae", 5.0, 4.0)


@piece("lampadaire_potence_double", "Lampadaire à deux bras", "lighting", "lamp_floor", styles=["retro", "industriel", "contemporain"], variants=LAQUES,
       tags=["lampadaire", "deux bras", "potence", "boules", "métal", "orientable", "lecture", "canapé", "salon", "bureau"])
def lampadaire_potence_double(k):
    m, l = "tint_lacquer", "lib_brass"
    k.lathe([(0, 0), (0.138, 0), (0.143, 0.004), (0.143, 0.016), (0.138, 0.0215), (0.06, 0.026), (0.022, 0.031), (0.0145, 0.043), (0.0125, 0.062), (0, 0.062)], (0, 0, 0), m, seg=40)
    k.cyl(0.0095, 0.0095, 1.62, (0, 0, 0.05), m, seg=14, bevel=0)
    k.lathe([(0, 0), (0.0095, 0), (0.0115, 0.002), (0.0115, 0.007), (0.006, 0.01), (0.006, 0.013), (0.012, 0.02), (0.0125, 0.026), (0.008, 0.034), (0, 0.036)], (0, 0, 1.668), l, seg=12)
    for z, long, cap, r, monte, tourne_x in ((1.47, 0.44, -22, 0.09, 8, 10), (1.13, 0.34, 198, 0.076, 5, -8)):
        debut, t = len(k.parts), math.tan(math.radians(monte))
        k.lathe([(0, -0.021), (0.0135, -0.021), (0.0158, -0.0185), (0.0158, 0.0185), (0.0135, 0.021), (0, 0.021)], (0, 0, 0), l, seg=16)
        k.tube([(-0.075, 0, -0.075 * t), (long, 0, long * t)], 0.0052, m, seg=8)
        k.lathe([(0, 0), (0.008, 0), (0.0145, 0.004), (0.0155, 0.012), (0.0145, 0.02), (0.008, 0.024), (0, 0.024)], (-0.07, 0, -0.07 * t), l, seg=12, rot=(0, -90 - monte, 0))
        k.lathe([(0, -0.009), (0.0118, -0.009), (0.013, -0.007), (0.013, 0.007), (0.0118, 0.009), (0, 0.009)], (0, 0, 0.15), l, seg=12)
        k.tube([(0.01, 0, 0.147), (0.62 * long, 0, 0.62 * long * t + 0.004)], 0.0021, l, seg=6)
        k.lathe([(0, -0.006), (0.0085, -0.006), (0.0085, 0.006), (0, 0.006)], (0.62 * long, 0, 0.62 * long * t), l, seg=12, rot=(0, 90 - monte, 0))
        tete, c = len(k.parts), -0.036 - 0.965 * r           # boule de métal ouverte dessous, pendue à sa rotule
        k.sphere(0.0115, (0, 0, -0.0115), l, sub=2)
        k.lathe([(0.0052, 0.004), (0.0052, 0.018), (0.012, 0.022), (0.0245, 0.031), (0.027, 0.037), (0.0265, 0.041), (0.02, 0.041)], (0, 0, 0), l, seg=20, rot=(180, 0, 0))
        coque(k, [(r * math.cos(a), c + r * math.sin(a)) for a in (math.radians(-36 + 12.2 * i) for i in range(10))], m, seg=32, bord=0.0021)
        ampoule(k, 0, 0, c + 0.9 * r, 0.028, seg=12)
        k.group(tete, (long, 0, long * t), (tourne_x, -14, 0))
        k.group(debut, (0, 0, z), (0, 0, cap))
    a = math.radians(-22)
    k.light((0.47 * math.cos(a), 0.47 * math.sin(a) - 0.02, 1.36), intensity=5.5, distance=4.0)
