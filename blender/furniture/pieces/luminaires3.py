"""Luminaires, suite : appliques (dont la lanterne de façade) et lampes à poser.

Une applique touche le mur en y = 0, tout part vers -Y ; mount_height est la hauteur de son point le plus bas. (Suspensions et lampadaires :
luminaires2.py.)
"""
import math

from mathutils import Vector

from kit import at_z, piece, rounded_rect, smooth_path
from pieces.luminaires import LAQUES, METAUX, TOILES, ampoule, cercle, coque, eclaircir, peau
from pieces.luminaires2 import enfiler, perles, plisser
from pieces.salon import semis

ROTINS = [("naturel", "Naturel", "#d4a86c"), ("miel", "Miel foncé", "#8f6438"), ("noir", "Noir", "#35322e"), ("blanchi", "Blanchi", "#e9dfcc")]
FERS = [("noir", "Noir", "#292b2d"), ("bronze", "Bronze", "#5f4f3d"), ("sapin", "Vert sapin", "#40544a"), ("blanc", "Blanc", "#ebe8e0")]
PLATRES = [("blanc", "Blanc", "#f3eee4"), ("sable", "Sable", "#dccbb0"), ("terracotta", "Terracotta", "#c17f61"), ("sauge", "Vert sauge", "#a6b19b")]
AVANT = Vector((0, -1, 0))


# --------------------------------------------------------------------------- appliques

def rotule(k, at, r, e, mat):
    """Articulation à friction : deux coquilles serrées par un écrou de chaque côté, axe le long de Y ; e = demi-épaisseur."""
    x, y, z = at
    k.lathe([(0, -e), (0.62 * r, -e), (0.9 * r, -0.74 * e), (r, -0.35 * e), (r, -0.06 * e), (0.93 * r, 0), (r, 0.06 * e), (r, 0.35 * e), (0.9 * r, 0.74 * e), (0.62 * r, e), (0, e)], at, mat, seg=22, rot=(90, 0, 0))
    for s in (-1, 1):
        k.lathe([(0, 0), (0.0064, 0), (0.0064, 0.003), (0.0048, 0.0044), (0.0026, 0.0064), (0, 0.0066)], (x, y + s * e, z), "lib_steel", seg=6, rot=(-90 * s, 0, 0))


@piece("applique_articulee", "Applique articulée", "lighting", "lamp_wall", mount="wall", mount_height=1.25, styles=["industriel", "retro", "contemporain"], variants=LAQUES,
       tags=["applique", "articulée", "bras", "orientable", "liseuse", "lecture", "atelier", "tête de lit", "chambre", "bureau", "salon"])
def applique_articulee(k):
    m, z0, l1, a1, l2, a2 = "tint_lacquer", 0.06, 0.23, math.radians(64), 0.26, math.radians(-16)
    k.lathe([(0, 0), (0.056, 0), (0.0585, 0.003), (0.0585, 0.008), (0.054, 0.0145), (0.03, 0.024), (0.0165, 0.03), (0.0135, 0.036), (0.0135, 0.056), (0, 0.056)], (0, 0, z0), m, seg=36, rot=(90, 0, 0))
    semis(k, [(Vector((s * 0.043, -0.0185, z0)), Vector((s * 0.42, -1, 0)).normalized()) for s in (-1, 1)], 0.0044, 0.0024, "lib_steel", 10)
    k.lathe([(0, 0), (0.0062, 0), (0.0062, 0.003), (0.0032, 0.0045), (0.0026, 0.013), (0.0036, 0.0165), (0, 0.018)], (0, -0.019, z0 - 0.036), "lib_brass", seg=12, rot=(72, 0, 0))          # interrupteur à bascule
    debut = len(k.parts)
    p0 = Vector((0, 0, 0))
    p1 = Vector((l1 * math.cos(a1), 0, l1 * math.sin(a1)))
    p2 = p1 + Vector((l2 * math.cos(a2), 0, l2 * math.sin(a2)))
    for p, r in ((p0, 0.0215), (p1, 0.0205), (p2, 0.019)):
        rotule(k, p, r, 0.0145, m)
    for a, b in ((p0, p1), (p1, p2)):
        u = (b - a).normalized()
        k.tube([a + u * 0.017, b - u * 0.017], 0.0068, m, seg=12)
        for q in (a + u * 0.0205, b - u * 0.0305):           # viroles
            k.tube([q, q + u * 0.01], 0.0083, "lib_steel", seg=12)
    tete = len(k.parts)
    k.lathe([(0.0062, 0.012), (0.0062, 0.032), (0.0085, 0.0335), (0.0225, 0.0365), (0.0262, 0.041), (0.0264, 0.048), (0.02, 0.048)], (0, 0, 0), m, seg=24, rot=(180, 0, 0))
    coque(k, [(0.071, -0.162), (0.0698, -0.153), (0.063, -0.126), (0.049, -0.099), (0.034, -0.082), (0.0268, -0.073), (0.0262, -0.066), (0.0262, -0.046)], m, seg=36, bord=0.002)
    k.strands([[(0.0264 * math.cos(a), 0.0264 * math.sin(a), -0.0665), (0.0264 * math.cos(a), 0.0264 * math.sin(a), -0.0535)] for a in (math.tau * i / 12 for i in range(12))], 0.0013, "lib_plastic_dark", 4)   # ouïes
    k.tube([(0.026, 0, -0.05), (0.043, 0, -0.046), (0.0535, 0, -0.054), (0.0535, 0, -0.072), (0.046, 0, -0.082), (0.0345, 0, -0.0825)], 0.0026, "lib_steel", seg=8, smooth=0.007)           # poignée
    ampoule(k, 0, 0, -0.046, 0.0225, seg=12)
    k.group(tete, p2, (0, -20, 0))
    k.group(debut, (0, -0.072, z0), (0, 0, -38))
    bout = p2.x + 0.2 * math.sin(math.radians(20))
    k.light((bout * math.cos(math.radians(38)), -0.072 - bout * math.sin(math.radians(38)), z0 + p2.z - 0.17), intensity=3.2, distance=3.0)


