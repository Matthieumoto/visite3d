"""Extérieur : tables et assises de terrasse, en teck, toile, métal et cordage. (Parasols, feu, lumières et sols : exterieur_decor.py.)

Teck : lames découpées dans un contour (`claire_voie`) et serrées dans un cadre cintré (`ceinture`), fil du bois toujours dans la
longueur, une nuance par planche (`nuance`). Toiles : nappes tendues dont le creux est calculé, rayures cousues (`rayee`).
"""
import math

from mathutils import Vector

from kit import at_z, bm_prism, oval, piece, rounded_rect, smooth_path
from pieces.repas import cercle, coudes, miroir, tourne
from pieces.salon import chemin_u, coussin, doux, galette, semis

TECKS = [("teck", "Teck naturel", "#b5814c"), ("grise", "Teck grisé", "#a79f92"), ("noir", "Noir", "#322f2d")]
TOILES = [("ecru", "Écru", "#e8dfcc"), ("sauge", "Vert sauge", "#8f9d86"), ("terracotta", "Terracotta", "#b96f50"), ("bleu", "Bleu", "#5f7f9c")]
METAUX = [("sauge", "Vert sauge", "#8fa189"), ("terracotta", "Terracotta", "#b1603f"), ("bleu", "Bleu", "#41698a"), ("noir", "Noir", "#2b2c2e")]
TECK = "#e1c6a9"                                             # sur lib_oak : teck huilé, quand c'est la toile ou le métal qui se teinte


# --------------------------------------------------------------------------- éléments communs

def nuance(k, base="#ffffff", force=0.13):
    """Teinte d'une planche : deux voisines n'ont jamais tout à fait la même."""
    q = 1 - force * k.rng.random()
    return "#" + "".join(f"{round(int(base[i:i + 2], 16) * q):02x}" for i in (1, 3, 5))


def tranche(contour, a, b, axe=1):
    """Part d'un contour convexe comprise entre deux droites : a < y < b (axe = 1) ou a < x < b (axe = 0)."""
    for lim, s in ((a, 1), (b, -1)):
        garde = []
        for p, q in zip(contour, contour[1:] + contour[:1]):
            dp, dq = s * (p[axe] - lim), s * (q[axe] - lim)
            if dp >= 0:
                garde.append(p)
            if dp * dq < 0:
                garde.append(tuple(u + (v - u) * dp / (dp - dq) for u, v in zip(p, q)))
        contour = [p for p, q in zip(garde, garde[1:] + garde[:1]) if math.dist(p, q) > 0.0015]       # deux points confondus déchireraient le chanfrein
    return contour


def claire_voie(k, contour, z, ep, mat, n, jeu=0.006, axe=1, base="#ffffff", r=0.0025):
    """Plancher de lames : n lames découpées dans un contour convexe, `jeu` entre elles. axe = 1 : lames le long de X ; 0 : le long de Y."""
    a, b = min(p[axe] for p in contour), max(p[axe] for p in contour)
    pas = (b - a) / n
    for i in range(n):
        lame = tranche(contour, a + pas * i + jeu / 2, a + pas * (i + 1) - jeu / 2, axe)
        k.add(bm_prism(lame, ep, r, 1), mat, (0, 0, z), grain=1 - axe, color=nuance(k, base))


def ceinture(k, ligne, large, ep, mat, joints, base="#ffffff"):
    """Cadre cintré : ligne fermée (axe de la pièce) débitée en morceaux aux points `joints`, le fil suit la courbe."""
    for a, b in zip(joints, joints[1:]):
        k.sweep([ligne[i % len(ligne)] for i in range(a, b + 1)], (large, ep), mat, corner=0.004, tip=0.001, n=1, color=nuance(k, base))


def jambe(k, x, y, h, haut, bas, mat, color=None, coin=0.006):
    """Pied carré aux arêtes adoucies, aminci vers le bas par ses deux faces intérieures ; (x, y) = axe en haut."""
    sx, sy, d = math.copysign(1, x), math.copysign(1, y), (haut - bas) / 2
    return k.loft([at_z(rounded_rect(c, c, coin, 2), z, x + sx * e, y + sy * e) for c, e, z in ((bas - 0.006, d, 0), (bas, d, 0.003), (haut, 0, h * 0.7), (haut, 0, h))], mat, grain=2, color=color)


def pilule(a, r, n=18):
    """Contour oblong : deux demi-ronds de rayon r dont les centres sont à ± a. Sens trigo, 2 (n + 1) points."""
    return [(s * a + r * math.cos(t), r * math.sin(t)) for s, t0 in ((1, -0.5), (-1, 0.5)) for t in (math.pi * (t0 + i / n) for i in range(n + 1))]


def nappe(k, points, mat, ep=0.0022):
    """Toile tendue d'épaisseur `ep` (points[rangée][colonne], voir k.sheet) : douce au milieu, bords francs, sinon la tranche assombrit le dessus."""
    o = k.sheet(points, mat, thick=ep, soft=True)
    o.data.set_sharp_from_angle(angle=math.radians(66))
    return o


def rayee(k, P, larges, nv, mats, ep=0.0022, nu=1):
    """Toile à rayures cousues : P(u, v) = surface tendue, u en travers et v dans la longueur, de 0 à 1 ; larges = largeurs relatives des
    bandes, matières `mats` alternées. Face visible du côté u × v."""
    u, total = 0.0, sum(larges)
    for i, l in enumerate(larges):
        a, u = u, u + l / total
        nappe(k, [[P(a + (u - a) * j / nu, v / nv) for j in range(nu + 1)] for v in range(nv + 1)], mats[i % len(mats)], ep)


