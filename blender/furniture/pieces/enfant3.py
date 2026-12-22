"""Jouets et coin de jeu : petite cuisine, tableau à craie, parc et tapis d'éveil, draisienne, poussette, théâtre de marionnettes, garage, panier de peluches.

Les peluches et les formes rembourrées viennent d'enfant.py et d'enfant2.py ; `trait` dessine à main levée, `ruban` découpe une planche chantournée.
"""
import math

from mathutils import Vector, noise

from kit import Kit, at_z, piece, rounded_rect, smooth_path
from pieces.chambre import BOIS, facade, panneau
from pieces.cuisine_objets import melange
from pieces.enfant import DOUCEURS, STYLES, VIVES, ballon, bariole, boule, cube, etoile
from pieces.enfant2 import CREME, ENCRE, TENDRES, Contour, coeur, doudou, longeron, matelassee, silhouette
from pieces.loisirs import adoucir, aplats, rond as pastille
from pieces.repas import cintre, coudes
from pieces.rideaux import pan

Traits = list[tuple]
CRAIES = ("#f5f2ea", "#e9a99b", "#a9cbd8", "#f1d884", "#b3d09f")


# --------------------------------------------------------------------------- formes communes

def trait(points: Contour, large: float, couleur: str, rang: int = 0, tremble: float = 0.0016, pas: float = 0.013, ferme: bool = False) -> Traits:
    """Trait de craie ou de feutre à main levée, à donner à `aplats` : petits quadrilatères bout à bout, tracé et largeur un peu irréguliers."""
    coins = [Vector(p) for p in points] + ([Vector(points[0])] if ferme else [])
    ligne, graine = [], Vector((coins[0].x * 90 + 7 * rang, coins[0].y * 70, large * 900))
    for a, b in zip(coins, coins[1:]):
        n = max(1, round((b - a).length / pas))
        ligne += [a.lerp(b, i / n) for i in range(n)]
    main = []
    for p in [*ligne, coins[-1]]:
        q = Vector((p.x * 45, p.y * 45, 0)) + graine
        main.append(p + Vector((noise.noise(q), noise.noise(q + Vector((9.3, 4.1, 2.2))))) * tremble)
    bords, fin = [], len(main) - 1
    for i, p in enumerate(main):
        d = (main[min(i + 1, fin)] - main[max(i - 1, 0)]).normalized()
        e = Vector((-d.y, d.x)) * large / 2 * (0.85 + 0.5 * noise.noise(Vector((p.x * 120, p.y * 120, 3.7))))
        bords.append((tuple(p + e), tuple(p - e)))
    return [([a, b, d, c], couleur, rang) for (a, b), (c, d) in zip(bords, bords[1:])]


def ruban(k: Kit, points: Contour, larges: tuple[float, ...], ep: float, mat: str, y: float, pas: float = 0.035) -> object:
    """Planche chantournée debout dans le plan (x, z) : suit la ligne en changeant de largeur, bouts ronds ; y = milieu de l'épaisseur."""
    P = smooth_path([(x, z, w) for (x, z), w in zip(points, larges)], pas)
    lon = [0.0]
    for a, b in zip(P, P[1:]):
        lon.append(lon[-1] + (b.xy - a.xy).length)
    total, r0, r1 = lon[-1], P[0].z / 2, P[-1].z / 2
    arrets = [r0 * q for q in (0, 0.08, 0.3, 0.65, 1)] + [s for s in lon if r0 * 1.2 < s < total - r1 * 1.2] + [total - r1 * q for q in (1, 0.65, 0.3, 0.08, 0)]

    def en(s: float) -> Vector:
        i = next(i for i in range(len(P) - 1) if s <= lon[i + 1] + 1e-6)
        return P[i].lerp(P[i + 1], (s - lon[i]) / (lon[i + 1] - lon[i]))
    large, ligne, tailles = max(larges), [], []
    for s in arrets:
        p = en(s)
        bout = max(0.12, math.sqrt(1 - (1 - min(1.0, s / r0)) ** 2) * math.sqrt(1 - (1 - min(1.0, (total - s) / r1)) ** 2))
        ligne.append((p.x, y, p.y))
        tailles.append((p.z * bout / large, 1))
    return k.sweep(ligne, (large, ep), mat, up=(0, 1, 0), scale=tailles, corner=0.0035, n=1, tip=0)


def secteurs(n: int, r0: float, r1: float, demi: float, m: int = 1) -> list[Contour]:
    """Jours en part de tarte d'une roue : n trous entre les rayons r0 et r1. demi = demi-angle en degrés ; m = finesse des coins cassés (0 = vifs)."""
    trous = []
    for i in range(n):
        a = [math.radians(360 * i / n + e) for e in (-demi, demi)]
        jour = [(r1 * math.cos(a[0]), r1 * math.sin(a[0])), (r1 * 1.05 * math.cos(sum(a) / 2), r1 * 1.05 * math.sin(sum(a) / 2)), (r1 * math.cos(a[1]), r1 * math.sin(a[1])),
                (r0 * math.cos(a[1] - 0.12), r0 * math.sin(a[1] - 0.12)), (r0 * math.cos(a[0] + 0.12), r0 * math.sin(a[0] + 0.12))]
        trous.append(adoucir(jour, (r1 - r0) * 0.2, m) if m else jour)
    return trous


# --------------------------------------------------------------------------- petite cuisine

def legumes(k: Kit, x: float, y: float, z: float) -> None:
    """Sur la planche à découper : carotte et ses fanes, deux rondelles, tomate."""
    peint, debut = "lib_accent", len(k.parts)
    k.lathe([(0, 0), (0.0045, 0.002), (0.0105, 0.045), (0.0125, 0.066), (0.009, 0.075), (0, 0.076)], (0, 0, 0), peint, 10, color="#df8b48")
    for i in range(3):
        a = 2.1 * i + 0.4
        k.taper([(0, 0, 0.073), (0.007 * math.cos(a), 0.007 * math.sin(a), 0.092), (0.017 * math.cos(a), 0.017 * math.sin(a), 0.106)], 0.0042, 0.0022, peint, step=0.02, seg=5, color="#8aa56f")
    k.group(debut, (x - 0.012, y - 0.05, z + 0.012), (-86, 0, 24))
    for i, (dx, dy) in enumerate(((0.022, -0.038), (0.033, -0.02))):
        k.tube([(x + dx, y + dy, z), (x + dx, y + dy, z + 0.006)], 0.0115 - 0.001 * i, peint, seg=10, color="#e59a5a")
    boule(k, 0.0165, (x + 0.024, y + 0.032, z + 0.015), peint, 1, 1, 0.9, 12, 7, "#c9604a")
    aplats(k, [(etoile(0.0095, 0.4), "#7f9b66")], (x + 0.024, y + 0.032, z + 0.0304))


@piece("dinette", "Petite cuisine en bois", "leisure", "toy", variants=DOUCEURS, styles=STYLES,
       tags=["enfant", "chambre d'enfant", "jouet", "dinette", "cuisine", "cuisinière", "évier", "four", "bois", "imitation"])