@piece("applique_rotin", "Applique tulipe en rotin", "lighting", "lamp_wall", mount="wall", mount_height=1.6, styles=["bord-de-mer", "mediterraneen", "scandinave", "japandi"], variants=ROTINS,
       tags=["applique", "rotin", "tulipe", "tressé", "cannage", "bohème", "chambre", "tête de lit", "couloir", "salon"])
def applique_rotin(k):
    m, z0, n = "tint_oak", 0.024, 33                         # rotin écorcé : le fil court le long du brin
    galbe = smooth_path([(0.055, 0, 0), (0.061, 0, 0.045), (0.076, 0, 0.105), (0.099, 0, 0.165), (0.127, 0, 0.215), (0.146, 0, 0.245)], 0.034)

    def rayon(h):
        for p, q in zip(galbe, galbe[1:]):
            if h <= q.z:
                return p.x + (q.x - p.x) * (h - p.z) / (q.z - p.z)
        return galbe[-1].x

    def bord(h, e=0.0, m2=26, onde=0.0):
        """Demi-tour de brin à la hauteur h ; e = décalage vers le dehors, onde = passe devant puis derrière chaque montant."""
        out = []
        for i in range(m2 + 1):
            a, r = math.pi * (1 + i / m2), rayon(h) + e + onde * (-1) ** i
            out.append((r * math.cos(a), -0.006 + 0.9 * r * math.sin(a), z0 + h))
        return out
    brins = [k.strands([[(p.x * math.cos(a), -0.006 + 0.9 * p.x * math.sin(a), z0 + p.z) for p in galbe] for a in (math.pi * (1 + i / (n - 1)) for i in range(n))], 0.0027, m, 4)]
    for h, onde in ((0.062, 1), (0.0685, -1), (0.075, 1), (0.0815, -1)):          # bande tressée, un montant sur deux
        brins.append(k.strands([bord(h, 0, n - 1, 0.0036 * onde)], 0.0031, m, 4))
    for h, e, r in ((0.002, 0, 0.0058), (0.158, 0.0046, 0.0026), (0.1635, 0.0046, 0.0026), (0.243, 0, 0.0062)):
        brins.append(k.tube(bord(h, e), r, m, seg=6))
    for h, r in ((0.243, 0.0052), (0.002, 0.005)):                                 # traverses contre le mur
        x = rayon(h)
        brins.append(k.tube([(-x, -0.0062, z0 + h), (x, -0.0062, z0 + h)], r, m, seg=6))
    tons = [k.rng.uniform(1.3, 1.8) for _ in range(n)]
    k.paint(brins[0], lambda x, y, _z: (tons[min(n - 1, round((math.atan2((y + 0.006) / 0.9, x) % math.tau / math.pi - 1) * (n - 1)))],) * 3)
    for o in brins[1:]:
        eclaircir(o, 1.5)
    k.prism([(0.054 * math.cos(a), -0.006 + 0.049 * math.sin(a)) for a in (math.pi * (1 + i / 18) for i in range(19))], 0.008, (0, 0, z0 - 0.004), m, r=0.0015)
    k.lathe([(0, 0), (0.005, 0.001), (0.0095, 0.007), (0.0085, 0.0135), (0.005, 0.016), (0.012, 0.019), (0.012, 0.021), (0, 0.021)], (0, -0.026, 0), "lib_brass", seg=16)
    k.box((0.052, 0.005, 0.15), (0, -0.0035, z0 + 0.03), "lib_brass", r=0.0015)
    ampoule(k, 0, -0.05, z0 + 0.004, 0.031, vers=1)
    k.light((0, -0.145, z0 + 0.2), intensity=3.2, distance=3.0)


