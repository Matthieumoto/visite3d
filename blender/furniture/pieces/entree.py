"""Entrée et palier : console, banc, porte-manteaux garnis, chaussures, parapluies et objets qu'on pose en rentrant.

Vêtements pendus : une peau en tranches horizontales dont les plis rayonnent depuis le col (fonction `manteau`),
sur laquelle col, revers, poches et boutons sont posés avec quelques millimètres d'épaisseur.
"""
import math

from mathutils import Vector

from kit import at_z, linear, oval, piece, rounded_rect

STYLES = ["scandinave", "industriel", "classique"]
BOIS = [("chene", "Chêne", "#c8a06f"), ("noyer", "Noyer", "#74492d"), ("noir", "Noir", "#322f2d")]
FACADES = [("blanc", "Blanc", "#f2f1ec"), ("sauge", "Vert sauge", "#a2ad94"), ("sable", "Sable", "#d8ccb8"), ("bleu", "Bleu nuit", "#46566a")]
TISSUS = [("lin", "Lin naturel", "#d9ccb6"), ("sauge", "Vert sauge", "#9aa78d"), ("bleu", "Bleu gris", "#7f92a3"), ("terracotta", "Terracotta", "#b87d60")]


def doux(t):
    """Passage progressif de 0 à 1."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def courbe(table, d):
    """Valeurs interpolées dans une table [(d, a, b…), …]."""
    for (d0, *a), (d1, *b) in zip(table, table[1:]):
        if d <= d1:
            t = max(0.0, (d - d0) / (d1 - d0))
            return [p + (q - p) * t for p, q in zip(a, b)]
    return list(table[-1][1:])


def affiner(table, m=4):
    """Table resserrée : courbe lisse (Catmull-Rom) qui passe par tous les points donnés."""
    out = []
    for i in range(len(table) - 1):
        quatre = (table[max(i - 1, 0)], table[i], table[i + 1], table[min(i + 2, len(table) - 1)])
        for j in range(m):
            t = j / m
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(*quatre)))
    return [*out, tuple(table[-1])]


def teindre(o, nx, rangees, color):
    """Rayure tissée : colore des rangées entières d'une nappe k.sheet épaissie (nx = colonnes de faces)."""
    tone, rgb = o.data.attributes["tone"].data, (*linear(color), 1)
    for j in rangees:
        for p in o.data.polygons[2 * nx * j:2 * nx * (j + 1)]:
            for li in p.loop_indices:
                tone[li].color = rgb


# --------------------------------------------------------------------------- vêtements

# distance sous le col, demi-largeur, demi-épaisseur
CARRURE = affiner(((-0.03, 0.05, 0.031), (0.0, 0.055, 0.034), (0.04, 0.068, 0.044), (0.09, 0.102, 0.052), (0.15, 0.143, 0.059), (0.22, 0.166, 0.065), (0.35, 0.174, 0.07), (0.6, 0.187, 0.077), (1.05, 0.22, 0.088)))
# épaule de la manche : distance sous le col, axe x, axe y, rayons
EPAULE = ((0.35, 0.2, -0.073, 0.056, 0.0455), (0.285, 0.195, -0.071, 0.056, 0.0455), (0.232, 0.183, -0.068, 0.054, 0.044), (0.19, 0.165, -0.065, 0.048, 0.039), (0.156, 0.146, -0.062, 0.037, 0.031), (0.131, 0.131, -0.06, 0.022, 0.02),
          (0.117, 0.122, -0.059, 0.006, 0.006))


def coupe(at, long, ampleur, graine):
    """Surface d'un manteau pendu, sous forme de fonction P(distance sous le col, direction, décalage)."""
    x0, y0, z0 = at

    def P(d, deg, e=0.0):
        """Point du manteau à d sous le col, dans la direction deg (270 = devant), décalé de e vers l'extérieur."""
        a, b = courbe(CARRURE, d)
        r = math.radians(deg)
        c, s = math.cos(r), math.sin(r)
        pli = 0.19 * doux((d - 0.06) / 0.62) * (0.5 * math.sin(5 * r + graine) + 0.45 * math.sin(9 * r + 1.7 * graine) + 0.22 * math.sin(13 * r + 2.9 * graine))
        m = 1 + pli * (1 if s < 0.2 else 0.4)
        yc = -0.052 + (0.049 - b) * doux(d / 0.2)            # col sur la patère, dos contre le mur plus bas
        x = a * ampleur * math.copysign(abs(c) ** 0.86, c) * m + c * e
        y = yc + b * math.copysign(abs(s) ** 0.86, s) * m + s * e
        ourlet = 0.007 * math.sin(3 * r + graine) * doux((d - long + 0.25) / 0.25)
        return Vector((x0 + x, y0 + min(y, -0.002), z0 - d + ourlet))
    return P