def dinette(k: Kit) -> None:
    m, bois, acier, peint = "tint_lacquer", "lib_pine", "lib_steel", "lib_accent"
    w, d, ep, zp, h = 0.6, 0.3, 0.016, 0.5, 0.92
    av, ar, li = -d / 2, d / 2, w - 2 * ep
    k.net = True
    joue = adoucir([(av, 0, 0), (av, 0.535, 0.03), (0.045, 0.565, 0.075), (0.045, h, 0.045), (ar, h, 0.012), (ar, 0, 0)], 0.01, 3)
    for s in (-1, 1):
        k.prism(joue, ep, (s * w / 2 - (ep if s > 0 else 0), 0, 0), m, r=0.004, rot=(90, 0, 90))
    facade(k, li, h - zp + 0.001, (0, 0.134, zp - 0.012), m, t=0.008, nx=3, nz=2)      # crédence : descend derrière le plan de travail, monte derrière le dessus
    k.box((li, 0.006, 0.462), (0, 0.138, 0.036), m, r=0)
    k.box((li, d - 0.03, 0.014), (0, 0, 0.036), bois, r=0)
    k.box((0.014, d - 0.03, 0.38), (0.042, 0, 0.05), m, r=0)
    k.box((li, 0.012, 0.036), (0, av + 0.03, 0), bois, r=0)
    for y, p, z in ((0.091, 0.086, 0.742), (0.092, 0.09, h - 0.024)):                  # tablette et dessus
        k.box((li - 0.001, p, 0.014), (0, y, z), bois, r=0.003, seg=1)
    # plan de travail : évier, robinets rouge et bleu, deux feux
    xe, yr, xh, zf = 0.178, 0.1, -0.155, zp + 0.0048
    k.holes([(x, y - 0.00675) for x, y in rounded_rect(li - 0.001, d - 0.0095, 0.003, 1)], [pastille(xe, 0, 0.074, 24)], 0.02, (0, 0, zp - 0.02), bois, r=0.003)
    k.lathe([(0, -0.05), (0.058, -0.05), (0.0728, -0.036), (0.073, 0.0006), (0.0815, 0.0006), (0.0815, 0.0024), (0.0705, 0.0024), (0.069, -0.034), (0.056, -0.0465), (0, -0.047)], (xe, 0, zp), acier, 20)
    aplats(k, [(pastille(0, 0, 0.0105, 10), "#5b5e60")], (xe, 0, zp - 0.0462))
    k.tube([(xe, yr, zp), *((xe, yr - 0.032 + 0.032 * math.cos(a), zp + 0.09 + 0.032 * math.sin(a)) for a in (math.pi * i / 6 for i in range(7))), (xe, yr - 0.064, zp + 0.075)], 0.0072, acier, seg=9)
    k.tube([(xe, yr, zp), (xe, yr, zp + 0.012)], 0.0125, acier, seg=12)
    for s, c in ((-1, "#c9705a"), (1, "#7fa3b2")):
        k.lathe([(0, 0), (0.0055, 0), (0.0055, 0.013), (0.0125, 0.016), (0.0125, 0.025), (0, 0.027)], (xe + s * 0.042, yr, zp), bois, 11)
        aplats(k, [(pastille(0, 0, 0.0062, 9), c)], (xe + s * 0.042, yr, zp + 0.0268))
    k.holes(rounded_rect(0.236, 0.15, 0.016, 2), [], 0.0045, (xh, -0.03, zp), peint, r=0.0015, color="#484b4d")
    for s in (-1, 1):
        k.ring(0.0505, 0.0535, (xh + s * 0.058, -0.03, zp + 0.0053), peint, n=26, color="#c4beb4")
    x, y = xh - 0.058, -0.03                                 # casserole de soupe, poêle et son œuf
    k.lathe([(0, 0), (0.041, 0), (0.0465, 0.006), (0.0465, 0.052), (0.049, 0.0535), (0.0438, 0.053), (0.043, 0.008), (0, 0.006)], (x, y, zf), acier, 20)
    aplats(k, [(pastille(0, 0, 0.0434, 16), "#dd9f58"), *((pastille(0.024 * math.cos(a), 0.024 * math.sin(a), 0.0078, 8), "#cc7138", 1) for a in (0.4, 1.9, 3.3, 4.9))], (x, y, zf + 0.037))
    k.tube([(x - 0.008, y - 0.0455, zf + 0.043), (x - 0.013, y - 0.075, zf + 0.047), (x - 0.021, y - 0.124, zf + 0.05)], [0.005, 0.0074, 0.0078], bois, seg=9)
    x = xh + 0.058
    k.lathe([(0, 0), (0.037, 0), (0.048, 0.015), (0.0455, 0.015), (0.036, 0.003), (0, 0.003)], (x, y, zf), peint, 20, color="#46494b")
    boule(k, 1, (x - 0.005, y + 0.004, zf + 0.004), peint, 0.0245, 0.0205, 0.0025, 12, 4, "#fbf8f0")
    boule(k, 0.0088, (x - 0.001, y + 0.001, zf + 0.0062), peint, 1, 1, 0.55, 10, 4, "#eab54a")
    k.tube([(x + 0.011, y - 0.0445, zf + 0.0125), (x + 0.018, y - 0.075, zf + 0.018), (x + 0.03, y - 0.128, zf + 0.022)], [0.005, 0.0072, 0.0076], bois, seg=9)
    k.holes(rounded_rect(0.1, 0.165, 0.014, 2), [pastille(0, 0.068, 0.0055, 7)], 0.009, (0.03, -0.045, zp), bois, r=0.0025, rot=(0, 0, -4), color="#c79868")
    legumes(k, 0.03, -0.045, zp + 0.009)
    # façade : boutons, four et sa tarte, placard
    k.box((li - 0.001, 0.014, 0.052), (0, av + 0.011, 0.427), m, r=0.002, seg=1)
    for i in range(4):
        x = -0.225 + 0.067 * i
        k.lathe([(0, 0), (0.0155, 0), (0.0145, 0.014), (0.012, 0.0162), (0, 0.0162)], (x, av + 0.004, 0.453), bois, 13, rot=(90, 0, 0))
        a = math.radians((90, 90, 40, 90)[i])
        aplats(k, trait([(0.003 * math.cos(a), 0.003 * math.sin(a)), (0.0112 * math.cos(a), 0.0112 * math.sin(a))], 0.0026, ENCRE, tremble=0), (x, av - 0.0127, 0.453), (90, 0, 0))
    xf, zf = -0.1245, 0.052
    hublot = [(x, z + 0.15) for x, z in rounded_rect(0.215, 0.148, 0.022, 3)]
    k.holes(panneau(0.315, 0.366, (0.005,) * 4, 1), [hublot], 0.016, (xf, av + 0.02, zf), m, r=0.0025, rot=(90, 0, 0))
    k.tube([(xf + x, av + 0.004, zf + z) for x, z in hublot], 0.0042, bois, seg=5, closed=True)
    k.box((0.225, 0.002, 0.158), (xf, av + 0.014, zf + 0.071), "lib_glass", r=0)
    k.box((0.31, 0.004, 0.362), (xf, 0.05, zf), peint, r=0, color="#8d8072")
    k.strands([[(xf - 0.13 + 0.026 * i, -0.115, 0.165), (xf - 0.13 + 0.026 * i, 0.045, 0.165)] for i in range(11)] + [[(xf - 0.15, y, 0.163), (xf + 0.15, y, 0.163)] for y in (-0.11, 0.03)], 0.0016, acier, seg=4)
    tarte = k.lathe([(0, 0), (0.05, 0), (0.0625, 0.02), (0.057, 0.0215), (0.05, 0.0165), (0, 0.0185)], (xf + 0.03, -0.06, 0.167), peint, 18)
    bariole(k, tarte, lambda x, y, z: "#bb5f49" if z > 0.012 and math.hypot(x, y) < 0.05 else "#d6a566")
    yb, zb = av - 0.022, zf + 0.327
    k.tube([(xf - 0.115, yb, zb), (xf + 0.115, yb, zb)], 0.0075, bois, seg=10)
    for s in (-1, 1):
        k.tube([(xf + s * 0.1, av + 0.005, zb), (xf + s * 0.1, yb, zb)], 0.0055, bois, seg=8)
    k.hung(0.085, 0.135, 0.1, (xf - 0.05, yb, zb), "lib_weave", bar=0.0078, thick=0.0028, wave=0.003, color="#f5efe2", nx=4, bands=[(0.016, 0.027, "#cf8067")])
    k.front(0.231, 0.366, (0.1665, av + 0.004, zf), m, t=0.016, frame=0.036, depth=0.004, r=0.0025)
    k.lathe([(0, 0), (0.006, 0), (0.0065, 0.009), (0.0145, 0.014), (0.0145, 0.021), (0, 0.0245)], (0.076, av + 0.004, 0.362), bois, 13, rot=(90, 0, 0))
    # tablette garnie, ustensiles pendus
    zt = 0.756
    k.lathe([(0, 0), (0.0185, 0), (0.0185, 0.05), (0.009, 0.066), (0.009, 0.074), (0, 0.074)], (-0.225, 0.09, zt), peint, 12, color="#faf7ef")
    k.tube([(-0.225, 0.09, zt + 0.073), (-0.225, 0.09, zt + 0.081)], 0.0102, peint, seg=10, color="#7fa3b2")
    for x, r, haut, c in ((-0.168, 0.0245, 0.062, "#dfb765"), (-0.108, 0.0235, 0.044, "#9fb08c")):
        k.lathe([(0, 0), (r, 0), (r, haut), (0, haut)], (x, 0.092, zt), peint, 14, color=c)
        k.lathe([(0, haut), (r + 0.0015, haut + 0.0003), (r + 0.0015, haut + 0.007), (0.005, haut + 0.009), (0.005, haut + 0.014), (0, haut + 0.0155)], (x, 0.092, zt), bois, 12)
    k.lathe([(0, 0), (0.019, 0), (0.026, 0.034), (0.023, 0.034), (0, 0.029)], (0.215, 0.09, zt), peint, 13, color="#cc8468")
    for dx, dy, z, r in ((-0.01, 0.002, 0.045, 0.019), (0.011, -0.006, 0.044, 0.0175), (0.002, 0.008, 0.06, 0.018)):
        k.rumple(boule(k, r, (0.215 + dx, 0.09 + dy, zt + z), peint, seg=8, n=5, color="#86a06c"), 0.005, 0.012)
    k.tube([(-0.26, 0.108, 0.705), (0.01, 0.108, 0.705)], 0.003, acier, seg=7)
    k.strands([[(x, 0.135, 0.705), (x, 0.108, 0.705)] for x in (-0.24, -0.01)] + [[(x, 0.105, 0.708), (x, 0.103, 0.701), (x, 0.102, 0.692)] for x in (-0.19, -0.125, -0.06)], 0.0018, acier, seg=4)
    pelle = adoucir([(-0.0055, 0.006), (0.0055, 0.006), (0.005, -0.08), (0.0185, -0.095), (0.0185, -0.14), (-0.0185, -0.14), (-0.0185, -0.095), (-0.005, -0.08)], 0.006, 1)
    k.holes(pelle, [], 0.005, (-0.19, 0.104, 0.69), bois, r=0.0012, rot=(90, 0, 3))
    k.tube([(-0.125, 0.101, 0.697), (-0.125, 0.101, 0.6)], [0.0045, 0.0036], bois, seg=7)
    boule(k, 1, (-0.125, 0.1, 0.583), bois, 0.0165, 0.006, 0.023, 10, 6)
    gant = silhouette([(0, -0.078, 0.026, 0.036), (0, -0.045, 0.021, 0.03), (0.021, -0.058, 0.0105, 0.023, -28)], 0.017, centre=(0, -0.06))
    debut = len(k.parts)
    matelassee(k, gant, 0.0085, "lib_weave", "#cf8067", n=2)
    k.box((0.043, 0.015, 0.012), (0, -0.016, -0.0075), "lib_weave", r=0.004, seg=1, color="#f5efe2")
    k.group(debut, (-0.06, 0.1, 0.694), (90, 0, -4))
    k.surface(zp)