@piece("applique_globe_double", "Applique à deux globes", "lighting", "lamp_wall", mount="wall", mount_height=1.55, styles=["classique", "retro", "contemporain"], variants=METAUX,
       tags=["applique", "double", "deux globes", "opale", "verre", "arc", "laiton", "miroir", "salle de bain", "couloir", "entrée", "chambre"])
def applique_globe_double(k):
    m, y, grand, r = "tint_brass", -0.088, 0.142, 0.06
    zp, z = 0.056, 0.056 + grand                             # centre de la platine, hauteur des coupelles
    k.lathe([(0, 0), (0.052, 0), (0.0555, 0.0035), (0.0555, 0.009), (0.05, 0.014), (0.024, 0.0185), (0.0125, 0.024), (0.0085, 0.034), (0.0085, -y), (0, -y)], (0, 0, zp), m, seg=36, rot=(90, 0, 0))
    k.sphere(0.0135, (0, y, zp - 0.0135), m, sub=2)
    k.lathe([(0, 0), (0.0035, 0.0015), (0.0062, 0.008), (0.004, 0.0145), (0.003, 0.019), (0.0066, 0.0245), (0, 0.0245)], (0, y, zp - 0.036), m, seg=14)
    k.tube([(grand * math.cos(a), y, z + grand * math.sin(a)) for a in (math.pi * (1 + i / 30) for i in range(31))], 0.0058, m, seg=10)
    for s in (-1, 1):
        k.lathe([(0, -0.014), (0.0078, -0.014), (0.0095, -0.0105), (0.0095, -0.003), (0.018, 0.0008), (0.03, 0.0082), (0.0354, 0.0145), (0.0348, 0.0166), (0.029, 0.012)], (s * grand, y, z), m, seg=26)
        debut = len(k.parts)
        peau(k, [(r * math.sin(a), 0.004 + r - r * math.cos(a)) for a in (math.radians(22 + 158 * i / 15) for i in range(16))], "lib_opal", 30)
        k.group(debut, (s * grand, y, z))
    k.strands([[(0.036, -0.012, zp - 0.02), (0.036, -0.022, zp - 0.022), (0.036, -0.025, zp - 0.026)]], 0.0022, m, 6)                                           # tirette à billes
    perles(k, enfiler([(0.036, -0.025, zp - 0.026), (0.036, -0.025, 0.013)], 7), 0.0018, m)
    k.lathe([(0, 0), (0.004, 0.0015), (0.0055, 0.0065), (0.003, 0.012), (0, 0.0135)], (0.036, -0.025, 0), m, seg=12)
    k.light((0, y - 0.055, z + 0.06), "#ffe0b8", 3.4, 3.2)


@piece("applique_vasque", "Applique vasque en plâtre", "lighting", "lamp_wall", mount="wall", mount_height=1.75, styles=["classique", "mediterraneen", "contemporain", "japandi"], variants=PLATRES,
       tags=["applique", "vasque", "plâtre", "demi-coupe", "coquille", "éclairage indirect", "salon", "couloir", "chambre", "escalier", "entrée"])