# --------------------------------------------------------------------------- tables

@piece("table_jardin_180", "Table de jardin en teck", "outdoor", "outdoor_table", variants=TECKS, styles=["jardin", "scandinave", "bord-de-mer"],
       tags=["terrasse", "jardin", "table", "repas", "teck", "bois", "lattes", "rectangulaire"])
def table_jardin_180(k):
    b, z, ep = "tint_oak", 0.725, 0.025
    bord = rounded_rect(1.8, 0.9, 0.028, 4)
    for s in (-1, 1):
        k.add(bm_prism(tranche(bord, *sorted((s * 0.378, s * 0.45))), ep, 0.004), b, (0, 0, z), grain=0, color=nuance(k))        # longs pans
        k.box((0.078, 0.755, ep), (s * 0.861, 0, z), b, r=0.003, color=nuance(k))                                               # emboîtures
        claire_voie(k, [(s * 0.434 + x, y) for x, y in ((-0.387, -0.378), (0.387, -0.378), (0.387, 0.378), (-0.387, 0.378))], z, ep - 0.001, b, 11)
        k.box((1.59, 0.022, 0.085), (0, s * 0.384, 0.64), b, r=0.003)
        k.box((0.022, 0.69, 0.085), (s * 0.834, 0, 0.64), b, r=0.003)
        for x, l in ((0.05, 0.026), (0.42, 0.045)):          # barres sous les lames
            k.box((l, 0.746, 0.03), (s * x, 0, z - 0.0305), b, r=0.002, seg=1)
        for t in (-1, 1):
            jambe(k, s * 0.83, t * 0.38, z, 0.072, 0.056, b)
    k.holes([(-0.0465, -0.3775), (0.0465, -0.3775), (0.0465, 0.3775), (-0.0465, 0.3775)], [oval(0.05, 0.05, 20)], ep, (0, 0, z), b, r=0.003)
    k.lathe([(0.0245, -0.012), (0.0245, 0.0006), (0.026, 0.0016), (0.033, 0.0014), (0.034, -0.0005)], (0, 0, z + ep), "lib_steel", 24)      # passage du parasol
    semis(k, [(Vector((sx * x, sy * y, z + ep)), Vector((0, 0, 1))) for sx in (-1, 1) for sy in (-1, 1) for x, y in ((0.845, 0.396), (0.877, 0.396), (0.02, 0.396))], 0.0048, 0.0003, b, 8, "#8f7a63")
    k.surface(0.75)


@piece("table_ronde_jardin_120", "Table ronde de jardin", "outdoor", "outdoor_table", variants=TECKS, styles=["jardin", "classique", "bord-de-mer"],
       tags=["terrasse", "jardin", "table", "repas", "teck", "bois", "ronde", "pied central"])
def table_ronde_jardin_120(k):
    b, z, ep = "tint_oak", 0.725, 0.025
    ceinture(k, cercle(0.565, z + ep / 2, 64), 0.07, ep, b, (0, 16, 32, 48, 64))
    claire_voie(k, oval(1.059, 1.059, 64), z, ep - 0.001, b, 16)
    for s in (-1, 1):
        k.box((0.05, 0.96, 0.022), (s * 0.27, 0, z - 0.0225), b, r=0.002, seg=1)
        k.box((0.96, 0.052, 0.03), (0, 0, z - 0.053 - 0.0005 * s), b, r=0.003, rot=(0, 0, 45 * s))
    for i in range(4):                                       # quatre pieds cintrés, serrés à la taille
        a = math.radians(45 + 90 * i)
        c, s = math.cos(a), math.sin(a)
        k.sweep([(c * r, s * r, h) for r, h in ((0.43, 0.009), (0.32, 0.135), (0.185, 0.3), (0.128, 0.42), (0.165, 0.54), (0.3, 0.645), (0.4, 0.676))], (0.054, 0.034), b, up=(c, s, 0),
                scale=[(0.8, 0.8), (0.95, 0.95), (1, 1), (1, 1.05), (1, 1), (1, 1), (0.9, 0.85)], corner=0.008, tip=0.003, smooth=0.05)
    tourne(k, [(0, 0), (0.05, 0), (0.108, 0.012), (0.113, 0.02), (0.113, 0.042), (0.108, 0.05), (0, 0.054)], (0, 0, 0.392), b, 32)
    k.surface(0.75)


@piece("table_bistrot_jardin", "Table bistrot pliante", "outdoor", "outdoor_table", variants=METAUX, styles=["jardin", "mediterraneen", "retro"],
       tags=["terrasse", "balcon", "jardin", "table", "bistrot", "métal", "ronde", "pliante", "petite"])