# --------------------------------------------------------------------------- tableau double face

def dessin_craie() -> Traits:
    """Maison, soleil, petite fille au ballon : cadre de 48 × 55 cm, origine en bas au milieu."""
    blanc, rose, bleu, jaune, vert = CRAIES
    c = 0.0046
    f = trait([(-0.218 + 0.0436 * i, 0.082 + 0.009 * math.sin(1.4 * i)) for i in range(11)], c, vert)
    for x in (-0.2, 0.0, 0.112, 0.196):
        f += trait([(x - 0.012, 0.106), (x - 0.003, 0.083), (x + 0.001, 0.112), (x + 0.007, 0.084), (x + 0.016, 0.104)], 0.0036, vert)
    f += trait([(-0.168, 0.086), (-0.168, 0.212), (-0.036, 0.212), (-0.036, 0.086)], c, blanc)
    f += trait([(-0.188, 0.213), (-0.102, 0.308), (-0.016, 0.213)], c, rose, ferme=True)
    f += trait([(-0.168 + 0.0125 * i, 0.221 if i % 2 else 0.3 - 1.1 * abs(-0.066 + 0.0125 * i)) for i in range(1, 11)], 0.0034, rose)
    f += trait([(-0.088, 0.086), (-0.088, 0.152), (-0.057, 0.152), (-0.057, 0.086)], c, jaune)
    f += trait([(-0.147, 0.148), (-0.147, 0.185), (-0.109, 0.185), (-0.109, 0.148)], c, bleu, ferme=True) + trait([(-0.128, 0.148), (-0.128, 0.185)], 0.003, bleu) + trait([(-0.147, 0.167), (-0.109, 0.167)], 0.003, bleu)
    f += trait([(-0.153, 0.258), (-0.153, 0.3), (-0.132, 0.3), (-0.132, 0.279)], c, blanc)
    f += trait([(-0.142 - 0.03 * t + (0.006 + 0.016 * t) * math.cos(19 * t), 0.312 + 0.13 * t + (0.006 + 0.016 * t) * math.sin(19 * t)) for t in (i / 26 for i in range(27))], 0.0034, blanc)
    x, y = 0.158, 0.462                                      # soleil qui sourit
    f += trait(pastille(x, y, 0.033, 14), c, jaune, ferme=True)
    for i in range(11):
        a = math.tau * i / 11
        f += trait([(x + 0.044 * math.cos(a), y + 0.044 * math.sin(a)), (x + 0.064 * math.cos(a), y + 0.064 * math.sin(a))], c, jaune)
    f += trait([(x + 0.017 * math.cos(a), y + 0.001 + 0.016 * math.sin(a)) for a in (math.radians(205 + 26 * i) for i in range(6))], 0.0034, jaune)
    f += [(pastille(x + s * 0.0115, y + 0.009, 0.0027, 6), jaune, 0) for s in (-1, 1)]
    f += trait([(px + 0.01, py + 0.475) for px, py in silhouette([(-0.032, 0, 0.027, 0.02), (0, 0.012, 0.03, 0.027), (0.036, 0, 0.027, 0.019)], 0.013)], c, bleu, ferme=True)
    x = 0.056                                                # la petite fille
    f += trait(pastille(x, 0.207, 0.0215, 12), c, blanc, ferme=True) + trait([(x, 0.184), (x - 0.029, 0.124), (x + 0.029, 0.124)], c, rose, ferme=True)
    f += trait([(x - 0.02 + 0.0065 * i, 0.13 if i % 2 else 0.168 - 2.2 * abs(0.0065 * i - 0.02)) for i in range(1, 6)], 0.0034, rose)
    f += trait([(x - 0.012, 0.124), (x - 0.014, 0.09), (x - 0.022, 0.089)], c, blanc) + trait([(x + 0.012, 0.124), (x + 0.014, 0.09), (x + 0.022, 0.089)], c, blanc)
    f += trait([(x - 0.008, 0.168), (x - 0.036, 0.148)], c, blanc) + trait([(x + 0.008, 0.168), (x + 0.042, 0.19)], c, blanc)
    f += trait([(x + 0.0105 * math.cos(a), 0.206 + 0.011 * math.sin(a)) for a in (math.radians(215 + 28 * i) for i in range(5))], 0.003, blanc) + [(pastille(x + s * 0.0075, 0.212, 0.0021, 6), blanc, 0) for s in (-1, 1)]
    for s in (-1, 1):
        f += trait([(x + s * 0.018, 0.22), (x + s * 0.031, 0.214), (x + s * 0.034, 0.196)], c, jaune)
    f += trait([(x + 0.042, 0.19), (x + 0.05, 0.225), (x + 0.044, 0.26), (x + 0.058, 0.296)], 0.0028, blanc)
    f += trait([(x + 0.06 + 0.028 * math.cos(a), 0.332 + 0.035 * math.sin(a)) for a in (math.tau * i / 13 for i in range(13))], c, bleu, ferme=True)
    f += trait([(0.16, 0.086), (0.157, 0.12), (0.161, 0.154)], c, vert)
    for i in range(5):
        a = math.tau * i / 5 + 0.3
        f += trait(pastille(0.161 + 0.0165 * math.cos(a), 0.171 + 0.0165 * math.sin(a), 0.0095, 7), 0.0036, rose, ferme=True)
    f += [(pastille(0.161, 0.171, 0.006, 8), jaune, 1)]
    return f + trait(coeur(-0.19, 0.44, 0.021), c, rose, ferme=True)


def dessin_feutre() -> Traits:
    """Voilier, vagues et poissons, au feutre sur le tableau blanc."""
    encre, c = "#4a5157", 0.0044
    coque, voile, foc = [(-0.12, 0.178), (0.082, 0.178), (0.048, 0.122), (-0.09, 0.122)], [(-0.008, 0.196), (-0.008, 0.392), (0.105, 0.206)], [(-0.03, 0.206), (-0.03, 0.352), (-0.112, 0.21)]
    f = [(coque, "#cf7a62", 0), (voile, "#edc877", 0), (foc, "#a7c4d1", 0), (pastille(-0.155, 0.462, 0.034, 16), "#f0cb68", 0)]
    for contour in (coque, voile, foc):
        f += trait(contour, c, encre, 1, ferme=True)
    f += trait([(-0.019, 0.178), (-0.019, 0.418)], 0.0055, encre, 1) + [([(-0.017, 0.416), (-0.017, 0.396), (0.02, 0.405)], "#cf7a62", 2)]
    for i in range(12):
        a = math.tau * i / 12
        f += trait([(-0.155 + 0.044 * math.cos(a), 0.462 + 0.044 * math.sin(a)), (-0.155 + 0.062 * math.cos(a), 0.462 + 0.062 * math.sin(a))], c, "#e5b04a")
    for j, bleu in enumerate(("#6f9db3", "#8fb7c8", "#6f9db3")):
        f += trait([(-0.222 + 0.0148 * i, 0.112 - 0.026 * j + 0.0075 * math.sin(1.35 * i + 1.9 * j)) for i in range(31)], c, bleu, 2)
    for x, y, s, teinte in ((0.145, 0.028, 1, "#94a985"), (-0.12, 0.03, -1, "#d99a86")):
        f += [([(x + s * 0.026 * math.cos(a), y + 0.0145 * math.sin(a)) for a in (math.tau * i / 14 for i in range(14))], teinte, 0), ([(x - s * 0.022, y), (x - s * 0.043, y + 0.014), (x - s * 0.043, y - 0.014)], teinte, 0), (pastille(x + s * 0.014, y + 0.004, 0.0024, 6), encre, 1)]
    for x, y in ((0.12, 0.44), (0.175, 0.475), (0.185, 0.42)):
        f += trait([(x - 0.02, y - 0.004), (x - 0.01, y + 0.006), (x, y - 0.002), (x + 0.01, y + 0.007), (x + 0.021, y - 0.003)], 0.0036, encre)
    return f


@piece("tableau_craie", "Tableau à craie double face", "leisure", "toy", variants=BOIS, styles=STYLES,
       tags=["enfant", "chambre d'enfant", "tableau", "tableau noir", "chevalet", "craie", "ardoise", "dessin", "école", "jouet"])