def applique_vasque(k):
    m, n, pas = "tint_plaster", 13, 6                        # 13 godrons sur le demi-tour, qui naissent au bouton et meurent sous la corniche

    def tranche(w, d, z, f=0.0):
        out = []
        for i in range(n * pas + 1):
            q = 1 - 0.075 * f * (1 - abs(math.sin(math.pi * i / pas)) ** 0.75)
            a = math.pi * (1 + i / (n * pas))
            out.append((q * w / 2 * math.cos(a), q * d * math.sin(a), z))
        return out
    rangs = [(0.012, 0.007, 0), (0.03, 0.017, 0.0028), (0.039, 0.022, 0.0105), (0.032, 0.018, 0.0185), (0.037, 0.021, 0.0225), (0.064, 0.035, 0.0285, 0.35), (0.112, 0.059, 0.045, 0.85), (0.168, 0.087, 0.073, 1),
             (0.217, 0.111, 0.108, 1), (0.25, 0.1265, 0.141, 0.95), (0.266, 0.134, 0.1615, 0.5), (0.27, 0.136, 0.1655), (0.297, 0.1495, 0.1685), (0.303, 0.1525, 0.1725), (0.303, 0.1525, 0.19), (0.299, 0.1505, 0.194),
             (0.282, 0.142, 0.194), (0.278, 0.14, 0.19), (0.276, 0.139, 0.176)]
    k.loft([tranche(*rang) for rang in rangs], m, caps=(True, False))
    k.prism([(0.1385 * math.cos(a), 0.1395 * math.sin(a) - 0.0004) for a in (math.pi * (1 + i / 30) for i in range(31))], 0.003, (0, 0, 0.181), "lib_opal", r=0)
    k.light((0, -0.15, 0.27), intensity=3.4, distance=3.4)


@piece("applique_exterieure", "Lanterne de façade", "outdoor", "outdoor_decor", mount="wall", mount_height=1.75, styles=["classique", "mediterraneen", "industriel"], variants=FERS,
       tags=["lanterne", "applique", "lumière", "façade", "extérieur", "fer forgé", "porte d'entrée", "terrasse", "jardin", "mur", "garage"])
def applique_exterieure(k):
    m, y = "tint_lacquer", -0.158

    def hexa(r, z, e=0.0):
        return [((r - e) * math.cos(a), y + (r - e) * math.sin(a), z) for a in (math.tau * i / 6 for i in range(6))]
    k.prism([tuple(p[:2]) for p in rounded_rect(0.084, 0.25, 0.042, 9)], 0.009, (0, 0, 0.238), m, r=0.0025, rot=(90, 0, 0))
    semis(k, [(Vector((0, -0.009, z)), AVANT) for z in (0.137, 0.342)], 0.0068, 0.004, m, 10)
    k.taper([(0, -0.006, 0.268), (0, -0.034, 0.278), (0, -0.074, 0.315), (0, -0.116, 0.351), (0, -0.15, 0.3615), (0, -0.1685, 0.3525), (0, -0.17, 0.3375), (0, -0.1605, 0.3305)], 0.0072, 0.0044, m, 0.0095, 8)
    volute = [(-0.049 + r * math.cos(a), 0.218 + r * math.sin(a)) for r, a in ((0.0075 + 0.0275 * (i / 26) ** 0.9, math.radians(-150 + 455 * i / 26)) for i in range(27))]
    k.taper([(0, yy, zz) for yy, zz in volute] + [(0, -0.056, 0.291), (0, -0.069, 0.307)], 0.0044, 0.0048, m, 0.011, 7)
    k.taper([(0, -0.006, 0.166), (0, -0.018, 0.17), (0, -0.028, 0.181), (0, -0.033, 0.1885)], 0.006, 0.0046, m, 0.008, 7)
    k.sphere(0.0072, (0, volute[0][0], volute[0][1] - 0.0072), m, sub=2)
    k.tube([(0, y + 0.0095 * math.cos(a), 0.3205 + 0.0105 * math.sin(a)) for a in (math.tau * i / 16 for i in range(16))], 0.0023, m, seg=6, closed=True)                                   # anneau
    k.loft([hexa(r, z) for r, z in ((0.0835, 0.2185), (0.086, 0.2205), (0.086, 0.2235), (0.066, 0.234), (0.0475, 0.251), (0.0345, 0.272), (0.0295, 0.2835), (0.0295, 0.287), (0.038, 0.2885), (0.038, 0.291), (0.02, 0.301), (0.0075, 0.3075), (0.0075, 0.3115))], m)
    k.loft([hexa(r, z) for r, z in ((0.0755, 0.2105), (0.0785, 0.2115), (0.0785, 0.2195), (0.07, 0.2195))], m, caps=(True, False))
    k.loft([hexa(r, z) for r, z in ((0.044, 0.026), (0.0505, 0.0275), (0.053, 0.0305), (0.053, 0.0335), (0.0505, 0.0365))], m)
    k.lathe([(0, 0), (0.004, 0.0018), (0.0068, 0.0082), (0.0042, 0.0145), (0.0058, 0.018), (0.0145, 0.0225), (0.018, 0.0275), (0, 0.0275)], (0, y, 0), m, seg=14)
    k.strands([[a, b] for a, b in zip(hexa(0.0495, 0.034), hexa(0.0755, 0.213))], 0.0043, m, 4)
    for z, r in ((0.17, 0.0692), (0.0385, 0.0492)):           # petits bois
        k.strands([hexa(r, z)], 0.0024 if z > 0.1 else 0.0036, m, 4, closed=True)
    vitre = ((0.0475, 0.0355), (0.0738, 0.2125))
    k.loft([hexa(r, z) for r, z in vitre], "lib_glass", caps=(False, False))
    k.loft([hexa(r, z, 0.002) for r, z in vitre], "lib_glass", caps=(False, False), flip=True)
    k.lathe([(0, 0), (0.017, 0), (0.017, 0.003), (0.0108, 0.005), (0.0104, 0.052), (0, 0.052)], (0, y, 0.036), "lib_paper", seg=14)
    k.lathe([(0.008, 0), (0.0135, 0.01), (0.0165, 0.024), (0.0145, 0.04), (0.007, 0.06), (0, 0.07)], (0, y, 0.0875), "lib_bulb", seg=14)
    k.light((0, y - 0.012, 0.12), "#ffcf98", 3.6, 4.0)


