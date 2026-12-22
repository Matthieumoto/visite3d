"""Luminaires : suspensions, plafonniers, lampadaires, lampes à poser, appliques et guirlande.

Suspensions et plafonniers se dessinent avec le plafond à z = 0 : tout descend. Un abat-jour a deux peaux, le dehors et le dedans
clair, vues chacune de leur côté. Ce qui éclaire porte lib_bulb, lib_opal, *_shade ou *_washi : le site les allume le soir.
"""
import math

from kit import piece, smooth_path

METAUX = [("laiton", "Laiton", "#c39a55"), ("noir", "Noir", "#2b2b2d"), ("nickel", "Nickel", "#c4c6c7")]
MATS = [("noir", "Noir", "#242527"), ("blanc", "Blanc", "#e9e7e1"), ("laiton", "Laiton", "#b8904f")]
LAQUES = [("noir", "Noir mat", "#2e2f31"), ("creme", "Crème", "#efe6d6"), ("sauge", "Vert sauge", "#8f9f86"), ("terracotta", "Terracotta", "#b66c4d")]
TOILES = [("lin", "Lin écru", "#f0e4cf"), ("blanc", "Blanc", "#f8f4ec"), ("terracotta", "Terracotta", "#d59876"), ("sauge", "Vert sauge", "#b5c0a5")]
BOIS = [("chene", "Chêne", "#c8a06f"), ("noyer", "Noyer", "#74492d"), ("noir", "Noir", "#322f2d")]


def cercle(r, z, n=24, x=0.0, y=0.0):
    return [(x + r * math.cos(math.tau * i / n), y + r * math.sin(math.tau * i / n), z) for i in range(n)]


def peau(k, profil, mat, seg=40, dedans=False, color=None, grain=None):
    """Surface de révolution ouverte, profil [(rayon, z), …] de bas en haut, vue de dehors ou de dedans."""
    return k.loft([cercle(r, z, seg) if r > 1e-4 else [(0, 0, z)] for r, z in profil], mat, caps=(False, False), flip=dedans, color=color, grain=grain)


def rentrer(profil, e):
    """Même profil, décalé de e vers l'intérieur : la peau du dedans."""
    out = []
    for i, (r, z) in enumerate(profil):
        (r0, z0), (r1, z1) = profil[max(0, i - 1)], profil[min(len(profil) - 1, i + 1)]
        n = math.hypot(r1 - r0, z1 - z0) or 1
        out.append((max(0.0, r - e * (z1 - z0) / n), z + e * (r1 - r0) / n))
    return out


def eclaircir(o, f):
    """Rattrape l'ombre cuite entre des brins serrés (la valeur est bornée à la couleur de la matière à l'export)."""
    tone = o.data.attributes["tone"].data
    for d in tone:
        d.color = (*(c * f for c in d.color[:3]), 1)
    return o


def coque(k, profil, mat, seg=44, dedans="lib_lacquer", bord=0.0024):
    """Abat-jour de métal : dehors recolorable, dedans clair, bord roulé."""
    peau(k, profil, mat, seg)
    peau(k, rentrer(profil, 0.0012), dedans, seg, dedans=True)
    r, z = profil[0]
    k.tube(cercle(r - 0.0006, z, seg), bord, mat, seg=5, closed=True)


def toile(k, r0, r1, z, h, mat="lib_shade", seg=44, galon="#d8c7a8", rayons=True, plis=0):
    """Abat-jour de tissu : r0 en bas, r1 en haut ; galons cousus et étoile de laiton. plis = nombre de plis creux, 0 = tendu."""
    n = plis * 2 if plis else seg

    def tour(r, zz, e=0.0):
        return [((r - e - (0.055 * r if plis and i % 2 else 0)) * math.cos(math.tau * i / n), (r - e - (0.055 * r if plis and i % 2 else 0)) * math.sin(math.tau * i / n), zz) for i in range(n)]
    k.loft([tour(r0, z), tour(r1, z + h)], mat, caps=(False, False))
    k.loft([tour(r0, z, 0.0016), tour(r1, z + h, 0.0016)], mat, caps=(False, False), flip=True)
    for r, zz in ((r0, z), (r1, z + h)):
        k.tube(cercle(r - (0.026 * r if plis else 0.0006), zz, seg), 0.0032, mat, seg=5, closed=True, color=galon)
    if rayons:
        zz = z + h - 0.022
        k.strands([[(0.012 * math.cos(a), 0.012 * math.sin(a), zz), ((r1 - 0.002) * math.cos(a), (r1 - 0.002) * math.sin(a), zz + 0.012)] for a in (math.tau * i / 3 + 0.5 for i in range(3))], 0.0018, "lib_brass", 5)
        k.cyl(0.013, 0.013, 0.004, (0, 0, zz - 0.002), "lib_brass", seg=14, bevel=0.0008)


def ampoule(k, x, y, z, r=0.03, vers=-1, douille="lib_brass", mat="lib_bulb", seg=16):
    """Ampoule et sa douille ; (x, y, z) = bout de la douille côté fil ; vers = -1 vers le bas, 1 vers le haut."""
    s, rot = r / 0.03, (180 if vers < 0 else 0, 0, 0)
    k.lathe([(0, 0), (0.012, 0), (0.0165, 0.004), (0.0165, 0.036), (0.0145, 0.04), (0, 0.04)], (x, y, z), douille, seg=14, rot=rot)
    k.lathe([(0.0125, 0), (0.0135, 0.012 * s), (0.72 * r, 0.03 * s), (r, 0.055 * s), (0.87 * r, 0.078 * s), (0.5 * r, 0.092 * s), (0, 0.097 * s)], (x, y, z + vers * 0.038), mat, seg=seg, rot=rot)


def cache(k, r, h, mat, x=0.0):
    """Cache-fil rond contre le plafond."""
    k.lathe([(0, -h), (0.006, -h), (r * 0.3, -h * 0.97), (r * 0.86, -h * 0.72), (r, -h * 0.4), (r, 0), (0, 0)], (x, 0, 0), mat, seg=28)


def fil(k, z0, z1, x=0.0, y=0.0, r=0.0026, mat="lib_plastic_dark"):
    k.tube([(x, y, z0), (x, y, z1)], r, mat, seg=6)


# --------------------------------------------------------------------------- suspensions

@piece("suspension_dome", "Suspension dôme en métal", "lighting", "lamp_ceiling", mount="ceiling", styles=["industriel", "scandinave"], variants=LAQUES,
       tags=["suspension", "dôme", "métal", "cuisine", "salle à manger", "table", "îlot"])