def tableau_craie(k: Kit) -> None:
    m, peint, haut, y0, y1 = "tint_oak", "lib_accent", 1.15, 0.29, 0.016
    k.net = True
    for s in (-1, 1):
        for x in (-0.262, 0.262):
            longeron(k, (s * y0, 0.0), (s * y1, haut), 0.022, 0.044, x, m)
        k.tube([(s * 0.262 - 0.021, 0, haut - 0.009), (s * 0.262 + 0.021, 0, haut - 0.009)], 0.0066, "lib_steel", seg=9)      # charnières
        y = y0 - (y0 - y1) * 0.36 / haut
        k.tube([(s * 0.24, -y, 0.36), (s * 0.24, -y / 2, 0.343), (s * 0.24, 0, 0.337), (s * 0.24, y / 2, 0.343), (s * 0.24, y, 0.36)], 0.0026, peint, seg=5, color="#d9caae")
    zb, wb, hb, pente = 0.552, 0.482, 0.55, math.degrees(math.atan2(y0 - y1, haut))
    for cap, craie in ((0, True), (180, False)):
        debut = len(k.parts)
        for z, h in ((0.15, 0.04), (zb - 0.047, 0.047), (zb + hb, 0.045)):
            k.box((wb, 0.018, h), (0, 0, z), m, r=0.003, seg=1)
        k.box((wb, 0.004, hb), (0, 0.004, zb), peint, r=0, color="#4a5652" if craie else "#efece4")
        o = k.sheet([[(wb * (i / 9 - 0.5), 0, zb + hb * j / 10) for i in range(10)] for j in range(11)], peint, color="#fbfaf5")
        if craie:                                            # ardoise encore voilée du dernier coup de chiffon
            k.paint(o, lambda x, y, z: melange("#33413d", "#66736d", 0.3 + 0.75 * noise.noise(Vector((x * 7, z * 4.5, 3.1)))))
        aplats(k, dessin_craie() if craie else dessin_feutre(), (0, -0.0007, zb), (90, 0, 0), peint)
        k.box((0.5, 0.058, 0.01), (0, -0.038, zb - 0.056), m, r=0.002, seg=1)
        k.box((0.5, 0.009, 0.026), (0, -0.0715, zb - 0.056), m, r=0.003, seg=1)
        zg = zb - 0.046
        if craie:
            for i, (x, cap_c, long) in enumerate(((-0.19, 4, 0.07), (-0.12, -7, 0.055), (-0.055, 5, 0.075), (0.012, -3, 0.045), (-0.09, 9, 0.06))):
                a, y = math.radians(cap_c), -0.045 if i < 4 else -0.026
                k.tube([(x - long / 2 * math.cos(a), y - long / 2 * math.sin(a), zg + 0.0056), (x + long / 2 * math.cos(a), y + long / 2 * math.sin(a), zg + 0.0056)], 0.0056, peint, seg=8, color=CRAIES[i])
            k.box((0.095, 0.038, 0.012), (0.155, -0.042, zg), peint, r=0.003, seg=1, color="#8b8b88")
            k.box((0.095, 0.038, 0.016), (0.155, -0.042, zg + 0.0122), m, r=0.004, seg=1)
        else:
            for x, y, c in ((-0.16, -0.047, "#cf7a62"), (-0.03, -0.04, "#6f9db3"), (0.1, -0.046, "#94a985")):
                k.tube([(x, y, zg + 0.0078), (x + 0.075, y + 0.002, zg + 0.0078)], 0.007, peint, seg=9, color="#f7f4ec")
                k.tube([(x + 0.073, y + 0.002, zg + 0.0078), (x + 0.112, y + 0.003, zg + 0.0078)], 0.0077, peint, seg=9, color=c)
        k.group(debut, (0, y0 if cap else -y0, 0), (-pente, 0, cap))


# --------------------------------------------------------------------------- parc de bébé

def pyramide(k: Kit, at: tuple, echelle: float = 1.0) -> None:
    """Anneaux de bois à empiler sur leur socle, boule au sommet, 16 cm."""
    debut, z = len(k.parts), 0.012
    k.lathe([(0, 0), (0.05, 0), (0.052, 0.003), (0.05, 0.012), (0, 0.012)], (0, 0, 0), "lib_accent", 16, color="#dcbf92")
    for r, c in zip((0.05, 0.045, 0.0395, 0.034, 0.0285), (VIVES[2], VIVES[3], VIVES[1], VIVES[0], VIVES[4])):
        k.lathe([(0, 0), (r - 0.007, 0), (r, 0.006), (r, 0.0145), (r - 0.007, 0.0205), (0, 0.0205)], (0, 0, z), "lib_accent", 15, color=c)
        z += 0.0208
    boule(k, 0.0175, (0, 0, z + 0.014), "lib_accent", seg=11, n=6, color=VIVES[5])
    k.group(debut, at, (0, 0, 0), echelle)


@piece("parc_bebe", "Parc à barreaux", "leisure", "toy", variants=BOIS, styles=["scandinave", "classique", "contemporain"],
       tags=["enfant", "bébé", "chambre d'enfant", "parc", "barreaux", "bois", "jouets", "éveil", "boulier", "salon"])
def parc_bebe(k: Kit) -> None:
    m, peint, c, h, n = "tint_oak", "lib_accent", 0.461, 0.74, 14
    long = 2 * c - 0.038
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((0.038, 0.038, h - 0.006), (sx * c, sy * c, 0.006), m, r=0.009)
            k.tube([(sx * c, sy * c, 0), (sx * c, sy * c, 0.008)], 0.0145, peint, seg=10, color="#6d655c")
    for a in range(4):
        debut = len(k.parts)
        k.box((long, 0.032, 0.03), (0, -c, h - 0.038), m, r=0.008)
        k.box((long, 0.028, 0.036), (0, -c, 0.108), m, r=0.005, seg=1)
        k.strands([[(x, -c, 0.142), (x, -c, h - 0.036)] for x in (long * (i / n - 0.5) for i in range(1, n) if a or i not in (6, 7, 8))], 0.0066, m, seg=6)
        k.group(debut, rot=(0, 0, 90 * a))
    x = long * 2 / n                                         # boulier entre deux barreaux de devant
    for j, z in enumerate((0.3, 0.425, 0.55)):
        k.tube([(-x, -c, z), (x, -c, z)], 0.0045, m, seg=6)
        for i, px in enumerate(((-0.088, -0.047, 0.06), (-0.03, 0.05, 0.089), (-0.09, 0.01, 0.052))[j]):
            boule(k, 0.0195, (px, -c, z), peint, 0.95 if (i + j) % 2 else 0.62, 1, 1, 10, 5, VIVES[(2 * j + i) % 6], rot=(0, 0, 0))
    k.box((long + 0.03, long + 0.03, 0.01), (0, 0, 0.122), m, r=0)
    k.boxed(0.865, 0.865, 0.042, (0, 0, 0.133), "lib_stars", soft=0.3, res=0.12, bow=0.0, piping=0.004, both=False, corner=0.15)
    zt = 0.178
    doudou(k, (-0.2, 0.17, zt), "éléphant", 1.12, -26, color="#b3b6b8", budget=850)
    pyramide(k, (0.16, 0.2, zt), 1.05)
    ballon(k, (0.21, -0.12, zt - 0.002), 0.078, ("#d9977f", "#f3ead8", "#8fb0bd", "#f3ead8", "#e3c17a", "#f3ead8"))
    for x, y, c_, cap, forme in ((-0.1, -0.2, VIVES[3], 18, etoile), (-0.185, -0.16, VIVES[1], -24, lambda r: pastille(0, 0, r, 12))):
        cube(k, x, y, zt, 0.062, c_, cap, motif=forme)


# --------------------------------------------------------------------------- tapis d'éveil

@piece("tapis_eveil", "Tapis d'éveil marguerite", "leisure", "toy", mount="rug", variants=TENDRES, styles=["scandinave"],
       tags=["enfant", "bébé", "chambre d'enfant", "tapis", "tapis d'éveil", "arches", "mobile", "portique", "jouets", "salon"])
