"""Bureau et chambre d'ado : tables de travail, abattant mural, secrétaire et sièges à roulettes.

Les plateaux restent libres (k.surface) ; casiers, tablettes et tréteaux sont garnis. Repère : on s'assied du côté -Y.
"""
import math

from mathutils import Vector

from kit import piece
from pieces.chambre import BOIS, LAQUES, boite, corbeille, facade, moulure, pile_livres, rangee_livres
from pieces.enfant import crayons


# --------------------------------------------------------------------------- papeterie

def carnet(k, x, y, z, color, w=0.148, d=0.21, ep=0.013, cap=0.0):
    """Carnet fermé par un élastique, à plat."""
    debut = len(k.parts)
    k.box((w, d, ep), (0, 0, 0), "lib_paper", r=0.0025, seg=1, color=color)
    k.box((0.004, d + 0.0008, ep + 0.0008), (w * 0.36, 0, -0.0002), "lib_paper", r=0, color="#3a332d")
    k.group(debut, (x, y, z), (0, 0, cap))


def cahier_ouvert(k, x, y, z, cap=0.0, w=0.3, d=0.21):
    """Cahier ouvert : deux pages à peine bombées, quelques lignes d'écriture et un crayon."""
    debut = len(k.parts)
    profil = [(-0.5, 0.002), (-0.34, 0.0075), (-0.14, 0.0095), (-0.03, 0.007), (0, 0.0025), (0.03, 0.007), (0.14, 0.0095), (0.34, 0.0075), (0.5, 0.002)]
    k.box((w + 0.008, d + 0.008, 0.002), (0, 0, 0), "lib_paper", r=0, color="#6f7f74")
    k.sheet([[(u * w, v, h) for u, h in profil] for v in (-d / 2, d / 2)], "lib_paper", color="#f8f3e7")
    k.strands([[(u0 * w, d / 2 - 0.03 - 0.018 * i, 0.0094), (u1 * w * (0.72 if i == 4 else 1), d / 2 - 0.03 - 0.018 * i, 0.0094)] for i in range(5) for u0, u1 in ((-0.4, -0.12),)], 0.0007, "lib_paper", seg=3, color="#7c8794")
    k.tube([(0.03, -0.07, 0.0125), (0.125, 0.045, 0.0125), (0.136, 0.0585, 0.0118)], [0.0036, 0.0036, 0.0006], "lib_paper", seg=6, color="#d39a3c")
    k.group(debut, (x, y, z), (0, 0, cap))


def lettres(k, x, y, z, n=5, h=0.11, p=0.15):
    """Enveloppes et papiers debout dans un casier, un peu de travers."""
    for i in range(n):
        k.box((0.0016, p * (1 - 0.06 * (i % 3)), h * (1 - 0.1 * ((i * 2) % 3))), (x + 0.0065 * i, y, z), "lib_paper", r=0, rot=(0, 3 * (-1) ** i, 0), color=("#f4eddd", "#d9c7a6", "#f7f2e7", "#b9c4bd", "#efe4cf")[i % 5])


# --------------------------------------------------------------------------- bureaux

@piece("bureau_120", "Bureau en bois à deux tiroirs", "table", "desk", variants=BOIS, styles=["scandinave"],
       tags=["bureau", "chambre", "chambre d'ado", "table de travail", "tiroirs", "bois", "sous-main"])
