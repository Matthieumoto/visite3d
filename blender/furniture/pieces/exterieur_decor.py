"""Extérieur, suite : ombre (parasols), feu et cuisine dehors, lumières du soir, sols à poser. (Tables et assises : exterieur.py.)

Toile de parasol : un pan entre deux baleines, creusé en son milieu, avec sa bande qui tombe (`toit`). Émail, cuve et vasques : profils
tournés. Les sols sont des modules raccordables, bord à bord : un demi-joint de chaque côté.
"""
import math

from mathutils import Vector

from kit import at_z, bm_prism, piece, rounded_rect
from pieces.cuisine_objets import melange
from pieces.exterieur import METAUX, TECK, TECKS, TOILES, claire_voie, nappe, nuance
from pieces.rangements import buche
from pieces.repas import tourne
from pieces.salon import semis

PIERRES = [("sable", "Pierre sable", "#d3c2a2"), ("gris", "Gris clair", "#a9a8a3"), ("anthracite", "Anthracite", "#55575a"), ("ivoire", "Ivoire", "#e6dfd0")]


# --------------------------------------------------------------------------- éléments communs

def voile(k, points, mat, ombre, ep=0.002):
    """Toile de parasol. Les baleines la frôlent : l'ombre cuite y ferait des taches, on pose donc normales et ombres à la main.
    ombre(rayon, dessous) = clarté, de 0 à 1 ; dessous = face tournée vers le mât."""
    o = nappe(k, points, mat, ep)
    me, normales = o.data, [Vector() for _ in o.data.vertices]
    tone = me.attributes["tone"].data
    for p in me.polygons:
        coins = [me.vertices[i].co for i in p.vertices]
        if min((a - b).length for a, b in zip(coins, coins[1:] + coins[:1])) > 2.2 * ep:      # la tranche ne compte pas
            for i in p.vertices:
                normales[i] += p.normal * p.area
        c = p.center
        dessous = p.normal.dot(Vector((c.x, c.y, 0)).normalized() + Vector((0, 0, 2))) < 0
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            q = ombre(math.hypot(v.x, v.y), dessous)
            tone[li].color = (q, q, q, 1)
    return k.halo(o, normales)


def toit(k, bouts, sommet, mat, creux=0.03, chute=1.25, bord=0.0, u0=0.08, na=4, nu=6, couture=0.0028, galon=None, chapeau=0.0):
    """Toile de parasol, du faîte (0, 0, sommet) aux bouts de baleine [(x, y, z), …] donnés dans le sens trigo. bord = hauteur de la
    bande tombante ; galon = couleur du liseré ; na, nu = mailles d'un pan en travers et en long ; chapeau = rayon du chapeau qui la couvre."""
    pointes, bas = [Vector(b) for b in bouts], []
    rayon = max(math.hypot(b.x, b.y) for b in pointes)

    def ombre(r, dessous):
        if dessous:
            return 0.6 + 0.22 * (r / rayon) ** 1.5            # un peu plus d'ombre près du mât, la toile laisse passer le jour
        return min(1.0, 0.42 + 0.58 * max(0.0, (r - 0.75 * chapeau) / (0.75 * chapeau))) if chapeau else 1.0
    for a, b in zip(pointes, pointes[1:] + pointes[:1]):
        def P(t, u, a=a, b=b):
            p, q = a.lerp(b, t), 4 * t * (1 - t)
            s = u * (1 - 0.012 * q * u)
            return Vector((p.x * s, p.y * s, sommet + (p.z - sommet) * u ** chute - creux * q * math.sin(math.pi * u ** 0.75)))
        longs = [1 - (1 - u0) * i / nu for i in range(nu + 1)]
        voile(k, [[P(j / na, u) for j in range(na + 1)] for u in longs], mat, ombre)
        k.tube([P(0, u) + Vector((0, 0, 0.0012)) for u in longs], couture, mat, seg=4)
        if not bord:
            continue
        phase, rangs = k.rng.uniform(0, 6), []                # bande tombante, à peine ondulée
        for h in (bord, bord / 2, 0):
            rang = []
            for j in range(na + 1):
                p = P(j / na, 1)
                vague = (0.004 + 0.1 * h * math.sin(math.tau * 1.5 * j / na + phase)) * math.sin(math.pi * j / na) * min(1, 4 * h / bord)
                rang.append(p + Vector((p.x, p.y, 0)).normalized() * (vague + 0.0004) - Vector((0, 0, h)))
            rangs.append(rang)
        bas += rangs[0][:-1]
        voile(k, rangs, mat, lambda r, dessous: 0.78 if dessous else 0.96)
    if galon:
        k.tube(bas, 0.0026, "lib_cotton", seg=4, closed=True, color=galon)


def roue(k, x, y, r, large, cote, seg=20):
    """Roue à bandage posée au sol, axe le long de X ; (x, y) = milieu, cote = 1 ou -1 : côté de l'enjoliveur."""
    k.lathe([(0, 0), (0.93 * r, 0), (r, 0.25 * large), (r, 0.75 * large), (0.93 * r, large), (0.8 * r, large), (0.74 * r, large - 0.006), (0.46 * r, large - 0.006), (0.4 * r, large - 0.001), (0, large - 0.001)],
            (x - cote * large / 2, y, r), "lib_rubber", seg, rot=(0, 90 * cote, 0))
    k.cyl(0.27 * r, 0.24 * r, 0.005, (x + cote * (large / 2 - 0.002), y, r), "lib_steel", seg=14, rot=(0, 90 * cote, 0))


def ustensile(k, x, y, z, genre, cap=0.0):
    """Ustensile de grillade pendu par sa boucle en (x, y, z) : spatule, fourchette ou pince, manche en bois."""
    debut, inox = len(k.parts), "lib_steel"
    k.tube([(0.009 * math.cos(a), 0, -0.009 + 0.009 * math.sin(a)) for a in (math.tau * i / 9 for i in range(9))], 0.0014, inox, seg=4, closed=True)
    k.tube([(0, 0, -0.018), (0, 0, -0.03), (0, 0, -0.09), (0, 0, -0.145)], [0.006, 0.0085, 0.0095, 0.0075], "lib_oak", seg=10, color=nuance(k, TECK))
    k.tube([(0, 0, -0.145), (0, 0, -0.275)], 0.0032, inox, seg=6)
    if genre == "spatule":
        fentes = [[(q - 0.0035, 0.024), (q + 0.0035, 0.024), (q + 0.0035, 0.074), (q - 0.0035, 0.074)] for q in (-0.02, 0, 0.02)]
        k.holes([(-0.034, 0), (0.034, 0), (0.038, 0.004), (0.034, 0.092), (0.026, 0.1), (-0.026, 0.1), (-0.034, 0.092), (-0.038, 0.004)], fentes, 0.0014, (0, 0.0007, -0.37), inox, r=0.0004, rot=(90, 0, 0))
    elif genre == "fourchette":
        k.tube([(-0.013, 0, -0.38), (-0.013, 0, -0.3), (-0.009, 0, -0.28), (0, 0, -0.274), (0.009, 0, -0.28), (0.013, 0, -0.3), (0.013, 0, -0.38)], [0.001, 0.0026, 0.0028, 0.0028, 0.0028, 0.0026, 0.001], inox, seg=6)
    else:
        for s in (-1, 1):
            k.sweep([(s * 0.004, 0, -0.2), (s * 0.011, 0, -0.3), (s * 0.006, 0, -0.38)], (0.02, 0.0018), inox, up=(1, 0, 0), corner=0.0006, tip=0, n=1, smooth=0.045)
    k.group(debut, (x, y, z), (0, 0, cap))