def tapis_eveil(k: Kit) -> None:
    m, bois, toile, feutre, peint = "tint_quilt", "lib_pine", "lib_weave", "lib_fiber", "lib_accent"
    n, rangs = 60, []
    angles = [math.tau * i / n for i in range(n)]
    for q, z in ((0.9, 0.0), (0.985, 0.006), (1.0, 0.014), (0.97, 0.026), (0.88, 0.036), (0.76, 0.033), (0.66, 0.012)):
        rang = []
        for a in angles:                                     # dix pétales gonflés, pincés entre eux
            creux = 1 - abs(math.cos(5 * a))
            r = q * (0.505 - 0.05 * creux ** 1.4) if q > 0.7 else q * 0.48
            rang.append((r * math.cos(a), r * math.sin(a), z * (1 - 0.55 * creux ** 3 * (z > 0.02))))
        rangs.append(rang)
    k.loft(rangs, m, caps=(True, False), soft=True, grain=0)
    coeurs = [[(r * math.cos(math.tau * i / 40), r * math.sin(math.tau * i / 40), z) for i in range(40)] for r, z in ((0.322, 0.009), (0.318, 0.022), (0.285, 0.033), (0.2, 0.037), (0.09, 0.038))]
    k.loft([*coeurs, [(0, 0, 0.038)]], toile, caps=(False, True), soft=True, grain=0, color="#f6eedd")
    visage = [(pastille(s * 0.135, -0.03, 0.03, 16), "#ecc0ae", 0) for s in (-1, 1)]                # la marguerite dort : yeux clos, joues roses
    for s in (-1, 1):
        visage += trait([(s * 0.095 + 0.034 * math.cos(a), 0.052 + 0.026 * math.sin(a)) for a in (math.radians(190 + 20 * i) for i in range(9))], 0.0062, "#7b6a5c", 1, tremble=0)
    visage += trait([(0.032 * math.cos(a), -0.012 + 0.03 * math.sin(a)) for a in (math.radians(205 + 18.6 * i) for i in range(8))], 0.0062, "#7b6a5c", 1, tremble=0)
    aplats(k, visage, (0, 0, 0.0388))
    for cap, haut in ((37, 0.475), (143, 0.492)):            # deux arches de bois croisées, pieds glissés dans une poche
        c, s = math.cos(math.radians(cap)), math.sin(math.radians(cap))

        def sur(t: float, bas: float = 0.0) -> tuple[float, float, float]:
            x, z = 0.4 * math.copysign(abs(math.cos(t)) ** 0.86, math.cos(t)), 0.018 + (haut - 0.018) * math.sin(t) ** 0.86
            return x * c, x * s, z - bas
        k.sweep([sur(math.pi * i / 20) for i in range(21)], (0.0075, 0.026), bois, up=(-s, c, 0), corner=0.0026, n=1, tip=0.001)
        for e in (0, math.pi):
            x, y, _ = sur(e)
            k.box((0.03, 0.052, 0.036), (x, y, 0.022), m, r=0.009, seg=2, rot=(0, 0, cap))
        for t, fil, jouet in ((math.radians(62), 0.085, 0), (math.radians(118), 0.1, 1)):
            x, y, z = sur(t)
            k.strands([[(x, y, z), (x, y, z - fil)]], 0.0013, peint, seg=4, color="#cdbb9d")
            debut, rang = len(k.parts), (0 if cap < 90 else 2) + jouet
            if rang == 0:                                    # étoile, nuage, cœur, grelot
                matelassee(k, adoucir(etoile(0.05, 0.55), 0.011, 2), 0.0145, feutre, "#e2b866", n=2)
            elif rang == 1:
                matelassee(k, silhouette([(-0.03, -0.008, 0.026, 0.022), (0.004, 0.006, 0.032, 0.029), (0.036, -0.01, 0.023, 0.019)], 0.017), 0.0145, feutre, "#f7f3ea", n=2)
            elif rang == 2:
                matelassee(k, coeur(0, 0.004, 0.044, 18), 0.0145, feutre, "#d99c88", n=2)
            else:
                bariole(k, boule(k, 0.036, (0, 0, 0), feutre, seg=14, n=8), lambda x_, y_, z_: "#8fb0bd" if abs(z_) < 0.013 else "#f7f3ea")
            if rang < 3:
                aplats(k, [(pastille(e * 0.012, 0.002, 0.0032, 7), ENCRE) for e in (-1, 1)], (0, 0, 0.0148), mat=peint)
            k.group(debut, (x, y, z - fil - (0.034, 0.028, 0.026, 0.035)[rang]), (90, 0, (28, -14, -24, 0)[rang]))
    k.tube([(0, 0, 0.47), (0, 0, 0.501)], 0.006, bois, seg=8)
    boule(k, 0.0155, (0, 0, 0.507), bois, 1, 1, 0.8, 12, 6)
    k.strands([[(0, 0, 0.472), (0, 0, 0.39)]], 0.0013, peint, seg=4, color="#cdbb9d")
    k.tube([(0.034 * math.cos(a), 0, 0.352 + 0.034 * math.sin(a)) for a in (math.tau * i / 18 for i in range(18))], 0.0072, bois, seg=7, closed=True)      # anneau à mordre et ses perles
    for a, c_ in ((-90, VIVES[3]), (-50, VIVES[1]), (-130, VIVES[4])):
        boule(k, 0.0115, (0.034 * math.cos(math.radians(a)), 0, 0.352 + 0.034 * math.sin(math.radians(a))), peint, seg=9, n=5, color=c_)


# --------------------------------------------------------------------------- draisienne

def roue_bois(k: Kit, x: float, z: float, r: float = 0.15) -> None:
    """Roue pleine en bois à cinq jours, pneu de caoutchouc, moyeu ; elle tourne autour de Y."""
    ri, e = r - 0.02, 0.017
    k.lathe([(ri, 0.003 - e), (r - 0.007, -e), (r, -0.008), (r, 0.008), (r - 0.007, e), (ri, e - 0.003), (ri, 0.003 - e)], (x, 0, z), "lib_rubber", 34, rot=(90, 0, 0))
    k.holes(pastille(0, 0, ri + 0.001, 34), secteurs(5, 0.042, ri - 0.024, 25), 0.018, (x, 0.009, z), "lib_pine", r=0, rot=(90, 0, 0))
    k.lathe([(0, -0.0205), (0.02, -0.0205), (0.024, -0.017), (0.024, 0.017), (0.02, 0.0205), (0, 0.0205)], (x, 0, z), "lib_pine", 14, rot=(90, 0, 0))


def ecrou(k: Kit, x: float, y: float, z: float, r: float = 0.0085) -> None:
    """Vis à tête ronde sur les deux faces d'une pièce symétrique, à ± y."""
    for s in (-1, 1):
        k.lathe([(0, 0), (r, 0), (r * 0.9, r * 0.35), (0, r * 0.55)], (x, s * y, z), "lib_steel", 9, rot=(-90 * s, 0, 0))


@piece("draisienne", "Draisienne en bois", "leisure", "toy", variants=[*DOUCEURS[1:], ("moutarde", "Moutarde", "#d8ae60")], styles=["scandinave", "contemporain", "retro"],
       tags=["enfant", "chambre d'enfant", "jouet", "draisienne", "vélo", "premier vélo", "sans pédales", "bois", "entrée", "garage", "jardin"])
def draisienne(k: Kit) -> None:
    m, bois, acier, cuir, r, xr, xa, chasse = "tint_lacquer", "lib_pine", "lib_steel", "lib_leather", 0.15, -0.28, 0.28, math.radians(15)
    xt, zt = xa - 0.245 * math.sin(chasse), r + 0.245 * math.cos(chasse)
    roue_bois(k, xr, r)
    for y in (-0.027, 0.027):                                # cadre : deux planches chantournées, la roue arrière entre elles
        ruban(k, [(xt + 0.004, zt), (0.115, 0.335), (0.015, 0.287), (-0.085, 0.277), (-0.195, 0.226), (xr, r)], (0.084, 0.078, 0.072, 0.082, 0.068, 0.052), 0.012, m, y)
    for x, z in ((0.075, 0.313), (-0.145, 0.258)):
        k.tube([(x, -0.022, z), (x, 0.022, z)], 0.0115, bois, seg=10)
        ecrou(k, x, 0.033, z)
    ecrou(k, xr, 0.033, r, 0.0125)
    for s in (-1, 1):
        aplats(k, [(adoucir(etoile(0.021, 0.52), 0.004, 1), CREME)], (-0.03, s * 0.0337, 0.279), (90, 0, 0 if s < 0 else 180))
    debut = len(k.parts)                                     # train avant, droit autour de l'essieu, puis braqué et incliné
    roue_bois(k, 0, 0, r)
    for y in (-0.0325, 0.0325):
        ruban(k, [(0, 0), (0.004, 0.09), (0, 0.186)], (0.042, 0.046, 0.057), 0.01, bois, y)
    ecrou(k, 0, 0.0375, 0, 0.0125)
    k.box((0.052, 0.0545, 0.03), (0, 0, 0.1725), bois, r=0.006)
    k.tube([(0, 0, 0.2), (0, 0, 0.38)], 0.0112, acier, seg=12)
    k.tube([(0, 0, 0.205), (0, 0, 0.2875)], 0.0205, bois, seg=14)
    k.box((0.044, 0.06, 0.046), (0, 0, 0.364), bois, r=0.011)

    def bras(y: float) -> tuple[float, float, float]:
        return -0.036 * (y / 0.175) ** 2, y, 0.388
    k.tube([bras(0.168 * (i / 5 - 1)) for i in range(11)], 0.0118, bois, seg=11)
    for s in (-1, 1):
        k.tube([bras(s * y) for y in (0.095, 0.099, 0.1, 0.135, 0.168, 0.178)], [0.0185, 0.0185, 0.0152, 0.0158, 0.0158, 0.0135], cuir, seg=11)
    x, y, z = bras(-0.062)
    k.lathe([(0, 0), (0.0185, 0), (0.018, 0.006), (0.012, 0.0145), (0.004, 0.017), (0.0035, 0.021), (0, 0.022)], (x, y, z + 0.0115), acier, 14)
    k.group(debut, rot=(0, 0, 9))
    k.group(debut, (xa, 0, r), (0, -15, 0))
    # selle de cuir sur son bloc réglable
    k.box((0.062, 0.0415, 0.075), (-0.085, 0, 0.285), bois, r=0.004, seg=1)
    forme = [(p.x, p.y) for p in smooth_path([(-0.1, 0), (-0.09, 0.044), (-0.056, 0.066), (-0.01, 0.055), (0.04, 0.033), (0.082, 0.024), (0.102, 0.012), (0.102, -0.012), (0.082, -0.024), (0.04, -0.033), (-0.01, -0.055), (-0.056, -0.066), (-0.09, -0.044)], 0.017, closed=True)]
    k.holes([(x * 0.84, y * 0.84) for x, y in forme[::2]], [], 0.011, (-0.083, 0, 0.356), bois, r=0.002)
    assise = k.loft([at_z(forme, z, k=q) for q, z in ((0.82, -0.013), (0.95, -0.0115), (1.0, -0.004), (0.995, 0.007), (0.93, 0.0175), (0.76, 0.0245), (0.42, 0.027))] + [[(0, 0, 0.0275)]], cuir, (-0.083, 0, 0.379), soft=True, rot=(0, -2, 0))
    cintre(assise, lambda x, y, z: (x, y, z + 1.25 * (x - 0.01) ** 2))
    k.group(0, rot=(6, 0, 0))                                # penchée sur sa béquille
    k.tube([(-0.035, -0.047, 0.262), (-0.012, -0.165, 0.012), (-0.004, -0.176, 0.0042), (0.045, -0.182, 0.0042)], 0.0056, acier, seg=8)


# --------------------------------------------------------------------------- poussette