def bureau_120(k):
    m, w, d, h, e, hc, ep = "tint_oak", 1.2, 0.6, 0.75, 0.022, 0.112, 0.016
    k.plate(w, d, e, (0, 0, h - e), m, corner=0.035, r=0.006, n=5)
    wc, dc, z = w - 0.1, d - 0.07, h - e - hc
    for x in (-(wc - ep) / 2, -0.172, 0.172, (wc - ep) / 2):
        recul = 0.018 if abs(x) < 0.2 else 0                 # les séparations s'arrêtent au fond
        k.box((ep, dc - recul, hc - 0.0008), (x, -recul / 2, z + 0.0006), m, r=0.002, seg=1, grain=1)
    k.box((wc - 0.003, dc - 0.022, 0.013), (0, -0.007, z), m, r=0.0015, seg=1)
    k.box((wc - 2 * ep - 0.001, 0.014, hc - 0.001), (0, dc / 2 - 0.0085, z + 0.0002), m, r=0.001, seg=1)
    lt = (wc / 2 - ep) - 0.18
    for s in (-1, 1):
        facade(k, lt - 0.005, hc - 0.019, (s * (0.18 + lt / 2), -dc / 2 + 0.003, z + 0.0155), m, creux=(0.085, 0.024), nx=3, nz=1, nc=4)
        k.box((0.12, 0.003, 0.05), (s * (0.18 + lt / 2), -dc / 2 + 0.045, z + 0.05), m, r=0, color="#8b8073")
    carnet(k, -0.07, -0.12, z + 0.0132, "#54616b", cap=94)
    carnet(k, -0.055, -0.115, z + 0.0264, "#b9674c", cap=88)
    carnet(k, 0.09, -0.13, z + 0.0132, "#d8c39a", w=0.1, d=0.15, cap=8)
    k.box((w - 0.09, 0.012, 0.036), (0, d / 2 - 0.0115, h - 0.001), m, r=0.004)
    k.legs(wc, dc, z + 0.004, m, 0.0215, 0.0125, splay=11, inset=0.045)
    k.plate(0.64, 0.38, 0.0028, (0, -0.075, h), "lib_leather", corner=0.018, r=0.0012, n=4)
    k.surface(h)


@piece("bureau_treteaux_140", "Bureau sur tréteaux", "table", "desk", variants=BOIS, styles=["scandinave", "industriel"],
       tags=["bureau", "chambre", "atelier", "table de travail", "tréteaux", "grand plateau", "bois"])
def bureau_treteaux_140(k):
    m, bois, w, d, h, e, l = "tint_oak", "lib_pine", 1.4, 0.7, 0.74, 0.028, 0.62
    k.plate(w, d, e, (0, 0, h - e), m, corner=0.008, r=0.0035, n=3)
    zt = h - e
    for sx in (-1, 1):                                       # tréteau de menuisier : traverse, deux A, tablette
        x = sx * 0.465
        k.box((0.072, l, 0.036), (x, 0, zt - 0.0362), bois, r=0.004)
        for y in (-l / 2 + 0.05, l / 2 - 0.05):
            for s in (-1, 1):
                k.sweep([(x + s * 0.19, y, 0.0045), (x + s * 0.022, y, zt - 0.037)], (0.042, 0.024), bois, up=(0, 1, 0), corner=0.005, n=1)
            k.box((0.272, 0.02, 0.044), (x, y + math.copysign(0.0225, -y), 0.222), bois, r=0.003, seg=1)
        k.box((0.225, l - 0.1, 0.014), (x, 0, 0.2662), bois, r=0.002, seg=1)
    pile_livres(k, -0.465, -0.13, 0.2804, 4, 0.2, 0.15, cap=86, decalage=2)
    pile_livres(k, -0.465, 0.09, 0.2804, 2, 0.2, 0.15, cap=94)
    corbeille(k, 0.465, -0.02, 0.2804, 0.2, 0.34, 0.17)
    for i, (a, c) in enumerate(((0.03, "#f4eddd"), (-0.045, "#e4d3b4"), (0.075, "#c8d0c7"))):   # plans et papiers roulés dans la corbeille
        k.cyl(0.0155, 0.0155, 0.29, (0.45 + 0.02 * i, a, 0.292), "lib_paper", seg=10, rot=(7 * (-1) ** i, 6 - 5 * i, 0), color=c, bevel=0.0005)
    k.surface(h)