def manche_pendue(k, at, s, ampleur, manche, graine, mat, color, doublure):
    """Manche vide qui tombe droit (s = -1 à gauche, 1 à droite) : tranches horizontales du poignet à l'épaule."""
    x0, y0, z0 = at
    axe = ((manche - 0.03, 0.199, -0.09, 0.036, 0.029), (manche, 0.199, -0.09, 0.043, 0.036), (manche - 0.003, 0.199, -0.09, 0.047, 0.04), (manche * 0.87, 0.201, -0.087, 0.049, 0.041), (manche * 0.73, 0.203, -0.08, 0.052, 0.043)) + EPAULE
    tours = []
    for j, (d, x, y, rx, ry) in enumerate(axe):
        f = 0.075 * (0 < j < 8)
        tours.append([(x0 + s * x * ampleur + rx * math.cos(a) * (1 + f * math.sin(3 * a + j * 1.9 + graine)), y0 + y + ry * math.sin(a) * (1 + f * math.sin(2 * a + j * 2.3)), z0 - d)
                      for a in [math.tau * i / 12 for i in range(12)]])
    k.loft(tours, mat, caps=(False, True), color=color, soft=True)
    k.loft([tours[0], [(x0 + s * 0.199 * ampleur, y0 - 0.09, z0 - manche + 0.04)]], mat, caps=(False, False), flip=True, color=doublure)


def manteau(k, at, long, color, doublure, mat="lib_terry", ampleur=0.92, croise=False, manche=0.6, graine=0.0):
    """Manteau pendu par le col, ouvert sur sa doublure. at = (x, plan du mur, hauteur du crochet) ; long = du col à l'ourlet ; graine = dessin des plis."""
    P = coupe(at, long, ampleur, graine)
    ouv = 0.3 if croise else 0.35                             # bas du décolleté

    def largeur(d):                                          # demi-ouverture du décolleté, en degrés
        return 1 + 42 * max(0.0, 1 - d / ouv) ** 0.9

    def rang(d, e=0.0):                                       # d'un bord du devant à l'autre en passant par le dos ; sous le décolleté, un pan recouvre l'autre
        g0, g1, dessus = (-102, 286, 0.008) if d >= ouv else (largeur(d) - 90, 270 - largeur(d), 0)
        degs = [g0 - g0 * i / 13 for i in range(13)] + [180 * i / 7 for i in range(7)] + [180 + (g1 - 180) * i / 13 for i in range(14)]
        return [P(d, g, e + dessus * doux((g - 236) / 26)) for g in degs] + [P(d, g1 - 3.5, e + (0.001 if dessus else -0.003))]
    bas = [long - 0.002 - (long - ouv - 0.014) * i / 6 for i in range(7)]
    k.loft([rang(long - 0.04, -0.012), rang(long, -0.005)] + [rang(d) for d in bas] + [rang(d) for d in (ouv - 0.012, ouv * 0.77, 0.185, 0.143, 0.105, 0.07, 0.038, 0.012, 0)],
           mat, caps=(False, False), closed=False, color=color, soft=True)
    k.loft([rang(long - 0.038, -0.011)[:-1], [P(long - 0.038, 90, -0.05) + Vector((0, -0.02, 0.01))]], mat, caps=(False, False), flip=True, color=doublure)
    fond = ouv + 0.05                                        # intérieur visible par le décolleté
    k.loft([[P(d, g, -0.004) for g in range(-30, 211, 24)] for d in (0, 0.035, 0.08, 0.14, 0.21, 0.29, fond)], mat, caps=(False, False), closed=False, color=doublure, soft=True)
    k.loft([[P(fond, 30 * i - 90, -0.014) for i in range(12)], [P(fond, 90, -0.06)]], mat, caps=(False, False), color=doublure)

    revers = ((0.012, 20), (0.06, 33), (0.1, 43), (0.13, 37), (0.22, 25), (0.3, 12), (ouv + 0.03, 1.5))
    for s in (-1, 1):
        k.sheet([[P(d, 270 + s * (largeur(d) - 0.5 + courbe(revers, d)[0] * i / 3), 0.0105 - 0.002 * abs(i - 1) + 0.008 * doux((d - ouv + 0.07) / 0.07)) for i in range(4)]
                 for d in (0.012, 0.045, 0.08, 0.1, 0.13, 0.18, 0.24, 0.29, ouv + 0.028)], mat, thick=0.004, flip=s > 0, color=color)
        z = 0.42 if croise else 0.5
        k.sheet([[P(d, 270 + s * g, 0.0085) for g in (29, 38, 47, 56, 64)] for d in (z, z + 0.016, z + 0.05)], mat, thick=0.004, flip=s > 0, color=color)
        manche_pendue(k, at, s, ampleur, manche, graine, mat, color, doublure)
    # col rabattu, plus long devant
    degs = [-46 + 272 * i / 16 for i in range(17)]
    k.loft([[P(d + 0.03 * doux((abs(g - 90) - 75) / 60) * (d > 0.03), g, e) for g in degs] for d, e in ((0.078, 0.016), (0.045, 0.0165), (0.008, 0.0145), (-0.02, 0.009), (-0.026, 0.0), (-0.018, -0.007), (0.05, -0.012))],
           mat, caps=(False, False), closed=False, color=color, soft=True)
    for d in ((0.36, 0.45, 0.54) if croise else (0.42, 0.53, 0.64)):
        for g in ((257, 283) if croise else (279,)):
            k.lathe([(0.0118, 0), (0.0112, 0.0045), (0.0085, 0.0052), (0, 0.0042)], P(d, g, 0.0085), "lib_plastic_dark", 10, rot=(90, 0, 0))