def suspension_dome(k):
    z = -0.7
    coque(k, [(0.206, z), *((0.206 * math.cos(a) ** 0.86, z + 0.012 + 0.178 * math.sin(a)) for a in (math.radians(7.6 * i) for i in range(11))), (0.036, z + 0.19)], "tint_lacquer")
    k.lathe([(0, z + 0.186), (0.037, z + 0.187), (0.0385, z + 0.192), (0.0385, z + 0.225), (0.034, z + 0.232), (0.014, z + 0.236), (0, z + 0.236)], (0, 0, 0), "tint_lacquer", seg=28)
    k.lathe([(0, 0), (0.0145, 0), (0.0145, 0.018), (0.009, 0.024), (0.0045, 0.034), (0, 0.034)], (0, 0, z + 0.235), "lib_brass", seg=18)
    k.tube(cercle(0.039, z + 0.2085, 28), 0.0016, "lib_brass", seg=5, closed=True)
    ampoule(k, 0, 0, z + 0.186, 0.044)
    fil(k, z + 0.26, -0.02)
    cache(k, 0.052, 0.03, "tint_lacquer")
    k.light((0, 0, z + 0.05), intensity=7.0, distance=4.5)


@piece("suspension_rotin", "Suspension cloche en rotin", "lighting", "lamp_ceiling", mount="ceiling", styles=["scandinave"],
       variants=[("naturel", "Naturel", "#c69c62"), ("miel", "Miel foncé", "#8f6438"), ("noir", "Noir", "#35322e"), ("blanchi", "Blanchi", "#e6dcc8")],
       tags=["suspension", "rotin", "tressé", "cloche", "bohème", "salon", "chambre", "salle à manger"])
def suspension_rotin(k):
    z, h, n = -0.72, 0.33, 24

    def rayon(t):
        return 0.225 + 0.018 * math.sin(math.pi * min(1, t / 0.42)) - 0.172 * max(0, (t - 0.2) / 0.8) ** 1.5
    lignes = []
    for s in (-1, 1):                                         # deux nappes de brins qui se croisent en losanges
        for i in range(n):
            lignes.append([((rayon(t) + s * 0.0019) * math.cos(a), (rayon(t) + s * 0.0019) * math.sin(a), z + h * t) for t, a in ((j / 10, math.tau * (i + 0.5 * (s > 0)) / n + s * 0.95 * j / 10) for j in range(11))])
    eclaircir(k.strands(lignes, 0.003, "tint_rattan", 3), 1.7)
    for t, r in ((0, 0.0066), (0.04, 0.0042), (0.55, 0.0036), (0.97, 0.004), (1, 0.0055)):
        eclaircir(k.tube(cercle(rayon(t), z + h * t, 36), r, "tint_rattan", seg=5, closed=True), 1.5)
    k.disc(0.108, 0.108, 0.006, (0, 0, z + h), "tint_rattan", r=0.002, n=28)
    ampoule(k, 0, 0, z + h, 0.045)
    k.lathe([(0, 0), (0.012, 0), (0.012, 0.012), (0.005, 0.022), (0, 0.022)], (0, 0, z + h + 0.006), "lib_brass", seg=14)
    fil(k, z + h + 0.02, -0.02, mat="lib_cotton", r=0.0032)
    cache(k, 0.05, 0.026, "lib_brass")
    k.light((0, 0, z + 0.14), intensity=6.5, distance=4.5)


@piece("suspension_papier", "Boule en papier de riz", "lighting", "lamp_ceiling", mount="ceiling", styles=["scandinave"],
       variants=[("blanc", "Blanc", "#f8f3e8"), ("sable", "Sable", "#e6d3b1"), ("terracotta", "Terracotta clair", "#dba083"), ("sauge", "Vert sauge", "#bcc6ac")],
       tags=["suspension", "boule", "papier", "japonais", "chambre", "salon", "enfant"])
def suspension_papier(k):
    rx, h, n, z = 0.215, 0.36, 19, -0.45                      # 45 cm en tout : passe dans une chambre sous 2,40 m
    a0 = math.asin(0.052 / rx)

    def profil(pas, creux):
        return [(rx * math.sin(a) * (1 - creux * (i % 2)), z + h / 2 - h / 2 * math.cos(a) / math.cos(a0)) for i, a in ((i, a0 + (math.pi - 2 * a0) * i / pas) for i in range(pas + 1))]
    peau(k, profil(2 * n, 0.017), "tint_washi", 32)
    peau(k, rentrer(profil(10, 0), 0.005), "tint_washi", 20, dedans=True)
    for zz in (z, z + h):
        k.tube(cercle(0.053, zz, 20), 0.0016, "lib_steel", seg=4, closed=True)
    k.strands([[(0.052, 0, z + h), (0.03, 0, z + h + 0.004), (0, 0, z + h + 0.004), (-0.03, 0, z + h + 0.004), (-0.052, 0, z + h)]], 0.0014, "lib_steel", 4)
    ampoule(k, 0, 0, z + h * 0.92, 0.04, douille="lib_plastic")
    fil(k, z + h * 0.92, -0.015, mat="lib_plastic")
    cache(k, 0.048, 0.024, "lib_plastic")
    k.light((0, 0, z - 0.04), "#ffd9ae", 6.5, 4.5)


@piece("suspension_trois", "Suspension à trois cônes", "lighting", "lamp_ceiling", mount="ceiling", styles=["industriel", "scandinave"], variants=LAQUES,
       tags=["suspension", "trois", "cônes", "barre", "table", "salle à manger", "îlot", "cuisine"])
def suspension_trois(k):
    k.plate(0.96, 0.07, 0.026, (0, 0, -0.026), "tint_lacquer", corner=0.034, r=0.004, n=8)
    for i, x in enumerate((-0.36, 0, 0.36)):
        z, debut = (-0.66, -0.72, -0.63)[i], len(k.parts)
        coque(k, [(0.1, z), (0.0995, z + 0.012), (0.064, z + 0.098), (0.034, z + 0.166), (0.026, z + 0.172)], "tint_lacquer", seg=32, bord=0.0022)
        k.lathe([(0, z + 0.169), (0.027, z + 0.169), (0.0275, z + 0.174), (0.0275, z + 0.206), (0.024, z + 0.211), (0, z + 0.211)], (0, 0, 0), "lib_brass", seg=20)
        ampoule(k, 0, 0, z + 0.15, 0.03, seg=14)
        fil(k, z + 0.21, -0.024)
        k.group(debut, (x, 0, 0))
    k.light((0, 0, -0.7), intensity=7.5, distance=4.5)