def roue_poussette(k: Kit, x: float, y: float, r: float, large: float, jours: bool) -> None:
    """Roue de poussette autour de X : pneu, jante claire (pleine ou à cinq branches), moyeu."""
    ri, e, n = r - large * 0.55, large / 2, 20 if jours else 16
    k.lathe([(ri, -e), (r - 0.007, -e), (r, -e * 0.4), (r, e * 0.4), (r - 0.007, e), (ri, e), (ri, -e)], (x, y, r), "lib_rubber", n, rot=(0, 90, 0))
    if jours:
        k.holes(pastille(0, 0, ri + 0.001, n), secteurs(5, ri * 0.3, ri * 0.84, 26, 0), 0.012, (x - 0.006, y, r), "lib_accent", r=0, rot=(90, 0, 90), color="#d8d4cb")
    else:
        k.lathe([(0, -e * 0.7), (ri * 0.5, -e * 0.7), (ri + 0.001, -e * 0.3), (ri + 0.001, e * 0.3), (ri * 0.5, e * 0.7), (0, e * 0.7)], (x, y, r), "lib_accent", n, rot=(0, 90, 0), color="#d8d4cb")
    k.tube([(x - e - 0.003, y, r), (x + e + 0.003, y, r)], ri * 0.2, "lib_metal_black", seg=8)


@piece("poussette", "Poussette à capote", "leisure", "toy", styles=["contemporain", "scandinave"], budget=7000,
       variants=[("sable", "Sable", "#cdbb9f"), ("sauge", "Vert sauge", "#9aa88e"), ("gris", "Gris ardoise", "#6a7076"), ("rose", "Rose poudré", "#d6ab9b")],
       tags=["enfant", "bébé", "poussette", "landau", "capote", "promenade", "entrée", "garage", "buanderie", "extérieur"])
def poussette(k: Kit) -> None:
    t, noir, cuir, toile, xb = "tint_linen", "lib_metal_black", "lib_leather", "lib_weave", 0.25

    def tube(y: float) -> float:
        """Hauteur du grand tube à la profondeur y."""
        return 1.02 - (0.44 - y) * 0.82 / 0.8
    k.tube(coudes([(-xb, -0.36, 0.2), (-xb, 0.44, 1.02), (xb, 0.44, 1.02), (xb, -0.36, 0.2)], 0.07, 4), 0.0125, noir, seg=9)
    k.tube([(x, 0.44, 1.02) for x in (-0.158, -0.155, 0.155, 0.158)], [0.0145, 0.0172, 0.0172, 0.0145], cuir, seg=12)
    k.tube([(-xb, -0.36, 0.2), (xb, -0.36, 0.2)], 0.0095, noir, seg=8)
    k.tube([(-0.262, 0.33, 0.135), (0.262, 0.33, 0.135)], 0.0095, noir, seg=8)
    for s in (-1, 1):
        k.tube([(s * xb, 0.07, tube(0.07)), (s * xb, 0.33, 0.135)], 0.0115, noir, seg=9)
        k.tube([(s * xb, -0.15, tube(-0.15)), (s * xb, 0.2, 0.388)], 0.0085, noir, seg=8)
        roue_poussette(k, s * 0.284, 0.33, 0.135, 0.036, True)
        roue_poussette(k, s * xb, -0.39, 0.085, 0.032, False)
        k.tube([(s * xb, -0.36, 0.208), (s * xb, -0.36, 0.182)], 0.0165, noir, seg=10)
        k.box((0.06, 0.03, 0.012), (s * xb, -0.362, 0.174), noir, r=0.003, seg=1)
        for e in (-0.0245, 0.0245):
            k.tube([(s * xb + e, -0.362, 0.178), (s * xb + e, -0.39, 0.085)], 0.0055, noir, seg=6)
        k.lathe([(0, 0), (0.0325, 0), (0.0325, 0.082), (0.029, 0.086), (0, 0.086)], (s * 0.178, 0.07, tube(0.07)), noir, 14, rot=(0, 90 * s, 0))
    k.box((0.085, 0.034, 0.008), (0.1, 0.352, 0.146), noir, r=0.003, seg=1, rot=(-14, 0, 0))
    # panier sous le siège, plaid roulé
    fond = rounded_rect(0.4, 0.4, 0.06, 3)
    k.loft([[(x * q, y * q, z) for x, y in fond] for q, z in ((0.84, 0.0), (0.89, 0.012), (0.97, 0.075), (1.0, 0.135), (0.985, 0.135), (0.955, 0.075), (0.87, 0.016))], toile, (0, 0.01, 0.195), soft=True, color="#6d6f70")
    k.tube([(x, y + 0.01, 0.33) for x, y in fond], 0.0052, noir, seg=5, closed=True)
    k.strands([[(sx * 0.193, 0.01 + sy * 0.15, 0.33), (sx * 0.24, 0.01 + sy * 0.15, 0.4)] for sx in (-1, 1) for sy in (-1, 1)], 0.0045, toile, seg=4, color="#6d6f70")
    k.tube([(-0.135, 0.02, 0.262), (-0.125, 0.02, 0.262), (0.125, 0.02, 0.262), (0.135, 0.02, 0.262)], [0.038, 0.048, 0.048, 0.038], toile, seg=12, color="#e9dcc6")
    # siège : coque de toile à joues, matelas clair piqué, sangles
    P = smooth_path([(y, z, 0) for y, z in ((0.236, 0.962), (0.199, 0.85), (0.143, 0.7), (0.097, 0.592), (0.04, 0.545), (-0.06, 0.54), (-0.16, 0.548), (-0.205, 0.522), (-0.236, 0.43), (-0.264, 0.335))], 0.052)
    fin = len(P) - 1

    def siege(v: float, x: float, leve: float = 0.0) -> Vector:
        """Point de l'assise : v de 0 (haut du dossier) à 1 (repose-pieds), leve = écart vers l'enfant."""
        i = min(int(v * fin), fin - 1)
        p, d = P[i].lerp(P[i + 1], v * fin - i), (P[min(i + 2, fin)] - P[max(i - 1, 0)]).normalized()
        return Vector((x, p.x + d.y * leve, p.y - d.x * leve))
    rangs = []
    for j in range(fin + 1):
        v = j / fin
        joue = 0.045 + 0.045 * min(1, v / 0.15) - 0.075 * max(0.0, min(1.0, (v - 0.62) / 0.16))
        serre = 1 - 0.13 * max(0.0, 1 - v / 0.22) ** 1.5     # le haut du dossier s'arrondit sous la capote
        rangs.append([siege(v, x * serre, joue * q) for x, q in ((-0.184, 1), (-0.182, 0.5), (-0.169, 0.12), (-0.13, 0), (0, 0), (0.13, 0), (0.169, 0.12), (0.182, 0.5), (0.184, 1))])
    k.sheet(rangs, t, thick=0.014, flip=True, soft=True)
    k.sheet([[siege(0.05 + 0.063 * j, x, 0.004 + 0.018 * q * (0.45 if j % 2 else 1)) for x, q in ((-0.14, 0), (-0.105, 0.8), (-0.035, 1), (0.035, 1), (0.105, 0.8), (0.14, 0))] for j in range(12)], toile, thick=0.006, flip=True, soft=True, color="#f0e8d9")
    for s in (-1, 1):
        k.sweep([siege(v, s * x, 0.027) for v, x in ((0.09, 0.05), (0.2, 0.047), (0.3, 0.036), (0.4, 0.016))], [(-0.012, -0.0015), (0.012, -0.0015), (0.012, 0.0015), (-0.012, 0.0015)], toile, up=(0, -0.9, 0.4), color="#6d6f70")
    k.tube(coudes([(-0.188, 0.07, tube(0.07)), (-0.186, 0.17, 0.795), (-0.158, 0.25, 0.966), (0.158, 0.25, 0.966), (0.186, 0.17, 0.795), (0.188, 0.07, tube(0.07))], 0.045, 2), 0.008, noir, seg=7)
    k.tube(coudes([(-0.19, 0.07, tube(0.07)), (-0.19, -0.19, 0.525), (-0.19, -0.28, 0.325), (0.19, -0.28, 0.325), (0.19, -0.19, 0.525), (0.19, 0.07, tube(0.07))], 0.045, 3), 0.008, noir, seg=7)
    demi = [(-0.19, 0.055, 0.65), (-0.191, -0.08, 0.692), (-0.168, -0.185, 0.708), (-0.085, -0.226, 0.714), (0, -0.234, 0.715)]
    k.tube(demi + [(-x, y, z) for x, y, z in demi[-2::-1]], 0.0128, cuir, seg=9, smooth=0.055)
    doudou(k, (0.0, -0.04, 0.562), "lapin", 0.8, 7, mat=toile, color="#e6dccb", noeud="#7fa3b2", budget=550)
    # capote : trois arceaux, la toile creuse entre eux, visière
    yj, zj, nerfs, arcs = 0.137, 0.775, (44, 12, -22, -57), []
    for i in range(3):
        for j in range(4 if i < 2 else 5):
            arcs.append((nerfs[i] + (nerfs[i + 1] - nerfs[i]) * j / 4, 1 - 0.075 * math.sin(math.pi * j / 4), 0.0))
    arcs += [(nerfs[3], 1.0, 0.5), (nerfs[3], 0.99, 1.0)]
    toit = []
    for phi, creux, visiere in arcs:
        a, rang = math.radians(phi), []
        for i in range(14):
            u = math.pi * i / 13
            d = 0.34 * creux * math.sin(u) ** 0.6 if 0 < i < 13 else 0.0
            avance = 0.085 * visiere * max(0.0, math.sin(u)) ** 2.4
            rang.append((0.205 * math.copysign(abs(math.cos(u)) ** 0.5, math.cos(u)), yj + d * math.sin(a) - 0.95 * avance, zj + d * math.cos(a) - 0.3 * avance))
        toit.append(rang)
    k.sheet(toit, t, thick=0.004, soft=True)
    for j in (4, 8, len(toit) - 1):
        k.tube(toit[j], 0.0046, t, seg=5)
    for s in (-1, 1):
        k.tube([(s * 0.185, yj, zj), (s * 0.217, yj, zj)], 0.021, noir, seg=11)