def echarpe(k, at, w, av, ar, color, bande, mat="lib_wool", nx=8):
    """Écharpe à cheval sur une patère : serrée en haut, étalée en bas, pans inégaux, franges. at = dessus du crochet."""
    x0, y0, z0 = at
    pan = [1, 0.965, 0.94, 0.9, 0.875, 0.75, 0.6, 0.45, 0.3, 0.17, 0.07]
    path = [(-1, av * t, 0) for t in pan] + [(math.sin(a), 0, 0.02 * math.cos(a)) for a in [math.radians(-60 + 30 * i) for i in range(5)]] + [(1, ar * t, 0) for t in pan[::-1]]
    rows = []
    for cote, d, dz in path:
        etale = doux(d / 0.32)
        larg = 0.05 + (w - 0.05) * etale
        row = []
        for i in range(nx + 1):
            u = i / nx - 0.5
            pli = (0.017 * (1 - etale) + 0.006) * math.cos(u * math.tau * 2.1 + (0.8 if cote < 0 else 2.4))
            row.append((x0 + u * larg + (0.05 if cote > 0 else -0.018) * etale * abs(cote) + 0.006 * math.sin(d * 11), y0 + cote * (0.02 + 0.006 * etale) + pli * (0.4 + 0.6 * abs(cote)), z0 - d + dz))
        rows.append(row)
    o = k.sheet(rows, mat, thick=0.005, color=color, soft=False)
    m = len(path) - 2
    teindre(o, nx, (1, 3, m - 1, m - 3), bande)
    for row in (rows[0], rows[-1]):
        for i in range(12):
            t = (i + 0.5) / 12 * nx
            j = min(int(t), nx - 1)
            p = Vector(row[j]).lerp(Vector(row[j + 1]), t - j)
            k.tube([p + Vector((0, 0, 0.004)), p + Vector((k.rng.uniform(-0.003, 0.003), 0, -0.048))], 0.0017, mat, seg=4, color=color)


def chapeau(k, at, color, ruban, mat="lib_terry"):
    """Chapeau de feutre à bord légèrement ondulé."""
    o = k.lathe([(0, 0.004), (0.084, 0.003), (0.1, 0.002), (0.128, 0.0035), (0.147, 0.006), (0.146, 0.0085), (0.127, 0.0063), (0.1, 0.0055), (0.0895, 0.009), (0.0875, 0.032), (0.0835, 0.078), (0.076, 0.096), (0.052, 0.102),
                 (0.022, 0.0925), (0, 0.09)], at, mat, 26, color=color)
    for v in o.data.vertices:
        x, y = v.co.x, v.co.y
        v.co.z += doux((math.hypot(x, y) - 0.1) / 0.05) * (0.011 * (x / 0.147) ** 2 - 0.006 * max(0.0, -y / 0.147) ** 2)      # bord relevé sur les côtés, rabattu devant
        pince = doux((v.co.z - 0.045) / 0.05) * max(0.0, -y / 0.09) if v.co.z > 0.045 else 0                               # calotte pincée devant
        v.co.y = y * 1.12
        v.co.x = x * (0.96 - 0.16 * pince)
    b = k.lathe([(0.0885, 0.009), (0.0905, 0.01), (0.0888, 0.033), (0.087, 0.0335)], at, "lib_cotton", 26, color=ruban)
    for v in b.data.vertices:
        v.co.y *= 1.12
        v.co.x *= 0.96


def patere(k, x, y, z, mat="lib_metal_black"):
    """Double crochet sur platine : le grand en haut, le petit en bas."""
    k.box((0.024, 0.0045, 0.078), (x, y - 0.0022, z - 0.039), mat, r=0.0018, seg=1)
    for pts, r in (([(x, y - 0.002, z + 0.014), (x, y - 0.03, z + 0.008), (x, y - 0.058, z + 0.018), (x, y - 0.072, z + 0.046)], 0.0048), ([(x, y - 0.002, z - 0.016), (x, y - 0.018, z - 0.03), (x, y - 0.034, z - 0.03), (x, y - 0.042, z - 0.012)], 0.0042)):
        k.tube(pts, r, mat, seg=6, smooth=0.016)
        k.sphere(r * 1.55, (pts[-1][0], pts[-1][1], pts[-1][2] - r), mat, sub=1)


@piece("porte_manteau", "Porte-manteau mural garni", "storage", "shelf", mount="wall", mount_height=0.71, styles=STYLES, variants=BOIS,
       tags=["entrée", "porte-manteau", "patères", "manteaux", "écharpe", "chapeau", "mur"], budget=9000)