@piece("suspension_globe_laiton", "Suspension globe et cercle", "lighting", "lamp_ceiling", mount="ceiling", styles=["classique", "scandinave"], variants=METAUX,
       tags=["suspension", "globe", "opale", "cercle", "laiton", "entrée", "salon", "salle à manger"])
def suspension_globe_laiton(k):
    c, grand, r = -0.545, 0.19, 0.112                         # centre commun du globe et du cercle
    cache(k, 0.055, 0.028, "tint_brass")
    k.tube([(0, 0, -0.024), (0, 0, c + grand)], 0.0052, "tint_brass", seg=10)
    k.sphere(0.0115, (0, 0, c + grand - 0.0115), "tint_brass", sub=2)
    k.tube([(grand * math.sin(a), 0, c + grand * math.cos(a)) for a in (math.tau * i / 56 for i in range(56))], 0.0058, "tint_brass", seg=8, closed=True)
    k.tube([(0, 0, c + grand), (0, 0, c + r)], 0.0045, "tint_brass", seg=8)
    k.lathe([(0, 0.026), (0.012, 0.026), (0.016, 0.02), (0.036, 0.008), (0.044, -0.006), (0.0435, -0.009), (0, -0.009)], (0, 0, c + r), "tint_brass", seg=28)
    peau(k, [(r * math.sin(a), c - r * math.cos(a)) for a in (math.pi * i / 18 for i in range(18))], "lib_opal", 32)
    k.light((0, 0, c - r - 0.03), "#ffe0b8", 6.5, 4.5)


@piece("lustre_classique", "Lustre à six bras", "lighting", "lamp_ceiling", mount="ceiling", styles=["classique"], variants=METAUX,
       tags=["lustre", "bras", "abat-jour", "salon", "salle à manger", "ancien", "laiton"])
def lustre_classique(k):
    z = -0.73
    fut = [(0, 0), (0.008, 0.004), (0.017, 0.016), (0.01, 0.03), (0.012, 0.036), (0.034, 0.052), (0.046, 0.074), (0.036, 0.096), (0.016, 0.112), (0.013, 0.13), (0.022, 0.146),
           (0.024, 0.158), (0.014, 0.172), (0.011, 0.2), (0.014, 0.25), (0.024, 0.274), (0.022, 0.288), (0.01, 0.304), (0.008, 0.33), (0, 0.334)]
    k.lathe(fut, (0, 0, z), "tint_brass", seg=22)
    bras = []
    for i in range(6):
        a = math.tau * i / 6 + 0.26
        c, s, debut = math.cos(a), math.sin(a), len(k.parts)
        bras.append([(c * r, s * r, z + zz) for r, zz in ((0.03, 0.084), (0.075, 0.056), (0.125, 0.036), (0.18, 0.034), (0.228, 0.054), (0.256, 0.094), (0.26, 0.128))])
        k.lathe([(0, 0), (0.008, 0), (0.026, 0.008), (0.031, 0.014), (0.03, 0.017), (0.012, 0.014), (0.0095, 0.018), (0.0095, 0.066), (0, 0.066)], (0, 0, 0.122), "tint_brass", seg=12)
        k.lathe([(0.008, 0), (0.0125, 0.012), (0.012, 0.024), (0.004, 0.042), (0, 0.048)], (0, 0, 0.186), "lib_bulb", seg=9)
        abat = [(0.066, 0.178), (0.04, 0.262)]
        peau(k, abat, "lib_shade", 20)
        peau(k, [(r - 0.0015, zz) for r, zz in abat], "lib_shade", 20, dedans=True)
        k.group(debut, (c * 0.26, s * 0.26, z))
    k.strands([smooth_path(b, 0.03) for b in bras], 0.0052, "tint_brass", 6)
    k.strands([[(c * 0.02, s * 0.02, z + 0.268), (c * 0.06, s * 0.06, z + 0.232), (c * 0.115, s * 0.115, z + 0.176), (c * 0.15, s * 0.15, z + 0.1), (c * 0.165, s * 0.165, z + 0.036)] for c, s in ((math.cos(a), math.sin(a)) for a in (math.tau * i / 6 + 0.26 for i in range(6)))], 0.0026, "tint_brass", 5)
    maillons, zz = [], z + 0.326
    while zz < -0.04:                                         # chaîne : maillons ovales, tournés d'un quart à chaque fois
        q = len(maillons) % 2
        maillons.append([((0.0085 * math.cos(b)) * (1 - q), (0.0085 * math.cos(b)) * q, zz + 0.0145 + 0.0145 * math.sin(b)) for b in (math.tau * j / 9 for j in range(9))])
        zz += 0.0245
    k.strands(maillons, 0.0021, "tint_brass", 4, closed=True)
    cache(k, 0.055, 0.034, "tint_brass")
    k.light((0, 0, z + 0.02), intensity=7.5, distance=4.8)


# --------------------------------------------------------------------------- plafonniers

@piece("plafonnier_rond", "Plafonnier opale cerclé de bois", "lighting", "lamp_ceiling", mount="ceiling", styles=["scandinave"], variants=[*BOIS, ("blanc", "Blanc", "#efece5")],
       tags=["plafonnier", "rond", "opale", "bois", "couloir", "chambre", "entrée", "salle de bain"])
def plafonnier_rond(k):
    r = 0.19
    k.disc(r * 2 - 0.004, r * 2 - 0.004, 0.012, (0, 0, -0.012), "lib_plastic", r=0.002, n=40)
    peau(k, [(0, -0.098), (0.055, -0.0965), (0.105, -0.091), (0.145, -0.081), (0.17, -0.068), (0.179, -0.055), (0.18, -0.012)], "lib_opal", 40)
    k.loft([cercle(a, zz, 48) for a, zz in ((r - 0.008, -0.052), (r + 0.007, -0.054), (r + 0.01, -0.051), (r + 0.01, -0.004), (r + 0.008, -0.0005), (r - 0.008, -0.0005))], "tint_oak", caps=(False, False))
    peau(k, [(r - 0.0082, -0.052), (r - 0.0078, -0.0005)], "tint_oak", 48, dedans=True)
    k.light((0, 0, -0.16), "#ffe3bf", 6.5, 4.5)


@piece("plafonnier_lin", "Plafonnier abat-jour en lin", "lighting", "lamp_ceiling", mount="ceiling", styles=["classique", "scandinave"], variants=TOILES,
       tags=["plafonnier", "abat-jour", "lin", "tambour", "chambre", "couloir", "salon"])