# --------------------------------------------------------------------------- lampes à poser

@piece("lampe_plisse", "Lampe plissée festonnée", "lighting", "lamp_table", mount="surface", styles=["retro", "classique", "japandi", "contemporain"], variants=TOILES,
       tags=["lampe", "plissée", "plissé", "festons", "abat-jour", "travertin", "pierre", "chevet", "console", "chambre", "salon"])
def lampe_plisse(k):
    m, z, l = "tint_shade", 0.19, "lib_brass"
    k.lathe([(0, 0), (0.056, 0), (0.0585, 0.002), (0.0585, 0.0095), (0.0565, 0.0115), (0, 0.0115)], (0, 0, 0), l, seg=36)
    k.lathe([(0, 0.0112), *((0.071 * math.cos(a), 0.0725 + 0.066 * math.sin(a)) for a in (math.radians(-66 + 9.6 * i) for i in range(16))), (0, 0.1375)], (0, 0, 0), "lib_travertine", seg=40)
    k.lathe([(0, 0.1365), (0.0195, 0.1365), (0.0205, 0.139), (0.0195, 0.1415), (0.0085, 0.144), (0.0075, 0.149), (0.0075, 0.2), (0, 0.2)], (0, 0, 0), l, seg=20)
    ampoule(k, 0, 0, 0.196, 0.03, vers=1)
    galbe = smooth_path([(0.172, 0, 0), (0.163, 0, 0.036), (0.139, 0, 0.08), (0.101, 0, 0.12), (0.054, 0, 0.148)], 0.031)
    plisser(k, [(p.x, z + p.z) for p in galbe], 48, 0.0085, m, bord=lambda a: -0.0115 * abs(math.sin(6 * a)) ** 0.75, ourlet="#dfc9a2")
    k.lathe([(0, -0.004), (0.0525, -0.004), (0.0565, -0.001), (0.0565, 0.002), (0.052, 0.0045), (0.02, 0.0085), (0.0085, 0.0115), (0.0055, 0.0155), (0.009, 0.021), (0.0095, 0.0265), (0.005, 0.0325), (0, 0.0335)], (0, 0, z + 0.148), l, seg=32)
    k.light((0, 0, z + 0.05), intensity=3.0, distance=2.9)


@piece("lampe_pince", "Lampe à pince", "lighting", "lamp_table", mount="surface", styles=["industriel", "scandinave", "contemporain"], variants=LAQUES,
       tags=["lampe", "pince", "flexible", "orientable", "bureau", "étagère", "lecture", "chambre", "enfant", "atelier"])