def porte_manteau(k):
    mur, zc = 0.11, 1.0
    k.box((1.02, 0.018, 0.115), (0, mur - 0.009, zc - 0.06), "tint_oak", r=0.003)
    k.box((1.02, 0.215, 0.02), (0, mur - 0.1075, zc + 0.125), "tint_oak", r=0.003)
    for x in (-0.315, 0.315):                                # équerres de la tablette
        k.box((0.022, 0.004, 0.16), (x, mur - 0.0195, zc - 0.036), "lib_metal_black", r=0.001, seg=1)
        k.box((0.022, 0.18, 0.004), (x, mur - 0.108, zc + 0.1205), "lib_metal_black", r=0.001, seg=1)
        k.tube([(x, mur - 0.02, zc + 0.03), (x, mur - 0.17, zc + 0.12)], 0.004, "lib_metal_black", seg=8)
    xs = [-0.42, -0.21, 0.0, 0.21, 0.42]
    for x in xs:
        patere(k, x, mur - 0.018, zc)
    manteau(k, (xs[0], mur - 0.02, zc + 0.034), 1.0, "#b48f62", "#5b4a3a", graine=1.1, ampleur=0.9)
    manteau(k, (xs[2], mur - 0.02, zc + 0.034), 0.76, "#3f4c5c", "#22262c", mat="lib_cotton", croise=True, manche=0.56, graine=4.0, ampleur=0.88)
    echarpe(k, (xs[4], mur - 0.08, zc + 0.04), 0.17, 0.56, 0.7, "#c9bda8", "#8f6f5a")
    chapeau(k, (-0.12, mur - 0.112, zc + 0.1455), "#a08e78", "#3c342d")


@piece("porte_manteau_pied", "Porte-manteau sur pied garni", "storage", "shelf", styles=STYLES, variants=BOIS,
       tags=["entrée", "porte-manteau", "perroquet", "manteau", "chapeau"])
def porte_manteau_pied(k):
    h = 1.8
    k.tube([(0, 0, 0.1), (0, 0, 0.9), (0, 0, h)], [0.021, 0.0195, 0.0165], "tint_oak", seg=20)
    k.sphere(0.021, (0, 0, h - 0.014), "tint_oak", sub=2)
    k.cyl(0.027, 0.027, 0.05, (0, 0, 0.13), "tint_oak", seg=22, bevel=0.004)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        c, s = math.cos(a), math.sin(a)
        k.taper([(0.012 * c, 0.012 * s, 0.16), (0.075 * c, 0.075 * s, 0.128), (0.17 * c, 0.17 * s, 0.062), (0.262 * c, 0.262 * s, 0.012)], 0.0165, 0.0115, "tint_oak", step=0.03, seg=12)
    for z, angles in ((1.6, (270, 30, 150)), (1.44, (0, 90, 180))):
        for a in map(math.radians, angles):
            c, s = math.cos(a), math.sin(a)
            k.tube([(0.01 * c, 0.01 * s, z), (0.06 * c, 0.06 * s, z + 0.022), (0.112 * c, 0.112 * s, z + 0.066)], [0.0105, 0.0098, 0.0088], "tint_oak", seg=12, smooth=None)
            k.sphere(0.0128, (0.115 * c, 0.115 * s, z + 0.058), "tint_oak", sub=2)
    manteau(k, (0, -0.022, 1.662), 0.92, "#6f7662", "#33362d", mat="lib_cotton", graine=2.3, manche=0.58)
    debut = len(k.parts)                                     # chapeau posé de travers sur la boule du mât
    chapeau(k, (0, 0, 0), "#7d6c59", "#2f2a26")
    k.group(debut, (0, 0, h - 0.063), (4, -5, 18))


# --------------------------------------------------------------------------- chaussures

DEMI_PIED = affiner(((-0.5, 0), (-0.485, 0.36), (-0.455, 0.6), (-0.4, 0.82), (-0.32, 0.95), (-0.22, 1.0), (-0.1, 0.95), (0.05, 0.79), (0.2, 0.7), (0.34, 0.71), (0.42, 0.64), (0.468, 0.46), (0.49, 0.26), (0.5, 0)))


def flanc(profil, z, y, s, cote, e):
    """Abscisse du flanc s (-1 ou 1) d'une chaussure à la hauteur z et à la profondeur y, décalée de e vers l'extérieur. profil = [(z, av, ar, k), …]."""
    av, ar, k = courbe(profil, z)
    t = (y - av) / (ar - av) - 0.5
    return s * (courbe(DEMI_PIED, t)[0] * 0.05 * k + e) - cote * 0.013 * max(0.0, -2 * t) ** 1.6


def pied(av, ar, z, k=1.0, cote=1, n=34, leve=None):
    """Contour de chaussure à la hauteur z, de y = av (bout) à y = ar (talon). cote = 1 pied droit, -1 pied gauche ; leve(y) = cambrure."""
    out = []
    for i in range(n):
        a = math.tau * i / n
        t = 0.5 * math.sin(a)
        x = math.copysign(courbe(DEMI_PIED, t)[0] * 0.05 * k, math.cos(a)) - cote * 0.013 * max(0.0, -2 * t) ** 1.6
        y = av + (t + 0.5) * (ar - av)
        out.append((x, y, z + (leve(y) if leve else 0)))
    return out