def plafonnier_lin(k):
    z, h, r = -0.29, 0.21, 0.225
    toile(k, r, r, z, h, "tint_shade", 48, galon="#d9c8a9")
    k.disc(2 * r - 0.012, 2 * r - 0.012, 0.004, (0, 0, z + 0.01), "lib_opal", r=0.001, n=44)
    k.lathe([(0, -0.022), (0.005, -0.02), (0.008, -0.013), (0.0045, -0.006), (0.014, -0.0025), (0.014, 0), (0, 0)], (0, 0, z + 0.01), "lib_brass", seg=16)
    k.tube([(0, 0, z + 0.012), (0, 0, -0.02)], 0.0055, "lib_brass", seg=10)
    cache(k, 0.06, 0.026, "lib_brass")
    k.light((0, 0, z - 0.03), intensity=6.5, distance=4.5)


@piece("spots_rail", "Rail de quatre spots", "lighting", "lamp_ceiling", mount="ceiling", styles=["industriel", "scandinave"], variants=MATS,
       tags=["spots", "rail", "projecteurs", "orientable", "couloir", "cuisine", "salon", "tableau"])
def spots_rail(k):
    k.box((1.1, 0.034, 0.02), (0, 0, -0.02), "tint_metal_black", r=0.0015)
    k.box((1.094, 0.012, 0.0012), (0, 0, -0.0211), "lib_plastic_dark", r=0)
    k.box((0.13, 0.036, 0.024), (-0.488, 0, -0.024), "tint_metal_black", r=0.002)
    for x, penche, cap in ((-0.36, 34, -28), (-0.07, 26, 16), (0.2, 36, 196), (0.46, 28, 24)):
        debut = len(k.parts)
        k.box((0.075, 0.026, 0.02), (0, 0, -0.041), "tint_metal_black", r=0.002)
        k.cyl(0.0065, 0.0065, 0.034, (0, 0, -0.074), "tint_metal_black", seg=12, bevel=0.0006)
        k.sphere(0.0095, (0, 0, -0.0845), "tint_metal_black", sub=2)
        tete = len(k.parts)
        k.lathe([(0, 0.088), (0.0225, 0.088), (0.0225, 0.1), (0.026, 0.1), (0.0305, 0.098), (0.0315, 0.094), (0.0315, 0.006), (0.0285, 0), (0, 0)], (0, 0, 0), "tint_metal_black", seg=24)
        k.disc(0.045, 0.045, 0.004, (0, 0, 0.0885), "lib_bulb", r=0.001, n=20)
        for zz in (0.018, 0.026, 0.034):                      # ailettes de refroidissement
            k.tube(cercle(0.0316, zz, 24), 0.0013, "tint_metal_black", seg=4, closed=True)
        k.group(tete, (0, 0, -0.045), (180, 0, 0))
        k.group(tete, (0, 0, -0.075), (penche, 0, 0))
        k.group(debut, (x, 0, 0), (0, 0, cap))
    k.light((0, -0.1, -0.24), "#ffe6c8", 7.5, 4.5)


@piece("plafonnier_rotin", "Plafonnier en rotin tressé", "lighting", "lamp_ceiling", mount="ceiling", styles=["scandinave"],
       variants=[("naturel", "Naturel", "#c69c62"), ("miel", "Miel foncé", "#8f6438"), ("noir", "Noir", "#35322e"), ("blanchi", "Blanchi", "#e6dcc8")],
       tags=["plafonnier", "rotin", "tressé", "panier", "chambre", "couloir", "entrée"])
def plafonnier_rotin(k):
    r, h, n = 0.21, 0.165, 40
    k.disc(0.3, 0.3, 0.018, (0, 0, -0.018), "lib_plastic", r=0.003, n=32)
    brins = [k.strands([[(r * math.cos(a), r * math.sin(a), -h), (r * math.cos(a), r * math.sin(a), -0.004)] for a in (math.tau * i / n for i in range(n))], 0.0031, "tint_rattan", 4)]
    tours = []
    for j, z in enumerate((0.022, 0.034, 0.046, 0.058, 0.108, 0.12, 0.132, 0.144)):
        tours.append([((r + 0.0042 * (-1) ** (i + j)) * math.cos(a), (r + 0.0042 * (-1) ** (i + j)) * math.sin(a), -z) for i, a in ((i, math.tau * i / n) for i in range(n))])
    brins.append(k.strands(tours, 0.0043, "tint_rattan", 4, closed=True))
    for cote in (-0.5, 0.5):                                  # croisillons au milieu
        brins.append(k.strands([[(r * math.cos(a + s * cote * math.tau / n), r * math.sin(a + s * cote * math.tau / n), zz) for s, zz in ((-1, -0.104), (1, -0.062))] for a in (math.tau * i / n for i in range(n))], 0.0024, "tint_rattan", 4))
    for z, e in ((-h, 0.0068), (-0.006, 0.0058)):
        brins.append(k.tube(cercle(r, z, 44), e, "tint_rattan", seg=6, closed=True))
    for o in brins:
        eclaircir(o, 1.75)
    k.disc(2 * r - 0.016, 2 * r - 0.016, 0.004, (0, 0, -h + 0.012), "lib_opal", r=0.001, n=40)
    k.light((0, 0, -h - 0.05), "#ffdcae", 6.5, 4.5)


# --------------------------------------------------------------------------- lampadaires

def bras(k, points, r, mat, lisse=0.03, seg=10):
    """Tube cintré ; r = rayon ou (départ, arrivée)."""
    pts = smooth_path(points, lisse)
    n = len(pts) - 1
    return k.tube(pts, [r[0] + (r[1] - r[0]) * i / n for i in range(n + 1)] if isinstance(r, tuple) else r, mat, seg=seg)


@piece("lampadaire_arc", "Lampadaire arc sur socle de marbre", "lighting", "lamp_floor", styles=["industriel", "classique"], variants=METAUX,
       tags=["lampadaire", "arc", "marbre", "canapé", "salon", "lecture"])