def table_bistrot_jardin(k):
    m, z, k.net = "tint_lacquer", 0.71, True                 # tôle plate : sans net, le bord paraît cabossé au soleil
    k.lathe([(0, z - 0.0035), (0.292, z - 0.0035), (0.294, z - 0.02), (0.297, z - 0.023), (0.3, z - 0.02), (0.3, z - 0.004), (0.2985, z - 0.0012), (0.295, z), (0.274, z), (0.27, z - 0.0018), (0.262, z - 0.0018), (0, z - 0.0018)], (0, 0, 0), m, 64)
    for x, s in ((0.196, 1), (0.176, -1)):                   # deux cadres plats croisés
        cadre = coudes([(0, s * -0.215, 0.012), (x, s * -0.215, 0.012), (x, s * 0.165, 0.672), (-x, s * 0.165, 0.672), (-x, s * -0.215, 0.012), (0, s * -0.215, 0.012)], 0.03, 4)
        k.tube(cadre[:-1], 0.0075, m, seg=8, closed=True)
        k.tube([(-x, s * -0.142, 0.139), (x, s * -0.142, 0.139)], 0.005, m, seg=8)
        k.box((0.44, 0.024, 0.003), (0, s * 0.166, 0.68), m, r=0.001, seg=1)
        for q in (-1, 1):
            k.box((0.003, 0.024, 0.03), (q * x, s * 0.166, 0.6795 - 0.012), m, r=0.001, seg=1)
            k.cyl(0.0098, 0.0098, 0.03, (q * x * 0.62, s * -0.215, 0.012), "lib_rubber", seg=12, rot=(0, 90 * q, 0))
    for q in (-1, 1):                                        # pivots
        k.cyl(0.0072, 0.0072, 0.034, (q * 0.169, 0, 0.3855), "lib_steel", seg=12, rot=(0, 90 * q, 0))
    k.surface(z)


@piece("table_basse_jardin", "Table basse à claire-voie", "outdoor", "outdoor_table", variants=TECKS, styles=["japandi", "contemporain", "jardin"],
       tags=["terrasse", "jardin", "table basse", "teck", "bois", "lattes", "ovale", "salon de jardin"])
def table_basse_jardin(k):
    b, a, r = "tint_oak", 0.27, 0.28
    joints = (0, 18, 19, 37, 38)
    ceinture(k, [(x, y, 0.336) for x, y in pilule(a, r - 0.026)], 0.052, 0.028, b, joints)
    ceinture(k, [(x, y, 0.032) for x, y in pilule(a, r - 0.034)], 0.036, 0.024, b, joints)
    claire_voie(k, pilule(a, r - 0.0525, 20), 0.322, 0.027, b, 16, axe=0)
    for s in (-1, 1):
        k.box((0.98, 0.04, 0.02), (0, s * 0.12, 0.3015), b, r=0.002, seg=1)
    q = r - 0.028
    droit, arc = 2 * a, math.pi * q
    n = 52
    for i in range(n):                                       # lames debout, tout autour
        s = (i + 0.5) / n * 2 * (droit + arc) % (droit + arc)
        cote = 1 if i < n / 2 else -1
        if s < droit:
            x, y, cap = a - s, q, 0.0
        else:
            t = (s - droit) / q
            x, y, cap = -a - q * math.sin(t), q * math.cos(t), math.degrees(t)
        k.box((0.031, 0.013, 0.279), (cote * x, cote * y, 0.0435), b, r=0.002, seg=1, rot=(0, 0, cap), grain=2, color=nuance(k))
    for x, y in ((-0.3, 0.235), (0.3, 0.235), (-0.3, -0.235), (0.3, -0.235), (0.505, 0), (-0.505, 0)):
        k.cyl(0.013, 0.013, 0.021, (x, y, 0), "lib_rubber", seg=12)
    k.surface(0.35)


# --------------------------------------------------------------------------- chaises et fauteuils

@piece("chaise_jardin", "Fauteuil pliant teck et toile", "outdoor", "outdoor_seat", variants=TOILES, styles=["jardin", "bord-de-mer", "scandinave"],
       tags=["terrasse", "jardin", "chaise", "fauteuil", "metteur en scène", "teck", "toile", "pliant", "repas"])