def charbon(k, x, y, z, r, mat="lib_rubber", color=None):
    """Morceau de charbon : caillou à facettes."""
    o = k.rumple(k.sphere(r, (x, y, z - r), mat, scale=(1, k.rng.uniform(0.7, 1), k.rng.uniform(0.6, 0.85)), sub=1, color=color, rot=(0, 0, k.rng.uniform(0, 180))), r * 0.5, r * 1.3)
    o.data.set_sharp_from_angle(angle=math.radians(18))
    return o


def langue(k, x, y, z, h, r, phase, penche=0.3, jaune=0.5, coeur=False):
    """Langue de feu en volume : goutte à trois lobes qui ondule, s'effile et penche vers l'axe ; jaune au pied (part `jaune` de la hauteur),
    puis orange, rouge en pointe ; coeur = la partie la plus chaude, jaune clair. Pas d'ombre cuite : le feu éclaire."""
    def anneau(t, n=8):
        rayon = r * (0.68 + 3.6 * t) * (1 - t) ** 1.6
        cx = x * (1 - penche * t) + 1.5 * r * math.sin(phase + 4.6 * t) * t
        cy = y * (1 - penche * t) + 1.5 * r * math.sin(1.7 * phase + 4 * t) * t
        points = [(math.tau * i / n, rayon * (1 + 0.22 * math.cos(3 * math.tau * i / n + phase + 2.6 * t))) for i in range(n)]
        return [(cx + q * math.cos(a), cy + q * math.sin(a), z + h * t) for a, q in points] if t < 1 else [(cx, cy, z + h)]

    def teinte(_x, _y, zz):
        t = min(1, max(0, (zz - z) / h))
        if coeur:
            return melange("#fff0b8", "#ffb52e", t)
        return melange("#ffffff", "#ffc061", t / jaune) if t < jaune else melange("#ffc061", "#c81e00", (t - jaune) / (1 - jaune))
    o = k.paint(k.loft([anneau(t) for t in (0, 0.1, 0.22, 0.36, 0.5, 0.64, 0.78, 0.9, 1)], "lib_bulb" if coeur else "lib_flame", caps=(False, False), soft=True), teinte)
    return k.halo(o, [v.normal.copy() for v in o.data.vertices])


# --------------------------------------------------------------------------- parasols

@piece("parasol", "Parasol à mât en bois", "outdoor", "outdoor_decor", variants=TOILES, styles=["jardin", "mediterraneen", "bord-de-mer", "classique"],
       tags=["terrasse", "jardin", "parasol", "ombre", "toile", "rond", "teck", "pied lesté"], budget=7000)
def parasol(k):
    b, c, t, inox = "lib_oak", TECK, "tint_cotton", "lib_steel"
    tour = [math.radians(22.5 + 45 * i) for i in range(8)]

    def z(r):                                                # hauteur de la toile sur une baleine
        return 2.43 - 0.39 * (r / 1.35) ** 1.25
    toit(k, [(1.35 * math.cos(a), 1.35 * math.sin(a), 2.04) for a in tour], 2.43, t, creux=0.028, bord=0.085, u0=0.09, galon="#f1e9da", chapeau=0.3)
    toit(k, [(0.3 * math.cos(a), 0.3 * math.sin(a), 2.404) for a in tour], 2.476, t, creux=0.004, bord=0.02, u0=0.05, na=2, nu=3, couture=0.002)      # chapeau : l'air chaud sort dessous
    tourne(k, [(0, 0), (0.024, 0), (0.025, 0.006), (0.013, 0.014), (0.012, 0.022), (0.025, 0.035), (0.029, 0.052), (0.022, 0.07), (0.008, 0.081), (0, 0.083)], (0, 0, 2.47), b, 20, color=c)
    tourne(k, [(0.0245, 0.06), (0.0245, 1.12)], (0, 0, 0), b, 18, color=nuance(k, c))
    tourne(k, [(0.0235, 1.24), (0.0235, 2.46)], (0, 0, 0), b, 18, color=nuance(k, c))
    k.lathe([(0.0246, 0), (0.0274, 0.0015), (0.0274, 0.1385), (0.0246, 0.14)], (0, 0, 1.11), inox, 20)
    for z0 in (2.352, 1.665):                                # noix du haut et coulisseau
        tourne(k, [(0, 0), (0.034, 0), (0.045, 0.008), (0.047, 0.03), (0.045, 0.055), (0.034, 0.063), (0, 0.063)], (0, 0, z0), b, 20, color=c)
    for a in tour:
        co, si = math.cos(a), math.sin(a)
        k.sweep([(r * co, r * si, z(r) - 0.0115) for r in (0.05, 0.4, 0.8, 1.1, 1.335)], (0.02, 0.013), b, corner=0.003, tip=0, n=1, color=nuance(k, c))
        k.sweep([(0.044 * co, 0.044 * si, 1.7), (0.62 * co, 0.62 * si, z(0.62) - 0.024)], (0.016, 0.011), b, corner=0.003, tip=0, n=1, color=nuance(k, c))
    k.cyl(0.004, 0.004, 0.086, (-0.043, 0, 1.651), inox, seg=8, rot=(0, 90, 0))
    k.strands([[(0.018, -0.031, 1.67), (0.022, -0.034, 1.5), (0.017, -0.032, 1.36), (0.022, -0.035, 1.3)], [(0.022, -0.035, 1.3), (0.027, -0.036, 1.27), (0.023, -0.038, 1.235)]], 0.0026, "lib_cotton", seg=5, color="#efe6d3")
    k.sphere(0.0075, (0.022, -0.035, 1.293), "lib_cotton", sub=1, color="#efe6d3")
    k.lathe([(0, 0), (0.236, 0), (0.247, 0.006), (0.25, 0.016), (0.25, 0.036), (0.244, 0.048), (0.232, 0.0545), (0.22, 0.056), (0.07, 0.06), (0, 0.06)], (0, 0, 0), "lib_concrete", 40)      # pied lesté
    k.lathe([(0.062, 0), (0.062, 0.005), (0.034, 0.008), (0.0305, 0.012), (0.0305, 0.34), (0.0285, 0.343), (0.0246, 0.343)], (0, 0, 0.0595), inox, 24)
    k.cyl(0.005, 0.005, 0.026, (0, -0.029, 0.34), inox, seg=8, rot=(90, 0, 0))
    k.lathe([(0, 0), (0.009, 0), (0.0165, 0.004), (0.0165, 0.012), (0.012, 0.016), (0, 0.017)], (0, -0.052, 0.34), b, 10, rot=(90, 0, 0), color=c)


@piece("parasol_deporte", "Parasol déporté carré", "outdoor", "outdoor_decor", variants=[TOILES[0], ("taupe", "Taupe", "#a08f7c"), TOILES[1], ("anthracite", "Anthracite", "#4b4e51")], styles=["contemporain", "japandi", "industriel"],
       tags=["terrasse", "jardin", "parasol", "déporté", "ombre", "carré", "aluminium", "manivelle"], budget=7000)