def lampadaire_arc(k):
    k.plate(0.32, 0.24, 0.095, (-0.56, 0, 0), "lib_marble", corner=0.03, r=0.006, n=6)
    k.lathe([(0, 0), (0.03, 0), (0.03, 0.006), (0.0205, 0.012), (0.0195, 0.075), (0, 0.075)], (-0.56, 0, 0.095), "tint_brass", seg=20)
    k.cyl(0.0155, 0.0155, 0.86, (-0.56, 0, 0.16), "tint_brass", seg=16, bevel=0.001)
    k.lathe([(0, 0), (0.0185, 0.001), (0.0195, 0.004), (0.0195, 0.026), (0.017, 0.03), (0, 0.03)], (-0.56, 0, 1.0), "tint_brass", seg=16)
    k.cyl(0.006, 0.006, 0.022, (-0.56, -0.018, 1.015), "tint_brass", seg=10, rot=(90, 0, 0))
    bras(k, [(-0.56, 0, 1.0), (-0.558, 0, 1.24), (-0.52, 0, 1.52), (-0.41, 0, 1.75), (-0.22, 0, 1.9), (0.0, 0, 1.95), (0.23, 0, 1.915), (0.42, 0, 1.815), (0.53, 0, 1.69)], (0.0115, 0.0095), "tint_brass", 0.045)
    x, z = 0.555, 1.405
    debut = len(k.parts)
    coque(k, [(0.17, 0), *((0.17 * math.cos(a) ** 0.9, 0.012 + 0.148 * math.sin(a)) for a in (math.radians(8.4 * i) for i in range(10))), (0.026, 0.161)], "tint_brass", seg=40)
    k.lathe([(0, 0.156), (0.027, 0.157), (0.028, 0.162), (0.028, 0.196), (0.022, 0.204), (0.0105, 0.21), (0.0105, 0.25), (0, 0.25)], (0, 0, 0), "tint_brass", seg=22)
    ampoule(k, 0, 0, 0.155, 0.036)
    k.group(debut, (x, 0, z), (0, -9, 0))
    k.sphere(0.014, (0.522, 0, 1.655), "tint_brass", sub=2)
    k.light((x, 0, z + 0.02), intensity=6.0, distance=4.2)


@piece("lampadaire_trepied", "Lampadaire trépied en bois", "lighting", "lamp_floor", styles=["scandinave"], variants=BOIS,
       tags=["lampadaire", "trépied", "bois", "abat-jour", "salon", "chambre"])
def lampadaire_trepied(k):
    for i in range(3):
        a = math.tau * i / 3 + math.pi / 2
        c, s = math.cos(a), math.sin(a)
        k.sweep([(c * 0.3, s * 0.3, 0.004), (c * 0.17, s * 0.17, 0.56), (c * 0.034, s * 0.034, 1.165)], (0.03, 0.022), "tint_oak", up=(c, s, 0.23), scale=[(0.72, 0.8), (1, 1), (0.92, 0.9)], corner=0.008, smooth=0.3)
        k.cyl(0.0095, 0.0105, 0.006, (c * 0.301, s * 0.301, 0), "lib_rubber", seg=12)
        k.strands([[(c * 0.156, s * 0.156, 0.605), (0, 0, 0.605)]], 0.0032, "lib_brass", 6)
    k.lathe([(0, 0), (0.012, 0.001), (0.0145, 0.006), (0.0145, 0.013), (0.008, 0.018), (0, 0.02)], (0, 0, 0.595), "lib_brass", seg=16)
    k.lathe([(0, 0), (0.044, 0), (0.0475, 0.003), (0.0475, 0.03), (0.044, 0.034), (0, 0.034)], (0, 0, 1.13), "lib_brass", seg=28)
    k.cyl(0.0065, 0.0065, 0.22, (0, 0, 1.16), "lib_brass", seg=10)
    ampoule(k, 0, 0, 1.2, 0.034, vers=1)
    debut = len(k.parts)
    toile(k, 0.235, 0.195, 1.2, 0.29, "lib_shade", 44)
    k.group(debut)
    k.light((0, 0, 1.34), intensity=5.5, distance=4.2)


@piece("liseuse", "Liseuse à bras réglable", "lighting", "lamp_floor", styles=["industriel", "scandinave"], variants=[*MATS[:2], ("laiton", "Laiton", "#b8904f"), ("sauge", "Vert sauge", "#8b9a80")],
       tags=["liseuse", "lampadaire", "lecture", "orientable", "fauteuil", "bureau", "chambre"])
def liseuse(k):
    k.lathe([(0, 0), (0.122, 0), (0.127, 0.004), (0.127, 0.014), (0.121, 0.019), (0.02, 0.024), (0.0125, 0.04), (0, 0.04)], (0, 0, 0), "tint_metal_black", seg=44)
    k.cyl(0.0085, 0.0085, 1.2, (0, 0, 0.03), "tint_metal_black", seg=14, bevel=0.001)
    k.lathe([(0, 0), (0.007, 0.001), (0.0085, 0.006), (0.005, 0.013), (0, 0.014)], (0, 0, 1.228), "lib_brass", seg=14)
    z, a = 1.13, math.radians(24)                             # genouillère : le bras coulisse et bascule
    k.cyl(0.0145, 0.0145, 0.036, (0, 0, z - 0.018), "lib_brass", seg=18)
    k.cyl(0.0125, 0.0125, 0.03, (0, -0.008, z), "lib_brass", seg=18, rot=(90, 0, 0))
    k.lathe([(0, 0), (0.013, 0), (0.0145, 0.003), (0.0145, 0.011), (0.011, 0.014), (0, 0.0145)], (0, -0.036, z), "tint_metal_black", seg=16, rot=(90, 0, 0))
    debut = len(k.parts)
    k.tube([(-0.17, 0, 0), (0.33, 0, 0)], 0.0055, "tint_metal_black", seg=10)
    k.cyl(0.0165, 0.0165, 0.06, (-0.215, 0, 0), "tint_metal_black", seg=20, rot=(0, 90, 0))
    k.sphere(0.0125, (0.335, 0, -0.0125), "lib_brass", sub=2)
    k.group(debut, (0, -0.022, z), (0, -math.degrees(a), 0))
    x, zt = 0.335 * math.cos(a), z + 0.335 * math.sin(a)
    debut = len(k.parts)
    coque(k, [(0.066, -0.142), (0.0655, -0.132), (0.052, -0.08), (0.036, -0.04), (0.024, -0.022)], "tint_metal_black", seg=32, bord=0.002)
    k.lathe([(0, -0.026), (0.0245, -0.025), (0.025, -0.02), (0.025, 0.012), (0.02, 0.018), (0, 0.018)], (0, 0, 0), "tint_metal_black", seg=22)
    ampoule(k, 0, 0, -0.026, 0.024, seg=12)
    k.group(debut, (x, -0.022, zt - 0.006), (18, 24, 0))
    k.light((x + 0.03, -0.06, zt - 0.13), intensity=4.5, distance=3.4)


@piece("lampadaire_papier", "Lampadaire colonne en papier", "lighting", "lamp_floor", styles=["scandinave"],
       variants=[("blanc", "Blanc", "#f8f3e8"), ("sable", "Sable", "#e6d3b1"), ("terracotta", "Terracotta clair", "#dba083"), ("sauge", "Vert sauge", "#bcc6ac")],
       tags=["lampadaire", "papier", "japonais", "colonne", "chambre", "salon"])
