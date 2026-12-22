"""Rideaux et stores.

La tringle est l'axe y = 0, le mur est à y = MUR. Un pan est une nappe plissée : les plis viennent d'un cosinus, un peu déréglé vers le bas.
"""
import math

from mathutils import Vector, noise

from kit import linear, piece
from pieces.textiles import doux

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


# --------------------------------------------------------------------------- rideaux courts, stores

UNIS = [("lin", "Lin naturel", "#dccdb3"), ("blanc", "Blanc cassé", "#f2ede2"), ("sauge", "Vert sauge", "#9aa88f"), ("nuit", "Bleu nuit", "#4a5b75")]
DEUX_TONS = "#c4beb2"                                         # bas des rideaux bicolores : multiplie la teinte choisie
BAGUETTES = ("#ffffff", "#f1ece2", "#e4dccd", "#f8f1e2", "#dcd3c4")


def deux_cotes(interieur, exterieur, evase):
    """place() des deux pans : du bord de la baie vers l'extérieur, un peu plus larges en bas."""
    def cote(s):
        def place(t):
            a, b = interieur - evase * (1 - t), exterieur + evase * (1 - t)
            return (a, b) if s > 0 else (-b, -a)
        return place
    return [cote(-1), cote(1)]


@piece("rideaux_courts_100", "Rideaux courts unis", "textile", "curtain", mount="wall", mount_height=0.8, styles=["scandinave", "japandi", "contemporain", "bord-de-mer"],
       variants=UNIS, tags=["rideaux", "courts", "lin", "anneaux", "fenêtre", "chambre", "cuisine", "bureau"])
def rideaux_courts_100(k) -> None:
    haut, tete, plis = 1.51, 1.482, 5
    tringle(k, 1.4, haut, 0.0105, "lib_metal_black", "cylindre", (-0.44, 0.44))
    for place in deux_cotes(0.445, 0.68, 0.012):
        pan(k, "tint_linen", tete, plis, place, lambda t: 0.014 + 0.02 * doux((1 - t) / 0.35) + 0.004 * (1 - t), ondule=0.011,
            etages=(0, 0.052, 0.056, 0.2, 0.42, 0.66, 0.85, 0.945, 0.98, 1), couleur=lambda t: "#d9d5cd" if 0.05 < t < 0.058 else None)  # couture de l'ourlet
        x0, x1 = place(1)
        anneaux(k, [x0 + (x1 - x0) * (p + 0.5) / plis for p in range(plis)], haut - 0.006, 0.019, 0.0019, "lib_metal_black")


@piece("rideaux_volant_100", "Rideaux courts à volant", "textile", "curtain", mount="wall", mount_height=0.8, styles=["classique", "mediterraneen"],
       variants=[("ecru", "Écru", "#efe5d3"), ("ciel", "Bleu ciel", "#a8bfcd"), ("rose", "Rose poudré", "#e0bcb0"), ("moutarde", "Moutarde", "#d1a654")],
       tags=["rideaux", "courts", "volant", "coton", "fenêtre", "chambre", "enfant", "cuisine", "campagne"])
def rideaux_volant_100(k) -> None:
    haut, couture = 1.505, 0.175
    tringle(k, 1.32, haut, 0.0095, "lib_wood_painted", "boule", (-0.44, 0.44))

    def prof(t):                                              # fronces serrées sur la tringle, tête en petit volant
        return 0.013 + 0.004 * doux((t - 0.975) / 0.02) + 0.021 * doux((0.955 - t) / 0.3)
    for place in deux_cotes(0.4, 0.645, 0.018):
        pan(k, "tint_cotton", 1.545 - couture, 6, place, prof, cols=6, z=couture, etages=(0, 0.15, 0.4, 0.65, 0.84, 0.945, 0.968, 0.985, 1))
        x0, x1 = place(0)
        pan(k, "tint_cotton", couture + 0.012, 10, lambda t, a=x0, b=x1: (a - 0.014 * (1 - t), b + 0.014 * (1 - t)), lambda t: 0.007 + 0.032 * doux((1 - t) / 0.75),
            cols=5, y=-0.012, etages=(0, 0.09, 0.45, 0.85, 1), libre=0.7)


@piece("rideaux_bicolores_150", "Rideaux bicolores", "textile", "curtain", mount="wall", mount_height=0.02, styles=["contemporain", "scandinave", "retro"],
       variants=[*TEINTES[:3], ("moutarde", "Moutarde", "#d1a654")], tags=["rideaux", "bicolores", "deux tons", "anneaux", "tringle", "baie", "salon", "chambre"])
def rideaux_bicolores_150(k) -> None:
    haut, tete, plis = 2.32, 2.292, 6
    tringle(k, 2.06, haut, 0.0125, "lib_oak", "boule", (-0.66, 0.66))
    for place in deux_cotes(0.695, 1.015, 0.014):
        pan(k, "tint_linen", tete, plis, place, lambda t: 0.013 + 0.026 * doux((1 - t) / 0.3) + 0.005 * (1 - t), ondule=0.013,
            etages=(0, 0.03, 0.16, 0.335, 0.338, 0.52, 0.7, 0.85, 0.945, 0.98, 1), couleur=lambda t: DEUX_TONS if t < 0.3365 else None)
        x0, x1 = place(1)
        anneaux(k, [x0 + (x1 - x0) * (p + 0.5) / plis for p in range(plis)], haut - 0.0065, 0.0215, 0.0023, "lib_oak")