def chaise_jardin(k):
    b, c, t, inox = "lib_oak", TECK, "tint_linen", "lib_steel"
    for s in (-1, 1):
        k.box((0.028, 0.475, 0.034), (s * 0.252, 0, 0), b, r=0.007, color=nuance(k, c))
        k.box((0.03, 0.455, 0.032), (s * 0.24, 0, 0.425), b, r=0.006, color=nuance(k, c))
        k.add(bm_prism([(s * x, y) for x, y in ((-0.03, 0.235), (-0.03, -0.215), (-0.024, -0.237), (-0.008, -0.248), (0.012, -0.248), (0.026, -0.237), (0.032, -0.215), (0.032, 0.18), (0.024, 0.2), (0.018, 0.235))], 0.021, 0.005), b,
              (s * 0.2685, -0.0095, 0.638), grain=1, color=nuance(k, c))
        k.box((0.026, 0.034, 0.244), (s * 0.2695, -0.18, 0.396), b, r=0.004, color=nuance(k, c))
        k.box((0.026, 0.034, 0.478), (s * 0.2695, 0.2, 0.396), b, r=0.006, color=nuance(k, c))
        k.loft([at_z(rounded_rect(w, d, 0.012, 2), z, s * 0.2695, 0.2) for w, d, z in ((0.031, 0.039, 0.672), (0.035, 0.043, 0.68), (0.035, 0.043, 0.856), (0.031, 0.039, 0.864))], t, soft=True)       # fourreau du dossier
        for y in (-0.18, 0.2):
            k.cyl(0.0065, 0.0065, 0.004, (s * 0.2822, y, 0.441), inox, seg=10, rot=(0, 90 * s, 0))
        for i, y in enumerate((-0.155, 0.155)):              # pieds en X, devant et derrière
            k.sweep([(-s * 0.249, y + s * 0.0118, 0.022), (s * 0.236, y + s * 0.0118, 0.436)], (0.036, 0.022), b, up=(0, 1, 0), corner=0.005, tip=0.002, n=1, color=nuance(k, c))
    for y in (-0.155, 0.155):
        k.cyl(0.0085, 0.0085, 0.053, (0, y - 0.0265, 0.2265), inox, seg=12, rot=(-90, 0, 0))
    xs = [-0.243, -0.236, -0.222] + [-0.18 + 0.045 * i for i in range(9)] + [0.222, 0.236, 0.243]

    def assise(x, v):
        q = max(0.0, 1 - (x / 0.226) ** 2)
        return x, 0.216 * v, 0.4595 - (0.004 if abs(x) > 0.24 else 0) - q * (0.034 - 0.006 * abs(v) ** 3 - 0.004 * math.cos(2.4 * v + 0.5))
    nappe(k, [[assise(x, -1 + j / 4) for x in xs] for j in range(9)], t, 0.0026)
    nappe(k, [[(x, 0.2 - 0.0195 + 0.036 * (1 - (x / 0.27) ** 2) * (1 - 0.1 * (h - 1) ** 2), 0.674 + 0.094 * h) for x in (-0.268, -0.25, -0.2, -0.13, -0.05, 0.05, 0.13, 0.2, 0.25, 0.268)] for h in (0, 0.5, 1, 1.5, 2)], t, 0.0026)
    for v in (-0.93, 0.93):                                  # ourlets piqués
        k.tube([(p[0], p[1], p[2] + 0.0003) for p in (assise(x, v) for x in xs[1:-1])], 0.0011, t, seg=4, color="#c9c2b6")
    for z in (0.683, 0.853):
        k.tube([(x, 0.2 - 0.0197 + 0.036 * (1 - (x / 0.27) ** 2) * 0.9, z) for x in (-0.25, -0.17, -0.08, 0, 0.08, 0.17, 0.25)], 0.0011, t, seg=4, color="#c9c2b6")


@piece("chaise_bistrot_jardin", "Chaise bistrot pliante", "outdoor", "outdoor_seat", variants=METAUX, styles=["jardin", "mediterraneen", "retro"],
       tags=["terrasse", "balcon", "jardin", "chaise", "bistrot", "métal", "pliante", "lattes", "repas"])
def chaise_bistrot_jardin(k):
    m, points = "tint_lacquer", []
    long = [(-0.213, 0.008), (-0.03, 0.345), (0.125, 0.64), (0.172, 0.745), (0.192, 0.82)]
    for s in (-1, 1):
        k.sweep([(s * 0.195, y, z) for y, z in long], (0.022, 0.006), m, up=(1, 0, 0), corner=0.002, tip=0.002, n=1, smooth=0.06)
        k.sweep([(s * 0.179, 0.221, 0.008), (s * 0.179, -0.185, 0.436)], (0.022, 0.006), m, up=(1, 0, 0), corner=0.002, tip=0.002, n=1)
        k.sweep([(s * 0.165, -0.2, 0.438), (s * 0.165, 0.165, 0.43)], (0.022, 0.005), m, up=(1, 0, 0), corner=0.002, tip=0.002, n=1)
        points += [(Vector((s * 0.1985, -0.052, 0.3045)), Vector((s, 0, 0))), (Vector((s * 0.1625, -0.176, 0.4375)), Vector((-s, 0, 0))), (Vector((s * 0.1985, 0.015, 0.4315)), Vector((s, 0, 0)))]
        for x, y in ((0.195, -0.213), (0.179, 0.222)):
            k.box((0.011, 0.03, 0.013), (s * x, y, 0), "lib_rubber", r=0.002, seg=1)
    k.tube([(-0.195, -0.158, 0.11), (0.195, -0.158, 0.11)], 0.0055, m, seg=8)
    k.tube([(-0.179, 0.129, 0.105), (0.179, 0.129, 0.105)], 0.0055, m, seg=8)
    k.tube([(-0.195, 0.014, 0.4315), (0.195, 0.014, 0.4315)], 0.005, m, seg=8)
    for i in range(8):                                       # assise : lames un peu bombées, la première roulée vers l'avant
        y, z = -0.183 + 0.0475 * i, 0.4505 - 0.0022 * i - (0.004 if i == 0 else 0) - 0.003 * math.sin(math.pi * i / 7)
        k.extrude([(q * 0.0185, 0.0024 - 0.0024 * q * q) for q in (-1, -0.5, 0, 0.5, 1)] + [(q * 0.0185, -0.0004 - 0.0024 * q * q) for q in (1, 0.5, 0, -0.5, -1)], 0.352, (0, y, z), m, rot=(9 if i == 0 else -0.5, 0, 0))
        points += [(Vector((s * 0.165, y, z + 0.0022)), Vector((0, 0, 1))) for s in (-1, 1)]
    for z, h, dy in ((0.688, 0.046, 0.141), (0.775, 0.056, 0.177)):    # dossier : deux lames cintrées
        k.sweep([(0.204 * q, dy - 0.0085 + 0.03 * (1 - q * q), z) for q in (-1, -0.75, -0.4, 0, 0.4, 0.75, 1)], (0.0035, h), m, up=(0, 0.3, 0.95), corner=0.0014, tip=0.003, n=1, smooth=0.04)
        points += [(Vector((s * 0.195, dy - 0.0082, z)), Vector((0, -0.95, 0.3))) for s in (-1, 1)]
    semis(k, points, 0.0055, 0.0032, "lib_steel", 8)