# --------------------------------------------------------------------------- théâtre de marionnettes

def marionnette(k: Kit, at: tuple, genre: str, robe: str, cap: float = 0.0, penche: float = 0.0) -> None:
    """Marionnette à gaine debout, face à -Y, 25 cm : robe évasée, petits bras levés, tête de renard ou de lapin couronné."""
    debut, tissu, poil, peint, renard = len(k.parts), "lib_weave", "lib_fiber", "lib_accent", genre == "renard"
    peau, clair, rangs = "#cc8553" if renard else "#ddd2c1", "#f8f0e2", []
    for z, rx, ry, pli in ((0, 0.054, 0.04, 0.09), (0.006, 0.056, 0.042, 0.09), (0.06, 0.043, 0.034, 0.06), (0.112, 0.032, 0.027, 0.02), (0.145, 0.018, 0.018, 0.0)):
        rangs.append([(rx * (1 + pli * math.cos(6 * a)) * math.cos(a), ry * (1 + pli * math.cos(6 * a)) * math.sin(a), z) for a in (math.tau * i / 18 for i in range(18))])
    k.loft(rangs, tissu, soft=True, color=robe)
    k.tube([(0.0235 * math.cos(a), 0.0215 * math.sin(a), 0.143) for a in (math.tau * i / 12 for i in range(12))], 0.0058, tissu, seg=4, closed=True, color=clair)
    boule(k, 1, (0, 0, 0.183), poil, 0.041, 0.037, 0.038, 14, 8, peau)
    for s in (-1, 1):
        k.taper([(s * 0.02, -0.004, 0.12), (s * 0.05, -0.022, 0.118), (s * 0.064, -0.036, 0.135)], 0.0165, 0.0135, tissu, step=0.025, seg=8, color=robe)
        boule(k, 0.0135, (s * 0.067, -0.039, 0.14), poil, seg=8, n=5, color=peau)
        boule(k, 0.0044, (s * 0.0155, -0.0345, 0.191), peint, 1, 0.7, 1.15, 6, 4, ENCRE)
        if renard:
            k.taper([(s * 0.022, 0.002, 0.208), (s * 0.032, 0.002, 0.247)], 0.017, 0.003, poil, step=0.02, seg=8, color=peau)
            boule(k, 1, (s * 0.019, -0.0275, 0.17), poil, 0.0165, 0.0125, 0.0125, 8, 5, clair)
        else:
            k.taper([(s * 0.021, 0.01, 0.208), (s * 0.028, 0.013, 0.25), (s * (0.033 if s < 0 else 0.053), 0.006, 0.29 if s < 0 else 0.27)], 0.0108, 0.0068, poil, step=0.02, seg=8, color=peau)
    if renard:
        k.taper([(0, -0.028, 0.175), (0, -0.06, 0.168)], 0.0175, 0.0065, poil, step=0.02, seg=9, color=peau)
        boule(k, 0.0064, (0, -0.0635, 0.1695), peint, seg=7, n=4, color=ENCRE)
    else:
        boule(k, 1, (0, -0.033, 0.173), poil, 0.0185, 0.0125, 0.0135, 9, 5, clair)
        boule(k, 0.0052, (0, -0.0458, 0.178), peint, 1.2, 0.7, 0.9, 7, 4, "#cf8f82")
        tour = [math.tau * i / 12 for i in range(13)]
        k.sheet([[(r * math.cos(a), r * math.sin(a) - 0.01, z + pointe * (i % 2)) for i, a in enumerate(tour)] for r, z, pointe in ((0.0175, 0.2145, 0), (0.0205, 0.2255, 0.013))], peint, thick=0.0018, color="#dfb658")
    k.group(debut, rot=(0, penche, 0))
    k.group(debut, at, (0, 0, cap))


@piece("marionnettes", "Théâtre de marionnettes", "leisure", "toy", styles=["classique", "retro", "scandinave"],
       variants=[("brique", "Brique rosé", "#b8705e"), ("moutarde", "Moutarde", "#cda253"), ("sauge", "Vert sauge", "#8f9d82"), ("bleu", "Bleu gris", "#7e96a7")],
       tags=["enfant", "chambre d'enfant", "jouet", "marionnettes", "théâtre", "spectacle", "rideau", "tissu", "salon"])
def marionnettes(k: Kit) -> None:
    m, bois, toile, dore, xm, zs, zh = "tint_velvet", "lib_pine", "lib_weave", "#e3c589", 0.385, 0.655, 1.2
    for s in (-1, 1):
        k.box((0.03, 0.03, zh - 0.01), (s * xm, 0, 0.03), bois, r=0.005)
        k.box((0.036, 0.34, 0.032), (s * xm, 0, 0), bois, r=0.009)
    for z in (0.06, zh - 0.012):
        k.box((2 * xm - 0.03, 0.02, 0.03), (0, 0.003, z), bois, r=0.003, seg=1)
    k.box((2 * xm + 0.07, 0.15, 0.018), (0, -0.045, zs - 0.018), bois, r=0.006)
    pan(k, m, zs - 0.05, 8, lambda t: (-0.396, 0.396), lambda t: 0.01 + 0.004 * (1 - t), cols=6, z=0.03, y=-0.031, etages=(0, 0.5, 1))
    haut = zh - zs - 0.022                                   # rideaux tenus par une embrasse
    pan(k, m, haut, 4, lambda t: (-0.396, -0.285 + (0.268 * ((t - 0.4) / 0.6) ** 1.5 if t > 0.4 else 0.1 * (0.4 - t))), lambda t: 0.012 + 0.01 * math.exp(-((t - 0.4) / 0.15) ** 2),
        cols=6, z=zs + 0.001, y=-0.024, etages=(0, 0.22, 0.4, 0.52, 0.68, 0.85, 1))
    k.mirror(k.parts[-1])
    lien = k.tube([(-0.341 + 0.06 * math.cos(a), -0.024 + 0.036 * math.sin(a), zs + 0.4 * haut + 0.012 * math.cos(a)) for a in (math.tau * i / 12 for i in range(12))], 0.0066, toile, seg=5, closed=True, color=dore)
    k.mirror(lien)
    lambrequin = []                                          # lambrequin festonné, galon doré
    for t in (0, 1):
        rang = []
        for i in range(41):
            s, bas = i / 40, zh - 0.095 - 0.036 * abs(math.sin(5 * math.pi * i / 40)) ** 0.8
            rang.append((0.81 * (s - 0.5), -0.05 - (0.007 * (1 - t) + 0.002) * math.cos(20 * math.pi * s), bas + (zh + 0.016 - bas) * t))
        lambrequin.append(rang)
    k.sheet(lambrequin, m, thick=0.003, soft=True)
    k.tube(lambrequin[0], 0.0044, toile, seg=4, color=dore)
    fronton = [(-0.42, 0), (0.42, 0)] + [(0.42 * math.cos(a), 0.03 + 0.075 * math.sin(a) ** 1.3) for a in (math.pi * i / 14 for i in range(15))]
    k.holes(fronton, [[(x, z + 0.054) for x, z in adoucir(etoile(0.032, 0.5), 0.003, 1)]], 0.016, (0, -0.041, zh + 0.012), bois, r=0.004, rot=(90, 0, 0))
    marionnette(k, (-0.115, -0.066, zs), "renard", "#8fa58d", 14, -7)
    marionnette(k, (0.12, -0.06, zs), "lapin", "#7f9db0", -16, 8)


# --------------------------------------------------------------------------- garage à voitures

def mini_auto(k: Kit, at: tuple, cap: float, color: str, haute: bool = False, pente: float = 0.0) -> None:
    """Petite voiture de 7 cm qui roule vers -X : berline, ou fourgonnette si `haute`. pente = degrés, nez en l'air."""
    debut, peint = len(k.parts), "lib_accent"
    profil = [(-0.034, 0.006), (0.034, 0.006), (0.034, 0.031), (0.03, 0.0345), (-0.019, 0.033), (-0.0275, 0.02), (-0.035, 0.016)] if haute else \
        [(-0.034, 0.006), (0.034, 0.006), (0.0335, 0.0175), (0.022, 0.0205), (0.012, 0.03), (-0.008, 0.029), (-0.018, 0.0195), (-0.035, 0.015)]
    vitres = [[(-0.0225, 0.0215), (-0.0165, 0.0305), (-0.006, 0.0305), (-0.006, 0.0215)]] if haute else [[(-0.0145, 0.0205), (-0.0072, 0.0272), (0.001, 0.0274), (0.001, 0.0205)], [(0.0035, 0.0205), (0.0035, 0.0274), (0.0106, 0.0275), (0.0168, 0.0212)]]
    k.holes(profil, [], 0.03, (0, 0.015, 0), peint, r=0.0028, rot=(90, 0, 0), color=color)
    for s in (-1, 1):
        aplats(k, [([(-s * x, z) for x, z in v], "#53626c") for v in vitres], (0, s * 0.0154, 0), (90, 0, 180 if s > 0 else 0), peint)
        for x in (-0.0205, 0.0205):
            k.tube([(x, s * 0.0105, 0.0075), (x, s * 0.0172, 0.0075)], 0.0076, peint, seg=9, color="#3d3a38")
    k.group(debut, rot=(0, pente, 0))
    k.group(debut, at, (0, 0, cap))