def lampe_pince(k):
    m, a = "tint_lacquer", "lib_steel"
    k.box((0.06, 0.1, 0.0018), (0, -0.004, 0), "lib_rubber", r=0.0006, seg=1)
    k.sweep([(0, -0.071, 0.0085), (0, -0.064, 0.0042), (0, -0.052, 0.0032), (0, 0.0, 0.0032), (0, 0.05, 0.0032), (0, 0.066, 0.0042), (0, 0.076, 0.0085)], (0.07, 0.003), m, corner=0.0013, tip=0.001, n=1, up=(0, 0, 1))
    k.sweep([(0, -0.068, 0.0155), (0, -0.06, 0.0125), (0, -0.045, 0.0165), (0, -0.02, 0.0275), (0, 0.004, 0.0355), (0, 0.04, 0.0465), (0, 0.066, 0.0555), (0, 0.075, 0.0615)], (0.058, 0.003), m, corner=0.0013, tip=0.001, n=1, up=(0, 0, 1))
    k.box((0.046, 0.022, 0.0035), (0, -0.0585, 0.0078), "lib_rubber", r=0.001, seg=1)
    for s in (-1, 1):                                        # joues de la charnière, l'axe les traverse
        k.prism([(-0.017, 0.003), (0.023, 0.003), (0.014, 0.034), (0.006, 0.0385), (-0.004, 0.034)], 0.0022, (s * 0.0305 - 0.0011, 0, 0), m, r=0.0006, rot=(90, 0, 90))
        k.lathe([(0, 0), (0.0052, 0), (0.0052, 0.0016), (0.0035, 0.0026), (0, 0.003)], (s * 0.0316, 0.004, 0.022), a, seg=12, rot=(0, 90 * s, 0))
    k.tube([(-0.031, 0.004, 0.022), (0.031, 0.004, 0.022)], 0.003, a, seg=8)
    ressort = [(-0.015 + 0.03 * i / 48, 0.004 + 0.0074 * math.cos(math.tau * i / 9.6), 0.022 + 0.0074 * math.sin(math.tau * i / 9.6)) for i in range(49)]
    k.strands([[(-0.015, 0.036, 0.0066), *ressort, (0.015, 0.038, 0.0445)]], 0.0012, a, 4)
    k.lathe([(0, 0), (0.0135, 0), (0.0145, 0.002), (0.0145, 0.007), (0.012, 0.0105), (0.0088, 0.013), (0.0082, 0.021), (0, 0.021)], (0, 0.012, 0.0365), m, seg=20, rot=(17, 0, 0))
    cou = smooth_path([(0, 0.007, 0.052), (0, 0.001, 0.085), (0, 0.01, 0.15), (0, 0.022, 0.215), (0, 0.008, 0.28), (0, -0.042, 0.318), (0, -0.088, 0.312)], 0.0036)
    k.tube(cou, [0.0058 if i % 2 else 0.0047 for i in range(len(cou))], a, seg=8)
    tete = len(k.parts)
    k.lathe([(0, -0.012), (0.0085, -0.012), (0.0085, 0.004), (0.012, 0.0065), (0.021, 0.0105), (0.0245, 0.016), (0.0245, 0.024), (0.018, 0.024)], (0, 0, 0), m, seg=24, rot=(180, 0, 0))
    coque(k, [(0.0595, -0.108), (0.0585, -0.101), (0.053, -0.078), (0.0415, -0.056), (0.029, -0.041), (0.0245, -0.032), (0.0243, -0.022)], m, seg=36, bord=0.0018)
    k.lathe([(0, 0), (0.0048, 0), (0.0048, 0.002), (0.0036, 0.003), (0.0036, 0.009), (0, 0.0105)], (0.0235, 0, -0.0185), a, seg=12, rot=(0, 78, 0))                                      # poussoir
    ampoule(k, 0, 0, -0.02, 0.019, douille="lib_plastic_dark", seg=12)
    k.group(tete, cou[-1], (-50, 0, 0))
    k.light((0, cou[-1].y - 0.1, cou[-1].z - 0.1), intensity=2.8, distance=2.8)