@piece("fauteuil_jardin", "Fauteuil en cordage", "outdoor", "outdoor_seat", variants=TOILES, styles=["contemporain", "mediterraneen", "bord-de-mer"],
       tags=["terrasse", "jardin", "fauteuil", "cordage", "corde", "tressé", "métal", "teck", "coussin", "salon de jardin"])
def fauteuil_jardin(k):
    f, t, r, rc = "lib_metal_black", "tint_linen", 0.0115, 0.0048
    (l0, haut), (l1, bas) = chemin_u(0.355, -0.3, 0.335, 0.3), chemin_u(0.3, -0.262, 0.27, 0.255)

    def lisse(u):
        (x, y), (nx, ny) = haut(u * l0)
        return Vector((x, y, 0.6 + 0.15 * doux((min(u, 1 - u) - 0.1) / 0.34))), Vector((nx, ny, 0))

    def socle(u):
        (x, y), (nx, ny) = bas(u * l1)
        return Vector((x, y, 0.335)), Vector((nx, ny, 0))
    avant = [(-0.3, -0.262, 0.335), (-0.313, -0.286, 0.41), (-0.329, -0.307, 0.49), (-0.342, -0.319, 0.553), (-0.3505, -0.316, 0.587), (-0.3548, -0.297, 0.6005)]
    k.tube([*avant, *(lisse(0.026 + 0.948 * i / 17)[0] for i in range(18)), *((-x, y, z) for x, y, z in avant[::-1])], r, f, seg=7, smooth=0.034)
    k.tube([socle(i / 20)[0] for i in range(21)], r, f, seg=6, closed=True)
    brins = []
    for i in range(52):                                      # un brin fait le tour des deux lisses, tendu entre elles, à peine bombé
        u = 0.03 + 0.94 * i / 51
        (h, n), (b, m) = lisse(u), socle(u)
        brins.append([b - Vector((0, 0, r + rc)), b + m * (r + rc), b.lerp(h, 0.5) + (m + n) * 0.5 * (r + rc + 0.007), h + n * (r + rc), h + Vector((0, 0, r + rc)), h - n * (r + rc)])
    o = k.strands(brins, rc, "lib_linen", seg=5, color="#cdbb9c")
    for e in o.data.edges:
        e.use_edge_sharp = False
    contour = [bas(0.045 * l1 + 0.91 * l1 * i / 22)[0] for i in range(23)]
    contour = [(x * 0.965, y * 0.965) for x, y in contour] + [(x, y) for x, y in ((0.285, -0.262), (0.268, -0.28), (0.24, -0.287), (0.08, -0.289), (-0.08, -0.289), (-0.24, -0.287), (-0.268, -0.28), (-0.285, -0.262))]
    k.add(bm_prism([(x * 0.985, y * 0.93) for x, y in contour], 0.01, 0.002, 1), f, (0, 0, 0.334))
    galette(k, contour, 0.346, 0.1, t, r=0.036, creme=0.02, passepoil=False, bosses=0.006)
    k.tube(at_z(contour, 0.4365, k=0.982), 0.0042, t, seg=5, closed=True)
    coussin(k, 0, 0.128, 0.446, 0.5, None, t, penche=71, puff=0.15, haut=0.34)
    for sx in (-1, 1):                                       # pieds fuselés en teck, sabot de métal en haut
        for y, dy in ((-0.2, -0.045), (0.175, 0.055)):
            k.tube([(sx * 0.272, y + dy, 0), (sx * 0.27, y + dy * 0.96, 0.005), (sx * 0.23, y, 0.326)], [0.0095, 0.0115, 0.0185], "lib_oak", seg=12, color=nuance(k, TECK))
            k.cyl(0.026, 0.026, 0.008, (sx * 0.23, y, 0.326), f, seg=16)


@piece("salon_jardin", "Canapé de jardin 2 places", "outdoor", "outdoor_seat", variants=TOILES, styles=["jardin", "scandinave", "japandi", "bord-de-mer"],
       tags=["terrasse", "jardin", "canapé", "salon de jardin", "teck", "lattes", "coussins", "2 places", "bas"], budget=10000)