def basket(k, at, cap, cote, color="#e9e4d8", detail="#8fa08a"):
    """Basket basse en toile : semelle blanche, lacets, talon coloré."""
    debut = len(k.parts)

    def bout(y):                                             # la semelle remonte un peu au bout
        return 0.012 * max(0.0, (-y - 0.07) / 0.075) ** 2

    def tour(z, av, ar, w):
        return pied(av, ar, z, w, cote, leve=bout)
    k.loft([tour(0, -0.138, 0.137, 1.0), tour(0.004, -0.1455, 0.1435, 1.07), tour(0.023, -0.147, 0.1445, 1.09), tour(0.0265, -0.144, 0.142, 1.05)], "lib_plastic", caps=(True, True), color="#f4f2ec")
    dessus = [(0.0255, -0.139, 0.139, 1.02), (0.034, -0.1405, 0.1405, 1.03), (0.045, -0.136, 0.141, 1.0), (0.056, -0.119, 0.1405, 0.95), (0.066, -0.093, 0.1395, 0.885), (0.076, -0.061, 0.1385, 0.82), (0.086, -0.031, 0.1375, 0.765),
              (0.096, -0.008, 0.137, 0.72), (0.1035, 0.01, 0.1375, 0.7), (0.106, 0.018, 0.134, 0.65)]
    k.loft([tour(*d) for d in dessus], "lib_cotton", caps=(False, False), color=color, soft=True)
    k.loft([tour(0.106, 0.018, 0.134, 0.65), tour(0.1, 0.021, 0.129, 0.58), tour(0.06, 0.0, 0.125, 0.56)], "lib_cotton", caps=(False, True), color="#7c7468")
    talon = [[p for p in tour(z, av, ar, w * 1.03) if p[1] > 0.112] for z, av, ar, w in ((0.03, -0.14, 0.1425, 1.02), (0.06, -0.11, 0.1425, 0.93), (0.092, -0.015, 0.1395, 0.735))]
    m = min(len(t) for t in talon)
    k.loft([t[:m] for t in talon], "lib_cotton", caps=(False, False), closed=False, color=detail)
    dx = -cote * 0.004
    for i in range(5):                                       # lacets, puis nœud
        y = -0.088 + 0.0165 * i
        z = courbe([(d[1], d[0]) for d in dessus[1:]], y)[0] + bout(y) + 0.0025
        k.tube([(dx - 0.021, y + 0.002, z - 0.0085), (dx - 0.012, y, z - 0.0015), (dx, y - 0.001, z + 0.0003), (dx + 0.012, y, z - 0.0015), (dx + 0.021, y + 0.002, z - 0.0085)], 0.0023, "lib_accent", seg=5, color="#fbfaf6")
    for s in (-1, 1):
        k.tube([(dx, -0.021, 0.0965), (dx + s * 0.013, -0.028, 0.098), (dx + s * 0.027, -0.035, 0.09), (dx + s * 0.02, -0.041, 0.086), (dx + s * 0.003, -0.026, 0.0945)], 0.002, "lib_accent", seg=5, smooth=0.008, color="#fbfaf6")
    k.sheet([[(dx + larg * u, y, z - 0.0045 * u * u) for u in (-1, -0.5, 0, 0.5, 1)] for y, z, larg in ((-0.012, 0.095, 0.0185), (0.002, 0.1035, 0.019), (0.013, 0.114, 0.018), (0.02, 0.1225, 0.0145), (0.0228, 0.1265, 0.007))],
            "lib_cotton", thick=0.004, color=color, soft=True)
    k.group(debut, at, (0, 0, cap))


def bottine(k, at, cap, cote, color=None):
    """Bottine de cuir à élastique, petit talon."""
    debut = len(k.parts)

    def cambre(y):
        return 0.017 * doux((y + 0.045) / 0.075) + 0.009 * max(0.0, (-y - 0.08) / 0.07) ** 2

    def tour(z, av, ar, w):
        return pied(av, ar, z, w, cote, leve=cambre)
    k.loft([tour(0, -0.141, 0.137, 0.98), tour(0.002, -0.1455, 0.141, 1.05), tour(0.0095, -0.146, 0.1415, 1.06), tour(0.0115, -0.143, 0.139, 1.02)], "lib_plastic_dark", caps=(True, True))
    k.loft([[(x, y, z) for x, y, _ in pied(0.048 + e, 0.139 - e, 0, 0.74 - 3 * e, cote, 24)] for z, e in ((0, 0.0035), (0.002, 0.0025), (0.0185, 0.0))], "lib_plastic_dark")
    dessus = [(0.0105, -0.14, 0.137, 0.99), (0.017, -0.1425, 0.1395, 1.02), (0.03, -0.139, 0.1405, 1.0), (0.043, -0.122, 0.1395, 0.945), (0.055, -0.094, 0.138, 0.88), (0.067, -0.061, 0.1365, 0.82), (0.081, -0.033, 0.1355, 0.775),
              (0.1, -0.015, 0.1355, 0.75), (0.122, -0.009, 0.1375, 0.755), (0.142, -0.01, 0.1395, 0.77), (0.1455, -0.0085, 0.138, 0.755)]
    k.loft([tour(*d) for d in dessus], "lib_leather", caps=(False, False), color=color, soft=True)
    k.loft([tour(0.1455, -0.0085, 0.138, 0.755), tour(0.143, -0.0045, 0.134, 0.7), tour(0.07, -0.02, 0.13, 0.66)], "lib_plastic_dark", caps=(False, True), color="#8a7a68")
    for s in (-1, 1):                                        # empiècement élastique, collé au cuir
        k.sheet([[(flanc(dessus, z, 0.062 + u * larg, s, cote, 0.0012), 0.062 + u * larg, z + cambre(0.062 + u * larg)) for u in (-0.5, -0.25, 0, 0.25, 0.5)]
                 for z, larg in ((0.1425, 0.05), (0.122, 0.046), (0.1, 0.038), (0.081, 0.026), (0.067, 0.012))], "lib_plastic_dark", flip=s > 0)
    k.tube([(0, 0.139, 0.146), (0, 0.146, 0.168), (0, 0.137, 0.182), (0, 0.13, 0.168)], 0.0032, "lib_leather", seg=6, smooth=0.01)
    k.group(debut, at, (0, 0, cap))