def lampadaire_papier(k):
    z0, h, n = 0.1, 1.2, 39                                   # trois galets de papier empilés sur un cerclage de fil

    def rayon(t):
        for a, b, r in ((0, 0.4, 0.158), (0.4, 0.68, 0.125), (0.68, 1.001, 0.146)):
            if a <= t < b:
                u = (t - a) / (b - a)
                return 0.078 + (r - 0.078) * max(0.0, 1 - abs(2 * u - 1) ** 2.6) ** 0.62
        return 0.078
    peau(k, [(rayon(i / (2 * n)) * (1 - 0.018 * (i % 2)), z0 + h * i / (2 * n)) for i in range(2 * n + 1)], "tint_washi", 26)
    peau(k, [(rayon(i / 12) - 0.006, z0 + h * i / 12) for i in range(13)], "tint_washi", 16, dedans=True)
    for r, z in ((0.079, z0), (0.079, z0 + h), (rayon(0.4) + 0.001, z0 + 0.4 * h), (rayon(0.68) + 0.001, z0 + 0.68 * h)):
        k.tube(cercle(r, z, 28), 0.002, "lib_metal_black", seg=5, closed=True)
    pieds = []
    for i in range(3):
        a = math.tau * i / 3 + 0.5
        c, s = math.cos(a), math.sin(a)
        pieds.append([(c * 0.078, s * 0.078, z0 + 0.06), (c * 0.08, s * 0.08, z0), (c * 0.125, s * 0.125, 0.004)])
    k.strands(pieds, 0.0042, "lib_metal_black", 6)
    k.strands([[(0.078 * math.cos(a), 0.078 * math.sin(a), z0), (0, 0, z0 + 0.004)] for a in (math.tau * i / 3 + 0.5 for i in range(3))], 0.002, "lib_metal_black", 4)
    ampoule(k, 0, 0, z0 + 0.02, 0.034, vers=1, douille="lib_plastic_dark", seg=12)
    k.light((0, 0, z0 + 0.75), "#ffd9ae", 5.0, 4.0)


# --------------------------------------------------------------------------- lampes à poser

@piece("lampe_ceramique", "Lampe en céramique cannelée", "lighting", "lamp_table", mount="surface", styles=["scandinave", "classique"],
       variants=[("blanc", "Blanc", "#f2eee5"), ("sauge", "Vert sauge", "#9dab92"), ("terracotta", "Terracotta", "#bd7757"), ("nuit", "Bleu nuit", "#48597a")],
       tags=["lampe", "céramique", "chevet", "abat-jour", "table", "chambre", "salon"])
def lampe_ceramique(k):
    n, rangs = 66, []                                         # 22 cannelures arrondies, qui meurent au pied et au col
    ventre = [(p.x, p.z) for p in smooth_path([(0.058, 0, 0.012), (0.074, 0, 0.042), (0.09, 0, 0.082), (0.0945, 0, 0.118), (0.088, 0, 0.156), (0.066, 0, 0.196), (0.039, 0, 0.221), (0.026, 0, 0.232)], 0.021)]
    for r, z in ((0.05, 0), (0.0555, 0.003), *ventre, (0.0235, 0.244), (0.0245, 0.25)):
        creux = 0.075 * r * min(1, max(0, (z - 0.012) / 0.04)) * min(1, max(0, (0.222 - z) / 0.05))
        rangs.append([((r - creux * (0, 0.3, 1)[i % 3]) * math.cos(math.tau * i / n), (r - creux * (0, 0.3, 1)[i % 3]) * math.sin(math.tau * i / n), z) for i in range(n)])
    k.loft(rangs, "tint_ceramic", soft=True)
    k.lathe([(0, 0), (0.0165, 0), (0.0165, 0.012), (0.008, 0.018), (0.0065, 0.05), (0, 0.05)], (0, 0, 0.249), "lib_brass", seg=18)
    ampoule(k, 0, 0, 0.298, 0.028, vers=1, seg=12)
    toile(k, 0.17, 0.115, 0.285, 0.2, "lib_shade", 40)
    k.lathe([(0, 0), (0.005, 0.002), (0.0068, 0.009), (0.004, 0.015), (0, 0.0165)], (0, 0, 0.466), "lib_brass", seg=12)
    k.light((0, 0, 0.38), intensity=3.0, distance=3.0)


@piece("lampe_bois", "Lampe en bois tourné", "lighting", "lamp_table", mount="surface", styles=["scandinave", "classique"], variants=[*BOIS, ("blanc", "Blanc", "#efece5")],
       tags=["lampe", "bois", "tourné", "boules", "chevet", "abat-jour", "chambre"])
def lampe_bois(k):
    profil = [(0.066, 0), (0.0685, 0.003), (0.0685, 0.015), (0.064, 0.02), (0.026, 0.024)]
    for c, r in ((0.062, 0.042), (0.136, 0.036), (0.198, 0.03)):  # trois boules de plus en plus petites
        profil += [(r * math.cos(a), c + r * math.sin(a)) for a in (math.radians(-58 + 116 * i / 7) for i in range(8))]
    profil += [(0.013, 0.228), (0.0125, 0.242), (0.0165, 0.246), (0.0165, 0.254)]
    k.loft([cercle(r, z, 30) for r, z in profil], "tint_oak", grain=2)
    k.lathe([(0, 0), (0.0125, 0), (0.0125, 0.006), (0.0055, 0.012), (0.0055, 0.034), (0, 0.034)], (0, 0, 0.253), "lib_brass", seg=16)
    ampoule(k, 0, 0, 0.286, 0.028, vers=1, seg=12)
    toile(k, 0.13, 0.13, 0.272, 0.17, "lib_shade", 40)
    k.light((0, 0, 0.35), intensity=2.8, distance=2.8)


@piece("lampe_champignon", "Lampe champignon", "lighting", "lamp_table", mount="surface", styles=["scandinave", "industriel"],
       variants=[("terracotta", "Terracotta", "#bf6d4a"), ("creme", "Crème", "#f0e7d6"), ("ocre", "Ocre", "#d2a043"), ("sauge", "Vert sauge", "#8f9f86")],
       tags=["lampe", "champignon", "métal", "rétro", "chevet", "bureau", "chambre", "enfant"])