def salon_jardin(k):
    b, t, c = "lib_oak", "tint_linen", TECK
    for s in (-1, 1):
        k.box((0.05, 0.072, 0.545), (s * 0.755, -0.358, 0), b, r=0.005, color=nuance(k, c))
        k.box((0.05, 0.072, 0.665), (s * 0.755, 0.365, 0), b, r=0.005, color=nuance(k, c))
        k.add(bm_prism(rounded_rect(0.095, 0.745, 0.016, 3), 0.024, 0.005), b, (s * 0.7475, -0.0425, 0.545), grain=1, color=nuance(k, c))
        for i in range(4):                                   # joues à claire-voie
            k.box((0.018, 0.652, 0.056), (s * 0.755, 0.0035, 0.246 + 0.0735 * i), b, r=0.003, seg=1, color=nuance(k, c))
        k.box((0.026, 0.652, 0.09), (s * 0.752, 0.0035, 0.145), b, r=0.003, seg=1, color=nuance(k, c))
        k.box((1.46, 0.026, 0.09), (0, s * 0.362, 0.145), b, r=0.003, seg=1, color=nuance(k, c))
    k.add(bm_prism(rounded_rect(1.56, 0.082, 0.014, 3), 0.024, 0.005), b, (0, 0.365, 0.665), grain=0, color=nuance(k, c))
    for i in range(5):
        k.box((1.46, 0.018, 0.056), (0, 0.38, 0.249 + 0.082 * i), b, r=0.003, seg=1, color=nuance(k, c))
    for i in range(6):                                       # lames du sommier
        k.box((1.476, 0.085, 0.016), (0, -0.29 + 0.116 * i, 0.219), b, r=0.002, seg=1, color=nuance(k, c))
    k.box((0.045, 0.7, 0.05), (0, 0, 0.169), b, r=0.003, seg=1, color=nuance(k, c))
    for s in (-1, 1):
        k.boxed(0.715, 0.685, 0.135, (s * 0.3605, -0.032, 0.236), t, soft=0.42, bow=0.05, res=0.078, both=False)
        debut = len(k.parts)
        k.boxed(0.7, 0.41, 0.15, (0, 0, 0), t, soft=0.55, bow=0.06, res=0.078, both=False)
        k.group(debut, (s * 0.358, 0.312, 0.578), (77, 0, 1.5 * s))
    coussin(k, -0.53, 0.085, 0.385, 0.42, "#efe4d0", "lib_cotton", penche=66, cap=14, roulis=-3, puff=0.13)
    coussin(k, 0.55, 0.09, 0.385, 0.4, None, "lib_stripe", penche=64, cap=-17, roulis=4, puff=0.13)


@piece("banc_jardin", "Banc de jardin en teck", "outdoor", "outdoor_seat", variants=[*TECKS, ("blanc", "Blanc", "#efece5")], styles=["jardin", "classique"],
       tags=["terrasse", "jardin", "banc", "teck", "bois", "lattes", "accoudoirs", "3 places"])
def banc_jardin(k):
    b, penche = "tint_oak", 10.2

    def dos(z):                                              # plan du dossier : y à la hauteur z
        return 0.192 + (z - 0.44) * math.tan(math.radians(penche))
    for s in (-1, 1):
        x = s * 0.7
        k.sweep([(x, 0.215, 0.002), (x, 0.197, 0.2), (x, 0.194, 0.42), (x, dos(0.6), 0.6), (x, dos(0.87), 0.87)], (0.048, 0.055), b, up=(0, 1, 0), corner=0.007, tip=0.004, smooth=0.07, color=nuance(k),
                scale=[(1, 0.85), (1, 1), (1, 1.12), (1, 1), (1, 0.8)])
        jambe(k, x, -0.262, 0.626, 0.052, 0.046, b, nuance(k))
        k.sweep([(x, -0.318, 0.631), (x, -0.27, 0.641), (x, -0.1, 0.634), (x, 0.08, 0.63), (x, dos(0.64) - 0.024, 0.64)], (0.078, 0.027), b, corner=0.01, tip=0.01, smooth=0.05, color=nuance(k),
                scale=[(0.88, 1), (1, 1), (0.92, 1), (0.8, 1), (0.74, 1)])
        k.box((0.028, 0.415, 0.06), (x, -0.032, 0.338), b, r=0.003, color=nuance(k))
        k.box((0.026, 0.415, 0.036), (x, -0.034, 0.12), b, r=0.003, color=nuance(k))
    k.box((1.352, 0.026, 0.07), (0, -0.258, 0.328), b, r=0.003, color=nuance(k))
    k.box((1.352, 0.026, 0.06), (0, 0.19, 0.338), b, r=0.003, color=nuance(k))
    k.box((1.376, 0.026, 0.036), (0, -0.034, 0.1205), b, r=0.003, color=nuance(k))
    k.box((0.032, 0.424, 0.05), (0, -0.034, 0.347), b, r=0.003, seg=1)
    for i, (dz, pente) in enumerate(((-0.0015, 9), (0, -1.5), (-0.003, -3.5), (-0.0065, -3), (-0.009, -1), (-0.0085, 1.5), (-0.005, 4), (0, 6))):
        k.box((1.35 if i in (0, 7) else 1.45, 0.05, 0.019), (0, -0.265 + 0.0585 * i, 0.4 + dz), b, r=0.004, rot=(pente, 0, 0), color=nuance(k))      # assise creusée, première lame plongeante

    def arc(x):                                              # dessous de la traverse haute, en anse de panier
        return 0.782 + 0.066 * math.cos(math.pi * x / 1.4)
    k.sweep([(x, dos(arc(x) + 0.036), arc(x) + 0.036) for x in (-0.678, -0.5, -0.3, -0.1, 0.1, 0.3, 0.5, 0.678)], (0.03, 0.078), b, up=(0, 0.177, 0.984), corner=0.009, tip=0.002, smooth=0.07, color=nuance(k))
    k.box((1.352, 0.027, 0.052), (0, dos(0.462), 0.462), b, r=0.004, rot=(-penche, 0, 0), color=nuance(k))
    for i in range(15):                                      # barreaux plats du dossier
        x = -0.616 + 0.088 * i
        z0, z1 = 0.508, arc(x) + 0.004
        k.box((0.044, 0.014, (z1 - z0) / math.cos(math.radians(penche))), (x, dos(z0), z0), b, r=0.003, seg=1, rot=(-penche, 0, 0), grain=2, color=nuance(k))