@piece("chaussures", "Deux paires de chaussures", "decor", "decor", mount="rug", styles=STYLES,
       tags=["entrée", "chaussures", "baskets", "bottines", "palier"])
def chaussures(k):
    basket(k, (-0.245, 0.0, 0), 4, -1)
    basket(k, (-0.128, -0.022, 0), -7, 1)
    bottine(k, (0.105, 0.012, 0), 3, -1)
    bottine(k, (0.222, 0.0, 0), -4, 1)


# --------------------------------------------------------------------------- meubles

@piece("console_entree", "Console d'entrée 2 tiroirs 100", "table", "console", variants=FACADES, styles=["scandinave", "classique"],
       tags=["entrée", "console", "tiroirs", "palier", "couloir"])
def console_entree(k):
    w, d, h, zb = 1.0, 0.32, 0.8, 0.632
    k.box((w, d, 0.02), (0, 0, h - 0.02), "lib_oak", r=0.0035)
    k.box((w, d, 0.018), (0, 0, zb), "lib_oak", r=0.003)
    for x in (-w / 2 + 0.009, w / 2 - 0.009):
        k.box((0.018, d, h - zb - 0.037), (x, 0, zb + 0.0175), "lib_oak", r=0.001, seg=1, grain=2)
    k.box((0.018, d - 0.014, h - zb - 0.037), (0, -0.0055, zb + 0.0175), "lib_oak", r=0.001, seg=1, grain=2)
    k.box((w - 0.036, 0.008, h - zb - 0.038), (0, d / 2 - 0.008, zb + 0.018), "lib_oak", r=0, seg=1)
    k.box((w - 0.037, 0.002, h - zb - 0.039), (0, -d / 2 + 0.0245, zb + 0.0185), "lib_plastic_dark", r=0)
    for s in (-1, 1):
        k.front(w / 2 - 0.032, h - zb - 0.043, (s * (w / 4 - 0.0045), -d / 2 + 0.003, zb + 0.0205), "tint_lacquer", t=0.018)
        k.knob((s * (w / 4 - 0.0045), -d / 2 + 0.003, zb + 0.084), "lib_brass", r=0.0125)
    k.legs(w - 0.02, d - 0.01, zb + 0.001, "lib_oak", r_top=0.0195, r_bot=0.0115, splay=4, inset=0.05, seg=16)
    k.surface(h)


@piece("meuble_chaussures", "Meuble à chaussures 3 abattants", "storage", "dresser", variants=FACADES, styles=STYLES,
       tags=["entrée", "chaussures", "rangement", "abattants", "palier"])