def lampe_champignon(k):
    k.lathe([(0, 0), (0.078, 0), (0.081, 0.003), (0.081, 0.007), (0.076, 0.012), (0.05, 0.022), (0.031, 0.042), (0.0235, 0.075), (0.022, 0.12), (0.0245, 0.165), (0.031, 0.186), (0, 0.186)], (0, 0, 0), "tint_lacquer", seg=36)
    coque(k, [(0.142, 0.186), *((0.142 * math.cos(a) ** 0.8, 0.198 + 0.104 * math.sin(a)) for a in (math.radians(9 * i) for i in range(10))), (0, 0.3025)], "tint_lacquer", seg=44)
    peau(k, [(0.03, 0.18), (0.075, 0.186), (0.128, 0.2)], "lib_opal", 36)
    k.lathe([(0, 0), (0.0052, 0), (0.0052, 0.004), (0.0035, 0.0065), (0, 0.007)], (0, 0, 0.302), "lib_brass", seg=12)
    k.lathe([(0, 0), (0.0065, 0), (0.0065, 0.005), (0.005, 0.0065), (0, 0.007)], (0, -0.058, 0.0155), "lib_brass", seg=12)
    k.light((0, 0, 0.15), "#ffdcae", 2.8, 2.8)


@piece("lampe_bureau", "Lampe de bureau articulée", "lighting", "lamp_table", mount="surface", styles=["industriel", "scandinave"],
       variants=[("noir", "Noir mat", "#2e2f31"), ("blanc", "Blanc", "#f0ede6"), ("sauge", "Vert sauge", "#8f9f86"), ("rouge", "Rouge brique", "#a8483a")],
       tags=["lampe", "bureau", "articulée", "orientable", "travail", "métal"])
def lampe_bureau(k):
    k.lathe([(0, 0), (0.083, 0), (0.0865, 0.004), (0.0865, 0.014), (0.081, 0.02), (0.018, 0.024), (0.014, 0.036), (0, 0.036)], (0.1, 0, 0), "tint_lacquer", seg=40)
    a, b, c = (0.1, 0.05), (0.2, 0.31), (-0.075, 0.415)       # pied, coude, tête, dans le plan XZ
    for (x0, z0), (x1, z1), y in ((a, b, 0.0095), (b, c, 0.0095)):
        k.strands([[(x0, s * y, z0), (x1, s * y, z1)] for s in (-1, 1)], 0.0034, "tint_lacquer", 8, caps=True)
    for (x, z), r in ((a, 0.0145), (b, 0.0165), (c, 0.0135)):  # rotules et leurs écrous
        k.cyl(r, r, 0.012, (x, 0.006, z), "tint_lacquer", seg=20, rot=(90, 0, 0))
        k.strands([[(x, -0.0165, z), (x, 0.0165, z)]], 0.0042, "lib_steel", 8, caps=True)
        k.cyl(0.007, 0.007, 0.005, (x, -0.0135, z), "lib_steel", seg=6, bevel=0.0006, rot=(90, 0, 0))
    ressorts = []
    for (x0, z0), (x1, z1), e in ((a, b, 0.016), (b, c, 0.016)):
        dx, dz = x1 - x0, z1 - z0
        n = math.hypot(dx, dz)
        ux, uz, tours = dx / n, dz / n, 13
        for s in (-1, 1):
            axe = [(x0 + ux * (0.022 + 0.1 * t) - uz * e, z0 + uz * (0.022 + 0.1 * t) + ux * e) for t in (i / (tours * 6) for i in range(tours * 6 + 1))]
            ressorts.append([(x + 0.0036 * math.cos(math.tau * i / 6) * -uz, s * 0.0045 + 0.0036 * math.sin(math.tau * i / 6), z + 0.0036 * math.cos(math.tau * i / 6) * ux) for i, (x, z) in enumerate(axe)])
            ressorts.append([(x0 + ux * 0.122 - uz * e, s * 0.0045, z0 + uz * 0.122 + ux * e), (x0 + ux * 0.2, s * 0.002, z0 + uz * 0.2)])
    k.strands(ressorts, 0.0008, "lib_steel", 3)
    debut = len(k.parts)
    coque(k, [(0.074, -0.128), (0.0735, -0.118), (0.064, -0.082), (0.044, -0.052), (0.027, -0.038)], "tint_lacquer", seg=36, bord=0.0022)
    k.lathe([(0, -0.041), (0.0275, -0.04), (0.0275, 0.004), (0.022, 0.01), (0, 0.01)], (0, 0, 0), "tint_lacquer", seg=22)
    ampoule(k, 0, 0, -0.038, 0.027, seg=12)
    k.group(debut, (c[0] - 0.018, 0, c[1] - 0.012), (0, 20, 0))
    k.light((c[0] - 0.06, 0, c[1] - 0.13), intensity=3.2, distance=2.8)


@piece("lampe_globe", "Lampe globe sur socle rond", "lighting", "lamp_table", mount="surface", styles=["scandinave", "classique"], variants=[*BOIS, ("blanc", "Blanc", "#efece5")],
       tags=["lampe", "globe", "opale", "bois", "chevet", "veilleuse", "chambre", "salon"])
def lampe_globe(k):
    k.loft([cercle(r, z, 36) for r, z in ((0.061, 0), (0.064, 0.003), (0.064, 0.044), (0.061, 0.048), (0.044, 0.048), (0.041, 0.042))], "tint_oak", grain=0)
    k.lathe([(0.0385, 0), (0.0425, 0), (0.0425, 0.013), (0.0385, 0.013), (0.0385, 0)], (0, 0, 0.0415), "lib_brass", seg=30)
    r, c = 0.088, 0.128
    peau(k, [(r * math.sin(a), c - r * math.cos(a)) for a in (0.42 + (math.pi - 0.42) * i / 18 for i in range(19))], "lib_opal", 34)
    k.lathe([(0, 0), (0.0055, 0), (0.0055, 0.004), (0, 0.005)], (0, -0.0635, 0.024), "lib_brass", seg=12, rot=(90, 0, 0))
    k.light((0, 0, c + r + 0.02), "#ffe0b8", 2.6, 2.8)


@piece("lampe_laiton", "Lampe laiton à abat-jour plissé", "lighting", "lamp_table", mount="surface", styles=["classique"], variants=TOILES,
       tags=["lampe", "laiton", "plissé", "abat-jour", "chevet", "console", "ancien", "chambre", "salon"])
def lampe_laiton(k):
    k.lathe([(0, 0), (0.066, 0), (0.0685, 0.003), (0.0685, 0.009), (0.062, 0.0135), (0.05, 0.0165), (0.046, 0.024), (0.022, 0.031), (0.0125, 0.042), (0.0095, 0.062), (0.0135, 0.078), (0.0085, 0.09),
             (0.0075, 0.2), (0.0125, 0.21), (0.0145, 0.219), (0.0085, 0.231), (0.0065, 0.27), (0, 0.27)], (0, 0, 0), "lib_brass", seg=30)
    ampoule(k, 0, 0, 0.266, 0.026, vers=1, seg=12)
    toile(k, 0.148, 0.078, 0.252, 0.15, "tint_shade", 40, plis=46, galon="#e2d3b6")
    k.strands([[(0.02, -0.004, 0.262), (0.034, -0.012, 0.258), (0.034, -0.012, 0.2)]], 0.0009, "lib_brass", 4)
    k.sphere(0.0036, (0.034, -0.012, 0.194), "lib_brass", sub=1)
    k.light((0, 0, 0.33), intensity=2.8, distance=2.8)