@piece("transat", "Chilienne en toile rayée", "outdoor", "outdoor_seat", variants=[TOILES[3], TOILES[1], TOILES[2], ("anthracite", "Anthracite", "#4d5154")], styles=["bord-de-mer", "jardin", "retro"],
       tags=["terrasse", "jardin", "plage", "transat", "chilienne", "chaise longue", "toile rayée", "teck", "pliant", "rayures"])
def transat(k):
    b, c = "lib_oak", TECK

    def sur(barre, u):
        (y0, z0), (y1, z1) = barre
        return y0 + (y1 - y0) * u, z0 + (z1 - z0) * u
    grand, petit, bequille = ((-0.43, 0.02), (0.47, 0.935)), ((0.46, 0.02), (-0.53, 0.4)), ((0.11, 0.568), (0.367, 0.088))
    for barre, x in ((grand, 0.266), (petit, 0.292), (bequille, 0.24)):
        for s in (-1, 1):
            k.sweep([(s * x, *barre[0]), (s * x, *barre[1])], (0.04, 0.021), b, up=(1, 0, 0), corner=0.007, tip=0.008, n=2, color=nuance(k, c))
    for (y, z), x, r in ((sur(grand, 0.975), 0.268, 0.0125), (sur(grand, 0.04), 0.268, 0.0115), (sur(petit, 0.975), 0.294, 0.0125), (sur(petit, 0.05), 0.294, 0.0115), (bequille[1], 0.312, 0.0115)):
        k.tube([(-x, y, z), (x, y, z)], r, b, seg=12, color=nuance(k, c))
    for s in (-1, 1):
        k.cyl(0.008, 0.008, 0.062, (s * 0.2445, *sur(grand, 0.2716)), "lib_steel", seg=12, rot=(0, 90 * s, 0))
        k.cyl(0.008, 0.008, 0.058, (s * 0.2255, *sur(grand, 0.6)), "lib_steel", seg=12, rot=(0, 90 * s, 0))
        for u in (0.055, 0.135, 0.185):                      # crans de la béquille
            y, z = sur(petit, u)
            k.box((0.021, 0.018, 0.017), (s * 0.292, y + 0.0065, z + 0.017), b, r=0.003, seg=1, rot=(-21, 0, 0), color=nuance(k, c))
    (ya, za), (yb, zb), q = sur(petit, 0.975), sur(grand, 0.975), 0.0148
    bord = [(ya + q * math.cos(math.radians(a)), za + q * math.sin(math.radians(a))) for a in (235, 190, 145, 105, 70)]
    bord += [(p.x, p.y) for p in smooth_path([(-0.455, 0.386, 0), (-0.34, 0.336, 0), (-0.19, 0.3, 0), (-0.03, 0.318, 0), (0.12, 0.402, 0), (0.25, 0.55, 0), (0.36, 0.742, 0), (0.42, 0.872, 0)], 0.075)]
    bord += [(yb + q * math.cos(math.radians(a)), zb + q * math.sin(math.radians(a))) for a in (150, 110, 70, 25, -20)]
    n = len(bord) - 1

    def toile(u, v):
        y, z = bord[round(v * n)]
        return -0.215 + 0.43 * u, y, z
    rayee(k, toile, (0.064, 0.027) * 4 + (0.064,), n, ("tint_linen", "lib_cotton"))
    for v in (6, n - 6):                                     # couture du fourreau, en haut et en bas
        y, z = bord[v]
        k.tube([(-0.213, y - 0.0012, z + 0.0012), (0.213, y - 0.0012, z + 0.0012)], 0.0011, "lib_cotton", seg=4)


@piece("chaise_longue", "Bain de soleil en teck", "outdoor", "outdoor_seat", variants=TOILES, styles=["jardin", "contemporain", "bord-de-mer"],
       tags=["terrasse", "jardin", "piscine", "bain de soleil", "chaise longue", "transat", "teck", "matelas", "roulettes"], budget=8000)