def meuble_chaussures(k):
    w, d, h, z0 = 0.76, 0.21, 1.03, 0.07
    av = -d / 2
    for x in (-w / 2 + 0.009, w / 2 - 0.009):
        k.box((0.018, d - 0.002, h - z0 - 0.022), (x, 0.001, z0), "tint_lacquer", r=0.0015, seg=1)
    k.box((w - 0.035, d - 0.03, h - z0 - 0.024), (0, 0.013, z0 + 0.001), "tint_lacquer", r=0, seg=1)
    k.box((w - 0.036, 0.002, h - z0 - 0.026), (0, av + 0.0265, z0 + 0.002), "lib_plastic_dark", r=0)
    k.box((w + 0.012, d + 0.01, 0.022), (0, 0, h - 0.022), "lib_oak", r=0.003)
    n = 3
    pas = (h - z0 - 0.022) / n
    for i in range(n):                                       # abattants, prise en creux au milieu du bord haut
        z = z0 + pas * i
        k.front(w - 0.041, pas - 0.026, (0, av + 0.003, z + 0.0015), "tint_lacquer", t=0.018, r=0.0022)
        for s in (-1, 1):
            k.box(((w - 0.041) / 2 - 0.085, 0.018, 0.0225), (s * ((w - 0.041) / 4 + 0.0425), av + 0.012, z + pas - 0.0245), "tint_lacquer", r=0.0022, seg=1)
        k.box((0.18, 0.008, 0.0225), (0, av + 0.019, z + pas - 0.0245), "lib_plastic_dark", r=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl(0.0115, 0.0145, z0 + 0.001, (sx * (w / 2 - 0.05), sy * (d / 2 - 0.035), 0), "lib_metal_black", seg=14)
    k.surface(h)


@piece("banc_entree", "Banc d'entrée à coussin 100", "seating", "bench", variants=TISSUS, styles=["scandinave", "classique"],
       tags=["entrée", "banc", "coussin", "chaussures", "palier"], budget=8000)
def banc_entree(k):
    w, d, h = 1.0, 0.36, 0.42
    k.box((w, d, 0.024), (0, 0, h - 0.024), "lib_oak", r=0.004)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((0.034, 0.034, h - 0.023), (sx * (w / 2 - 0.035), sy * (d / 2 - 0.03), 0), "lib_oak", r=0.004)
        k.box((0.022, d - 0.09, 0.045), (sx * (w / 2 - 0.035), 0, h - 0.072), "lib_oak", r=0.002, seg=1)
        k.box((0.022, d - 0.09, 0.028), (sx * (w / 2 - 0.035), 0, 0.107), "lib_oak", r=0.002, seg=1)
    for sy in (-1, 1):
        k.box((w - 0.1, 0.02, 0.045), (0, sy * (d / 2 - 0.03), h - 0.072), "lib_oak", r=0.002, seg=1)
    for i in range(5):
        k.box((w - 0.058, 0.046, 0.014), (0, (i - 2) * 0.062, 0.1345), "lib_oak", r=0.0025, seg=1)
    zc = 0.1487
    k.cushion(w - 0.02, d - 0.015, 0.056, (0, 0, h - 0.002), "tint_linen", r=0.026, crown=0.009, res=0.075)
    k.tube([(x, y, h + 0.0265) for x, y in rounded_rect(w - 0.017, d - 0.012, 0.026, 4)], 0.0034, "tint_linen", seg=6, closed=True)
    # dessous : panier tressé et paire de bottines
    k.loft([at_z(rounded_rect(a, b, 0.045, 4), z, -0.24, 0.0) for a, b, z in ((0.33, 0.24, zc), (0.342, 0.252, zc + 0.006), (0.36, 0.268, zc + 0.15), (0.35, 0.258, zc + 0.15), (0.332, 0.24, zc + 0.02))], "lib_rattan")
    k.tube([(x - 0.24, y, zc + 0.152) for x, y in rounded_rect(0.356, 0.264, 0.045, 4)], 0.0075, "lib_rattan", seg=7, closed=True)
    for x, y, r, c, e in ((-0.31, 0.02, 0.085, "#b9a78c", (1, 0.95, 0.62)), (-0.19, -0.01, 0.095, "#8c9a86", (1, 1, 0.6)), (-0.25, 0.045, 0.07, "#efe8da", (1.1, 1, 0.8))):
        laine = k.sphere(r, (x, y, zc + 0.05), "lib_wool", scale=e, sub=2, color=c)
        k.rumple(laine, 0.02, 0.05)
    bottine(k, (0.16, 0.0, zc), 3, -1)
    bottine(k, (0.285, 0.004, zc), -5, 1)
    k.surface(h + 0.06)


# --------------------------------------------------------------------------- petits objets

@piece("paillasson", "Paillasson coco 70 x 45", "textile", "rug", mount="rug", styles=STYLES,
       tags=["entrée", "paillasson", "coco", "tapis", "porte"])
def paillasson(k):
    w, d = 0.7, 0.45
    k.plate(w, d, 0.004, (0, 0, 0), "lib_rubber", corner=0.006, r=0.001, n=2)
    bords = [0.03, 0.04, 0.052, 0.06]                         # deux filets sombres qui font le tour
    xs = [0, 0.003, *bords] + [0.06 + (w - 0.12) * i / 16 for i in range(1, 16)] + [w - b for b in bords[::-1]] + [w - 0.003, w]
    ys = [0, 0.003, *bords] + [0.06 + (d - 0.12) * i / 11 for i in range(1, 11)] + [d - b for b in bords[::-1]] + [d - 0.003, d]
    rows = [[(x - w / 2, y - d / 2, 0.004 if min(x, y, w - x, d - y) <= 0 else 0.0165 + k.rng.uniform(-0.0007, 0.0007)) for x in xs] for y in ys]
    o = k.sheet(rows, "lib_jute", color="#e0c79b")
    tone = o.data.attributes["tone"].data
    for p in o.data.polygons:
        x, y = p.center.x + w / 2, p.center.y + d / 2
        b = min(x, y, w - x, d - y)
        sombre = 0.03 < b < 0.04 or 0.052 < b < 0.06
        chevron = b > 0.06 and int((y - 0.06) / (d - 0.12) * 11) % 4 == 1
        if sombre or chevron:
            for li in p.loop_indices:
                tone[li].color = (*linear("#4a3c30"), 1)


def parapluie(k, at, penche, cap, color, poignee, long=0.86):
    """Parapluie fermé, pointe en bas, poignée courbe."""
    debut = len(k.parts)
    n, plis = 32, 8

    def tour(z, r, f):
        return [(r * (1 + f * math.cos(plis * a)) * math.cos(a + 0.5 * z), r * (1 + f * math.cos(plis * a)) * math.sin(a + 0.5 * z), z) for a in [math.tau * i / n for i in range(n)]]
    k.cyl(0.0032, 0.0042, 0.06, (0, 0, 0), "lib_steel", seg=10)
    k.loft([tour(0.052, 0.0055, 0), tour(0.075, 0.011, 0.1), tour(0.2, 0.0195, 0.22), tour(0.4, 0.028, 0.3), tour(0.52, 0.0315, 0.32), tour(0.575, 0.0305, 0.34), tour(0.58, 0.012, 0.1)], "lib_cotton", caps=(True, True), color=color, soft=True)
    k.cyl(0.0265, 0.0272, 0.012, (0, 0, 0.35), "lib_cotton", seg=16, color=color)
    k.tube([(0, 0, 0.57), (0, 0, long - 0.13)], 0.0045, "lib_steel", seg=10)
    k.tube([(0, 0, long - 0.14), (0, 0, long - 0.05), (0.008, 0, long - 0.016), (0.034, 0, long), (0.06, 0, long - 0.014), (0.069, 0, long - 0.045)], 0.0105, poignee, seg=10, smooth=0.014)
    k.group(debut, (0, 0, 0), (0, 0, cap))
    k.group(debut, at, penche)


@piece("parapluies", "Porte-parapluies garni", "decor", "decor", styles=STYLES, variants=[("noir", "Noir", "#26272a"), ("blanc", "Blanc", "#eceae4"), ("laiton", "Laiton", "#b99555")],
       tags=["entrée", "parapluie", "porte-parapluies", "pluie"])
def parapluies(k):
    r, h, m = 0.115, 0.5, "tint_metal_black"

    def cercle(rr, z, n=32):
        return [(rr * math.cos(math.tau * i / n), rr * math.sin(math.tau * i / n), z) for i in range(n)]
    for z, e in ((0.012, 0.006), (0.18, 0.0035), (h - 0.006, 0.006)):
        k.tube(cercle(r, z), e, m, seg=8, closed=True)
    for i in range(16):
        a = math.tau * i / 16
        k.tube([(r * math.cos(a), r * math.sin(a), 0.012), (r * math.cos(a), r * math.sin(a), h - 0.006)], 0.0026, m, seg=6)
    k.lathe([(0, 0.004), (0.104, 0.004), (0.111, 0.007), (0.1125, 0.024), (0.1105, 0.024), (0.108, 0.0095), (0, 0.0085)], (0, 0, 0), m, 32)
    parapluie(k, (0.018, -0.045, 0.01), (-6, 7, 0), 25, "#46566a", "lib_walnut")
    parapluie(k, (-0.045, 0.03, 0.01), (5, -6, 0), 160, "#8a4a3f", "lib_walnut", 0.83)
    parapluie(k, (0.05, 0.04, 0.01), (7, 5, 0), 80, "#8d9a80", "lib_plastic_dark", 0.8)


def cle(k, at, rot, mat, long=0.03):
    """Petite clé plate : tête percée, panneton à crans."""
    r = 0.0112
    tete = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(20, 341, 20)]
    crans = [(0.008, 0), (0.0095, 0.0018), (0.0115, 0), (0.015, 0.0026), (0.018, 0), (0.0215, 0.0014), (0.0245, 0)]
    corps = [(r + a, -0.0036 + b) for a, b in crans] + [(r + long, -0.0036), (r + long + 0.003, 0), (r + long, 0.0036)]
    trou = [(-0.006 + 0.0028 * math.cos(math.tau * i / 10), 0.0028 * math.sin(math.tau * i / 10)) for i in range(10)]
    k.holes(tete + corps, [trou], 0.0021, at, mat, r=0.0004, rot=rot)