@piece("garage_jouet", "Garage à étages", "leisure", "toy", variants=[DOUCEURS[3], DOUCEURS[1], ("moutarde", "Moutarde", "#dcb566"), DOUCEURS[0]], styles=["scandinave", "retro", "contemporain"],
       tags=["enfant", "chambre d'enfant", "jouet", "garage", "voitures", "petites voitures", "parking", "rampe", "ascenseur", "bois"])
def garage_jouet(k: Kit) -> None:
    m, bois, peint, acier, z0, e, xc, r0, r1 = "tint_lacquer", "lib_pine", "lib_accent", "lib_steel", 0.014, 0.141, -0.205, 0.03, 0.118
    k.net = True
    k.holes([(x - 0.018, y - 0.024) for x, y in rounded_rect(0.655, 0.365, 0.04, 4)], [], z0, (0, 0, 0), m, r=0.004)
    for z in (z0 + e, z0 + 2 * e):
        k.box((0.293, 0.269, 0.011), (0.0535, 0.0045, z - 0.011), m, r=0.002, seg=1)
        k.box((0.293, 0.008, 0.021), (0.0535, -0.127, z + 0.0002), bois, r=0.002, seg=1)
    k.holes(panneau(0.293, 2 * e + 0.036, (0, 0.012, 0.012, 0), 2), [[(x + dx, z + dz + 0.072) for x, z in rounded_rect(0.064, 0.068, 0.006, 1)] for dx in (-0.093, 0, 0.093) for dz in (0, e)], 0.01, (0.0535, 0.15, z0), bois, r=0.0015, rot=(90, 0, 0))
    for x in (-0.082, 0.0535, 0.189):
        k.tube([(x, -0.113, z0), (x, -0.113, z0 + 2 * e - 0.011)], 0.0075, bois, seg=9)
    for z in (z0, z0 + e, z0 + 2 * e):                       # places peintes
        aplats(k, [([(x - 0.0018, 0.03), (x + 0.0018, 0.03), (x + 0.0018, 0.136), (x - 0.0018, 0.136)], "#fbf7ec") for x in (-0.052, 0.008, 0.068, 0.128, 0.188)], (0, 0, z + 0.0006), mat=peint)
    k.ring(0.041, 0.045, (0.135, -0.058, z0 + 2 * e + 0.0007), peint, n=26, color="#fbf7ec")
    pas, rangs = 22, []                                      # rampe en colimaçon : deux tours, plate et sans muret en face de chaque étage
    for i in range(2 * pas + 3):
        tour, a = i / pas, math.tau * i / pas
        etage = math.floor(tour + 1e-9)
        z = z0 - 0.0006 + e * (etage + max(0.0, min(1.0, (tour - etage - 0.07) / 0.86)))
        muret = 0.001 + 0.012 * max(0.0, min(1.0, (min(tour - etage, etage + 1 - tour) * 360 - 24) / 10))
        rangs.append([(xc + r * math.cos(a), r * math.sin(a), z + dz) for r, dz in ((r0, -0.007), (r1, -0.007), (r1, muret), (r1 - 0.007, muret), (r1 - 0.008, 0), (r0, 0))])
    k.loft(rangs, m)
    k.lathe([(0, 0), (r0 - 0.0015, 0), (r0 - 0.0015, 0.345), (r0 * 0.8, 0.354), (0, 0.358)], (xc, 0, z0), bois, 18)
    for s in (-1, 1):                                        # ascenseur à manivelle
        k.box((0.012, 0.012, 0.372), (0.283, s * 0.06, z0), bois, r=0.002, seg=1)
    k.box((0.094, 0.144, 0.011), (0.2465, 0, z0 + 0.372), m, r=0.004, seg=1)
    k.tube([(0.262, -0.083, z0 + 0.348), (0.262, 0.066, z0 + 0.348)], 0.0036, acier, seg=7)
    k.tube([(0.262, -0.081, z0 + 0.348), (0.262, -0.083, z0 + 0.323)], 0.003, acier, seg=6)
    k.tube([(0.262, -0.083, z0 + 0.323), (0.262, -0.101, z0 + 0.323)], 0.0055, bois, seg=8)
    k.strands([[(0.262, y, z0 + 0.346), (0.262, y, z0 + e)] for y in (-0.044, 0.044)], 0.0012, peint, seg=4, color="#8a8378")
    k.box((0.074, 0.104, 0.008), (0.2405, 0, z0 + e - 0.008), m, r=0.0015, seg=1)
    k.box((0.03, 0.021, 0.052), (0.115, -0.176, z0), peint, r=0.004, seg=1, color="#c9705a")          # pompe
    k.box((0.02, 0.002, 0.017), (0.115, -0.1868, z0 + 0.028), peint, r=0, color="#f6efe0")
    k.tube([(0.131, -0.176, z0 + 0.04), (0.141, -0.178, z0 + 0.03), (0.139, -0.178, z0 + 0.012), (0.132, -0.178, z0 + 0.02)], 0.0021, peint, seg=5, smooth=0.012, color="#3d3a38")
    k.box((0.013, 0.013, 0.036), (-0.105, -0.176, z0), bois, r=0.002, seg=1)       # barrière
    debut = len(k.parts)
    for i in range(6):
        k.box((0.0165, 0.005, 0.008), (0.0165 * i, 0, -0.004), peint, r=0, color="#f6efe0" if i % 2 else "#c9705a")
    k.group(debut, (-0.102, -0.185, z0 + 0.028), (0, -24, 0))
    zt, rampe, monte = z0 + 2 * e, math.tau * 0.63, math.degrees(math.atan(e / (0.86 * math.tau * 0.07)))
    for x, y, z, cap, c, haute in ((-0.022, 0.082, zt, 88, "#d9977f", False), (0.098, 0.08, zt, 92, "#f0e6d2", True), (0.038, 0.084, z0 + e, 91, "#e3c17a", False), (0.075, -0.06, z0 + e, 3, "#7f9db0", True),
                                   (-0.022, 0.08, z0, 90, "#9fb08c", True), (0.045, -0.172, z0, 180, "#7fa3b2", False), (0.2405, 0.0, z0 + e, 0, "#c98f9a", False)):
        mini_auto(k, (x, y, z), cap, c, haute)
    mini_auto(k, (xc + 0.072 * math.cos(rampe), 0.072 * math.sin(rampe), z0 + e * (1 + (0.63 - 0.07) / 0.86)), math.degrees(rampe) - 90, "#cf7a62", False, monte)


# --------------------------------------------------------------------------- panier de peluches

@piece("arche_peluches", "Panier de peluches", "leisure", "toy", variants=[("naturel", "Naturel", "#cba877"), ("ecru", "Écru", "#e8dece"), ("gris", "Gris perle", "#b5b2ac"), ("terracotta", "Terracotta", "#c98c6e")],
       styles=["scandinave", "japandi", "classique"], tags=["enfant", "bébé", "chambre d'enfant", "peluches", "doudous", "panier", "corde", "rangement jouets", "ours", "lapin", "éléphant", "renard"])
def arche_peluches(k: Kit) -> None:
    m, cuir, n, h = "tint_cord", "lib_leather", 36, 0.262

    def tour(q: float, t: float) -> list[tuple[float, float, float]]:
        """Ovale du panier, relevé aux deux bouts comme une barque. t = de 0 au fond à 1 au bord."""
        return [(0.31 * q * math.cos(a), 0.23 * q * math.sin(a), t * (h + 0.032 * math.cos(2 * a))) for a in (math.tau * i / n for i in range(n))]
    k.loft([tour(q, t) for q, t in ((0.84, 0), (0.88, 0.03), (0.955, 0.33), (0.995, 0.68), (1.0, 1.0), (0.955, 1.0), (0.95, 0.68), (0.9, 0.42))], m, soft=True)
    k.tube([(x * 0.978, y * 0.978, z) for x, y, z in tour(1, 1)], 0.0108, m, seg=5, closed=True)
    for s in (-1, 1):
        k.tube([(s * 0.304, -0.062, 0.225), (s * 0.323, -0.05, 0.29), (s * 0.335, 0, 0.342), (s * 0.323, 0.05, 0.29), (s * 0.304, 0.062, 0.225)], 0.0076, cuir, seg=7, smooth=0.035)
        for y in (-0.062, 0.062):
            k.box((0.006, 0.024, 0.034), (s * 0.3035, y, 0.203), cuir, r=0.0022, seg=1, rot=(0, s * 7, 0))
    k.rumple(boule(k, 1, (0, 0, 0.125), "lib_weave", 0.275, 0.2, 0.055, 20, 6, "#efe6d6"), 0.014, 0.08)
    doudou(k, (-0.15, 0.035, 0.15), "ours", 1.28, -14, color="#c69a63", noeud="#8fa58d", penche=(0, -5), budget=520, buste=True)
    doudou(k, (0.015, 0.075, 0.165), "lapin", 1.28, 4, color="#e9dfd0", penche=(-3, 2), budget=520, buste=True)
    doudou(k, (0.17, 0.03, 0.145), "éléphant", 1.2, 20, color="#aeb2b5", penche=(0, 6), budget=520, buste=True)
    doudou(k, (0.03, -0.095, 0.135), "renard", 1.02, -8, color="#cd8650", penche=(6, 0), budget=520, buste=True)
    doudou(k, (0.235, -0.27, 0), "ours", 0.92, 24, color="#9c7b62", noeud="#d8ae60", penche=(-4, 0), budget=620)