def coin(x, y, r, a0, a1, n=5):
    """Arc de cercle de centre (x, y), de a0 à a1 degrés."""
    return [(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


@piece("bureau_angle", "Bureau d'angle", "table", "desk", variants=BOIS, styles=["industriel", "scandinave"],
       tags=["bureau", "table de travail", "angle", "métal", "caisson", "tiroirs", "télétravail"])
def bureau_angle(k):
    m, noir, w, d, p, h, e, t = "tint_oak", "lib_metal_black", 1.4, 1.2, 0.6, 0.745, 0.025, 0.03
    X, Y, rc = w / 2, d / 2, 0.16
    plan = [*coin(-X + 0.03, -Y + 0.03, 0.03, 180, 270, 3), *coin(-X + p - 0.03, -Y + 0.03, 0.03, 270, 360, 3), *coin(-X + p + rc, Y - p - rc, rc, 180, 90, 8),
            *coin(X - 0.03, Y - p + 0.03, 0.03, 270, 360, 3), *coin(X - 0.03, Y - 0.03, 0.03, 0, 90, 3), *coin(-X + 0.03, Y - 0.03, 0.03, 90, 180, 3)]
    k.prism(plan, e, (0, 0, h - e), m, r=0.004)
    zc, a = h - e, 0.045                                      # piètement de tube carré, deux cadres et un poteau d'angle
    pieds = [(-X + a, Y - a), (X - a, Y - a), (X - a, Y - p + a), (-X + a, -Y + a), (-X + p - a, -Y + a)]
    for x, y in pieds:
        k.box((t, t, zc - 0.0062), (x, y, 0.006), noir, r=0.002, seg=1, grain=2)
        k.cyl(0.012, 0.012, 0.0062, (x, y, 0), "lib_rubber", seg=12)
    haut, bas = zc - t - 0.0004, 0.09
    for i, j, z in ((0, 1, haut), (1, 2, haut), (0, 3, haut), (3, 4, haut), (1, 2, bas), (3, 4, bas)):
        (x0, y0), (x1, y1) = pieds[i], pieds[j]
        k.box((abs(x1 - x0) - t if y0 == y1 else t, abs(y1 - y0) - t if x0 == x1 else t, t), ((x0 + x1) / 2, (y0 + y1) / 2, z), noir, r=0.002, seg=1)
    # caisson suspendu à trois tiroirs, à droite
    lc, pc, hc, xc, yc = 0.37, 0.46, 0.45, X - a - t / 2 - 0.004 - 0.185, Y - 0.07 - 0.23
    zb = zc - hc - 0.0004
    k.box((lc, pc, hc), (xc, yc, zb), m, r=0.003, color="#e9e4dc")
    for i, ht in enumerate((0.185, 0.128, 0.128)):
        z = zb + 0.003 + (0, 0.188, 0.319)[i]
        facade(k, lc - 0.004, ht - 0.002, (xc, yc - pc / 2 - 0.0195, z), m, creux=(0.1, 0.026), nx=3, nz=2, nc=4)
        k.box((0.13, 0.002, 0.05), (xc, yc - pc / 2 - 0.0005, z + ht - 0.056), noir, r=0)
    # rehausse d'écran le long du mur, livres et crayons dessus, papiers dessous
    zr, xr, yr = h + 0.115, -0.2, Y - 0.125
    k.box((0.86, 0.21, 0.018), (xr, yr, zr), m, r=0.004)
    for x in (-0.39, 0.39):
        k.box((0.005, 0.18, 0.1152), (xr + x, yr, h), noir, r=0.0008, seg=1)
    fin = rangee_livres(k, xr - 0.4, yr - 0.07, zr + 0.0182, 8, 0.2, 0.14, decalage=3)
    crayons(k, (fin + 0.07, yr - 0.02, zr + 0.018), 0.031, 0.09, "lib_accent", "#8d9a86")
    boite(k, xr + 0.25, yr, h, 0.23, 0.17, 0.09, "#d3c6ae")
    carnet(k, xr + 0.02, yr - 0.005, h + 0.0001, "#54616b", cap=90)
    carnet(k, xr + 0.03, yr - 0.008, h + 0.0133, "#b9674c", cap=84)
    k.surface(h)


@piece("bureau_mural_rabattable", "Bureau mural rabattable", "table", "desk", mount="wall", mount_height=0.73, variants=BOIS, styles=["scandinave", "industriel"],
       tags=["bureau", "chambre", "chambre d'ado", "mural", "rabattable", "abattant", "petit espace", "casiers"])
def bureau_mural_rabattable(k):
    m, laiton, w, p, h, e = "tint_oak", "lib_brass", 0.84, 0.18, 0.6, 0.02
    yb, li = -p / 2, w - 2 * e
    for z in (0, h - e):
        k.box((w, p, e), (0, 0, z), m, r=0.003)
    for s in (-1, 1):
        k.box((e, p - 0.001, h - 2 * e - 0.0004), (s * (w - e) / 2, 0, e + 0.0002), m, r=0.0025, grain=2)
    k.sheet([[(li * (i / 6 - 0.5) * 1.004, p / 2 - 0.012, e + (h - 2 * e) * j / 4) for j in range(5)] for i in range(7)], m, flip=True)
    k.box((w - 0.03, 0.006, h - 0.03), (0, p / 2 - 0.0045, 0.015), "lib_pine", r=0)
    zs = 0.315                                               # tablette, puis casiers dessous
    k.box((li, p - 0.02, 0.016), (0, -0.002, zs), m, r=0.002, seg=1)
    for x in (-0.125, 0.135):
        k.box((0.014, p - 0.024, zs - e - 0.0002), (x, 0, e), m, r=0.0015, seg=1, grain=2)
    lt = li / 2 - 0.142
    for i in range(2):                                       # deux petits tiroirs à bouton
        facade(k, lt - 0.005, 0.083, (0.142 + lt / 2, yb + 0.013, e + 0.003 + i * 0.0865), m, t=0.014, nx=2, nz=1)
        k.knob((0.142 + lt / 2, yb + 0.0132, e + 0.044 + i * 0.0865), laiton, r=0.0085)
    k.box((lt, p - 0.024, 0.012), (0.142 + lt / 2, 0, e + 0.175), m, r=0.001, seg=1)
    carnet(k, 0.142 + lt / 2, -0.005, e + 0.1872, "#54616b", w=0.14, d=0.12, cap=5)
    lettres(k, 0.18, 0, e + 0.2006, 3, 0.07, 0.11)
    rangee_livres(k, -0.394, -0.065, e + 0.0003, 6, 0.21, 0.13, decalage=1)
    crayons(k, (-0.065, 0.0, e), 0.03, 0.088, "lib_accent", "#b9674c")
    lettres(k, 0.045, 0, e + 0.001, 6, 0.16, 0.13)
    rangee_livres(k, -0.394, -0.065, zs + 0.0163, 9, 0.21, 0.13, decalage=5)
    boite(k, 0.27, -0.004, zs + 0.016, 0.24, 0.15, 0.13, "#a5b09a")
    pr = 0.46                                                # abattant ouvert, retenu par deux compas de laiton
    k.plate(w - 0.008, pr, e, (0, yb - 0.003 - pr / 2, 0), m, corner=0.025, r=0.0035, n=4)
    for s in (-1, 1):
        a, b = Vector((s * (w / 2 - 0.028), yb - 0.3, e + 0.012)), Vector((s * (w / 2 - e - 0.006), yb + 0.02, 0.33))
        k.sweep([a, b], (0.011, 0.0028), laiton, up=(1, 0, 0), corner=0.001, n=1, tip=0.001)
        k.box((0.012, 0.034, 0.02), (a.x, a.y, e), laiton, r=0.002, seg=1)
        k.cyl(0.0075, 0.0065, 0.006, (s * (w / 2 - e), b.y, b.z), laiton, seg=12, rot=(0, -90 * s, 0))
    for x in (-0.3, 0.3):
        k.cyl(0.0045, 0.0045, 0.07, (x - 0.035, yb - 0.0015, e - 0.002), laiton, seg=10, rot=(0, 90, 0))
    cahier_ouvert(k, -0.16, yb - 0.2, e + 0.0002, cap=5)
    k.surface(e)


@piece("secretaire", "Secrétaire à abattant", "table", "desk", variants=LAQUES, styles=["classique", "scandinave"],
       tags=["bureau", "chambre", "salon", "secrétaire", "abattant", "casiers", "tiroirs", "laqué"])
def secretaire(k):
    m, bois, laiton, w, d, h, zb, e = "tint_lacquer", "lib_oak", "lib_brass", 0.78, 0.38, 1.1, 0.6, 0.02
    ya, ze = -d / 2, 0.735                                    # face avant, hauteur du plan d'écriture
    for s in (-1, 1):
        k.box((e, d, h - 0.02 - zb), (s * (w - e) / 2, 0, zb), m, r=0.002, grain=2)
        for q in (-1, 1):                                    # pieds gaine et sabots de laiton
            x, y = s * (w / 2 - 0.0225), q * (d / 2 - 0.0225)
            k.sweep([(x, y, zb + 0.004), (x, y, zb - 0.02), (x, y, 0.045)], (0.044, 0.044), m, up=(0, 1, 0), corner=0.005, scale=[(1, 1), (1, 1), (0.6, 0.6)])
            k.sweep([(x, y, 0.047), (x, y, 0)], (0.044, 0.044), laiton, up=(0, 1, 0), corner=0.005, scale=[(0.64, 0.64), (0.52, 0.52)])
    k.box((w - 2 * e, 0.008, h - 0.02 - zb), (0, d / 2 - 0.006, zb), m, r=0)
    k.box((w - 2 * e, d - 0.02, 0.018), (0, -0.002, zb + 0.0004), m, r=0.0015, seg=1)
    moulure(k, w, d, h - 0.028, [(0.001, 0), (0.0045, 0.002), (0.0065, 0.008), (0.0145, 0.0115), (0.019, 0.0135), (0.0205, 0.017), (0.0205, 0.0245), (0.0175, 0.028)], m)
    arc = [(w / 2 - 0.0455 - 0.1 * math.sin(math.pi / 2 * i / 6), -0.012 - 0.04 * (1 - math.sin(math.pi / 2 * i / 6)) if i else -0.052) for i in range(7)]
    k.prism([(w / 2 - 0.0455, -0.0003), (-w / 2 + 0.0455, -0.0003), *[(-x, z) for x, z in arc], *arc[::-1]], 0.016, (0, ya + 0.02, zb), m, r=0.001, rot=(90, 0, 0))   # traverse chantournée
    li = w - 2 * e                                           # tiroir sous le plan, entre les deux tirettes qui portent l'abattant
    k.front(li - 0.062, 0.092, (0, ya + 0.0005, zb + 0.0205), m, t=0.018, frame=0.018, depth=0.004)
    for s in (-1, 1):
        k.knob((s * 0.19, ya + 0.004, zb + 0.067), laiton, r=0.0115)
        k.box((0.02, 0.27, 0.03), (s * (li / 2 - 0.014), ya - 0.075, ze - 0.0495), m, r=0.0025, seg=1)
        k.box((0.022, 0.02, 0.06), (s * (li / 2 - 0.014), ya + 0.0115, zb + 0.0205), m, r=0.001, seg=1)
    k.box((li, d - 0.022, 0.0165), (0, -0.001, ze - 0.0185), m, r=0.001, seg=1)
    # intérieur en chêne : petits tiroirs, casiers, courrier
    yi, hi = 0.055, h - 0.031 - ze                            # casiers en retrait du plan
    k.box((li - 0.0006, d - 0.022, 0.003), (0, 0.002, ze - 0.003), bois, r=0)
    k.sheet([[(li * (i / 6 - 0.5), d / 2 - 0.0125, ze + hi * j / 3) for j in range(4)] for i in range(7)], bois, flip=True)
    for s in (-1, 1):
        k.box((0.004, d - 0.02, hi), (s * (li / 2 - 0.002), 0, ze), bois, r=0, grain=2)
    ht, pc = 0.078, 0.2
    for z in (ze + ht, ze + ht + 0.135):
        k.box((li - 0.009, pc, 0.01), (0, yi + 0.018, z), bois, r=0.001, seg=1)
    for i in range(3):
        x = (i - 1) * (li - 0.012) / 3
        facade(k, (li - 0.012) / 3 - 0.004, ht - 0.005, (x, yi - 0.0805, ze + 0.0025), bois, t=0.012, nx=1, nz=1)
        k.knob((x, yi - 0.08, ze + 0.04), laiton, r=0.0065)
    for x in (-0.185, 0.0, 0.185):
        k.box((0.009, pc - 0.004, 0.1248), (x, yi + 0.02, ze + ht + 0.0101), bois, r=0.001, seg=1, grain=2)
    zc = ze + ht + 0.0102
    lettres(k, -0.335, yi + 0.02, zc, 6, 0.112, 0.15)
    lettres(k, -0.13, yi + 0.02, zc, 4, 0.1, 0.15)
    boite(k, 0.092, yi + 0.02, zc, 0.13, 0.16, 0.075, "#c4977d")
    lettres(k, 0.215, yi + 0.02, zc, 7, 0.115, 0.15)
    rangee_livres(k, -0.355, yi - 0.055, zc + 0.1352, 8, 0.1, 0.1, decalage=4, penche=False)
    crayons(k, (0.27, yi + 0.0, zc + 0.135), 0.024, 0.06, "lib_paper", "#8d9a86")
    pa = 0.33                                                # abattant ouvert : laque dessous, chêne et cuir dessus
    k.box((li - 0.004, pa, 0.012), (0, ya - pa / 2 - 0.001, ze - 0.019), m, r=0.002, seg=1)
    k.box((li - 0.012, pa - 0.008, 0.0062), (0, ya - pa / 2 - 0.001, ze - 0.0072), bois, r=0.0015, seg=1)
    k.plate(li - 0.12, pa - 0.09, 0.0012, (0, ya - pa / 2 - 0.004, ze - 0.001), "lib_leather", corner=0.012, r=0.0004, n=3)
    k.surface(ze)


# --------------------------------------------------------------------------- sièges à roulettes

def lisse(ligne, n):
    """n stations régulières tirées d'une ligne de stations (n-uplets), par des cubiques de Catmull-Rom."""
    out = []
    for i in range(n):
        t = i / (n - 1) * (len(ligne) - 1)
        j = min(int(t), len(ligne) - 2)
        u, pts = t - j, [ligne[max(0, min(len(ligne) - 1, j + q))] for q in (-1, 0, 1, 2)]
        out.append(tuple(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3) for a, b, c, d in zip(*pts)))
    return out


def gabarit(ligne, n, r_bas, r_haut, coin=0, plus=()):
    """Stations régulières d'une assise et de son dossier d'un seul tenant. ligne = [(y, z, demi-largeur, relevé des bords)], du bord avant au haut du dossier ;
    r_bas, r_haut = coins arrondis, décrits en plus par `coin` stations chacun ; plus = stations ajoutées.
    Rend [(y, z, demi, relevé, distance au bord avant, distance au bout le plus proche, normale y, normale z)], normale vers celui qui est assis."""
    fine, cumul, out = lisse(ligne, 200), [0.0], []
    for a, b in zip(fine, fine[1:]):
        cumul.append(cumul[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    total = cumul[-1]
    arrondi = [1 - math.cos(math.pi / 2 * i / coin) for i in range(coin)]
    d0, d1 = (r_bas, total - r_haut) if coin else (0, total)
    for s in sorted([r_bas * a for a in arrondi] + [total - r_haut * a for a in arrondi] + [d0 + (d1 - d0) * i / (n - 1) for i in range(n)] + list(plus)):
        j = max(1, next((i for i, c in enumerate(cumul) if c >= s - 1e-9), len(cumul) - 1))
        t = (s - cumul[j - 1]) / (cumul[j] - cumul[j - 1])
        y, z, plein, releve = (a + (b - a) * t for a, b in zip(fine[j - 1], fine[j]))
        demi = plein
        for d, r in ((s, r_bas), (total - s, r_haut)):
            demi -= r - math.sqrt(r * r - (r - d) ** 2) if d < r else 0
        a, b = fine[max(0, j - 5)], fine[min(len(fine) - 1, j + 4)]
        l = math.hypot(b[0] - a[0], b[1] - a[1])
        out.append((y, z, demi, releve * (demi / plein) ** 2.6, s, min(s, total - s), -(b[1] - a[1]) / l, (b[0] - a[0]) / l))
    return out


def peau(stations, i, u, q=0.0, e=0.0):
    """Point d'une coque à la station i ; u = de -1 à 1 en travers, q = décalage vers celui qui est assis, e = débord des côtés."""
    y, z, demi, releve, *_, ny, nz = stations[i]
    q += releve * abs(u) ** 2.6
    return ((demi + e) * u, y + ny * q, z + nz * q)


def coque(k, stations, epaisseur, mat, n=9):
    """Coque rembourrée, bords amincis ; epaisseur(s, bout) selon la distance au bord avant et au bout le plus proche."""
    us, tours = [math.sin(math.pi / 2 * (2 * j / (n - 1) - 1)) for j in range(n)], []
    for i, station in enumerate(stations):
        ep = epaisseur(*station[4:6]) / 2
        tours.append([peau(stations, i, u, c * ep * math.sqrt(1 - abs(u) ** 5)) for c, ligne in ((1, us), (-1, us[-2:0:-1])) for u in ligne])
    k.loft(tours, mat, soft=True)


def lisiere(stations, e=0.0):
    """Tour complet d'une coque, écarté de e : passepoil ou cadre."""
    n = len(stations)
    return [peau(stations, i, -1, e=e) for i in range(n)] + [peau(stations, i, 1, e=e) for i in range(n)][::-1]


def etoile(k, mat, z_haut, r=0.3, verin="lib_chrome"):
    """Piètement à cinq branches : moyeu, vérin à gaz et roulettes doubles orientées au hasard."""
    noir = "lib_plastic_dark"
    k.lathe([(0, 0.068), (0.033, 0.068), (0.036, 0.074), (0.0345, 0.112), (0.027, 0.124), (0, 0.124)], (0, 0, 0), mat, 16)
    k.cyl(0.0245, 0.0235, 0.13, (0, 0, 0.12), noir, seg=16)
    k.cyl(0.0135, 0.0135, z_haut - 0.24, (0, 0, 0.24), verin, seg=14)
    for i in range(5):
        a, debut = 90 + 72 * i, len(k.parts)
        k.sweep([(0.022, 0, 0.096), (r * 0.5, 0, 0.09), (r + 0.012, 0, 0.0695)], (0.044, 0.026), mat, up=(0, 0, 1), corner=0.007, n=1, scale=[(1, 1), (0.84, 0.86), (0.58, 0.62)], tip=0.004)
        k.group(debut, rot=(0, 0, a))
        x, y, debut = r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), len(k.parts)
        k.cyl(0.0055, 0.0055, 0.022, (0, 0, 0.046), "lib_chrome", seg=8, bevel=0.0005)
        for s in (-1, 1):                                    # galets jumelés sous un petit capot
            k.disc(0.05, 0.05, 0.017, (0.014, s * 0.012 + 0.0085, 0.025), noir, r=0, n=14, rot=(90, 0, 0))
        k.box((0.034, 0.0068, 0.03), (0.009, 0, 0.022), noir, r=0.002, seg=1)
        k.group(debut, (x, y, 0), (0, 0, a + k.rng.uniform(-70, 70)))


@piece("chaise_bureau_tissu", "Chaise de bureau en tissu", "seating", "desk_chair", variants=[("sauge", "Vert sauge", "#98a58c"), ("gris", "Gris chiné", "#a5a5a1"), ("ocre", "Ocre", "#c79a50"), ("bleu", "Bleu gris", "#74889a")],
       styles=["scandinave", "industriel"], tags=["bureau", "chambre d'ado", "chaise", "roulettes", "tissu", "pivotante", "réglable"])
def chaise_bureau_tissu(k):
    m, noir = "tint_linen", "lib_metal_black"
    ligne = [(-0.236, 0.448, 0.226, 0.0), (-0.238, 0.466, 0.228, 0.0), (-0.212, 0.481, 0.232, 0.003), (-0.12, 0.481, 0.24, 0.012), (-0.01, 0.47, 0.245, 0.025), (0.075, 0.468, 0.247, 0.042), (0.14, 0.486, 0.248, 0.06),
             (0.187, 0.53, 0.247, 0.076), (0.214, 0.592, 0.244, 0.082), (0.232, 0.66, 0.239, 0.077), (0.247, 0.73, 0.232, 0.063), (0.26, 0.8, 0.225, 0.046), (0.263, 0.818, 0.222, 0.042)]
    pli = 0.42                                               # couture entre l'assise et le dossier

    def epaisseur(s, bout):
        return 0.06 * (0.12 + 0.88 * math.sqrt(1 - (1 - min(1, bout / 0.035)) ** 2)) * (1 - 0.3 * math.exp(-((s - pli) / 0.011) ** 2))
    stations = gabarit(ligne, 20, 0.075, 0.105, coin=7, plus=(pli - 0.018, pli, pli + 0.018))
    coque(k, stations, epaisseur, m, n=11)
    n, joint = len(stations), next(i for i, st in enumerate(stations) if abs(st[4] - pli) < 1e-6)
    tour = lisiere(stations)
    k.tube(tour[:n] + [peau(stations, n - 1, u) for u in (-0.75, -0.4, 0, 0.4, 0.75)] + tour[n:], 0.0045, m, closed=True, seg=5, color="#dcd8d0")
    k.strands([[peau(stations, joint, u / 7, epaisseur(pli, 1) / 2 * math.sqrt(1 - abs(u / 7) ** 5) + 0.0002) for u in range(-7, 8)],
               [peau(stations, i, 0, -0.0302) for i, st in enumerate(stations) if st[4] > pli - 0.05 and st[5] > 0.03]], 0.0011, m, seg=3, color="#8d877d")
    k.box((0.2, 0.24, 0.012), (0, -0.01, 0.43), noir, r=0.003, seg=1)
    k.box((0.12, 0.17, 0.036), (0, 0.0, 0.396), noir, r=0.008)
    k.tube([(0.05, -0.02, 0.412), (0.2, -0.025, 0.414), (0.25, -0.027, 0.408)], [0.0048, 0.0048, 0.0062], noir, seg=8)
    etoile(k, noir, 0.4)


@piece("fauteuil_bureau_cuir", "Fauteuil de bureau en cuir", "seating", "desk_chair", variants=[("cognac", "Cognac", "#a5673a"), ("noir", "Noir", "#2c2a28"), ("creme", "Crème", "#d8cab2"), ("sapin", "Vert sapin", "#47594b")],
       styles=["classique", "industriel"], tags=["bureau", "fauteuil", "roulettes", "cuir", "accoudoirs", "dossier haut", "cannelé", "direction"])
def fauteuil_bureau_cuir(k):
    m, alu = "tint_leather", "lib_steel"
    ligne = [(-0.262, 0.452, 0.243, 0.0), (-0.259, 0.475, 0.243, 0.0), (-0.235, 0.492, 0.243, 0.002), (-0.15, 0.492, 0.244, 0.008), (-0.03, 0.479, 0.245, 0.013), (0.08, 0.47, 0.245, 0.015), (0.155, 0.478, 0.245, 0.016), (0.2, 0.515, 0.245, 0.018),
             (0.216, 0.575, 0.245, 0.02), (0.221, 0.66, 0.244, 0.024), (0.23, 0.745, 0.242, 0.026), (0.247, 0.83, 0.239, 0.026), (0.268, 0.915, 0.235, 0.024), (0.291, 1.0, 0.23, 0.018), (0.312, 1.075, 0.225, 0.01), (0.324, 1.118, 0.222, 0.004)]
    canaux = 20                                              # cuir cannelé en travers : l'épaisseur se creuse à chaque couture
    stations = gabarit(ligne, canaux * 4 + 1, 0.035, 0.06)
    pas = stations[-1][4] / canaux
    coque(k, stations, lambda s, bout: (0.019 + 0.027 * abs(math.sin(math.pi * s / pas)) ** 0.5) * min(1, 0.45 + bout / 0.03), m, n=7)
    k.tube(lisiere(gabarit(ligne, 16, 0.035, 0.06, coin=5), 0.0065), 0.0095, alu, closed=True, seg=7)   # cadre tubulaire tout autour
    for y, z, zc in ((-0.12, 0.499, 0.449), (0.07, 0.485, 0.432)):   # traverses sous l'assise, puis dans le dos
        k.tube([(-0.25, y, z), (-0.215, y, zc + 0.016), (-0.15, y, zc), (0.15, y, zc), (0.215, y, zc + 0.016), (0.25, y, z)], 0.0075, alu, seg=6)
    k.tube([(-0.25, 0.202, 0.7), (-0.2, 0.25, 0.7), (-0.1, 0.268, 0.7), (0.1, 0.268, 0.7), (0.2, 0.25, 0.7), (0.25, 0.202, 0.7)], 0.0075, alu, seg=6)
    for s in (-1, 1):                                        # accoudoirs en boucle, manchette de cuir
        k.tube([(s * 0.25, -0.1, 0.499), (s * 0.28, -0.125, 0.515), (s * 0.292, -0.14, 0.575), (s * 0.292, -0.125, 0.65), (s * 0.292, -0.065, 0.688), (s * 0.292, 0.08, 0.691), (s * 0.284, 0.168, 0.69), (s * 0.25, 0.202, 0.688)], 0.0085, alu, seg=6, smooth=0.036)
        k.cushion(0.05, 0.25, 0.027, (s * 0.292, 0.01, 0.693), m, r=0.011, crown=0.003, res=0.13)
    k.box((0.13, 0.27, 0.034), (0, -0.015, 0.4), "lib_plastic_dark", r=0.008)
    k.tube([(0.055, -0.06, 0.415), (0.2, -0.065, 0.417), (0.245, -0.067, 0.41)], [0.0045, 0.0045, 0.006], "lib_plastic_dark", seg=8)
    etoile(k, alu, 0.405, r=0.315)