@piece("store_enrouleur_90", "Store enrouleur", "textile", "curtain", mount="wall", mount_height=1.5, styles=["contemporain", "scandinave", "japandi"],
       variants=[("blanc", "Blanc cassé", "#f2ede2"), ("sable", "Sable", "#d8c9ae"), ("ardoise", "Gris ardoise", "#6f757b"), ("sauge", "Vert sauge", "#9aa88f")],
       tags=["store", "enrouleur", "tamisant", "fenêtre", "bureau", "cuisine", "chambre", "salle de bain"])
def store_enrouleur_90(k) -> None:
    w, h, r = 0.95, 0.76, 0.021
    k.cyl(r, r, w - 0.05, (-(w - 0.05) / 2, 0.02, h - 0.03), "tint_cotton", seg=22, bevel=0.0008, rot=(0, 90, 0))
    for s in (-1, 1):                                         # équerres de pose
        k.box((0.004, 0.056, 0.058), (s * (w / 2 - 0.012), 0.022, h - 0.059), "lib_plastic", r=0.0015)
        k.cyl(0.013, 0.013, 0.012, (s * (w / 2 - 0.024) - 0.006, 0.02, h - 0.03), "lib_plastic", seg=14, bevel=0.001, rot=(0, 90, 0))
    y = 0.02 - r - 0.0004
    k.sheet([[(x, y + 0.0015 * math.sin(3.1 * x + z), z) for x in (-w / 2 + 0.03, -w / 4, 0, w / 4, w / 2 - 0.03)] for z in (0.012, 0.25, 0.5, h - 0.03)], "tint_cotton", thick=0.0009, soft=True)
    k.box((w - 0.058, 0.009, 0.024), (0, y, 0), "lib_plastic", r=0.003)
    boucle = [(math.cos(a) * 0.012, math.sin(a) * 0.28) for a in (math.tau * i / 22 for i in range(22))]
    k.tube([(w / 2 - 0.006, 0.02 + u, h - 0.31 + v) for u, v in boucle], 0.0018, "lib_plastic", seg=6, closed=True)


@piece("store_bambou_90", "Store en bambou", "textile", "curtain", mount="wall", mount_height=1.45, styles=["japandi", "jardin", "mediterraneen", "bord-de-mer"],
       variants=[("naturel", "Bambou naturel", "#c9a56f"), ("miel", "Miel", "#a97a45"), ("fume", "Bambou fumé", "#6d4f36"), ("blanchi", "Blanchi", "#dfd3bd")],
       tags=["store", "bambou", "bois", "naturel", "roulé", "fenêtre", "véranda", "cuisine", "chambre"])
def store_bambou_90(k) -> None:
    w, h, rouleau, pas = 0.94, 0.82, 0.032, 0.0112
    k.box((w, 0.022, 0.03), (0, 0.03, h - 0.03), "tint_oak", r=0.002, grain=0)
    for i in range(int((h - 0.03 - 1.25 * rouleau) / pas)):      # baguettes fendues, jamais tout à fait de la même teinte
        k.cyl(0.0043, 0.0043, w - 0.01, (-(w - 0.01) / 2, 0.014 + k.rng.uniform(-0.0006, 0.0006), h - 0.036 - i * pas), "tint_oak", seg=5, bevel=0, rot=(0, 90, 0),
              color=k.rng.choice(BAGUETTES))
    axe = 0.018 - rouleau
    k.cyl(rouleau, rouleau, w - 0.01, (-(w - 0.01) / 2, axe, rouleau), "tint_oak", seg=16, bevel=0.001, rot=(0, 90, 0), color=BAGUETTES[4])
    for x in (-0.33, 0.33):                                   # rubans de levage, qui passent sous le rouleau
        rayon = rouleau + 0.0025
        tour = [(0.0205, h - 0.02), (axe + rayon, rouleau)] + [(axe + rayon * math.cos(a), rouleau + rayon * math.sin(a)) for a in (-math.pi * i / 10 for i in range(1, 11))]
        tour += [(axe - rayon * 0.8, rouleau + 0.024), (0.0075, rouleau + 0.09), (0.0075, h - 0.03)]
        k.sheet([[(x + e, y, z) for e in (-0.011, 0.011)] for y, z in tour], "lib_weave", thick=0.0011, soft=True, color="#e6dcc8")
    for x in (w / 2 - 0.05, w / 2 - 0.035):
        k.tube([(x, 0.004, h - 0.03), (x + 0.002, 0.003, 0.3)], 0.0014, "lib_cotton", seg=5)
    k.lathe([(0, 0), (0.0065, 0.002), (0.0075, 0.012), (0.0035, 0.03), (0.002, 0.036), (0, 0.037)], (w / 2 - 0.0405, 0.003, 0.265), "tint_oak", seg=10)