# --------------------------------------------------------------------------- murs

@piece("applique_laiton", "Applique globe en laiton", "lighting", "lamp_wall", mount="wall", mount_height=1.5, styles=["classique", "scandinave"], variants=METAUX,
       tags=["applique", "globe", "opale", "laiton", "couloir", "chambre", "salle de bain", "tête de lit"])
def applique_laiton(k):
    k.lathe([(0, 0), (0.054, 0), (0.0565, 0.003), (0.0565, 0.009), (0.05, 0.0145), (0.02, 0.0175), (0, 0.018)], (0, 0, 0), "tint_brass", seg=36, rot=(90, 0, 0))
    bras(k, [(0, -0.012, 0), (0, -0.06, -0.004), (0, -0.1, -0.03), (0, -0.112, -0.062)], 0.0062, "tint_brass", 0.016)
    k.lathe([(0, 0), (0.01, 0.002), (0.0125, 0.008), (0.0125, 0.012), (0.034, 0.018), (0.041, 0.027), (0.0415, 0.034), (0.0385, 0.034), (0, 0.03)], (0, -0.112, -0.078), "tint_brass", seg=26)
    r, c = 0.066, 0.016
    peau(k, [(r * math.sin(a), c - r * math.cos(a)) for a in (0.6 + (math.pi - 0.6) * i / 15 for i in range(16))], "lib_opal", 30)
    k.group(len(k.parts) - 1, (0, -0.112, 0))
    k.sphere(0.0062, (0, -0.018, -0.03), "tint_brass", sub=1)
    k.light((0, -0.13, 0.11), "#ffe0b8", 3.2, 3.0)


@piece("applique_bras", "Applique à bras pivotant", "lighting", "lamp_wall", mount="wall", mount_height=1.3, styles=["industriel", "scandinave"], variants=[*MATS[:2], ("laiton", "Laiton", "#b8904f"), ("sauge", "Vert sauge", "#8b9a80")],
       tags=["applique", "bras", "pivotant", "liseuse", "tête de lit", "chambre", "bureau", "lecture"])
def applique_bras(k):
    k.box((0.055, 0.02, 0.17), (0, -0.01, 0), "tint_metal_black", r=0.004)
    for z in (0.035, 0.135):
        k.cyl(0.0095, 0.0095, 0.022, (0, -0.032, z - 0.011), "lib_brass", seg=16)
        k.strands([[(0, -0.018, z), (0, -0.034, z)]], 0.006, "tint_metal_black", 8)
    k.cyl(0.0052, 0.0052, 0.128, (0, -0.032, 0.021), "tint_metal_black", seg=10)
    a = math.radians(-58)                                     # bras rabattu de côté, tête tournée vers la page
    bout = (0.36 * math.cos(a), -0.032 + 0.36 * math.sin(a))
    k.strands([[(0, -0.032, 0.135), (*bout, 0.135)], [(0, -0.032, 0.035), (0.2 * math.cos(a), -0.032 + 0.2 * math.sin(a), 0.135)]], 0.0048, "tint_metal_black", 8, caps=True)
    k.cyl(0.0085, 0.0085, 0.03, (*bout, 0.118), "lib_brass", seg=16)
    debut = len(k.parts)
    coque(k, [(0.068, -0.1), (0.0675, -0.09), (0.046, -0.02), (0.026, 0.026)], "tint_metal_black", seg=32, bord=0.002)
    k.lathe([(0, 0.022), (0.0265, 0.023), (0.0265, 0.05), (0.022, 0.056), (0.008, 0.058), (0.006, 0.078), (0, 0.078)], (0, 0, 0), "tint_metal_black", seg=22)
    ampoule(k, 0, 0, 0.02, 0.026, seg=12)
    k.group(debut, (*bout, 0.05), (14, 6, 0))
    k.light((bout[0], bout[1] - 0.02, -0.08), intensity=3.2, distance=3.0)


@piece("guirlande_lumineuse", "Guirlande de boules en coton", "lighting", "decor", mount="wall", mount_height=1.6, styles=["scandinave"],
       variants=[("ecru", "Écru", "#f4ead8"), ("rose", "Rose poudré", "#e6b9aa"), ("ocre", "Ocre", "#dcb068"), ("sauge", "Vert sauge", "#b4c1a4")],
       tags=["guirlande", "lumineuse", "boules", "coton", "chambre", "enfant", "tête de lit"])
def guirlande_lumineuse(k):
    long, pointes, fleches = 2.0, (-1.0, -0.36, 0.34, 1.0), (0.17, 0.22, 0.16)
    ligne = []
    for (x0, x1), f in zip(zip(pointes, pointes[1:]), fleches):  # le fil pend d'un clou à l'autre
        ligne += [(x0 + (x1 - x0) * i / 14, -0.012 - 0.018 * math.sin(math.pi * i / 14), 0.3 - f * (1 - (2 * i / 14 - 1) ** 2)) for i in range(14)]
    ligne.append((pointes[-1], -0.012, 0.3))
    k.tube(ligne, 0.0017, "lib_cotton", seg=5)
    k.tube([(1.0, -0.012, 0.3), (1.006, -0.01, 0.16), (1.0, -0.01, 0.0)], 0.0017, "lib_cotton", seg=5, smooth=0.05)
    for x in pointes:
        k.cyl(0.0052, 0.0052, 0.004, (x, 0, 0.302), "lib_brass", seg=10, rot=(90, 0, 0))
        k.strands([[(x, 0, 0.302), (x, -0.02, 0.303), (x, -0.021, 0.308)]], 0.0016, "lib_brass", 5)
    tons = ("#ffffff", "#ece4d8", "#ffffff", "#d9cbb9")
    for i in range(16):
        q = (i + 0.5) / 16 * (len(ligne) - 1)
        p, n, f = ligne[int(q)], ligne[int(q) + 1], q % 1
        x, y, z = (a + (b - a) * f for a, b in zip(p, n))
        k.sphere(0.03, (x, min(y, -0.012) - 0.018, z - 0.058), "tint_washi", scale=(1, 1, 1.02), sub=2, color=tons[i % 4])
    k.light((0, -0.32, 0.12), "#ffd9ae", 2.2, 3.2)