def parasol_deporte(k):
    f, t, q, haut, my = "lib_metal_black", "tint_cotton", 1.25, 2.49, 1.47
    bouts = [(q, 0, 2.19), (q, q, 2.11), (0, q, 2.19), (-q, q, 2.11), (-q, 0, 2.19), (-q, -q, 2.11), (0, -q, 2.19), (q, -q, 2.11)]
    toit(k, bouts, haut, t, creux=0.034, bord=0.055, chapeau=0.33)
    toit(k, [(x * 0.24, y * 0.24, 2.472 if z > 2.15 else 2.46) for x, y, z in bouts], 2.525, t, creux=0.003, bord=0.016, u0=0.06, na=2, nu=3, couture=0.002)
    bras = [(my, 0.03), (my + 0.015, 0.7), (my + 0.02, 1.4), (my - 0.01, 1.98), (my - 0.15, 2.38), (my - 0.44, 2.64), (0.62, 2.76), (0.2, 2.78), (-0.02, 2.775)]
    k.sweep([(0, y, z) for y, z in bras], (0.09, 0.054), f, up=(1, 0, 0), corner=0.014, tip=0.005, smooth=0.17, scale=[(1, 1)] * 4 + [(0.97, 1), (0.92, 0.96), (0.84, 0.92), (0.76, 0.88), (0.7, 0.86)])      # mât qui passe par-dessus la toile
    k.cyl(0.012, 0.012, 0.25, (0, 0, 2.515), f, seg=12)
    k.lathe([(0, 0), (0.03, 0.002), (0.034, 0.01), (0.026, 0.026), (0.013, 0.032)], (0, 0, 2.52), f, 20)
    k.lathe([(0, 0), (0.016, 0.001), (0.022, 0.01), (0.022, 0.024), (0.014, 0.034), (0.014, 0.4)], (0, 0, 2.05), f, 16)                                                                                          # poinçon sous la toile
    for z0, r in ((2.1, 0.036), (2.425, 0.05)):
        k.cyl(r, r, 0.04, (0, 0, z0), f, seg=14, bevel=0.004)
    for x, y, z in bouts:
        long = math.hypot(x, y)
        k.sweep([(x * u, y * u, haut + (z - haut) * u ** 1.25 - 0.0105) for u in (0.045 / long, 0.3, 0.6, 0.82, 0.988)], (0.02, 0.012), f, corner=0.003, tip=0, n=1)
        u = 0.5
        k.sweep([(0.034 * x / long, 0.034 * y / long, 2.12), (x * u, y * u, haut + (z - haut) * u ** 1.25 - 0.021)], (0.014, 0.01), f, corner=0.002, tip=0, n=1)
    k.box((0.064, 0.058, 0.135), (0, my - 0.052, 1.05), f, r=0.008)                                   # manivelle
    k.cyl(0.017, 0.015, 0.014, (0.031, my - 0.054, 1.12), "lib_steel", seg=16, rot=(0, 90, 0))
    k.sweep([(0.05, my - 0.054, 1.125), (0.051, my - 0.095, 1.02)], (0.007, 0.018), f, up=(0, 1, 0), corner=0.002, tip=0.003, n=1)
    k.cyl(0.0115, 0.0095, 0.05, (0.053, my - 0.094, 1.024), "lib_plastic_dark", seg=12, bevel=0.003, rot=(0, 90, 0))
    for lx, ly in ((0.77, 0.06), (0.06, 0.77)):               # croix au sol, quatre dalles de lest
        k.box((lx, ly, 0.013), (0, my, 0), f, r=0.002, seg=1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.add(bm_prism(rounded_rect(0.374, 0.374, 0.012, 2), 0.052, 0.006, 1), "lib_concrete", (sx * 0.1895, my + sy * 0.1895, 0.013), color=nuance(k, "#e4e2dd", 0.08))
    k.plate(0.17, 0.21, 0.009, (0, my, 0.065), f, corner=0.012, r=0.002, n=2)
    k.box((0.076, 0.112, 0.2), (0, my, 0.074), f, r=0.007)
    semis(k, [(Vector((sx * 0.066, my + sy * 0.086, 0.074)), Vector((0, 0, 1))) for sx in (-1, 1) for sy in (-1, 1)], 0.0085, 0.006, "lib_steel", 6)


# --------------------------------------------------------------------------- feu et cuisine dehors

@piece("barbecue", "Barbecue boule à charbon", "outdoor", "outdoor_decor", variants=[METAUX[3], *METAUX[:3]], styles=["jardin", "retro", "industriel"],
       tags=["terrasse", "jardin", "barbecue", "grillade", "charbon", "boule", "couvercle", "roues", "cuisine d'été"])
def barbecue(k):
    m, inox, b = "tint_lacquer", "lib_steel", "lib_oak"
    k.lathe([(0, 0.43), (0.06, 0.4305), (0.125, 0.443), (0.185, 0.473), (0.234, 0.52), (0.265, 0.58), (0.279, 0.645), (0.2835, 0.692), (0.29, 0.697), (0.2905, 0.702), (0.286, 0.7055), (0.27, 0.7055)], (0, 0, 0), m, 40)      # cuve
    k.lathe([(0.27, 0.7085), (0.2905, 0.7085), (0.2925, 0.713), (0.2895, 0.719), (0.286, 0.76), (0.272, 0.815), (0.246, 0.868), (0.206, 0.913), (0.152, 0.945), (0.088, 0.963), (0.03, 0.968), (0, 0.9683)], (0, 0, 0), m, 40)   # couvercle
    for s in (-1, 1):
        k.tube([(s * 0.055, 0, 0.955), (s * 0.055, 0, 1.0)], 0.0055, inox, seg=10)
        k.tube([(s * 0.27, -0.05, 0.655), (s * 0.325, -0.05, 0.662), (s * 0.34, -0.042, 0.664), (s * 0.34, 0.042, 0.664), (s * 0.325, 0.05, 0.662), (s * 0.27, 0.05, 0.655)], 0.0048, inox, seg=8)
        k.tube([(s * 0.34, -0.04, 0.664), (s * 0.34, -0.034, 0.664), (s * 0.34, 0.034, 0.664), (s * 0.34, 0.04, 0.664)], [0.009, 0.0115, 0.0115, 0.009], b, seg=12, color=nuance(k, TECK))
    k.tube([(-0.085, 0, 1.004), (-0.078, 0, 1.004), (0, 0, 1.004), (0.078, 0, 1.004), (0.085, 0, 1.004)], [0.01, 0.013, 0.0148, 0.013, 0.01], b, seg=14, color=nuance(k, TECK))
    k.add(bm_prism(rounded_rect(0.15, 0.052, 0.01, 3), 0.0018, 0.0006, 1), inox, (0, 0, 0.978))                                                                                                                   # pare-chaleur
    debut = len(k.parts)                                     # évent du couvercle
    k.lathe([(0, 0), (0.037, 0), (0.037, 0.0025), (0.035, 0.004), (0, 0.0045)], (0, 0, 0), inox, 24)
    semis(k, [(Vector((0.021 * math.cos(a), 0.021 * math.sin(a), 0.0045)), Vector((0, 0, 1))) for a in (0.3, 1.87, 3.44, 5.01)], 0.0075, 0.0004, "lib_rubber", 10)
    k.box((0.01, 0.024, 0.009), (0.034, 0, 0.002), inox, r=0.001, seg=1)
    k.group(debut, (0.204 * math.cos(2.6), 0.204 * math.sin(2.6), 0.9125), (0, 39, math.degrees(2.6)))
    debut = len(k.parts)                                     # thermomètre
    k.lathe([(0, 0), (0.0275, 0), (0.0275, 0.01), (0.0245, 0.012), (0.0225, 0.0095), (0, 0.0095)], (0, 0, 0), inox, 24)
    k.cyl(0.0222, 0.0222, 0.0006, (0, 0, 0.0095), "lib_paper", seg=20, bevel=0)
    k.box((0.017, 0.0016, 0.0006), (0.005, 0.0035, 0.0101), "lib_rubber", r=0, rot=(0, 0, 35))
    k.group(debut, (0, -0.2575, 0.841), (0, 63, -90))
    pieds = [(0, -0.197, 0.535), (0, -0.312, 0.008)], *([(s * 0.161, 0.113, 0.535), (s * 0.246, 0.172, 0.078)] for s in (-1, 1))
    for haut, bas in pieds:
        k.tube([haut, bas], 0.0115, inox, seg=12)
    k.cyl(0.0145, 0.014, 0.03, (0, -0.3115, 0), "lib_rubber", seg=14, bevel=0.003)
    k.tube([(-0.28, 0.172, 0.078), (0.28, 0.172, 0.078)], 0.005, inox, seg=8)
    for s in (-1, 1):
        roue(k, s * 0.276, 0.172, 0.078, 0.028, s)
    k.tube([(0.27 * math.cos(a), 0.27 * math.sin(a), 0.175) for a in (math.tau * i / 30 for i in range(30))], 0.0036, inox, seg=5, closed=True)
    k.strands([[(-math.sqrt(0.0727 - y * y), y, 0.177), (math.sqrt(0.0727 - y * y), y, 0.177)] for y in (-0.24 + 0.048 * i for i in range(11))], 0.002, inox, seg=4)                                             # tablette en fil
    k.lathe([(0, 0.355), (0.07, 0.355), (0.085, 0.362), (0.09, 0.372), (0.091, 0.43), (0.088, 0.434)], (0, 0, 0), inox, 22)                                                                                       # cendrier
    k.tube([(0, -0.08, 0.41), (0, -0.15, 0.403), (0, -0.2, 0.392)], 0.0035, inox, seg=6)
    k.sphere(0.009, (0, -0.203, 0.382), "lib_rubber", sub=1)
    x, y = 0.12, 0.055                                       # seau à charbon sur la tablette
    k.lathe([(0, 0.002), (0.072, 0.002), (0.074, 0), (0.0775, 0.003), (0.0935, 0.122), (0.097, 0.125), (0.0965, 0.129), (0.092, 0.128), (0.085, 0.09), (0, 0.09)], (x, y, 0.179), inox, 20)
    k.tube([(x - 0.094, y, 0.297), (x - 0.098, y - 0.03, 0.29), (x - 0.06, y - 0.092, 0.274), (x, y - 0.112, 0.268), (x + 0.06, y - 0.092, 0.274), (x + 0.098, y - 0.03, 0.29), (x + 0.094, y, 0.297)], 0.002, inox, seg=5, smooth=0.03)
    for i in range(9):
        a, r = 2.4 * i, 0.021 * math.sqrt(i) * 1.02
        charbon(k, x + r * math.cos(a), y + r * math.sin(a), 0.303 - 0.12 * r, k.rng.uniform(0.02, 0.027))
    for i, genre in enumerate(("spatule", "fourchette")):     # pendus à la poignée droite
        ustensile(k, 0.3545, -0.022 + 0.05 * i, 0.664, genre, 90)


@piece("plancha_desserte", "Desserte avec plancha", "outdoor", "outdoor_decor", variants=METAUX, styles=["contemporain", "jardin", "industriel", "mediterraneen"],
       tags=["terrasse", "jardin", "plancha", "gaz", "desserte", "cuisine d'été", "teck", "roulettes", "grillade"], budget=8000)
def plancha_desserte(k):
    m, b, inox, f, c, pvc, k.net = "tint_lacquer", "lib_oak", "lib_steel", "lib_metal_black", TECK, "lib_plastic", True
    for s in (-1, 1):                                        # châssis soudé
        for t in (-1, 1):
            bas = 0.0 if s > 0 else 0.095
            k.box((0.034, 0.034, 0.776 - bas), (s * 0.54, t * 0.218, bas), m, r=0.003, seg=1)
            if s > 0:
                k.lathe([(0, 0), (0.02, 0), (0.0195, 0.013)], (s * 0.54, t * 0.218, 0), f, 12)
        for z in (0.165, 0.742):
            k.box((0.024, 0.404, 0.034), (s * 0.54, 0, z), m, r=0.003, seg=1)
            k.box((1.048, 0.024, 0.034), (0, s * 0.218, z), m, r=0.003, seg=1)
        k.lathe([(0, 0), (0.063, 0), (0.0675, 0.008), (0.0675, 0.024), (0.063, 0.032), (0.05, 0.032), (0.046, 0.027), (0.024, 0.027), (0.02, 0.032), (0, 0.032)], (-0.54, s * 0.23, 0.0675), f, 18, rot=(-90 * s, 0, 0))      # roues, axe en Y
        k.box((0.03, 0.02, 0.08), (-0.54, s * 0.218, 0.05), m, r=0.003, seg=1)
    k.tube([(-0.54, -0.25, 0.0675), (-0.54, 0.25, 0.0675)], 0.006, inox, seg=8)
    claire_voie(k, [(-0.575, -0.252), (0.575, -0.252), (0.575, 0.252), (-0.575, 0.252)], 0.776, 0.024, b, 5, jeu=0.004, base=c, r=0.003)                                                                          # plateau
    claire_voie(k, [(-0.522, -0.2), (0.522, -0.2), (0.522, 0.2), (-0.522, 0.2)], 0.199, 0.018, b, 5, jeu=0.01, base=c)
    k.surface(0.8)
    x = -0.272                                               # plancha à gaz
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.lathe([(0.013, 0), (0.015, 0.016)], (x + sx * 0.23, sy * 0.155, 0.8), f, 10)
    k.box((0.54, 0.4, 0.078), (x, 0, 0.815), inox, r=0.01)
    k.box((0.56, 0.42, 0.007), (x, 0, 0.892), inox, r=0.002, seg=1)
    k.add(bm_prism(rounded_rect(0.49, 0.345, 0.016, 3), 0.014, 0.003), f, (x, 0.012, 0.8975))
    k.box((0.54, 0.0025, 0.072), (x, 0.203, 0.897), inox, r=0.001, seg=1, rot=(-5, 0, 0))
    for s in (-1, 1):
        k.prism([(-0.17, 0), (0.203, 0), (0.209, 0.07), (0.17, 0.07), (-0.17, 0.012)], 0.0025, (x + s * 0.268 - 0.00125, 0, 0.897), inox, r=0, rot=(90, 0, 90))
        k.lathe([(0, 0), (0.021, 0), (0.0205, 0.004), (0.0175, 0.006), (0.0165, 0.021), (0.0145, 0.0235), (0, 0.024)], (x + s * 0.15, -0.2, 0.852), f, 14, rot=(90, 0, 0))
        k.box((0.0022, 0.0012, 0.014), (x + s * 0.15, -0.2238, 0.852), pvc, r=0, rot=(0, 28 * s, 0))
    k.box((0.13, 0.012, 0.022), (x, -0.2, 0.838), f, r=0.002, seg=1)                                                                                                                                             # tiroir à graisses
    k.tube([(x - 0.04, -0.205, 0.848), (x - 0.036, -0.221, 0.848), (x + 0.036, -0.221, 0.848), (x + 0.04, -0.205, 0.848)], 0.003, inox, seg=6)
    gx = -0.33                                               # bouteille de gaz et son tuyau
    k.lathe([(0, 0.012), (0.1, 0.012), (0.105, 0), (0.112, 0), (0.115, 0.02), (0.127, 0.04), (0.13, 0.06), (0.13, 0.225), (0.124, 0.262), (0.1, 0.292), (0.055, 0.306), (0, 0.308)], (gx, 0.01, 0.217), pvc, 22, color="#8fa5ad")
    k.lathe([(0.066, 0.29), (0.07, 0.296), (0.072, 0.37), (0.069, 0.373), (0.066, 0.37), (0.063, 0.3)], (gx, 0.01, 0.217), pvc, 18, color="#8fa5ad")
    k.cyl(0.017, 0.014, 0.05, (gx, 0.01, 0.52), "lib_steel", seg=12)
    k.tube([(gx, 0.01, 0.56), (gx + 0.03, 0.05, 0.59), (gx + 0.08, 0.17, 0.62), (gx + 0.1, 0.245, 0.68), (gx + 0.09, 0.265, 0.77), (gx + 0.07, 0.24, 0.835), (gx + 0.06, 0.2, 0.845)], 0.0065, f, seg=6, smooth=0.04)
    pile = [(0, 0), (0.066, 0), (0.07, 0.003)]               # pile d'assiettes
    for i in range(4):
        h = 0.016 + 0.0085 * i
        pile += [(0.1245, h), (0.1255, h + 0.0026), (0.108, h + 0.0012)]
    k.lathe([*pile, (0.07, 0.034), (0, 0.0335)], (0.09, -0.02, 0.217), pvc, 20, color="#f3efe6")
    k.box((0.3, 0.2, 0.008), (0.36, 0, 0.218), b, r=0, color=nuance(k, c))                                                                                                                             # caisse et bouteilles
    for i in range(3):
        for s in (-1, 1):
            k.box((0.3, 0.008, 0.036), (0.36, s * 0.098, 0.222 + 0.046 * i), b, r=0, color=nuance(k, c))
            k.box((0.008, 0.188, 0.036), (0.36 + s * 0.146, 0, 0.222 + 0.046 * i), b, r=0, color=nuance(k, c))
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((0.016, 0.016, 0.13), (0.36 + sx * 0.134, sy * 0.086, 0.222), b, r=0, color=nuance(k, c))
    for dx, dy, r, h, teinte, bouchon in ((-0.08, 0.03, 0.034, 0.29, "#c9a33c", "#5d6b3e"), (0.0, -0.035, 0.036, 0.26, "#5b6f47", "#cbb692"), (0.075, 0.03, 0.036, 0.3, "#efe9dc", "#b1603f")):
        k.lathe([(0, 0), (0.93 * r, 0), (r, 0.006), (r, 0.56 * h), (0.84 * r, 0.66 * h), (0.4 * r, 0.78 * h), (0.36 * r, 0.92 * h)], (0.36 + dx, dy, 0.226), pvc, 12, color=teinte)
        k.lathe([(0.42 * r, 0), (0.42 * r, 0.085 * h), (0.36 * r, 0.09 * h), (0, 0.09 * h)], (0.36 + dx, dy, 0.226 + 0.91 * h), pvc, 10, color=bouchon)
    for s in (-1, 1):                                        # barre de poussée, torchon
        k.tube([(0.552, s * 0.17, 0.745), (0.61, s * 0.17, 0.745)], 0.006, inox, seg=8)
    k.tube([(0.61, -0.21, 0.745), (0.61, 0.21, 0.745)], 0.0125, b, seg=12, color=nuance(k, c))
    k.hung(0.26, 0.29, 0.24, (0.61, -0.02, 0.745), "lib_linen", bar=0.0135, thick=0.003, wave=0.005, nx=5, rot=(0, 0, 90), bands=((0.03, 0.042, "#a9644a"), (0.056, 0.062, "#a9644a")))
    k.tube([(0.07, -0.247, 0.755), (0.42, -0.247, 0.755)], 0.004, inox, seg=8)                                                                                                                                    # ustensiles pendus devant
    for x0 in (0.09, 0.4):
        k.tube([(x0, -0.228, 0.755), (x0, -0.247, 0.755)], 0.0035, inox, seg=6)
    for x0, genre in ((0.18, "spatule"), (0.31, "pince")):
        k.tube([(x0, -0.2515, 0.758), (x0, -0.256, 0.75), (x0, -0.257, 0.738), (x0, -0.252, 0.731), (x0, -0.262, 0.727)], 0.0016, inox, seg=5)
        ustensile(k, x0, -0.258, 0.741, genre)


@piece("brasero", "Brasero en acier", "outdoor", "outdoor_decor", variants=[("corten", "Acier corten", "#96552f"), ("noir", "Noir", "#2f2d2c"), ("gris", "Gris béton", "#9d9992")], styles=["industriel", "contemporain", "jardin"],
       tags=["terrasse", "jardin", "brasero", "feu", "bûches", "flammes", "corten", "soirée", "chaleur"])
def brasero(k):
    m, r0, r1, z0 = "tint_concrete", 0.3845, 0.378, 0.5345    # vasque en calotte de sphère, centre à la hauteur z0
    angles = [math.radians(74) * i / 9 for i in range(10)]
    vasque = [(r0 * math.sin(a), z0 - r0 * math.cos(a)) for a in angles]
    x, z = vasque[-1]
    k.lathe([*vasque, (0.434, z), (0.4365, z + 0.003), (0.434, z + 0.006), (0.3665, z + 0.006), *((r1 * math.sin(a), z0 - r1 * math.cos(a)) for a in angles[-2:2:-1])], (0, 0, 0), m, 44)
    k.lathe([(0, 0), (0.19, 0), (0.1915, 0.002), (0.19, 0.006), (0.165, 0.0065), (0.112, 0.17)], (0, 0, 0), m, 36)
    for s in (-1, 1):
        k.tube([(s * 0.425, -0.062, z + 0.003), (s * 0.462, -0.056, z + 0.003), (s * 0.474, -0.034, z + 0.003), (s * 0.474, 0.034, z + 0.003), (s * 0.462, 0.056, z + 0.003), (s * 0.425, 0.062, z + 0.003)], 0.0065, m, seg=8)
    k.rumple(k.lathe([(0.262, 0.258), (0.2, 0.27), (0.13, 0.277), (0.06, 0.281), (0, 0.282)], (0, 0, 0), "lib_paper", 28, color="#837c73"), 0.012, 0.06)
    for i in range(20):                                      # braises au milieu, charbons autour
        a, r = 2.4 * i, 0.045 * math.sqrt(i + 0.4)
        chaud = i < 11
        charbon(k, r * math.cos(a), r * math.sin(a), 0.302 - 0.05 * r, k.rng.uniform(0.018, 0.03), "lib_flame" if chaud else "lib_paper", "#d0481a" if chaud else "#2d2825")
    for i in range(5):                                       # bûches en faisceau, noircies en haut
        a, debut = math.radians(20 + 72 * i + k.rng.uniform(-7, 7)), len(k.parts)
        bas, haut = Vector((0.215 * math.cos(a), 0.215 * math.sin(a), 0.315)), Vector((-0.02 * math.cos(a + 0.7), -0.02 * math.sin(a + 0.7), 0.515 + 0.012 * i))
        buche(k, bas, haut, k.rng.uniform(0.032, 0.04), n=10)
        for o in k.parts[debut:]:
            bois = o.data.materials[0].name != "lib_bark"
            k.paint(o, lambda x, y, z, bois=bois: melange("#cda673" if bois else "#ffffff", "#2b2421", min(1, max(0, (z - 0.34) / 0.12))))
    for x, y, h, r, phase in ((0.012, 0.0, 0.47, 0.036, 0.4), (0.055, 0.035, 0.36, 0.03, 2.1), (-0.05, 0.035, 0.41, 0.032, 3.7), (-0.005, -0.06, 0.33, 0.03, 5.2)):
        langue(k, x, y, 0.29, h, r, phase, jaune=0.4)
    for i, (h, r) in enumerate(((0.29, 0.033), (0.2, 0.028), (0.32, 0.034), (0.18, 0.028), (0.25, 0.031))):      # entre les bûches
        a = math.radians(56 + 72 * i)
        langue(k, 0.12 * math.cos(a), 0.12 * math.sin(a), 0.285, h, r, 1.3 * i + 0.8, jaune=0.45)
        langue(k, 0.15 * math.cos(a + 0.2), 0.15 * math.sin(a + 0.2), 0.28, 0.55 * h, 0.62 * r, 2.1 * i, 0.12, coeur=True)
        langue(k, 0.1 * math.cos(a - 0.35), 0.1 * math.sin(a - 0.35), 0.28, 0.75 * h, 0.6 * r, 1.7 * i + 2, 0.2, coeur=True)
    k.light((0, 0, 0.66), "#ff9d57", 5.0, 3.8)


# --------------------------------------------------------------------------- lumières du soir

@piece("borne_jardin", "Borne lumineuse", "outdoor", "outdoor_decor", variants=[METAUX[3], *METAUX[:3]], styles=["contemporain", "jardin", "japandi"],
       tags=["terrasse", "jardin", "borne", "lumière", "éclairage", "allée", "extérieur", "soir"])
def borne_jardin(k):
    m = "tint_lacquer"
    k.lathe([(0, 0), (0.074, 0), (0.0755, 0.002), (0.0755, 0.0065), (0.074, 0.008), (0.05, 0.008)], (0, 0, 0), m, 36)
    semis(k, [(Vector((0.063 * math.cos(a), 0.063 * math.sin(a), 0.008)), Vector((0, 0, 1))) for a in (0.5, 2.6, 4.7)], 0.0045, 0.0028, "lib_steel", 8)
    k.lathe([(0.052, 0.0078), (0.052, 0.016), (0.0495, 0.0185), (0.0495, 0.43), (0.0475, 0.432), (0.0475, 0.436), (0.0515, 0.438), (0.0525, 0.44), (0.0525, 0.45), (0.0515, 0.452), (0, 0.452)], (0, 0, 0), m, 36)
    k.lathe([(0.0345, 0), (0.0345, 0.166)], (0, 0, 0.451), "lib_opal", 28)
    for i in range(4):                                       # coupelles coniques : la lumière descend, l'œil ne voit pas la lampe
        z = 0.468 + 0.0365 * i
        k.lathe([(0.0355, z + 0.0185), (0.0565, z), (0.0583, z + 0.0012), (0.0575, z + 0.003), (0.0365, z + 0.0215)], (0, 0, 0), m, 36)
    for a in (0.5, 2.6, 4.7):
        k.tube([(0.0445 * math.cos(a), 0.0445 * math.sin(a), 0.45), (0.0445 * math.cos(a), 0.0445 * math.sin(a), 0.617)], 0.0028, m, seg=8)
    k.lathe([(0, 0.6165), (0.054, 0.6165), (0.0585, 0.614), (0.0605, 0.616), (0.0605, 0.638), (0.058, 0.643), (0.045, 0.6485), (0.02, 0.6515), (0, 0.652)], (0, 0, 0), m, 36)
    k.light((0, 0, 0.53), "#ffd2a1", 2.6, 3.2)


@piece("guirlande_guinguette", "Guirlande guinguette sur poteaux", "outdoor", "outdoor_decor", variants=TECKS, styles=["jardin", "mediterraneen", "retro", "bord-de-mer"],
       tags=["terrasse", "jardin", "guirlande", "guinguette", "ampoules", "lumière", "fête", "soir", "poteaux"])
def guirlande_guinguette(k):
    b, noir, demi, haut, fleche = "tint_oak", "lib_plastic_dark", 1.75, 2.28, 0.32

    def fil(x):                                              # le câble pend entre les deux crochets
        return haut - fleche * (1 - (x / (demi - 0.02)) ** 2)
    for s in (-1, 1):
        x = s * demi
        k.lathe([(0, 0), (0.118, 0), (0.123, 0.004), (0.15, 0.225), (0.162, 0.229), (0.166, 0.235), (0.168, 0.272), (0.164, 0.279), (0.154, 0.279), (0.148, 0.262), (0.145, 0.24)], (x, 0, 0), "lib_terracotta", 32)
        k.rumple(k.lathe([(0.147, 0.247), (0.1, 0.254), (0.05, 0.257), (0, 0.258)], (x, 0, 0), "lib_gravel", 20), 0.008, 0.03)
        for i in range(12):                                  # galets
            a, q = 2.4 * i + s, 0.03 + 0.03 * math.sqrt(i)
            k.sphere(k.rng.uniform(0.011, 0.018), (x + q * math.cos(a), q * math.sin(a), 0.247), "lib_gravel", scale=(1, 0.8, 0.65), sub=1, color=nuance(k, "#e9e2d4", 0.16), rot=(0, 0, k.rng.uniform(0, 180)))
        tourne(k, [(0.023, 0.05), (0.0225, 0.9), (0.02, 2.29), (0.0165, 2.297), (0, 2.299)], (x, 0, 0), b, 16)
        k.tube([(x - s * 0.017, 0, haut + 0.004), (x - s * 0.026, 0, haut + 0.004), (x - s * 0.034, 0, haut + 0.0105), (x - s * 0.0425, 0, haut + 0.004), (x - s * 0.034, 0, haut - 0.0035), (x - s * 0.027, 0, haut + 0.001)], 0.0021, "lib_steel", seg=6)
    lignes = [[(x, 0.0, fil(x)) for x in ((demi - 0.034) * (i / 13 - 1) for i in range(27))]]
    enroule = [(-demi + 0.0268 * math.cos(math.tau * i / 8), 0.0268 * math.sin(math.tau * i / 8), haut - 0.03 - 0.061 * i) for i in range(31)]
    sortie = [(-demi - 0.4 * r, -0.916 * r, z) for r, z in ((0.1, 0.31), (0.148, 0.2835), (0.167, 0.2835), (0.1755, 0.268), (0.179, 0.14), (0.184, 0.03), (0.2, 0.0045), (0.24, 0.0038))]
    lignes.append([lignes[0][0], *enroule, *sortie, (-demi - 0.05, -0.27, 0.0038), (-demi + 0.03, -0.29, 0.0038)])
    k.strands(lignes, 0.0034, noir, seg=6)
    k.box((0.036, 0.03, 0.024), (-demi + 0.046, -0.293, 0), noir, r=0.005, rot=(0, 0, -14))                # fiche
    n = 11
    for i in range(n):
        x = (demi - 0.034) * (2 * (i + 0.5) / n - 1)
        z = fil(x)
        k.lathe([(0, 0), (0.0155, 0), (0.017, 0.004), (0.0165, 0.03), (0.0135, 0.036), (0.0125, 0.046), (0, 0.047)], (x, 0, z - 0.041), noir, 10)
        k.lathe([(0, 0), (0.011, 0.0025), (0.0215, 0.0115), (0.027, 0.0255), (0.0255, 0.041), (0.018, 0.056), (0.0135, 0.066), (0.013, 0.073)], (x, 0, z - 0.112), "lib_bulb", 12)
    k.light((0, 0, haut - fleche - 0.08), "#ffd2a1", 5.0, 5.0)


@piece("lanterne_jardin", "Lanterne à bougies", "outdoor", "outdoor_decor", variants=[METAUX[3], *METAUX[:3]], styles=["jardin", "classique", "mediterraneen", "bord-de-mer"],
       tags=["terrasse", "jardin", "lanterne", "bougies", "photophore", "verre", "métal", "lumière", "soir"])
def lanterne_jardin(k):
    m, c = "tint_lacquer", 0.108                              # demi-côté, à l'axe des montants
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.box((0.014, 0.014, 0.012), (sx * 0.105, sy * 0.105, 0), m, r=0.002, seg=1)
            k.box((0.013, 0.013, 0.326), (sx * c, sy * c, 0.034), m, r=0.0015, seg=1)
    k.box((0.256, 0.256, 0.01), (0, 0, 0.011), m, r=0.003)
    k.box((0.238, 0.238, 0.0145), (0, 0, 0.0205), m, r=0.003)
    for a in range(4):                                       # quatre faces vitrées à croisillon
        debut = len(k.parts)
        for z in (0.0345, 0.349):
            k.box((0.204, 0.009, 0.011), (0, -c, z), m, r=0.001, seg=1)
        k.box((0.0055, 0.0055, 0.304), (0, -c - 0.001, 0.0455), m, r=0.001, seg=1)
        k.box((0.204, 0.005, 0.0055), (0, -c - 0.001, 0.2435), m, r=0.001, seg=1)
        k.box((0.203, 0.002, 0.305), (0, -c + 0.003, 0.045), "lib_glass", r=0)
        k.group(debut, (0, 0, 0), (0, 0, 90 * a))
    k.cyl(0.0032, 0.0032, 0.03, (-0.1175, -c + 0.001, 0.075), "lib_brass", seg=8)
    k.cyl(0.0032, 0.0032, 0.03, (-0.1175, -c + 0.001, 0.285), "lib_brass", seg=8)
    k.cyl(0.006, 0.005, 0.009, (0.107, -c - 0.0055, 0.2), "lib_brass", seg=12, rot=(90, 0, 0))
    k.box((0.004, 0.004, 0.026), (0.107, -c - 0.0155, 0.19), "lib_brass", r=0.0015, seg=1)

    def carre(r, z):
        return at_z(rounded_rect(2 * r, 2 * r, 0.004, 2), z)
    k.loft([carre(0.118, 0.36), carre(0.134, 0.3605), carre(0.134, 0.3655), carre(0.112, 0.383), carre(0.083, 0.411), carre(0.056, 0.4335), carre(0.043, 0.4395)], m, caps=(True, True))      # toit en pavillon
    k.box((0.066, 0.066, 0.03), (0, 0, 0.439), m, r=0.002, seg=1)
    for a in range(4):                                       # fentes de la cheminée
        for q in (-0.018, 0, 0.018):
            k.box((0.007, 0.0008, 0.017), (q * math.cos(a * math.pi / 2) + 0.0332 * math.sin(a * math.pi / 2), q * math.sin(a * math.pi / 2) - 0.0332 * math.cos(a * math.pi / 2), 0.4455), "lib_rubber", r=0, rot=(0, 0, 90 * a))
    k.loft([carre(0.041, 0.469), carre(0.0465, 0.4695), carre(0.0465, 0.4725), carre(0.024, 0.488), carre(0.007, 0.497)], m, caps=(True, True))
    k.tube([(0, 0, 0.495), (0, 0, 0.503)], 0.004, m, seg=8)
    k.tube([(0.034 * math.sin(a), 0, 0.538 - 0.034 * math.cos(a)) for a in (math.tau * i / 24 for i in range(24))], 0.0034, m, seg=7, closed=True)      # anneau
    for x, y, r, h in ((-0.03, 0.022, 0.034, 0.165), (0.04, 0.034, 0.029, 0.112), (0.018, -0.044, 0.026, 0.07)):
        z = 0.035
        k.lathe([(0, 0), (r - 0.001, 0), (r, 0.002), (r, h - 0.004), (r - 0.003, h), (0.72 * r, h - 0.0025), (0.4 * r, h - 0.0055), (0, h - 0.0065)], (x, y, z), "lib_wax", 20)
        k.tube([(x, y, z + h - 0.008), (x + 0.001, y, z + h + 0.007)], 0.001, "lib_rubber", seg=5)
        langue(k, x + 0.001, y, z + h + 0.001, 0.034, 0.0066, 6 * x, 0)
    k.light((0, 0, 0.25), "#ffb066", 1.6, 2.6)


# --------------------------------------------------------------------------- sols à poser : modules bord à bord, on marche dessus

@piece("dalle_terrasse_100", "Dalles de pierre en opus", "outdoor", "outdoor_decor", mount="rug", variants=PIERRES, styles=[],
       tags=["terrasse", "jardin", "dalle", "pierre", "opus", "sol", "allée", "carrelage"])
def dalle_terrasse_100(k):
    j, k.net = 0.0055, True                                  # joint ; un demi-joint au bord du module
    k.surface(0.04)                                          # on marche dessus : ce qu'on y pose monte d'autant
    k.box((0.998, 0.998, 0.0325), (0, 0, 0), "tint_concrete", r=0, color="#a39d94")      # joints : la pierre, en plus foncé
    for x0, y0, x1, y1 in ((0, 0, 0.6, 0.4), (0.6, 0, 1, 0.6), (0, 0.4, 0.4, 1), (0.4, 0.6, 1, 1), (0.4, 0.4, 0.6, 0.6)):
        w, d, contour = (x1 - x0 - j) / 2, (y1 - y0 - j) / 2, []
        coins = [(-w, -d), (w, -d), (w, d), (-w, d)]
        for (xa, ya), (xb, yb) in zip(coins, coins[1:] + coins[:1]):      # chants un peu irréguliers, angles émoussés
            long = math.hypot(xb - xa, yb - ya)
            n, coupe = round(long / 0.1), 0.007 / long
            contour += [(xa + (xb - xa) * t + e * k.rng.uniform(-1, 1), ya + (yb - ya) * t + e * k.rng.uniform(-1, 1)) for t, e in ((coupe, 0), *((i / n, 0.0012) for i in range(1, n)), (1 - coupe, 0))]
        k.add(bm_prism(contour, 0.039 + k.rng.uniform(0, 0.001), 0.003), "tint_concrete", ((x0 + x1) / 2 - 0.5, (y0 + y1) / 2 - 0.5, 0), color=nuance(k, "#ffffff", 0.1))


def feuillet(k, tour, cap, recul):
    """Feuille de schiste restée sur la pierre : le contour, coupé en travers par une cassure irrégulière. tour = points dans l'ordre."""
    u, n = Vector((math.cos(cap), math.sin(cap))), len(tour)
    dedans = [p.dot(u) > recul for p in tour]
    i0 = next(i for i in range(n) if dedans[i] and not dedans[i - 1])
    garde = []
    while dedans[(i0 + len(garde)) % n] and len(garde) < n:
        garde.append(tour[(i0 + len(garde)) % n] * 0.972)
    cassure = [garde[-1].lerp(garde[0], t) + u * k.rng.uniform(-0.014, 0.014) for t in (0.2, 0.42, 0.6, 0.83)]
    return garde + cassure


@piece("pas_japonais", "Pas japonais en pierre", "outdoor", "outdoor_decor", mount="rug", variants=[("ardoise", "Ardoise", "#7d8186"), ("sable", "Grès sable", "#cbb694"), ("anthracite", "Anthracite", "#505255")], styles=[],
       tags=["jardin", "pas japonais", "dalles", "pierre", "ardoise", "allée", "pelouse", "sol"])
def pas_japonais(k):
    k.net = True
    for x, y in ((-1.06, -0.07), (-0.53, 0.08), (0, -0.06), (0.53, 0.09), (1.06, -0.04)):
        n, cap = 9, k.rng.uniform(0, math.tau)
        w, d = k.rng.uniform(0.225, 0.25), k.rng.uniform(0.18, 0.205)
        angles = [math.tau * (q + k.rng.uniform(-0.28, 0.28)) / n for q in range(n)]
        sommets = [Vector((w * f * math.cos(a), d * f * math.sin(a))) for a, f in ((a, k.rng.uniform(0.88, 1.08)) for a in angles)]
        tour = []
        for a, b in zip(sommets, sommets[1:] + sommets[:1]):  # cassures droites, un peu rongées
            tour += [a.lerp(b, t) * k.rng.uniform(0.985, 1.012) for t in (0.06, 0.36, 0.66, 0.94)]
        base, debut = nuance(k, "#ffffff", 0.12), len(k.parts)
        k.prism([p.to_tuple() for p in tour], 0.0345, (0, 0, 0), "tint_concrete", r=0.0045, color=base)
        sens = k.rng.uniform(0, math.tau)
        for z, recul, biais in ((0.0365, -0.1, 0), (0.0383, k.rng.uniform(0, 0.05), k.rng.uniform(1.2, 2.4))):
            k.prism([p.to_tuple() for p in feuillet(k, tour, sens + biais, recul)], z - 0.02, (0, 0, 0.02), "tint_concrete", r=0.0012, color=nuance(k, base, 0.05))
        k.group(debut, (x, y, 0), (0, 0, 25 * math.sin(cap)))


@piece("tapis_exterieur_160", "Tapis d'extérieur tressé", "outdoor", "outdoor_decor", mount="rug", variants=[("sauge", "Vert sauge", "#8f9d86"), ("terracotta", "Terracotta", "#b96f50"), ("bleu", "Bleu", "#5f7f9c"), ("naturel", "Naturel", "#c6ab7e")],
       styles=["jardin", "bord-de-mer", "mediterraneen", "scandinave"], tags=["terrasse", "jardin", "balcon", "tapis", "tressé", "extérieur", "sol", "cadres"])
def tapis_exterieur_160(k):
    w, d, tours, coin = 1.6, 2.3, 17, 0.2
    pas = w / 2 / tours
    clairs = {2, 4, 5, 9, 13, 14}                             # tours écrus, comptés du bord
    for i in range(tours):
        arc_n = 8 if i < 5 else 5

        def contour(r, n=arc_n):                              # rectangle à coins ronds, en retrait de r
            a, b = max(0.0012, w / 2 - r), d / 2 - r
            c, pts = min(a, max(0.012, coin - 0.9 * r)), []
            for sx, sy, a0, m in ((1, -1, -90, 5), (1, 1, 0, 3), (-1, 1, 90, 5), (-1, -1, 180, 3)):
                arc = [(sx * (a - c) + c * math.cos(math.radians(a0 + 90 * q / (n - 1))), sy * (b - c) + c * math.sin(math.radians(a0 + 90 * q / (n - 1)))) for q in range(n)]
                fin = (arc[-1][0], -arc[-1][1]) if m == 5 else (-arc[-1][0], arc[-1][1])      # côté droit qui suit, en m morceaux
                pts += arc + [(arc[-1][0] + (fin[0] - arc[-1][0]) * q / m, arc[-1][1] + (fin[1] - arc[-1][1]) * q / m) for q in range(1, m)]
            return pts
        rangs = [[(x, y, z) for x, y in contour((i + q) * pas)] for q, z in ((0, 0.0015), (0.2, 0.0068), (0.5, 0.0088), (0.8, 0.0068), (1, 0.0025))]
        clair = i in clairs
        o = k.loft(rangs, "lib_weave" if clair else "tint_jute", caps=(False, False), soft=True)
        base = "#ece2cd" if clair else "#ffffff"
        k.paint(o, lambda _x, _y, z, base=base: melange("#6f675c", base, min(1, max(0, (z - 0.0015) / 0.006))))


@piece("terrasse_bois_200", "Terrasse en lames de bois", "outdoor", "outdoor_decor", mount="rug", variants=TECKS, styles=[],
       tags=["terrasse", "jardin", "lames", "bois", "teck", "deck", "sol", "plancher"])
def terrasse_bois_200(k):
    n, jeu, lambourdes, k.net = 14, 0.005, (-0.9, -0.3, 0.3, 0.9), True
    k.surface(0.04)
    pas, vis = 2 / n, []
    k.box((1.998, 1.998, 0.003), (0, 0, 0), "lib_rubber", r=0)
    for x in lambourdes:
        k.box((0.045, 1.998, 0.0145), (x, 0, 0.003), "lib_rubber", r=0)
    for i in range(n):
        y = -1 + (i + 0.5) * pas
        joints = [(-0.9995, 0.9995)] if i % 3 == 0 else [(-0.9995, 0.3 - 0.0012), (0.3 + 0.0012, 0.9995)] if i % 3 == 1 else [(-0.9995, -0.3 - 0.0012), (-0.3 + 0.0012, 0.9995)]
        for x0, x1 in joints:                                 # lames en une ou deux longueurs, bouts posés sur une lambourde
            k.box((x1 - x0, pas - jeu, 0.0225), ((x0 + x1) / 2, y, 0.0175), "tint_oak", r=0.0028, seg=2, color=nuance(k, "#ffffff", 0.13))
            for x in lambourdes:
                for q in (-0.012, 0.012) if x in (0.3, -0.3) and len(joints) == 2 and min(abs(x - x0), abs(x - x1)) < 0.01 else (0,):
                    if x0 < x + q < x1:
                        vis += [(Vector((x + q, y + s * 0.042, 0.04)), Vector((0, 0, 1))) for s in (-1, 1)]
    semis(k, vis, 0.004, 0.0004, "lib_steel", 6, color="#7d776e")