@piece("vide_poche", "Vide-poche et clés", "decor", "decor", mount="surface", styles=STYLES,
       variants=[("blanc", "Blanc", "#f3f1ea"), ("sauge", "Vert sauge", "#a5b09a"), ("terracotta", "Terracotta", "#bd7b5c"), ("bleu", "Bleu gris", "#8496a6")],
       tags=["entrée", "vide-poche", "clés", "coupelle", "console"])
def vide_poche(k):
    k.lathe([(0, 0.001), (0.042, 0.001), (0.046, 0), (0.05, 0.002), (0.07, 0.0115), (0.0835, 0.0255), (0.0838, 0.0285), (0.0815, 0.0288), (0.068, 0.0165), (0.048, 0.008), (0, 0.0065)], (0, 0, 0), "tint_ceramic", 44)
    z = 0.0085
    k.tube([(0.0165 * math.cos(math.tau * i / 22) - 0.006, 0.0165 * math.sin(math.tau * i / 22) - 0.004, z + 0.003 + 0.002 * math.sin(math.tau * i / 22)) for i in range(22)], 0.0012, "lib_steel", seg=6, closed=True)
    cle(k, (0.016, -0.004, z + 0.0008), (4, -6, -14), "lib_brass", 0.031)
    cle(k, (0.009, -0.0205, z + 0.0032), (-3, -5, -52), "lib_steel", 0.026)
    cle(k, (0.0115, 0.0105, z + 0.0036), (3, -8, 30), "lib_steel", 0.028)
    porte = [(-0.0215, 0.0045), (-0.0275, -0.0135), (-0.052, -0.0125), (-0.0575, 0.0015), (-0.0555, 0.013), (-0.0285, 0.0135)]
    k.prism(porte, 0.0034, (0, 0, z + 0.0012), "lib_leather", r=0.0011, rot=(0, 4, 0))
    k.cyl(0.0028, 0.0028, 0.0048, (-0.0262, 0.0015, z + 0.0014), "lib_brass", seg=10, bevel=0.0006)
    for x, y, r, c in ((-0.012, 0.042, 0.0116, None), (0.0075, 0.047, 0.0095, None), (-0.0265, 0.034, 0.0108, None)):
        k.cyl(r, r, 0.0021, (x, y, z + 0.0032 + 0.001 * (x > -0.02)), "lib_brass", seg=20, bevel=0.0004, rot=(-7, 0, 0))