@piece("lampe_galet", "Lampe galet en verre", "lighting", "lamp_table", mount="surface", styles=["japandi", "contemporain", "scandinave", "bord-de-mer"],
       variants=[("blanc", "Blanc opale", "#f8f2e6"), ("ambre", "Ambre", "#dda262"), ("rose", "Rose thé", "#e0ab9b"), ("fume", "Gris fumé", "#a9a49c")],
       tags=["lampe", "galet", "verre", "opale", "veilleuse", "ambiance", "douce", "chevet", "table", "étagère", "chambre", "salon"])
def lampe_galet(k):
    w, d, h, u0 = 0.262, 0.202, 0.118, 0.086                 # u0 : part du galet coupée dessous, il pose à plat

    def tranche(u, e=0.0):
        """Coupe du galet à la hauteur u (0 à 1) : plus ventru d'un côté, il penche un peu en montant."""
        s = max(0.0, 1 - abs(2 * u - 0.86) ** 2.5 / (1.14 ** 2.5 if u > 0.43 else 1)) ** (1 / 2.15)
        return [((s * w / 2 - e) * (1 + 0.045 * math.cos(2 * a + 0.7) + 0.03 * math.cos(3 * a + 2.1)) * math.cos(a) + 0.02 * u, (s * d / 2 - e) * (1 + 0.04 * math.cos(2 * a - 0.5)) * math.sin(a) + 0.008 * u, 0.003 + h * (u - u0) / (1 - u0)) for a in (math.tau * i / 44 for i in range(44))]
    pas = [0.5 - 0.5 * math.cos(math.pi * (0.19 + 0.81 * i / 20)) for i in range(20)]
    k.loft([tranche(u) for u in pas] + [[(0.02, 0.008, 0.003 + h)]], "tint_opal_soft", caps=(True, False), soft=True)
    k.loft([[(x, y, z) for x, y, _ in tranche(pas[0], 0.009)] for z in (0, 0.0038)], "lib_brass")                    # semelle en retrait : il semble flotter
    avant = Vector(min(tranche(0.34), key=lambda p: p[1]))    # variateur tactile, au bas du flanc avant
    k.lathe([(0, -0.003), (0.0078, -0.003), (0.0082, 0), (0.0076, 0.0016), (0.0045, 0.0021), (0, 0.0018)], avant, "lib_brass", seg=20, rot=(94, 0, 0))
    k.light((0, 0, 0.09), "#ffd0a0", 2.4, 2.8)


@piece("lampe_portable", "Lampe nomade", "lighting", "lamp_table", mount="surface", styles=["contemporain", "scandinave", "industriel", "mediterraneen"], variants=LAQUES,
       tags=["lampe", "nomade", "sans fil", "portable", "rechargeable", "dôme", "champignon", "table", "salle à manger", "terrasse", "chevet", "chambre"])
def lampe_portable(k):
    m = "tint_lacquer"
    k.disc(0.094, 0.094, 0.002, (0, 0, 0), "lib_rubber", r=0, n=32)
    k.lathe([(0, 0.0015), (0.0485, 0.0015), (0.0525, 0.003), (0.0538, 0.006), (0.0538, 0.013), (0.0525, 0.016), (0.048, 0.0178), (0.02, 0.0205), (0.0115, 0.0245), (0.0075, 0.032), (0.0058, 0.044), (0.0054, 0.06), (0.0054, 0.236), (0.0065, 0.247), (0.0105, 0.255), (0.0105, 0.262)], (0, 0, 0), m, seg=36)
    k.lathe([(0.0542, 0.0088), (0.0546, 0.0094), (0.0542, 0.01)], (0, 0, 0), "lib_brass", seg=36)
    k.box((0.0095, 0.002, 0.0036), (0, 0.0532, 0.0068), "lib_plastic_dark", r=0.0008, seg=1)                                                                                                # prise de charge
    dome = [(0.0775, 0.251), (0.0772, 0.257), *((0.077 * math.cos(a) ** 0.92, 0.259 + 0.049 * math.sin(a)) for a in (math.radians(8 + 8.6 * i) for i in range(9))), (0.0088, 0.3078)]
    coque(k, dome, m, seg=44, bord=0.0016)
    k.disc(0.146, 0.146, 0.003, (0, 0, 0.2592), "lib_opal", r=0.0008, n=40)
    k.lathe([(0, 0), (0.0092, 0), (0.0098, 0.0012), (0.0092, 0.0028), (0.005, 0.0033), (0, 0.003)], (0, 0, 0.3072), "lib_brass", seg=20)
    k.light((0, 0, 0.2), "#ffdcb0", 2.6, 2.8)