def chaise_longue(k):
    b, c, t, leve = "lib_oak", TECK, "tint_linen", 38
    for s in (-1, 1):
        k.box((0.032, 1.96, 0.078), (s * 0.318, 0, 0.222), b, r=0.006, color=nuance(k, c))
        jambe(k, s * 0.29, -0.86, 0.235, 0.055, 0.047, b, nuance(k, c))
        k.box((0.05, 0.075, 0.17), (s * 0.29, 0.78, 0.072), b, r=0.005, color=nuance(k, c))
        k.add(bm_prism(oval(0.18, 0.18, 32), 0.028, 0.006), b, (s * 0.334 - 0.014, 0.78, 0.09), (0, 90, 0), color=nuance(k, c))        # roues pleines
        k.cyl(0.021, 0.021, 0.006, (s * 0.348, 0.78, 0.09), "lib_steel", seg=16, rot=(0, 90 * s, 0))
        k.box((0.604, 0.032, 0.078), (0, s * 0.964, 0.222), b, r=0.006, color=nuance(k, c))
    k.tube([(-0.32, 0.78, 0.09), (0.32, 0.78, 0.09)], 0.008, "lib_steel", seg=8)
    for i in range(14):
        k.box((0.602, 0.069, 0.017), (0, -0.908 + 0.0805 * i, 0.2835), b, r=0.003, seg=1, color=nuance(k, c))
    debut = len(k.parts)                                     # dossier relevé : construit à plat, tourné autour de sa charnière
    for s in (-1, 1):
        k.box((0.03, 0.75, 0.03), (s * 0.255, 0.372, -0.031), b, r=0.003, color=nuance(k, c))
    for i in range(9):
        k.box((0.602, 0.069, 0.017), (0, 0.042 + 0.0815 * i, 0), b, r=0.003, seg=1, color=nuance(k, c))
    for i in range(2):
        k.boxed(0.585, 0.394, 0.075, (0, 0.184 + 0.374 * i, 0.019), t, soft=0.42, bow=0.13, res=0.078, both=False)
    k.rumple(k.cushion(0.5, 0.25, 0.062, (0, 0.6, 0.094), t, r=0.03, crown=0.026, res=0.06), 0.005, 0.12)
    k.tube([(x * 0.985, 0.6 + y * 0.985, 0.125) for x, y in rounded_rect(0.5, 0.25, 0.034, 4)], 0.0042, t, seg=5, closed=True)
    k.box((0.5, 0.05, 0.048), (0, 0.371, 0.03), t, r=0.012)
    k.group(debut, (0, 0.214, 0.2835), (leve, 0, 0))
    for y in (-0.554, -0.172):                               # la toile continue sous les plis du matelas
        k.box((0.5, 0.05, 0.048), (0, y, 0.3135), t, r=0.012)
    for i in range(3):
        k.boxed(0.585, 0.402, 0.075, (0, -0.745 + 0.382 * i, 0.3025), t, soft=0.42, bow=0.13, res=0.078, both=False)
    a = math.radians(leve)
    for s in (-1, 1):                                        # béquille du dossier
        k.sweep([(s * 0.232, 0.214 + 0.5 * math.cos(a) + 0.02, 0.2835 + 0.5 * math.sin(a) - 0.035), (s * 0.232, 0.76, 0.27)], (0.028, 0.016), b, up=(1, 0, 0), corner=0.004, tip=0.003, n=1, color=nuance(k, c))
    k.tube([(-0.3, 0.76, 0.27), (0.3, 0.76, 0.27)], 0.01, b, seg=10, color=nuance(k, c))


@piece("hamac", "Hamac sur pied en bois", "outdoor", "outdoor_seat", variants=[TOILES[2], TOILES[3], TOILES[1], ("sable", "Sable", "#cdb58f")], styles=["jardin", "bord-de-mer", "mediterraneen"],
       tags=["terrasse", "jardin", "hamac", "sieste", "toile", "rayures", "bois cintré", "sur pied"])
def hamac(k):
    b, c, corde = "lib_oak", TECK, "#e6dac3"
    k.sweep(miroir([(-1.585, 0, 1.235), (-1.475, 0, 0.93), (-1.23, 0, 0.545), (-0.86, 0, 0.245), (-0.45, 0, 0.105), (0, 0, 0.066)]), (0.078, 0.052), b, up=(0, 1, 0), corner=0.012, tip=0.006, smooth=0.1, color=nuance(k, c))
    for s in (-1, 1):
        x, z = s * 0.965, 0.79
        k.sweep([(s * 0.56, y, h) for y, h in ((-0.58, 0.027), (-0.4, 0.048), (-0.15, 0.079), (0.15, 0.079), (0.4, 0.048), (0.58, 0.027))], (0.062, 0.046), b, corner=0.01, tip=0.006, smooth=0.12, color=nuance(k, c))
        k.tube([(x, -0.505, z), (x, 0.505, z)], 0.0145, b, seg=12, color=nuance(k, c))
        bague = Vector((s * 1.385, 0, 1.055))
        k.tube([(bague.x + 0.017 * math.cos(a), 0.0, bague.z + 0.017 * math.sin(a)) for a in (math.tau * i / 14 for i in range(14))], 0.0035, "lib_steel", seg=6, closed=True)
        k.strands([[bague, Vector((s * 1.44, 0, 1.095)), Vector((s * 1.505, 0, 1.135))]], 0.0055, "lib_cotton", seg=6, color=corde)
        k.tube([(s * 1.545, 0, 1.128), (s * 1.522, 0, 1.133), (s * 1.505, 0, 1.128), (s * 1.503, 0, 1.146), (s * 1.516, 0, 1.153)], 0.0045, "lib_steel", seg=6)
        k.strands([[bague, (s * 1.18, y * 0.5 + 0.012 * y, 0.915), (x + s * 0.012, y, z + 0.004)] for y in (-0.47 + 0.094 * i for i in range(11))], 0.0024, "lib_cotton", seg=4, color=corde)

    def toile(u, v):
        s, q = 2 * v - 1, 1 - 2 * u
        creux = 1 - s * s
        return 0.958 * s, q * (0.455 + 0.045 * creux), 0.804 - 0.335 * creux + (0.012 + 0.115 * creux) * abs(q) ** 2.3 + 0.006 * creux * math.sin(9 * s + 3 * q)
    rayee(k, toile, (0.11, 0.05) * 6 + (0.11,), 20, ("tint_linen", "lib_cotton"), ep=0.003)
    for s in (-1, 1):                                        # ourlet passé autour de la barre
        k.tube([(s * 0.965, -0.456, 0.79), (s * 0.965, 0.456, 0.79)], 0.0178, "tint_linen", seg=10)
    debut = len(k.parts)
    k.rumple(k.cushion(0.58, 0.34, 0.05, (0, 0, 0), "lib_cotton", r=0.024, crown=0.038, res=0.07, color="#f1e8d6"), 0.007, 0.13)
    k.group(debut, (0, 0, 0), (0, 0, 90))
    k.group(debut, (-0.655, 0, 0.655), (0, 25, 0))
